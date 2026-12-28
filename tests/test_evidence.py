"""Evidence completeness and verification-status consistency tests."""

from __future__ import annotations

from datetime import date

import pytest

from factories import make_entity, make_evidence, make_relationship, run_validation
from iri.models import VERIFICATION_STATUSES


def test_empty_evidence_list_is_rejected():
    report = run_validation(entities=[make_entity(evidence=[])])
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" and "evidence" in issue.message for issue in report.errors)


@pytest.mark.parametrize(
    "field",
    [
        "source_title",
        "source_url",
        "publishing_organisation",
        "retrieval_date",
        "evidence_type",
        "verification_status",
    ],
)
def test_missing_required_evidence_field_is_rejected(field):
    evidence = make_evidence()
    del evidence[field]
    report = run_validation(entities=[make_entity(evidence=[evidence])])
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" and field in issue.message for issue in report.errors)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_title", "  "),
        ("source_url", "ftp://example.invalid/synthetic"),
        ("source_url", "example.invalid/synthetic"),
        ("publishing_organisation", " "),
        ("publication_date", "2025-1-1"),
        ("retrieval_date", "not-a-date"),
        ("evidence_type", "guess"),
        ("verification_status", "confirmed"),
        ("notes", "   "),
        ("extra_field", "unexpected"),
    ],
)
def test_invalid_evidence_field_is_rejected(field, value):
    evidence = make_evidence(**{field: value})
    report = run_validation(entities=[make_entity(evidence=[evidence])])
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" for issue in report.errors)


def test_evidence_without_optional_publication_date_and_notes_is_valid():
    evidence = make_evidence()
    del evidence["publication_date"]
    del evidence["notes"]
    report = run_validation(entities=[make_entity(evidence=[evidence])])
    assert report.ok(), [issue.format_text() for issue in report.issues]


@pytest.mark.parametrize("status", VERIFICATION_STATUSES)
def test_all_verification_statuses_are_accepted_with_matching_evidence(status):
    report = run_validation(
        entities=[make_entity(verification_status=status, evidence=[make_evidence(verification_status=status)])]
    )
    assert report.ok(), [issue.format_text() for issue in report.issues]


@pytest.mark.parametrize("weak_status", ["reported", "unverified", "disputed", "historical"])
def test_verified_record_cannot_rely_only_on_reported_evidence(weak_status):
    entity = make_entity(verification_status="verified", evidence=[make_evidence(verification_status=weak_status)])
    report = run_validation(entities=[entity])
    assert any(issue.code == "EVIDENCE_CONFLICT" for issue in report.errors)
    assert "cannot substantiate a verified claim" in report.errors[0].message


def test_verified_record_with_one_verified_and_one_reported_evidence_is_valid():
    entity = make_entity(
        verification_status="verified",
        evidence=[
            make_evidence(verification_status="reported"),
            make_evidence(verification_status="verified"),
        ],
    )
    report = run_validation(entities=[entity])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_reported_record_with_only_verified_evidence_raises_review_warning():
    entity = make_entity(verification_status="reported", evidence=[make_evidence(verification_status="verified")])
    report = run_validation(entities=[entity])
    assert report.ok()
    assert any(issue.code == "EVIDENCE_REVIEW" and issue.severity == "warning" for issue in report.warnings)


def test_disputed_record_without_notes_raises_warning():
    entity = make_entity(verification_status="disputed", evidence=[make_evidence(verification_status="disputed")])
    entity["evidence"][0].pop("notes", None)
    report = run_validation(entities=[entity])
    assert report.ok()
    assert any(issue.code == "DISPUTE_UNEXPLAINED" and issue.severity == "warning" for issue in report.warnings)


def test_future_retrieval_date_is_rejected():
    evidence = make_evidence(retrieval_date="2099-01-01", publication_date="2099-01-01")
    report = run_validation(entities=[make_entity(evidence=[evidence])], today=date(2026, 1, 1))
    assert any(issue.code == "EVIDENCE_DATE" and "future" in issue.message for issue in report.errors)


def test_publication_date_after_retrieval_date_is_rejected():
    evidence = make_evidence(publication_date="2025-05-01", retrieval_date="2025-01-02")
    report = run_validation(entities=[make_entity(evidence=[evidence])], today=date(2026, 1, 1))
    assert any(issue.code == "EVIDENCE_DATE" and "later than retrieval_date" in issue.message for issue in report.errors)


def test_future_date_last_verified_is_rejected():
    entity = make_entity(date_last_verified="2099-01-01")
    relationship = make_relationship(date_last_verified="2099-01-01")
    report = run_validation(
        entities=[entity],
        relationships=[relationship],
        today=date(2026, 1, 1),
    )
    errors = [issue for issue in report.errors if issue.code == "DATE_FUTURE"]
    assert len(errors) == 2


def test_dataset_level_source_is_validated():
    evidence = make_evidence(publication_date="2025-05-01", retrieval_date="2025-01-02")
    report = run_validation(dataset_sources=[("SYNTHETIC-DATASET.json metadata.sources[0]", evidence)])
    assert any(issue.code == "EVIDENCE_DATE" for issue in report.errors)


def test_dataset_level_source_schema_error_is_reported():
    broken = make_evidence()
    del broken["publishing_organisation"]
    report = run_validation(dataset_sources=[("SYNTHETIC-DATASET.json metadata.sources[0]", broken)])
    assert any(issue.code == "DATASET_SOURCE_SCHEMA_ERROR" for issue in report.errors)


@pytest.mark.parametrize(
    "bad_url",
    [
        "https://example.invalid/a b",
        "https://exa mple.invalid/synthetic",
        "https://example.invalid:99999/synthetic",
        "https://",
        "http://example.invalid/\x00bad",
    ],
)
def test_malformed_http_urls_are_rejected_without_optional_dependencies(bad_url):
    report = run_validation(entities=[make_entity(evidence=[make_evidence(source_url=bad_url)])])
    assert any(issue.code == "ENTITY_SCHEMA_ERROR" and "$.evidence[0].source_url" in issue.location for issue in report.errors)


@pytest.mark.parametrize(
    "good_url",
    [
        "https://example.invalid/synthetic-test-source",
        "http://localhost:8080/synthetic-test-source?ref=1#entry",
    ],
)
def test_valid_http_urls_are_accepted(good_url):
    report = run_validation(entities=[make_entity(website=good_url, evidence=[make_evidence(source_url=good_url)])])
    assert report.ok(), [issue.format_text() for issue in report.issues]


def test_disputed_entity_explained_in_description_has_no_warning():
    evidence = make_evidence(verification_status="disputed")
    evidence.pop("notes", None)
    entity = make_entity(
        verification_status="disputed",
        description="SYNTHETIC TEST: explains the conflicting synthetic sources.",
        evidence=[evidence],
    )
    report = run_validation(entities=[entity])
    assert report.ok(), [issue.format_text() for issue in report.issues]
    assert not any(issue.code == "DISPUTE_UNEXPLAINED" for issue in report.warnings)
