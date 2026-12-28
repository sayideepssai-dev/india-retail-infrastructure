"""Entity schema and semantic validation tests (synthetic records only)."""

from __future__ import annotations

import pytest

from factories import make_entity, run_validation
from iri import models


@pytest.mark.parametrize("entity_type", models.ENTITY_TYPES)
def test_minimal_entity_is_valid_for_every_entity_type(entity_type):
    local = f"TEST-{entity_type.upper()[:12]}-0001"
    entity = make_entity(
        entity_id=f"iri:{entity_type}:{local}",
        entity_type=entity_type,
        name=f"SYNTHETIC TEST {entity_type} (NOT REAL)",
    )
    report = run_validation(entities=[entity])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert report.entity_count == 1


def test_complete_entity_with_optional_fields_is_valid():
    entity = make_entity(
        state="Maharashtra",
        district="SYNTHETIC TEST DISTRICT",
        aliases=["SYNTHETIC ALIAS A", "SYNTHETIC ALIAS B"],
        description="Synthetic description used only in automated tests.",
        website="https://example.invalid/synthetic-entity",
        registration_identifier="SYNTHETIC-REG-0001",
        registration_authority="Synthetic Test Authority (Not Real)",
        date_last_verified="2025-01-02",
        tags=["synthetic", "test"],
        location={
            "address": "SYNTHETIC TEST ADDRESS",
            "latitude": 18.52,
            "longitude": 73.85,
            "verified": True,
        },
        attributes={"synthetic_flag": True},
    )
    report = run_validation(entities=[entity])
    assert report.ok(), [issue.format_text() for issue in report.issues]


@pytest.mark.parametrize("missing_field", ["id", "name", "entity_type", "verification_status", "evidence"])
def test_missing_required_field_reports_clear_error(missing_field):
    entity = make_entity()
    del entity[missing_field]
    report = run_validation(entities=[entity])
    assert not report.ok()
    assert any(
        issue.code == "ENTITY_SCHEMA_ERROR"
        and missing_field in issue.message
        and "$" in issue.location
        for issue in report.errors
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", "fpo:TEST-0001"),
        ("id", "iri:fpo:A"),
        ("name", "   "),
        ("entity_type", "unknown_type"),
        ("verification_status", "confirmed"),
        ("state", "Test State"),
        ("website", "ftp://example.invalid/synthetic"),
        ("tags", ["synthetic", "synthetic"]),
        ("unknown_top_level_field", "value"),
    ],
)
def test_invalid_field_values_are_rejected(field, value):
    entity = make_entity(**{field: value})
    report = run_validation(entities=[entity])
    assert not report.ok()
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" for issue in report.errors)


def test_id_type_segment_must_match_entity_type():
    entity = make_entity(entity_id="iri:fpo:TEST-0001", entity_type="manufacturer")
    report = run_validation(entities=[entity])
    assert any(issue.code == "ENTITY_ID_TYPE_MISMATCH" for issue in report.errors)


def test_registration_authority_requires_registration_identifier():
    entity = make_entity(registration_authority="Synthetic Test Authority (Not Real)")
    report = run_validation(entities=[entity])
    assert any(
        issue.code == "ENTITY_SCHEMA_ERROR" and "registration_identifier" in issue.message
        for issue in report.errors
    )


def test_registration_identifier_requires_registration_authority():
    entity = make_entity(registration_identifier="SYNTHETIC-REG-0001")
    report = run_validation(entities=[entity])
    assert any(
        issue.code == "ENTITY_SCHEMA_ERROR" and "registration_authority" in issue.message
        for issue in report.errors
    )


def test_coordinates_require_verified_location():
    entity = make_entity(location={"latitude": 18.52, "longitude": 73.85, "verified": False})
    report = run_validation(entities=[entity])
    assert any(issue.code == "LOCATION_UNVERIFIED" for issue in report.errors)


def test_location_without_coordinates_may_be_unverified():
    entity = make_entity(location={"address": "SYNTHETIC TEST ADDRESS", "verified": False})
    report = run_validation(entities=[entity])
    assert report.ok(), [issue.format_text() for issue in report.issues]


@pytest.mark.parametrize(
    "location",
    [
        {"latitude": 100, "longitude": 73.85, "verified": True},
        {"latitude": 18.52, "verified": True},
        {"latitude": 18.52, "longitude": 200, "verified": True},
        {"address": "SYNTHETIC TEST ADDRESS"},
    ],
)
def test_invalid_location_is_rejected(location):
    entity = make_entity(location=location)
    report = run_validation(entities=[entity])
    assert not report.ok()
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" for issue in report.errors)


def test_district_without_state_is_a_warning():
    entity = make_entity(district="SYNTHETIC TEST DISTRICT")
    report = run_validation(entities=[entity])
    assert report.ok()
    assert any(issue.code == "MISSING_STATE" and issue.severity == "warning" for issue in report.warnings)
