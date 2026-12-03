// Independent completion audit. Enumerate groups without a residual assignment
// screen or selected pair constraints. Test assignments by binary propagation.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Mask = std::uint32_t;
using Graph = std::vector<Mask>;
Mask singleton(int u) { return Mask{1} << u; }
int cardinality(Mask m) { return __builtin_popcount(m); }

Graph decode(const std::string& text) {
    const int n = text.at(0) - 63;
    if (n < 3 || n > 13 || int(text.size()) != 1 + (n * (n-1) / 2 + 5) / 6)
        throw std::runtime_error("bad graph6");
    Graph g(n);
    for (int high = 1; high < n; ++high) {
        for (int low = 0; low < high; ++low) {
            const int index = high * (high-1) / 2 + low;
            if ((text[1 + index / 6] - 63) & (1u << (5 - index % 6))) {
                g[low] += singleton(high);
                g[high] += singleton(low);
            }
        }
    }
    return g;
}

std::vector<Mask> triangles(const Graph& g) {
    std::vector<Mask> result;
    for (int a = 0; a < int(g.size()); ++a)
        for (int b = 0; b < a; ++b)
            for (int c = 0; c < b; ++c)
                if ((g[a] & singleton(b)) && (g[a] & singleton(c)) && (g[b] & singleton(c)))
                    result.push_back(singleton(a) | singleton(b) | singleton(c));
    return result;
}

bool colour(const Graph& g, const std::vector<Mask>& contexts, Mask ones, Mask zeros) {
    Mask shortest = 0;
    for (;;) {
        if (ones & zeros) return false;
        Mask unit = 0;
        shortest = 0;
        for (Mask t : contexts) {
            if (t & ones) continue;
            const Mask options = t & ~zeros;
            if (!options) return false;
            if (cardinality(options) == 1) { unit = options; break; }
            if (!shortest || cardinality(options) < cardinality(shortest)) shortest = options;
        }
        if (!unit) break;
        ones |= unit;
        zeros |= g[__builtin_ctz(unit)];
    }
    if (!shortest) return true; // A complete solution extends by setting other variables to 0.
    const int u = __builtin_ctz(shortest);
    return colour(g, contexts, ones | singleton(u), zeros | g[u]) ||
           colour(g, contexts, ones, zeros | singleton(u));
}

struct Counts {
    std::uint64_t input = 0;
    std::uint64_t groups = 0;
    std::uint64_t completions = 0;
    std::uint64_t uncolourable = 0;
};

struct Group {
    Mask members;
    Mask adjacent;
    bool has_edge;
};

void verify_and_check(Graph const& g, int k, int degree, Counts& stats) {
    const auto ts = triangles(g);
    Mask covered = 0;
    for (Mask t : ts) covered |= t;
    if (covered != singleton(g.size()) - 1) throw std::logic_error("missing context");
    for (int i = 0; i < int(g.size()); ++i) {
        if (cardinality(g[i]) < 3 || cardinality(g[i]) > degree)
            throw std::logic_error("wrong degree");
        for (int j = 0; j < i; ++j)
            if (cardinality(g[i] & g[j]) > 1) throw std::logic_error("four-cycle");
    }
    ++stats.completions;
    if (colour(g, ts, 0, 0)) return;
    ++stats.uncolourable;
    std::cout << "uncolourable " << k << ' ' << degree;
    for (auto row : g) std::cout << ' ' << row;
    std::cout << '\n';
}

void choose_neighbour_edges(const Graph& r, const std::vector<Group>& groups, Counts& stats) {
    const int k = r.size(), d = groups.size(), root = k+d;
    Graph g = r;
    g.resize(root+1);
    for (int i = 0; i < d; ++i) {
        g[k+i] = groups[i].members | singleton(root);
        g[root] |= singleton(k+i);
        for (int u = 0; u < k; ++u)
            if (groups[i].members & singleton(u)) g[u] |= singleton(k+i);
    }
    auto search = [&](auto& self, Mask pending, int matched_edges) -> void {
        if (!pending) {
            if (matched_edges) verify_and_check(g, k, d, stats);
            return;
        }
        const int a = __builtin_ctz(pending);
        pending ^= singleton(a);
        if (groups[a].has_edge) self(self, pending, matched_edges);
        if (cardinality(groups[a].members) > d-2) return;
        for (auto choices = pending; choices; choices &= choices-1) {
            const int b = __builtin_ctz(choices);
            if (cardinality(groups[b].members) > d-2 ||
                (groups[a].adjacent & groups[b].members)) continue;
            g[k+a] |= singleton(k+b);
            g[k+b] |= singleton(k+a);
            self(self, pending ^ singleton(b), matched_edges+1);
            g[k+a] ^= singleton(k+b);
            g[k+b] ^= singleton(k+a);
        }
    };
    search(search, singleton(d)-1, 0);
}

void check_residual(const Graph& r, Counts& stats) {
    ++stats.input;
    const int k = r.size();
    Mask supported = 0;
    for (Mask t : triangles(r)) supported |= t;
    const Mask unsupported = (singleton(k)-1) & ~supported;
    // These vertices must acquire a neighbour in the deleted neighbourhood.
    Mask needed = unsupported;
    int largest = 4;
    for (int u = 0; u < k; ++u) {
        const int du = cardinality(r[u]);
        largest = std::max(largest, du);
        if (du == 2) needed |= singleton(u);
    }
    for (int d = largest; d <= 17-k && d <= k; ++d) {
        Mask attachable = 0;
        for (int u = 0; u < k; ++u)
            if (cardinality(r[u]) < d) attachable |= singleton(u);
        if (cardinality(attachable) < d || (needed & ~attachable)) continue;
        // List all possible groups rather than using constraints from CND contexts.
        std::array<std::vector<Group>, 13> containing;
        for (Mask candidate = attachable; candidate; candidate = (candidate-1) & attachable) {
            const int count = cardinality(candidate);
            if (count > d-1) continue;
            Mask adjacent = 0;
            bool viable = true;
            for (auto bits = candidate; bits; bits &= bits-1) {
                const int u = __builtin_ctz(bits);
                if ((adjacent & r[u]) ||
                    ((unsupported & singleton(u)) && !(r[u] & candidate))) {
                    viable = false;
                    break;
                }
                adjacent |= r[u];
            }
            if (!viable) continue;
            const bool internal_edge = (adjacent & candidate) != 0;
            if (!internal_edge && count > d-2) continue;
            for (auto bits = candidate; bits; bits &= bits-1)
                containing[__builtin_ctz(bits)].push_back({candidate, adjacent, internal_edge});
        }
        std::vector<Group> groups;
        auto partition = [&](auto& self, Mask pending) -> void {
            const int missing = d - groups.size();
            if (!missing) {
                if (!(pending & needed)) {
                    ++stats.groups;
                    choose_neighbour_edges(r, groups, stats);
                }
                return;
            }
            if (cardinality(pending) < missing ||
                cardinality(pending & needed) > missing * (d-1)) return;
            const Mask required = pending & needed;
            const int first = __builtin_ctz(required ? required : pending);
            if (!required) self(self, pending ^ singleton(first));
            for (const auto& group : containing[first]) if (!(group.members & ~pending)) {
                groups.push_back(group);
                self(self, pending ^ group.members);
                groups.pop_back();
            }
        };
        partition(partition, attachable);
    }
}

int main() {
    std::array<Counts,14> stats{};
    std::string text;
    while (std::getline(std::cin, text)) {
        const auto g = decode(text);
        check_residual(g, stats[g.size()]);
    }
    std::cerr << "k input groups completions uncolourable\n";
    for (int k = 3; k <= 13; ++k) {
        const auto& c = stats[k];
        std::cerr << k << ' ' << c.input << ' ' << c.groups << ' '
                  << c.completions << ' ' << c.uncolourable << '\n';
    }
    return !std::cout || !std::cin.eof();
}
