# Phase 1 plan: how the work is split

Source prompt: [`prompts/phase1_research_prompt.md`](../prompts/phase1_research_prompt.md). Started 2026-12-09.

## Roles

| Role | Who | Output |
|---|---|---|
| Orchestrator | main Claude session | this plan, `sources.md` merge, synthesis files, commits |
| Researchers W1–W8 | one fresh subagent per workstream, run in parallel | `research/01_…` to `research/08_…` |
| Judge | a separate fresh subagent each round; it wrote none of the research | `research/judge/round_N.md` |

## Workstreams

| ID | File | Topic |
|---|---|---|
| W1 | `01_satellites_on_fire.md` | The company: product, sensors, stack, claims (CONFIRMED / REPORTED / INFERRED) |
| W2 | `02_data_sources.md` | Satellites, ready-made fire products, access, latency, cost |
| W3 | `03_methods_classical.md` | Physics and classical detection algorithms, false alarms, FRP |
| W4 | `04_methods_ml.md` | ML / DL literature review 2015–today |
| W5 | `05_datasets.md` | Labeled datasets, weak labels, evaluation |
| W6 | `06_open_source.md` | Libraries, repos, language choice |
| W7 | `07_architecture.md` | End-to-end near-real-time system and hosting costs |
| W8 | `08_regional_context.md` | Training region choice, Argentina context |

## How sources are collected

Researchers run in parallel, so they don't write to one shared file at the same time. Each one keeps its bibliography in
`research/sources_parts/0N.md`, one line per source:

```
- <URL> | <title> | <author or organization> | <publication date or n.d.> | accessed <YYYY-MM-DD>
```

After each round the orchestrator merges these into `research/sources.md` (one entry per URL, with the files that use it).

## Process

1. **Round 1:** all 8 researchers in parallel.
2. **Judge round 1:** fresh judge gets the Mission, About me, rubric and file paths only. Scores 6 criteria (1–5) per file, checks ≥5 cited sources per file, lists contradictions, writes revision instructions.
3. **Revision rounds:** only files with any score below 4 go back to a researcher, with the judge's instructions. Re-judge. Stop when every file scores ≥4 on every criterion, or after 3 rounds; unresolved issues go to `open_questions.md`.
4. **Synthesis (orchestrator):** `00_executive_summary.md`, `09_setup_checklist.md`, `10_phase2_plan.md`, `open_questions.md`.
5. **Final judge pass** on the synthesis files, then fix what it flags.
6. Local git commit after each round (no push). Update the Status list in `CLAUDE.md` at the end.

**Change on 2026-12-10:** the first single judge for round 1 stalled for hours without writing anything (eight ~45 KB files plus 40+ source checks were too much for one context). From then on, each judge round uses **5 fresh judge subagents in parallel**, none of which wrote any research: 4 each score 2 files (01+08, 02+07, 03+04, 05+06) with the same rubric and ≥5 source checks per file, and 1 checks contradictions across all files. Their parts go in `research/judge/round_N_parts/`, and the orchestrator combines them verbatim into `research/judge/round_N.md`.

## Shared conventions (set by the orchestrator after judge round 1)

The round 1 judge found 23 contradictions between files. To stop new ones appearing while researchers revise in parallel, every file uses these:

**Milestone names** (pipeline build order; later milestones swap in a better detector without changing the rest of the pipeline):

| Name | What it is |
|---|---|
| **M1** | Alerts from FIRMS VIIRS NOAA-20 / NOAA-21 NRT points for Argentina (no own detection) |
| **M2** | Add GOES-19 ABI L2 fire product (`ABI-L2-FDCF`, codes 10, 11, 30, 31) as a faster source |
| **M3** | Own classical (threshold / contextual) detector on GOES-19 ABI bands, compared with FDC |
| **M4** | Own classic-ML model (random forest / CatBoost on GOES pixel + neighbourhood features, VIIRS weak labels), trained on the laptop CPU |
| Optional track | Deep learning (U-Net on Landsat / Sentinel-2, or temporal models on GOES) on Colab / Kaggle: a learning track, not the alert path |

Within a detector's own design, use "detector version 1/2", not "v1/v2".

**One file owns each shared fact.** Other files give a one-line summary and link to it instead of repeating it:

| Topic | Owner |
|---|---|
| Satellite status, slots and retirements (GOES-16/18/19, S-NPP, Terra/Aqua…), pixel size and view angle over Argentina, product-ID mapping | 02 |
| Thresholds, FDC mask codes, minimum detectable fire | 03 |
| Paper results (including Vanunu et al. CatBoost: code on GitHub, model only on Zenodo, training data on request) | 04 |
| Matching, clustering and evaluation parameters, static hot-spot mask default, label time window | 05 §5.5 |
| Library versions and Windows install approach | 06 |
| Hosting options, free-tier limits including Colab / Kaggle GPU quotas, end-to-end latency | 07 |
| Training-region choice and Argentina agency facts | 08 |
| Satellites On Fire facts | 01 |

## Rules every researcher follows

- No implementation code (small fact checks such as "does this bucket exist" are fine). No accounts, credentials or money.
- Cite every non-trivial claim; open and read each source; prefer primary and current sources; English, Spanish and Portuguese where relevant.
- Verify everything is current as of December 2026 (satellite slots, product retirements, free-tier limits, library maintenance).
- Separate facts from inferences; admit gaps. Tables for comparisons; link to other files instead of repeating them.
