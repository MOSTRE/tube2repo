# Step 1: Project setup

**Goal:** Create the project, add a CLI skeleton with argparse, and prove --help works before writing any real logic.

**Watch this part:** [00:00](https://www.youtube.com/watch?v=EXAMPLE&t=0s)

## Do this

1. Open `starter/weather.py` — it is a stub with TODOs, not the finished code.
2. Import argparse and build a parser with one positional argument, `city`, and an optional `--days` (default 3).
3. Add a `main()` that parses arguments and prints what it received.
4. Run the checkpoint command and read the generated help like a user would.

## Files in this step

- `starter/weather.py`
- `starter/.env.example`

## Commands

Review each command before running it yourself:

```bash
# ⚠️ verify this — caption-derived, check against the video
python3 starter/weather.py --help
```

## Why it works

Starting with the interface forces you to decide what the tool does before how it does it. argparse also gives you --help and error messages for free, which is why the tutorial builds the skeleton first.

## ✅ Checkpoint

`python3 starter/weather.py --help` prints usage with `city` and `--days`

Verify it mechanically (checks files only, runs nothing):

```bash
python3 /path/to/tube2repo/scripts/verify_checkpoint.py .
```

If the checkpoint fails, rewatch from [00:00](https://www.youtube.com/watch?v=EXAMPLE&t=0s) and compare your files before moving on.
