"""Publish approved numeric summaries as one commit on the private branch."""

import base64
import io
import json
import math
from datetime import timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPORT_REPOSITORY = "owner/private-research-repo"
REPORT_BRANCH = "research-reporting"
REPORT_SECRET = "CELLSCOPE_GITHUB_REPORT_TOKEN"
METRIC_FIELDS = {
    "dataset_audit": {
        "metadata_rows", "duplicate_full_rows", "duplicate_well_keys",
        "embedding_rows", "embedding_dimensions", "shared_wells", "metadata_only_wells",
        "embedding_only_wells", "missing_embedding_well_rows", "repeated_embedding_wells",
        "raw_join_rows", "null_feature_values", "nonfinite_nonnull_feature_values",
        "rows_with_invalid_features", "finite_all_zero_rows", "collection_elapsed_seconds",
        "inspection_elapsed_seconds", "max_projected_arrow_batch_bytes", "dense_float32_bytes",
    },
    "eda": {
        "experiment_or_plate_groups", "treatment_experiment_dose_groups",
        "sampled_wells", "finite_sample_wells", "first_two_pc_variance_fraction",
        "constant_feature_count",
    },
    "experiments": {"run_count", "seed", "fit_seconds", "validation_macro_ap", "peak_rss_bytes"},
    "evaluation": {"query_count", "macro_ap", "recall_at_10", "mrr", "auroc", "elapsed_seconds"},
}


class ReportPublishError(RuntimeError):
    """A safe, credential-free publishing diagnostic."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class RejectRedirects(HTTPRedirectHandler):
    """Keep the authorization header on the fixed GitHub API endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def github_report_api(token):
    """Build a request function with bounded timeouts and redacted failures."""
    opener = build_opener(RejectRedirects())

    def request(method, path, payload=None):
        if not path.startswith("/") or path.startswith("//"):
            raise ReportPublishError("Invalid GitHub report API path.")
        headers = {
            "Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        data = None
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        suffix = path.rstrip("/") if path == "/" else path
        operation = Request(
            f"https://api.github.com/repos/{REPORT_REPOSITORY}{suffix}",
            data=data, headers=headers, method=method,
        )
        try:
            with opener.open(operation, timeout=20) as response:
                return json.load(response)
        except HTTPError as exc:
            raise ReportPublishError(f"GitHub report request returned HTTP {exc.code}.",
                                     exc.code) from None
        except (URLError, OSError, ValueError):
            raise ReportPublishError("GitHub report request could not be completed.") from None

    return request


def report_files(category, completed, metrics, dose_coverage=None):
    """Build files from a numeric allowlist and an optional aggregate EDA plot."""
    if category not in METRIC_FIELDS or not metrics or metrics.keys() - METRIC_FIELDS[category]:
        raise ValueError("Unapproved report category or metric field.")
    if any(type(value) not in (int, float) or not math.isfinite(value)
           for value in metrics.values()):
        raise ValueError("Report metrics must be finite numbers.")
    if completed.utcoffset() is None:
        raise ValueError("Report timestamp must include a timezone.")
    stamp = completed.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    directory = f"reports/{category}"
    report_path = f"{directory}/{stamp}.json"
    files = {report_path: json.dumps({
        "schema_version": 1, "category": category, "timestamp_utc": stamp, "metrics": metrics,
    }, indent=2, allow_nan=False).encode() + b"\n"}
    figures = []
    if dose_coverage is not None:
        if category != "eda" or not dose_coverage or len(dose_coverage) > 100:
            raise ValueError("Dose coverage figure requires 1–100 aggregate EDA bins.")
        if any(type(x) is not int or x < 1 or type(y) is not int or y < 1
               for x, y in dose_coverage.items()):
            raise ValueError("Dose coverage bins and counts must be positive integers.")
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        figure = Figure(figsize=(7, 3.5), layout="constrained")
        FigureCanvasAgg(figure)
        axes = figure.subplots()
        bins = sorted(dose_coverage)
        axes.bar(bins, [dose_coverage[key] for key in bins], color="#347C83")
        axes.set(xlabel="Distinct reported concentrations", ylabel="Treatment–experiment groups")
        image_buffer = io.BytesIO()
        figure.savefig(image_buffer, format="png", dpi=120)
        figures.append(f"{directory}/{stamp}-dose-coverage.png")
        files[figures[0]] = image_buffer.getvalue()
    files[f"{directory}/latest.json"] = json.dumps({
        "schema_version": 1, "timestamp_utc": stamp, "report": report_path, "figures": figures,
    }, indent=2).encode() + b"\n"
    return stamp, files


def publish_reports(request, completed, summaries, dose_coverage=None):
    """Create an atomic, non-forced branch update and keep latest indexes monotonic."""
    if not summaries or (dose_coverage is not None and "eda" not in summaries):
        raise ValueError("Publishing requires summaries and any figure needs an EDA summary.")
    prepared = {
        category: report_files(category, completed, metrics,
                               dose_coverage if category == "eda" else None)
        for category, metrics in summaries.items()
    }
    if request("GET", "/").get("private") is not True:
        raise ReportPublishError("Report destination could not be verified as private.")
    branch_ref = f"heads/{quote(REPORT_BRANCH, safe='/')}"
    for attempt in range(3):
        head = request("GET", f"/git/ref/{branch_ref}")["object"]["sha"]
        base_tree = request("GET", f"/git/commits/{head}")["tree"]["sha"]
        entries = []
        for category, (stamp, files) in prepared.items():
            index_path = f"/contents/reports/{category}/latest.json?ref={head}"
            try:
                existing = request("GET", index_path)
            except ReportPublishError as exc:
                if exc.status != 404:
                    raise
                existing = None
            if existing is not None:
                try:
                    latest = json.loads(base64.b64decode(existing["content"]))["timestamp_utc"]
                    if not isinstance(latest, str):
                        raise ValueError
                except (KeyError, ValueError, TypeError):
                    raise ReportPublishError("Existing report index could not be read safely.") from None
                if latest == stamp:
                    continue
                if latest > stamp:
                    files = {path: data for path, data in files.items()
                             if not path.endswith("/latest.json")}
            for path, data in sorted(files.items()):
                blob = request("POST", "/git/blobs", {
                    "encoding": "base64", "content": base64.b64encode(data).decode("ascii"),
                })
                entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        if not entries:
            return None
        tree = request("POST", "/git/trees", {"base_tree": base_tree, "tree": entries})
        commit = request("POST", "/git/commits", {
            "message": "Publish authorized CellScope aggregate reports",
            "parents": [head], "tree": tree["sha"],
        })
        try:
            request("PATCH", f"/git/refs/{branch_ref}", {"sha": commit["sha"], "force": False})
            return commit["sha"]
        except ReportPublishError as exc:
            if exc.status not in (409, 422) or attempt == 2:
                raise
    raise AssertionError("Branch update retry loop did not return.")
