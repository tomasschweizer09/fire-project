# The story of the project, from the idea to the live model

*Written 2026-12-22 from the log, the plans and the results in this repo, as source material for the website. Each part
says where the details are. Personal reasons are not here: only the owner can write those (see the end).*

## The short version

- **Dates:** 9 to 22 December 2026 for everything up to the first live run.
- **Goal:** detect wildfires in Argentina from free satellite images, with a page that shows it live.
- **Inspiration:** Satellites On Fire, an Argentine company started by three secondary-school students in 2020
  ([`research/01`](../research/01_satellites_on_fire.md)).
- **Starting point:** basic Python and basic machine learning, no experience with satellite data, a normal laptop with
  8 GB of memory and a budget close to zero.
- **Result:** a model that finds 97% of the biggest fires and 30% of all fires, against 73% and 5% for NOAA's official
  product. Its weak point: about 63 false or doubtful alerts a day, where the target is 10.

## 1. Research first (9 to 11 December)

Eight reports on the company, the satellites, the methods, the data and the region, reviewed twice by separate AI
"judges" (average 4.48 out of 5). What they changed:

- **No satellite sees everything.** GOES photographs Argentina every 10 minutes but with pixels about 2 km wide. VIIRS
  sees much smaller fires but passes only a few times a day.
- **The idea that follows:** use the sharp satellite as the teacher and the fast one as the student. The model looks at
  GOES and learns from what VIIRS saw at the same moment.
- **Room to improve:** a study had beaten NOAA's product this way in North America. We found no fire model trained or
  tested in Argentina.

The first plan was to send alerts from ready-made data. On 11 December the owner changed the order: **the model first.**

Details: [`research/00_executive_summary.md`](../research/00_executive_summary.md)

## 2. A small first model (11 December)

- **Data:** 60 moments of 2026, 528 separate fires.
- **Model:** a random forest at night, NOAA's product by day.
- **Result on images it had never seen:** F1 0.30 against NOAA's 0.17 (F1 joins "how many fires it finds" and "how many
  alarms are right"; 1 is perfect). All the gain came at night.
- **Lesson:** the first score looked much better (0.42) until a judge found that it had been graded too kindly.
  Measured honestly it was 0.32.

This is "model v1" in the code. **It is not the "v1" of the website**, which is the final tree model.

Details: [`results/model_v1/README.md`](../results/model_v1/README.md)

## 3. Real data, and the choice of LightGBM (13 to 16 December)

- **Data:** 2,007 satellite passes from 2019 to 2026, labelled with 13.5 million VIIRS fire points.
- **From laptop to cloud:** training moved to Kaggle, which is free.
- **Why LightGBM:** the inputs are a table of numbers per pixel, where tree models are strong, fast and need no
  graphics card. In our comparison it beat the random forest (F1 0.75 against 0.69 on the validation tables).
- **What made it work:** new inputs, mainly more infrared bands and the 10 to 20 minutes before; and a limit on how big
  a step each tree can take, which fixed unstable results.
- **The exam:** 7 pass marks written before opening the test, which was opened once. **6 of 7 passed.** F1 0.60 against
  NOAA's 0.23. It failed the one on false alarms: 85% of its alarms were right, NOAA's 92%.
- Kaggle later rebuilt the whole test from NOAA's archive and got exactly the same numbers.

This model is called E13.

Details: [`results/model_v2/MODEL_CARD.md`](../results/model_v2/MODEL_CARD.md),
[`results/factory/README.md`](../results/factory/README.md)

## 4. The questions that matter in real life (15 to 17 December)

A good F1 does not say if a model is useful. The owner set three questions:

1. How many of the real fires does it find, by size?
2. How many false alarms does it raise a day, at all hours?
3. How much earlier than the other satellites does it see a fire?

Until then the model had only been tested at the hours when VIIRS passes. Tested on every image of 30 days:

- ✅ **Finding fires:** 97% of the biggest ones.
- ✅ **Speed:** 73% of the fires it could see were flagged before VIIRS.
- ❌ **False alarms:** 136 a day. The target was 10.

Details: [`results/stage3/README.md`](../results/stage3/README.md)

## 5. The model that learned the clock (18 to 21 December)

- **The fix we tried:** add images from other hours to the training, marked "no fire", and tell the model what is normal
  for each place and hour. False alarms fell to 37 to 47 a day.
- **The surprise on the locked test:** the model, V09, raised **no alerts at all from 17 to 20 h**. NOAA had found 95 real
  fires at those hours. All the training images of those hours said "no fire", so it had learned the hour, not the fire.
- **The mistake:** we had chosen it by its totals, without looking hour by hour. Now that check is part of the process.
- **The repair:** put real fires back into those hours and remove the inputs that gave away the time of day.

Details: [`results/stage3/test_v3/README.md`](../results/stage3/test_v3/README.md)

## 6. The final tree model: W02, "v1" on the website (22 December)

| 30 development days, Argentina, all hours | W02 | NOAA | Target |
|---|---|---|---|
| Fires of 100 MW or more | 97% | 73% | 90% ✅ |
| 50 to 100 MW | 94% | 54% | 75% ✅ |
| 10 to 50 MW | 59% | 19% | 40% ✅ |
| 5 to 10 MW | 30% | 2% | 15% ✅ |
| All fires | 30% | 5% | 30% ✅ |
| False or doubtful new alerts a day | 63 | 15 | 10 ❌ |

- It sees fires at every hour, although fewer in the evening than E13.
- The fixed rule had picked a more sensitive setting with 204 false or doubtful alerts a day. **The owner chose the
  balanced one.** The sensitive setting is kept for the next model.
- **Be careful with these numbers:** the same days were used to choose the model. W02 has not had its own locked test;
  one last opening is kept for it and the next model together.

Details: [`results/stage3/MODEL_CARD.md`](../results/stage3/MODEL_CARD.md)

## 7. Going live (22 December)

- The model runs on GitHub for free and scores NOAA's newest images. The first run handled 3 images; the newest was
  ready about 6 minutes after the satellite saw Argentina.
- GitHub's own timer did not start, so a small Google script now does it.
- The page shows a turning dotted globe with the real clouds, a map of Argentina, the alerts and NOAA's count.
- A trial of 9 images is being checked against NASA's fire points. Its result goes in [`LOG.md`](../LOG.md).

Details: [`live.md`](live.md)

## 8. What comes next

A **deep learning reviewer** (v2). The tree model points at everything suspicious; the reviewer looks at the image around
each alert over the last hour and throws out what does not look like a fire. Success means 20 false or doubtful alerts a
day or fewer, without missing more fires.

On 24 December 2026 its training data was being collected on Kaggle: every alert of 150 days, with the last hour of images
around it. A simple tree model is ready to be trained first, as the score deep learning has to beat.

Details: [`research/14_stage4_plan.md`](../research/14_stage4_plan.md), progress in
[`results/stage4/README.md`](../results/stage4/README.md)

## 9. Fires confirmed by someone else (2 January 2027)

Until now the model was judged mostly with NASA's satellites. The province of Córdoba keeps its own record of every fire,
with its date and its outline. We ran v1, v2 and NOAA's product on every image of 18 months over Córdoba and compared.

- v2 found 79% of the fires of 50 hectares or more. NOAA's product found 64%.
- 59% of v2's alerts were a fire that NASA or the province also recorded. For v1 it was 40%.
- Small fires are still hard: 23% of those under 5 hectares, the same as NASA's satellites.

It passed the three criteria written before the test. It is one province, so it says nothing about the rest of the country.

Details: [`results/stage6/README.md`](../results/stage6/README.md)

## The main choices, and why

| Choice | Why |
|---|---|
| Argentina, trained on southern South America | The region we care about, seen from the same satellite position |
| GOES images | The only satellite that watches all of Argentina every 10 minutes |
| VIIRS as teacher | There is no public list of fires with exact place and time |
| Classic machine learning before deep learning | Simpler, cheaper, and a score that deep learning has to beat |
| Targets written before each result | So the results can't bend the targets |
| A locked test, opened as little as possible | A test seen many times stops being a test. Two openings used for this data, one left |
| Failures stay in the log | They explain why the model is the way it is |
| Kaggle, GitHub and Google's free tiers | Budget close to zero, and it doesn't depend on a laptop |

## Known limits

- Most small fires are missed: a pixel is about 2 km wide.
- Fires under clouds can't be seen.
- The "right answers" also come from a satellite, which misses fires too. Some "false" alerts may be real.
- About half of the alerts are not confirmed fires.

## What only the owner can tell

- Why wildfires, and why now?
- What did you want to prove by building it on your own?
- What was the hardest part, and what surprised you most?
- What would you like people or companies to do after seeing it?
