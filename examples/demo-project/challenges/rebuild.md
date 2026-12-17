# Rebuild it from memory

This is the real test. Following a tutorial proves you can follow; rebuilding proves you learned.

**Goal:** Rebuild the Tiny Weather CLI from memory in a fresh folder: argparse interface, environment-variable key, urllib fetch, friendly errors.

## Rules

1. Close the video, the step files, and your finished starter/weather.py.
2. Official Python docs are allowed; your old code is not.
3. Open a hint only after 10 stuck minutes — and note which hint you needed.
4. When it works, diff your rebuild against starter/weather.py and write down every unexpected difference.

## Hints (open in order, only when stuck)

<details>
<summary>Hint 1</summary>

The shape is: parse args → read key → build URL → fetch → parse JSON → print lines. Write those as comments first.

</details>

<details>
<summary>Hint 2</summary>

argparse: `parser.add_argument('city')` and `parser.add_argument('--days', type=int, default=3)`.

</details>

<details>
<summary>Hint 3</summary>

Fetch: `with urllib.request.urlopen(url) as response: data = json.loads(response.read())`.

</details>

<details>
<summary>Hint 4</summary>

Errors: missing key and HTTP 404 both end with `raise SystemExit('clear message')`.

</details>

## Done when

- The rebuild passes the same checkpoints as the original (`verify_checkpoint.py` against your new folder, if you copied `checkpoints.json` over).
- You can explain the project out loud in 2 minutes without notes.
