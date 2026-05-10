"""A/B compare model_a vs model_b on the same 4 test cases."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from feasibility_bench import EvalRunner, build_report, compare_models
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


async def main() -> None:
    cases = _load_cases()
    runner = EvalRunner()

    async def _bench(model_dir, label):
        briefs = _load_briefs(DATA_DIR / "briefs" / model_dir)
        pairs = [(b, cases[cid]) for b, cid in briefs if cid in cases]
        runs = await runner.run_many(pairs, model_label=label)
        return build_report(runs, model_label=label)

    rep_a, rep_b = await asyncio.gather(
        _bench("model_a", "claude-sonnet-4-7"),
        _bench("model_b", "claude-haiku-4-5"),
    )
    cmp = compare_models(rep_a, rep_b)

    winner_color = "green" if cmp.overall_winner == cmp.model_a_label else "yellow"
    console.print()
    console.print(
        Panel.fit(
            f"[bold]{cmp.model_a_label}[/bold] [dim]({cmp.a_overall_score:.3f})[/dim]  "
            f"vs  [bold]{cmp.model_b_label}[/bold] [dim]({cmp.b_overall_score:.3f})[/dim]\n"
            f"[{winner_color}]overall winner: {cmp.overall_winner}[/{winner_color}] · "
            f"Δ = {cmp.b_overall_score - cmp.a_overall_score:+.3f}",
            title="[cyan]A/B comparison · 4 cases[/cyan]",
            border_style="cyan",
        )
    )

    table = Table(title="Per-axis deltas")
    table.add_column("axis")
    table.add_column(cmp.model_a_label, justify="right")
    table.add_column(cmp.model_b_label, justify="right")
    table.add_column("Δ", justify="right")
    table.add_column("Δ%", justify="right")
    table.add_column("winner")
    for d in cmp.deltas:
        delta_color = "green" if d.delta > 0 else "red" if d.delta < 0 else "dim"
        winner_style = (
            "dim" if d.winner == "tie"
            else "green" if d.winner == cmp.model_b_label
            else "yellow"
        )
        pct = f"{d.delta_pct:+.1f}%" if d.delta_pct is not None else "—"
        table.add_row(
            d.axis,
            f"{d.model_a_score:.3f}",
            f"{d.model_b_score:.3f}",
            f"[{delta_color}]{d.delta:+.3f}[/{delta_color}]",
            pct,
            f"[{winner_style}]{d.winner}[/{winner_style}]",
        )
    console.print()
    console.print(table)
    console.print()


if __name__ == "__main__":
    asyncio.run(main())
