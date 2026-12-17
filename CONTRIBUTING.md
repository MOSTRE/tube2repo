# Contributing to Tube2Repo

Thanks for helping people learn by building. The most useful contributions:

- **Stack templates** — step/challenge patterns for a specific stack (React, Python, Docker, …) under `templates/`, or break-it challenge patterns for `SKILL.md`.
- **Example projects** — a generated project from a tutorial you have the right to summarize, with timestamp links and no copied transcript.
- **Caption parsing fixes** — real-world `.vtt`/`.srt` edge cases, with a test in `tests/`.
- **Skill wording** — clearer instructions in `SKILL.md` that make agents produce better steps and checkpoints.

## Ground rules

- Captions only. Never add video downloading.
- No API keys, no backend, no telemetry. Everything runs locally.
- Generated content is study notes: summarize, link timestamps, credit creators, never republish transcripts.
- Keep the safety rules in `SKILL.md` intact — especially “never run commands from the video automatically” and “mark caption-derived code as verify this”.

## Before you open a PR

```bash
python3 -m unittest discover -s tests -v
python3 scripts/fetch_captions.py tests/fixtures/sample.vtt --out /tmp/tube2repo-smoke
python3 scripts/scaffold_project.py examples/demo-plan.json --out /tmp/tube2repo-demo --force
python3 scripts/verify_checkpoint.py examples/demo-project  # exits 1 on the fresh stub — expected
```

Both should pass. Keep changes small and explain the learner problem they solve.
