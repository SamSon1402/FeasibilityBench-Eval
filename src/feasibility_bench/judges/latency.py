"""LatencyJudge — measures pipeline runtime against a per-case budget.

If the brief carries `generation_latency_s`, score is:
    1.0  if latency ≤ budget * 0.5
    1.0 → 0.0 linearly between 0.5×budget and budget
    0.0  if latency > budget

If `generation_latency_s` is missing, returns 1.0 with a neutral reasoning
note (no penalty for missing telemetry).
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


class LatencyJudge(Judge):
    axis = "latency"
    default_threshold = 0.90

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        latency = brief.generation_latency_s
        budget = test_case.max_latency_s

        if latency is None:
            return self._build_result(
                score=1.0,
                reasoning="No generation_latency_s reported (neutral).",
                details={"budget_s": budget},
            )

        if latency <= budget * 0.5:
            score = 1.0
        elif latency >= budget:
            score = 0.0
        else:
            # linear from 1.0 at 0.5×budget down to 0.0 at budget
            score = 1.0 - (latency - budget * 0.5) / (budget * 0.5)

        return self._build_result(
            score=score,
            reasoning=f"latency {latency:.2f}s vs budget {budget:.1f}s",
            details={"latency_s": latency, "budget_s": budget},
        )
