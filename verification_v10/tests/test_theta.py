"""Adversarial tests for the rational dual verifier, not just positive examples."""
import sys
import unittest
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))

try:
    from theta import exact_psd, verify_dual
except ImportError:
    exact_psd = verify_dual = None
try:
    from theta import primal_from_contexts
except ImportError:
    primal_from_contexts = None


class ThetaTests(unittest.TestCase):
    def test_repeated_contexts_keep_their_multiplicity(self):
        self.assertTrue(callable(primal_from_contexts))
        result = primal_from_contexts([[1, 0], [0, 1]], [[0, 1], [0, 1]], [1, 1])
        self.assertTrue(result["valid"])
        self.assertEqual(result["weights"], [2, 2])
        self.assertEqual(result["objective"], "2")
        self.assertEqual(result["trace"], "1")

    def test_invalid_state_context_span_does_not_certify_equality(self):
        self.assertTrue(callable(primal_from_contexts))
        result = primal_from_contexts([[1, 0], [0, 1]], [[0]], [1, 1])
        self.assertFalse(result["valid"])

    def test_verifier_is_available(self):
        self.assertTrue(callable(verify_dual), "rational dual checker must exist")

    def test_zero_diagonal_offdiagonal_is_not_psd(self):
        self.assertTrue(callable(exact_psd))
        self.assertFalse(exact_psd([[0, 1], [1, 0]])[0])

    def test_singular_psd_is_accepted(self):
        self.assertTrue(callable(exact_psd))
        self.assertTrue(exact_psd([[1, 1], [1, 1]])[0])

    def test_valid_strict_dual(self):
        self.assertTrue(callable(verify_dual))
        result = verify_dual({"vertices": [1, 2], "edges": [[1, 2]],
                              "weights": [1, 1], "target": 2,
                              "tau": "1", "edge_coefficients": [[1, 2, "1"]]})
        self.assertTrue(result["valid_strict_bound"])
        json.dumps(result)  # Evidence must be portable JSON, including booleans.

    def test_equal_target_cannot_prune(self):
        self.assertTrue(callable(verify_dual))
        result = verify_dual({"vertices": [1, 2], "edges": [[1, 2]],
                              "weights": [1, 1], "target": 1,
                              "tau": "1", "edge_coefficients": [[1, 2, "1"]]})
        self.assertFalse(result["valid_strict_bound"])

    def test_indefinite_slack_cannot_prune(self):
        self.assertTrue(callable(verify_dual))
        result = verify_dual({"vertices": [1, 2], "edges": [[1, 2]],
                              "weights": [1, 1], "target": 2,
                              "tau": "1", "edge_coefficients": [[1, 2, "0"]]})
        self.assertFalse(result["valid_strict_bound"])

    def test_coefficients_on_nonedges_are_rejected(self):
        self.assertTrue(callable(verify_dual))
        with self.assertRaises(ValueError):
            verify_dual({"vertices": [1, 2], "edges": [], "weights": [1, 1],
                         "target": 2, "tau": "1", "edge_coefficients": [[1, 2, "1"]]})

    def test_float_inputs_are_rejected(self):
        self.assertTrue(callable(verify_dual))
        with self.assertRaises(ValueError):
            verify_dual({"vertices": [1], "edges": [], "weights": [1],
                         "target": 2, "tau": 1.0, "edge_coefficients": []})


if __name__ == "__main__":
    unittest.main()
