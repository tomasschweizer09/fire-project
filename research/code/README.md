# Programs behind the numbers of research/15, 16 and 17

Kept so the numbers can be traced. They are quick analysis programs, exactly as they were run on the laptop (only the personal folder was taken out of the paths): they need the data in `C:\fires-data`, they are not maintained, and
nothing in production uses them. The programs that count are in `pipeline/`. Run them from the root of the repo.

| Program | What it answers | Where the result is |
|---|---|---|
| `blend.py`, `curve.py` | Do the reviewers sort alerts equally well? Do more days help? | `15_reviewer_next.md` §1 |
| `thr.py`, `policy.py`, `ev2.py` | 84 ways of joining the tree and the reviewers | `15` §1, `results/stage4/combine/settings.csv` |
| `exp1.py`, `exp2.py`, `exp3.py` | Which labels to give the afternoon looks (version 4) | `14_stage4_plan.md` §12 |
| `live8.py` | Live alerts of 23–29 December against NASA's points | `16_path_to_live.md` §1 |
| `bias2.py` | Is W02 higher at 15 h because of the sun? | `16` §1 |
| `pol2.py`, `pol3.py`, `pol2ev.py`, `pol3ev.py` | The rule with NOAA's code instead of the tree's afternoon yes | `16` §2, `results/stage4/combine/noaa_rule.csv` |
| `indep.py` | Real afternoon spots NOAA doesn't see: which are sent? | `16` §2, last column |
| `thermo.py` | How true are NOAA's strict alerts at each hour? | `16` §4 |
| `ceiling.py` | NASA against NASA | `17_benchmark.md` §1 |
| `size.py` | Fires found by size, each system | `17` §1 |
| `same.py`, `same_ev.py` | Our systems with the published ruler | `17` §2, `results/benchmark/same_ruler.csv` |
| `label_audit_0_collect.py` first, then `_1` to `_5` (all take a working folder as argument) | Are the labels on the right pixel? Training and validation days only | `LOG.md`, 2026-12-30 (late night) |

The check of which fires the new rule loses is in `results/stage5/new_days/kept.py`.
