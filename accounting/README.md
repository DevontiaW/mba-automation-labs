# Accounting Automation Lab

A semester of MBA accounting, turned into working software: the concepts
that would normally live in lecture notes and homework packets, rebuilt as
tested Python and staged for the control layer an autonomous accounting
agent would actually need to be deployable.

## The idea

`LESSON -> CODE -> LIBRARY -> AGENT`

1. **Lesson**: each notebook teaches one textbook chapter in its own
   words: the concept distilled, worked in an original example, with
   page-cited references back to the textbook for anyone who wants to go
   deeper. Textbook text is never reproduced here.
2. **Code**: every concept is exercised through parameterized examples.
   Change the inputs, re-run the cell, and the accounting still holds.
3. **Library**: the functions the notebooks build are promoted into
   `accounting_primitives/`, with each notebook's worked examples locked in
   as tests.
4. **Agent**: the primitives feed a policy engine that governs what an
   autonomous accounting agent is allowed to do: named rules, confidence
   routing, and a reconstructable decision log. Two flagship notebooks
   (`A01`, `A02`) run that whole stack against live SEC filings.

```
CHAPTER_MAP.md            chapter -> notebook -> textbook page crosswalk
accounting_primitives/    the library (journal entries, AR aging, inventory
                           costing, depreciation, CVP, budgeting, variances,
                           SEC EDGAR client, ontology, policy engine...)
tests/                    pytest: every notebook example is asserted here
notebooks/
  financial/               DeFond track   (F01..F12)
  managerial/               Mowen track    (M01..M11)
  agent/                   policy engine + live-data agent notebooks
```

## Repo tour

Every notebook is a stable link; anchors below won't move.

### Financial track (DeFond, *Financial Accounting for MBAs* 3e)

| Notebook | What it teaches | Library |
|---|---|---|
| <a id="f01"></a>[F01: Intro to Financial Statements](notebooks/financial/F01_intro_financial_statements.ipynb) | The accounting equation and the four articulated statements | previews `journal.py` |
| <a id="f03"></a>[F03: Accrual Accounting](notebooks/financial/F03_accrual_accounting.ipynb) | Adjusting entries; the journal engine's debits-equal-credits invariant | `journal.py` |
| <a id="f04"></a>[F04: Reporting Objectives](notebooks/financial/F04_reporting_objectives.ipynb) | Relevance, faithful representation, materiality as acceptance criteria | n/a |
| <a id="f05"></a>[F05: Internal Controls](notebooks/financial/F05_internal_controls.ipynb) | Fraud triangle, COSO/SOX, cash controls: why the policy engine exists | n/a |
| <a id="f06"></a>[F06: Receivables](notebooks/financial/F06_receivables.ipynb) | Bad-debt estimation: percent-of-sales vs. aging methods | `receivables.py` |
| <a id="f07"></a>[F07: Inventory Costing](notebooks/financial/F07_inventory.ipynb) | FIFO / LIFO / weighted-average; lower of cost or NRV | `inventory.py` |
| <a id="f08"></a>[F08: Operating Assets](notebooks/financial/F08_operating_assets.ipynb) | Capitalization, depreciation methods, disposals | `assets.py` |
| <a id="f09"></a>[F09: Liabilities](notebooks/financial/F09_liabilities.ipynb) | Leases, contingencies, on-balance-sheet recognition judgment | uses `ratios.py` |
| <a id="f10"></a>[F10: Stockholders' Equity](notebooks/financial/F10_stockholders_equity.ipynb) | Equity transactions: low-volume, high-scrutiny bookkeeping | `equity.py` |
| <a id="f12"></a>[F12: Statement Analysis](notebooks/financial/F12_statement_analysis.ipynb) | Horizontal, vertical, and ratio analysis: what each number can't tell you | `ratios.py` |

### Managerial track (Mowen/Hansen/Heitger, *Managerial Accounting* 8e)

| Notebook | What it teaches | Library |
|---|---|---|
| <a id="m01"></a>[M01: Intro to Managerial Accounting](notebooks/managerial/M01_intro_managerial.ipynb) | The accountant-bot's charter: who consumes managerial output and why | n/a |
| <a id="m02"></a>[M02: Cost Concepts](notebooks/managerial/M02_cost_concepts.ipynb) | Product cost structure; how costs flow through manufacturing inventories | `costing.py` |
| <a id="m03"></a>[M03: Cost Behavior](notebooks/managerial/M03_cost_behavior.ipynb) | Fixed/variable cost separation: the input every planning module needs | `cost_behavior.py` |
| <a id="m04"></a>[M04: Job-Order Costing](notebooks/managerial/M04_job_order_costing.ipynb) | Overhead application: set a rate, apply it, reconcile at year end | `job_costing.py` |
| <a id="m05"></a>[M05: Activity-Based Costing](notebooks/managerial/M05_abc.ipynb) | Charging products for the activities they actually consume | `abc_costing.py` |
| <a id="m07"></a>[M07: Cost-Volume-Profit](notebooks/managerial/M07_cvp.ipynb) | Break-even, target profit, multi-product CVP, sensitivity | `cvp.py` |
| <a id="m08"></a>[M08: Tactical Decisions](notebooks/managerial/M08_tactical_decisions.ipynb) | Relevance filtering: special order, make-or-buy, drop-the-line | `tactical.py` |
| <a id="m09"></a>[M09: Budgeting](notebooks/managerial/M09_budgeting.ipynb) | The master budget as a dependency graph: sales drives everything | `budgeting.py` |
| <a id="m10"></a>[M10: Standard Costing & Variances](notebooks/managerial/M10_standard_costing.ipynb) | Decomposing actual-vs-standard gaps into price and efficiency variances | `variances.py` |
| <a id="m11"></a>[M11: Performance Evaluation](notebooks/managerial/M11_performance_eval.ipynb) | ROI, margin/turnover, residual income, and how each distorts incentives | `performance.py` |

### Agent track: where the primitives become a governed system

| Notebook | What it teaches | Library |
|---|---|---|
| <a id="p01"></a>[P01: The Policy Engine](notebooks/agent/P01_policy_engine.ipynb) | Named, sourced rules; block/review/info severities; confidence routing; a reconstructable decision log | `policies.py` |
| <a id="a01"></a>[A01: Live 10-K Analysis](notebooks/agent/A01_live_10k_pg_vs_cl.ipynb) | P&G vs. Colgate ratios computed from live SEC EDGAR filings, policy-gated before publishing | `edgar.py`, `ratios.py`, `policies.py` |
| <a id="a02"></a>[A02: The Context Graph](notebooks/agent/A02_context_graph.ipynb) | Segment-level ontology, agent traversal, and a one-page signable decision record | `ontology.py`, `edgar.py`, `policies.py` |

See [`CHAPTER_MAP.md`](CHAPTER_MAP.md) for the full chapter/page crosswalk.

## The policy engine (the headline piece)

The lesson notebooks each end with "policy notes for the agent layer." P01
is that layer, made concrete. It's the difference between "code that can
compute an accounting number" and "a system deployable inside an actual
control environment":

- **Named, sourced policies**: every rule traces to the chapter or
  framework it distills (`adjusting_entry_no_cash`, `balanced_entry`,
  `provenance_required`, `materiality_gate`, `variance_investigation`,
  `fit_quality`, `fiscal_alignment`, `relevant_range`...). Nothing is a
  magic number; every threshold has a stated source.
- **Three severities, not a binary pass/fail**: `block` (the action
  cannot proceed because an invariant is violated), `review` (proceeds only
  through a human queue), `info` (recorded, no gate). Real governance
  isn't allow/deny; it's routing.
- **Confidence routing**: for anything that clears the policy gate, who
  posts it next depends on the agent's confidence, not just whether the
  numbers balance.
- **A reconstructable decision log**: every evaluation records what the
  agent proposed, the full context it saw, which policies fired, and the
  outcome (a COSO-style audit trail for an AI-run process, replayable
  after the fact).

## A01 / A02: the live-data proof

Everything above is proven against invented numbers so the arithmetic is
easy to audit. A01 and A02 remove that safety net: they run the same
primitives against P&G's and Colgate's *actual* FY2025 10-K filings, pulled
from the SEC's free EDGAR XBRL API.

- **A01** computes a six-metric ratio panel from live filing data, and
  then runs it through the policy engine, which correctly refuses to let
  the comparison stand uncaveated (mismatched fiscal year-ends, an
  equity denominator shrunk by buybacks).
- **A02** goes one level deeper: builds a segment-level context graph from
  each company's own disclosed business-segment footnote, traverses it to
  find real vs. apparent competitive overlap, and ends in a one-page
  **decision record**: an evidence table with per-figure SEC provenance
  (accession number, concept tag, filing date), the policies that fired,
  and a human-signature block. A rendered copy is at
  [`notebooks/agent/A02_decision_record.html`](notebooks/agent/A02_decision_record.html).

Every number in both notebooks carries its own SEC provenance. Filing
snapshots are bundled in `data/` so both notebooks re-run fully offline;
point them at a different filer by changing the CIK.

## Quickstart

```bash
pip install -r requirements.txt
pytest                      # library test suite
jupyter lab                 # open any notebook, Run All
```

Every notebook is self-contained: it imports from `accounting_primitives`
and ends with a self-check section that recomputes its examples and
asserts the results: the same assertions that back the pytest suite.

A01 and A02 re-run offline against the bundled snapshots by default. To
pull live data instead, set `SEC_EDGAR_USER_AGENT` (the SEC asks API
callers to identify themselves, e.g. `export
SEC_EDGAR_USER_AGENT="your-project (you@example.com)"`).

## What this is not

- **Not audit software.** The policy engine models governance patterns; it
  is not a substitute for an actual audit, controls assessment, or
  professional judgment.
- **Not tax advice.** Nothing here should be used to prepare a filing or
  make a tax decision.
- **Textbook text is never reproduced.** Every chapter reference is a
  page-cited pointer back to the source textbook (DeFond 3e; Mowen/Hansen/
  Heitger 8e); the notebooks are original distillation and original
  worked examples, not excerpts.
- **A learning artifact, not a product.** The agent layer (P01/A01/A02)
  demonstrates governance patterns for an automated accounting system; it
  is not a deployed accounting product and makes no claims about
  production readiness beyond what the tests actually assert.

---

Devontae Williams
