"""Referential-integrity checks between relationships and entities."""

from __future__ import annotations

from factories import make_entity, make_relationship, run_validation


def test_relationship_references_valid_entities():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    report = run_validation(entities=entities, relationships=[make_relationship()])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_missing_source_entity_is_reported():
    entities = [make_entity("iri:retailer:TEST-0002", "retailer")]
    report = run_validation(entities=entities, relationships=[make_relationship()])
    assert any(
        issue.code == "MISSING_ENTITY_REFERENCE"
        and "source_entity_id 'iri:fpo:TEST-0001'" in issue.message
        for issue in report.errors
    )


def test_missing_target_entity_is_reported():
    entities = [make_entity("iri:fpo:TEST-0001", "fpo")]
    report = run_validation(entities=entities, relationships=[make_relationship()])
    assert any(
        issue.code == "MISSING_ENTITY_REFERENCE"
        and "target_entity_id 'iri:retailer:TEST-0002'" in issue.message
        for issue in report.errors
    )


def test_both_missing_references_are_reported():
    relationship = make_relationship(
        source_entity_id="iri:fpo:TEST-0091",
        target_entity_id="iri:retailer:TEST-0092",
    )
    report = run_validation(relationships=[relationship])
    assert len([issue for issue in report.errors if issue.code == "MISSING_ENTITY_REFERENCE"]) == 2


def test_reported_relationship_status_is_preserved_distinct_from_verified():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    relationship = make_relationship(
        verification_status="reported",
        evidence=[{
            "source_title": "SYNTHETIC TEST NEWS ITEM - NOT REAL",
            "source_url": "https://example.invalid/synthetic-news",
            "publishing_organisation": "Synthetic Test Publisher (Not Real)",
            "retrieval_date": "2025-01-02",
            "evidence_type": "news_report",
            "verification_status": "reported",
        }],
    )
    report = run_validation(entities=entities, relationships=[relationship])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert relationship["verification_status"] == "reported"
