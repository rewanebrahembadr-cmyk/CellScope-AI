"""Validated research artifacts and PostgreSQL storage."""

import json
import os
from hmac import compare_digest
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Header, HTTPException
from knn_bank import HistoricalKNNBank, KNNBank
from morphology import SPACE, ReferenceBank
from pydantic import BaseModel, Field, FiniteFloat, HttpUrl, model_validator

router = APIRouter(prefix="/v1/research")

SNAPSHOT = json.loads(Path(__file__).with_name("research_snapshot.json").read_text())
REPORTED_METRICS = [
    {**row, "metric": "morphology_reconstruction_cosine", "split": "validation",
     "source": SNAPSHOT["source"], "status": SNAPSHOT["status"]}
    for row in SNAPSHOT["metrics"]
]
SNAPSHOT_SUMMARY = {key: value for key, value in SNAPSHOT.items() if key != "metrics"}


class Compound(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    label: str = Field(min_length=1, max_length=200)
    smiles: str | None = Field(None, max_length=2048)
    morphology: list[FiniteFloat] | None = Field(None, min_length=384, max_length=384)
    dose_um: list[Annotated[FiniteFloat, Field(ge=0)]] = Field(default_factory=list, max_length=100)
    profile_wells: int | None = Field(None, ge=1)
    descriptors: dict[str, FiniteFloat] = Field(default_factory=dict, max_length=20)


class Evidence(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    source_id: str
    source_kind: Literal["compound", "gene", "protein", "pathway"]
    target_id: str
    target_kind: Literal["compound", "gene", "protein", "pathway"]
    relation: str = Field(min_length=1, max_length=160)
    kind: Literal["experimental", "predicted"]
    citation: HttpUrl
    statement: str = Field(min_length=1, max_length=3000)


class Metric(BaseModel):
    model: str
    value: FiniteFloat
    metric: Literal["morphology_reconstruction_cosine", "macro_ap", "recall_at_5", "recall_at_10", "mrr"]
    split: Literal["train", "validation", "test"]
    source: str
    status: Literal["reviewed", "team_reported", "exploratory"]

    @model_validator(mode="after")
    def value_in_range(self):
        lower = -1 if self.metric == "morphology_reconstruction_cosine" else 0
        if not lower <= self.value <= 1:
            raise ValueError("Metric outside its defined range.")
        return self


class Run(BaseModel):
    id: str
    model: str
    split_revision: str
    purpose: str
    mlflow_run_id: str | None = None
    source_kind: Literal["checkpoint_archive"] | None = None
    mlflow_experiment_id: str | None = None
    dataset_revision: str | None = None
    parameters: dict[str, str] = Field(default_factory=dict, max_length=80)
    artifact_paths: list[str] = Field(default_factory=list, max_length=40)
    logged_metrics: dict[str, FiniteFloat] = Field(default_factory=dict, max_length=100)
    checkpoint_sha256: dict[str, str] = Field(default_factory=dict, max_length=40)


class ProjectionPoint(BaseModel):
    identifier: str = Field(min_length=1, max_length=128)
    group: str = Field(min_length=1, max_length=100)
    x: FiniteFloat
    y: FiniteFloat


class Projection(BaseModel):
    method: Literal["PCA", "UMAP"]
    source: str = Field(min_length=1, max_length=240)
    revision: str = Field(min_length=1, max_length=64)
    cohort: str = Field(min_length=1, max_length=240)
    fit_scope: str = Field(min_length=1, max_length=240)
    points: list[ProjectionPoint] = Field(min_length=1, max_length=6000)


class Artifact(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    revision: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,64}$")
    source: str = Field(min_length=1, max_length=240)
    compounds: list[Compound] = Field(default_factory=list, max_length=500)
    evidence: list[Evidence] = Field(default_factory=list, max_length=1000)
    metrics: list[Metric] = Field(default_factory=list, max_length=300)
    runs: list[Run] = Field(default_factory=list, max_length=300)
    morphology_space: str | None = Field(None, max_length=240)
    demonstration_compound: str | None = Field(None, max_length=128)
    reference_bank: ReferenceBank | None = None
    knn_bank: KNNBank | None = None
    historical_knn_bank: HistoricalKNNBank | None = None
    source_files: dict[str, str] = Field(default_factory=dict, max_length=50)
    validation_status: Literal["team_reported", "schema_validated", "reviewed"] = "team_reported"
    projections: list[Projection] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def check_retrieval_lineage(self):
        if len({row.id for row in self.compounds}) != len(self.compounds):
            raise ValueError("Repeated compound identifiers")
        if self.reference_bank and (self.morphology_space != SPACE
                                    or self.source_files.get("handoff_manifest.json") != self.reference_bank.manifest_sha256):
            raise ValueError("Reference bank requires original feature space and matching handoff manifest hash")
        if self.knn_bank and (
            self.validation_status != "reviewed"
            or self.source_files.get("checkpoint") != self.knn_bank.checkpoint_sha256
            or self.source_files.get("scorer_source") != self.knn_bank.scorer_source_sha256
            or self.source_files.get("reviewed_positives") != self.knn_bank.reviewed_positives_sha256
            or self.source_files.get("splits") != self.knn_bank.splits_sha256
        ):
            raise ValueError("KNN requires a reviewed replay artifact with complete matching lineage.")
        if self.historical_knn_bank:
            bank = self.historical_knn_bank
            lineage = {"checkpoint": bank.checkpoint_sha256, "scorer_source": bank.scorer_source_sha256,
                       "historical_labels": bank.historical_labels_sha256, "splits": bank.splits_sha256,
                       "replay": bank.replay_sha256}
            if (self.validation_status != "schema_validated" or self.knn_bank or self.reference_bank
                    or self.evidence or set(bank.queries) != {row.id for row in self.compounds} or any(self.source_files.get(key) != value for key, value in lineage.items())):
                raise ValueError("Historical replay requires a separate schema-validated artifact with matching lineage.")
        if self.demonstration_compound and not any(row.id == self.demonstration_compound for row in self.compounds):
            raise ValueError("Demonstration compound is missing from the artifact")
        return self


class MoleculeQuery(BaseModel):
    smiles: str = Field(min_length=1, max_length=2048)


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


def preview_enabled():
    return os.getenv("CELLSCOPE_PREVIEW_MODE") == "1"


def database():
    if preview_enabled():
        raise HTTPException(503, "Research storage is disabled in local preview.")
    if not os.getenv("DATABASE_URL"):
        raise HTTPException(503, "PostgreSQL research storage is not configured.")
    import psycopg

    try:
        return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5)
    except psycopg.OperationalError:
        raise HTTPException(503, "Research storage is unavailable.") from None


def require_token(token, *, optional=False, publisher=False):
    secret = os.getenv("CELLSCOPE_RESEARCH_TOKEN")
    if publisher:
        secret = os.getenv("CELLSCOPE_IMPORT_TOKEN") or secret
    if not secret and optional and not os.getenv("DATABASE_URL"):
        return
    if not secret:
        raise HTTPException(503, "Configure an internal research access token.")
    if not token or not compare_digest(token.encode(), secret.encode()):
        raise HTTPException(401, "An internal research access token is required.")


@router.get("/catalog")
def catalog(x_research_token: str | None = Header(None)):
    if preview_enabled():
        example = Artifact(
            id="local-demo", revision="preview-v1", source="Synthetic preview record. No experimental evidence.",
            compounds=[Compound(id="demo-ethanol", label="Demo compound: ethanol", smiles="CCO")],
        )
        return {"reported_metrics": REPORTED_METRICS, "snapshot": SNAPSHOT_SUMMARY, "artifacts": [example.model_dump(mode="json")],
                "workspace_storage": False, "preview_mode": True}
    require_token(x_research_token, optional=True)
    artifacts = []
    if os.getenv("DATABASE_URL"):
        with database() as connection:
            artifacts = [row[0] for row in connection.execute(
                "SELECT (payload - 'reference_bank' - 'knn_bank' - 'historical_knn_bank') || jsonb_build_object("
                "'historical_knn_ready', jsonb_typeof(payload->'historical_knn_bank') = 'object', "
                "'reviewed_knn_ready', jsonb_typeof(payload->'knn_bank') = 'object', "
                "'reference_count', jsonb_array_length(payload#>'{reference_bank,profiles}')) FROM platform_artifact ORDER BY imported_at DESC LIMIT 10"
            )]
    return {"reported_metrics": REPORTED_METRICS, "snapshot": SNAPSHOT_SUMMARY, "artifacts": artifacts,
            "workspace_storage": bool(os.getenv("DATABASE_URL")), "preview_mode": False}


@router.post("/artifacts", status_code=201)
def import_artifact(artifact: Artifact, x_research_token: str | None = Header(None)):
    require_token(x_research_token, publisher=True)
    from psycopg.types.json import Jsonb

    with database() as connection:
        ref = connection.execute(
            "INSERT INTO platform_artifact (artifact_id, revision, payload) VALUES (%s,%s,%s) "
            "ON CONFLICT DO NOTHING RETURNING artifact_id",
            (artifact.id, artifact.revision, Jsonb(artifact.model_dump(mode="json"))),
        ).fetchone()
        if not ref:
            raise HTTPException(409, "This artifact revision already exists.")
    return {"id": artifact.id, "revision": artifact.revision}


@router.get("/notes")
def notes(x_research_token: str | None = Header(None)):
    require_token(x_research_token)
    with database() as connection:
        rows = connection.execute(
            "SELECT id, text, created_at FROM platform_note ORDER BY created_at DESC LIMIT 50"
        ).fetchall()
    return [{"id": row[0], "text": row[1], "created_at": row[2]} for row in rows]


@router.post("/notes", status_code=201)
def save_note(note: Note, x_research_token: str | None = Header(None)):
    require_token(x_research_token)
    with database() as connection:
        row = connection.execute("INSERT INTO platform_note (text) VALUES (%s) RETURNING id", (note.text,)).fetchone()
    return {"id": row[0]}


@router.post("/molecule")
def inspect_molecule(query: MoleculeQuery, x_research_token: str | None = Header(None)):
    if not preview_enabled():
        require_token(x_research_token, optional=True)
    return molecule(query)


def molecule(query: MoleculeQuery):
    from rdkit import Chem, rdBase
    from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

    with rdBase.BlockLogs():
        compound = Chem.MolFromSmiles(query.smiles)
    if compound is None or not 0 < compound.GetNumAtoms() <= 60:
        raise HTTPException(422, "Enter a valid structure with at most 60 heavy atoms.")
    expanded = Chem.AddHs(compound)
    settings = AllChem.ETKDGv3()
    settings.randomSeed = 42
    settings.maxIterations = 20
    conformer_status = AllChem.EmbedMolecule(expanded, settings)
    atoms, bonds = [], []
    if conformer_status == 0:
        conformer = expanded.GetConformer()
        atoms = [{"element": atom.GetSymbol(), "position": list(conformer.GetAtomPosition(atom.GetIdx()))}
                 for atom in compound.GetAtoms()]
        bonds = [[bond.GetBeginAtomIdx(), bond.GetEndAtomIdx(), bond.GetBondTypeAsDouble()]
                 for bond in compound.GetBonds()]
    return {
        "smiles": Chem.MolToSmiles(compound), "formula": rdMolDescriptors.CalcMolFormula(compound),
        "molecular_weight": round(Descriptors.MolWt(compound), 3),
        "atoms": atoms, "bonds": bonds,
        "geometry": "Computed RDKit ETKDGv3 conformer" if atoms else "No conformer generated",
    }
