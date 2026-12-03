"""Replay coverage, duplicate detection, and source reconstruction integrity."""
import copy
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "code/replay_global_ghz.py"


class ReplayGlobalGHZTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = None
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location("replay_global_ghz", MODULE)
            cls.replay = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.replay)

    def require_module(self):
        self.assertIsNotNone(self.replay, "independent retained-family replay not implemented")
        return self.replay

    def fixture(self):
        replay = self.require_module()
        ghz = replay.ghz
        item = ghz.load_data()["templates"][0]
        family = [[i+1 for i in c] for c in ghz.contexts(item)]
        decision = ghz.classify_family(ghz.graph(item), ghz.contexts(item))
        decision["graph6"] = item["graph6"]
        return {"graph6": item["graph6"], "families": [family]}, decision

    def execute(self, candidates, decisions, require_five=False):
        replay = self.require_module()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate_path = root / "candidates.jsonl"
            decision_path = root / "decisions.jsonl.gz"
            candidate_path.write_text("".join(json.dumps(c)+"\n" for c in candidates))
            with gzip.open(decision_path,"wt") as stream:
                for d in decisions:
                    stream.write(json.dumps(d)+"\n")
            return replay.run(candidate_path,decision_path,require_five=require_five)

    def test_five_positive_pairs_required_for_complete_replay(self):
        replay = self.require_module()
        ghz = replay.ghz
        candidates, decisions = [], []
        for item in ghz.load_data()["templates"]:
            family = ghz.contexts(item)
            candidates.append({"graph6": item["graph6"], "families": [[[v+1 for v in c] for c in family]]})
            decision = ghz.classify_family(ghz.graph(item),family)
            decision["graph6"] = item["graph6"]
            decisions.append(decision)
        self.assertTrue(self.execute(candidates,decisions,require_five=True)["complete"])
        self.assertFalse(self.execute(candidates[:-1],decisions[:-1],require_five=True)["complete"])

    def test_valid_fixture_reconstructs_and_passes(self):
        candidate, decision = self.fixture()
        result = self.execute([candidate],[decision])
        self.assertTrue(result["complete"])
        self.assertEqual(result["summary"]["verified_decisions"],1)

    def test_missing_and_duplicate_decisions_fail_coverage(self):
        candidate, decision = self.fixture()
        self.assertFalse(self.execute([candidate],[])["complete"])
        self.assertFalse(self.execute([candidate],[decision,decision])["complete"])

    def test_tampered_gram_is_rejected(self):
        candidate, decision = self.fixture()
        decision["constant_upper_triangle"][0] = "999"
        self.assertFalse(self.execute([candidate],[decision])["complete"])

    def test_certificate_cannot_validate_only_a_forged_archive_matrix(self):
        candidate, decision = self.fixture()
        decision["classification"] = "affine_psd_dual"
        pairs = [(i,j) for i in range(11) for j in range(i,11)]
        decision["constant_upper_triangle"] = ["-1" if i==j else "0" for i,j in pairs]
        decision["variation_upper_triangles"] = []
        decision["psd_dual_certificate"] = {
            "certificate_type": "psd_trace_separator",
            "Z": [[str(int(i==j)) for j in range(11)] for i in range(11)],
            "trace_constant": "-11", "trace_variations": [],
        }
        self.assertFalse(self.execute([candidate],[decision])["complete"])


if __name__ == "__main__":
    unittest.main()
