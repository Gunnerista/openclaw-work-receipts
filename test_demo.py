import json
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent


def run_demo(repo, run_dir, *flags):
    return subprocess.run(
        [sys.executable, str(repo / "demo.py"), "--dir", str(run_dir), *flags],
        text=True, capture_output=True, check=True, timeout=20,
    ).stdout


def rows(run_dir):
    with closing(sqlite3.connect(run_dir / "work-receipts.sqlite3")) as db:
        return db.execute("SELECT id, evidence, outcome FROM jobs").fetchall()


class DemoTests(unittest.TestCase):
    def test_kill_resume_without_fixture_then_deduplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "fresh repo"
            shutil.copytree(ROOT / "docs", repo / "docs")
            shutil.copy(ROOT / "demo.py", repo / "demo.py")
            job = root / "paused job"

            self.assertIn("PAUSED:", run_demo(repo, job, "--stop-after-checkpoint"))
            (job_id, evidence, result), = rows(job)
            self.assertIsNone(result)
            self.assertEqual(len(json.loads(evidence)), 2)
            self.assertIn("Ready to resume", (job / "hq.html").read_text(encoding="utf-8"))
            (repo / "docs" / "sqlite-evidence.json").unlink()

            self.assertIn("Resumed from saved sources", run_demo(repo, job))
            (finished_id, finished_evidence, outcome), = rows(job)
            self.assertEqual((finished_id, finished_evidence), (job_id, evidence))
            self.assertEqual(json.loads(outcome)["observations"], {"DELETE": "blocked", "WAL": "committed"})
            review = json.loads((job / "observations.json").read_text(encoding="utf-8"))
            self.assertIn("SELECT", review["reader_results"]["DELETE"])
            self.assertIn("previous committed", review["reader_results"]["WAL"])
            self.assertIn("ROLLBACK", review["writer_finished_by"])

            page = (job / "hq.html").read_text(encoding="utf-8")
            receipt = (job / "receipt.md").read_bytes()
            self.assertIn("Completed after restart", page)
            self.assertIn('href="receipt.md"', page)
            self.assertIn(b"**Decision:**", receipt)
            self.assertNotIn(b"**Decision:**", (job / "checkpoint.md").read_bytes())

            self.assertIn("Already completed", run_demo(repo, job))
            self.assertEqual(rows(job), [(finished_id, finished_evidence, outcome)])
            self.assertEqual((job / "receipt.md").read_bytes(), receipt)

    def test_one_command_works_and_publishes_same_receipt_as_manual_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            one_shot, manual = root / "one shot", root / "manual"
            self.assertIn("PASS:", run_demo(ROOT, one_shot))
            run_demo(ROOT, manual, "--stop-after-checkpoint")
            run_demo(ROOT, manual)
            self.assertEqual((one_shot / "receipt.md").read_bytes(), (manual / "receipt.md").read_bytes())
