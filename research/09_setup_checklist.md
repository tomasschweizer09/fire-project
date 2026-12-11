# Setup checklist: what you need to do on your side

Written 2026-12-11. Do these in order. **Part A (steps 1–7) is all you need before Phase 2's first milestone (M1a)** and takes about 1–1.5 hours. Parts B and C can wait until the milestone that needs them. Everything here is free.

Milestone names (M1a, M1b, M2…) are defined in [`10_phase2_plan.md`](10_phase2_plan.md). Evidence for the facts below is in the linked research files.

## Summary

| # | Step | Needed for | Time | Cost | Waiting time |
|---|---|---|---|---|---|
| 1 | Put Git on your PowerShell PATH | everything | 5 min | $0 | none |
| 2 | Install uv and Python 3.13 | M1a | 10 min | $0 | none |
| 3 | (Optional) Install VS Code | M1a | 10 min | $0 | none |
| 4 | Create the data folder `C:\fires-data` | M1a | 1 min | $0 | none |
| 5 | Create a Telegram bot | M1a | 15 min | $0 | none |
| 6 | Get a NASA FIRMS MAP_KEY | M1a | 5 min | $0 | arrives by e-mail |
| 7 | Create the `.env` secrets file | M1a | 5 min | $0 | none |
| 8 | healthchecks.io account | M1b | 5 min | $0 | none |
| 9 | GitHub Actions secrets and Pages | M1b, M2b | 10 min | $0 | none |
| 10 | Laptop power settings | M1b (if the laptop is the host) | 2 min | $0 (electricity) | none |
| 11 | Choose your areas of interest | M1b | 15 min (thinking) | $0 | none |
| 12 | (Optional) NASA Earthdata Login | M4, only if needed | 5 min | $0 | not verified by the research |
| 13 | (Optional) An always-on VM | M2+ | 30–60 min | $0 (Oracle) or ~€5.50+/month (Hetzner) | Oracle may need card + phone checks |
| 14 | (Optional) Kaggle and Colab | optional DL track | 10 min | $0 | none |

**What you do NOT need:** WSL2, Docker, conda/Miniforge (only a fallback), NVIDIA drivers or CUDA, an AWS account, new hardware, or any paid service for M1–M4. Reasons: [06 §7](06_open_source.md) (WSL2 would take ~4 GB of your 8 GB RAM by default; Docker Desktop lists 8 GB RAM as its minimum), [07 §2](07_architecture.md) (hosting).

---

## Part A: before M1a

### 1. Put Git on your PowerShell PATH (5 min)

**What and why.** Git is installed (`C:\Program Files\Git\cmd\git.exe`), but during the Phase 1 session (2026-12-09) the PowerShell used by Claude Code could not find the `git` command. This is an observation from that session, not a research finding: if `git --version` already works for you, there is nothing to fix. Phase 2 will run git often, so check once.

**How.**
1. Open a new PowerShell window and type `git --version`.
2. If you see a version number, skip to step 2.
3. If not: press Start, type "environment variables", open **Edit environment variables for your account**, select `Path` → **Edit** → **New**, add `C:\Program Files\Git\cmd`, click OK on all windows, close and reopen PowerShell, and try `git --version` again.

### 2. Install uv and Python 3.13 (10 min)

**What and why.** `uv` is one small tool that installs Python, creates a private package folder for the project (a "virtual environment", `.venv`) and records exact package versions in a lockfile so the laptop, GitHub Actions and Colab all install the same thing. It is the recommended setup for this laptop: every package M1–M4 needs has ready-made Windows builds for Python 3.13, so no compilers, conda or WSL2 are needed ([06 §7](06_open_source.md)).

**How.**
1. In PowerShell run the official installer from [docs.astral.sh/uv](https://docs.astral.sh/uv/):
   `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
2. Close and reopen PowerShell, then run `uv --version`.
3. Run `uv python install 3.13`, then `uv python list` and check that a 3.13 version is listed as installed.

You don't need to create the project yet; Phase 2's first task does that.

### 3. (Optional) Install VS Code (10 min)

A free code editor that makes it easier to read the files Claude writes, see Git changes and run Python. Download from code.visualstudio.com and install the **Python** extension. Skip it if you're happy using Claude Code and Notepad.

### 4. Create the data folder `C:\fires-data` (1 min)

**Why.** This project folder is inside OneDrive. Satellite files are large, and OneDrive would try to upload them; it can also copy a database file while it is half-written. Keep data, the SQLite database and big outputs outside OneDrive ([07 §1.6](07_architecture.md), [06 §7](06_open_source.md)).

**How.** In File Explorer, open `C:\` and create a folder named `fires-data`. Check that you have tens of GB free on `C:` (you have ~143 GB).

### 5. Create a Telegram bot (15 min)

**What and why.** Alerts arrive as Telegram messages from a "bot" (an automated account) that only you talk to. Telegram's Bot API is free and is just an HTTPS request ([07 §1.5](07_architecture.md)).

**How.**
1. Install Telegram on your phone (it needs a phone number) and, optionally, Telegram Desktop on the laptop (https://telegram.org/apps).
2. In Telegram, search for **@BotFather** (the official bot with a blue check mark), send `/newbot`, choose a name and a username ending in `bot`.
3. BotFather replies with a **token** like `123456789:AA…`. This is a password. Put it **only** in `.env` (step 7). Never paste it into a chat (including with Claude), a code file, a screenshot or anywhere public.
4. Open a chat with your new bot and send it any message (for example "hola").
5. In a browser, open `https://api.telegram.org/bot<TOKEN>/getUpdates` (replace `<TOKEN>`). Find `"chat":{"id":` followed by a number. That number is your **chat ID**.

### 6. Get a NASA FIRMS MAP_KEY (5 min)

**What and why.** FIRMS is NASA's free service for ready-made fire detections. M1 downloads VIIRS fire points for Argentina from its API, which needs a free key. Limit: 5,000 requests per 10 minutes, far more than needed ([02 §4.1](02_data_sources.md)).

**How.** Go to https://firms.modaps.eosdis.nasa.gov/api/map_key/, enter your e-mail and request a key. It arrives by e-mail (the research did not record how long that takes; check spam). Phase 2 can start with key-free test files if it hasn't arrived.

### 7. Create the `.env` secrets file (5 min)

**What and why.** `.env` is a plain text file in the project folder that holds secrets. It is already listed in `.gitignore`, so Git never uploads it to your public repo (a CLAUDE.md rule).

**How.**
1. In the project folder, create a file named exactly `.env` (in VS Code: New File; in Notepad: "Save as type: All files").
2. Put in these lines with your values:
   ```
   TELEGRAM_BOT_TOKEN=...
   TELEGRAM_CHAT_ID=...
   FIRMS_MAP_KEY=...
   FIRES_DATA_DIR=C:\fires-data
   ```
3. Check it is ignored: in PowerShell, in the project folder, run `git check-ignore .env`. It must print `.env`. If it prints nothing, stop and ask Claude to fix `.gitignore` before committing anything.

**You are ready for M1a.**

---

## Part B: before M1b (automatic, always-on alerts)

### 8. healthchecks.io account (5 min)

**What and why.** A free "dead man's switch": the pipeline pings a URL every run; if pings stop, healthchecks.io e-mails you. The free plan has 20 checks ([07 §1.7](07_architecture.md)). **How:** sign up at healthchecks.io, create one check (period 15 min, grace 30 min), copy its ping URL into `.env` as `HEALTHCHECK_URL=...`. When M2 moves the schedule to every 10 minutes, change the period to 10 min.

### 9. GitHub Actions secrets and Pages (10 min)

**What and why.** When the pipeline runs on GitHub's free servers ("Actions"), it can't read your laptop's `.env`. You store the same values as encrypted **repository secrets**. Later (M2b) GitHub Pages hosts the fire map for free ([07 §1.5](07_architecture.md)).

**How.** On github.com, open the `fire-project` repo → **Settings → Secrets and variables → Actions → New repository secret**. Add `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `FIRMS_MAP_KEY`, `HEALTHCHECK_URL` with the same values. For M2b: **Settings → Pages**, source "GitHub Actions".

**Know the limits** ([07 §2](07_architecture.md)): schedules run at most every 5 minutes and can be delayed or skipped; in a public repo they switch off after 60 days with no repository activity; and GitHub's terms restrict Actions use "unrelated to" the software project, which makes a 24/7 alert service a grey area (decision D2 in [open_questions.md](open_questions.md)).

### 10. Laptop power settings (2 min, only if the laptop is the host)

Settings → System → Power → set **"When plugged in, put my device to sleep after"** to **Never**, and keep it plugged in. Windows updates and closing the lid will still interrupt it, which is why the always-on host is GitHub Actions or a VM ([07 §2.2](07_architecture.md)).

### 11. Choose your areas of interest (15 min)

In early December 2026 there were ~40–150 new ~10 km fire cells per day in a box around Argentina (an upper bound, since the box includes parts of neighbouring countries), and the August–September peak is likely several times higher. Individual messages for each would be unreadable ([07 §1.5](07_architecture.md)). Decide which provinces or places (for example, Córdoba sierras, the Paraná Delta, Andean Patagonia) get **individual** alerts; everything else goes into one daily digest. You can change this later in `config/settings.toml`.

---

## Part C: later and optional

### 12. (Optional, M4) NASA Earthdata Login (5 min)

A free NASA account (https://urs.earthdata.nasa.gov) needed only for NASA archives such as LAADS. M4's training labels can come from FIRMS (MAP_KEY) and NOAA's open AWS buckets, which need no account, so create it only if Phase 2 asks for it.

### 13. (Optional, M2 or later) An always-on server (30–60 min)

If GitHub Actions delays or the terms become a problem, move the same code to a small server ([07 §2](07_architecture.md)):
- **Oracle Cloud Always Free**: $0, but sign-up needs a card and phone, the free Arm allowance was cut to 2 CPUs / 12 GB on 2026-06-15, idle machines can be reclaimed, and setup means Linux + SSH (hard for a beginner).
- **Hetzner**: from ~€5.49/month + VAT. Simpler and reliable. **This is the only step that could cost money; it is optional.**

### 14. (Optional, deep-learning track) Kaggle and Google Colab (10 min)

Free GPUs for training neural networks, which your laptop can't do. Colab (https://colab.research.google.com) needs a Google account; Kaggle (https://www.kaggle.com) needs a Kaggle account (Kaggle may ask for phone verification to enable GPUs; not verified by the research). Neither publishes a guaranteed quota: Colab sessions last at most ~12 h; Kaggle is commonly reported at ~30 GPU-hours/week ([07 §2.1 K](07_architecture.md)). Not needed for M1–M4.

---

## Costs and hardware

| Item | Cost |
|---|---|
| All data (NOAA GOES-19, NASA FIRMS, NOAA VIIRS on AWS) | $0; open licences, attribution requested ([02 §0](02_data_sources.md)) |
| Software (uv, Python, libraries, VS Code, Telegram) | $0 |
| Hosting M1–M2 (laptop / GitHub Actions public repo) | $0 |
| Optional VM | $0 (Oracle) or ~€5.50–12/month (Hetzner) |
| Hardware | **None to buy.** The laptop is enough: classic ML trains on its CPU, and GOES files are cropped to ~5 MB per band ([03 §9.1](03_methods_classical.md)). Disk: M3/M4 use **sampled** days, not continuous downloads (continuous GOES bands would be ~210–300 GB/month, [02 §6](02_data_sources.md)). |
| Internet | M1: kilobytes. M2: ~275 MB/day of fire files if run on the laptop 24/7. M3/M4 sampling: tens of GB in total, spread over sessions. |
