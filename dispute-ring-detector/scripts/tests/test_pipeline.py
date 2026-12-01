"""End to end: the five scripts on the synthetic fixtures, the committed examples, and degenerate inputs."""
import csv
import filecmp
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import SCRIPTS, SKILL, attempt, export  # noqa: E402

EXAMPLES = os.path.join(SKILL, "examples")
COST = os.path.join(EXAMPLES, "cost.json")


def run(script, *args):
    proc = subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, script)] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    assert "Traceback" not in proc.stderr, proc.stderr
    return proc


def rows(path):
    with open(path, encoding="utf-8") as handle:
        lines = [line for line in handle if not line.startswith("#")]
    return list(csv.DictReader(lines))


class SyntheticPipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        cls.data, cls.work, cls.truth = os.path.join(d, "data"), os.path.join(d, "work"), os.path.join(d, "truth.csv")
        cls.codes = [
            run("make_synthetic.py", "--out", cls.data, "--truth", cls.truth, "--seed", "7").returncode,
            run("build_features.py", "--data", cls.data, "--out", cls.work).returncode,
            run("score.py", "--work", cls.work, "--cost", COST).returncode,
            run("rings.py", "--data", cls.data, "--work", cls.work).returncode,
            run("evaluate.py", "--data", cls.data, "--work", cls.work, "--cost", COST).returncode,
        ]
        with open(os.path.join(cls.work, "report.md"), encoding="utf-8") as handle:
            cls.report = handle.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_step_succeeds(self):
        self.assertEqual(self.codes, [0, 0, 0, 0, 0])

    def test_report_says_synthetic_and_hypotheses(self):
        self.assertIn("SYNTHETIC DATA, NOT A FINDING", self.report.splitlines()[0])
        self.assertIn("HYPOTHESES ONLY", self.report)

    def test_committed_examples_match_the_generator_and_pipeline(self):
        names = sorted(n for n in os.listdir(self.data) if n.endswith(".csv"))
        match, mismatch, errors = filecmp.cmpfiles(self.data, os.path.join(EXAMPLES, "data"), names, shallow=False)
        self.assertEqual((mismatch, errors), ([], []))
        with open(os.path.join(EXAMPLES, "sample-report.md"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), self.report, "regenerate examples/sample-report.md (examples/README.md)")

    def test_old_repeat_buyers_never_reach_hold(self):
        with open(os.path.join(self.work, "weights.json"), encoding="utf-8") as handle:
            hold = json.load(handle)["thresholds"]["hold"]
        self.assertIsNotNone(hold)
        kinds = {r["account_id"]: r["kind"] for r in rows(self.truth)}
        scores = {r["attempt_id"]: float(r["score"]) for r in rows(os.path.join(self.work, "charge_scores.csv"))}
        old = [r for r in rows(os.path.join(self.work, "charge_features.csv"))
               if kinds[r["account_id"]] == "good_repeat" and float(r["paid_history_days"]) >= 60]
        self.assertTrue(old)
        self.assertEqual([r["attempt_id"] for r in old if scores[r["attempt_id"]] >= hold], [])

    def test_unlabelled_late_fraud_is_proposed(self):
        kinds = {r["account_id"]: r["kind"] for r in rows(self.truth)}
        with open(os.path.join(self.work, "evaluation.json"), encoding="utf-8") as handle:
            acts = {a["account"]: a["kind"] for a in json.load(handle)["accounts_to_act"]}
        late = [a for a, k in kinds.items() if k == "ring_late"]
        self.assertTrue(late)
        labels = {r["account_id"]: r["label"] for r in rows(os.path.join(self.work, "current_features.csv"))}
        for a in late:
            self.assertNotEqual(labels[a], "fraud")
            self.assertIn(acts.get(a), ("hold", "step-up"))

    def test_frozen_weights_weekly_rerun(self):
        with open(os.path.join(self.work, "weights.json"), encoding="utf-8") as handle:
            split = json.load(handle)["fitted_on"]["split_at"]
        with tempfile.TemporaryDirectory() as work:
            self.assertEqual(run("build_features.py", "--data", self.data, "--out", work, "--split-at", split).returncode, 0)
            proc = run("score.py", "--work", work, "--cost", COST, "--weights", os.path.join(self.work, "weights.json"))
            self.assertEqual(proc.returncode, 0)
            self.assertNotIn("warning", proc.stderr)
            self.assertTrue(os.path.exists(os.path.join(work, "weights.json")))
            self.assertEqual(run("rings.py", "--data", self.data, "--work", work).returncode, 0)
            self.assertEqual(run("evaluate.py", "--data", self.data, "--work", work, "--cost", COST).returncode, 0)

    def test_retro_run_with_dispute_label(self):
        with tempfile.TemporaryDirectory() as work:
            build = run("build_features.py", "--data", self.data, "--out", work, "--as-of", "2025-09-15T00:00:00Z",
                        "--label", "dispute")
            self.assertEqual(build.returncode, 0)
            with open(os.path.join(work, "meta.json"), encoding="utf-8") as handle:
                meta = json.load(handle)
            self.assertEqual((meta["label_mode"], meta["as_of"]), ("dispute", "2025-09-15T00:00:00Z"))
            self.assertIn(run("score.py", "--work", work, "--cost", COST).returncode, (0, 3))
            self.assertEqual(run("rings.py", "--data", self.data, "--work", work).returncode, 0)
            self.assertIn(run("evaluate.py", "--data", self.data, "--work", work, "--cost", COST).returncode, (0, 3))
            late = [r for r in rows(os.path.join(work, "charge_features.csv")) if r["created_at"] >= "2025-09-15"]
            self.assertEqual(late, [])

    def test_identity_signals_have_no_points(self):
        with open(os.path.join(self.work, "weights.json"), encoding="utf-8") as handle:
            families = [s["family"] for s in json.load(handle)["signals"]]
        self.assertNotIn("identity", families)


class DegenerateInputTest(unittest.TestCase):
    def test_no_labels_exits_3_with_banner(self):
        with tempfile.TemporaryDirectory() as data, tempfile.TemporaryDirectory() as work:
            accounts = [("G%02d" % i, "2025-01-01T00:00:00Z") for i in range(30)]
            attempts = [attempt("x%02d" % i, "G%02d" % i, "2025-01-0%dT00:00:00Z" % (1 + i % 9), card="c%d" % i)
                        for i in range(30)]
            export(data, accounts, attempts)
            self.assertEqual(run("build_features.py", "--data", data, "--out", work).returncode, 0)
            self.assertEqual(run("score.py", "--work", work).returncode, 3)
            self.assertEqual(run("rings.py", "--data", data, "--work", work).returncode, 0)
            self.assertEqual(run("evaluate.py", "--data", data, "--work", work).returncode, 3)
            with open(os.path.join(work, "report.md"), encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("HYPOTHESES ONLY", text)
            self.assertIn("Score not fitted", text)

    def test_missing_column_exits_2(self):
        with tempfile.TemporaryDirectory() as data, tempfile.TemporaryDirectory() as work:
            with open(os.path.join(data, "accounts.csv"), "w") as handle:
                handle.write("account_id,created_at\nA,2025-01-01\n")
            with open(os.path.join(data, "attempts.csv"), "w") as handle:
                handle.write("attempt_id,account_id,created_at,amount\na1,A,2025-01-02,5\n")
            proc = run("build_features.py", "--data", data, "--out", work)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("outcome", proc.stderr)


class HashIdsTest(unittest.TestCase):
    def test_hashes_with_key_and_refuses_without(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "raw.csv"), os.path.join(d, "hashed.csv")
            with open(src, "w") as handle:
                handle.write("account_id,ip_hash,amount\nalice,10.0.0.1,5\nbob,,7\n")
            script = [sys.executable, "-I", "-B", os.path.join(SCRIPTS, "hash_ids.py"), "--in", src, "--out", out,
                      "--columns", "account_id,ip_hash"]
            env = dict(os.environ, DRD_HASH_KEY="")
            self.assertEqual(subprocess.run(script, env=env, stderr=subprocess.PIPE).returncode, 1)
            env["DRD_HASH_KEY"] = "test-key-0123456789abcdef"
            self.assertEqual(subprocess.run(script, env=env, stdout=subprocess.PIPE).returncode, 0)
            hashed = rows(out)
            with open(out) as handle:
                self.assertNotIn("alice", handle.read())
            self.assertEqual(len(hashed[0]["account_id"]), 24)
            self.assertEqual((hashed[1]["ip_hash"], hashed[1]["amount"]), ("", "7"))


if __name__ == "__main__":
    unittest.main()
