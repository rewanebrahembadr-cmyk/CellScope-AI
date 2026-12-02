"""Model-agnostic research API with explicit readiness and provenance."""

import os
from typing import Literal, Protocol

import numpy as np
from chemical_knn import historical_tanimoto, morgan, score_neighbors
from fastapi import FastAPI, HTTPException, Request
from knn_bank import HistoricalKNNBank, KNNBank
from morphology import MODEL_ID, MODEL_REVISION, SPACE, ReferenceBank, retrieve
from pydantic import BaseModel, Field, FiniteFloat
from research import database, preview_enabled, require_token
from research import router as research_router


class RankingRequest(BaseModel):
    compound_id: str = Field(min_length=1, max_length=128)
    morphology: list[FiniteFloat] | None = Field(None, min_length=384, max_length=384)
    smiles: str | None = Field(None, max_length=2048)
    top_k: int = Field(10, ge=1, le=100)
    method: Literal["openphenom_cosine", "chemical_knn", "historical_chemical_knn"] = "openphenom_cosine"
    artifact_id: str | None = Field(None, max_length=64)
    artifact_revision: str | None = Field(None, max_length=64)


class ModelCard(BaseModel):
    model_id: str
    revision: str
    data_revision: str
    modalities: list[Literal["morphology", "chemistry"]]
    score_semantics: str


class Contribution(BaseModel):
    dimension: int
    value: FiniteFloat


class NeighborContribution(BaseModel):
    structural_group: str
    canonical_structure: str
    tanimoto: FiniteFloat
    contribution: FiniteFloat


class RankedTarget(BaseModel):
    gene_id: str
    score: FiniteFloat
    evidence_ids: list[str] = Field(default_factory=list)
    neighbors: list[NeighborContribution] = Field(default_factory=list)
    contributions: list[Contribution] = Field(default_factory=list)


class RankingResponse(BaseModel):
    compound_id: str
    model: ModelCard
    targets: list[RankedTarget]
    mode: Literal["supervised", "historical_research_knn", "live_similarity", "precomputed_similarity"] = "supervised"
    candidate_count: int | None = None
    warnings: list[str] = Field(default_factory=list)
    interpretation: str = "Exploratory prioritization. Direct molecular binding requires orthogonal evidence."


class ResearchModel(Protocol):
    card: ModelCard

    def rank(self, query: RankingRequest) -> list[RankedTarget]: ...


app = FastAPI(title="CellScope AI Research API", version="0.1.0")
app.state.model = None
app.include_router(research_router)


@app.middleware("http")
async def protect_private_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/v1/"):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["Vary"] = "X-Research-Token"
    return response


@app.get("/ready")
def ready():
    if not os.getenv("CELLSCOPE_RESEARCH_TOKEN"):
        raise HTTPException(503, "Research authentication is unavailable.")
    from psycopg import Error

    try:
        with database() as connection:
            connection.execute("SELECT 1 FROM platform_artifact LIMIT 1").fetchone()
            connection.execute("SELECT 1 FROM platform_note LIMIT 1").fetchone()
    except Error:
        raise HTTPException(503, "Research storage schema is unavailable.") from None
    return {"status": "ready"}


@app.get("/health")
def health():
    return {"status": "ok", "model_available": app.state.model is not None}


@app.get("/v1/workspace")
def workspace():
    model = None if preview_enabled() else app.state.model
    return {
        "model": model.card if model else None,
        "mode": "research",
        "data_source": "Model adapter" if model else None,
        "modules": {"deployment": "awaiting_model" if model is None else "adapter_loaded"},
        "similarity_configured": not preview_enabled() and bool(os.getenv("DATABASE_URL")),
    }


@app.post("/v1/rankings", response_model=RankingResponse)
def rankings(query: RankingRequest, request: Request):
    if preview_enabled():
        raise HTTPException(503, "Target ranking is unavailable in local preview.")
    require_token(request.headers.get("x-research-token"), optional=True)
    if query.method in {"chemical_knn", "historical_chemical_knn"}:
        require_token(request.headers.get("x-research-token"))
        return chemical_ranking(query)
    model: ResearchModel | None = request.app.state.model
    if model is None:
        return morphology_ranking(query)

    available = {"morphology": query.morphology, "chemistry": query.smiles}
    if any(available[name] is None for name in model.card.modalities):
        raise HTTPException(422, "The configured model requires additional modalities.")
    result = model.rank(query)
    return RankingResponse(compound_id=query.compound_id, model=model.card, targets=result[:query.top_k])


def morphology_ranking(query: RankingRequest):
    if not os.getenv("DATABASE_URL"):
        raise HTTPException(503, "Import an authorized original-space reference bundle first.")
    with database() as connection:
        rows = connection.execute(
            "SELECT payload FROM platform_artifact WHERE payload->>'morphology_space' = %s "
            "AND jsonb_typeof(payload->'reference_bank') = 'object' "
            "AND (%s::text IS NULL OR artifact_id = %s) AND (%s::text IS NULL OR revision = %s) "
            "ORDER BY imported_at DESC LIMIT 10",
            (SPACE, query.artifact_id, query.artifact_id, query.artifact_revision, query.artifact_revision),
        )
        for (payload,) in rows:
            compound = next((row for row in payload["compounds"] if row["id"] == query.compound_id), None)
            if compound and compound["morphology"] is not None:
                bank = ReferenceBank.model_validate(payload["reference_bank"])
                try:
                    targets = retrieve(compound["morphology"], bank, query.top_k)
                except ValueError:
                    raise HTTPException(422, "A valid nonzero original-space query profile is required.") from None
                return RankingResponse(
                    compound_id=query.compound_id, mode="live_similarity", targets=targets,
                    candidate_count=len(bank.profiles),
                    model=ModelCard(model_id=MODEL_ID, revision=MODEL_REVISION, modalities=["morphology"],
                                    data_revision=f"{payload['id']}@{payload['revision']}",
                                    score_semantics="Cosine in original OpenPhenom space [-1, 1]"),
                    warnings=["Only frozen catalog profiles are eligible. Novel inputs are outside this adapter’s scope.",
                              "Scores are uncalibrated and have no applicability threshold.",
                              "Ranked genes are similarity hypotheses. Untested pairs remain unknown."],
                )
    raise HTTPException(422, "This compound lacks an eligible original-space profile in the active reference bundles.")


def chemical_ranking(query: RankingRequest):
    if not os.getenv("DATABASE_URL"):
        raise HTTPException(503, "A verified KNN replay artifact is required.")
    historical = query.method == "historical_chemical_knn"
    bank_field, status = ("historical_knn_bank", "schema_validated") if historical else ("knn_bank", "reviewed")
    with database() as connection:
        rows = connection.execute(
            "SELECT payload FROM platform_artifact WHERE jsonb_typeof(payload->%s::text) = 'object' "
            "AND payload->>'validation_status' = %s "
            "AND (%s::text IS NULL OR artifact_id = %s) AND (%s::text IS NULL OR revision = %s) "
            "ORDER BY imported_at DESC LIMIT 10",
            (bank_field, status, query.artifact_id, query.artifact_id, query.artifact_revision, query.artifact_revision),
        )
        for (payload,) in rows:
            compound = next((row for row in payload["compounds"] if row["id"] == query.compound_id), None)
            if compound and compound["smiles"]:
                bank = (HistoricalKNNBank if historical else KNNBank).model_validate(payload[bank_field])
                fingerprints, positives = bank.arrays()
                if historical:
                    frozen = bank.queries[query.compound_id]
                    batch = [key for key, row in bank.queries.items() if row.split == frozen.split]
                    batch.sort(key=lambda key: bank.queries[key].ordinal)
                    bits = np.array([list(bytes.fromhex(bank.queries[key].fingerprint)) for key in batch], dtype=np.uint8)
                    all_scores, all_weights = historical_tanimoto(np.unpackbits(bits, axis=1), fingerprints, positives)
                    idx = batch.index(query.compound_id)
                    scores, weights = all_scores[idx], all_weights[idx]
                    scores[frozen.ignored_columns] = -np.inf
                    order = np.argsort(-scores).tolist()
                    if frozen.archived_top10_columns:
                        top = frozen.archived_top10_columns
                        if not np.allclose(scores[top], scores[order[:10]], atol=1e-12, rtol=0):
                            raise HTTPException(503, "Archived test tie scores failed serving parity.")
                        order = top + [i for i in order if i not in top]
                    neighbors = np.flatnonzero(weights)
                    similarities = weights[neighbors]
                    contributions = positives[neighbors] * similarities[:, None]
                else:
                    try:
                        scores, neighbors, similarities, contributions = score_neighbors(
                            morgan(compound["smiles"], bank.chirality), fingerprints, positives,
                            k=bank.k, weighting=bank.weighting, tie_break=bank.tie_break)
                    except ValueError as error:
                        raise HTTPException(422, str(error)) from None
                    order = sorted(range(len(scores)), key=lambda i: (-scores[i], bank.gene_ids[i]))
                max_similarity = float(max(similarities, default=0))
                label_warning = ("Historical rule-based IC50 candidates lack independent review. Contributions trace assumed "
                                 "training labels, not binding evidence or probabilities.") if historical else (
                    "Only candidates with recorded neighbor support are displayed. Other pairs remain unknown.")
                targets = [{"gene_id": bank.gene_ids[i], "score": float(scores[i]), "neighbors": [
                    {**bank.train_rows[int(row)].model_dump(), "tanimoto": float(similarity),
                     "contribution": float(contributions[j, i])}
                    for j, (row, similarity) in enumerate(zip(neighbors, similarities, strict=True))
                    if contributions[j, i] != 0
                ]} for i in order if max_similarity > 0 and scores[i] > 0][:query.top_k]
                return RankingResponse(
                    compound_id=query.compound_id, targets=targets, candidate_count=len(bank.gene_ids),
                    mode="historical_research_knn" if historical else "supervised",
                    model=ModelCard(model_id="historical-chemical-knn" if historical else "chemical-knn", revision=bank.checkpoint_sha256[:16],
                                    data_revision=f"{payload['id']}@{payload['revision']}", modalities=["chemistry"],
                                    score_semantics=f"Tanimoto neighbor positive-evidence aggregation ({bank.weighting})"),
                    warnings=[f"Maximum training-neighbor Tanimoto {max_similarity:.4f}. No calibrated applicability cutoff.",
                              label_warning, "Zero score provides no candidate support. Untested pairs remain unknown."],
                )
    raise HTTPException(503, "The requested compound requires a verified KNN replay artifact.")
