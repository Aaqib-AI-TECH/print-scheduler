"""Constraint-optimisation scheduler using OR-Tools CP-SAT.

Assigns each print job to one of the presses and orders the jobs on each press to
minimise total tardiness (or makespan). Changeover (setup) time is
sequence-dependent: it is only paid when consecutive jobs on the same press use
different paper stock. Each press is modelled as a circuit (depot -> jobs ->
depot), which is the standard CP-SAT way to express sequence-dependent setups.
"""

from __future__ import annotations

from ortools.sat.python import cp_model


def _setup(stock_a: str, stock_b: str, changeover: int) -> int:
    return 0 if stock_a == stock_b else changeover


def solve_schedule(
    jobs: list[dict],
    num_presses: int,
    changeover: int,
    objective: str = "tardiness",
    time_limit: float = 15.0,
) -> tuple[list[dict], str]:
    """Return (schedule, solver_status_name).

    schedule: list of {id, machine, start, end, due, stock, tardiness}.
    """
    n = len(jobs)
    proc = [j["proc"] for j in jobs]
    due = [j["due"] for j in jobs]
    stock = [j["stock"] for j in jobs]
    horizon = sum(proc) + n * changeover

    model = cp_model.CpModel()

    start = [model.NewIntVar(0, horizon, f"start_{i}") for i in range(n)]
    end = [model.NewIntVar(0, horizon, f"end_{i}") for i in range(n)]
    for i in range(n):
        model.Add(end[i] == start[i] + proc[i])

    # present[i][m] = job i runs on press m.
    present = [[model.NewBoolVar(f"present_{i}_{m}") for m in range(num_presses)]
               for i in range(n)]
    for i in range(n):
        model.AddExactlyOne(present[i][m] for m in range(num_presses))

    # Per-press circuit over nodes: 0 = depot, i+1 = job i.
    for m in range(num_presses):
        arcs = []
        empty = model.NewBoolVar(f"empty_{m}")
        arcs.append((0, 0, empty))  # depot self-loop when press m is unused
        for i in range(n):
            # self-loop when job i is NOT on this press
            arcs.append((i + 1, i + 1, present[i][m].Not()))
            first = model.NewBoolVar(f"first_{i}_{m}")
            last = model.NewBoolVar(f"last_{i}_{m}")
            arcs.append((0, i + 1, first))
            arcs.append((i + 1, 0, last))
            for k in range(n):
                if i == k:
                    continue
                seq = model.NewBoolVar(f"seq_{i}_{k}_{m}")
                arcs.append((i + 1, k + 1, seq))
                # If i immediately precedes k on press m, enforce timing + setup.
                model.Add(start[k] >= end[i] + _setup(stock[i], stock[k], changeover)).OnlyEnforceIf(seq)
        model.AddCircuit(arcs)

    # Tardiness variables.
    tardy = [model.NewIntVar(0, horizon, f"tardy_{i}") for i in range(n)]
    for i in range(n):
        model.Add(tardy[i] >= end[i] - due[i])

    makespan = model.NewIntVar(0, horizon, "makespan")
    for i in range(n):
        model.Add(makespan >= end[i])

    if objective == "makespan":
        model.Minimize(makespan)
    else:
        model.Minimize(sum(tardy))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    solver.parameters.random_seed = 42
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return [], solver.StatusName(status)

    schedule = []
    for i in range(n):
        machine = next(m for m in range(num_presses) if solver.Value(present[i][m]) == 1)
        s = solver.Value(start[i])
        e = solver.Value(end[i])
        schedule.append({
            "id": jobs[i]["id"], "machine": machine, "start": s, "end": e,
            "due": due[i], "stock": stock[i], "tardiness": max(0, e - due[i]),
        })
    return schedule, solver.StatusName(status)
