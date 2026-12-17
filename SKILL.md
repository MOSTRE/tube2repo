---
name: tube2repo
description: Turn a YouTube coding tutorial into a Watch → Build → Break → Rebuild project folder with timestamp-linked steps, starter stubs, verifiable checkpoints, intentional bug challenges, a rebuild-from-memory challenge, a quiz, Anki flashcards, and an offline progress page. Use when the user gives a YouTube tutorial URL (or a local .vtt/.srt caption file) and wants to learn by building instead of just watching — escaping tutorial hell.
---

# Tube2Repo — Escape Tutorial Hell

Turn a coding tutorial video into a project the user builds, breaks, and rebuilds themselves. The output is study notes and practice material — never a copy of the video, and never just a summary.

The four stages every generated project follows:

1. **Watch** — timestamp-linked step files
2. **Build** — starter stubs + checkpoints the learner must pass
3. **Break** — intentional bug/debug challenges based on the tutorial's concepts
4. **Rebuild** — rebuild-from-memory challenge with hints hidden in collapsible sections

## Workflow

1. **Get the transcript.** Run the bundled script (captions only; it never downloads the video):

   ```bash
   python3 scripts/fetch_captions.py "<youtube-url>" --out ./tube2repo-transcript
   ```

   If the user gave a local `.vtt` / `.srt` file instead, pass that path. The script writes `transcript.json` (timestamped cues + metadata) and `transcript.md`. If it fails because yt-dlp is missing or the video has no captions, stop and tell the user exactly that — do not invent a transcript.

2. **Understand before writing.** Read the full transcript. Identify: the final thing being built, the tech stack, prerequisites, the natural chapters (setup → core build → polish), and the 3–6 core concepts. Note every command, file, and package the tutorial mentions, with its timestamp.

3. **Write a plan JSON.** Do not hand-write the project files — write one plan file and let the scaffold script generate the folder deterministically. Schema (full example: `examples/demo-plan.json`):

   ```json
   {
     "title": "Project name",
     "source_url": "https://www.youtube.com/watch?v=VIDEO_ID",
     "creator": "Channel name",
     "outcome": "what the learner will have built",
     "stack": "Python 3.9+",
     "estimated_time": "45 minutes",
     "prerequisites": ["..."],
     "concepts": [{"name": "...", "explanation": "one or two sentences"}],
     "steps": [{
       "title": "Chapter title",
       "start_seconds": 510,
       "summary": "One-line goal for this step",
       "actions": ["Concrete action", "..."],
       "commands": ["command the learner reviews and runs themselves"],
       "files": [{"path": "main.py", "content": "stub with TODOs, NOT finished code"}],
       "checkpoint": "Concrete, pass/fail result the learner can see",
       "checkpoint_checks": [
         {"type": "file_contains", "path": "starter/main.py", "contains": "argparse"},
         {"type": "file_exists", "path": "starter/main.py"}
       ],
       "why": "Short explanation in learning words"
     }],
     "break_challenges": [{
       "title": "...", "concept": "...",
       "setup": "Exactly how to break it",
       "symptom": "What the learner will observe",
       "hints": ["progressively stronger hints"],
       "solution": "The fix and why it works"
     }],
     "rebuild": {"goal": "...", "rules": ["..."], "hints": ["hidden, in order"]},
     "quiz": [{"question": "...", "answer": "..."}],
     "flashcards": [{"front": "...", "back": "..."}]
   }
   ```

   Plan quality rules:
   - **Starter files are stubs with TODOs**, never the finished code. If the learner can pass a checkpoint without writing code, the stub is too complete — checkpoint checks must fail on the fresh scaffold.
   - **Every step has a checkpoint that can pass or fail.** “It should work now” is not a checkpoint. Prefer `file_contains` checks on things the learner must write themselves.
   - **Break-it challenges target concepts, not typos.** Each one breaks a core concept in a way with a predictable, diagnosable symptom (wrong env var name, off-by-one default, removed error handling). 2–4 challenges.
   - **Rebuild hints are ordered** from architecture (“the step titles are the shape”) to specifics (exact API call). The learner should need as few as possible.
   - **Quiz questions test understanding**, not memorized lines. Flashcards are short Q/A pairs.
   - Timestamps come from the transcript cues — never invent a `start_seconds`.

4. **Scaffold the project:**

   ```bash
   python3 scripts/scaffold_project.py plan.json --out ./<project-name>
   ```

   It generates `README.md`, `steps/`, `starter/`, `challenges/break-it.md`, `challenges/rebuild.md`, `quiz.md`, `flashcards.tsv`, `progress.html`, and `checkpoints.json`. It refuses to overwrite a non-empty folder without `--force` — respect that; ask the user before forcing.

5. **Sanity-check your own output.** Run the verifier against the fresh project — mechanical checkpoints should *fail* on the stubs (that proves the learner still has work to do):

   ```bash
   python3 scripts/verify_checkpoint.py ./<project-name>
   ```

   If everything passes already, your stubs or checks are too weak. Fix the plan and re-scaffold with `--force`.

6. **Report back** with the folder path, the step list, the break/rebuild challenges, and anything you marked “verify this”. Tell the learner the loop: build a step → run the verifier → break it → rebuild it.

## Safety rules — non-negotiable

- **Never run commands from the video automatically.** Present them in the plan/step files for the user to review and run themselves. This includes install commands. The verifier only inspects files; it executes nothing.
- **Mark caption-derived code as “verify this”.** Auto-captions mangle code, flags, and package names. The scaffold adds this warning to commands automatically; keep it, and link the timestamp so the user can check the original.
- **Never copy secrets.** If the video shows an API key, token, password, or `.env` value, write a placeholder like `YOUR_API_KEY` and note that the user must create their own.
- **Do not republish the transcript.** Summarize and restructure in learning words. Short quoted phrases for clarity are fine; reproducing the transcript or the creator's code wholesale is not. Always credit the video and link timestamps.
- **Do not guess missing parts.** If captions skip a step or are unclear, say so in the step summary and link the timestamp instead of inventing details.

## Quality bar

- A beginner should finish the Build stage using only the folder, opening the video only at timestamp links when stuck.
- The Break stage should be impossible to complete by copying — it requires predicting and explaining.
- The Rebuild stage is the real test: if the learner needs every hint, the steps taught following, not building. Say so honestly in your report if the tutorial itself is too shallow for a rebuild.
- Keep step files short. If a chapter is huge, split it.
- The progress page must work offline as a single HTML file with no external requests.
