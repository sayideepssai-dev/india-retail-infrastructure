"""Dataset wrapper and input-format tests (synthetic records only)."""

from __future__ import annotations

import json
from pathlib import Path

from factories import make_dataset, make_entity, make_relationship, write_json
from iri.errors import ValidationReport
from iri.loader import load_bundle
from iri.validation import Validator


def _validate_paths(paths: list[Path]) -> ValidationReport:
    report = ValidationReport()
    bundle = load_bundle(paths, report)
    Validator().validate_bundle(bundle, report)
    return report


def test_valid_entity_dataset_wrapper(tmp_path: Path):
    entity = make_entity()
    payload = make_dataset("entities", records=[entity])
    path = write_json(tmp_path / "entities" / "synthetic.json", payload)
    report = _validate_paths([path])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.entity_count == 1


def test_valid_relationship_dataset_wrapper(tmp_path: Path):
    entities = [make_entity("iri:fpo:TEST-0001"), make_entity("iri:retailer:TEST-0002")]
    relationship = make_relationship()
    entity_path = write_json(tmp_path / "entities" / "synthetic.json", make_dataset("entities", records=entities))
    rel_path = write_json(
        tmp_path / "relationships" / "synthetic.json",
        make_dataset("relationships", records=[relationship]),
    )
    report = _validate_paths([tmp_path])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.relationship_count == 1
    assert entity_path.exists() and rel_path.exists()


def test_invalid_schema_version_is_rejected(tmp_path: Path):
    payload = make_dataset("entities", records=[])
    payload["schema_version"] = "9.9"
    path = write_json(tmp_path / "synthetic.json", payload)
    report = _validate_paths([path])
    assert any(
        issue.code == "DATASET_SCHEMA_ERROR" and "$.schema_version" in issue.location
        for issue in report.errors
    )


def test_missing_dataset_metadata_sources_is_rejected(tmp_path: Path):
    payload = make_dataset("entities", records=[make_entity()])
    del payload["metadata"]["sources"]
    path = write_json(tmp_path / "entities" / "synthetic.json", payload)
    report = _validate_paths([path])
    assert any("sources" in issue.message for issue in report.errors)


def test_empty_dataset_sources_with_records_is_a_warning(tmp_path: Path):
    payload = make_dataset("entities", records=[make_entity()], sources=[])
    path = write_json(tmp_path / "entities" / "synthetic.json", payload)
    report = _validate_paths([path])
    assert report.ok()
    assert any(issue.code == "DATASET_PROVENANCE" for issue in report.warnings)


def test_bare_array_of_entities_is_supported(tmp_path: Path):
    path = write_json(tmp_path / "entities" / "synthetic.json", [make_entity()])
    report = _validate_paths([path])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.entity_count == 1


def test_bare_array_of_relationships_is_supported(tmp_path: Path):
    rel = make_relationship()
    entities = [make_entity("iri:fpo:TEST-0001"), make_entity("iri:retailer:TEST-0002")]
    write_json(tmp_path / "entities" / "synthetic.json", entities)
    path = write_json(tmp_path / "relationships" / "synthetic.json", [rel])
    report = _validate_paths([tmp_path])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_single_record_object_is_supported(tmp_path: Path):
    path = write_json(tmp_path / "entities" / "synthetic.json", make_entity())
    report = _validate_paths([path])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.entity_count == 1


def test_unknown_dataset_type_is_reported(tmp_path: Path):
    payload = make_dataset("entities", records=[])
    payload["dataset_type"] = "invoices"
    path = write_json(tmp_path / "synthetic.json", payload)
    report = _validate_paths([path])
    assert any(issue.code == "INVALID_DATASET_TYPE" for issue in report.errors)


def test_empty_dataset_is_valid(tmp_path: Path):
    path = write_json(tmp_path / "entities" / "empty.json", make_dataset("entities", records=[], sources=[]))
    report = _validate_paths([path])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.entity_count == 0


def test_malformed_json_raises_dataset_load_error(tmp_path: Path):
    path = tmp_path / "synthetic.json"
    path.write_text("{not valid json", encoding="utf-8")
    try:
        _validate_paths([path])
    except Exception as exc:
        assert "Cannot read data file" in str(exc)
    else:
        raise AssertionError("Expected DatasetLoadError for malformed JSON")


def test_dataset_record_order_is_deterministic(tmp_path: Path):
    files = [
        write_json(tmp_path / "b.json", [make_entity("iri:fpo:TEST-0002", entity_type="fpo")]),
        write_json(tmp_path / "a.json", [make_entity("iri:fpo:TEST-0001", entity_type="fpo")]),
    ]
    report = ValidationReport()
    bundle = load_bundle(files, report)
    assert [item.record["id"] for item in bundle.entities] == ["iri:fpo:TEST-0001", "iri:fpo:TEST-0002"]


def test_bare_array_classification_uses_first_classifiable_record(tmp_path: Path):
    path = write_json(tmp_path / "mixed.json", [{}, make_entity("iri:fpo:TEST-0001")])
    report = _validate_paths([path])
    assert report.entity_count == 2
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" and "[0]" in issue.location for issue in report.errors)
    assert not any(issue.code == "UNKNOWN_RECORD_KIND" for issue in report.errors)


def test_bare_array_reports_every_unclassifiable_record(tmp_path: Path):
    path = write_json(tmp_path / "mixed.json", [{}, {"name": "SYNTHETIC TEST (NOT REAL)"}])
    report = _validate_paths([path])
    unknown = [issue for issue in report.errors if issue.code == "UNKNOWN_RECORD_KIND"]
    assert len(unknown) == 2
    assert {issue.location.split("[")[1].split("]")[0] for issue in unknown} == {"0", "1"}


def test_json_file_contains_no_fabricated_real_world_claims(tmp_path: Path):
    """Guard that helper output carries synthetic labelling and .invalid URLs."""
    path = write_json(tmp_path / "synthetic.json", make_dataset("entities", records=[make_entity()]))
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert "SYNTHETIC" in payload["records"][0]["name"]
    assert payload["records"][0]["evidence"][0]["source_url"].endswith(".invalid/synthetic-test-source")
