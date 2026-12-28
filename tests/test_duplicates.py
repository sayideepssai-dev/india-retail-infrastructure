"""Duplicate identifier and duplicate claim detection."""

from __future__ import annotations

from factories import make_entity, make_relationship, run_validation


def test_duplicate_entity_id_is_reported_with_first_location():
    first = make_entity("iri:fpo:TEST-0001", name="SYNTHETIC TEST A (NOT REAL)")
    second = make_entity("iri:fpo:TEST-0001", name="SYNTHETIC TEST B (NOT REAL)")
    report = run_validation(entities=[first, second])
    errors = [issue for issue in report.errors if issue.code == "DUPLICATE_ENTITY_ID"]
    assert len(errors) == 1
    assert "first seen at" in errors[0].message
    assert "SYNTHETIC-TEST-ENTITIES.json[0]" in errors[0].message


def test_duplicate_relationship_id_is_reported():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    first = make_relationship(rel_id="iri:rel:TEST-0001")
    second = make_relationship(rel_id="iri:rel:TEST-0001", notes="SYNTHETIC TEST DUPLICATE")
    report = run_validation(entities=entities, relationships=[first, second])
    assert len([issue for issue in report.errors if issue.code == "DUPLICATE_RELATIONSHIP_ID"]) == 1


def test_distinct_ids_with_same_name_are_not_flagged_as_duplicate_ids():
    first = make_entity("iri:fpo:TEST-0001", name="SYNTHETIC TEST SAME NAME (NOT REAL)")
    second = make_entity("iri:fpo:TEST-0002", name="SYNTHETIC TEST SAME NAME (NOT REAL)")
    report = run_validation(entities=[first, second])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_repeated_relationship_claim_with_distinct_ids_is_a_warning():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    first = make_relationship(rel_id="iri:rel:TEST-0001")
    second = make_relationship(rel_id="iri:rel:TEST-0002")
    report = run_validation(entities=entities, relationships=[first, second])
    assert report.ok()
    assert len([issue for issue in report.warnings if issue.code == "DUPLICATE_CLAIM"]) == 1
