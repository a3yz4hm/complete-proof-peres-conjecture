import sys
import unittest
from pathlib import Path
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import lbpc


class LBPCTests(unittest.TestCase):
    def test_complex_hermitian_inner_product(self):
        w = (-1 + sp.I * sp.sqrt(3)) / 2
        matrix = sp.Matrix([[1, 1], [w, w], [w**2, w**2]])
        gram = lbpc.exact_gram(matrix)
        self.assertEqual(gram[0, 1], 3)
        self.assertEqual(sp.expand((matrix.T * matrix)[0, 1]), 0)

    def test_duplicate_figure_incidence_rejected(self):
        with self.assertRaises(ValueError):
            lbpc.incidence_relabeling([["B", "C"], ["B", "C"]])

    def test_full_audit(self):
        result = lbpc.run()
        self.assertTrue(all(c["status"] == "pass" for c in result["checks"]))
        self.assertEqual(result["certificates"]["source_to_figure"]["12"], "B")
        self.assertEqual(result["certificates"]["cnd_residual_labels"], list("123456789A"))


if __name__ == "__main__":
    unittest.main()
