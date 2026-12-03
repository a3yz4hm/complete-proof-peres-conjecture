"""Adversarial exact checking of solver-proposed PSD separation matrices."""
import importlib.util
from pathlib import Path
import unittest

import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "code/affine_certificate.py"
PAIRS = [(i,j) for i in range(11) for j in range(i,11)]


def record(constant, variations):
    return {"constant_upper_triangle": [str(constant[i,j]) for i,j in PAIRS],
            "variation_upper_triangles": [[str(B[i,j]) for i,j in PAIRS] for B in variations]}


def certificate(Z, value, variations):
    return {"certificate_type": "psd_trace_separator", "Z": [[str(Z[i,j]) for j in range(11)] for i in range(11)],
            "trace_constant": str(value), "trace_variations": list(map(str,variations))}


class AffineCertificateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = None
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location("affine_certificate", MODULE)
            cls.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.module)

    def require_module(self):
        self.assertIsNotNone(self.module, "PSD dual certificate checker is not implemented")
        return self.module

    def test_rejects_indefinite_separator_even_with_negative_trace(self):
        module = self.require_module()
        S = sp.eye(11)
        Z = sp.diag(-2,1,*([0]*9))
        self.assertFalse(module.verify_certificate(record(S,[]),certificate(Z,-1,[])))

    def test_rejects_parameter_dependent_trace(self):
        module = self.require_module()
        S = -sp.eye(11)
        Z = sp.eye(11)
        self.assertFalse(module.verify_certificate(record(S,[sp.eye(11)]),certificate(Z,-11,[11])))

    def test_exact_check_rejects_forged_reported_trace(self):
        module = self.require_module()
        S, Z = -sp.eye(11),sp.eye(11)
        self.assertTrue(module.verify_certificate(record(S,[]),certificate(Z,-11,[])))
        self.assertFalse(module.verify_certificate(record(S,[]),certificate(Z,-12,[])))

    def test_general_separator_when_rank_one_separator_impossible(self):
        module = self.require_module()
        # x1^2=x2^2 and 2*x1*x2=0 force both coordinates to zero; hence
        # no parameter-independent negative quadratic vector exists, but a
        # rank-two PSD separator does exist on the first two coordinates.
        S = sp.diag(-1,-1,*([1]*9))
        B1 = sp.diag(1,-1,*([0]*9))
        B2 = sp.zeros(11); B2[0,1]=B2[1,0]=1
        data = record(S,[B1,B2])
        result = module.certify(data)
        self.assertIsNotNone(result)
        self.assertTrue(module.verify_certificate(data,result))

    def test_feasible_family_gets_no_false_separator(self):
        module = self.require_module()
        self.assertIsNone(module.certify(record(sp.eye(11),[sp.diag(1,-1,*([0]*9))])))


if __name__ == "__main__":
    unittest.main()
