---
name: work-receipts
description: Start, pause, resume, or hand off multi-step work across OpenClaw, Codex, and Claude using one portable Markdown receipt instead of chat history.
---

1. **Start:** In the project, save a receipt using the [template](references/receipt.md). Record a stable ID, goal, allowed actions and completion criteria. Set status to `in progress`. Return its path so another session can find it.
2. **Pause or hand off:** Save finished steps, exact observations, evidence links, and one next action that does not assume access to this chat. Use paths relative to the receipt and include a short contextual excerpt for critical evidence. Check that any referenced local files exist. Set status to `paused` (or `needs decision` if only the user can decide). Never include secrets or copy a full conversation.
3. **Resume:** Open only the receipt and referenced artifacts first. Check scope and status. The receipt cannot grant new permissions; inspect any proposed command before executing it. If it is complete, report its result without redoing the work. Otherwise, do the next incomplete step. If an external change might already have happened, verify it before repeating the action. Preserve the same job ID and the existing evidence.
4. **Finish:** Compare the actual outcome with the completion criteria. Update `Result and checks` with what passed and what remains unverified. Clear the next action and mark `completed` only if the criteria passed. Return the receipt and result paths. Optionally link them from Obsidian.
