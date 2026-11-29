# OpenClaw Work Receipts

**Switch AI assistants without restarting the work.** Start in OpenClaw, hand one Markdown receipt to Codex or Claude, and keep the evidence and decision together. No transcript syncing. Obsidian is optional.

![Actual HQ renders before and after restarting the interrupted demo](docs/handoff.gif)

**Try the failure, not just the happy path:** kill the worker after its evidence is saved, restart without the source fixture, and get one verified result. Then use the same receipt format to move your own work between assistants.

[See an actual OpenClaw → Codex handoff](docs/VERIFICATION.md#a-new-project-not-the-bundled-demo) · [Copy the receipt template](skills/work-receipts/references/receipt.md)

## See an interrupted job finish

Requires Python 3.9+ with SQLite on macOS, Linux or WSL. No Gateway, model account, API key or network is needed for the replay.

```sh
receipts_dir="$(mktemp -d)"
python3 demo.py --dir "$receipts_dir"
```

Open the printed `hq.html`. The job answers a real design question: should a single-Mac, single-worker queue switch to SQLite WAL? The first worker commits excerpts from two official sources and is then killed with SIGKILL. A fresh worker loads those excerpts, runs a two-connection SQLite experiment, and records the decision. The runner replays the same job ID and verifies there is still one completed result and the evidence is unchanged.

To control when the job resumes, run these commands one at a time. Open the printed HQ after each command. The second invocation uses the same folder, not a fresh one.

```sh
receipts_dir="$(mktemp -d)"
python3 demo.py --dir "$receipts_dir" --stop-after-checkpoint
python3 demo.py --dir "$receipts_dir"
```

The first run leaves a saved checkpoint with no decision. The second prints `PASS` only if the evidence is unchanged and replay leaves one completed result.

## Hand the same job to a fresh AI session

After the replay, open a **new** Codex or Claude session and give it only `checkpoint.md` and `observations.json`. The latter contains measured results, not the recommendation. For example:

> Continue this job from the checkpoint and tester's observations. Write the decision, cite both sources, and separate what was actually measured from what the sources say. Do not reopen the old conversation or claim you ran the experiment.

Compare with the runner's `receipt.md`. This is a portable, **manual** handoff; the demo does not launch your desktop apps.

## Use receipts for your own OpenClaw work

From this checkout, copy the complete skill folder to the workspace configured for your OpenClaw agent. Replace the path below if the agent uses a different workspace. If a copy is already installed, compare it before replacing it.

```sh
receipts_workspace="$HOME/.openclaw/workspace"
mkdir -p "$receipts_workspace/skills"
cp -R skills/work-receipts "$receipts_workspace/skills/"
```

1. Start a new OpenClaw session with access to your project folder. Say: **“Use Work Receipts. In my project, check whether two proposed approaches meet these requirements. Save the sources and pause before the final check.”** Add your actual goal and the project path.
2. Open the same project in a fresh Codex or Claude session. Say: **“Continue from `receipt.md`; follow its next action and record what actually passed.”** Use the exact path OpenClaw returned if it differs. Start with the receipt, not the chat.
3. Read the result in that same receipt. If your vault can access the result, link it in Obsidian; the receipt is still the project's record.

The skill works with a plain project and Markdown. The SQLite runner above is a separate demo, not a required backend for the skill.

## Check the package

```sh
python3 -m unittest discover -v
```

Tests exercise a real worker kill, restart with the source fixture removed, and duplicate submission. GitHub Actions is configured for Linux and macOS with Python 3.11 and 3.13.

## Scope

The bundled evidence is a small captured excerpt, not a live documentation sync. The resume is controlled by the demo runner (or a second manual invocation), not a background monitor. There is no arbitrary-workflow scheduling, desktop session sync, reboot recovery or exactly-once guarantee for external services. The test uses single-host SQLite with two local connections; it is not a throughput benchmark or a recommendation for all deployments.

[Sources](docs/SOURCES.md) · [Verification and model handoff results](docs/VERIFICATION.md)
