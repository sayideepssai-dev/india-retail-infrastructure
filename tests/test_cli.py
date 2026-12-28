"""CLI tests and repository data-integrity guard (synthetic records only)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from factories import make_dataset, make_entity, make_relationship, make_standalone_evidence, write_json
from iri import cli, loader
from iri.cli import main
from iri.models import SCHEMA_VERSION

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_version_command(capsys):
    assert main(["version"]) == 0
    assert SCHEMA_VERSION in capsys.readouterr().out


def test_check_schemas_command(capsys):
    assert main(["check-schemas"]) == 0
    assert "Schema check passed" in capsys.readouterr().out


def test_validate_default_data_directory_passes(capsys):
    assert main(["validate"]) == 0
    assert "Validation passed" in capsys.readouterr().out


def test_validate_valid_synthetic_datasets_returns_zero(tmp_path: Path, capsys):
    entities = [make_entity("iri:fpo:TEST-0001"), make_entity("iri:retailer:TEST-0002")]
    write_json(tmp_path / "entities.json", make_dataset("entities", records=entities))
    write_json(tmp_path / "relationships.json", make_dataset("relationships", records=[make_relationship()]))
    assert main(["validate", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "2 entities, 1 relationships, 0 evidence records, 0 errors" in output


def test_validate_reports_clear_errors_and_returns_one(tmp_path: Path, capsys):
    broken = make_entity()
    del broken["name"]
    path = write_json(tmp_path / "entities.json", [broken])
    assert main(["validate", str(path)]) == 1
    output = capsys.readouterr().out
    assert "ENTITY_SCHEMA_ERROR" in output
    assert "name" in output
    assert str(path) in output
    assert "Validation failed" in output


def test_validate_json_output(tmp_path: Path, capsys):
    path = write_json(tmp_path / "entities.json", [make_entity()])
    assert main(["validate", str(path), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True
    assert report["entities"] == 1
    assert report["relationships"] == 0
    assert report["issues"] == []


def test_validate_strict_treats_warnings_as_errors(tmp_path: Path, capsys):
    entity = make_entity(district="SYNTHETIC TEST DISTRICT")
    path = write_json(tmp_path / "entities.json", [entity])
    assert main(["validate", str(path)]) == 0
    assert main(["validate", str(path), "--strict"]) == 1
    assert "MISSING_STATE" in capsys.readouterr().out


def test_validate_explicit_kind_flags(tmp_path: Path, capsys):
    entity_path = write_json(tmp_path / "records_a.json", [make_entity("iri:fpo:TEST-0001")])
    rel_path = write_json(
        tmp_path / "records_b.json",
        [make_relationship(source_entity_id="iri:fpo:TEST-0001", target_entity_id="iri:fpo:TEST-0001")],
    )
    # Self-reference error proves the relationship file was classified and checked.
    assert main([
        "validate",
        "--entities", str(entity_path),
        "--relationships", str(rel_path),
    ]) == 1
    assert "SELF_RELATIONSHIP" in capsys.readouterr().out


def test_validate_deduplicates_overlapping_explicit_paths(tmp_path: Path, capsys):
    path = write_json(tmp_path / "entities.json", [make_entity()])
    assert main(["validate", str(path), "--entities", str(path)]) == 0
    assert "1 entities, 0 relationships, 0 evidence records, 0 errors" in capsys.readouterr().out


def test_validate_missing_path_returns_two(tmp_path: Path, capsys):
    assert main(["validate", str(tmp_path / "does-not-exist.json")]) == 2
    assert "LOAD_ERROR" in capsys.readouterr().err


def test_validate_malformed_json_returns_two(tmp_path: Path):
    path = tmp_path / "broken.json"
    path.write_text("{broken", encoding="utf-8")
    assert main(["validate", str(path)]) == 2


def test_validate_explicit_evidence_flag(tmp_path: Path, capsys):
    evidence_path = write_json(tmp_path / "sources.json", [make_standalone_evidence()])
    entity_path = write_json(
        tmp_path / "records_a.json",
        [make_entity("iri:fpo:TEST-0001", evidence_refs=["iri:ev:TEST-0001"])],
    )
    assert main([
        "validate",
        "--entities", str(entity_path),
        "--evidence", str(evidence_path),
    ]) == 0
    assert "1 evidence records" in capsys.readouterr().out


def test_canonical_module_entry_point(capsys):
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-m", "india_retail_infrastructure", "validate", "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["ok"] is True


def test_data_directory_ships_no_factual_records():
    """Version 0.1 must not contain invented entities, relationships or sources."""
    data_dir = REPO_ROOT / "data"
    assert data_dir.is_dir()
    assert not list(data_dir.rglob("*.json")), "data/ must not contain sample or fabricated records"
    assert (data_dir / "entities").is_dir()
    assert (data_dir / "relationships").is_dir()
    assert (data_dir / "evidence").is_dir()


def test_check_schemas_detects_unresolved_external_ref_fragment(monkeypatch, capsys):
    documents = loader.load_schema_documents()
    documents["urn:iri:schemas:entity:v0.1"]["properties"]["name"]["$ref"] = (
        "urn:iri:schemas:common:v0.1#/$defs/does_not_exist"
    )
    fake_load = lambda *args, **kwargs: documents
    monkeypatch.setattr(loader, "load_schema_documents", fake_load)
    monkeypatch.setattr(cli, "load_schema_documents", fake_load)
    assert main(["check-schemas"]) == 1
    assert "unresolved $ref" in capsys.readouterr().out


def test_check_schemas_returns_two_on_schema_load_error(monkeypatch, capsys):
    def fail_load(*args, **kwargs):
        raise loader.DatasetLoadError("schemas missing")

    monkeypatch.setattr(loader, "load_schema_documents", fail_load)
    monkeypatch.setattr(cli, "load_schema_documents", fail_load)
    assert main(["check-schemas"]) == 2
    assert "SCHEMA_LOAD_ERROR" in capsys.readouterr().err
