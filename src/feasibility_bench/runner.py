"""EvalRunner — orchestrates judges over (TestCase, Brief) pairs.

For each pair, all judges run concurrently via asyncio.gather. The runner
aggregates per-axis scores into a weighted overall score and returns an EvalRun.
"""

from __future__ import annotations

import asyncio
import time
import uuid

from feasibility_bench.judges import Judge, default_judges
from feasibility_bench.models import (
    DEFAULT_WEIGHTS,
    Brief,
    EvalRun,
    JudgementResult,
    TestCase,
)


class EvalRunner:
    """Concurrent multi-judge evaluator."""

    def __init__(
        self,
        judges: list[Judge] | None = None,
        weights: dict[str, float] | None = None,
        overall_pass_threshold: float = 0.85,
    ):
        self.judges = judges or default_judges()
        self.weights = weights or DEFAULT_WEIGHTS
        self.overall_pass_threshold = overall_pass_threshold

        # Validate weights cover every judge axis
        missing = {j.axis for j in self.judges} - set(self.weights.keys())
        if missing:
            raise ValueError(f"Weights missing for axes: {missing}")

    async def run(self, brief: Brief, test_case: TestCase, model_label: str) -> EvalRun:
        """Run all judges for a single (brief, test_case) pair."""
        t0 = time.perf_counter()
        judgements: list[JudgementResult] = await asyncio.gather(
            *[judge.evaluate(brief, test_case) for judge in self.judges]
        )
        duration_ms = (time.perf_counter() - t0) * 1000

        weighted = self._weighted_score(judgements)

        return EvalRun(
            run_id=str(uuid.uuid4()),
            case_id=test_case.case_id,
            brief_id=brief.brief_id,
            model_label=model_label,
            judgements=judgements,
            weighted_score=weighted,
            overall_passed=weighted >= self.overall_pass_threshold,
            duration_ms=round(duration_ms, 2),
        )

    async def run_many(
        self,
        pairs: list[tuple[Brief, TestCase]],
        model_label: str,
    ) -> list[EvalRun]:
        """Eval N pairs concurrently. Returns one EvalRun per pair."""
        return await asyncio.gather(
            *[self.run(brief, case, model_label) for brief, case in pairs]
        )

    def _weighted_score(self, judgements: list[JudgementResult]) -> float:
        """Weighted sum of per-axis scores, normalised by total weight present."""
        score_sum = 0.0
        weight_sum = 0.0
        for j in judgements:
            w = self.weights.get(j.axis, 0.0)
            score_sum += j.score * w
            weight_sum += w
        return round(score_sum / weight_sum, 4) if weight_sum > 0 else 0.0
