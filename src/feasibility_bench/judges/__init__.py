"""Axis-specific judges. Each judge is a pure async function over (Brief, TestCase)."""

from feasibility_bench.judges.base import Judge
from feasibility_bench.judges.cost import CostJudge
from feasibility_bench.judges.format import FormatJudge
from feasibility_bench.judges.hallucination import HallucinationJudge
from feasibility_bench.judges.latency import LatencyJudge
from feasibility_bench.judges.numeric import NumericJudge
from feasibility_bench.judges.provenance import ProvenanceJudge
from feasibility_bench.judges.reasoning import ReasoningJudge


def default_judges() -> list[Judge]:
    """Return the canonical set of 7 judges with default config."""
    return [
        ProvenanceJudge(),
        NumericJudge(),
        ReasoningJudge(),
        FormatJudge(),
        HallucinationJudge(),
        LatencyJudge(),
        CostJudge(),
    ]


__all__ = [
    "CostJudge",
    "FormatJudge",
    "HallucinationJudge",
    "Judge",
    "LatencyJudge",
    "NumericJudge",
    "ProvenanceJudge",
    "ReasoningJudge",
    "default_judges",
]
