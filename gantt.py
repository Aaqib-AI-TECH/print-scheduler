"""Gantt chart rendering for print-shop schedules."""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")  # write files without a display
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

STOCK_COLOURS = {
    "silk": "#4C72B0",
    "gloss": "#DD8452",
    "uncoated": "#55A868",
    "matt": "#C44E52",
}


def _draw(ax, schedule: list[dict], num_presses: int, changeover: int, title: str) -> None:
    for task in schedule:
        colour = STOCK_COLOURS.get(task["stock"], "#888888")
        ax.barh(task["machine"], task["end"] - task["start"], left=task["start"],
                height=0.6, color=colour, edgecolor="white")
        # Outline tardy jobs in red so lateness is visible.
        if task["tardiness"] > 0:
            ax.barh(task["machine"], task["end"] - task["start"], left=task["start"],
                    height=0.6, fill=False, edgecolor="#b30000", linewidth=2.0)
        ax.text((task["start"] + task["end"]) / 2, task["machine"], task["id"],
                ha="center", va="center", color="white", fontsize=8, fontweight="bold")

    ax.set_yticks(range(num_presses))
    ax.set_yticklabels([f"Press {m+1}" for m in range(num_presses)])
    ax.invert_yaxis()
    ax.set_xlabel("Minutes from start of shift")
    total_tard = sum(t["tardiness"] for t in schedule)
    late = sum(1 for t in schedule if t["tardiness"] > 0)
    ax.set_title(f"{title}\nTotal tardiness {total_tard} min, {late} job(s) late")


def plot_comparison(fifo, optimised, num_presses, changeover, out_path: str) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    _draw(axes[0], fifo, num_presses, changeover, "FIFO baseline")
    _draw(axes[1], optimised, num_presses, changeover, "CP-SAT optimised")

    legend = [Patch(facecolor=c, label=s) for s, c in STOCK_COLOURS.items()]
    legend.append(Patch(facecolor="white", edgecolor="#b30000", linewidth=2, label="late job"))
    fig.legend(handles=legend, loc="lower center", ncol=len(legend), frameon=False)
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    fig.savefig(out_path, dpi=130)
    plt.close(fig)
