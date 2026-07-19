# MBA Automation Labs

What happens when you treat a graduate business course as a software spec?

Each lab in this repo converts one MBA course into working software using the same four-step pattern:

1. **Lesson**: each executed notebook teaches one textbook chapter in its own words, with original parameterized examples in a shared fictional universe.
2. **Code**: every concept runs as code with asserted results, not prose claims.
3. **Library**: the functions the notebooks build are promoted into a tested Python package.
4. **Agent**: the library feeds a policy layer that governs what an automated agent may claim, and a context layer that knows what else bears on a number.

The point is not "AI that does homework." The point is the control stack that makes a domain agent deployable: primitives that compute correctly, policies that refuse bad questions instead of answering them badly, and context that ties a number to the world it lives in. The agent surfaces evidence. The human signs the decision.

The pattern is domain agnostic. Accounting and operations are the first two cases. Any course with a quantitative core fits.

## Labs

| Lab | Domain | Status | Highlights |
|-----|--------|--------|------------|
| [accounting/](accounting/) | Financial + managerial accounting | Complete: 23 executed notebooks, 201 tests | Double-entry journal engine that refuses unbalanced entries. Policy engine with block/review/info severities and a reconstructable decision log. Live P&G vs Colgate FY2025 10-K analysis from SEC EDGAR with per-figure provenance. One-page decision record. |
| [operations/](operations/) | Operations management | Complete: 11 executed notebooks, 112 tests | Process-flow and capacity primitives built around Little's Law and bottleneck analysis. Queueing (M/M/1, Erlang C, Kingman's approximation) with resource-pooling and cost-optimal staffing. Safety-stock and EOQ primitives that keep an item's true total cost from being silently understated. A policy engine gating queueing and safety-stock claims on their model and variance assumptions. |

## Running a lab

Each lab is self-contained. Its README carries the chapter map and stable links to every notebook.

```bash
cd accounting   # or: cd operations
pip install -r requirements.txt
pytest        # every notebook example is asserted here
jupyter lab   # then open notebooks/
```

Accounting's live-data notebooks (SEC EDGAR) ship with offline snapshots in `data/`, so everything runs without network access. To refetch live, set `SEC_EDGAR_USER_AGENT` as described in `accounting_primitives/edgar.py`. Operations has no live-data notebooks; every example runs from invented numbers.

## Author

Devontae Williams. MBA candidate and AI strategist. This repo is the public record of a working method: coursework in, working software out.
