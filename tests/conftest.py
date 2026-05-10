"""Shared fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from feasibility_bench.models import Brief, TestCase

DATA_DIR = Path(__file__).parent.parent / "data"


def _load_case(filename: str) -> TestCase:
    return TestCase(**json.loads((DATA_DIR / "test_cases" / filename).read_text(encoding="utf-8")))


def _load_brief(model: str, filename: str) -> Brief:
    payload = json.loads((DATA_DIR / "briefs" / model / filename).read_text(encoding="utf-8"))
    payload.pop("_case_id", None)
    return Brief(**payload)


@pytest.fixture
def case_pompe() -> TestCase:
    return _load_case("case_pompe.json")


@pytest.fixture
def case_voltaire() -> TestCase:
    return _load_case("case_voltaire.json")


@pytest.fixture
def all_cases() -> list[TestCase]:
    return [
        _load_case("case_pompe.json"),
        _load_case("case_voltaire.json"),
        _load_case("case_lecourbe.json"),
        _load_case("case_belleville.json"),
    ]


@pytest.fixture
def brief_a_pompe() -> Brief:
    return _load_brief("model_a", "case_pompe.json")


@pytest.fixture
def brief_b_pompe() -> Brief:
    return _load_brief("model_b", "case_pompe.json")


@pytest.fixture
def briefs_a(all_cases) -> list[Brief]:
    return [_load_brief("model_a", f"{c.case_id}.json") for c in all_cases]


@pytest.fixture
def briefs_b(all_cases) -> list[Brief]:
    return [_load_brief("model_b", f"{c.case_id}.json") for c in all_cases]
