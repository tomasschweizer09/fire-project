# 17. Who we should compare with (2026-12-30)

The owner's point: beating NOAA's product says little, and next to NASA the model looks bad. This sets fairer comparisons. Older numbers: `13_benchmarks.md`. **The owner adopted the panel of section 5 on 2026-12-30, beside the targets we have. No target was changed.**

## 1. NASA against NASA: the practical ceiling

NASA's VIIRS points are our "truth", so NASA scores 100% by definition. But two VIIRS satellites don't agree either. Of the fires one VIIRS saw over Argentina, share the other one saw 20 to 75 minutes before or after (median 24), within 5 km; the same
30 development days (7,570 comparisons, places up to 1,200 km from the other satellite's track):

| Strongest point of the fire | VIIRS against the other VIIRS | W02 live | New rule (proposal) |
|---|---|---|---|
| < 5 MW | 48% | 18% | 26% |
| 5–10 | 64% | 30% | 42% |
| 10–50 | 75% | 59% | 73% |
| 50–100 | 88% | 94% | 100% |
| ≥ 100 | 82% (57 cases) | 97% | 97% |
| All | 58% | 30% | 40% |

Rough, not the same ruler: ours is read in the image of the pass itself, theirs minutes apart, when some fires have gone out or started, and clouds and the angle change. It says where the gap is: **fires under 10 MW**.

## 2. The best published peers, with their ruler

Per 2 km pixel, one image at the VIIRS pass, a hit within 3 × 3 pixels, cloudy pixels left out. k = VIIRS points inside the pixel. Ours: 280 passes, 8,373 fire pixels, Argentina (`results/benchmark/same_ruler.csv`).

| System | Where | Precision | F1 | F1 over NOAA's product there | k = 1 | k = 5 | k ≥ 5 |
|---|---|---|---|---|---|---|---|
| CatBoost on GOES, 2026 [1] | 5 regions of US / Canada | 0.81–0.88 (3 regions) | only in a figure | +0.16 to +0.38 | 0.46 * | 0.78 * | |
| Networks on Meteosat-12, 1 km, 2026 [2] | Europe, Africa, Middle East | 0.72–0.79 | 0.56–0.61 | | 0.33–0.39 | | > 0.91 |
| **W02 live** | Argentina | 0.89 | 0.53 | +0.28 | 0.25 | 0.82 | 0.89 |
| **New rule (proposal)** | Argentina | 0.84 | 0.62 | +0.37 | 0.36 | 0.92 | 0.95 |
| NOAA's product, all codes | Argentina | 0.87 | 0.25 | | 0.08 | 0.41 | 0.52 |

\* California–Oregon, where NOAA's product itself gets 0.28 and 0.48: fires there are easier than here. The per-k figures of [1] were read through an automatic summary, twice, not in the PDF. Different places and dates, and the new rule was chosen on these
30 days, so this says "in the same league", not "better".

## 3. Speed and useful alerts

- Peers: 26 of 51 fires flagged before both VIIRS and NOAA [1]. Networks up to an hour ahead of threshold products on 20 fires [2].
- Satellites On Fire: 35 minutes ahead of NASA's alerts on average. It is the company's own figure; how it was measured, its detection rate and its false alarms are not published [3].
- W02 live, development days: of the new fires it sees, 69% before the VIIRS pass; median 230 minutes before NASA's notice, counting the 3 hours NASA may take.

## 4. What they do that we don't

1. **Satellites On Fire joins more than eight satellites** [3]. We use one. NASA's points are free and see the small fires we miss; ours watch every 10 minutes, NASA's pass a few times a day. They belong together on the page.
2. **CatBoost on GOES uses all 16 bands** [1]; we use 4 (6, 7, 14, 15). Its trained model is public, without a licence, so it can be run on our days as a direct rival, not copied.
3. **The networks of [2] look at the whole picture as detectors**, at 1 km. In Germany they flagged 487 and 604 fire pixels, CatBoost 197. Ours was only asked about alerts the trees had already raised, so it could never add a fire. The 1 km heat band is what we can't have
   from GOES; its 0.5 and 1 km bands are daylight ones.

## 5. Proposed panel, beside the targets we have

| Question | Compared with |
|---|---|
| Detection by size | NASA against NASA (table 1) |
| Quality of the model | CatBoost [1], same ruler, and if possible the same Argentine days |
| Speed | Minutes before NASA's notice |
| Trust | Share of alerts confirmed, all day |

NOAA's product stays as the floor.

**How the two fit together.** The targets of `13_stage3_plan.md` and `14_stage4_plan.md` still decide what passes. The panel shows how far we are from the best, and does not pass or fail anything by itself:

| Fires found | Target (decides) | NASA against NASA (reference) |
|---|---|---|
| ≥ 100 MW | 90% | 82% |
| 50–100 | 75% | 88% |
| 10–50 | 40% | 75% |
| 5–10 | 15% | 64% |
| Any size | 30% | 58% |

Where the target is the higher one (≥ 100 MW) it stays.

1. Vanunu, Nadler, Karnieli 2026, https://arxiv.org/html/2610.01994
2. Vanunu, Nadler, Karnieli 2026, https://arxiv.org/html/2610.05154
3. https://thenextweb.com/news/satellites-on-fire-wildfire-ai-raises-2-7m
