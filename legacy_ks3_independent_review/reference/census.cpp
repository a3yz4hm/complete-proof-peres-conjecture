// Independent vertex-augmentation census. Only the nauty canonical labeller is reused.
#include <nauty/nauty.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <string>
#include <unordered_set>

using VertexMask = std::uint32_t;
using Rows = std::array<VertexMask, 13>;
inline int size(VertexMask set) { return __builtin_popcount(set); }
inline VertexMask member(int vertex) { return VertexMask{1} << vertex; }

Rows unpack(const std::string& code, int n) {
    Rows adjacency{};
    int bit = 0;
    for (int col = 0; col < n; ++col) {
        for (int row = 0; row < col; ++row, ++bit) {
            if (((code[1 + bit / 6] - '?') >> (5 - bit % 6)) & 1) {
                adjacency[row] |= member(col);
                adjacency[col] |= member(row);
            }
        }
    }
    return adjacency;
}

std::string canonical_extension(const Rows& parent, int n, VertexMask incident) {
    graph data[13], canon[13];
    int lab[13], ptn[13], orbits[13];
    statsblk stats;
    DEFAULTOPTIONS_GRAPH(options);
    options.getcanon = TRUE;
    EMPTYGRAPH(data, 1, n);
    for (int col = 0; col < n - 1; ++col) {
        for (int row = 0; row < col; ++row) {
            if (parent[row] & member(col)) ADDONEEDGE(data, row, col, 1);
        }
        if (incident & member(col)) ADDONEEDGE(data, col, n - 1, 1);
    }
    densenauty(data, lab, ptn, orbits, &options, &stats, 1, n, canon);

    std::string code(1 + (n * (n - 1) / 2 + 5) / 6, '?');
    code[0] += n;
    int position = 0;
    for (int col = 0; col < n; ++col)
        for (int row = 0; row < col; ++row, ++position)
            if (ISELEMENT(GRAPHROW(canon, row, 1), col))
                code[1 + position / 6] += 1 << (5 - position % 6);
    return code;
}

int main() {
    std::unordered_set<std::string> previous{"?"};
    for (int n = 1; n <= 13; ++n) {
        const int max_degree = 17 - n;
        // Deleting 13-n vertices loses at most 13-n incident edges.
        const int min_degree = std::max(0, n - 11);
        std::unordered_set<std::string> next;
        for (const auto& code : previous) {
            const auto parent = unpack(code, n - 1);
            VertexMask allowed = 0, required = 0;
            Rows conflict{};
            bool viable = true;
            for (int i = 0; i < n - 1; ++i) {
                const int d = size(parent[i]);
                if (d > max_degree || d + 1 < min_degree) { viable = false; break; }
                if (d < max_degree) allowed |= member(i);
                if (d < min_degree) required |= member(i);
                for (int j = 0; j < i; ++j)
                    if (parent[i] & parent[j]) {
                        conflict[i] |= member(j);
                        conflict[j] |= member(i);
                    }
            }
            if (!viable || size(required) > max_degree || (required & ~allowed)) continue;
            VertexMask optional = allowed & ~required;
            for (auto it = required; it; it &= it - 1) {
                const auto banned = conflict[__builtin_ctz(it)];
                if (banned & required) viable = false;
                optional &= ~banned;
            }
            if (!viable) continue;
            auto extend = [&](auto& self, VertexMask options, VertexMask selected, int d) -> void {
                if (d >= min_degree) next.insert(canonical_extension(parent, n, selected));
                if (d == max_degree) return;
                while (options) {
                    const int i = __builtin_ctz(options);
                    options &= options - 1;
                    self(self, options & ~conflict[i], selected | member(i), d + 1);
                }
            };
            extend(extend, optional, required, size(required));
        }
        std::size_t count = 0;
        for (const auto& code : next) {
            const auto rows = unpack(code, n);
            if (std::all_of(rows.begin(), rows.begin() + n,
                            [](auto row) { return size(row) >= 2; })) {
                std::cout << code << '\n';
                ++count;
            }
        }
        std::cerr << "order " << n << ' ' << next.size() << " augmented classes, "
                  << count << " target classes\n";
        previous.swap(next);
    }
    return !std::cout;
}
