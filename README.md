# Wildfire detection from satellite images, Argentina

A personal project by [Tomás Schweizer](https://tomasschweizer09.github.io/): a model that looks at a new satellite
image of Argentina every 10 minutes and flags possible fires. It uses only free data and free computers, and it was
built with a lot of help from an AI assistant (Claude Code).

**It is an experiment, not an emergency service.** In tests, about half of its alerts were confirmed fires.

## Where to find things

| I want to... | Go to |
|---|---|
| See the project's page | [tomasschweizer09.github.io/wildfire.html](https://tomasschweizer09.github.io/wildfire.html), tab "Live" for the live alerts of the new rule (v2) and the first model (v1) |
| Read the whole story, from the idea to today | [`docs/story.md`](docs/story.md) |
| Read everything about the live model (v1), in plain Spanish | [`docs/modelo_v1.md`](docs/modelo_v1.md) |
| Know how good the model is, and where not to trust it | [`results/stage3/MODEL_CARD.md`](results/stage3/MODEL_CARD.md) |
| See how the next model (v2, the reviewer) is going | [`results/stage4/README.md`](results/stage4/README.md) |
| Understand how the live part works, timer included | [`docs/live.md`](docs/live.md) |
| Know what we learned, what failed and what not to repeat (in Spanish) | [`docs/lecciones.md`](docs/lecciones.md) |
| Follow the work day by day, failures included | [`LOG.md`](LOG.md) |
| Get satellites and fire detection explained simply | [`docs/how_it_works.html`](docs/how_it_works.html), [`explainer/index.html`](explainer/index.html) (download and open in a browser) |
| Read the research and the plans | [`research/`](research/), starting with [`00_executive_summary.md`](research/00_executive_summary.md) |

## How it works, in short

1. The American weather satellite **GOES-19** photographs the whole continent every 10 minutes, in pixels about 2 km wide.
2. For every pixel, the model compares how hot it is with its neighbours, with 10 and 20 minutes earlier, and with what
   is normal for that place, month and hour.
3. A **LightGBM** model (800 small decision trees, called W02 here and "v1" on the website) gives the pixel a fire score.
4. If the score is high in 2 of 3 consecutive images, it becomes an alert.

It learned from images of 2019 to 2023. The "right answers" came mostly from **VIIRS**, a sharper satellite sensor
that passes only a few times a day.

## Results of the tree model (W02)

Measured on 30 development days, every image of the day, over Argentina. These days were also used to choose the
model, so the numbers may flatter it a little.

| | This model | NOAA's official product | Target |
|---|---|---|---|
| Fires of 100 MW or more found | 97% | 73% | 90% ✅ |
| Fires of 50 to 100 MW found | 94% | 54% | 75% ✅ |
| All fires found, any size | 30% | 5% | 30% ✅ |
| New alerts a day that are false or doubtful | 63 | 15 | 10 ❌ |

So it finds many more fires than NOAA's product, and also raises more false alarms. Reducing those is the job of the
next model, a deep learning reviewer ([`research/14_stage4_plan.md`](research/14_stage4_plan.md)).

## The live rule (v2) on fires confirmed by someone else

Tested against the official record of fires of the province of Córdoba, every day from January 2024 to June 2025
(710 fires). The rules were written before the results ([`results/stage6/README.md`](results/stage6/README.md)).

| | v2 | v1 | NOAA's official product |
|---|---|---|---|
| Fires of 50 hectares or more found | 79% | 77% | 64% |
| All fires found, any size | 47% | 45% | 23% |
| Alerts that NASA or the province also recorded as fire | 59% | 40% | 65% |

It is one province: it doesn't say how the model does in the rest of the country.

## What is in this repo

| Folder | What it holds |
|---|---|
| `src/fires/` | Shared code: reading satellite files, inputs for the model, scoring, alerts |
| `pipeline/` | One script per step of the plan, named by stage (`s1_...` to `s5_...`) |
| `results/` | Results, checks and model cards of every stage |
| `research/` | Research reports, benchmarks and plans |
| `kaggle/` | How the heavy work runs on Kaggle |
| `.github/workflows/live.yml` | The live run on GitHub Actions |
| Branch [`live`](https://github.com/tomasschweizer09/fire-project/tree/live) | The newest live results, replaced on every run |

## Data sources

GOES images and fire product: NOAA, on its public archive. Fire points (VIIRS, MODIS): NASA FIRMS, and INPE (Brazil)
for 2026. Full list with links: [`research/02_data_sources.md`](research/02_data_sources.md).
