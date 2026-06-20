"""First-in, first-out baseline scheduler.

The naive policy a shop without optimisation would use: take jobs in the order
they arrived and put each one on whichever press becomes free first, paying a
changeover whenever the stock differs from that press's previous job. It ignores
due dates entirely, which is exactly why it racks up tardiness.
"""

from __future__ import annotations


def schedule_fifo(jobs: list[dict], num_presses: int, changeover: int) -> list[dict]:
    """Return a schedule: list of {id, machine, start, end, due, stock, tardiness}."""
    press_free = [0] * num_presses          # when each press is next available
    press_stock = [None] * num_presses       # last stock run on each press
    result = []

    for job in jobs:  # arrival order = list order
        # Choose the press that lets this job start earliest, including setup.
        best_m, best_start = None, None
        for m in range(num_presses):
            setup = changeover if (press_stock[m] is not None and press_stock[m] != job["stock"]) else 0
            start = press_free[m] + setup
            if best_start is None or start < best_start:
                best_m, best_start = m, start

        end = best_start + job["proc"]
        press_free[best_m] = end
        press_stock[best_m] = job["stock"]
        tardiness = max(0, end - job["due"])
        result.append({
            "id": job["id"], "machine": best_m, "start": best_start, "end": end,
            "due": job["due"], "stock": job["stock"], "tardiness": tardiness,
        })

    return result
