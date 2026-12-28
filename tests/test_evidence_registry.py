"""Standalone evidence registry and evidence reference tests (synthetic only)."""

from __future__ import annotations

import pytest

from factories import make_dataset, make_entity, make_evidence, make_relationship, make_standalone_evidence, run_validation


def test_standalone_evidence_record_is_valid():
    report = run_validation(evidence_records=[make_standalone_evidence()])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.evidence_count == 1


@pytest.mark.parametrize("missing_field", ["evidence_id", "source_url", "retrieval_date"])
def test_standalone_evidence_missing_required_field_is_rejected(missing_field):
    evidence = make_standalone_evidence()
    del evidence[missing_field]
    report = run_validation(evidence_records=[evidence])
    assert any(issue.code == "EVIDENCE_SCHEMA_ERROR" and missing_field in issue.message for issue in report.errors)


def test_invalid_evidence_id_pattern_is_rejected():
    report = run_validation(evidence_records=[make_standalone_evidence("ev:NOT-PREFIXED")])
    assert any(issue.code == "EVIDENCE_SCHEMA_ERROR" for issue in report.errors)


def test_duplicate_evidence_id_is_reported():
    first = make_standalone_evidence("iri:ev:TEST-0001")
    second = make_standalone_evidence("iri:ev:TEST-0001")
    report = run_validation(evidence_records=[first, second])
    errors = [issue for issue in report.errors if issue.code == "DUPLICATE_EVIDENCE_ID"]
    assert len(errors) == 1
    assert "first seen at" in errors[0].message


def test_entity_and_relationship_can_reference_standalone_evidence():
    entities = [make_entity("iri:fpo:TEST-0001", evidence_refs=["iri:ev:TEST-0001"])]
    relationships = [
        make_relationship(
            source_entity_id="iri:fpo:TEST-0001",
            target_entity_id="iri:retailer:TEST-0002",
            evidence_refs=["iri:ev:TEST-0001"],
        )
    ]
    entities.append(make_entity("iri:retailer:TEST-0002"))
    report = run_validation(
        entities=entities,
        relationships=relationships,
        evidence_records=[make_standalone_evidence()],
    )
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_missing_evidence_reference_is_reported():
    entity = make_entity("iri:fpo:TEST-0001", evidence_refs=["iri:ev:TEST-9999"])
    report = run_validation(entities=[entity])
    assert any(
        issue.code == "MISSING_EVIDENCE_REFERENCE" and "iri:ev:TEST-9999" in issue.message
        for issue in report.errors
    )


def test_relationship_missing_evidence_reference_is_reported():
    entities = [
        make_entity("iri:fpo:TEST-0001"),
        make_entity("iri:retailer:TEST-0002"),
    ]
    relationship = make_relationship(evidence_refs=["iri:ev:TEST-9999"])
    report = run_validation(entities=entities, relationships=[relationship])
    assert any(issue.code == "MISSING_EVIDENCE_REFERENCE" for issue in report.errors)


def test_invalid_evidence_refs_format_is_rejected():
    entity = make_entity(evidence_refs=["not-an-evidence-id"])
    report = run_validation(entities=[entity])
    assert any(
        issue.code == "ENTITY_SCHEMA_ERROR" and "$.evidence_refs[0]" in issue.location
        for issue in report.errors
    )


def test_embedded_evidence_can_carry_optional_evidence_id():
    entity = make_entity(evidence=[make_evidence(evidence_id="iri:ev:TEST-0001")])
    report = run_validation(entities=[entity], evidence_records=[make_standalone_evidence()])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_duplicate_embedded_evidence_id_within_record_is_reported():
    evidence = make_evidence(evidence_id="iri:ev:TEST-0001")
    entity = make_entity(evidence=[evidence, evidence])
    report = run_validation(entities=[entity])
    assert any(issue.code == "DUPLICATE_EVIDENCE_ID" for issue in report.errors)


def test_evidence_dataset_wrapper_is_valid():
    payload = make_dataset("evidence", records=[make_standalone_evidence()])
    assert payload["dataset_type"] == "evidence"
