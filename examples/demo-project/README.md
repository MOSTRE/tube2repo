# Tiny Weather CLI

> This is a **fictional example** showing Tube2Repo output, generated from [`examples/demo-plan.json`](../demo-plan.json). The tutorial, creator, and video link are made up; no real transcript was used.

Build-along project generated with [Tube2Repo](https://github.com/MOSTRE/tube2repo) — **Watch → Build → Break → Rebuild**. These are study notes in your own learning words; the original video is the source of truth.

- **Video:** [Tiny Weather CLI](https://www.youtube.com/watch?v=EXAMPLE) by Example Creator (fictional)
- **You will build:** a command-line tool that prints a 3-day forecast for a city
- **Stack:** Python 3.9+, standard library only
- **Time:** about 45 minutes

## Before you start

- Python 3.9 or newer (`python3 --version`)
- A free weather API key of your own, stored in an environment variable

> ⚠️ Commands and code marked **verify this** came from captions, which often mangle code. Check them against the video timestamp or official docs before running. Never paste secrets from a video — create your own keys.

## 1. Watch + 2. Build — the steps

Work in `starter/`. After each step, run the checkpoint verifier from this folder:

```bash
python3 /path/to/tube2repo/scripts/verify_checkpoint.py .
```

| # | Step | Video moment | Checkpoint |
|---|------|--------------|------------|
| 1 | [Project setup](steps/01-project-setup.md) | [00:00](https://www.youtube.com/watch?v=EXAMPLE&t=0s) | `python3 starter/weather.py --help` prints usage with `city` and `--days` |
| 2 | [Fetch and print the forecast](steps/02-fetch-and-print-the-forecast.md) | [08:30](https://www.youtube.com/watch?v=EXAMPLE&t=510s) | `python3 starter/weather.py Lisbon` prints 3 forecast lines |
| 3 | [Friendly errors](steps/03-friendly-errors.md) | [17:00](https://www.youtube.com/watch?v=EXAMPLE&t=1020s) | Missing key or unknown city prints a clear one-line error and exits non-zero |

## 3. Break it — then fix it

[Break-it challenges](challenges/break-it.md): intentionally break what you built, predict the symptom, then diagnose it. Debugging your own project is where tutorial knowledge becomes real skill.

## 4. Rebuild it from memory

[Rebuild challenge](challenges/rebuild.md): close the video and the step files, and rebuild the project from memory. Hints are hidden until you need them.

## Remember it

- [Quiz](quiz.md) — check understanding, answers hidden
- [Flashcards](flashcards.tsv) — import into Anki
- [Progress tracker](progress.html) — open in your browser, works offline

## Key concepts

- **argparse** — Python's built-in CLI parser: it turns `weather.py Lisbon --days 3` into typed values and generates --help for free.
- **Environment variables for secrets** — API keys live in the environment (os.environ), never in code, so they cannot leak when you share the project.
- **urllib.request** — The standard-library HTTP client: enough for a JSON API call without installing requests.
- **Failing loudly** — A good CLI prints a clear error and exits non-zero when the city is unknown or the key is missing, instead of crashing with a traceback.
