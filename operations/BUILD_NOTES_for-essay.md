# Build notes: what broke or surprised me in translation

Notes for the companion essay on porting a course's calculators into a
tested library. Kept free of any course, professor, or platform specifics;
every number below is reproducible from this lab's own tests and notebooks.

## 1. A "total cost" formula that quietly drops the biggest number in it

The source material's own inventory-optimization chapter shows two
"total cost" formulas within the same reference page. One includes the
item's purchase cost:

    Total Annual Cost = (D/Q) x S + (Q/2) x H + D x C

A few sections later, a "formula summary" box on the same page drops the
last term entirely:

    Total Cost = (D/Q) x S + (Q/2) x H

Both are defensible. D x C does not depend on Q, so it never changes the
EOQ optimum, and it's common practice to drop it when the point is finding
Q*. But D x C is very often the largest dollar figure attached to the
item, and a summary box that drops it without saying so invites reading
"total cost" as "what we spend on this item," which it is not.

I only noticed the discrepancy because I built `eoq_total_cost()` to
return the ordering+holding trade-off and the full grand total as two
separate, explicitly-named fields, rather than one number, and then ran
both through a worked example to sanity-check them. On this lab's own
brake-pad example (annual demand 7,200 units, $40 order cost, $18 unit
cost, 25% holding rate):

- Ordering + holding trade-off (what EOQ actually optimizes): **$1,609.97/yr**
- Purchase cost alone (D x C): **$129,600/yr**
- Grand total: **$131,209.97/yr**

The purchase cost is about 80x the trade-off total. If a downstream
report had used the trimmed "formula summary" version and called it
"total inventory cost for this item," it would have understated the real
figure by two orders of magnitude, quietly and without any error message,
because the trimmed formula is not wrong, it is just answering a
different, narrower question than its label suggests. `eoq_total_cost()`
now refuses to let a caller collapse the two into one ambiguous number:
`ordering_cost`, `holding_cost`, `tradeoff_total`, `purchase_cost`, and
`grand_total` are all separate, and `purchase_cost` is `None` unless a
unit cost is explicitly supplied.

## 2. A pooling formula that reads backwards if you take it literally

A course reference chapter states a resource-pooling result as:

    Pooled Variability = sigma / sqrt(n)

Read literally, this says combining n independent, identical demand
streams SHRINKS their combined standard deviation. That's backwards: the
absolute standard deviation of a SUM of n independent identical random
variables grows as sqrt(n) x sigma, not sigma / sqrt(n). What actually
shrinks by 1/sqrt(n) is the *coefficient of variation* (CV = sigma / mean)
of the sum, its RELATIVE variability, because the mean is growing
faster (by a factor of n) than the standard deviation is (by a factor of
sqrt(n)).

This is not a nitpick: for a safety-stock calculation, the direction of
this fact matters. If you build "pooling reduces sigma" into a
safety-stock formula literally, you under-provision the pooled warehouse,
exactly backwards from what you want (safety stock protects against
under-estimating variability, not over-estimating it). I resolved the
ambiguity by cross-referencing a plainer statement of the same result
elsewhere in the source material ("combined CV = CV / sqrt(n)"; "combined
sigma = sqrt(n) x sigma" for identical independent variables) and wrote
both facts as separate, explicitly-named functions
(`pooled_std_dev_identical`, which goes UP with n, and `pooled_cv`, which
goes DOWN with n) rather than a single `pooled_variability()` that could
be misread either way. `tests/test_variability.py` locks in both
directions explicitly, including a test that pooled absolute sigma is
LARGER than any one stream's own sigma, specifically to make sure a future
edit can't silently flip the sign back.

## 3. My own worked example caught a real bottleneck-shift error

Not a source-material issue, a mistake I made building this lab's own
teaching example, and worth including because it's the same lesson from
the other direction: even a hand-built example needs to be executed and
tested, not just reasoned about.

Working through O04 (capacity), I wrote a "fix the bottleneck" example:
Larkspur's Painting station is the bottleneck at 1.0 bikes/hr, so add a
second painting booth to double its capacity to 2.0 bikes/hr, problem
solved. I hardcoded an assertion that the line's new bottleneck capacity
would be 2.0. Running the notebook raised an `AssertionError`: the actual
new bottleneck was Final Assembly at 1.5 bikes/hr, a station that had
been sitting quietly at 1.5 bikes/hr all along, well below the doubled
2.0, and now the SECOND-slowest station in the original line was the
new bottleneck. Adding capacity at the old bottleneck didn't add capacity
"everywhere," it just uncovered a different one.

The fix (1.5 bikes/hr still clears the 1.25 bikes/hr needed to hit 10
bikes/day) turned out fine, but only by clearing the recomputed bottleneck,
not the one I had assumed. Nothing about this is exotic queueing theory;
it's the plain definition of "bottleneck" applied honestly, and it still
produced a wrong assumption that only a re-run caught. That is the whole
argument for this lab's LESSON -> CODE -> LIBRARY -> AGENT structure in
one small, self-inflicted example: an assumption that "sounds obviously
right" and an assumption that has been executed and asserted are not the
same thing, even when the person writing the assumption built the
formula being asserted.

## 4. A minor accuracy note: the source calculator's own z-value shortcut

A source calculator computes a service-level z-value with a hand-rolled
rational approximation to the inverse normal CDF (a classic
Abramowitz-Stegun-style approximation) rather than an exact computation.
Checked against Python's exact `statistics.NormalDist().inv_cdf`, the
approximation's worst error across service levels from 50% to 99.99% is
about 0.00044 in z, peaking near a 98% service level. That is small: at
this lab's brake-pad example (sigma_dL of about 94 units), a z-error of
0.00044 moves the safety-stock figure by roughly 0.04 units, immaterial
once anything rounds up to a whole unit. `z_from_service_level()` in this
lab uses the exact inverse normal CDF rather than porting the
approximation faithfully, on the reasoning that a public library function
should not ship a known, avoidable precision gap just to match a
worksheet's original shortcut, even a small one. The discrepancy is
recorded here rather than silently "fixed," because whether to port an
approximation faithfully or correct it quietly is itself a real judgment
call, and this lab's choice (and the reasoning behind it) should be
visible, not assumed.

## 5. A scope decision the source material forced: no LP module, no SPC module

Two modules a first read of this course's chapter titles would predict
(a linear-programming / tactical-capacity solver, and a statistical
process control / control-chart module) were not built, for two different
reasons, both worth naming plainly rather than papering over:

- **No coded LP solver exists anywhere in the source material.** There is
  a spreadsheet-based in-class example, but nothing comparable to the
  working queueing simulator, inventory-game calculator, or queueing
  calculator that every other module in this lab ports its formula logic
  from. Building an LP module anyway would mean inventing both the
  example AND the reference implementation with nothing to check either
  against, which is a different (and much weaker) kind of "port," so it
  was skipped.
- **The chapter titled "Process Control" does not contain process
  control.** Its actual formulas are queueing wait-time formulas
  (utilization, M/M/1, and the general single-server Kingman
  approximation), not control charts or process-capability indices. The
  lab follows the content under the title, not the title itself: see
  `CHAPTER_MAP.md` for the explicit note, and O07 for what that chapter
  actually became.
