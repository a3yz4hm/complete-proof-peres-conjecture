# Integer trace identities for the dimension-six terminal graphs

The input is the stream of 1,065 different labeled terminal graphs from the exhaustive 21-ray search with maximum degree ten. The certificates exclude 1,064 and identify the surviving graph by an explicit isomorphism to the line graph of the complete graph on seven vertices. The separate graph enumeration supplies coverage. The separate geometric argument supplies existence and global unitary uniqueness of the surviving representation.

Use Python 3.10 or later with its standard library. From the directory containing this README run

```sh
python3 check.py ../../direct/terminals.rows.gz certificates.json.gz
```

Replace the first argument with the output from the terminal enumerator if the distribution uses a different directory layout. To reconstruct all integer multipliers run

```sh
gzip -dc ../../direct/terminals.rows.gz > nodes.rows
python3 generate.py nodes.rows rebuilt.json.gz
python3 check.py ../../direct/terminals.rows.gz rebuilt.json.gz
```

The checker reads a list of graph adjacency masks and associates every certificate by the full ordered tuple of its 21 masks. It verifies each tuple exactly once. The order of the input lines may differ. Vertices and bit positions start at zero. Each proof record gives the tuple as `graph` and a sparse list `terms`. Terms have the form `[basis_mask, i, multiplier]` or `[basis_mask, i, j, multiplier]` with `i <= j`. The mask encodes six distinct vertices. The checker tests all fifteen required edges.

For each vertex let $P_i$ be its Hermitian rank-one projector. Put $p_{ij}=\operatorname{tr}(P_iP_j)$ and $t_{ijk}=\operatorname{Re}\operatorname{tr}(P_iP_jP_k)$. Every listed basis $B$ satisfies $\sum_{b\in B}P_b=I_6$, so its equations are

$$
  \sum_{b\in B}p_{ib}-1=0,\qquad
  \sum_{b\in B}t_{ijb}-p_{ij}=0.
$$

In the first equation $p_{ii}=1$. Cyclicity of the trace and complex conjugation under reversal of the factors make $t_{ijk}$ symmetric in the three indices. Idempotence gives $t_{iij}=p_{ij}$. A pair assigned an edge has zero projector product, which makes every pair or triple containing both endpoints vanish. Every other pair stays a variable, even if it could be orthogonal in a realization. For distinct rays $0\le p_{ij}<1$ by Cauchy–Schwarz.

Checking a certificate consists of adding the indicated equations with their signed integer multipliers and collecting terms. A nonzero constant sum is impossible. A sum involving exactly one distinct-pair variable is impossible whenever its forced value falls outside the allowed interval. Across 1,064 witnesses there are 1,001 constant contradictions from pair equations, 40 forbidden pair values, and 23 constant contradictions from triple equations. The witnesses use 28,164 nonzero integer multipliers in total. The longest uses 99 equations and every multiplier has absolute value at most eight.

The survivor record lists `line_labels`. The checker verifies that they give all 21 two-element subsets of a seven-element set and that two labels intersect exactly when the original graph contains the edge between the corresponding vertices. As all of its vertices then have degree ten, adding another edge would violate the degree bound for this search.
