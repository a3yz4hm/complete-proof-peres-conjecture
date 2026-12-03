// Exact finite combinatorial screening of ten-vertex graph6 streams.
// Emits every inclusion-minimal context family satisfying coverage, no stable
// transversal, and no context collision. No floating point or heuristic prune.
// All vertex labels in output are ONE-based, including label A as integer 10.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include "gram_filter.hpp"

using Mask = uint64_t;
using Graph = std::array<unsigned, 10>;
constexpr unsigned ALL = (1u << 10) - 1;

void maximal_cliques(const Graph& g, unsigned r, unsigned p, unsigned x,
                     std::vector<unsigned>& result) {
    if (!(p | x)) { result.push_back(r); return; }
    unsigned union_px = p | x;
    int pivot = -1, best = -1;
    while (union_px) {
        int u = __builtin_ctz(union_px); union_px &= union_px - 1;
        int size = __builtin_popcount(p & g[u]);
        if (size > best) { best = size; pivot = u; }
    }
    unsigned candidates = p & ~g[pivot];
    while (candidates) {
        int u = __builtin_ctz(candidates); unsigned bit = 1u << u;
        candidates &= ~bit;
        maximal_cliques(g, r | bit, p & g[u], x & g[u], result);
        p &= ~bit; x |= bit;
    }
}

void antichain(std::vector<Mask>& sets) {
    std::sort(sets.begin(), sets.end(), [](Mask a, Mask b) {
        int na = __builtin_popcountll(a), nb = __builtin_popcountll(b);
        return na == nb ? a < b : na < nb;
    });
    sets.erase(std::unique(sets.begin(), sets.end()), sets.end());
    size_t kept = 0;
    for (Mask s : sets) {
        bool redundant = false;
        for (size_t j = 0; j < kept; ++j) {
            if ((sets[j] & s) == sets[j]) { redundant = true; break; }
        }
        if (!redundant) sets[kept++] = s;
    }
    sets.resize(kept);
}

Graph decode(const std::string& code) {
    if (code.size() != 9 || code[0] != 'I')
        throw std::runtime_error("Expected bare ten-vertex graph6 record");
    for (unsigned char c : code)
        if (c < 63 || c > 126) throw std::runtime_error("Invalid graph6 character");
    if ((code.back() - 63) & 7) throw std::runtime_error("Nonzero graph6 padding");
    Graph g{};
    int bit = 0;
    for (int j = 1; j < 10; ++j) for (int i = 0; i < j; ++i, ++bit) {
        if (((code[1 + bit / 6] - 63) >> (5 - bit % 6)) & 1) {
            g[i] |= 1u << j; g[j] |= 1u << i;
        }
    }
    return g;
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    const bool combinatorial_only = argc == 2 && std::string(argv[1]) == "--combinatorial-only";
    if (argc > 1 && !combinatorial_only) { std::cerr << "Unknown argument\n"; return 1; }
    uint64_t graphs = 0, transversal = 0, collision = 0, candidates = 0, families_total = 0;
    uint64_t pre_graphs = 0, pre_families = 0, gram_rejected_graphs = 0;
    std::array<uint64_t, 6> gram_outcomes{};
    std::string code;
    try {
        while (std::getline(std::cin, code)) {
            Graph graph = decode(code), complement{};
            ++graphs;
            for (int i = 0; i < 10; ++i) complement[i] = ALL & ~(graph[i] | (1u << i));
            std::vector<unsigned> cliques, stable;
            maximal_cliques(graph, 0, ALL, 0, cliques);
            maximal_cliques(complement, 0, ALL, 0, stable);
            std::sort(cliques.begin(), cliques.end());
            if (cliques.size() >= 64) throw std::runtime_error("Context bitmask capacity exceeded");
            std::vector<Mask> clauses;
            for (int vertex = 0; vertex < 10; ++vertex) {
                Mask containing = 0;
                for (size_t c = 0; c < cliques.size(); ++c)
                    if (cliques[c] & (1u << vertex)) containing |= Mask(1) << c;
                clauses.push_back(containing);
            }
            bool classical = false;
            for (unsigned s : stable) {
                Mask disjoint = 0;
                for (size_t c = 0; c < cliques.size(); ++c)
                    if (!(cliques[c] & s)) disjoint |= Mask(1) << c;
                if (!disjoint) { classical = true; break; }
                clauses.push_back(disjoint);
            }
            if (classical) { ++transversal; continue; }
            antichain(clauses); // Superset clauses are implied by subset clauses.
            std::vector<Mask> conflicts(cliques.size(), 0);
            for (size_t a = 0; a < cliques.size(); ++a)
                for (size_t b = a + 1; b < cliques.size(); ++b)
                    if (__builtin_popcount(cliques[a] & ~cliques[b]) == 1 &&
                        __builtin_popcount(cliques[b] & ~cliques[a]) == 1) {
                        conflicts[a] |= Mask(1) << b; conflicts[b] |= Mask(1) << a;
                    }
            std::vector<Mask> families{0};
            for (Mask clause : clauses) {
                std::vector<Mask> next;
                for (Mask f : families) {
                    if (f & clause) { next.push_back(f); continue; }
                    for (Mask options = clause; options; options &= options - 1) {
                        int c = __builtin_ctzll(options);
                        if (!(f & conflicts[c])) next.push_back(f | (Mask(1) << c));
                    }
                }
                antichain(next);
                families.swap(next);
                if (families.empty()) break;
            }
            if (families.empty()) { ++collision; continue; }
            ++pre_graphs; pre_families += families.size();
            std::vector<Mask> retained;
            for (Mask f : families) {
                std::vector<unsigned> context_masks;
                for (size_t c = 0; c < cliques.size(); ++c)
                    if (f & (Mask(1) << c)) context_masks.push_back(cliques[c]);
                auto result = combinatorial_only ? gram_filter::Result{gram_filter::Status::Pass, -1}
                                                 : gram_filter::screen(graph, context_masks);
                ++gram_outcomes[static_cast<size_t>(result.status)];
                if (result.status == gram_filter::Status::Pass || result.status == gram_filter::Status::Overflow)
                    retained.push_back(f);
            }
            families.swap(retained);
            if (families.empty()) { ++gram_rejected_graphs; continue; }
            ++candidates; families_total += families.size();
            std::cout << "{\"graph6\":\"";
            for (char c : code) { if (c == '\\' || c == '"') std::cout << '\\'; std::cout << c; }
            std::cout << "\",\"families\":[";
            bool first_f = true;
            for (Mask f : families) {
                if (!first_f) std::cout << ',';
                first_f = false; std::cout << '[';
                bool first_c = true;
                for (size_t c = 0; c < cliques.size(); ++c) if (f & (Mask(1) << c)) {
                    if (!first_c) std::cout << ',';
                    first_c = false; std::cout << '[';
                    bool first_v = true;
                    for (int v = 0; v < 10; ++v) if (cliques[c] & (1u << v)) {
                        if (!first_v) std::cout << ',';
                        first_v = false; std::cout << v + 1;
                    }
                    std::cout << ']';
                }
                std::cout << ']';
            }
            std::cout << "]}\n";
        }
        if (!std::cin.eof()) throw std::runtime_error("Input read failed");
        std::cerr << "{\"graphs\":" << graphs << ",\"stable_transversal\":" << transversal
                  << ",\"context_collision\":" << collision << ",\"candidate_graphs\":" << candidates
                  << ",\"candidate_families\":" << families_total
                  << ",\"pre_gram_graphs\":" << pre_graphs << ",\"pre_gram_families\":" << pre_families
                  << ",\"gram_rejected_graphs\":" << gram_rejected_graphs << ",\"gram_outcomes\":{";
        for (size_t i = 0; i < gram_outcomes.size(); ++i) {
            if (i) std::cerr << ',';
            std::cerr << '"' << gram_filter::status_name(static_cast<gram_filter::Status>(i)) << "\":" << gram_outcomes[i];
        }
        std::cerr << "}}\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n'; return 1;
    }
}
