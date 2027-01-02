# The Córdoba test: results (2027-01-02)

v1, v2 and NOAA against the official record of fires of the province of Córdoba (IDECOR), every day from January 2024 to June 2025. Nothing was trained. Rules written before any result: [`research/20_cordoba_test.md`](../../research/20_cordoba_test.md). All the numbers: `cordoba.json`.

**v2 passed the three criteria.**

| Criterion, written before | Result | |
|---|---|---|
| C1. Finds ≥ 80% of the fires of 100 ha or more that NASA saw | 98% (41 of 42) | ✅ |
| C2. Finds more fires of 50 ha or more than NOAA | 79% against 64%: 15 points more (interval 10 to 23) | ✅ |
| C3. ≥ 50% of its alerts backed, after taking luck away | 54% (interval 50 to 58) | ✅ just |

These numbers leave out the 40 days used to choose v2's rule: 710 fires in 507 days.

## Fires found, by size

| Hectares burned | Fires | v1 | v2 | NOAA | NASA |
|---|---|---|---|---|---|
| less than 5 | 208 | 21% | 23% | 5% | 23% |
| 5 to 10 | 146 | 34% | 37% | 7% | 31% |
| 10 to 50 | 245 | 58% | 58% | 30% | 46% |
| 50 to 100 | 61 | 70% | 74% | 51% | 64% |
| 100 or more | 50 | 84% | 86% | 80% | 84% |
| **all** | 710 | 45% | 47% | 23% | 40% |
| found by luck | | 4% | 5% | 1% | 1% |

NASA is a reference, not a rival: its satellites pass a few times a day. It counts as found within 1 km and ours within 3 km, because our pixels are bigger; the last row shows what that gives away.

## Alerts

| | v1 | v2 | NOAA |
|---|---|---|---|
| New alerts in the province | 1,597 (3.1 a day) | 1,079 (2.1 a day) | 439 (0.9 a day) |
| Backed by the record or by NASA | 40% | **59%** | 65% |
| The same, after taking luck away | 37% | 54% | 61% |
| Not backed, a day | 1.9 | 0.9 | 0.3 |

Of v2's 438 alerts that nobody backs, in 381 a satellite looked within 12 hours with clear sky and saw no fire. In 57 nobody could look. A short fire can be out by then, so the 381 are not all proven false.

**Speed.** Of the 241 fires that both v2 and NASA saw, v2 was first in 184 (76%). Half of the time it was at least 26 minutes before NASA's first point. This is the time of the satellite pass; NASA's notice comes later.

## Checks

| | |
|---|---|
| ✅ Same numbers as the whole images on 28 December 2024 | see the rules, section 5 |
| ✅ Images with errors | 0 of 78,006 |
| ✅ Spots without a score | 0 of 99,667 |
| ❌ At least 95% of the images on every day | 10 of 548 days are below: NOAA's files for those hours are missing |

Without those 10 days and the days next to them (50 fires) the three answers are the same: 98%, 15 points and 54%. That was looked at afterwards and decides nothing.

## What to keep in mind

- **One province.** It doesn't say how v2 does in the north or in Patagonia.
- **Not the same number as the 42% of the live page.** That one uses only NASA's points, over all Argentina, in one week of summer. Here NASA alone backs 51%, and the province's record adds the rest.
- **The big fires v2 missed.** 7 of 50, and on the record's date NASA didn't see 6 of them either. In two of those, NASA saw the place burn on another date: a month and two days before the one in the record.
- **v1 was chosen with satellite passes of this same period**, though never with this record.

The images were read on GitHub (run 53203134076, commit in the run). The count ran on the laptop with `pipeline/s6_1_cordoba.py judge`. The record has no licence stated on its page, so the table of fires stays out of this repo.
