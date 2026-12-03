"""Adversarial checks for the exact GHZ certificate verifier."""
import importlib.util
from pathlib import Path
import unittest

import sympy as sp

MODULE = Path(__file__).resolve().parents[1] / "code" / "ghz.py"


class ExactGHZTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ghz = None
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location("ghz", MODULE)
            cls.ghz = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.ghz)

    def require_module(self):
        self.assertIsNotNone(self.ghz, "exact GHZ verifier is not implemented")
        return self.ghz

    def test_negative_witness_must_be_parameter_independent(self):
        ghz = self.require_module()
        t = sp.Symbol("t")
        self.assertFalse(ghz.verify_negative_witness(sp.diag(t, 1), [1, 0]))
        self.assertTrue(ghz.verify_negative_witness(sp.diag(t, -sp.Rational(1, 3)), [0, 1]))

    def test_positive_diagonal_does_not_imply_psd(self):
        ghz = self.require_module()
        witness = ghz.negative_witness(sp.Matrix([[1, 2], [2, 1]]))
        self.assertIsNotNone(witness)
        self.assertTrue(ghz.verify_negative_witness(sp.Matrix([[1, 2], [2, 1]]), witness))

    def test_zero_pivot_with_nonzero_row_is_not_psd(self):
        ghz = self.require_module()
        matrix = sp.Matrix([[0, 1], [1, 100]])
        witness = ghz.negative_witness(matrix)
        self.assertIsNotNone(witness)
        self.assertTrue(ghz.verify_negative_witness(matrix, witness))

    def test_corrupt_factorization_is_rejected(self):
        ghz = self.require_module()
        data = ghz.load_data()["templates"][0]
        self.assertTrue(ghz.factor_checks(data)["all_valid"])
        import copy
        altered = copy.deepcopy(data)
        altered["A"][0][0] += 1
        self.assertFalse(ghz.factor_checks(altered)["all_valid"])

    def test_collinear_event_detection(self):
        ghz = self.require_module()
        self.assertFalse(ghz.events_injective(sp.ones(2)))
        self.assertTrue(ghz.events_injective(sp.eye(2)))

    def test_classify_family_returns_checkable_psd_certificate(self):
        ghz = self.require_module()
        self.assertTrue(hasattr(ghz, "classify_family"), "global-audit classifier API missing")
        d = ghz.load_data()["templates"][0]
        result = ghz.classify_family(ghz.graph(d), ghz.contexts(d))
        self.assertEqual(result["classification"], "unique_psd")
        self.assertEqual(result["rank"], 4)
        self.assertTrue(result["positive_injective"])

    def test_classify_family_does_not_call_unresolved_parameters_feasible(self):
        ghz = self.require_module()
        self.assertTrue(hasattr(ghz, "classify_family"), "global-audit classifier API missing")
        import networkx as nx
        result = ghz.classify_family(nx.empty_graph(10), [])
        self.assertEqual(result["classification"], "unresolved")

    def test_small_minimal_family_enumeration_is_not_vacuous(self):
        ghz = self.require_module()
        import networkx as nx
        # Every edge must have exactly one selected endpoint in an odd cycle.
        G = nx.cycle_graph(5)
        _, _, families = ghz.minimal_families(G)
        self.assertEqual(len(families), 1)
        self.assertEqual(len(families[0]), 5)
        # The even cycle has a stable transversal, so no family works.
        self.assertEqual(ghz.minimal_families(nx.cycle_graph(4))[2], [])


if __name__ == "__main__":
    unittest.main()
