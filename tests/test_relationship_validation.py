"""Relationship schema and semantic validation tests (synthetic records only)."""

from __future__ import annotations

import pytest

from factories import make_entity, make_relationship, run_validation
from iri import models


@pytest.mark.parametrize("relationship_type", models.RELATIONSHIP_TYPES)
def test_relationship_is_valid_for_every_relationship_type(relationship_type):
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    relationship = make_relationship(relationship_type=relationship_type)
    report = run_validation(entities=entities, relationships=[relationship])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.relationship_count == 1


def test_relationship_with_optional_fields_is_valid():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    relationship = make_relationship(
        product_or_category="SYNTHETIC TEST COMMODITY",
        start_date="2024-01-01",
        end_date="2024-12-31",
        notes="Synthetic relationship used only in automated tests.",
        tags=["synthetic", "test"],
        attributes={"synthetic_channel": "test"},
    )
    report = run_validation(entities=entities, relationships=[relationship])
    assert report.ok(), [issue.format_text() for issue in report.issues]


@pytest.mark.parametrize(
    "field",
    ["id", "relationship_type", "source_entity_id", "target_entity_id", "verification_status", "evidence"],
)
def test_missing_required_relationship_field_reports_clear_error(field):
    relationship = make_relationship()
    del relationship[field]
    report = run_validation(relationships=[relationship])
    assert not report.ok()
    assert any(issue.code == "RELATIONSHIP_SCHEMA_ERROR" and field in issue.message for issue in report.errors)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", "iri:fpo:TEST-0001"),
        ("relationship_type", "owns"),
        ("source_entity_id", "not-an-iri"),
        ("target_entity_id", "not-an-iri"),
        ("verification_status", "certain"),
        ("start_date", "2024/01/01"),
        ("end_date", "2024-13-01"),
        ("unknown_top_level_field", "value"),
    ],
)
def test_invalid_relationship_field_values_are_rejected(field, value):
    relationship = make_relationship(**{field: value})
    report = run_validation(relationships=[relationship])
    assert not report.ok()
    assert any(issue.code == "RELATIONSHIP_SCHEMA_ERROR" for issue in report.errors)


def test_self_relationship_is_rejected():
    entities = [make_entity("iri:fpo:TEST-0001", "fpo")]
    relationship = make_relationship(
        source_entity_id="iri:fpo:TEST-0001",
        target_entity_id="iri:fpo:TEST-0001",
    )
    report = run_validation(entities=entities, relationships=[relationship])
    assert any(issue.code == "SELF_RELATIONSHIP" for issue in report.errors)


def test_start_date_after_end_date_is_rejected():
    entities = [
        make_entity("iri:fpo:TEST-0001", "fpo"),
        make_entity("iri:retailer:TEST-0002", "retailer"),
    ]
    relationship = make_relationship(start_date="2025-06-01", end_date="2025-01-01")
    report = run_validation(entities=entities, relationships=[relationship])
    assert any(issue.code == "DATE_ORDER" for issue in report.errors)
