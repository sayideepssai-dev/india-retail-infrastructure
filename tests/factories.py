"""Synthetic test-data factories.

IMPORTANT: Every entity, relationship, name and source produced here is
fabricated solely for automated tests. Identifiers use reserved-looking local
suffixes, names carry 'SYNTHETIC TEST', and URLs use the reserved .invalid TLD.
None of these records represent real-world Indian institutions or evidence, and
they must never be copied into data/.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from iri import models
from iri.errors import ValidationReport
from iri.loader import DatasetBundle, LocatedRecord
from iri.validation import Validator

SYNTHETIC_SOURCE_URL = "https://example.invalid/synthetic-test-source"
SYNTHETIC_ORG = "Project 700 Synthetic Test Fixture (Not a Real Organisation)"


def make_evidence(**overrides: Any) -> dict[str, Any]:
    """Return a synthetic evidence record."""
    evidence = {
        "source_title": "SYNTHETIC TEST FIXTURE - NOT A REAL SOURCE",
        "source_url": SYNTHETIC_SOURCE_URL,
        "publishing_organisation": SYNTHETIC_ORG,
        "publication_date": "2025-01-01",
        "retrieval_date": "2025-01-02",
        "evidence_type": "other",
        "verification_status": "verified",
        "notes": "Synthetic record used only in automated tests; not real-world evidence.",
    }
    evidence.update(overrides)
    return evidence


def make_standalone_evidence(evidence_id: str = "iri:ev:TEST-0001", **overrides: Any) -> dict[str, Any]:
    """Return a minimal valid synthetic standalone evidence record."""
    evidence = {"evidence_id": evidence_id, **make_evidence()}
    evidence.update(overrides)
    return evidence


def make_entity(
    entity_id: str = "iri:fpo:TEST-0001",
    entity_type: str | None = None,
    name: str = "SYNTHETIC TEST ENTITY 0001 (NOT REAL)",
    **overrides: Any,
) -> dict[str, Any]:
    """Return a minimal valid synthetic entity record.

    When ``entity_type`` is omitted, it is inferred from the identifier's type
    segment so the synthetic fixture never triggers a type-mismatch error.
    """
    if entity_type is None:
        parts = entity_id.split(":")
        inferred = parts[1] if len(parts) >= 3 else "fpo"
        entity_type = inferred if inferred in models.ENTITY_TYPES else "fpo"
    entity = {
        "id": entity_id,
        "name": name,
        "entity_type": entity_type,
        "verification_status": "verified",
        "evidence": [make_evidence()],
    }
    entity.update(overrides)
    return entity


def make_relationship(
    rel_id: str = "iri:rel:TEST-0001",
    source_entity_id: str = "iri:fpo:TEST-0001",
    target_entity_id: str = "iri:retailer:TEST-0002",
    relationship_type: str = "supplies",
    **overrides: Any,
) -> dict[str, Any]:
    """Return a minimal valid synthetic relationship record."""
    relationship = {
        "id": rel_id,
        "relationship_type": relationship_type,
        "source_entity_id": source_entity_id,
        "target_entity_id": target_entity_id,
        "verification_status": "verified",
        "evidence": [make_evidence()],
    }
    relationship.update(overrides)
    return relationship


def make_dataset(
    kind: str,
    records: list[dict[str, Any]] | None = None,
    sources: list[dict[str, Any]] | None = None,
    **metadata_overrides: Any,
) -> dict[str, Any]:
    """Return a synthetic dataset wrapper conforming to schemas/dataset.json."""
    metadata = {
        "title": "SYNTHETIC TEST DATASET - NOT REAL DATA",
        "publisher": SYNTHETIC_ORG,
        "retrieved_on": "2025-01-02",
        "sources": sources if sources is not None else [make_evidence()],
    }
    metadata.update(metadata_overrides)
    return {
        "schema_version": "0.1",
        "dataset_type": kind,
        "metadata": metadata,
        "records": records if records is not None else [],
    }


def write_json(path: Path, payload: Any) -> Path:
    """Write a JSON file, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def run_validation(
    entities: list[dict[str, Any]] | None = None,
    relationships: list[dict[str, Any]] | None = None,
    evidence_records: list[dict[str, Any]] | None = None,
    dataset_sources: list[tuple[str, dict[str, Any]]] | None = None,
    today: date | None = None,
) -> ValidationReport:
    """Validate in-memory synthetic records through the full validation pipeline."""
    bundle = DatasetBundle()
    for idx, entity in enumerate(entities or []):
        bundle.entities.append(LocatedRecord(entity, Path("SYNTHETIC-TEST-ENTITIES.json"), idx))
    for idx, relationship in enumerate(relationships or []):
        bundle.relationships.append(LocatedRecord(relationship, Path("SYNTHETIC-TEST-RELATIONSHIPS.json"), idx))
    for idx, evidence in enumerate(evidence_records or []):
        bundle.evidence_records.append(LocatedRecord(evidence, Path("SYNTHETIC-TEST-EVIDENCE.json"), idx))
    bundle.dataset_sources.extend(dataset_sources or [])
    return Validator(today=today).validate_bundle(bundle, ValidationReport())
