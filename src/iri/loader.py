"""Schema and dataset loading for the Project 700 CLI."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from referencing import Registry, Resource

from iri.errors import DatasetLoadError, ValidationReport
from iri.models import SCHEMA_URIS

DATASET_TYPES = ("entities", "relationships", "evidence")


def find_schema_dir() -> Path:
    """Locate the JSON Schema directory for both checkout and installed use."""
    candidates = [
        Path(__file__).resolve().parents[2] / "schemas",
        Path(sys.prefix) / "share" / "india-retail-infrastructure" / "schemas",
        Path.cwd() / "schemas",
    ]
    for candidate in candidates:
        if candidate.is_dir() and (candidate / "common.json").is_file():
            return candidate
    raise DatasetLoadError("Could not locate the schemas/ directory (common.json missing).")


def load_schema_documents(schema_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    """Read all schema files keyed by their ``$id`` URN."""
    directory = schema_dir or find_schema_dir()
    documents: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DatasetLoadError(f"Cannot read schema {path}: {exc}") from exc
        schema_id = doc.get("$id")
        if not isinstance(schema_id, str) or not schema_id:
            raise DatasetLoadError(f"Schema {path} is missing a valid $id.")
        documents[schema_id] = doc
    for name, uri in SCHEMA_URIS.items():
        if uri not in documents:
            raise DatasetLoadError(f"Required schema '{name}' ({uri}) not found in {directory}.")
    return documents


def build_registry(schema_dir: Path | None = None) -> Registry:
    """Build an offline referencing registry containing all project schemas."""
    documents = load_schema_documents(schema_dir)
    return Registry().with_resources(
        [(uri, Resource.from_contents(doc)) for uri, doc in documents.items()]
    )


def local_pointer_exists(document: Any, fragment: str) -> bool:
    """Return True when a local JSON Pointer fragment resolves inside ``document``."""
    if not fragment or fragment == "/":
        return True
    if not fragment.startswith("/"):
        return False
    node: Any = document
    for token in fragment[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and key in node:
            node = node[key]
        elif isinstance(node, list) and key.isdigit() and int(key) < len(node):
            node = node[int(key)]
        else:
            return False
    return True


@dataclass(frozen=True)
class LocatedRecord:
    """A record together with the file and position it came from."""

    record: dict[str, Any]
    source: Path
    index: int | None = None

    @property
    def location(self) -> str:
        base = str(self.source)
        if self.index is not None:
            base += f"[{self.index}]"
        record_id = self.record.get("id")
        if isinstance(record_id, str) and record_id:
            base += f" (id={record_id})"
        else:
            evidence_id = self.record.get("evidence_id")
            if isinstance(evidence_id, str) and evidence_id:
                base += f" (evidence_id={evidence_id})"
        return base


@dataclass
class DatasetBundle:
    """All records and dataset-level sources discovered from input paths."""

    entities: list[LocatedRecord] = field(default_factory=list)
    relationships: list[LocatedRecord] = field(default_factory=list)
    evidence_records: list[LocatedRecord] = field(default_factory=list)
    dataset_sources: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    dataset_documents: list[tuple[str, dict[str, Any]]] = field(default_factory=list)


def discover_json_files(paths: Sequence[Path]) -> list[Path]:
    """Expand files and directories into a deterministic list of JSON files."""
    files: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if not path.exists():
            raise DatasetLoadError(f"Input path does not exist: {path}")
        candidates = sorted(path.rglob("*.json")) if path.is_dir() else [path]
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in seen:
                seen.add(resolved)
                files.append(candidate)
    return sorted(files, key=lambda path: str(path.resolve()))


def _kind_from_record(
    record: dict[str, Any],
    path: Path,
    report: ValidationReport,
    emit: bool = True,
    location: str | None = None,
) -> str | None:
    record_id = record.get("id")
    evidence_id = record.get("evidence_id")
    if "relationship_type" in record or (isinstance(record_id, str) and record_id.startswith("iri:rel:")):
        return "relationships"
    if "evidence_id" in record or (isinstance(evidence_id, str) and evidence_id.startswith("iri:ev:")):
        return "evidence"
    if "entity_type" in record or (isinstance(record_id, str) and record_id.startswith("iri:")):
        return "entities"
    if emit:
        report.add(
            "error",
            "UNKNOWN_RECORD_KIND",
            location or str(path),
            "Cannot determine whether this record is an entity, relationship or evidence record; "
            "expected 'entity_type', 'relationship_type' or 'evidence_id'.",
        )
    return None


def _classify(
    payload: Any,
    path: Path,
    report: ValidationReport,
    kind_override: str | None = None,
) -> str | None:
    if isinstance(payload, dict):
        if "dataset_type" in payload:
            dataset_type = payload["dataset_type"]
            if dataset_type in DATASET_TYPES:
                if kind_override and dataset_type != kind_override:
                    report.add(
                        "error",
                        "INVALID_DATASET_TYPE",
                        str(path),
                        f"dataset_type '{dataset_type}' conflicts with explicit kind '{kind_override}'.",
                    )
                    return None
                return dataset_type
            report.add(
                "error",
                "INVALID_DATASET_TYPE",
                str(path),
                f"Unknown dataset_type {dataset_type!r}; expected 'entities', 'relationships' or 'evidence'.",
            )
            return None
        return _kind_from_record(payload, path, report) if kind_override is None else kind_override
    if isinstance(payload, list):
        if kind_override is not None:
            return kind_override
        parts = " ".join(part.lower() for part in path.parts)
        if "relationship" in parts:
            return "relationships"
        if "evidence" in parts:
            return "evidence"
        if "entit" in parts:
            return "entities"
        for item in payload:
            if isinstance(item, dict):
                candidate = _kind_from_record(item, path, report, emit=False)
                if candidate is not None:
                    return candidate
        if not payload:
            report.add("warning", "EMPTY_FILE", str(path), "JSON array contains no records.")
        else:
            for idx, item in enumerate(payload):
                if isinstance(item, dict):
                    _kind_from_record(item, path, report, emit=True, location=f"{path}[{idx}]")
        return None
    report.add(
        "error",
        "INVALID_JSON_STRUCTURE",
        str(path),
        "Expected a dataset object with 'records' or an array of records.",
    )
    return None


def load_bundle(
    paths: Sequence[Path],
    report: ValidationReport,
    kind_overrides: dict[Path, str] | None = None,
) -> DatasetBundle:
    """Load JSON files into a DatasetBundle, recording structural issues in ``report``.

    ``kind_overrides`` maps resolved file paths to 'entities', 'relationships'
    or 'evidence' for callers that want to classify inputs explicitly.
    """
    overrides = kind_overrides or {}
    bundle = DatasetBundle()
    for path in discover_json_files(paths):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise DatasetLoadError(f"Cannot read data file {path}: {exc}") from exc

        kind = _classify(payload, path, report, kind_override=overrides.get(path.resolve()))
        if isinstance(payload, dict) and "dataset_type" in payload:
            bundle.dataset_documents.append((str(path), payload))
            records_raw = payload.get("records")
            sources = payload.get("metadata", {}).get("sources", []) if isinstance(payload.get("metadata"), dict) else []
            if isinstance(sources, list):
                for idx, source in enumerate(sources):
                    if isinstance(source, dict):
                        bundle.dataset_sources.append((f"{str(path)} metadata.sources[{idx}]", source))
            if records_raw is not None and not isinstance(records_raw, list):
                report.add(
                    "error",
                    "INVALID_DATASET_TYPE",
                    str(path),
                    "'records' must be an array of record objects.",
                )
                continue
            records = records_raw if isinstance(records_raw, list) else []
            for idx, record in enumerate(records):
                if isinstance(record, dict):
                    _append_record(bundle, kind, LocatedRecord(record, path, idx))
                else:
                    report.add(
                        "error",
                        "INVALID_RECORD_TYPE",
                        f"{path}[{idx}]",
                        "Record must be a JSON object.",
                    )
            if kind is not None and records and not sources:
                report.add(
                    "warning",
                    "DATASET_PROVENANCE",
                    str(path),
                    "Dataset metadata has no sources; document dataset-level provenance in metadata.sources.",
                )
        elif isinstance(payload, list):
            for idx, record in enumerate(payload):
                if isinstance(record, dict):
                    _append_record(bundle, kind, LocatedRecord(record, path, idx))
                else:
                    report.add(
                        "error",
                        "INVALID_RECORD_TYPE",
                        f"{path}[{idx}]",
                        "Record must be a JSON object.",
                    )
        elif isinstance(payload, dict):
            if kind is not None:
                _append_record(bundle, kind, LocatedRecord(payload, path))
    return bundle


def _append_record(bundle: DatasetBundle, kind: str | None, located: LocatedRecord) -> None:
    if kind == "entities":
        bundle.entities.append(located)
    elif kind == "relationships":
        bundle.relationships.append(located)
    elif kind == "evidence":
        bundle.evidence_records.append(located)
