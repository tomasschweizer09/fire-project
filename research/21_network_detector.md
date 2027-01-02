# 21. A neural network as detector: which one, with what data, and the rules (2027-01-01)

The owner approved the trial on 2027-01-01, asked to doubt every choice first ("a CNN, why not?", "why a small U-Net?", "use 2024 and 2025 if needed") and left the launch to us once it was justified. **Sections 3 and 4 were written before any result.** Nothing live changes and the locked days stay closed.

## 1. Short answer

- **A CNN is what we use. The U-Net is one kind of CNN**, so the question is which CNN.
- **The small U-Net of the first plan is no longer the favourite.** It was there because it is the most common. Its habit of shrinking the picture is a risk for us: of 9,885 fires in 120 validation images, 68% are a single pixel and 91% are three or fewer.
- **No paper settles it for our case** (2 km pixels, an image every 10 minutes, fires of one pixel). So four networks are trained on the same pieces and our own validation images choose. That costs hours of free GPU, not a guess.
- **More data, yes: 6,000 images instead of 2,374**, all from 2019–2023, where 12,392 usable passes exist and we had used 1,091. 2024 and 2025 come in at the end (section 3).

## 2. What is known

| Question | Evidence | What we do |
|---|---|---|
| Does a network beat trees at 2 km? | Not sure. On [Meteosat-12](https://arxiv.org/abs/2610.05154) networks and trees tie at 1 km (F1 0.56–0.61); at 2 km the networks lose more than the trees. They had 7,221 pieces with fire, one year and **no history**. On Himawari a [CNN](https://doi.org/10.1080/15481603.2022.2143872) beat a random forest | try it, with history and about 4 times more pieces with fire (29,000); stop early if it isn't better |
| Does the last hour help? | Yes. [OroraTech, Himawari, 2 km](https://lps25.esa.int/lps25-presentations/presentations/1140/_1140.pdf): F1 0.44 with the last 30 minutes, 0.41 without. On [VIIRS series](https://arxiv.org/abs/2412.11555) a network of 32 thousand weights that reads **one pixel in time** (0.80) beats a U-Net of 10 million that reads one picture (0.73); both together, 0.81 | now and 10, 20, 30 and 60 minutes before |
| Does shrinking the picture hurt? | It can erase targets of a few pixels: seen in [heat images of small targets](https://arxiv.org/abs/2106.00487) and in [aerial photos](https://arxiv.org/abs/1709.00179), where a network that never shrinks, with filters that open up and then close, beat the U-Net | one candidate never shrinks; the U-Net shrinks only twice |
| More bands? | OroraTech: 0.48 with all against 0.46. Our own trial of the unused bands: 14.9% fewer false alerts, all of it from the daylight ones | W02's four bands plus three of daylight (2, 3, 5) |
| A big network already trained on photos? | They learned from colour photos and shrink the picture 4 times at the start. On heat bands that start [gave nothing](https://arxiv.org/abs/2512.19504) in one study | no; small networks from zero, which also run live without a GPU |
| A transformer? | Ties with the small pixel-in-time network above, with a thousand times more weights | no |
| Does more data help? | Our trees: 4 times more, +0.005. Networks usually need more than trees, and the Meteosat authors blame their small set | measured: the winner is also trained with a third of the images |

**Why our other network did not win:** it was a reviewer. It looked at places the trees had already chosen, with the same numbers as the trees, few examples and, in R05, badly mixed ones. It never had the chance to see a fire the trees miss.

## 3. Design

**Images** (`pipeline/s7_1_select.py`, `results/stage7/images.csv`): 3,400 VIIRS passes, 1,300 Terra passes and 1,300 images at hours without satellites, where a fire is what NOAA's strict code marks and a satellite confirms within 12 hours. Without these, version V09 went blind at those hours. One day in 20 is only watched, never learned from.

**Why not 2024–2025 now.** They hold our exams: the 393 validation passes, the 30 development days and Córdoba. Learning from them would make the exams worthless. They add 3,843 passes, and 11,300 are still unused before. What they do have is GOES-19, the satellite in use today (608 passes until June 2025). So: **first choose and judge with 2019–2023; if the network passes, the same recipe is trained again with everything up to June 2025** and judged on days nobody has used. July 2025 onwards stays locked.

**Pieces** (`s7_2_tiles.py`): squares of 96 pixels (about 200 km) plus 8 on each side; up to 5 with fire and about 4 without per image, half of these where something looks hot. Each piece counts for those left out. Not used as answers: places no satellite looked at, doubtful points, the ring around a fire, and lone "no fire" pixels with NOAA's strict code, which by eye are mostly real fires.

**Inputs:** bands 7 and 14 at the five times; 15, 6, 5, 3 and 2 now; what is usual at that place, month and hour; sun height; known static hot spots. Not the clock, not the place, not NOAA's fire code.

**The four networks** (`s7_3_train.py`), same inputs, pieces and recipe:

| | What it is | What it tests |
|---|---|---|
| **P** | one pixel and its last hour, no neighbours | whether the picture matters at all |
| **U** | small U-Net, shrinks twice | the usual choice |
| **F** | never shrinks; each pixel sees about 50 km around | our favourite on paper |
| **T** | F, with the last hour read in order by 3D filters | whether time needs its own treatment |

**Recipe**, the same for all and not tuned: 12 passes over the pieces, AdamW, flips, W02's loss. Each pixel is normalized by itself, so a piece and a whole image give the same answer (batch averages were a weak point of R05). The mix of examples is measured in every tenth of each pass.

## 4. Rules

1. **Choice.** On the 393 validation passes, each network is set to give as many false alarm pixels as W02, at W02's two settings (0.5 and 2.0). The one that finds most VIIRS fires, average of the two, is chosen. Within 0.5 points the simpler one wins, in the order P, U, F, T.
2. **Filter.** If the chosen one finds fewer fires than W02, we stop. No version is spent.
3. **Controls on the chosen one,** only to learn: with a third of the images, and without the last hour.
4. **Exam (N01, version 6 of 10).** The 30 development days, every image, three trainings that differ only in their luck, with the scorecard and alert rules of W02. Two entries fixed now: the network alone, and the average of the network and W02 (log-odds).
   - **Better than v1:** at the same share of fires, at least 10% fewer unconfirmed alerts a day with the whole interval above zero, at one of the two settings and not worse than −5% at the other; fires of 50–100 and 100 MW or more within 3 points; H2 (no blind hours) met. This is the rule W04 was judged with, plus H2.
   - **Can compete with v2:** at least 40% of the fires with 38 unconfirmed alerts a day or fewer. Then it is worth giving it v2's second step.
5. **Córdoba, once,** with the network frozen, if it meets either of the two. Nothing is changed after seeing it.
6. Whatever happens, nothing goes live without the owner's yes. R06 stays paused.

**What could go wrong.** The labels are NASA's and NASA misses fires too, so a network that sees more may look worse. Choosing among four on the same images favours the winner a little: that is why the exam is on other days and hours. The daylight bands could teach places instead of fires; the exam at night hours would show it.

## 5. How it ran (notes, no results here)

- **Pieces:** 5,951 of the 6,000 images (99.2%), 48,662 pieces, 163,747 fire pixels. One part fell on a slow machine and was split again; every image was used exactly once.
- **First trainings lost:** killed after about a minute, out of memory, because the files were mapped into it. A probe with all the data and no GPU showed it and proved the fix. Nothing was learned in them and no score was seen.
- **Scoring split in two** to save GPU hours (6 that week): the images are read and prepared without a GPU (393 of 393 passes), then the networks score them. Same numbers as before on the test passes. The rules of section 4 did not change.
