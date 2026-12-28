"""Validation issue and report types."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Issue:
    """A single validation error or warning."""

    severity: str  # "error" or "warning"
    code: str
    location: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)

    def format_text(self) -> str:
        return f"[{self.severity.upper()}] {self.code} {self.location}: {self.message}"


@dataclass
class ValidationReport:
    """Aggregated result of validating a set of datasets."""

    entity_count: int = 0
    relationship_count: int = 0
    evidence_count: int = 0
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    def add(self, severity: str, code: str, location: str, message: str) -> None:
        self.issues.append(Issue(severity, code, location, message))

    def ok(self, strict: bool = False) -> bool:
        """Return True if there are no errors (and no warnings in strict mode)."""
        if self.errors:
            return False
        return not (strict and self.warnings)

    def to_dict(self, strict: bool = False) -> dict[str, Any]:
        return {
            "schema_version": "0.1",
            "entities": self.entity_count,
            "relationships": self.relationship_count,
            "evidence_records": self.evidence_count,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "ok": self.ok(strict=strict),
            "issues": [issue.to_dict() for issue in self.issues],
        }


class DatasetLoadError(Exception):
    """Raised when an input path cannot be read or a JSON file is malformed."""
