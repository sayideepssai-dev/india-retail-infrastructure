"""Schema, referential-integrity, duplicate and evidence-completeness validation."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry

from iri.errors import ValidationReport
from iri.loader import DatasetBundle, LocatedRecord, build_registry
from iri.models import SCHEMA_URIS


def json_path(error: Any) -> str:
    """Render a jsonschema error path as a compact JSONPath-like string."""
    parts = ["$"]
    for segment in error.absolute_path:
        if isinstance(segment, int):
            parts.append(f"[{segment}]")
        else:
            parts.append(f".{segment}")
    return "".join(parts)


_URI_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*$")
_URI_ILLEGAL_CHARS_RE = re.compile(r"[\s\x00-\x1f\x7f]")


def is_valid_uri(value: object) -> bool:
    """Check URI syntax with the standard library (no optional extras required).

    ``jsonschema.FormatChecker`` only registers a ``uri`` checker when an
    optional third-party package is installed. Declaring a small checker here
    ensures malformed URLs with whitespace, control characters, missing hosts
    or invalid ports are never silently accepted.
    """
    if not isinstance(value, str) or not value or _URI_ILLEGAL_CHARS_RE.search(value):
        return False
    try:
        parts = urlsplit(value)
        _ = parts.port  # Raises ValueError for non-numeric or out-of-range ports.
    except ValueError:
        return False
    if not _URI_SCHEME_RE.match(parts.scheme):
        return False
    return parts.scheme.lower() not in {"http", "https"} or bool(parts.netloc)


def build_format_checker() -> FormatChecker:
    """Return a FormatChecker with date and URI syntax checks enabled offline."""
    checker = FormatChecker()
    checker.checks("uri", ValueError)(is_valid_uri)
    return checker


def schema_validators(registry: Registry) -> dict[str, Draft202012Validator]:
    """Compile validators for all project schemas plus the shared evidence definition."""
    checker = build_format_checker()
    validators: dict[str, Draft202012Validator] = {}
    for name, uri in SCHEMA_URIS.items():
        schema = registry.get(uri).contents
        validators[name] = Draft202012Validator(schema, registry=registry, format_checker=checker)
    validators["evidence_definition"] = Draft202012Validator(
        {"$ref": f"{SCHEMA_URIS['common']}#/$defs/evidence"},
        registry=registry,
        format_checker=checker,
    )
    return validators


def _parse_iso_date(value: Any) -> date | None:
    if not isinstance(value, str) or len(value) != 10:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def check_schema(
    validator: Draft202012Validator,
    payload: dict[str, Any],
    location: str,
    code: str,
    report: ValidationReport,
) -> None:
    """Report every schema violation with a clear field path and message."""
    for error in sorted(validator.iter_errors(payload), key=lambda err: list(err.absolute_path)):
        message = error.message
        path_segments = list(error.absolute_path)
        if error.validator == "minItems" and path_segments[-1:] == ["evidence"]:
            message = "evidence must contain at least one source reference (evidence completeness)."
        report.add("error", code, f"{location} {json_path(error)}", message)


def check_evidence_dates(label: str, evidence: dict[str, Any], report: ValidationReport, today: date) -> None:
    """Check retrieval and publication date ordering for one evidence record."""
    retrieval = _parse_iso_date(evidence.get("retrieval_date"))
    publication = _parse_iso_date(evidence.get("publication_date"))
    if retrieval is not None and retrieval > today:
        report.add(
            "error",
            "EVIDENCE_DATE",
            label,
            "retrieval_date cannot be in the future; record the date the source was actually consulted.",
        )
    if publication is not None and retrieval is not None and publication > retrieval:
        report.add(
            "error",
            "EVIDENCE_DATE",
            label,
            "publication_date is later than retrieval_date; check the source dates.",
        )


def check_record_dates(label: str, record: dict[str, Any], report: ValidationReport, today: date) -> None:
    """Check record-level date rules such as date_last_verified."""
    last_verified = _parse_iso_date(record.get("date_last_verified"))
    if last_verified is not None and last_verified > today:
        report.add(
            "error",
            "DATE_FUTURE",
            label,
            "date_last_verified cannot be in the future; record the date the record was actually verified.",
        )


def check_evidence_status(label: str, record: dict[str, Any], report: ValidationReport) -> None:
    """Ensure a record's verification status is supported by its evidence."""
    evidence = record.get("evidence")
    if not isinstance(evidence, list) or not evidence or not all(isinstance(item, dict) for item in evidence):
        return  # Schema validation already reports missing or malformed evidence.

    status = record.get("verification_status")
    evidence_statuses = [item.get("verification_status") for item in evidence]

    if status == "verified" and "verified" not in evidence_statuses:
        report.add(
            "error",
            "EVIDENCE_CONFLICT",
            label,
            "A 'verified' record requires at least one evidence entry with verification_status "
            "'verified'; reported or unverified sources cannot substantiate a verified claim.",
        )
    elif status == "reported" and evidence_statuses and all(item == "verified" for item in evidence_statuses):
        report.add(
            "warning",
            "EVIDENCE_REVIEW",
            label,
            "Record is marked 'reported' but all evidence entries are 'verified'; review the status.",
        )
    if (
        status == "disputed"
        and not record.get("notes")
        and not record.get("description")
        and not any(item.get("notes") for item in evidence)
    ):
        report.add(
            "warning",
            "DISPUTE_UNEXPLAINED",
            label,
            "A 'disputed' record should explain the dispute in notes, description or evidence notes.",
        )


def check_entity_semantics(located: LocatedRecord, report: ValidationReport) -> None:
    """Apply entity rules that are clearer as prose than as JSON Schema."""
    record = located.record
    label = located.location

    entity_type = record.get("entity_type")
    record_id = record.get("id")
    if isinstance(record_id, str) and record_id.startswith("iri:") and isinstance(entity_type, str):
        prefix = record_id.split(":")[1] if len(record_id.split(":")) >= 3 else ""
        if prefix and prefix != entity_type:
            report.add(
                "error",
                "ENTITY_ID_TYPE_MISMATCH",
                label,
                f"Identifier type segment '{prefix}' does not match entity_type '{entity_type}'.",
            )

    location = record.get("location")
    if isinstance(location, dict):
        has_coordinates = "latitude" in location or "longitude" in location
        if has_coordinates and location.get("verified") is not True:
            report.add(
                "error",
                "LOCATION_UNVERIFIED",
                label,
                "Coordinates may only be stored when location.verified is true.",
            )
    if record.get("district") and not record.get("state"):
        report.add(
            "warning",
            "MISSING_STATE",
            label,
            "District is set without state; add state to support state-wise and district-wise indexing.",
        )


def check_relationship_semantics(located: LocatedRecord, report: ValidationReport) -> None:
    """Apply relationship rules that are clearer as prose than as JSON Schema."""
    record = located.record
    label = located.location

    if record.get("source_entity_id") and record.get("source_entity_id") == record.get("target_entity_id"):
        report.add(
            "error",
            "SELF_RELATIONSHIP",
            label,
            "A relationship cannot reference the same entity as both source and target.",
        )

    start = _parse_iso_date(record.get("start_date"))
    end = _parse_iso_date(record.get("end_date"))
    if start is not None and end is not None and start > end:
        report.add(
            "error",
            "DATE_ORDER",
            label,
            "start_date is later than end_date.",
        )


class Validator:
    """Runs the full Project 700 validation pipeline on a DatasetBundle."""

    def __init__(self, schema_dir: Path | None = None, today: date | None = None) -> None:
        self.registry: Registry = build_registry(schema_dir)
        self.validators = schema_validators(self.registry)
        self.today = today or date.today()

    def validate_bundle(self, bundle: DatasetBundle, report: ValidationReport) -> ValidationReport:
        """Validate schemas, evidence, duplicates and referential integrity."""
        report.entity_count = len(bundle.entities)
        report.relationship_count = len(bundle.relationships)
        report.evidence_count = len(bundle.evidence_records)

        for label, document in bundle.dataset_documents:
            check_schema(self.validators["dataset"], document, label, "DATASET_SCHEMA_ERROR", report)
        for label, source in bundle.dataset_sources:
            check_schema(self.validators["evidence_definition"], source, label, "DATASET_SOURCE_SCHEMA_ERROR", report)
            check_evidence_dates(label, source, report, self.today)

        for located in bundle.evidence_records:
            check_schema(
                self.validators["evidence"],
                located.record,
                located.location,
                "EVIDENCE_SCHEMA_ERROR",
                report,
            )
            check_evidence_dates(located.location, located.record, report, self.today)

        for located in bundle.entities:
            check_schema(self.validators["entity"], located.record, located.location, "ENTITY_SCHEMA_ERROR", report)
            check_entity_semantics(located, report)
            check_record_dates(located.location, located.record, report, self.today)
            check_evidence_status(located.location, located.record, report)
            evidence = located.record.get("evidence")
            if isinstance(evidence, list):
                for idx, item in enumerate(evidence):
                    if isinstance(item, dict):
                        check_evidence_dates(f"{located.location} evidence[{idx}]", item, report, self.today)

        for located in bundle.relationships:
            check_schema(
                self.validators["relationship"],
                located.record,
                located.location,
                "RELATIONSHIP_SCHEMA_ERROR",
                report,
            )
            check_relationship_semantics(located, report)
            check_record_dates(located.location, located.record, report, self.today)
            check_evidence_status(located.location, located.record, report)
            evidence = located.record.get("evidence")
            if isinstance(evidence, list):
                for idx, item in enumerate(evidence):
                    if isinstance(item, dict):
                        check_evidence_dates(f"{located.location} evidence[{idx}]", item, report, self.today)

        self._check_duplicate_ids(bundle.entities, "entity", report, key="id")
        self._check_duplicate_ids(bundle.relationships, "relationship", report, key="id")
        self._check_duplicate_ids(bundle.evidence_records, "evidence", report, key="evidence_id")
        self._check_duplicate_embedded_evidence_ids(bundle, report)
        self._check_references(bundle, report)
        self._check_evidence_references(bundle, report)
        self._check_duplicate_claims(bundle.relationships, report)
        return report

    @staticmethod
    def _check_duplicate_ids(
        records: list[LocatedRecord],
        kind: str,
        report: ValidationReport,
        key: str = "id",
    ) -> None:
        seen: dict[str, str] = {}
        code = f"DUPLICATE_{kind.upper()}_ID"
        for located in records:
            record_id = located.record.get(key)
            if not isinstance(record_id, str) or not record_id:
                continue
            if record_id in seen:
                report.add(
                    "error",
                    code,
                    located.location,
                    f"Duplicate {kind} identifier '{record_id}' (first seen at {seen[record_id]}).",
                )
            else:
                seen[record_id] = located.location

    @staticmethod
    def _check_duplicate_embedded_evidence_ids(bundle: DatasetBundle, report: ValidationReport) -> None:
        """Catch repeated evidence_id values within one record's inline evidence array."""
        for located in bundle.entities + bundle.relationships + bundle.evidence_records:
            evidence = located.record.get("evidence")
            if not isinstance(evidence, list):
                continue
            seen: dict[str, int] = {}
            for idx, item in enumerate(evidence):
                if not isinstance(item, dict):
                    continue
                evidence_id = item.get("evidence_id")
                if not isinstance(evidence_id, str) or not evidence_id:
                    continue
                if evidence_id in seen:
                    report.add(
                        "error",
                        "DUPLICATE_EVIDENCE_ID",
                        f"{located.location} evidence[{idx}]",
                        f"Duplicate embedded evidence_id '{evidence_id}' (first seen at evidence[{seen[evidence_id]}]).",
                    )
                else:
                    seen[evidence_id] = idx

    @staticmethod
    def _check_references(bundle: DatasetBundle, report: ValidationReport) -> None:
        entity_ids = {
            located.record.get("id")
            for located in bundle.entities
            if isinstance(located.record.get("id"), str)
        }
        for located in bundle.relationships:
            for field in ("source_entity_id", "target_entity_id"):
                target_id = located.record.get(field)
                if isinstance(target_id, str) and target_id and target_id not in entity_ids:
                    report.add(
                        "error",
                        "MISSING_ENTITY_REFERENCE",
                        located.location,
                        f"{field} '{target_id}' does not match any entity in the loaded registry.",
                    )

    @staticmethod
    def _check_duplicate_claims(relationships: list[LocatedRecord], report: ValidationReport) -> None:
        seen: dict[tuple[Any, Any, Any], str] = {}
        for located in relationships:
            record = located.record
            claim = (
                record.get("relationship_type"),
                record.get("source_entity_id"),
                record.get("target_entity_id"),
            )
            if any(part is None for part in claim):
                continue
            if claim in seen:
                report.add(
                    "warning",
                    "DUPLICATE_CLAIM",
                    located.location,
                    f"Relationship claim {claim[0]} ({claim[1]} -> {claim[2]}) is already recorded at {seen[claim]}; "
                    "confirm this is not a duplicate entry.",
                )
            else:
                seen[claim] = located.location

    @staticmethod
    def _check_evidence_references(bundle: DatasetBundle, report: ValidationReport) -> None:
        """Ensure evidence_refs point to standalone evidence records in the loaded registry."""
        known_ids = {
            located.record.get("evidence_id")
            for located in bundle.evidence_records
            if isinstance(located.record.get("evidence_id"), str)
        }
        for located in bundle.entities + bundle.relationships:
            refs = located.record.get("evidence_refs")
            if not isinstance(refs, list):
                continue
            for idx, ref in enumerate(refs):
                if isinstance(ref, str) and ref and ref not in known_ids:
                    report.add(
                        "error",
                        "MISSING_EVIDENCE_REFERENCE",
                        f"{located.location} evidence_refs[{idx}]",
                        f"evidence_refs entry '{ref}' does not match any standalone evidence record "
                        "in the loaded registry.",
                    )


def quality_summary(bundle: DatasetBundle, report: ValidationReport, strict: bool = False) -> dict[str, Any]:
    """Return a structured data-quality summary for the loaded bundle."""
    def tally(records: list[LocatedRecord], field: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for located in records:
            value = located.record.get(field)
            if isinstance(value, str):
                counts[value] = counts.get(value, 0) + 1
        return dict(sorted(counts.items()))

    return {
        "schema_version": "0.1",
        "entities": report.entity_count,
        "relationships": report.relationship_count,
        "evidence_records": report.evidence_count,
        "errors": len(report.errors),
        "warnings": len(report.warnings),
        "ok": report.ok(strict=strict),
        "entities_by_type": tally(bundle.entities, "entity_type"),
        "entities_by_status": tally(bundle.entities, "verification_status"),
        "relationships_by_type": tally(bundle.relationships, "relationship_type"),
        "relationships_by_status": tally(bundle.relationships, "verification_status"),
        "evidence_by_type": tally(bundle.evidence_records, "evidence_type"),
        "issues": [issue.to_dict() for issue in report.issues],
    }
