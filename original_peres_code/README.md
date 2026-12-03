# Reproduction code for the complex Peres conjecture

This repository contains the computations supporting the completion of the
proof of the Peres conjecture for complex Kochen--Specker sets.  The programs
are organized into four readable groups and produce compact, independently
checkable outputs.  The repository contains no precomputed certificate archive;
the long enumerations are regenerated from the stated inputs.

## Scientific conventions

- In every graph, an edge means a required orthogonality.
- The GHZ search concerns injective rank-one rays over both `R` and `C`;
  nonedges may also become orthogonal, and no Gram-rank bound is imposed.
- The obstruction discovery search concerns injective, possibly non-faithful
  representations over `R` of exact rank four.  The thirteen final geometric
  obstructions apply over both `R` and `C`, again at exact rank four.
- The basic-graph and extra-edge searches concern injective, possibly
  non-faithful representations over `C` with Gram rank at most four.  The
  final CEG18 closure is faithful and has exact rank four.

## Directory map

1. `ghz_search/`: one unified enumeration through order ten.  The same
   program handles every maximum degree through seven; the degree-at-least
   eight exclusion is counted in the same run.
2. `obstruction_search/`: an input-free enumeration of the thirteen local
   four-dimensional obstructions.
3. `four_dimensional_search/`: generation of basic graphs through order 18,
   followed by the extra-edge search.  The generator writes the full graph6
   list, counts by `(n, Delta)`, and the order-18 list.
4. `gram_analysis/`: enumeration of the admissible GHZ context families,
   exact solution of their Gram systems, exact Schur-complement
   factorization, and reconstruction of the CEG18 Gram matrix.

`expected/` contains only the short reference outputs needed for comparison:
the graph6 lists, the 21,057 basic graphs, and aggregate counts.  It contains
no SHA-256 manifests or SDP-certificate archive.

## Dependencies

Use Python 3.11 or later.  Install the Python packages with

```bash
python -m pip install -r requirements.txt
```

The full graph enumerations also need nauty (`geng` and `labelg`)
on `PATH`, or their directory supplied with `--nauty-directory`.  The GHZ and
extra-edge searches use MOSEK 11 to propose weighted-Lovasz dual solutions;
a MOSEK license is therefore needed for a complete run.  Each proposed gap is
rationally reconstructed and checked exactly before it prunes a case.

## Commands

The short test needs neither nauty nor a MOSEK solve:

```bash
python reproduce.py quick
```

On a single cluster node, the complete computation is one command:

```bash
python reproduce.py full --jobs 32 --shards 256 --solver-threads 1
```

If nauty is not on `PATH`:

```bash
python reproduce.py full --jobs 32 --shards 256 --nauty-directory /path/to/nauty
```

`--jobs` controls the number of concurrent workers, whereas `--shards`
controls the restartable partition of the order-ten GHZ enumeration.  The
shard count does not increase concurrency; using more shards gives finer
restart checkpoints.  Resume with the same shard count after interruption.
The extra-edge search keeps a separate checkpoint for every root.  Final
outputs are written under `results/`.

An equivalent one-command invocation for the validated two-vCPU configuration
is:

```bash
python reproduce.py full --jobs 2 --shards 256 --solver-threads 1 \
  --nauty-directory .nauty
```

For a Slurm node, after cloning the repository and installing dependencies:

```bash
sbatch --cpus-per-task=32 --wrap='python reproduce.py full --jobs 32 --shards 256'
```

## Validated full reproduction

A complete run finished on 2 October 2026 at 17:15 UTC (3 October 2026 at
01:15 in Asia/Shanghai).  It used Ubuntu 26.04.1, two vCPUs, 8 GB of memory,
Python 3.14.4, NumPy 2.5.3, Z3 5.1.0.0, and MOSEK 11.2.4.  The elapsed time was
approximately 98 hours 11 minutes.  All reference comparisons passed:

- all 11,716,571 connected graphs of order ten were processed in 256 shards;
- the GHZ search returned the expected five graphs, with no unresolved cases
  and no failures among 2,266,016 weighted-Lovasz dual reconstructions;
- the obstruction search reproduced the expected thirteen local
  four-dimensional obstructions, with no unknown cases;
- the basic-graph generator produced 21,057 graphs in total, including 14,826
  graphs of order 18;
- the extra-edge search returned the unique expected CEG18 candidate; and
- the exact Gram analysis reproduced ranks `(4,4,4,4,6)` for the five GHZ
  graphs and rank/edge counts `(4,54,63)` for the CEG18 realization.

The complete machine-readable outputs, checkpoints, logs, and tested
environment record are retained for release as the manuscript's supplementary
reproduction package.  They are deliberately not committed to this compact
source repository.

## Expected final outputs

- `results/ghz/ghz_graphs.g6`: the five graph6 records in
  `expected/ghz_graphs.g6`;
- `results/obstructions/obstructions_d4.g6`: thirteen records;
- `results/basic_graphs/basic_graphs.g6`: 21,057 records;
- `results/basic_graphs/basic_graphs_n18.g6`: 14,826 records;
- `results/extra_edges/ceg18.g6`: the single CEG18 skeleton;
- `results/gram_analysis/ghz_contexts_and_grams.json`;
- `results/gram_analysis/ghz_vector_matrices.json`;
- `results/gram_analysis/ceg18_gram.json`.

The CEG18 program reconstructs the exact normalized Gram matrix and its nine
additional zero inner products.  A displayed matrix by itself does not prove
global uniqueness.  The unitary-uniqueness step uses the exact complex
parameter elimination of Yu and Oh (2011), as stated explicitly in the JSON
output; this keeps the computational claim aligned with the manuscript.
