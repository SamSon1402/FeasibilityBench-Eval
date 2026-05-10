"""Reporter — aggregates EvalRun list into a BenchmarkReport.

Computes per-axis mean/min/max/pass-rate across all test cases.
"""

from __future__ import annotations

import uuid
from collections import defaultdict

from feasibility_bench.models import (
    AxisAggregate,
    BenchmarkReport,
    EvalRun,
)


def build_report(runs: list[EvalRun], model_label: str) -> BenchmarkReport:
    """Aggregate a list of EvalRuns into a BenchmarkReport."""
    if not runs:
        raise ValueError("Cannot build a report from zero runs")

    # Group judgements by axis
    by_axis: dict[str, list[float]] = defaultdict(list)
    pass_by_axis: dict[str, list[bool]] = defaultdict(list)
    for run in runs:
        for j in run.judgements:
            by_axis[j.axis].append(j.score)
            pass_by_axis[j.axis].append(j.passed)

    aggregates: list[AxisAggregate] = []
    for axis, scores in by_axis.items():
        passes = pass_by_axis[axis]
        aggregates.append(
            AxisAggregate(
                axis=axis,
                mean_score=round(sum(scores) / len(scores), 4),
                min_score=round(min(scores), 4),
                max_score=round(max(scores), 4),
                pass_rate=round(sum(1 for p in passes if p) / len(passes), 4),
                n_cases=len(scores),
            )
        )

    overall_score = sum(r.weighted_score for r in runs) / len(runs)
    n_passed = sum(1 for r in runs if r.overall_passed)

    return BenchmarkReport(
        report_id=str(uuid.uuid4()),
        model_label=model_label,
        n_cases=len(runs),
        n_passed=n_passed,
        weighted_overall_score=round(overall_score, 4),
        by_axis=sorted(aggregates, key=lambda a: a.axis),
        case_runs=runs,
    )
