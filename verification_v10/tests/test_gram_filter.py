"""Cross-check exact C++ Gram screening against independent rational algebra."""
import importlib.util
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

import sympy as sp

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / "code" / "gram_filter.hpp"
HARNESS = r'''
#include "gram_filter.hpp"
#include <iostream>
int main() {
  std::array<unsigned,10> g{}; unsigned n;
  while (std::cin >> n) {
    for (auto &a:g) std::cin >> a;
    std::vector<unsigned> cs(n);
    for(auto &c:cs) std::cin >> c;
    auto result=gram_filter::screen(g,cs, false);
    std::cout << gram_filter::status_name(result.status) << " " << result.dimension << "\n";
  }
}
'''


class GramFilterTests(unittest.TestCase):
    def test_modular_rank_psd_and_overflow_guards(self):
        self.assertTrue(HEADER.exists(), "exact C++ Gram filter missing")
        if not shutil.which("g++"):
            self.skipTest("g++ unavailable")
        source_text = r'''
        #include "gram_filter.hpp"
        #include <cassert>
        int main() {
          using namespace gram_filter;
          // p*x=1 is rationally solvable despite being inconsistent modulo p.
          assert(!modular_full_augmented_rank({{PRIME,1}},1));
          assert(!modular_full_augmented_rank({{PRIME,PRIME},{1,1}},1));
          assert(modular_full_augmented_rank({{1,0},{0,1}},1));
          assert(integer_psd_rank({{1,2},{2,1}})==-1);
          assert(integer_psd_rank({{0,1},{1,100}})==-1);
          assert(integer_psd_rank({{1,1},{1,1}})==1);
          assert(integer_psd_rank({{1,0},{0,2}})==2);
          assert(integer_psd_rank({{0,0},{0,0}})==0);
          bool overflow=false;
          try { primitive({LIMIT,1}); } catch(const ArithmeticOverflow&) { overflow=true; }
          assert(overflow);
          auto row=primitive({Wide(LIMIT)*LIMIT,Wide(LIMIT)*LIMIT});
          assert(row==Row({1,1}));
          // Dividing by a positive gcd must never flip a quadratic's sign.
          assert(primitive({-2,4},false)==Row({-1,2}));
          assert(affine_quadratic_sign({{{0,0},{0,-1}},{{1,0},{0,0}}},{0,1})==-1);
          assert(affine_quadratic_sign({{{0,0},{0,-1}},{{1,0},{0,0}}},{1,0})==2);
        }
        '''
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "guards.cpp"
            source.write_text(source_text)
            executable = Path(directory) / "guards"
            subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(HEADER.parent), str(source), "-o", str(executable)], check=True)
            subprocess.run([str(executable)], check=True)

    def test_affine_rejections_are_rationally_inconsistent(self):
        self.assertTrue(HEADER.exists(), "exact C++ Gram filter missing")
        if not shutil.which("g++"):
            self.skipTest("g++ unavailable")
        import networkx as nx
        results = json.loads((ROOT / "results/ghz_exact.json").read_text())
        data = json.loads((ROOT / "data/ghz_templates.json").read_text())
        cases, expected = [], []
        for item in data["templates"]:
            G = nx.from_graph6_bytes(item["graph6"].encode())
            adjacency = [sum(1 << j for j in G[i]) for i in range(10)]
            for record in results["families"][item["id"]]:
                cs = [sum(1 << "123456789A".index(v) for v in c) for c in record["contexts"]]
                cases.append(" ".join(map(str, [len(cs)] + adjacency + cs)))
                expected.append(record["classification"])
        # An unresolved parameter family whose first sparse original-coordinate
        # negative witness needs six entries, but reduced-basis entries <=2.
        G = nx.from_graph6_bytes(b"I?ABE`KMW")
        adjacency = [sum(1 << j for j in G[i]) for i in range(10)]
        cs = [sum(1 << (v-1) for v in c) for c in [[2,7],[1,8],[6,9],[3,10],[4,8,10],[5,9,10]]]
        cases.append(" ".join(map(str, [len(cs)] + adjacency + cs)))
        expected.append("parameter_negative")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "main.cpp"
            source.write_text(HARNESS.replace(",cs, false)", ",cs, true)"))
            executable = Path(directory) / "filter"
            subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(HEADER.parent), str(source), "-o", str(executable)], check=True)
            result = subprocess.run([str(executable)], input="\n".join(cases)+"\n", text=True,
                                    capture_output=True, check=True)
        statuses = [line.split()[0] for line in result.stdout.splitlines()]
        self.assertEqual(len(statuses),262)
        self.assertGreater(statuses.count("inconsistent"), 0)
        for status, classification in zip(statuses,expected):
            if status == "inconsistent":
                self.assertEqual(classification, "inconsistent")
            if classification == "unique_psd":
                self.assertEqual(status,"pass")
            else:
                self.assertNotIn(status, ("pass", "overflow"), classification)

    def test_exact_filter_against_symbolic_relations(self):
        self.assertTrue(HEADER.exists(), "exact C++ Gram filter missing")
        if not shutil.which("g++"):
            self.skipTest("g++ unavailable")
        rng = random.Random(471)
        cases = [[3, 7], [3, 5], [0], []]
        cases += [rng.sample(range(1, 1024), rng.randrange(3, 12)) for _ in range(100)]
        data = json.loads((ROOT / "data/ghz_templates.json").read_text())
        cases += [[sum(1 << "123456789A".index(c) for c in context) for context in item["contexts"]]
                  for item in data["templates"]]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "main.cpp"
            source.write_text(HARNESS)
            executable = Path(directory) / "filter"
            subprocess.run(["g++", "-O2", "-std=c++17", "-I", str(HEADER.parent), str(source), "-o", str(executable)], check=True)
            inputs = [str(len(cs)) + " " + "0 " * 10 + " ".join(map(str, cs)) for cs in cases]
            result = subprocess.run([str(executable)], input="\n".join(inputs) + "\n", text=True,
                                    capture_output=True, check=True)
        actual = [line.split() for line in result.stdout.splitlines()]
        self.assertEqual(len(actual), len(cases))
        for cs, (status, dimension) in zip(cases, actual):
            C = sp.Matrix([[int(bool(c & (1 << i))) for i in range(10)] + [-1] for c in cs]) if cs else sp.zeros(0, 11)
            basis = C.nullspace()
            T = sp.Matrix.hstack(*basis) if basis else sp.zeros(11, 0)
            self.assertEqual(int(dimension), T.cols)
            zero = any(all(v == 0 for v in T.row(i)) for i in range(11))
            collinear = any(T[[i,j], :].rank() < 2 for i in range(10) for j in range(i+1,10))
            expected = "zero" if zero else "collinear" if collinear else "pass"
            self.assertEqual(status, expected, cs)


if __name__ == "__main__":
    unittest.main()
