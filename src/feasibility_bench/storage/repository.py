"""Repository for eval runs and benchmark reports."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from feasibility_bench.models import (
    BenchmarkReport,
    EvalRun,
    JudgementResult,
)
from feasibility_bench.storage.db import (
    BenchmarkReportRow,
    Database,
    EvalRunRow,
    JudgementRow,
)


class EvalRepository:
    def __init__(self, db: Database):
        self.db = db

    async def save_run(self, run: EvalRun) -> None:
        async with self.db.session() as sess:
            existing = await sess.get(EvalRunRow, run.run_id)
            if existing is not None:
                return
            row = EvalRunRow(
                run_id=run.run_id,
                case_id=run.case_id,
                brief_id=run.brief_id,
                model_label=run.model_label,
                weighted_score=run.weighted_score,
                overall_passed=run.overall_passed,
                started_at=run.started_at,
                duration_ms=run.duration_ms,
            )
            sess.add(row)
            for j in run.judgements:
                sess.add(
                    JudgementRow(
                        run_id=run.run_id,
                        axis=j.axis,
                        score=j.score,
                        passed=j.passed,
                        threshold=j.threshold,
                        reasoning=j.reasoning,
                        details=j.details,
                    )
                )
            await sess.commit()

    async def get_run(self, run_id: str) -> EvalRun | None:
        async with self.db.session() as sess:
            stmt = (
                select(EvalRunRow)
                .where(EvalRunRow.run_id == run_id)
                .options(selectinload(EvalRunRow.judgements))
            )
            row = (await sess.execute(stmt)).scalar_one_or_none()
            if row is None:
                return None
            return _row_to_run(row)

    async def list_runs_for_model(self, model_label: str) -> list[EvalRun]:
        async with self.db.session() as sess:
            stmt = (
                select(EvalRunRow)
                .where(EvalRunRow.model_label == model_label)
                .order_by(EvalRunRow.started_at.desc())
                .options(selectinload(EvalRunRow.judgements))
            )
            rows = (await sess.execute(stmt)).scalars().all()
            return [_row_to_run(r) for r in rows]

    async def save_report(self, report: BenchmarkReport) -> None:
        async with self.db.session() as sess:
            existing = await sess.get(BenchmarkReportRow, report.report_id)
            if existing is not None:
                return
            sess.add(
                BenchmarkReportRow(
                    report_id=report.report_id,
                    model_label=report.model_label,
                    generated_at=report.generated_at,
                    n_cases=report.n_cases,
                    n_passed=report.n_passed,
                    weighted_overall_score=report.weighted_overall_score,
                    payload=report.model_dump(mode="json"),
                )
            )
            await sess.commit()

    async def get_report(self, report_id: str) -> BenchmarkReport | None:
        async with self.db.session() as sess:
            row = await sess.get(BenchmarkReportRow, report_id)
            return BenchmarkReport(**row.payload) if row else None


def _row_to_run(row: EvalRunRow) -> EvalRun:
    return EvalRun(
        run_id=row.run_id,
        case_id=row.case_id,
        brief_id=row.brief_id,
        model_label=row.model_label,
        weighted_score=row.weighted_score,
        overall_passed=row.overall_passed,
        started_at=row.started_at,
        duration_ms=row.duration_ms,
        judgements=[
            JudgementResult(
                axis=j.axis,
                score=j.score,
                passed=j.passed,
                threshold=j.threshold,
                reasoning=j.reasoning,
                details=j.details,
            )
            for j in row.judgements
        ],
    )
