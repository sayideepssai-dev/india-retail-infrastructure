"""Shared pytest configuration.

All test records are synthetic; see tests/factories.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from factories import make_evidence, make_relationship

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def synthetic_evidence() -> dict:
    """A single synthetic evidence record."""
    return make_evidence()


@pytest.fixture
def synthetic_relationship() -> dict:
    """A single synthetic relationship record."""
    return make_relationship()
