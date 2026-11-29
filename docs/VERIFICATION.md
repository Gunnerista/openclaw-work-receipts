# Verification on macOS arm64

The source excerpts were checked against the two official SQLite pages. The runner used SQLite 3.54.0. A writer used `BEGIN EXCLUSIVE` and updated a row without committing. A second connection called `SELECT` with a zero-second busy timeout. In DELETE mode the **reader** got `database is locked`; in WAL mode the reader saw the last committed row. The writer rolled back in both cases. This would justify trialing WAL if local reader/writer contention becomes a real problem, not changing the queue by default.

## Interruption and clean replay

- A new worker committed both source excerpts, then terminated with SIGKILL. The database held the checkpoint but no result.
- In a fresh archive extraction, the source fixture was moved away after the checkpoint. A separate invocation still completed from the stored evidence. Its receipt matched the regular replay byte for byte.
- Duplicate submission left one database row with one completed result and unchanged evidence.
- The resulting HQ HTML included the interruption and resume states, with working relative references to the generated Markdown receipt.

## Fresh model sessions

Claude Code (Sonnet through a tool-disabled subscription bridge) and the Mac-local Codex CLI each received just the public checkpoint and the tester's observations; neither was given the old conversation or the runner's recommendation. Both cited the two official pages and correctly reported the reader behavior after the observation record was clarified.

The first Codex decision called the DELETE operation a blocked *write*. The original tester payload had the ambiguous labels `blocked` and `committed` with no actor. The revised payload names the reader, states the transaction order and specifies that both writes were rolled back. A new session on each route repeated the comparison with that revised evidence. Direct CLI calls in the managed environment timed out; the successful runs used the subscription bridge and the Mac-local execution route.

## A new project, not the bundled demo

An isolated OpenClaw session used the skill from a clean project folder and paused before executing a new task: decide between default CSV and JSON Lines for nullable multiline records. Only its Markdown receipt was copied to the receiving project. A fresh Mac-local Codex CLI session ran the in-memory test and finished the decision without the original conversation. The shell initially rejected the here-document in its read-only sandbox; Codex piped the same Python source instead and recorded both exit statuses. An independent local rerun matched the results, and Claude Code produced a second final decision from the receipt and tester output. Both found that default CSV conflated null with an empty string while JSON Lines returned both input records exactly.

The before/after README preview uses actual WebKit renders. The Linux/macOS CI configuration is included; it has not yet run on GitHub. These checks do not verify desktop app automation, a third-party install, reboot recovery or production load.
