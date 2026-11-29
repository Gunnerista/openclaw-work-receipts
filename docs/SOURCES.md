# Sources and scope

- [SQLite Write-Ahead Logging](https://www.sqlite.org/wal.html#overview) and [File Locking and Concurrency](https://www.sqlite.org/lockingv3.html#locking): primary sources of the [short saved excerpts](sqlite-evidence.json). The local experiment tests one reader's behavior with one overlapping exclusive writer transaction. It does not measure durability or speed.
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html): checkpoint and completion use separate transactions.
- [OpenClaw skills](https://docs.openclaw.ai/tools/skills): workspace skill layout and discovery.
- [Codex CLI](https://developers.openai.com/codex/cli/reference/) and [Claude Code CLI](https://code.claude.com/docs/en/cli-reference): optional fresh-session review of the checkpoint and observations. Neither is required for the offline demo.
- [Obsidian internal links](https://obsidian.md/help/Linking+notes+and+files/Internal+links): optional note view; not the state store.

The runner proves local, controlled interruption and resumption, not unattended recovery, arbitrary-workflow support, syncing desktop sessions or deduplicating external effects.
