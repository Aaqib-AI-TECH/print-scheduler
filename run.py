"""Run the baseline and the optimiser, compare them, and produce outputs.

Usage:
    python run.py                 # uses data/jobs.json, minimises tardiness
    python run.py --objective makespan
    python run.py --time-limit 30
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baseline import schedule_fifo
from scheduler import solve_schedule
from gantt import plot_comparison

DATA_PATH = Path("data/jobs.json")
RESULTS_DIR = Path("results")


def metrics(schedule: list[dict]) -> dict:
    total_tardiness = sum(t["tardiness"] for t in schedule)
    makespan = max((t["end"] for t in schedule), default=0)
    late = sum(1 for t in schedule if t["tardiness"] > 0)
    max_tardiness = max((t["tardiness"] for t in schedule), default=0)
    return {
        "total_tardiness": total_tardiness,
        "makespan": makespan,
        "jobs_late": late,
        "max_tardiness": max_tardiness,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--objective", choices=["tardiness", "makespan"], default="tardiness")
    parser.add_argument("--time-limit", type=float, default=30.0)
    args = parser.parse_args()

    instance = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    jobs = instance["jobs"]
    num_presses = instance["num_presses"]
    changeover = instance["changeover"]

    fifo = schedule_fifo(jobs, num_presses, changeover)
    optimised, status = solve_schedule(
        jobs, num_presses, changeover, objective=args.objective, time_limit=args.time_limit
    )
    if not optimised:
        print(f"Solver returned no schedule (status: {status}).")
        return

    fifo_m = metrics(fifo)
    opt_m = metrics(optimised)

    def improvement(key: str) -> float:
        base = fifo_m[key]
        if base == 0:
            return 0.0
        return (base - opt_m[key]) / base * 100.0

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    plot_comparison(fifo, optimised, num_presses, changeover,
                    str(RESULTS_DIR / "schedule_comparison.png"))

    # Build a results table.
    rows = [
        "| Metric | FIFO baseline | CP-SAT optimised | Improvement |",
        "| --- | --- | --- | --- |",
        f"| Total tardiness (min) | {fifo_m['total_tardiness']} | {opt_m['total_tardiness']} | {improvement('total_tardiness'):.0f}% |",
        f"| Jobs late | {fifo_m['jobs_late']} | {opt_m['jobs_late']} | - |",
        f"| Max tardiness (min) | {fifo_m['max_tardiness']} | {opt_m['max_tardiness']} | {improvement('max_tardiness'):.0f}% |",
        f"| Makespan (min) | {fifo_m['makespan']} | {opt_m['makespan']} | {improvement('makespan'):.0f}% |",
    ]
    table = "\n".join(rows)
    (RESULTS_DIR / "results_table.md").write_text(table + "\n", encoding="utf-8")

    status_note = ("proven optimal" if status == "OPTIMAL"
                   else "best schedule found within the time budget")
    print(f"Optimiser status: {status} ({status_note})\nObjective: {args.objective}\n")
    print(table)
    print(f"\nHeadline: total tardiness reduced by {improvement('total_tardiness'):.0f}% "
          f"versus FIFO ({fifo_m['total_tardiness']} -> {opt_m['total_tardiness']} min).")
    print(f"Gantt chart saved to {RESULTS_DIR / 'schedule_comparison.png'}")


if __name__ == "__main__":
    main()
