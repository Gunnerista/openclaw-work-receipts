"""Run a documented SQLite decision through a deliberately interrupted job."""
import argparse
import json
import os
import signal
import sqlite3
import subprocess
import sys
from contextlib import closing
from html import escape
from pathlib import Path

JOB = "sqlite-journal-decision-v1"
GOAL = "Should a single-Mac, single-worker job queue switch to WAL?"
SOURCE = Path(__file__).resolve().parent / "docs" / "sqlite-evidence.json"


def probe(folder, mode):
    path = folder / f"probe-{mode.lower()}.sqlite3"
    with closing(sqlite3.connect(path, timeout=0)) as writer, closing(
        sqlite3.connect(path, timeout=0)
    ) as reader:
        actual_mode = writer.execute(f"PRAGMA journal_mode={mode}").fetchone()[0]
        if actual_mode != mode.lower():
            raise RuntimeError(f"Expected {mode}, got {actual_mode}")
        with writer:
            writer.execute("CREATE TABLE IF NOT EXISTS snapshot (value TEXT)")
            writer.execute("DELETE FROM snapshot")
            writer.execute("INSERT INTO snapshot VALUES ('committed')")
        writer.execute("BEGIN EXCLUSIVE")
        writer.execute("UPDATE snapshot SET value='uncommitted'")
        try:
            observed = reader.execute("SELECT value FROM snapshot").fetchone()[0]
        except sqlite3.OperationalError as exc:
            if str(exc) != "database is locked":
                raise
            observed = "blocked"
        finally:
            writer.rollback()
        return observed


def worker(db, folder, stage):
    row = db.execute("SELECT evidence, outcome FROM jobs WHERE id=?", (JOB,)).fetchone()
    if stage == "checkpoint":
        if row is not None:
            raise RuntimeError("Checkpoint already exists; resume it instead.")
        evidence = SOURCE.read_text(encoding="utf-8")
        with db:
            db.execute("INSERT INTO jobs VALUES (?, ?, NULL)", (JOB, evidence))
        print("Checkpoint committed: two official SQLite sources.", flush=True)
        # Only the isolated demo worker is killed, immediately after its commit.
        os.kill(os.getpid(), signal.SIGKILL)
    if row is None:
        raise RuntimeError("No committed checkpoint to resume.")
    evidence, outcome = row
    if outcome is not None:
        print("Already completed; duplicate ignored.")
        return

    sources = json.loads(evidence)
    rollback = probe(folder, "DELETE")
    wal = probe(folder, "WAL")
    if (rollback, wal) != ("blocked", "committed"):
        raise RuntimeError(f"Unexpected reader behavior: DELETE={rollback}, WAL={wal}")
    decision = (
        "Keep the existing rollback journal for this single-worker queue. "
        "Trial WAL on local disk if readers repeatedly block behind writers. "
        "Do not use WAL for a database shared over a network filesystem."
    )
    outcome = json.dumps({
        "sources": sources,
        "observations": {"DELETE": rollback, "WAL": wal},
        "decision": decision,
        "sqlite_version": sqlite3.sqlite_version,
    })
    with db:
        changed = db.execute(
            "UPDATE jobs SET outcome=? WHERE id=? AND outcome IS NULL", (outcome, JOB)
        ).rowcount
    print("Resumed from saved sources; decision committed." if changed else "Already completed.")


def write_artifacts(folder, evidence, outcome):
    sources = json.loads(evidence)
    citation_md = "\n".join(
        f"{index}. [{source['title']}]({source['url']})\n"
        + "\n".join(f"   > {quote}" for quote in source["excerpts"])
        for index, source in enumerate(sources, 1)
    )
    receipt = f"# SQLite journal decision\n\n**Job:** `{JOB}`\n\n**Goal:** {GOAL}\n\n"
    receipt += "## Checkpoint\n\nOfficial source excerpts saved before the worker was stopped.\n\n"
    receipt += citation_md + "\n\n"
    checkpoint = receipt + (
        "## Next action\n\nRun the two-connection test (DELETE and WAL); "
        "then make a recommendation grounded in the excerpts and observed results.\n"
    )
    (folder / "checkpoint.md").write_text(checkpoint, encoding="utf-8")
    if outcome is None:
        receipt = checkpoint
        status = "Ready to resume"
        summary = "Two official sources saved. No decision has been written."
        detail = '<li><strong>Next:</strong> Compare DELETE and WAL in two connections.</li>'
    else:
        result = json.loads(outcome)
        observations = result["observations"]
        experiment = (
            f"SQLite {result['sqlite_version']}, two connections, while a writer held an "
            f"exclusive transaction: DELETE reader {observations['DELETE']}; "
            f"WAL reader returned the last {observations['WAL']} value."
        )
        receipt += f"## Resumed result\n\n{experiment}\n\n**Decision:** {result['decision']}\n"
        status = "Completed after restart"
        summary = result["decision"]
        detail = f"<li><strong>Resumed:</strong> {escape(experiment)}</li>"
        detail += "<li><strong>Replay:</strong> Same job ID; one completed record.</li>"
        observations_json = {
            "sqlite_version": result["sqlite_version"],
            "setup": (
                "One writer used BEGIN EXCLUSIVE and updated a row without committing. "
                "While that transaction was open, another connection attempted SELECT with timeout=0."
            ),
            "reader_results": {
                "DELETE": "SELECT failed with database is locked.",
                "WAL": "SELECT returned the previous committed row, not the uncommitted update.",
            },
            "writer_finished_by": "ROLLBACK in both modes; no write was committed during the test.",
        }
        (folder / "observations.json").write_text(
            json.dumps(observations_json, indent=2) + "\n", encoding="utf-8"
        )
    (folder / "receipt.md").write_text(receipt, encoding="utf-8")
    citations_html = "".join(
        f'<li><a href="{escape(source["url"], quote=True)}">{escape(source["title"])}</a></li>'
        for source in sources
    )
    (folder / "hq.html").write_text(
        f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Work Receipts HQ — SQLite journal decision</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#10151d;color:#f1f5fa;font:1rem/1.6 system-ui,sans-serif}}
main{{width:min(100% - 2rem,46rem);margin:clamp(2rem,9vw,7rem) auto}}
h1{{font-size:clamp(2rem,6vw,3.4rem);line-height:1.05;margin:.65rem 0 1rem;letter-spacing:-.045em}}
h2{{font-size:1rem;margin:0 0 .5rem}}section{{background:#18212e;border:1px solid #324258;
border-radius:1rem;padding:clamp(1rem,4vw,2rem);margin:1rem 0}}
li+li{{margin-top:.45rem}}ol,ul{{padding-left:1.3rem}}a{{color:#b5eefa}}
a:focus-visible{{outline:2px solid #fff;outline-offset:3px}}
.status{{display:inline-block;color:#97ebce;font-size:.86rem;font-weight:700}}
p{{margin:.45rem 0 1rem}}.muted{{color:#b9c6d4}}
</style></head>
<body><main aria-label="Work Receipts HQ">
<header><span class="status">{status}</span><h1>SQLite journal decision</h1>
<p class="muted">{escape(GOAL)}</p></header>
<section><h2>Outcome</h2><p>{escape(summary)}</p><h2>Execution</h2><ol>
<li><strong>Saved:</strong> Two official sources committed to SQLite.</li>
<li><strong>Interrupted:</strong> The first worker was killed after its checkpoint.</li>
{detail}</ol></section>
<section><h2>Sources and receipt</h2><ul>{citations_html}</ul><a href="receipt.md">Read the Markdown receipt</a></section>
</main></body></html>""",
        encoding="utf-8",
    )


def run_demo(db, folder, stop):
    command = [sys.executable, str(Path(__file__).resolve()), "--dir", str(folder), "--worker"]
    row = db.execute("SELECT evidence, outcome FROM jobs WHERE id=?", (JOB,)).fetchone()
    if stop and row is not None:
        raise RuntimeError("Use a fresh directory for the stop-after-checkpoint demo.")
    if row is None:
        interrupted = subprocess.run(command + ["checkpoint"], check=False)
        row = db.execute("SELECT evidence, outcome FROM jobs WHERE id=?", (JOB,)).fetchone()
        if interrupted.returncode != -signal.SIGKILL or row is None or row[1] is not None:
            raise RuntimeError("Expected a committed checkpoint and no result after SIGKILL.")
    evidence, outcome = row
    if stop:
        write_artifacts(folder, evidence, outcome)
        print(f"PAUSED: open {folder / 'hq.html'}; rerun without --stop-after-checkpoint to resume.")
        return
    subprocess.run(command + ["resume"], check=True)
    before = db.execute("SELECT * FROM jobs").fetchall()
    subprocess.run(command + ["resume"], check=True)
    after = db.execute("SELECT * FROM jobs").fetchall()
    if before != after or len(after) != 1 or after[0][1] != evidence or after[0][2] is None:
        raise RuntimeError("Expected exactly one unchanged result after duplicate submission.")
    write_artifacts(folder, evidence, after[0][2])
    print(f"PASS: saved evidence unchanged; one result after replay. Open {folder / 'hq.html'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--stop-after-checkpoint", action="store_true")
    parser.add_argument("--worker", choices=("checkpoint", "resume"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("The interruption demo uses SIGKILL; run it on macOS, Linux or WSL.")
    folder = args.dir.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "work-receipts.sqlite3")) as db:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS jobs "
                "(id TEXT PRIMARY KEY, evidence TEXT NOT NULL, outcome TEXT)"
            )
        if args.worker:
            worker(db, folder, args.worker)
        else:
            run_demo(db, folder, args.stop_after_checkpoint)


if __name__ == "__main__":
    main()
