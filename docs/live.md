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
| 6. Page | The website, tab "Live (v1)" | Reads those files about every 2 minutes. It runs no model itself |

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
