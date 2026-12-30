# How the live part works

*Written 2026-12-22, during the first trial. The trial's results are in `LOG.md`.*

## The path of one image

| Step | Where it runs | What happens |
|---|---|---|
| 1. Photo | GOES-19 satellite | It photographs the whole continent every 10 minutes |
| 2. Publication | NOAA's public archive | The image appears about 10 minutes after the photo starts |
| 3. Timer | A Google Apps Script in the owner's account | Every 10 minutes it tells GitHub "run now" |
| 4. Model | GitHub Actions, free | Downloads the new images, scores them and groups the alarms into alerts (about 1 to 2 minutes) |
| 5. Results | Branch `live` of this repo | The files are replaced on every run |
| 6. New rule (v2) | GitHub Actions, workflow `live_rule.yml` | Starts when v1's run ends, reviews every suspicious spot and leaves its own results in the branch `live-rule` |
| 7. Page | The website, tab "Live", with a switch between v2 and v1 | Reads the files of both about every 2 minutes. It runs no model itself |

The laptop is not part of it: it can be off.

## The timer

GitHub has its own schedule, and `live.yml` still asks for it. It had not started a single run about 40 minutes after
being set up (22 Dec 2026), although GitHub reported no problems. Other people
[report delays of hours or skipped runs](https://github.com/orgs/community/discussions/201738).

So the timer lives outside GitHub: [`pipeline/s5_1_trigger.gs`](../pipeline/s5_1_trigger.gs), a short Google Apps Script.

- **Set up:** paste the code in a new project on script.google.com, save a GitHub key as the script property
  `GITHUB_TOKEN`, and run `setup` once.
- **Switch off:** run `stop`.
- **The key** is a GitHub "fine-grained" token for this repo only, with permission to start and stop runs. It can't
  change code. It is never written in this repo. It has an end date: when it expires, the timer stops working until a
  new key is saved.
- If GitHub's schedule and the timer both fire, nothing breaks: runs wait for each other, and an image already scored
  is not scored again.

## The new rule (v2)

Program: `pipeline/s5_6_live_rule.py`. Rules and checks: `research/18_next_steps.md`, section 2.

- **How it decides.** v1's tree marks every suspicious spot with a low bar. In every image, two reviewers (R03 and R04) are asked about each spot. It goes out if their average says yes, or if NOAA marks it too and the reviewers don't find it hopeless.
- **Separate from v1.** If v2 fails, v1 goes on as always. v1's program was not touched.
- **Memory.** The reviewers need to know what happened since midnight. That memory is kept in GitHub's cache. If it is lost, the day is scored again from its start, 40 images per run, and for about an hour v2 runs late.
- **Files.** The reviewers are in the release [`live-rule-inputs`](https://github.com/tomasschweizer09/fire-project/releases/tag/live-rule-inputs); their fingerprints are checked against `results/stage4/combine/candidate_noaa.json`.
- **To stop it:** disable the "live-rule" workflow on GitHub.

## The daily check of both models

NASA's quick fire points last 7 days, so `nasa_points.yml` saves them twice a day in the branch
[`nasa-points`](https://github.com/tomasschweizer09/fire-project/tree/nasa-points). Then `pipeline/s5_9_daily_check.py` compares every whole day of v1 and v2 with them:

| File in `check/` | What it has |
|---|---|
| `summary.json` | All the days together, and v2 against v1 on the days both have |
| `days.csv` | One line per day and model: alerts, confirmed, unconfirmed, NASA's fires and how many were caught |
| `alerts.csv` | Every new alert: where, when, confirmed or not, minutes before NASA's pass |
| `fires.csv` | Every fire NASA saw, and which model had an alert next to it |

It teaches the models nothing. It shows, on days nobody chose anything with, whether v2 is really better, at which hours it fails and which fires it misses.

## The model files

The model, the maps of "what is normal here" and the masks are public in the release
[`live-inputs`](https://github.com/tomasschweizer09/fire-project/releases/tag/live-inputs). Each run checks their
fingerprints against `results/stage5/live_inputs_sha256.txt` before using them.

## What the numbers on the page mean

| Number | Meaning |
|---|---|
| Alerts now | Alerts active in the newest image, according to the model |
| Found by NOAA in the same image | NOAA's high-confidence fire pixels over Argentina, with pixels up to 3 apart counted as one fire, close to how the model's alerts are grouped |
| Alerts in the last 24 hours | All alerts of the last 24 hours, or since the start if it has run for less |
| Last image | When the satellite photographed Argentina, and how long ago |

More alerts than NOAA does not mean a better model: in tests it found many more fires, and also raised more false alarms.

## How we check it

| Check | Result so far |
|---|---|
| The live code gives the same scores as the Kaggle code | ✅ 1,074 of 1,074 pixels of a 2024 image, difference 0 |
| It handles real-time images without errors | ✅ 9 of 9 images in the trial |
| It starts by itself | ✅ the Google timer started runs at 15:52 and 16:02 UTC on 22 Dec |
| The alerts are real fires | First day: 24 of 74 confirmed (32%). `pipeline/s5_2_trial_check.py` looks for a NASA fire point within 5 km in the 12 hours after each alert |

"Not confirmed" does not always mean false: the fire can be under clouds, too small, or out before the next pass.

## The trial, and running without a limit

The trial was 9 images on 22 Dec 2026 (13:50 to 15:10 UTC), all scored without errors. The same day the owner removed the
limit, so the model keeps running. To stop it, run `stop` in the Google script and disable the "live" workflow on
GitHub; `STOP_AFTER` in `.github/workflows/live.yml` brings back a limit (0 = none).
