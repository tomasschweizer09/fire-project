# Test set openings (stage 2.6, model v2)

Limit: 3 (rule 1, `prompts/stage2_model_prompt.md`). Each opening is listed here before any score is read, and its
result is added afterwards, also if it is bad. The test is never used to choose between models or thresholds.

## Opening 1 (2026-12-15)

Why: final check of the frozen model E13 and threshold (`test_plan.md`, committed at `8b19333`). Judge round 3
said GO. Owner chose to score on the laptop overnight (2026-12-15).

Checked before starting: SHA-256 of `E13.lgb.txt` (`f7ef2254…9953`) and `B04.rf.joblib` (`6e272166…aad8`) match
`test_plan.md`; `frozen_threshold.json` = 1.5903062739766605.

Runs: `--split test --tag test_v2` and `--split corrientes --tag corrientes_v2`, exactly as in `test_plan.md`.

Result: (filled in after scoring)
