"""Synthetic checks for the optional notebook toolchain."""

import importlib
import io
import zlib
from types import SimpleNamespace

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
pytest.importorskip("pandas")
pytest.importorskip("rarfile")
audit = importlib.import_module("cellscope.dataset_audit")


def test_projected_audit_and_optional_coverage(tmp_path):
    metadata_path = tmp_path / "metadata.csv"
    metadata_path.write_text(
        "well_id,treatment,perturbation_type,experiment_name,concentration,plate,smiles\n"
        "001,compound,COMPOUND,e,1,p,CCO\n"
        "002,gene,CRISPR,e,,p,\n"
        "003,EMPTY_control,CRISPR,e,,p,\n"
        "004,bad,COMPOUND,e,bad,p,invalid\n"
    )
    metadata, keys, summary = audit.load_metadata(metadata_path)
    assert set(keys.index) == {"001", "002", "003", "004"}
    assert summary["missing_by_column"]["concentration"] == 2
    embedding_path = tmp_path / "synthetic.parquet"
    pq.write_table(pa.table({
        "well_id": ["001", "001", "002", None, "unmatched"],
        "feature_0": [0.0, float("nan"), 1.0, None, 2.0],
        "feature_1": [0, 3, 5, 1, 2],
    }), embedding_path)
    shared, quality = audit.audit_embeddings(embedding_path, keys, batch_rows=2)
    assert shared == {"001", "002"}
    assert quality["raw_cardinality"] == "one:many"
    assert quality["raw_join_rows"] == 3
    assert quality["rows_with_invalid_features"] == 2
    assert quality["finite_all_zero_rows"] == 1
    assert quality["nonfinite_nonnull_feature_values"] == 1
    assert quality["null_feature_values"] == 1
    assert quality["metadata_only_wells"] == 2
    assert quality["embedding_only_wells"] == 1
    assert quality["dimensions"] == 2
    eda = audit.metadata_eda(metadata, "plate")
    assert eda["control_suffix_rows"] == 1
    assert eda["invalid_nonmissing_compound_concentrations"] == 1
    assert eda["dose_coverage"].loc["e", "compound"] == 1
    reference = tmp_path / "reference.csv"
    reference.write_text("treatment,gene_symbol\ncompound,gene\ncompound,absent\n")
    coverage = audit.reference_coverage(metadata, shared, reference, "treatment", "treatment")
    assert coverage["pairs_with_both_profiles"] == 1
    assert coverage["pairs_with_compound_profile"] == 2
    expected = audit.fingerprint(metadata_path)
    assert audit.fingerprint(metadata_path, expected["sha256"])["expected_match"]
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        audit.fingerprint(metadata_path, "0" * 64)


def test_rdkit_parses_authorized_column():
    pytest.importorskip("rdkit")
    pandas = importlib.import_module("pandas")
    metadata = pandas.DataFrame({"smiles": ["CCO", "CCO", "bad", None]})
    assert audit.smiles_quality(metadata, "smiles") == {
        "unique_nonmissing": 2, "valid": 1, "invalid": 1,
    }


def test_extraction_checks_member_integrity(tmp_path, monkeypatch):
    first = tmp_path / "first.rar"
    second = tmp_path / "second.rar"
    parquet = io.BytesIO()
    pq.write_table(pa.table({"well_id": ["01"], "feature_0": [1.0]}), parquet)
    payload = parquet.getvalue()
    member = SimpleNamespace(
        filename=f"nested/{audit.PARQUET_NAME}", file_size=len(payload),
        CRC=zlib.crc32(payload), is_file=lambda: True, is_symlink=lambda: False,
        needs_password=lambda: False,
    )

    class FakeArchive:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def volumelist(self):
            return [str(first), str(second)]

        def infolist(self):
            return [member]

        def open(self, entry):
            assert entry is member
            return io.BytesIO(payload)

    monkeypatch.setattr(audit.rarfile, "RarFile", lambda *args, **kwargs: FakeArchive())
    scratch = tmp_path / "scratch"
    assert audit.extract_embeddings(first, second, scratch, len(payload)).read_bytes() == payload
    member.CRC ^= 1
    with pytest.raises(ValueError, match="CRC"):
        audit.extract_embeddings(first, second, scratch, len(payload))
    member.filename = f"../{audit.PARQUET_NAME}"
    with pytest.raises(ValueError, match="Unsafe"):
        audit.extract_embeddings(first, second, scratch, len(payload))
    assert len(list(scratch.iterdir())) == 1
