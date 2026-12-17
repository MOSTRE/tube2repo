#!/usr/bin/env python3
"""Turn a Tube2Repo plan JSON into a Watch -> Build -> Break -> Rebuild project.

The agent writes the plan (from captions); this script deterministically
generates the project folder so every output has the same structure:

    <project>/
    ├── README.md
    ├── steps/01-....md          Watch: timestamp-linked step files
    ├── starter/                 Build: stub files the learner completes
    ├── challenges/break-it.md   Break: intentional bug/debug challenges
    ├── challenges/rebuild.md    Rebuild: from-memory challenge, hidden hints
    ├── quiz.md
    ├── flashcards.tsv           Anki import
    ├── progress.html            offline tracker (filled from templates/)
    └── checkpoints.json         machine-checkable checkpoints

Usage:
    python3 scaffold_project.py plan.json --out ./my-project
    python3 scaffold_project.py plan.json --out ./my-project --force

Plan schema (see examples/demo-plan.json for a full example):
    {
      "title": "Tiny Weather CLI",
      "source_url": "https://www.youtube.com/watch?v=VIDEO_ID",
      "creator": "Channel name",                // optional
      "outcome": "a CLI that prints a forecast",// optional
      "stack": "Python 3.9+",                   // optional
      "estimated_time": "45 minutes",           // optional
      "prerequisites": ["Python 3.9+"],         // optional
      "demo_note": "Fictional example...",      // optional banner
      "concepts": [{"name": "...", "explanation": "..."}],
      "steps": [{
        "title": "Project setup",
        "start_seconds": 0,
        "summary": "What happens in this part of the video.",
        "actions": ["Do this", "Then this"],
        "commands": ["python3 weather.py --help"],
        "files": [{"path": "weather.py", "content": "# TODO\n"}],
        "checkpoint": "python3 weather.py --help prints usage",
        "checkpoint_checks": [
          {"type": "file_contains", "path": "starter/weather.py",
           "contains": "argparse"}
        ]
      }],
      "break_challenges": [{
        "title": "...", "concept": "...", "setup": "Break X by ...",
        "symptom": "What the learner will see",
        "hints": ["..."], "solution": "..."
      }],
      "rebuild": {"goal": "...", "rules": ["..."], "hints": ["..."]},
      "quiz": [{"question": "...", "answer": "..."}],
      "flashcards": [{"front": "...", "back": "..."}]   // optional;
        // generated from concepts when omitted
    }

Safety: this script only writes text files inside --out. It never executes
commands from the plan. Starter file paths must be relative and stay inside
starter/. Existing non-empty output is refused unless --force is given.
Python standard library only.
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

REPO_URL = "https://github.com/MOSTRE/tube2repo"
CHECK_TYPES = {"file_exists", "file_contains"}


class PlanError(Exception):
    """A user-facing failure with a clear message."""


def slugify(text, fallback="step"):
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return slug or fallback


def format_timestamp(seconds):
    total = int(seconds or 0)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def timestamp_url(source_url, start_seconds):
    """Deep-link into the video at start_seconds (YouTube URLs only)."""
    if not source_url:
        return None
    parsed = urlparse(source_url)
    host = parsed.hostname or ""
    video_id = None
    if host.endswith("youtu.be"):
        video_id = parsed.path.strip("/") or None
    elif "youtube.com" in host:
        values = parse_qs(parsed.query).get("v")
        video_id = values[0] if values else None
    if not video_id:
        return source_url
    return f"https://www.youtube.com/watch?v={video_id}&t={int(start_seconds or 0)}s"


def safe_relative_path(raw, what="path"):
    """Return a Path that is guaranteed relative and cannot escape its root."""
    path = Path(str(raw))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise PlanError(f"Unsafe {what} in plan: {raw!r} (must be relative, no '..')")
    return path


def load_plan(path):
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PlanError(f"Plan file not found: {path}")
    except json.JSONDecodeError as exc:
        raise PlanError(f"Plan file is not valid JSON: {exc}")
    validate_plan(plan)
    return plan


def validate_plan(plan):
    if not isinstance(plan, dict):
        raise PlanError("Plan must be a JSON object.")
    if not str(plan.get("title", "")).strip():
        raise PlanError("Plan is missing a non-empty 'title'.")
    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        raise PlanError("Plan needs a non-empty 'steps' list.")
    for i, step in enumerate(steps, 1):
        if not isinstance(step, dict) or not str(step.get("title", "")).strip():
            raise PlanError(f"Step {i} is missing a 'title'.")
        if not str(step.get("checkpoint", "")).strip():
            raise PlanError(
                f"Step {i} ({step.get('title')!r}) is missing a 'checkpoint'. "
                "Every step needs a checkpoint that can pass or fail."
            )
        for f in step.get("files", []) or []:
            safe_relative_path(f.get("path", ""), "starter file path")
        for check in step.get("checkpoint_checks", []) or []:
            if check.get("type") not in CHECK_TYPES:
                raise PlanError(
                    f"Step {i}: unknown checkpoint check type {check.get('type')!r}. "
                    f"Supported: {sorted(CHECK_TYPES)}"
                )
            safe_relative_path(check.get("path", ""), "checkpoint check path")
            if check["type"] == "file_contains" and not str(check.get("contains", "")):
                raise PlanError(f"Step {i}: file_contains check needs a 'contains' string.")


def _concepts(plan):
    out = []
    for concept in plan.get("concepts", []) or []:
        if isinstance(concept, str):
            out.append({"name": concept, "explanation": ""})
        elif isinstance(concept, dict) and concept.get("name"):
            out.append({"name": str(concept["name"]),
                        "explanation": str(concept.get("explanation", ""))})
    return out


def _step_filename(index, step):
    return f"{index:02d}-{slugify(step['title'])}.md"


def render_readme(plan):
    title = plan["title"]
    source = plan.get("source_url")
    lines = [f"# {title}", ""]
    if plan.get("demo_note"):
        lines += [f"> {plan['demo_note']}", ""]
    lines += [
        f"Build-along project generated with [Tube2Repo]({REPO_URL}) — "
        "**Watch → Build → Break → Rebuild**. These are study notes in your "
        "own learning words; the original video is the source of truth.",
        "",
    ]
    if source:
        creator = f" by {plan['creator']}" if plan.get("creator") else ""
        lines.append(f"- **Video:** [{title}]({source}){creator}")
    if plan.get("outcome"):
        lines.append(f"- **You will build:** {plan['outcome']}")
    if plan.get("stack"):
        lines.append(f"- **Stack:** {plan['stack']}")
    if plan.get("estimated_time"):
        lines.append(f"- **Time:** about {plan['estimated_time']}")
    lines.append("")

    if plan.get("prerequisites"):
        lines += ["## Before you start", ""]
        lines += [f"- {item}" for item in plan["prerequisites"]]
        lines.append("")

    lines += [
        "> ⚠️ Commands and code marked **verify this** came from captions, "
        "which often mangle code. Check them against the video timestamp or "
        "official docs before running. Never paste secrets from a video — "
        "create your own keys.",
        "",
        "## 1. Watch + 2. Build — the steps",
        "",
        "Work in `starter/`. After each step, run the checkpoint verifier "
        "from this folder:",
        "",
        "```bash",
        "python3 /path/to/tube2repo/scripts/verify_checkpoint.py .",
        "```",
        "",
        "| # | Step | Video moment | Checkpoint |",
        "|---|------|--------------|------------|",
    ]
    for i, step in enumerate(plan["steps"], 1):
        stamp = format_timestamp(step.get("start_seconds", 0))
        url = timestamp_url(source, step.get("start_seconds", 0))
        moment = f"[{stamp}]({url})" if url else stamp
        checkpoint = str(step["checkpoint"]).replace("|", "\\|")
        lines.append(
            f"| {i} | [{step['title']}](steps/{_step_filename(i, step)}) "
            f"| {moment} | {checkpoint} |"
        )
    lines += [
        "",
        "## 3. Break it — then fix it",
        "",
        "[Break-it challenges](challenges/break-it.md): intentionally break "
        "what you built, predict the symptom, then diagnose it. Debugging "
        "your own project is where tutorial knowledge becomes real skill.",
        "",
        "## 4. Rebuild it from memory",
        "",
        "[Rebuild challenge](challenges/rebuild.md): close the video and "
        "the step files, and rebuild the project from memory. Hints are "
        "hidden until you need them.",
        "",
        "## Remember it",
        "",
        "- [Quiz](quiz.md) — check understanding, answers hidden",
        "- [Flashcards](flashcards.tsv) — import into Anki",
        "- [Progress tracker](progress.html) — open in your browser, works offline",
        "",
    ]
    concepts = _concepts(plan)
    if concepts:
        lines += ["## Key concepts", ""]
        for concept in concepts:
            suffix = f" — {concept['explanation']}" if concept["explanation"] else ""
            lines.append(f"- **{concept['name']}**{suffix}")
        lines.append("")
    return "\n".join(lines)


def render_step(plan, index, step):
    source = plan.get("source_url")
    stamp = format_timestamp(step.get("start_seconds", 0))
    url = timestamp_url(source, step.get("start_seconds", 0))
    lines = [f"# Step {index}: {step['title']}", ""]
    if step.get("summary"):
        lines += [f"**Goal:** {step['summary']}", ""]
    if url:
        lines += [f"**Watch this part:** [{stamp}]({url})", ""]
    actions = step.get("actions") or []
    if actions:
        lines += ["## Do this", ""]
        lines += [f"{n}. {action}" for n, action in enumerate(actions, 1)]
        lines.append("")
    files = step.get("files") or []
    if files:
        lines += ["## Files in this step", ""]
        lines += [f"- `starter/{f['path']}`" for f in files]
        lines.append("")
    commands = step.get("commands") or []
    if commands:
        lines += ["## Commands", "",
                  "Review each command before running it yourself:", "",
                  "```bash",
                  "# ⚠️ verify this — caption-derived, check against the video",
                  *commands, "```", ""]
    if step.get("why"):
        lines += ["## Why it works", "", str(step["why"]), ""]
    lines += [
        "## ✅ Checkpoint", "",
        str(step["checkpoint"]), "",
        "Verify it mechanically (checks files only, runs nothing):", "",
        "```bash",
        "python3 /path/to/tube2repo/scripts/verify_checkpoint.py .",
        "```", "",
    ]
    if url:
        lines.append(
            f"If the checkpoint fails, rewatch from [{stamp}]({url}) and "
            "compare your files before moving on."
        )
        lines.append("")
    return "\n".join(lines)


def render_break_it(plan):
    lines = [
        "# Break it — then fix it", "",
        "You built it by following along. Now prove you understand it: each "
        "challenge breaks one concept on purpose. **Predict the symptom "
        "before you run anything**, then diagnose and fix it. Done when you "
        "can explain, in one sentence, why it broke and what fixed it.", "",
    ]
    challenges = plan.get("break_challenges") or []
    if not challenges:
        lines += [
            "No break-it challenges were generated for this project. Make "
            "your own: change one value, rename one variable in one place "
            "only, or delete one line — predict, run, explain.", "",
        ]
    for i, challenge in enumerate(challenges, 1):
        lines += [f"## {i}. {challenge.get('title', 'Break it')}", ""]
        if challenge.get("concept"):
            lines += [f"**Concept:** {challenge['concept']}", ""]
        if challenge.get("setup"):
            lines += [f"**Break it:** {challenge['setup']}", ""]
        lines += ["**Predict first:** write down what you expect to happen, "
                  "then run it.", ""]
        if challenge.get("symptom"):
            lines += ["<details>", "<summary>Expected symptom</summary>", "",
                      str(challenge["symptom"]), "", "</details>", ""]
        for n, hint in enumerate(challenge.get("hints") or [], 1):
            lines += ["<details>", f"<summary>Hint {n}</summary>", "",
                      str(hint), "", "</details>", ""]
        if challenge.get("solution"):
            lines += ["<details>", "<summary>Fix + why</summary>", "",
                      str(challenge["solution"]), "", "</details>", ""]
    return "\n".join(lines)


def render_rebuild(plan):
    rebuild = plan.get("rebuild") or {}
    goal = rebuild.get("goal") or (
        f"Rebuild **{plan['title']}** from memory, in a fresh folder, "
        "without the video or the step files."
    )
    lines = [
        "# Rebuild it from memory", "",
        "This is the real test. Following a tutorial proves you can follow; "
        "rebuilding proves you learned.", "",
        f"**Goal:** {goal}", "",
        "## Rules", "",
    ]
    rules = rebuild.get("rules") or [
        "Close the video and the step files. Your `starter/` folder stays closed too.",
        "Use only official docs and error messages when stuck.",
        "Open a hint only after 10 stuck minutes — and note which hint you needed.",
        "When it works, diff your rebuild against `starter/` and write down every difference you did not expect.",
    ]
    lines += [f"{n}. {rule}" for n, rule in enumerate(rules, 1)]
    lines += ["", "## Hints (open in order, only when stuck)", ""]
    hints = rebuild.get("hints") or [
        f"Re-read the step titles in the README — the order is the architecture.",
        "Start from the checkpoint list: build the smallest thing that passes checkpoint 1.",
    ]
    for n, hint in enumerate(hints, 1):
        lines += ["<details>", f"<summary>Hint {n}</summary>", "",
                  str(hint), "", "</details>", ""]
    lines += [
        "## Done when", "",
        "- The rebuild passes the same checkpoints as the original "
        "(`verify_checkpoint.py` against your new folder, if you copied "
        "`checkpoints.json` over).",
        "- You can explain the project out loud in 2 minutes without notes.",
        "",
    ]
    return "\n".join(lines)


def render_quiz(plan):
    quiz = plan.get("quiz") or []
    lines = ["# Quiz", "",
             "Answer out loud or on paper before opening each answer.", ""]
    if not quiz:
        lines += ["No quiz was generated for this project. Write three "
                  "questions a friend would ask about it, then answer them.", ""]
    for i, item in enumerate(quiz, 1):
        lines += [f"### {i}. {item.get('question', '')}", "",
                  "<details>", "<summary>Answer</summary>", "",
                  str(item.get("answer", "")), "", "</details>", ""]
    if quiz:
        lines += ["---", "",
                  f"Score: ___ / {len(quiz)}. Anything you missed goes into "
                  "your flashcards.", ""]
    return "\n".join(lines)


def render_flashcards(plan):
    cards = plan.get("flashcards") or []
    rows = []
    for card in cards:
        front = str(card.get("front", "")).replace("\t", " ").replace("\n", " ")
        back = str(card.get("back", "")).replace("\t", " ").replace("\n", " ")
        if front and back:
            rows.append(f"{front}\t{back}")
    if not rows:
        for concept in _concepts(plan):
            if concept["explanation"]:
                rows.append(
                    f"What is {concept['name']} in this project?\t{concept['explanation']}"
                )
    return "\n".join(rows) + ("\n" if rows else "")


def checkpoints_payload(plan):
    checkpoints = []
    for i, step in enumerate(plan["steps"], 1):
        checkpoints.append({
            "id": f"step-{i}",
            "step": i,
            "title": step["title"],
            "description": step["checkpoint"],
            "checks": step.get("checkpoint_checks") or [],
        })
    return {"project": plan["title"], "checkpoints": checkpoints}


def _progress_items(plan):
    items = []
    for i, step in enumerate(plan["steps"], 1):
        items.append((f"step-{i}", f"Step {i}: {step['title']}",
                      f"Checkpoint: {step['checkpoint']}"))
    items.append(("break-it", "Break it",
                  "Checkpoint: every break-it challenge diagnosed and fixed"))
    items.append(("rebuild", "Rebuild from memory",
                  "Checkpoint: rebuilt without the video, hints noted"))
    items.append(("quiz", "Quiz + flashcards",
                  "Checkpoint: quiz answered, flashcards imported into Anki"))
    rendered = []
    for item_id, title, checkpoint in items:
        rendered.append(
            f'    <li data-id="{item_id}">\n'
            f'      <input type="checkbox" id="cb-{item_id}">\n'
            f'      <label for="cb-{item_id}">\n'
            f'        <span class="title">{html.escape(title)}</span>\n'
            f'        <div class="checkpoint">{html.escape(checkpoint)}</div>\n'
            f'      </label>\n'
            f'    </li>'
        )
    return "\n".join(rendered)


def render_progress(plan, template_path=None):
    if template_path is None:
        template_path = Path(__file__).resolve().parent.parent / "templates" / "progress.html"
    try:
        template = Path(template_path).read_text(encoding="utf-8")
    except OSError:
        raise PlanError(f"Progress template not found: {template_path}")
    return (
        template
        .replace("{{PROJECT_NAME}}", html.escape(str(plan["title"])))
        .replace("{{VIDEO_URL}}", html.escape(str(plan.get("source_url") or "#"), quote=True))
        .replace("{{STEP_ITEMS}}", _progress_items(plan))
    )


def scaffold(plan, out_dir, force=False):
    """Generate the project folder. Returns the list of written paths."""
    validate_plan(plan)
    out = Path(out_dir)
    if out.exists() and any(out.iterdir()) and not force:
        raise PlanError(
            f"Output folder {out} already exists and is not empty. "
            "Refusing to overwrite — pass --force to regenerate generated files."
        )

    files = {
        "README.md": render_readme(plan),
        "challenges/break-it.md": render_break_it(plan),
        "challenges/rebuild.md": render_rebuild(plan),
        "quiz.md": render_quiz(plan),
        "flashcards.tsv": render_flashcards(plan),
        "progress.html": render_progress(plan),
        "checkpoints.json": json.dumps(checkpoints_payload(plan), indent=2,
                                       ensure_ascii=False) + "\n",
    }
    for i, step in enumerate(plan["steps"], 1):
        files[f"steps/{_step_filename(i, step)}"] = render_step(plan, i, step)
        for starter in step.get("files") or []:
            rel = safe_relative_path(starter["path"], "starter file path")
            files[str(Path("starter") / rel)] = str(starter.get("content", ""))
    if not any(name.startswith("starter/") for name in files):
        files["starter/.gitkeep"] = ""

    written = []
    for rel_name, content in sorted(files.items()):
        target = out / rel_name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(target)
    return written


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate a Watch->Build->Break->Rebuild project from a plan JSON."
    )
    parser.add_argument("plan", help="Path to the plan JSON file")
    parser.add_argument("--out", required=True, help="Output project folder")
    parser.add_argument("--force", action="store_true",
                        help="Regenerate into a non-empty folder")
    args = parser.parse_args(argv)
    try:
        plan = load_plan(args.plan)
        written = scaffold(plan, args.out, force=args.force)
    except PlanError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {len(written)} files to {args.out}/")
    for path in written:
        print(f"  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
