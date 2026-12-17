# Tube2Repo

## Stop watching tutorials. Start finishing them.

Paste a YouTube coding tutorial into your AI coding agent. Get back a project you actually build, break, and rebuild from memory — not another summary you'll never reopen.

![Tube2Repo demo](assets/demo.svg)

```bash
npx skills add MOSTRE/tube2repo
```

Then, in Claude Code, Codex, Cursor, or any agent that supports Agent Skills:

```text
/tube2repo https://www.youtube.com/watch?v=VIDEO_ID
```

30 seconds later you have a project folder with timestamp-linked steps, starter files, checkpoints your computer can verify, and two challenges summary tools never give you.

## Escape Tutorial Hell: Watch → Build → Break → Rebuild

Watching a tutorial feels like learning. It usually isn't. Tube2Repo forces the four stages that make it stick:

| Stage | What you do | What Tube2Repo gives you |
|-------|-------------|--------------------------|
| **1. Watch** | See exactly the part you need | Step files deep-linked to the video moment (`&t=510s`), no scrubbing |
| **2. Build** | Type the code yourself | Starter stubs with TODOs + a checkpoint per step, verified mechanically by `verify_checkpoint.py` |
| **3. Break** | Break it on purpose, then fix it | Intentional bug challenges: predict the symptom, diagnose, explain why |
| **4. Rebuild** | Rebuild from memory, video closed | A from-memory challenge with hints hidden until you've earned them |

Plus a quiz, Anki flashcards, and an offline progress tracker — because finishing once isn't remembering.

## What you get

```text
my-tutorial-project/
├── README.md              # overview + step index with timestamp links
├── steps/                 # Watch: one file per chapter, goal + actions + checkpoint
│   ├── 01-setup.md
│   └── 02-build-the-feature.md
├── starter/               # Build: stub files with TODOs — you write the code
├── challenges/
│   ├── break-it.md        # Break: intentional bugs, predict → diagnose → fix
│   └── rebuild.md         # Rebuild: from memory, hints in collapsible sections
├── quiz.md                # understanding check, answers hidden
├── flashcards.tsv         # import straight into Anki
├── progress.html          # offline tracker — open in any browser
└── checkpoints.json       # machine-checkable checkpoints
```

See a full sample in [`examples/demo-project/`](examples/demo-project/README.md) — it's generated from [`examples/demo-plan.json`](examples/demo-plan.json), so you can reproduce it exactly:

```bash
python3 scripts/scaffold_project.py examples/demo-plan.json --out /tmp/demo --force
python3 scripts/verify_checkpoint.py examples/demo-project   # fails until you build it — that's the point
```

## How it works

1. **Captions only.** [`scripts/fetch_captions.py`](scripts/fetch_captions.py) uses `yt-dlp` to fetch captions and metadata. The video is never downloaded.
2. **Your agent writes a plan.** The skill in [`SKILL.md`](SKILL.md) turns the timestamped transcript into a plan JSON: steps, concepts, break-it challenges, a rebuild challenge, quiz, flashcards.
3. **A script scaffolds the project.** [`scripts/scaffold_project.py`](scripts/scaffold_project.py) deterministically generates the folder above — same structure every time, no hallucinated file layout.
4. **You build, break, rebuild.** [`scripts/verify_checkpoint.py`](scripts/verify_checkpoint.py) checks your checkpoints by inspecting files. It never executes commands from the video.

No API key, no backend, no account, no telemetry. Everything runs locally with the agent you already use.

### Requirements

- An agent that supports Agent Skills (Claude Code, Codex, Cursor, …), or any agent you can hand `SKILL.md` to
- Python 3.9+ (standard library only)
- [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) on your PATH for captions from a URL (`pipx install yt-dlp` or `brew install yt-dlp`). Already have a `.vtt` / `.srt` file? That works offline:

```bash
python3 scripts/fetch_captions.py path/to/captions.vtt --out ./transcript
```

## How is this different from summary / study-guide tools?

Honest comparison — those tools are good at what they do; it's just a different job:

| | Summary / study-guide tools | Tube2Repo |
|---|---|---|
| Output | Notes, summaries, flashcards to read | A project folder to build in |
| Code | Quoted or described | Starter stubs you complete yourself |
| "Did I get it?" | Quiz score | Checkpoints verified against your actual files |
| Debugging practice | — | Break-it challenges with predicted symptoms |
| Memory test | Re-reading | Rebuild from memory, hints hidden |
| Structure | Varies per run | Deterministic scaffold from a plan JSON |

If you want to *understand* a talk, use a summarizer. If you want to *be able to build the thing* after a tutorial, use Tube2Repo.

## Limitations — read this

- **Captions are imperfect.** Auto-captions mangle code, commands, and package names. Anything caption-derived is marked **“verify this”** — check it against the video timestamp or official docs before running.
- **Commands from a video are never run automatically** — not by the skill, not by the verifier. They're presented for your review.
- **Study notes, not a copy.** Generated projects summarize and restructure in learning words, with timestamp links back to the original. They must not republish the transcript or the creator's material wholesale. Link, credit, and go watch the video.
- **No captions, no output.** If a video has no captions, Tube2Repo stops and tells you instead of guessing.
- **Checkpoints check files, not understanding.** `file_contains` can be gamed by pasting a keyword. The Break and Rebuild stages are where fake progress gets caught.
- Secrets shown in a video are never copied into generated files.

## Contributing

Stack templates, better break-it challenge patterns, and caption-parsing fixes are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Tests:

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
