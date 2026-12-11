# Test plan for stage 1.4 (written and committed BEFORE the test set was opened)

**Model to test:** R3-01, chosen on cross-validation only (`experiments.md`). Hybrid: NOAA's alarms by day; at
night, NOAA's alarms OR the random forest's (300 trees, 7 features without `vza`, night threshold 0.2475 frozen
from cross-validation). The forest is retrained on all three training months.

**Opening 1 of at most 3.** It's only opened again if a bug is found in the scoring, not to try another model.

**Success criteria (decided now):**

| # | Check | Target | Why |
|---|---|---|---|
| 1 | Hybrid F1 vs NOAA F1 on test, bootstrap over overpasses | difference > 0 **and** 95% interval above 0 | the main question: better than NOAA beyond chance |
| 2 | Night recall | ≥ 0.10 (NOAA: 0.00, 0 of 215) | the reason for the hybrid |
| 3 | Overall precision | ≥ 0.40 (NOAA: 0.65) | more alarms must not mean mostly false ones |
| 4 | Sanity: NOAA's test F1 | equals step 1.3 (0.1725) | same pixels, same scoring |

**Expectation (judge round 2):** test F1 below the cross-validation 0.39, because the test months are harder
(NOAA: 0.27 on training months vs 0.17 on test) and NOAA found no night fires there, so at night the hybrid is
the forest alone.
