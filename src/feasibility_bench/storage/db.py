"""Async SQLAlchemy 2.0 schema for persisting eval runs.

Tables:
- eval_runs    — one row per (TestCase × Brief × model) eval
- judgements   — per-axis result for each eval run
- benchmark_reports — aggregate report rows for trend analysis
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class EvalRunRow(Base):
    __tablename__ = "eval_runs"

    run_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(String, index=True)
    brief_id: Mapped[str] = mapped_column(String, index=True)
    model_label: Mapped[str] = mapped_column(String, index=True)
    weighted_score: Mapped[float] = mapped_column(Float)
    overall_passed: Mapped[bool] = mapped_column(Boolean)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    duration_ms: Mapped[float] = mapped_column(Float)

    judgements: Mapped[list[JudgementRow]] = relationship(  # noqa: F821
        back_populates="run", cascade="all, delete-orphan"
    )


class JudgementRow(Base):
    __tablename__ = "judgements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String, ForeignKey("eval_runs.run_id"), index=True)
    axis: Mapped[str] = mapped_column(String)
    score: Mapped[float] = mapped_column(Float)
    passed: Mapped[bool] = mapped_column(Boolean)
    threshold: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str] = mapped_column(String)
    details: Mapped[dict] = mapped_column(JSON)

    run: Mapped[EvalRunRow] = relationship(back_populates="judgements")


class BenchmarkReportRow(Base):
    __tablename__ = "benchmark_reports"

    report_id: Mapped[str] = mapped_column(String, primary_key=True)
    model_label: Mapped[str] = mapped_column(String, index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    n_cases: Mapped[int] = mapped_column(Integer)
    n_passed: Mapped[int] = mapped_column(Integer)
    weighted_overall_score: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict] = mapped_column(JSON)  # Full BenchmarkReport dump


class Database:
    def __init__(self, db_path: str = "feasibility_bench.db"):
        self.url = f"sqlite+aiosqlite:///{db_path}"
        self.engine = create_async_engine(self.url, echo=False, future=True)
        self.session_factory = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def create_all(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.session_factory() as sess:
            yield sess

    async def close(self) -> None:
        await self.engine.dispose()


async def init_db(db_path: str = "feasibility_bench.db") -> Database:
    db = Database(db_path)
    await db.create_all()
    return db
