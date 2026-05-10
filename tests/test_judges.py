"""Per-judge tests — verify each axis correctly distinguishes model_a from model_b."""

from __future__ import annotations

from feasibility_bench.judges import (
    CostJudge,
    FormatJudge,
    HallucinationJudge,
    LatencyJudge,
    NumericJudge,
    ProvenanceJudge,
    ReasoningJudge,
)


# --- Provenance ---------------------------------------------------------- #


async def test_provenance_model_a_perfect_coverage(brief_a_pompe, case_pompe):
    result = await ProvenanceJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 1.0
    assert result.passed
    assert result.details["orphan_claim_ids"] == []


async def test_provenance_model_b_has_orphan(brief_b_pompe, case_pompe):
    """Model B emits an extra claim citing market.dom_estimate which doesn't exist."""
    result = await ProvenanceJudge().evaluate(brief_b_pompe, case_pompe)
    assert result.score < 1.0
    assert "c6" in result.details["orphan_claim_ids"]


# --- Numeric ------------------------------------------------------------- #


async def test_numeric_model_a_close_to_expected(brief_a_pompe, case_pompe):
    result = await NumericJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score > 0.85, f"Got {result.score}: {result.reasoning}"


async def test_numeric_model_b_drifts_more(brief_a_pompe, brief_b_pompe, case_pompe):
    a = await NumericJudge().evaluate(brief_a_pompe, case_pompe)
    b = await NumericJudge().evaluate(brief_b_pompe, case_pompe)
    assert a.score > b.score, "Model A should beat Model B on numeric accuracy"


# --- Reasoning ----------------------------------------------------------- #


async def test_reasoning_model_a_passes(brief_a_pompe, case_pompe):
    result = await ReasoningJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score >= 0.8
    assert result.details["checks"]["narrative_mentions_irr"]
    assert result.details["checks"]["multi_source_reasoning"]


async def test_reasoning_detects_missing_section(brief_a_pompe, case_pompe):
    """Strip claims of all 'investment'-section claims → reasoning judge should notice."""
    brief_a_pompe.claims = [c for c in brief_a_pompe.claims if c.section != "investment"]
    result = await ReasoningJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.details["checks"]["section_investment_present"] is False


# --- Format -------------------------------------------------------------- #


async def test_format_model_a_passes(brief_a_pompe, case_pompe):
    result = await FormatJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 1.0
    assert result.passed


async def test_format_catches_implausible_irr(brief_a_pompe, case_pompe):
    brief_a_pompe.estimated_irr_pct = 200.0  # obviously wrong
    result = await FormatJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.details["checks"]["irr_in_plausible_range"] is False
    assert result.score < 1.0


async def test_format_catches_missing_required_fact(brief_a_pompe, case_pompe):
    brief_a_pompe.supporting_facts = [
        f for f in brief_a_pompe.supporting_facts if f.fact_id != "site.parcel_ref"
    ]
    result = await FormatJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.details["checks"]["all_required_facts_present"] is False


# --- Hallucination ------------------------------------------------------- #


async def test_hallucination_model_a_clean(brief_a_pompe, case_pompe):
    result = await HallucinationJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 1.0


async def test_hallucination_model_b_has_dangling_citation(brief_b_pompe, case_pompe):
    result = await HallucinationJudge().evaluate(brief_b_pompe, case_pompe)
    assert result.score < 1.0
    assert result.details["hallucinated_count"] >= 1


# --- Latency ------------------------------------------------------------- #


async def test_latency_model_a_under_budget(brief_a_pompe, case_pompe):
    # Model A: 6.2s vs budget 15s → score should be 1.0 (under 50% of budget = 7.5s)
    result = await LatencyJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 1.0


async def test_latency_above_budget_returns_zero(brief_a_pompe, case_pompe):
    brief_a_pompe.generation_latency_s = 100.0
    result = await LatencyJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 0.0


# --- Cost ---------------------------------------------------------------- #


async def test_cost_model_a_under_budget(brief_a_pompe, case_pompe):
    # 2400 + 1100 = 3500 vs budget 6000 → over 50% of budget (3000), partial credit
    result = await CostJudge().evaluate(brief_a_pompe, case_pompe)
    assert 0.0 < result.score < 1.0


async def test_cost_under_half_budget_full_credit(brief_a_pompe, case_pompe):
    brief_a_pompe.input_tokens = 500
    brief_a_pompe.output_tokens = 500
    # 1000 vs budget 6000 → under 50% → full credit
    result = await CostJudge().evaluate(brief_a_pompe, case_pompe)
    assert result.score == 1.0
