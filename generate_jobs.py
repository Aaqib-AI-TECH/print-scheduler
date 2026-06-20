"""Generate a synthetic set of print jobs to schedule.

Each job has a processing time (minutes), a due date (minutes from the start of
the shift), and a paper stock. The stock matters because changing stock on a
press costs a changeover (setup) time, so grouping same-stock jobs is rewarded.

The instance is seeded, so it is reproducible and ships with the repo.

Usage:
    python generate_jobs.py --n 14 --seed 7
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

STOCKS = ["silk", "gloss", "uncoated", "matt"]
DATA_PATH = Path("data/jobs.json")


def generate(n: int, seed: int, due_lo: int, due_hi: int) -> dict:
    rng = random.Random(seed)
    jobs = []
    for i in range(n):
        proc = rng.choice([30, 45, 60, 90, 120, 150, 180, 240])
        stock = rng.choice(STOCKS)
        # Due dates are tight relative to the workload, so the shop is genuinely
        # overloaded and the order jobs run in really matters.
        due = rng.randint(due_lo, due_hi)
        jobs.append({
            "id": f"J{i+1:02d}",
            "proc": proc,
            "due": due,
            "stock": stock,
        })
    return {
        "jobs": jobs,
        "num_presses": 3,
        "changeover": 25,  # minutes lost when the next job uses a different stock
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=11)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--presses", type=int, default=3)
    parser.add_argument("--changeover", type=int, default=25)
    parser.add_argument("--due-lo", type=int, default=230)
    parser.add_argument("--due-hi", type=int, default=470)
    args = parser.parse_args()

    instance = generate(args.n, args.seed, args.due_lo, args.due_hi)
    instance["num_presses"] = args.presses
    instance["changeover"] = args.changeover

    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(instance, indent=2), encoding="utf-8")
    print(f"Wrote {len(instance['jobs'])} jobs, {instance['num_presses']} presses, "
          f"changeover {instance['changeover']} min to {DATA_PATH}")


if __name__ == "__main__":
    main()
