"""Data-quality report command tests (synthetic records only)."""

from __future__ import annotations

import json
from pathlib import Path

from factories import make_dataset, make_entity, make_relationship, make_standalone_evidence, write_json
from iri.cli import main


def test_report_text_output_summarises_datasets(tmp_path: Path, capsys):
    write_json(
        tmp_path / "entities.json",
        make_dataset("entities", records=[
            make_entity("iri:fpo:TEST-0001"),
            make_entity("iri:retailer:TEST-0002", state="Maharashtra"),
        ]),
    )
    write_json(
        tmp_path / "relationships.json",
        make_dataset("relationships", records=[make_relationship()]),
    )
    write_json(
        tmp_path / "evidence.json",
        make_dataset("evidence", records=[make_standalone_evidence()]),
    )
    assert main(["report", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "2 entities, 1 relationships, 1 evidence records, 0 errors" in output
    assert "fpo=1, retailer=1" in output
    assert "supplies=1" in output


def test_report_json_output_has_quality_breakdown(tmp_path: Path, capsys):
    path = write_json(tmp_path / "entities.json", [make_entity("iri:fpo:TEST-0001")])
    assert main(["report", str(path), "--json"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["ok"] is True
    assert summary["entities_by_type"] == {"fpo": 1}
    assert summary["entities_by_status"] == {"verified": 1}
    assert summary["relationships_by_type"] == {}
    assert summary["evidence_records"] == 0


def test_report_returns_one_on_invalid_data(tmp_path: Path, capsys):
    broken = make_entity()
    del broken["name"]
    path = write_json(tmp_path / "entities.json", [broken])
    assert main(["report", str(path), "--json"]) == 1
    summary = json.loads(capsys.readouterr().out)
    assert summary["ok"] is False
    assert summary["errors"] >= 1
