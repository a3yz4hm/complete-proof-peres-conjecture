import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import global_ghz


class FollowupTests(unittest.TestCase):
    def test_unverified_solver_proposal_never_rejects(self):
        unresolved = {"classification": "unresolved"}
        with patch("global_ghz.ghz.classify_family", return_value=unresolved.copy()), \
             patch("global_ghz.affine_certificate.certify", return_value={"forged": True}), \
             patch("global_ghz.affine_certificate.verify_certificate", return_value=False):
            result = global_ghz.classify_with_certificate(nx.empty_graph(10), [])
        self.assertEqual(result["classification"], "unresolved")
        self.assertNotIn("psd_dual_certificate", result)

    def test_verified_separator_is_stored(self):
        unresolved = {"classification": "unresolved"}
        certificate = {"exact": True}
        with patch("global_ghz.ghz.classify_family", return_value=unresolved.copy()), \
             patch("global_ghz.affine_certificate.certify", return_value=certificate), \
             patch("global_ghz.affine_certificate.verify_certificate", return_value=True):
            result = global_ghz.classify_with_certificate(nx.empty_graph(10), [])
        self.assertEqual(result["classification"], "affine_psd_dual")
        self.assertEqual(result["psd_dual_certificate"], certificate)


if __name__ == "__main__":
    unittest.main()
