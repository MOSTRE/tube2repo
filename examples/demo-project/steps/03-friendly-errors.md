# Step 3: Friendly errors

**Goal:** Handle the three failure modes a real user will hit: missing key, unknown city, and no network.

**Watch this part:** [17:00](https://www.youtube.com/watch?v=EXAMPLE&t=1020s)

## Do this

1. If the key is missing, print how to set it and exit with code 1.
2. Catch HTTP errors and turn a 404 into `Unknown city: <name>`.
3. Catch connection errors and print a one-line message instead of a traceback.

## Commands

Review each command before running it yourself:

```bash
# ⚠️ verify this — caption-derived, check against the video
unset WEATHER_API_KEY && python3 starter/weather.py Lisbon; echo "exit: $?"
```

## Why it works

Most CLI code is error handling. A tool that explains what went wrong is the difference between a tutorial toy and something you would actually give a friend.

## ✅ Checkpoint

Missing key or unknown city prints a clear one-line error and exits non-zero

Verify it mechanically (checks files only, runs nothing):

```bash
python3 /path/to/tube2repo/scripts/verify_checkpoint.py .
```

If the checkpoint fails, rewatch from [17:00](https://www.youtube.com/watch?v=EXAMPLE&t=1020s) and compare your files before moving on.
