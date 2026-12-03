import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RunnerTests(unittest.TestCase):
    def get_runner(self):
        path = ROOT / "verify.py"
        self.assertTrue(path.is_file(), "publication package needs a single runnable entry point")
        spec = importlib.util.spec_from_file_location("verification_runner", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_failed_calculation_is_nonzero_even_without_strict(self):
        runner = self.get_runner()
        self.assertEqual(runner.exit_code([{"status": "fail"}], [], False), 1)

    def test_unverified_claim_blocks_strict_release(self):
        runner = self.get_runner()
        self.assertEqual(runner.exit_code([{"status": "pass"}], [{"status": "unverified"}], True), 2)

    def test_issue_blocks_strict_release(self):
        runner = self.get_runner()
        self.assertEqual(runner.exit_code([{"status": "pass"}], [{"status": "issue"}], True), 2)


if __name__ == "__main__":
    unittest.main()
