"""Command-line interface for Project 700 data validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from jsonschema import Draft202012Validator

from iri import __version__
from iri.errors import DatasetLoadError, ValidationReport
from iri.loader import (
    DatasetBundle,
    build_registry,
    discover_json_files,
    load_bundle,
    load_schema_documents,
    local_pointer_exists,
)
from iri.validation import Validator, quality_summary


def _add_dataset_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Dataset files or directories to validate (default: data/).",
    )
    parser.add_argument(
        "--entities",
        type=Path,
        action="append",
        default=[],
        help="Additional entity dataset file or directory.",
    )
    parser.add_argument(
        "--relationships",
        type=Path,
        action="append",
        default=[],
        help="Additional relationship dataset file or directory.",
    )
    parser.add_argument(
        "--evidence",
        type=Path,
        action="append",
        default=[],
        help="Additional standalone evidence dataset file or directory.",
    )
    parser.add_argument("--json", action="store_true", help="Emit a JSON report.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as validation failures.",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="india-retail-infrastructure",
        description="Project 700 - India Retail Infrastructure data validation tools.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate entity, relationship and evidence datasets.")
    _add_dataset_options(validate)

    report = subparsers.add_parser("report", help="Print a data-quality summary for datasets.")
    _add_dataset_options(report)

    subparsers.add_parser("check-schemas", help="Check that all JSON Schemas are valid and resolvable.")
    subparsers.add_parser("version", help="Print the project version.")
    return parser


def _print_text_report(report: ValidationReport, strict: bool) -> None:
    for issue in sorted(report.issues, key=lambda item: (item.severity != "error", item.code, item.location)):
        print(issue.format_text())
    status = "passed" if report.ok(strict=strict) else "failed"
    print(
        f"Validation {status}: {report.entity_count} entities, "
        f"{report.relationship_count} relationships, "
        f"{report.evidence_count} evidence records, "
        f"{len(report.errors)} errors, {len(report.warnings)} warnings."
    )


def _load_from_args(args: argparse.Namespace) -> tuple[DatasetBundle, ValidationReport]:
    """Load datasets from positional and explicitly classified paths."""
    paths: list[Path] = list(args.paths)
    entity_paths: list[Path] = list(args.entities)
    relationship_paths: list[Path] = list(args.relationships)
    evidence_paths: list[Path] = list(args.evidence)
    if not paths and not entity_paths and not relationship_paths and not evidence_paths:
        paths = [Path("data")]

    report = ValidationReport()
    kind_overrides: dict[Path, str] = {}
    explicit_paths: list[Path] = []
    for kind, group in (
        ("entities", entity_paths),
        ("relationships", relationship_paths),
        ("evidence", evidence_paths),
    ):
        for path in group:
            explicit_paths.append(path)
            for file_path in discover_json_files([path]):
                kind_overrides[file_path.resolve()] = kind
    bundle = load_bundle(paths + explicit_paths, report, kind_overrides=kind_overrides)
    Validator().validate_bundle(bundle, report)
    return bundle, report


def _fatal_load(args: argparse.Namespace, exc: DatasetLoadError) -> int:
    if args.json:
        print(json.dumps({"ok": False, "fatal": str(exc)}, indent=2))
    else:
        print(f"[ERROR] LOAD_ERROR {exc}", file=sys.stderr)
    return 2


def run_validate(args: argparse.Namespace) -> int:
    """Run dataset validation and return a process exit code."""
    try:
        _, report = _load_from_args(args)
    except DatasetLoadError as exc:
        return _fatal_load(args, exc)

    if args.json:
        print(json.dumps(report.to_dict(strict=args.strict), indent=2))
    else:
        _print_text_report(report, strict=args.strict)
    return 0 if report.ok(strict=args.strict) else 1


def run_report(args: argparse.Namespace) -> int:
    """Print a structured data-quality summary and return a process exit code."""
    try:
        bundle, report = _load_from_args(args)
    except DatasetLoadError as exc:
        return _fatal_load(args, exc)

    summary = quality_summary(bundle, report, strict=args.strict)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        def format_tally(title: str, counts: dict[str, int]) -> str:
            detail = ", ".join(f"{key}={value}" for key, value in counts.items()) or "none"
            return f"{title}: {detail}"

        print(
            f"Quality report: {summary['entities']} entities, "
            f"{summary['relationships']} relationships, "
            f"{summary['evidence_records']} evidence records, "
            f"{summary['errors']} errors, {summary['warnings']} warnings."
        )
        print(format_tally("Entity types", summary["entities_by_type"]))
        print(format_tally("Entity statuses", summary["entities_by_status"]))
        print(format_tally("Relationship types", summary["relationships_by_type"]))
        print(format_tally("Relationship statuses", summary["relationships_by_status"]))
        print(format_tally("Evidence types", summary["evidence_by_type"]))
        for issue in sorted(report.issues, key=lambda item: (item.severity != "error", item.code, item.location)):
            print(issue.format_text())
    return 0 if report.ok(strict=args.strict) else 1


def check_schemas() -> int:
    """Validate every schema against the JSON Schema 2020-12 metaschema and resolve $refs."""
    try:
        documents = load_schema_documents()
        registry = build_registry()
    except DatasetLoadError as exc:
        print(f"[ERROR] SCHEMA_LOAD_ERROR {exc}", file=sys.stderr)
        return 2

    problems: list[str] = []
    for uri, document in sorted(documents.items()):
        try:
            Draft202012Validator.check_schema(document)
        except Exception as exc:  # jsonschema.SchemaError and friends
            problems.append(f"{uri}: metaschema error: {exc}")

        def collect_refs(node: object) -> list[str]:
            refs: list[str] = []
            if isinstance(node, dict):
                if isinstance(node.get("$ref"), str):
                    refs.append(node["$ref"])
                for value in node.values():
                    refs.extend(collect_refs(value))
            elif isinstance(node, list):
                for item in node:
                    refs.extend(collect_refs(item))
            return refs

        for ref in collect_refs(document):
            base, _, fragment = ref.partition("#")
            if base:
                try:
                    resource = registry.get(base)
                except KeyError:
                    problems.append(f"{uri}: unresolved $ref '{ref}'")
                    continue
                if fragment and not local_pointer_exists(resource.contents, fragment):
                    problems.append(f"{uri}: unresolved $ref '{ref}'")
            elif not local_pointer_exists(document, fragment):
                problems.append(f"{uri}: unresolved local $ref '{ref}'")

    for problem in problems:
        print(f"[ERROR] SCHEMA_ERROR {problem}")
    if problems:
        return 1
    print(f"Schema check passed: {len(documents)} schemas valid and all $refs resolvable.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "validate":
        return run_validate(args)
    if args.command == "report":
        return run_report(args)
    if args.command == "check-schemas":
        return check_schemas()
    if args.command == "version":
        print(f"india-retail-infrastructure {__version__}")
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
