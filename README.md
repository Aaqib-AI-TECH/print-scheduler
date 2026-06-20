# Print-Shop Production Scheduling

A constraint-optimisation model that schedules print jobs across several presses
to hit due dates, and measures how much better it is than the first-in,
first-out order a shop would otherwise use.

![schedule comparison](results/schedule_comparison.png)

## Problem

A print shop has a queue of jobs and a few presses. Each job has a processing
time, a due date, and a paper stock. Changing the stock on a press costs a
changeover (setup time), so the order jobs run in matters twice over: it decides
which jobs are late, and how many changeovers the day incurs. Run the jobs in the
order they happened to arrive and you miss due dates and waste time switching
stock. The question is how much a proper schedule helps.

## Approach

The scheduler is built with OR-Tools CP-SAT. Each job is assigned to exactly one
press, and the jobs on each press are put in an order. Each press is modelled as
a circuit (depot, then a path through its jobs, back to depot), which is the
standard CP-SAT way to express sequence-dependent setup times: the changeover is
only paid when two consecutive jobs on the same press use different stock.

The objective minimises total tardiness, the sum over all jobs of how many
minutes each finishes past its due date. A makespan objective is also available
with `--objective makespan`. The model is compared against a FIFO baseline that
takes jobs in arrival order and puts each on whichever press is free first, which
is what an unscheduled shop effectively does.

Because the shop in the shipped instance is deliberately overloaded, the solver
runs to a time budget and reports the best schedule it finds, which is how
scheduling solvers are used in practice. With a lighter workload the same model
proves optimality outright.

## Results

From `python run.py` on the shipped instance (11 jobs, 3 presses, 25-minute
changeover):

| Metric | FIFO baseline | CP-SAT optimised | Improvement |
| --- | --- | --- | --- |
| Total tardiness (min) | 574 | 146 | 75% |
| Jobs late | 4 | 4 | - |
| Max tardiness (min) | 287 | 99 | 66% |
| Makespan (min) | 625 | 495 | 21% |

The optimised schedule cuts total tardiness by 75 percent and also finishes the
whole batch 21 percent sooner. The Gantt chart above shows why: the optimiser
groups same-stock jobs onto each press to avoid changeovers, where FIFO keeps
switching stock. The shop is overloaded enough that four jobs are unavoidably
late in both, but the optimiser slashes how late they are.

Your exact numbers print when you run it, and the table is written to
`results/results_table.md`.

## Setup and usage

```bash
pip install -r requirements.txt
python generate_jobs.py     # writes data/jobs.json (already included)
python run.py               # baseline vs optimised, table + Gantt chart
```

Options:

```bash
python run.py --objective makespan     # minimise makespan instead of tardiness
python run.py --time-limit 60          # give the solver longer
python generate_jobs.py --n 16 --seed 4 --due-lo 200 --due-hi 600   # new instance
```

## Repository structure

```
print-scheduler/
  README.md
  requirements.txt
  generate_jobs.py   synthetic job instance generator (seeded)
  baseline.py        FIFO baseline scheduler
  scheduler.py       CP-SAT constraint-optimisation model
  gantt.py           matplotlib Gantt chart
  run.py             runs both, compares, plots, writes the results table
  data/jobs.json     the scheduled instance
  results/           Gantt chart and results table (written by run.py)
```

## CV line

Modelled print-shop production scheduling as a constraint-optimisation problem in
OR-Tools CP-SAT, with sequence-dependent changeover times across multiple presses,
reducing total tardiness by 75 percent versus a first-in first-out baseline and
shortening makespan by 21 percent.
