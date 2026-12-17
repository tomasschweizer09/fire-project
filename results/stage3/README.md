# Stage 3.3: E13's real-life scorecard (development days)

2026-12-17. Current model (E13) on all images of 30 scored days (Feb 2024 - Apr 2025), Argentina, judged on the targets of
`research/13_stage3_plan.md` §2. Run on Kaggle (`fires-scorecard-e13-dev`, commit `7c528f2`). Full numbers:
`e13_dev/e13_dev_arg.json` (Argentina) and `e13_dev_region.json` (whole region). E13's threshold was chosen in this
period, so these numbers flatter it a little.

| # | Target | Alert at first detection | Alert after 2 of 3 images | NOAA strict, first detection |
|---|---|---|---|---|
| D1 fires >= 100 MW found | >= 90% | ✅ 97% | ✅ 97% | 92% |
| D2 50-100 MW | >= 75% | ✅ 95% | ✅ 90% | 60% |
| D3 10-50 MW | >= 40% | ✅ 65% | ✅ 57% | 26% |
| D4 5-10 MW | >= 15% | ✅ 34% | ✅ 28% | 4% |
| D5 any size | >= 30% | ✅ 33% | ❌ 28% | 7% |
| D6 beats NOAA in every size | required | ✅ | ✅ | - |
| F1 alerts that are real (doubtful left out / as false) | >= 50% | ❌ 29% / 24% | ❌ 40% / 33% | 58% / 49% |
| F2 same, worst hour | >= 30% | ❌ 6% / 6% | ❌ 16% / 10% | 35% / 22% |
| F3 false alerts per day, fire season (same two ways) | <= 10 | ❌ 136 / 176 | ❌ 72 / 100 | 24 / 34 |
| F4 pixel precision at overpasses | >= NOAA - 0.05 | ✅ 0.86 vs 0.88 | ✅ 0.90 vs 0.92 | - |
| F5 false alerts vs NOAA, same rule | <= 3x | ❌ 6.2x | ❌ 7.6x | - |
| S1 new fires flagged before VIIRS | >= 40% | ✅ 73% | ✅ 65% | 66% |
| S2 median lead over FIRMS | >= 60 min | ✅ 240 min | ✅ 230 min | 230 min |
| S3 earlier than or tied with NOAA | >= 60% | ✅ 97% | ✅ 98% | - |

Not measured: D7 and burn-scar checks (no burned-area data yet), S4 (public reports), S5 (live delay). S2 assumes FIRMS takes
3 hours; the measured lead over the VIIRS overpass itself is 60 minutes. S1 and S2 count only fires GOES eventually sees.

**Where the 3,729 false alerts come from** (first detection):
- 54% last a single image, against 16% of the real ones.
- 41% start between 7:00 and 12:59, 30% between 13:00 and 16:59.
- Only 9% are at places that alarm on 3 or more days, and the hot-spot mask removes 8%: industry isn't the main problem.
- Days differ a lot: from 31 to 409. The worst two (6-7 Sep 2024) were in a heavy burning period.

**How sure is "false"?** It means VIIRS had a clear look within 12 hours and nothing was there. A small, short fire can
burn out before that look. Counting points from the 12 hours before the alert as well, 326 more events would be real
(1,880 instead of 1,554). Even NOAA strict has 24 a day by this measure. Random places get "confirmed" 0.4% of the time, so
the check itself is strict enough.

Checks on the data: 960 of 960 files; E13 scores identical to stage 2 on all 36 overpasses compared (`allday_dev_check.json`).
