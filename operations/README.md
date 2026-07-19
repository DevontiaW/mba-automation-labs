# Operations Automation Lab

A semester of MBA operations management, turned into working software: the
concepts that would normally live in lecture slides and calculator
worksheets, rebuilt as tested Python and staged for the control layer an
autonomous operations agent would actually need to be deployable.

## The idea

`LESSON -> CODE -> LIBRARY -> AGENT`

1. **Lesson**: each notebook teaches one course chapter in its own words:
   the concept distilled, worked in an original example, with the source
   chapter named for anyone who wants to trace it back. No course or
   textbook text is reproduced here.
2. **Code**: every concept is exercised through parameterized examples.
   Change the inputs, re-run the cell, the operations math still holds.
3. **Library**: the functions the notebooks build are promoted into
   `operations_primitives/`, with each notebook's worked examples locked in
   as tests.
4. **Agent**: the primitives feed a policy engine that governs what an
   autonomous operations agent is allowed to claim: named rules, three
   severities, and a reconstructable decision log. `P01` runs that stack
   against every earlier chapter's own statistical caveats.

```
CHAPTER_MAP.md            chapter -> notebook crosswalk
operations_primitives/    the library (process flow, queueing, inventory,
                           forecasting, variability, policy engine...)
tests/                    pytest: every notebook example is asserted here
notebooks/
  lessons/                 the course track (O01..O10)
  agent/                   policy-engine notebook (P01)
```

## The running example: Larkspur Cycle Works

Every worked example in this lab is built around one fictional company,
invented for this repo and used nowhere else: **Larkspur Cycle Works**, a
small-batch bicycle manufacturer with an attached repair and service
counter. A frame-assembly line (four stations) carries the process-flow
and capacity chapters; the walk-in repair counter (one to several
mechanics) carries the queueing chapters; a parts warehouse (brake-pad
sets) carries the inventory chapters. All numbers (demand, lead times,
costs, arrival rates) are invented for clean arithmetic, not drawn from
any real company, case, or dataset.

## Repo tour

Every notebook is a stable link; anchors below won't move.

| Notebook | What it teaches | Library |
|---|---|---|
| <a id="o01"></a>[O01: Products, Processes, and Performance](notebooks/lessons/O01_products_processes_performance.ipynb) | The process view: any organization as inputs, a transformation, and outputs; sets up this lab's running example | n/a |
| <a id="o02"></a>[O02: Process Flow Measures](notebooks/lessons/O02_process_flow_measures.ipynb) | Inventory, flow rate, flow time, and Little's Law | `process.py` |
| <a id="o03"></a>[O03: Flow Time Analysis](notebooks/lessons/O03_flow_time_analysis.ipynb) | Theoretical vs. actual flow time; flow time efficiency | `process.py` |
| <a id="o04"></a>[O04: Flow Rate and Capacity](notebooks/lessons/O04_flow_rate_and_capacity.ipynb) | Capacity, the bottleneck, utilization, takt time, line balancing | `process.py` |
| <a id="o05"></a>[O05: Managing Flow Variability - Safety Inventory](notebooks/lessons/O05_safety_inventory.ipynb) | Safety stock and reorder point under demand and lead-time uncertainty; pooling | `inventory.py`, `variability.py` |
| <a id="o06"></a>[O06: Managing Flow Variability - Inventory Optimization](notebooks/lessons/O06_inventory_optimization.ipynb) | Economic order quantity; the total-cost formula's purchase-cost trap | `inventory.py` |
| <a id="o07"></a>[O07: Managing Flow Variability - Process Control](notebooks/lessons/O07_process_control_queueing.ipynb) | M/M/1 queueing; Kingman's approximation for general arrival/service variability | `queueing.py` |
| <a id="o08"></a>[O08: Managing Flow Variability - Safety Capacity](notebooks/lessons/O08_safety_capacity.ipynb) | Multi-server queueing (Erlang C), resource pooling, cost-optimal staffing | `queueing.py` |
| <a id="o09"></a>[O09: Demand Forecasting for Safety Stock](notebooks/lessons/O09_demand_forecasting.ipynb) | Moving average and exponential smoothing; forecast-error statistics | `forecasting.py` |
| <a id="o10"></a>[O10: Drivers of Supply Chain Performance](notebooks/lessons/O10_supply_chain_drivers.ipynb) | Total cost of ownership; a capstone reusing every earlier module | `inventory.py` (+ `process.py`, `queueing.py`) |
| <a id="p01"></a>[P01: The Operations Policy Engine](notebooks/agent/P01_operations_policy_engine.ipynb) | Named, sourced policies; block/review/info severities; confidence routing; a reconstructable decision log | `policies.py` |

See [`CHAPTER_MAP.md`](CHAPTER_MAP.md) for the full chapter crosswalk and
the notes on chapters that were not covered or that turned out to differ
from their own titles.

## The policy engine

Operations invariants are almost all statistical, not exact, and `P01`
exists because of that fact:

- Little's Law describes long-run averages, not any one observation, and
  needs a steady, representative window to be true.
- A safety-stock figure is a probability statement (it targets a service
  level; it does not guarantee one), conditioned on a stated demand-variance
  assumption.
- A queueing result (an expected wait, an expected queue length) depends
  entirely on which model produced it: M/M/1, M/M/s, or a general G/G/1
  approximation give different answers from the same utilization.

`P01` makes those conditions explicit and enforceable: named, sourced
policies (`queueing_stability_required`, `model_type_disclosed`,
`demand_variance_disclosed`, `service_level_definition_stated`,
`relevant_range`, `forecast_error_gate`, `steady_state_required`), three
severities (`block` / `review` / `info`), and a reconstructable decision
log recording exactly what an agent proposed, what it saw, and what fired.

## Quickstart

```bash
pip install -r requirements.txt
pytest                      # library test suite
jupyter lab                 # open any notebook, Run All
```

Every notebook is self-contained: it imports from `operations_primitives`
and ends with a self-check section that recomputes its examples and
asserts the results, the same assertions that back the pytest suite.

## What this is not

- **Not a staffing or inventory system.** The library models real
  operations-management formulas correctly and refuses malformed inputs;
  it is not a substitute for an actual ERP, WMS, or workforce-scheduling
  system, and makes no claim to production readiness beyond what the
  tests actually assert.
- **Every queueing and safety-stock result is model-conditioned.** An
  M/M/1 wait time is not a promise about a real, non-Markovian queue; a
  safety-stock figure targets a stated service level, it does not
  guarantee one. `P01`'s policies exist to keep those conditions attached
  to the numbers, not to make the numbers unconditionally true.
- **Course or textbook text is never reproduced.** Every chapter reference
  is a topic pointer back to the source course; the notebooks are original
  distillation and original worked examples (all set in the fictional
  Larkspur Cycle Works), not excerpts. This lab does not cite a specific
  commercial textbook title or page numbers; see `CHAPTER_MAP.md` for why.
- **A learning artifact, not a product.** The agent layer (`P01`)
  demonstrates governance patterns for an automated operations system; it
  is not a deployed operations product.

---

Devontae Williams
