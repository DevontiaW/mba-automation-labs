# Chapter Map: canonical crosswalk

This lab is built from an MBA operations management course covering process
analysis, capacity, managing variability (inventory and queueing), and
supply chain drivers. Chapters below follow the course's own numbering.
This lab does not cite a specific commercial textbook title, edition, or
page range: unlike the sibling accounting lab (which confirmed its two
source textbooks directly), this course's own materials cite an internal
"Course Packet" without a verifiable public title, and inventing a
citation would be worse than omitting one. Topic descriptions below are
original distillations; no textbook or course-packet text is reproduced
anywhere in this lab.

| Notebook | Chapter | Topic |
|----------|---------|-------|
| O01_products_processes_performance | Ch 1 | Products, Processes, and Performance (the process view of an organization; sets up this lab's fictional running example) |
| O02_process_flow_measures | Ch 3 | Process Flow Measures (inventory, flow rate, flow time; Little's Law) |
| O03_flow_time_analysis | Ch 4 | Flow Time Analysis (theoretical vs. actual flow time; flow time efficiency) |
| O04_flow_rate_and_capacity | Ch 5 | Flow Rate and Capacity (capacity, bottleneck, utilization, takt time, line balancing) |
| O05_safety_inventory | Ch 6 | Managing Flow Variability: Safety Inventory (safety stock, reorder point, demand and lead-time uncertainty) |
| O06_inventory_optimization | Ch 7 | Managing Flow Variability: Inventory Optimization (economic order quantity) |
| O07_process_control_queueing | Ch 8 | Managing Flow Variability: Process Control (see note below: content is queueing wait-time variability, not statistical process control) |
| O08_safety_capacity | Ch 9 | Managing Flow Variability: Safety Capacity (multi-server queueing, resource pooling, cost-optimal staffing) |
| O09_demand_forecasting | supplementary | Demand Forecasting for Safety Stock (not tied to a single chapter; feeds O05's sigma_demand assumption) |
| O10_supply_chain_drivers | Ch 10 | Drivers of Supply Chain Performance (total cost of ownership; synthesis capstone reusing O02-O09's primitives) |
| P01_operations_policy_engine | agent track | The Operations Policy Engine (not tied to a single chapter; governance layer synthesized across the whole lab) |

## Notes

- **Chapter 2 ("Operations Strategy") is not covered.** Its source material
  is qualitative (strategy positioning, no formulas or worked
  calculators), so it carries no quantitative primitive to build or test
  against. This mirrors the sibling accounting lab's own practice of
  noting uncovered chapters rather than manufacturing content for them.
- **Chapter 8's title is "Process Control," but its actual formulas are
  queueing wait-time formulas** (utilization, the M/M/1 queue, and the
  general single-server approximation known as Kingman's formula), not
  statistical process control (control charts, Cp/Cpk). This lab follows
  the content, not the title: O07 is built from what chapter 8 actually
  contains. No separate SPC/control-chart module exists in this lab
  because the source material under that title does not cover it.
- **No linear-programming / tactical-capacity module was built.** The
  source material for this course includes a spreadsheet-based in-class
  LP example, but no coded, working LP solver comparable to the queueing
  simulator, the inventory game calculator, or the queueing calculator
  that O02-O09 port their formula logic from. Per this lab's scope rule
  (quality over completeness; build from what actually has working
  reference code, not from a title on a syllabus), this module was not
  built. See `BUILD_NOTES_for-essay.md` for the fuller reasoning.
- O09 (forecasting) and P01 (the policy engine) are, like the sibling
  accounting lab's own agent-track notebooks, not tied to a single
  numbered chapter; each notebook's own Pointers section states what it
  draws on.
