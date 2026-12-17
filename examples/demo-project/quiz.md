# Quiz

Answer out loud or on paper before opening each answer.

### 1. Why does the key come from an environment variable instead of a constant in weather.py?

<details>
<summary>Answer</summary>

So the code can be shared and committed without leaking the secret, and each user supplies their own key. A hard-coded key ends up in git history forever.

</details>

### 2. What does argparse give you for free that hand-parsing sys.argv does not?

<details>
<summary>Answer</summary>

Generated --help, type conversion, defaults, and clear error messages for bad input — the whole CLI contract in a few lines.

</details>

### 3. Your tool prints nothing and exits 0. Which break-it challenge was that, and what is the general lesson?

<details>
<summary>Answer</summary>

The off-by-one forecast (--days 0). Lesson: validate inputs at the boundary; silent wrong output is harder to catch than a crash.

</details>

### 4. Why catch HTTPError specifically instead of a bare except?

<details>
<summary>Answer</summary>

A bare except also swallows real bugs (typos, logic errors) and turns them into a misleading 'unknown city'. Specific exceptions keep failures honest.

</details>

---

Score: ___ / 4. Anything you missed goes into your flashcards.
