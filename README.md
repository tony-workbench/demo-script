# Demo Script

README to a timed shot list, with source lines, rehearsal prompts and CSV export.

[![Verify](https://github.com/tony-workbench/demo-script/actions/workflows/checks.yml/badge.svg)](https://github.com/tony-workbench/demo-script/actions/workflows/checks.yml)

![Demo Script workspace](preview.png)

## Run locally

On macOS with Python 3.13 or uv, run `./start.command`. Or use the following commands in this folder.

Model use is optional and requires a separate confirmation. The only key source is GEMINI_API_KEY in ~/.hermes/.env. The model is gemini-3.8-flash. Local mode and CI need no key. Only send material you may share with the provider.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open http://127.0.0.1:8311/ and use the example. This is a single-operator local app. Do not expose the server publicly. The local browser is trusted. Drafts use browser storage; attachments are excluded. Deleting a draft does not erase ledger entries or downloaded files.

## Walkthrough

1. Paste Markdown, or open a README from disk. Choose 120–180 seconds and your speaking rate.
2. Build the draft. Click a line chip to check the original. Use **Edit shot order & timing** to set one line per shot, e.g. `3|20|Open the calendar`. The middle column is a minimum. Extra time is distributed as screen time.
3. Review the order and use the fullscreen prompter, CSV, JSON or Print / PDF. Changing the inputs invalidates the displayed result.

Spoken text is taken from eligible source lines after Markdown cleanup. Local heuristics skip common roadmap sections, code and negations. A selected sentence is not proof that software works. Directions are suggestions and need a human pass. Timing budgets include holds and are not measured video lengths. English and Chinese heuristics can reject good content and miss contextual negatives.

## Reproduce the checks

With the app stopped, run `python benchmark.py` and `python smoke.py` from this folder. Python assertions must be enabled. The smoke test boots a fresh HTTP process and checks the prefilled workflow. The numbers below are a recorded local run, not universal quality guarantees.

60 generated README variations at two targets, with 300 recorded speech durations from macOS say (Samantha, 130 WPM). The test checks timing and provenance, not human performance. A separate live-document check is in readme-audit.json. Rows contain repository, SHA-256 of the README bytes, and selected line numbers at 120 and 180 seconds. 59/60 produced a candidate at each length; vuejs/core had no eligible lines. No human recording study has been completed.

```json
{
  "measured_voice_clips": 300,
  "tasks": 120,
  "overflow": 0,
  "roadmap_leaks": 0,
  "documents": 60
}
```

## Reviewing changes

Changing the README clears the previous shot plan. Nested headings under planned features are excluded until the next peer or higher heading. HTML comments and block quotes are ignored. Check source lines before recording.

Saved drafts are shared between windows of the same browser profile. Confirm before replacing a named draft. Run the regression checks with python -m unittest -v test_review.
