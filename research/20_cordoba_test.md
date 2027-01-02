# 20. The Córdoba test: fires confirmed by someone else (2027-01-01)

Approved by the owner on 2027-01-01. **Everything in sections 1 to 4 was written before any result of our models.** Nothing is trained, nothing live changes, the locked days stay closed.

**Question.** Of the fires in an official record that doesn't come from us, how many do v1 and v2 catch? And of our alerts there, how many are backed by the record or by NASA?

## 1. The record

[IDECOR](https://www.idecor.gob.ar/mapas-de-areas-quemadas/), the map office of the province of Córdoba: one outline per fire, with its date and hectares, made by a provincial table from satellite pictures and official reports. Layers `area_quemada_2024` and `area_quemada_2025` of its public map service.

- **Period:** every day from 1 January 2024 to 30 June 2025. After the years the models learned from, before the locked days.
- **755 fires** in the record, 382 of them of 10 ha or more. Without the 30 development days and their 10 warm-up days, which were used to choose v2's rule: **about 710, of which 356 of 10 ha or more and 111 of 50 or more.** The verdict is read without those days; the rest is shown apart.
- The page gives no licence for the layers: they are cited and not copied into this repo.

**Changed from the plan the owner read, before any result:** all the days of the 18 months, not only the 299 around the fires of 10 ha or more. With days picked because something burned, the share of backed alerts would come out too high. Reading only the part of each file that holds Córdoba makes it possible in less time than planned.

**What other satellites see, measured without our models** (any VIIRS point within 1 km of the outline, from the day before to the day after): 89% of the fires of 500 ha or more, 76% from 100 to 500, 59% from 50 to 100, 44% from 10 to 50. Of the fires of 10 ha or more with a point within 10 days, 90% have it within one day of the record's date, so the dates are good.

## 2. What is compared

Same images, same days, each frozen as it is:

- **v1:** W02, raw 2.0, 2 of 3 images.
- **v2:** the new rule (`results/stage4/combine/candidate_noaa.json`), with the code of the test of 23–29 December.
- **NOAA:** its strict code, with the same alert rule as in that test.
- **NASA:** VIIRS points (type 0, without the low-confidence ones) and MODIS (confidence 30 or more). It is a reference, not a rival: it passes a few times a day.

## 3. How it is counted

- **Fire found:** a pixel that went out, with its centre inside the outline or within 3 km of it, from the start of the day before the record's date to the end of the day after (Argentine days).
- **Seen by NASA:** the same days, a point within 1 km of the outline.
- **Alert:** a new alert, as on the page, whose first pixels' centre is inside the province.
- **Backed alert:** a fire of the record within 3 km of its first-hour pixels, dated from the day before to the day after; **or** a NASA point within 5 km in the 12 hours after it starts.
- **The rest in two groups:** *checked and nothing seen* (a VIIRS satellite looked in those 12 hours with clear sky) and *nobody could look*.
- **Luck:** the same count with the alerts moved 14 and 28 days earlier and later, same place and hour (those that stay in the period). Its average is taken away from the share of backed alerts. The same is shown for the fires found.
- **Intervals:** 95%, redrawing weeks, because fires come in spells.

- **The middle of Mar Chiquita is left out of the alerts** (added on 2027-01-01 after the check of 28 December, before any result). The land mask has a gap of 65 pixels there, and our programs fill gaps with the median of the image they read. Reading only the province changes that median, so within 7 pixels of the gap the scores are not those of the whole image. No fire of the record is that close.

## 4. What counts as a pass for v2

- **C1.** It finds at least 80% of the fires of 100 ha or more that NASA saw (target D7, fixed in `13_stage3_plan.md`).
- **C2.** It finds more of the fires of 50 ha or more than NOAA, with the whole interval of the difference above 0.
- **C3.** At least 50% of its alerts are backed, after taking luck away.

One reading. The same numbers are given for v1, by size and by hour, without deciding anything.

**Checks before reading:** 2024-12-28 read this way gives the same pixels, scores and questions as the known whole images; at least 95% of the images of each day; no image with errors; fewer than 1% of spots without a score.

**What it can't say.** One province. The record gives the day, not the hour, so the speed can only be compared with NASA's first point. It may lack small fires, so an alert nobody backs is not proven false. And v1 was chosen with satellite passes of this same period, though never with this record.

## 5. Checks done

- **2024-12-28 ✅** (2027-01-01): outside the lake's gap, the 81,722 pixels, their scores and the 465 questions are exactly those of the whole images. 1,109 pixels and 35 questions next to a gap were left out of the comparison.

## 6. Result (2027-01-02)

**v2 passed the three criteria.** C1: 98% (41 of 42). C2: 79% against NOAA's 64%, 15 points more (interval 10 to 23). C3: 54% after taking luck away (interval 50 to 58), 59% before. One check failed: 10 of the 548 days have fewer than 95% of their images, because NOAA's files are missing; without them the answers are the same. Tables and limits: [`results/stage6/README.md`](../results/stage6/README.md).

Two fixes to the counting program before it gave any result: it reads only the pixels that can raise an alert, so the 18 months fit in memory (on 8 days, identical files), and it accepts a day without any spot in Argentina (13 April 2024).
