"""Render a colored heatmap (cases × axes) for both models side-by-side."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from feasibility_bench import EvalRunner
from feasibility_bench.models import Brief, TestCase

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def _load_cases():
    return {
        c.case_id: c
        for c in (
            TestCase(**json.loads(p.read_text(encoding="utf-8")))
            for p in (DATA_DIR / "test_cases").glob("*.json")
        )
    }


def _load_briefs(model_dir: Path):
    out = []
    for p in sorted(model_dir.glob("*.json")):
        payload = json.loads(p.read_text(encoding="utf-8"))
        case_id = payload.pop("_case_id")
        out.append((Brief(**payload), case_id))
    return out


def _color_score(s: float) -> str:
    if s >= 0.9:
        return f"[bold green]{s:.2f}[/bold green]"
    if s >= 0.75:
        return f"[bold yellow]{s:.2f}[/bold yellow]"
    if s >= 0.5:
        return f"[bold red]{s:.2f}[/bold red]"
    return f"[bold white on red]{s:.2f}[/bold white on red]"


async def heatmap_for(model_dir, label):
    cases = _load_cases()
    briefs = _load_briefs(DATA_DIR / "briefs" / model_dir)
    pairs = [(b, cases[cid]) for b, cid in briefs if cid in cases]
    runner = EvalRunner()
    runs = await runner.run_many(pairs, model_label=label)

    axes = sorted({j.axis for r in runs for j in r.judgements})

    table = Table(title=f"{label} — heatmap", show_header=True, header_style="dim")
    table.add_column("case", overflow="fold", min_width=18)
    for axis in axes:
        table.add_column(axis[:5], justify="center", min_width=5)
    table.add_column("overall", justify="right", min_width=8, style="bold")
    table.add_column("✓", justify="center")

    for run in runs:
        scores = {j.axis: j.score for j in run.judgements}
        row = [run.case_id]
        for axis in axes:
            row.append(_color_score(scores.get(axis, 0.0)))
        row.append(f"{run.weighted_score:.3f}")
        row.append("[green]✓[/green]" if run.overall_passed else "[red]✕[/red]")
        table.add_row(*row)

    console.print()
    console.print(table)


async def main() -> None:
    await heatmap_for("model_a", "claude-sonnet-4-7")
    await heatmap_for("model_b", "claude-haiku-4-5")
    console.print()


if __name__ == "__main__":
    asyncio.run(main())
