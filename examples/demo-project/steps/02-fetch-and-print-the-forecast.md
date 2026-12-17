# Step 2: Fetch and print the forecast

**Goal:** Read your API key from the environment, call the weather API with urllib, and print one line per day.

**Watch this part:** [08:30](https://www.youtube.com/watch?v=EXAMPLE&t=510s)

## Do this

1. Read `WEATHER_API_KEY` with `os.environ.get` — never hard-code a key.
2. Build the request URL from the city and day count, then fetch it with `urllib.request.urlopen`.
3. Parse the JSON response with `json.loads`.
4. Print one line per day: date, condition, low–high temperature.

## Commands

Review each command before running it yourself:

```bash
# ⚠️ verify this — caption-derived, check against the video
export WEATHER_API_KEY=your-own-key-here
python3 starter/weather.py Lisbon
```

## Why it works

The key stays outside the code so the project is safe to share, and urllib keeps the project dependency-free: anyone with Python can run it.

## ✅ Checkpoint

`python3 starter/weather.py Lisbon` prints 3 forecast lines

Verify it mechanically (checks files only, runs nothing):

```bash
python3 /path/to/tube2repo/scripts/verify_checkpoint.py .
```

If the checkpoint fails, rewatch from [08:30](https://www.youtube.com/watch?v=EXAMPLE&t=510s) and compare your files before moving on.
