"""CPU-only feasibility checks for user-supplied RxRx3-core artifacts."""

import csv
import hashlib
import re
import shutil
import tempfile
import zlib
from collections import Counter
from pathlib import Path, PurePosixPath

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import rarfile

from cellscope.audit import REQUIRED_FIELDS

CHUNK_BYTES = 1024 * 1024
PARQUET_NAME = "OpenPhenom_rxrx3_core_embeddings.parquet"


def fingerprint(path, expected=None):
    """Measure local bytes and optionally compare an independently trusted digest."""
    if not path.is_file():
        raise FileNotFoundError(path)
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK_BYTES):
            digest.update(chunk)
            size += len(chunk)
    if not size:
        raise ValueError(f"Empty file: {path.name}")
    actual = digest.hexdigest()
    if expected is not None and actual != expected.lower():
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return {"bytes": size, "sha256": actual, "expected_match": expected is not None}


def extract_embeddings(first, second, scratch, max_bytes):
    """Stream the one allowed member into a new local file and check size and CRC."""
    scratch.mkdir(parents=True, exist_ok=True)
    with rarfile.RarFile(first, crc_check=True, errors="strict") as archive:
        if [Path(volume).resolve() for volume in archive.volumelist()] != [
            first.resolve(), second.resolve()
        ]:
            raise ValueError("RAR volume list does not match the two supplied parts")
        candidates = [
            item for item in archive.infolist()
            if PurePosixPath(item.filename.replace("\\", "/")).name == PARQUET_NAME
        ]
        if len(candidates) != 1:
            raise ValueError("Expected exactly one embedding Parquet member")
        member = candidates[0]
        name = PurePosixPath(member.filename)
        if (
            not member.is_file() or member.is_symlink()
            or getattr(member, "file_redir", None)
            or member.needs_password()
            or name.is_absolute() or ".." in name.parts
            or re.fullmatch(r"[A-Za-z0-9_. /-]+", member.filename) is None
        ):
            raise ValueError("Unsafe or unsupported embedding archive member")
        free = shutil.disk_usage(scratch).free
        if not 0 < member.file_size <= min(max_bytes, free - 256 * CHUNK_BYTES):
            raise ValueError("Declared Parquet size exceeds scratch budget or disk headroom")
        with tempfile.TemporaryDirectory(dir=scratch, prefix="extract-") as staging:
            partial = Path(staging) / PARQUET_NAME
            bytes_written = crc = 0
            with archive.open(member) as source, partial.open("xb") as target:
                while block := source.read(CHUNK_BYTES):
                    bytes_written += len(block)
                    if bytes_written > member.file_size:
                        raise ValueError("RAR member exceeded its declared size")
                    crc = zlib.crc32(block, crc)
                    target.write(block)
            if bytes_written != member.file_size or crc != member.CRC:
                raise ValueError("RAR member size or CRC verification failed")
            with pq.ParquetFile(partial) as parquet:
                if parquet.metadata.num_rows == 0:
                    raise ValueError("Parquet member contains no rows")
            destination_dir = Path(tempfile.mkdtemp(dir=scratch, prefix="verified-"))
            return partial.rename(destination_dir / PARQUET_NAME)


def load_metadata(path):
    """Preserve literal strings and audit missing values, duplicates and keys."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if len(header) != len(set(header)):
            raise ValueError("Duplicate metadata column names")
        for row in reader:
            if row and len(row) != len(header):
                raise ValueError(f"Metadata column count mismatch at line {reader.line_num}")
    metadata = pd.read_csv(path, dtype="string", keep_default_na=False)
    missing = REQUIRED_FIELDS.difference(metadata.columns)
    if missing or metadata.empty:
        raise ValueError(f"Missing required metadata columns or rows: {sorted(missing)}")
    metadata = metadata.replace(r"^\s*$", pd.NA, regex=True)
    counts = metadata["well_id"].value_counts()
    summary = {
        "rows": len(metadata),
        "columns": list(metadata.columns),
        "missing_by_column": metadata.isna().sum().astype(int).to_dict(),
        "duplicate_full_rows": int(metadata.duplicated().sum()),
        "duplicate_well_keys": int(counts.gt(1).sum()),
    }
    return metadata, counts, summary


def audit_embeddings(path, metadata_wells, batch_rows=1024):
    """Scan projected numeric features and well keys without loading the matrix."""
    if batch_rows < 1:
        raise ValueError("batch_rows must be positive")
    wells = Counter()
    missing_keys = null_values = nonfinite = zero_rows = bad_rows = rows = 0
    max_batch_bytes = 0
    with pq.ParquetFile(path) as parquet:
        schema = parquet.schema_arrow
        features = [field for field in schema if field.name.startswith("feature_")]
        if (
            len(set(schema.names)) != len(schema)
            or schema.names.count("well_id") != 1
            or not (pa.types.is_string(schema.field("well_id").type)
                    or pa.types.is_large_string(schema.field("well_id").type))
            or not features
            or any(not (pa.types.is_floating(f.type) or pa.types.is_integer(f.type))
                   for f in features)
        ):
            raise ValueError("Expected a string well_id and numeric feature_* columns")
        for batch in parquet.iter_batches(
            batch_size=batch_rows, columns=["well_id", *(field.name for field in features)],
            use_threads=False,
        ):
            counts = Counter(batch.column(0).to_pylist())
            missing_keys += sum(counts.pop(key) for key in list(counts) if not key or not key.strip())
            wells.update(counts)
            valid = np.ones(batch.num_rows, dtype=bool)
            zero = np.ones(batch.num_rows, dtype=bool)
            for column in batch.columns[1:]:
                values = column.to_numpy(zero_copy_only=False)
                finite = np.isfinite(values)
                null_values += column.null_count
                nonfinite += int((~finite).sum()) - column.null_count
                valid &= finite
                zero &= values == 0
            bad_rows += int((~valid).sum())
            zero_rows += int((valid & zero).sum())
            rows += batch.num_rows
            max_batch_bytes = max(max_batch_bytes, batch.nbytes)
        footer_rows = parquet.metadata.num_rows
        row_groups = parquet.num_row_groups
    if not rows or rows != footer_rows:
        raise ValueError("Unexpected embedding row count")
    shared = set(metadata_wells.index).intersection(wells)
    metadata_unique = metadata_wells.le(1).all()
    repeated = sum(count > 1 for count in wells.values())
    summary = {
        "rows": rows, "row_groups": row_groups, "dimensions": len(features),
        "missing_embedding_well_rows": missing_keys, "repeated_embedding_wells": repeated,
        "shared_wells": len(shared),
        "metadata_only_wells": len(metadata_wells) - len(shared),
        "embedding_only_wells": len(wells) - len(shared),
        "raw_join_rows": sum(int(metadata_wells[key]) * wells[key] for key in shared),
        "metadata_unique": bool(metadata_unique),
        "raw_cardinality": f"{'one' if metadata_unique else 'many'}:{'many' if repeated else 'one'}",
        "null_feature_values": null_values, "nonfinite_nonnull_feature_values": nonfinite,
        "rows_with_invalid_features": bad_rows, "finite_all_zero_rows": zero_rows,
        "max_projected_arrow_batch_bytes": max_batch_bytes,
        "dense_float32_bytes": 4 * rows * len(features),
    }
    return shared, summary


def metadata_eda(metadata, plate_col=None):
    """Summarize reported treatments and concentration coverage by experiment."""
    if plate_col is not None and plate_col not in metadata:
        raise ValueError(f"Configured plate column absent: {plate_col}")
    treatment = metadata["treatment"]
    control = treatment.str.endswith("_control", na=False)
    compound = metadata["perturbation_type"].eq("COMPOUND").fillna(False) & ~control
    gene = metadata["perturbation_type"].eq("CRISPR").fillna(False) & ~control
    numeric = pd.to_numeric(metadata["concentration"], errors="coerce").astype(float)
    valid = pd.Series(np.isfinite(numeric) & (numeric >= 0), index=metadata.index)
    dose = metadata.loc[compound & valid, ["experiment_name", "treatment"]].assign(
        reported_concentration=numeric[compound & valid]
    )
    batch_cols = ["experiment_name"] + ([plate_col] if plate_col else [])
    groups = metadata.assign(control_suffix=control).groupby(batch_cols, dropna=False)
    return {
        "perturbation_well_counts": metadata["perturbation_type"].value_counts(dropna=False),
        "compound_raw_treatments": int(treatment[compound].nunique()),
        "crispr_raw_treatments": int(treatment[gene].nunique()),
        "control_suffix_rows": int(control.sum()),
        "empty_control_rows": int(treatment.eq("EMPTY_control").sum()),
        "invalid_nonmissing_compound_concentrations": int(
            (compound & metadata["concentration"].notna() & ~valid).sum()
        ),
        "missing_compound_concentrations": int((compound & metadata["concentration"].isna()).sum()),
        "batch_coverage": groups["control_suffix"].agg(wells="size", suffix_controls="sum"),
        "dose_counts": dose.groupby(
            ["experiment_name", "treatment", "reported_concentration"], dropna=False
        ).size(),
        "dose_coverage": dose.groupby(
            ["experiment_name", "treatment"], dropna=False
        )["reported_concentration"].nunique(),
    }


def smiles_quality(metadata, smiles_col):
    """Count sanitized RDKit parses for a user-confirmed structure column."""
    from rdkit import Chem, rdBase

    smiles = metadata[smiles_col].dropna().unique()
    with rdBase.BlockLogs():
        valid = sum(Chem.MolFromSmiles(value) is not None for value in smiles)
    return {"unique_nonmissing": len(smiles), "valid": valid, "invalid": len(smiles) - valid}


def reference_coverage(metadata, shared, reference_path, compound_col, gene_col):
    """Measure exact identifier coverage for approved references without labels."""
    reference = pd.read_csv(reference_path, dtype="string", keep_default_na=False)
    pairs = reference[["treatment", "gene_symbol"]].replace(r"^\s*$", pd.NA, regex=True)
    complete = pairs.dropna().drop_duplicates()
    profiles = metadata[metadata["well_id"].isin(shared)]
    profiles = profiles[~profiles["treatment"].str.endswith("_control", na=False)]
    compounds = profiles.loc[profiles["perturbation_type"].eq("COMPOUND"), compound_col]
    genes = profiles.loc[profiles["perturbation_type"].eq("CRISPR"), gene_col]
    compound_match = complete["treatment"].isin(compounds.dropna().unique())
    gene_match = complete["gene_symbol"].isin(genes.dropna().unique())
    return {
        "reference_rows": len(reference),
        "incomplete_reference_rows": len(reference) - len(pairs.dropna()),
        "distinct_complete_reference_pairs": len(complete),
        "pairs_with_compound_profile": int(compound_match.sum()),
        "pairs_with_gene_profile": int(gene_match.sum()),
        "pairs_with_both_profiles": int((compound_match & gene_match).sum()),
    }
