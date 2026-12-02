"""Validated internal serving payload for a parity-checked KNN replay."""

from typing import Literal

import numpy as np
from chemical_knn import validate_arrays
from pydantic import BaseModel, Field, model_validator


class NeighborRecord(BaseModel):
    structural_group: str
    canonical_structure: str


class FingerprintBank(BaseModel):
    checkpoint_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    splits_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    scorer_source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    parity_validation: Literal[True]
    parity_test: Literal[True]
    k: int = Field(ge=1, le=277)
    weighting: Literal["uniform_mean", "similarity_mean", "similarity_sum"]
    tie_break: Literal["argsort_reverse", "row_ascending", "include_kth_ties"]
    chirality: bool
    gene_ids: list[str] = Field(min_length=734, max_length=734)
    train_rows: list[NeighborRecord] = Field(min_length=277, max_length=277)
    fingerprints: list[str] = Field(min_length=277, max_length=277)
    positives: list[list[int]] = Field(min_length=277, max_length=277)

    def arrays(self):
        return np.unpackbits(np.array([list(bytes.fromhex(row)) for row in self.fingerprints], dtype=np.uint8), axis=1).astype(bool), np.asarray(self.positives)

    @model_validator(mode="after")
    def validate_bank(self):
        if (len(set(self.gene_ids)) != len(self.gene_ids) or not all(self.gene_ids)
                or len({row.structural_group for row in self.train_rows}) != len(self.train_rows)
                or any(len(row) != 512 for row in self.fingerprints)
                or any(len(row) != 734 for row in self.positives)):
            raise ValueError("Invalid checkpoint axes.")
        validate_arrays(*self.arrays())
        return self


class KNNBank(FingerprintBank):
    reviewed_positives_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class HistoricalQuery(BaseModel):
    fingerprint: str = Field(pattern=r"^[0-9a-f]{512}$")
    ignored_columns: list[int]
    split: Literal["validation", "test"]
    ordinal: int = Field(ge=0, le=63)
    archived_top10_columns: list[int] = Field(max_length=10)


class HistoricalKNNBank(FingerprintBank):
    label_policy: Literal["historical_rule_based_ic50"]
    replay_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    historical_labels_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    parity_saved_test_top10: Literal[True]
    gene_tie_break: Literal["numpy_argsort"]
    k: Literal[10]
    weighting: Literal["similarity_sum"]
    queries: dict[str, HistoricalQuery] = Field(min_length=124, max_length=124)

    @model_validator(mode="after")
    def frozen_queries(self):
        if sum(row.split == "validation" for row in self.queries.values()) != 64 or any(
            len(row.archived_top10_columns) != (10 if row.split == "test" else 0)
            or len(set(row.archived_top10_columns)) != len(row.archived_top10_columns)
            or bool(set(row.archived_top10_columns) & set(row.ignored_columns))
            or any(not 0 <= i < len(self.gene_ids) for i in row.archived_top10_columns)
            or len(set(row.ignored_columns)) != len(row.ignored_columns)
            or any(not 0 <= i < len(self.gene_ids) for i in row.ignored_columns)
            for row in self.queries.values()
        ):
            raise ValueError("Historical replay query axes or masks are invalid.")
        for split, size in (("validation", 64), ("test", 60)):
            if sorted(row.ordinal for row in self.queries.values() if row.split == split) != list(range(size)):
                raise ValueError("Historical query batch order is invalid.")
        return self
    radius: Literal[2]
    fp_size: Literal[2048]
    tie_break: Literal["include_kth_ties"]
