"""Pydantic models for the eval system.

Brief / Claim / Fact mirror project #1 so brief.json files load directly.
The eval-layer types: TestCase, JudgementResult, EvalRun, BenchmarkReport.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# --- Compatible types (mirror project #1) ------------------------------- #


class FactSource(str, Enum):
    CADASTRE = "cadastre"
    PLU = "plu"
    DVF = "dvf"
    INSEE = "insee"
    SYNTHESIS = "synthesis"


class Severity(str, Enum):
    OK = "ok"
    WARN = "warn"
    BLOCK = "block"


class Parcel(BaseModel):
    parcel_ref: str
    address: str
    insee_code: str
    surface_m2: float
    frontage_m: float
    depth_m: float
    centroid_lat: float
    centroid_lon: float
    plu_zone: str
    secteur_sauvegarde: bool = False


class Fact(BaseModel):
    fact_id: str
    name: str
    value: str
    numeric_value: float | None = None
    unit: str | None = None
    source: FactSource
    source_ref: str
    source_quote: str | None = None
    confidence: float = 1.0
    severity: Severity = Severity.OK


class Claim(BaseModel):
    claim_id: str
    text: str
    supporting_fact_ids: list[str]
    section: str


class FeasibilityFlag(BaseModel):
    severity: Severity
    message: str
    supporting_fact_ids: list[str] = Field(default_factory=list)


class Brief(BaseModel):
    """Compatible with PLU-FeasibilityAgent output."""

    brief_id: str
    parcel: Parcel
    buildable_sdp_m2: float
    buildable_units: int
    estimated_irr_pct: float
    irr_sigma_pct: float
    land_cost_ceiling_eur: float
    summary_paragraphs: list[str]
    claims: list[Claim]
    flags: list[FeasibilityFlag]
    supporting_facts: list[Fact]
    version: int = 1
    parent_brief_id: str | None = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    generation_latency_s: float | None = None
    llm_model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


# --- Eval layer ---------------------------------------------------------- #


class ExpectedMetrics(BaseModel):
    """Ground-truth metrics for a test case. Used by NumericJudge."""

    buildable_sdp_m2: float
    buildable_sdp_tolerance_pct: float = 10.0
    buildable_units: int
    buildable_units_tolerance: int = 2
    estimated_irr_pct: float
    estimated_irr_tolerance_pct: float = 2.0
    land_cost_ceiling_eur: float
    land_cost_tolerance_pct: float = 15.0


class TestCase(BaseModel):
    """One golden case the eval runs against.

    Holds expected ground truth + budgets so judges have something to score against.
    """

    case_id: str
    name: str
    address: str
    parcel_ref: str
    expected_metrics: ExpectedMetrics
    expected_flag_keywords: list[str] = Field(
        default_factory=list,
        description="Keywords that should appear in at least one flag message",
    )
    required_fact_ids: list[str] = Field(
        default_factory=list,
        description="Fact IDs that should be present in the brief's supporting_facts",
    )
    forbidden_fact_ids: list[str] = Field(
        default_factory=list,
        description="Fact IDs that should NOT appear (data leakage / wrong source)",
    )
    max_latency_s: float = 30.0
    max_total_tokens: int = 8000


# --- Judge output -------------------------------------------------------- #


class JudgementResult(BaseModel):
    """Output of one judge running on one (TestCase, Brief) pair."""

    axis: str
    score: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    threshold: float
    reasoning: str
    details: dict[str, Any] = Field(default_factory=dict)


class EvalRun(BaseModel):
    """Result of running all judges on one (TestCase, Brief) pair."""

    run_id: str
    case_id: str
    brief_id: str
    model_label: str  # e.g. "claude-sonnet-4-7" or just "model_A"

    judgements: list[JudgementResult]
    weighted_score: float = Field(..., ge=0.0, le=1.0)
    overall_passed: bool

    started_at: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: float = 0.0


# --- Benchmark aggregation ---------------------------------------------- #


class AxisAggregate(BaseModel):
    """Aggregated stats for one axis across all test cases."""

    axis: str
    mean_score: float
    min_score: float
    max_score: float
    pass_rate: float  # 0.0–1.0
    n_cases: int


class BenchmarkReport(BaseModel):
    """Aggregated results across N test cases for one model."""

    report_id: str
    model_label: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    n_cases: int
    n_passed: int
    weighted_overall_score: float

    by_axis: list[AxisAggregate]
    case_runs: list[EvalRun]


class ABDelta(BaseModel):
    """Per-axis delta between two models."""

    axis: str
    model_a_score: float
    model_b_score: float
    delta: float  # model_b - model_a
    delta_pct: float | None
    winner: str  # "model_a", "model_b", or "tie"


class ABComparison(BaseModel):
    """Side-by-side comparison of two model benchmarks on the same test cases."""

    comparison_id: str
    model_a_label: str
    model_b_label: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    a_overall_score: float
    b_overall_score: float
    overall_winner: str

    deltas: list[ABDelta]
    n_cases: int


# --- Defaults ------------------------------------------------------------ #


DEFAULT_WEIGHTS: dict[str, float] = {
    "provenance": 0.20,
    "numeric": 0.20,
    "reasoning": 0.15,
    "format": 0.10,
    "hallucination": 0.20,
    "latency": 0.075,
    "cost": 0.075,
}


DEFAULT_THRESHOLDS: dict[str, float] = {
    "provenance": 0.95,
    "numeric": 0.85,
    "reasoning": 0.80,
    "format": 1.00,
    "hallucination": 1.00,
    "latency": 0.90,
    "cost": 0.90,
}
