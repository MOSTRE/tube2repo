# Break it — then fix it

You built it by following along. Now prove you understand it: each challenge breaks one concept on purpose. **Predict the symptom before you run anything**, then diagnose and fix it. Done when you can explain, in one sentence, why it broke and what fixed it.

## 1. The silent key

**Concept:** Environment variables for secrets

**Break it:** Rename `WEATHER_API_KEY` to `WEATHER_KEY` in your code only (not in your shell), then run the tool.

**Predict first:** write down what you expect to happen, then run it.

<details>
<summary>Expected symptom</summary>

Your friendly 'missing key' error fires even though you exported the key — the code and the environment now disagree on the name.

</details>

<details>
<summary>Hint 1</summary>

Print the names your code looks up, then compare with `env | grep WEATHER`.

</details>

<details>
<summary>Hint 2</summary>

The bug is a naming mismatch, not a missing key.

</details>

<details>
<summary>Fix + why</summary>

Environment variable names are exact strings. Fix the name in one place so code and shell agree — and notice how the friendly error from Step 3 made this easy to diagnose.

</details>

## 2. Off-by-one forecast

**Concept:** argparse defaults and slicing

**Break it:** Change the `--days` default from 3 to 0 and run without `--days`.

**Predict first:** write down what you expect to happen, then run it.

<details>
<summary>Expected symptom</summary>

The tool runs 'successfully' but prints zero forecast lines — no error, no output.

</details>

<details>
<summary>Hint 1</summary>

Check what `args.days` actually is by printing it.

</details>

<details>
<summary>Hint 2</summary>

Silent wrong output is worse than a crash: where should a sanity check live?

</details>

<details>
<summary>Fix + why</summary>

Validate inputs at the boundary: reject `--days < 1` in argparse (e.g. with a type function or an explicit check) so nonsense fails loudly instead of printing nothing.

</details>

## 3. The traceback leak

**Concept:** Failing loudly, cleanly

**Break it:** Remove your HTTP error handling and ask for a city that does not exist, e.g. `weather.py Atlantis`.

**Predict first:** write down what you expect to happen, then run it.

<details>
<summary>Expected symptom</summary>

A full Python traceback instead of your one-line 'Unknown city' message.

</details>

<details>
<summary>Hint 1</summary>

Which exception type does urllib raise for a 404?

</details>

<details>
<summary>Hint 2</summary>

Catch the specific exception, not bare `except:` — what real bugs would a bare except hide?

</details>

<details>
<summary>Fix + why</summary>

Catch `urllib.error.HTTPError`, check `exc.code == 404`, and print the friendly message. Specific exceptions keep real bugs visible.

</details>
