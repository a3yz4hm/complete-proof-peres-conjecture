"""Compare compiled global combinatorics with exhaustive subset enumeration."""
import itertools
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]


class GlobalScreenTests(unittest.TestCase):
    def test_source_exists(self):
        self.assertTrue((ROOT / "code/screen_ghz.cpp").is_file())

    def test_matches_independent_bruteforce(self):
        source = ROOT / "code/screen_ghz.cpp"
        self.assertTrue(source.is_file())
        if not shutil.which("g++"):
            self.skipTest("C++ compiler unavailable")
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "screen"
            subprocess.run(["g++", "-O2", "-std=c++17", str(source), "-o", str(executable)], check=True)
            for code in ["ICpdQiqZ?", "ICpdQiq^?", "ICpdQiq^O", "ICpdQjqNO", "IUZurzmmo", "I~~~~~~~w"]:
                graph = nx.from_graph6_bytes(code.encode())
                cliques = [frozenset(c) for c in nx.find_cliques(graph)]
                stable = [set(c) for c in nx.find_cliques(nx.complement(graph))]
                expected = []
                for size in range(1, len(cliques) + 1):
                    for family in itertools.combinations(cliques, size):
                        chosen = frozenset(family)
                        if any(old <= chosen for old in expected):
                            continue
                        if set().union(*family) != set(range(10)):
                            continue
                        if any(all(c & s for c in family) for s in stable):
                            continue
                        if any(len(c - d) == len(d - c) == 1 for c, d in itertools.combinations(family, 2)):
                            continue
                        expected.append(chosen)
                run = subprocess.run([str(executable), "--combinatorial-only"], input=code + "\n", capture_output=True, text=True, check=True)
                records = [json.loads(line) for line in run.stdout.splitlines()]
                actual = [frozenset(frozenset(v - 1 for v in context) for context in family)
                          for record in records for family in record["families"]]
                self.assertEqual(set(actual), set(expected), code)


if __name__ == "__main__":
    unittest.main()
