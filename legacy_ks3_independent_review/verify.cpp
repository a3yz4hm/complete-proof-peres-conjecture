// Exact CND proof of m_3 >= 19. See proof.txt for the input stream and proof of completeness.
// Uses graph6 from nauty geng and integer arithmetic throughout.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using Mask = std::uint32_t;

template <class Visit>
bool maximal_cliques(const std::vector<Mask>& graph, Mask chosen, Mask pool, Mask seen, Visit& visit) {
    if (!(pool | seen)) return visit(chosen);
    int pivot = __builtin_ctz(pool | seen);
    for (Mask options = pool & ~graph[pivot]; options; options &= options - 1) {
        const int v = __builtin_ctz(options);
        const Mask bit = Mask(1) << v;
        if (maximal_cliques(graph, chosen | bit, pool & graph[v], seen & graph[v], visit)) return true;
        pool &= ~bit;
        seen |= bit;
    }
    return false;
}

struct CompletionCounts {
    std::uint64_t groups = 0, graphs = 0, uncolourable = 0, excluded = 0;
};

bool has_ks_assignment(const std::vector<Mask>& graph, int degree_bound) {
    const int n = graph.size();
    const Mask all = (Mask(1) << n) - 1;
    std::vector<Mask> triangles, complement(n);
    Mask covered = 0;
    for (int u = 0; u < n; ++u) {
        int degree = __builtin_popcount(graph[u]);
        if (degree < 3 || degree > degree_bound) throw std::runtime_error("completion degree");
        for (int v = u + 1; v < n; ++v) {
            Mask common = graph[u] & graph[v];
            if (common & (common - 1)) throw std::runtime_error("completion contains a four-cycle");
        }
        complement[u] = all & ~(graph[u] | (Mask(1)<<u));
        for (Mask tail = graph[u] & (all << (u+1)); tail; tail &= tail-1) {
            const int w = __builtin_ctz(tail);
            const Mask third = graph[u] & graph[w] & (all << (w+1));
            if (third) {
                Mask triangle = third | (Mask(1)<<u) | (Mask(1)<<w);
                triangles.push_back(triangle);
                covered |= triangle;
            }
        }
    }
    if (covered != all) throw std::runtime_error("completion vertex outside all triangles");
    auto valid = [&](Mask stable) {
        for (Mask c : triangles) if (!(stable & c)) return false;
        return true;
    };
    const bool by_stable_sets = maximal_cliques(complement, 0, all, 0, valid);

    // Independently branch on a triangle that still needs a vertex assigned 1.
    const auto assign = [&](auto& self, Mask ones, Mask available) -> bool {
        Mask choices = 0;
        int width = 4;
        for (Mask c : triangles) if (!(c & ones)) {
            const Mask options = c & available;
            const int size = __builtin_popcount(options);
            if (!size) return false;
            if (size < width) choices = options, width = size;
        }
        if (!choices) return true;
        for (; choices; choices &= choices - 1) {
            const int v = __builtin_ctz(choices);
            const Mask bit = Mask(1) << v;
            if (self(self, ones | bit, available & ~(bit | graph[v]))) return true;
        }
        return false;
    };
    if (assign(assign, 0, all) != by_stable_sets) throw std::runtime_error("assignment tests disagree");
    return by_stable_sets;
}

// Verify a signed sum of the context equations in the state row of G.
// Every coefficient of an event probability must be nonnegative.
bool negative_probability_sum(const std::vector<Mask>& full, int k, int root) {
    std::vector<int> coefficient(k, 0);
    int rhs = 0;
    std::vector<Mask> triples, pairs;
    const Mask event_mask = (Mask(1) << k) - 1;
    for (int i = 0; i < root; ++i)
        for (int j = i + 1; j < root; ++j)
            for (int l = j + 1; l < root; ++l)
                if ((full[i] & (Mask(1)<<j)) && (full[i] & (Mask(1)<<l)) &&
                    (full[j] & (Mask(1)<<l))) {
                    Mask context = ((Mask(1)<<i) | (Mask(1)<<j) | (Mask(1)<<l)) & event_mask;
                    const int size = __builtin_popcount(context);
                    if (size != 2 && size != 3) throw std::runtime_error("invalid residual context");
                    const int sign = size == 3 ? 1 : -1;
                    rhs += sign;
                    (size == 3 ? triples : pairs).push_back(context);
                    for (; context; context &= context-1)
                        coefficient[__builtin_ctz(context)] += sign;
                }
    const bool excluded = rhs < 0 && std::all_of(coefficient.begin(), coefficient.end(),
                                                  [](int value) { return value >= 0; });
    auto print_contexts = [](const std::vector<Mask>& contexts) {
        for (Mask c : contexts) {
            std::cout << " {";
            for (; c; c &= c-1)
                std::cout << __builtin_ctz(c)+1 << ((c & (c-1)) ? "," : "}");
        }
    };
    std::cout << "Three-ray contexts:";
    print_contexts(triples);
    std::cout << "\nTwo-ray contexts:";
    print_contexts(pairs);
    std::cout << "\nState-row coefficients:";
    for (int value : coefficient) std::cout << ' ' << value;
    std::cout << "\nRight-hand side: " << rhs << "\n";
    return excluded;
}

void complete(const std::vector<Mask>& residual, const std::vector<Mask>& pairs,
              Mask matching, int degree, CompletionCounts& counts) {
    const int n = residual.size();
    const Mask all = (Mask(1)<<n)-1;
    Mask used = 0;
    std::vector<Mask> items;
    for (Mask m = matching; m; m &= m-1) {
        Mask pair = pairs[__builtin_ctz(m)];
        for (Mask u = pair; u; u &= u-1)
            if (__builtin_popcount(residual[__builtin_ctz(u)]) >= degree) return;
        used |= pair;
        items.push_back(pair);
    }
    if (items.size() > size_t(degree*((degree-1)/2))) return;
    for (Mask left = all & ~used; left; left &= left-1) {
        const int v = __builtin_ctz(left);
        if (__builtin_popcount(residual[v]) < degree) items.push_back(Mask(1)<<v);
    }
    // Nonempty groups are introduced in order of their first item.
    std::vector<Mask> group(degree), neighbours(degree);
    auto assignment = [&](auto& self, int k, int made) -> void {
        if (k == int(items.size())) {
            if (made != degree) return;
            // A neighbor without a context in its group must occur in a triangle with the root.
            Mask need_match=0, eligible=0;
            for (int i = 0; i < degree; ++i) {
                int count=__builtin_popcount(group[i]);
                if (count < degree-1) eligible |= Mask(1)<<i;
                if (count<2 || !(group[i] & neighbours[i])) need_match |= Mask(1)<<i;
            }
            if (need_match & ~eligible) return;
            ++counts.groups;
            std::vector<Mask> full = residual;
            full.resize(n+degree+1, 0);
            const int root = n+degree;
            for (int i = 0; i < degree; ++i) {
                full[root] |= Mask(1)<<(n+i);
                full[n+i] = group[i] | (Mask(1)<<root);
                for (Mask part=group[i]; part; part &= part-1)
                    full[__builtin_ctz(part)] |= Mask(1)<<(n+i);
            }
            auto pair_neighbours = [&](auto& recurse, Mask left, Mask needed, bool paired) -> void {
                if (!left) {
                    if (needed || !paired) return;
                    ++counts.graphs;
                    if (!has_ks_assignment(full, degree)) {
                        ++counts.uncolourable;
                        std::cout << "UNCOLOURABLE ";
                        for (Mask row : full) std::cout << row << ' ';
                        std::cout << '\n';
                        if (negative_probability_sum(full, n, root)) ++counts.excluded;
                    }
                    return;
                }
                int i=__builtin_ctz(left);
                Mask bit=Mask(1)<<i;
                left &= ~bit;
                if (!(needed & bit)) recurse(recurse,left,needed,paired);
                for (Mask opts=left; opts; opts &= opts-1) {
                    int j=__builtin_ctz(opts);
                    if (neighbours[i] & group[j]) continue;
                    full[n+i] |= Mask(1)<<(n+j);
                    full[n+j] |= Mask(1)<<(n+i);
                    recurse(recurse,left & ~(Mask(1)<<j),needed & ~(bit | (Mask(1)<<j)),true);
                    full[n+i] &= ~(Mask(1)<<(n+j));
                    full[n+j] &= ~(Mask(1)<<(n+i));
                }
            };
            if (__builtin_popcount(eligible)>=2) pair_neighbours(pair_neighbours,eligible,need_match,false);
            return;
        }
        const Mask item=items[k];
        Mask nearby=0;
        bool mandatory=item & (item-1);
        for (Mask u=item; u; u &= u-1) {
            int v=__builtin_ctz(u);
            nearby |= residual[v];
            if (__builtin_popcount(residual[v]) == 2) mandatory=true;
        }
        if (!mandatory) self(self,k+1,made);
        for (int i=0;i<degree && i<=made;++i) {
            if (__builtin_popcount(group[i] | item) > degree-1 || (nearby & neighbours[i])) continue;
            const Mask previous=neighbours[i];
            group[i] |= item;
            neighbours[i] |= nearby;
            self(self,k+1,made+(i==made));
            group[i] &= ~item;
            neighbours[i]=previous;
        }
    };
    assignment(assignment,0,0);
}

int run() {
    std::array<std::uint64_t,14> input{}, surviving_residuals{}, families{};
    std::array<CompletionCounts,14> completions{};
    std::string code;
    while (std::getline(std::cin, code)) {
        if (code.empty() || std::any_of(code.begin(), code.end(),
                                       [](unsigned char c) { return c < 63 || c > 126; }))
            throw std::runtime_error("invalid graph6 line");
        int n = code[0] - 63;
        if (n < 3 || n > 13 || code.size() != 1u + (n * (n - 1) / 2 + 5u) / 6u)
            throw std::runtime_error("unexpected graph6 size");
        ++input[n];
        Mask all = (Mask(1) << n) - 1;
        std::vector<Mask> graph(n), complement(n), triangles, pairs;
        for (int k = 0, j = 1; j < n; ++j)
            for (int i = 0; i < j; ++i, ++k)
                if ((code[1 + k/6]-63) & (32 >> (k%6))) {
                    graph[i] |= Mask(1) << j;
                    graph[j] |= Mask(1) << i;
                }
        for (int i = 0; i < n; ++i) {
            const int degree = __builtin_popcount(graph[i]);
            if (degree < 2 || degree > 17-n) throw std::runtime_error("unexpected degree");
            complement[i] = all & ~(graph[i] | (Mask(1) << i));
            for (int j = i+1; j < n; ++j) {
                Mask common = graph[i] & graph[j];
                if (common & (common-1)) throw std::runtime_error("unexpected four-cycle");
                const Mask edge = (Mask(1) << i) | (Mask(1) << j);
                if (!(graph[i] & (Mask(1) << j))) continue;
                if (!common && degree < 17-n && __builtin_popcount(graph[j]) < 17-n) pairs.push_back(edge);
                else if (common > (Mask(1) << j)) triangles.push_back(edge | common);
            }
        }
        if (pairs.size() >= 32) throw std::runtime_error("too many edges");
        std::vector<Mask> misses;
        // Forbid each maximal stable set that hits all triangles by selecting a pair it misses.
        auto stable = [&](Mask s) {
            for (Mask triangle : triangles) if (!(s & triangle)) return false;
            Mask miss = 0;
            for (size_t i = 0; i < pairs.size(); ++i)
                if (!(s & pairs[i])) miss |= Mask(1) << i;
            misses.push_back(miss);
            return !miss;
        };
        if (maximal_cliques(complement, 0, all, 0, stable)) continue;
        Mask covered = 0;
        for (Mask triangle : triangles) covered |= triangle;
        for (int u = 0; u < n; ++u) if (!(covered & (Mask(1)<<u))) {
            Mask containing = 0;
            for (size_t i = 0; i < pairs.size(); ++i)
                if (pairs[i] & (Mask(1)<<u)) containing |= Mask(1)<<i;
            misses.push_back(containing);
        }
        std::vector<Mask> disjoint(pairs.size());
        for (size_t i = 0; i < pairs.size(); ++i)
            for (size_t j = 0; j < pairs.size(); ++j)
                if (!(pairs[i] & pairs[j])) disjoint[i] |= Mask(1) << j;
        bool survived = false;
        auto matching = [&](Mask m) {
            survived = true;
            ++families[n];
            int min_degree = 4;
            for (Mask neighbors : graph) min_degree = std::max(min_degree,__builtin_popcount(neighbors));
            for (int degree=min_degree; degree<=17-n; ++degree)
                complete(graph,pairs,m,degree,completions[n]);
        };
        // Branch on an unmet clause and stop when all clauses are met.
        std::set<Mask> visited;
        auto search = [&](auto& self, Mask m, Mask available) -> void {
            if (!visited.insert(m).second) return;
            Mask best = 0;
            int count = 32;
            for (Mask clause : misses) if (!(m & clause)) {
                Mask options = available & clause;
                int width = __builtin_popcount(options);
                if (!width) return;
                if (width < count) best = options, count = width;
            }
            if (!best) { matching(m); return; }
            for (Mask options = best; options; options &= options - 1) {
                int e = __builtin_ctz(options);
                self(self, m | (Mask(1)<<e), available & disjoint[e]);
            }
        };
        search(search, 0, (Mask(1) << pairs.size()) - 1);
        if (survived) ++surviving_residuals[n];
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("stream error");
    const std::array<std::uint64_t,14> expected{0,0,0,1,0,2,4,10,30,116,546,3147,21818,111455};
    if (input != expected) throw std::runtime_error("graph6 census does not match the prescribed search");
    std::cerr << "k input residuals families partitions completions uncolourable excluded\n";
    for (int n = 3; n <= 13; ++n)
        std::cerr << n << ' ' << input[n] << ' ' << surviving_residuals[n] << ' ' << families[n] << ' '
                  << completions[n].groups << ' ' << completions[n].graphs << ' '
                  << completions[n].uncolourable << ' ' << completions[n].excluded << '\n';
    for (const auto& counts : completions)
        if (counts.uncolourable != counts.excluded) return 1;
    return 0;
}

int main() {
    try {
        return run();
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
