"""Publish a reviewed research artifact to the authenticated catalog."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


def leader_payload(path, artifact_id, revision):
    report = json.loads(path.read_text())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    source = f"Leader validation report {path.name} · sha256 {digest}"
    models = report["models"]
    metrics = [{"model": name, "value": result["validation_morphology_cosine"],
                "metric": "morphology_reconstruction_cosine", "split": "validation",
                "source": source, "status": "team_reported"}
               for name, result in models.items() if "validation_morphology_cosine" in result]
    run_id = report.get("mlflow_run_id")
    runs = [{"id": run_id, "model": "Leader reconstruction comparison",
             "split_revision": report.get("handoff_manifest_sha256", "unverified"),
             "purpose": "Validation reconstruction", "mlflow_run_id": run_id}] if run_id else []
    return {"id": artifact_id, "revision": revision, "source": source,
            "metrics": metrics, "runs": runs}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--origin", help="Approved HTTPS API origin. Omit for local loopback.")
    parser.add_argument("--port", type=int, default=8100)
    parser.add_argument("--leader-report", action="store_true",
                        help="Import an approved leader reconstruction report with source hash.")
    parser.add_argument("--artifact-id", default="leader-validation")
    parser.add_argument("--revision", default="v1")
    args = parser.parse_args()
    if args.origin:
        parsed = urlsplit(args.origin)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
            parser.error("--origin must be an HTTPS origin without a path or user information.")
    origin = args.origin.rstrip("/") if args.origin else f"http://127.0.0.1:{args.port}"
    token = os.getenv("CELLSCOPE_IMPORT_TOKEN") or os.getenv("CELLSCOPE_RESEARCH_TOKEN")
    if not token:
        parser.error("Set the internal artifact import token in your shell.")
    payload = (leader_payload(args.path, args.artifact_id, args.revision) if args.leader_report
               else json.loads(args.path.read_text()))
    request = Request(f"{origin}/v1/research/artifacts",
                      data=json.dumps(payload, allow_nan=False).encode(),
                      headers={"Content-Type": "application/json", "X-Research-Token": token},
                      method="POST")
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            print(response.read().decode())
    except HTTPError as error:
        parser.exit(1, f"Artifact upload rejected (HTTP {error.code}). Check the API contract and revision.\n")


if __name__ == "__main__":
    main()
