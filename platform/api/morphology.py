"""Deterministic retrieval in one declared OpenPhenom space."""

from math import hypot
from typing import Literal

from pydantic import BaseModel, Field, FiniteFloat, model_validator

SPACE = "OpenPhenom: original ordered 384 features"
MODEL_ID = "openphenom-cosine"
MODEL_REVISION = "1"


class ReferenceProfile(BaseModel):
    gene_id: str = Field(min_length=1, max_length=128)
    embedding: list[FiniteFloat] = Field(min_length=384, max_length=384)


class ReferenceBank(BaseModel):
    space: Literal["OpenPhenom: original ordered 384 features"]
    manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    profiles: list[ReferenceProfile] = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def check_profiles(self):
        if len({row.gene_id for row in self.profiles}) != len(self.profiles):
            raise ValueError("Repeated reference identifiers")
        for row in self.profiles:
            unit_vector(row.embedding)
        return self


def unit_vector(vector):
    scale = max(map(abs, vector))
    if scale == 0:
        raise ValueError("Zero-length morphology vector")
    scaled = [value / scale for value in vector]
    length = hypot(*scaled)
    return [value / length for value in scaled]


def retrieve(query, bank, top_k):
    from math import fsum

    normalized = unit_vector(query)
    scored = []
    for profile in bank.profiles:
        contributions = [a * b for a, b in zip(normalized, unit_vector(profile.embedding), strict=True)]
        score = min(1.0, max(-1.0, fsum(contributions)))
        strongest = sorted(enumerate(contributions), key=lambda item: (-abs(item[1]), item[0]))[:5]
        scored.append((score, profile.gene_id, strongest))
    scored.sort(key=lambda row: (-row[0], row[1]))
    return [
        {"gene_id": gene, "score": score, "evidence_ids": [],
         "contributions": [{"dimension": index, "value": value} for index, value in strongest]}
        for score, gene, strongest in scored[:top_k]
    ]
