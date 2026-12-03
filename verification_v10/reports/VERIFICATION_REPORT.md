# Verification report: manuscript v10

Audited source: `mmphys_peres_complex_full_manuscript_v10.tex`.
SHA-256: `ca2d24a3e4f0b5df5777fdf5c7b074a37b41c7475bd9cb22294a5d87139b36ec`.
Audit date: 2026-11-17. The manuscript and supplied `KS_verify` directory were
not modified. This folder is a newly constructed reproducibility companion.

## Outcome

The independent computations support the paper's central mathematical results:
the five ten-ray graph–context templates, their complex rigidity and ranks,
the dimension-dependent lower bounds, and the single CEG18 equality case.
The proof implications and cited prerequisites are audited separately from
the executable computations. This is not a proof-assistant formalization or
a claim to have rerun every cited external theorem.

The manuscript is **not ready for an unqualified verification sign-off**.
Its stated CND root test and its search table disagree. There are also two
definition/edge-case issue groups. Those remain `issue` entries rather than
being hidden by the successful independent searches. The full executable
audit deliberately reports a failed manuscript-accounting check.
The 34-entry inventory contains 30 verified claim groups, three issue groups,
and one unverified historical-method claim. The latter does not leave the
independently computed classification unresolved.

The machine-readable claim inventory, checks, and current-run module list are
in `data/claim_inventory.json`, `results/summary.json`, and
`results/environment.json`. `verified` in the inventory distinguishes neither
formal proof from audited proof nor new computation from a checked citation;
the adjacent verification-method and evidence fields make those distinctions.

## Recomputed results

| Result | Independent evidence |
|---|---|
| Complete ten-vertex input universe | 3,808,699 graphs with maximum degree at most six; 3,974,406 with maximum degree exactly seven; 7,783,105 total |
| Global ten-ray classification | Every graph screened; 3,847,215 post-collision context families examined; 1,654 retained for symbolic follow-up; 1,649 exact rational PSD-separation certificates and exactly five positive families; no unresolved family or arithmetic overflow |
| Five displayed Gram systems | Exact Hermitian uniqueness, ranks `(4,4,4,4,6)`, positive noncollinear events, signed imaginary minors `(-4,4,4,-4,2)` |
| All minimal families on the five displayed graphs | 261 total: 124 inconsistent, 112 unique non-PSD, 20 affine infeasible, five feasible |
| Geometry and completion data | H1/H2 closures as H4 graph–context pairs, all asserted span identities and complement orthogonality |
| CEG18 | Rank four, nine complete contexts, 54 skeleton edges, 63 closure edges, all nine extra orthogonalities, and 54 edge-deletion coloring witnesses |
| Local obstructions | All 13 proved by generated exact plane-inference traces and separately replayed; graph6/proof label maps recorded |
| LBPC21 | Exact cyclotomic coordinates, seven six-contexts, 21 distinct rays, parity contradiction and correctly labeled CND-to-H5 |
| Basic-graph catalog | 21,057 nonempty skeletons through order 18; 14,826 order-18 roots; complete clique-augmentation generator |
| Independent equality search | 25,122 visited states; one uncolorable candidate, isomorphic to the CEG18 skeleton; complete branch replay and 68 node-bound exact theta certificates |

The global screen's early decisions are reproduced by rerunning its exact C++
program over the archived graph universe; individual expanded witnesses for
all millions of early decisions are not stored. All retained-family affine
certificates are stored and can be replayed after reconstructing their systems
from graph/context data. These are different verification layers, both needed.
All six retained-family replay checks passed, with exactly 1,654 reconstructed
decisions and zero failures. See `reports/ghz_audit.md` and
`results/global_ghz_replay.json`.

The extension trace covers every root and every admissible branch of the new
search. It does not purport to recover an unavailable historical transcript.
Generation completeness also uses the audited augmentation argument and
cross-checks against an independent small-graph universe; checking the
retained catalog alone would not prove completeness.

## Corrections required before publication

### 1. Search predicate and Table C1 accounting

At source line 881, the stated CND rule requires a residual to **contain** a
spanning H1–H4 template. Over the complete 14,826-root catalog it rejects
**13,928**, leaving **898**, not 1,024. The opposite, archived **embeds-into**
predicate rejects **13,802** and leaves **1,024**, exactly the table's values.
There are 126 distinguishing roots, individually recorded in
`results/root_cnd_directions.json`.

Both directions have target-relative necessity proofs, but they are different
tests. The new search uses both. Its root partition is 13,928 CND, 26 global
theta, 34 local theta, 837 expanded roots, and one CEG candidate. Eight further
local theta rejections occur below roots. Its full tree has 25,122 states,
not the historical 34,514. Different branch selection and duplicate handling
can change state counts, so the historical number is not independently
refuted merely by a different tree; its original transcript is unavailable.
The root-predicate mismatch itself is directly demonstrated.

Recommended action: describe the actual published implementation, replace
the entire accounting table with its internally consistent output, and link
the paper to this versioned code/data release. Do not silently replace only
one count. The independent run still yields exactly CEG18.

### 2. Empty local-theta instance

The local-theta statement/proof at lines 828–851 needs the convention
`theta(empty)=0` and a separate zero-context case. For a single K4 context,
deleting a closed neighborhood leaves an empty residual; the displayed
trace-one SDP and normalization by the context count do not apply literally.
The positive-target theorem and all exact search witnesses remain valid.

### 3. Definitions and deterministic feasibility

At line 132, a KS proof is not automatically a GHZ proof for **every** state
under the paper's strict positive-overlap definition. A state equal to a
context ray has zero overlap with its orthogonal context partners. State the
claim for a generic state with nonzero overlaps, or remove zero-probability
events explicitly.

At line 121, ordinary fractional edge/context LP constraints do not decide
deterministic feasibility. They always admit `f=1/d` on complete d-contexts.
Specify stable-set-polytope/distribution feasibility, or integer/SAT
feasibility. The implemented exact stable-transversal method is valid.

Also make the constraint-graph/nonfaithful convention explicit where the five
templates are first introduced: H1/H2 are not full physical orthogonality
graphs. Replace remaining red editorial placeholders before submission.

### 4. Exact global rejection method: unverified historical detail

At line 432, the manuscript says a positive-dimensional family is rejected
only by an exact negative quadratic witness. The independently completed
global run uses a more general rational PSD matrix certificate: for
`S(t)=S0+sum(t_k B_k)`, it verifies `Z>=0`, `Tr(Z S0)<0`, and
`Tr(Z B_k)=0` for every parameter. This excludes every PSD member exactly;
it need not supply a single parameter-independent negative vector. The early
screen also rejects exact zero/noninjective event configurations.

The manuscript's 20 vector witnesses on the five displayed graphs are fully
reproduced. Its corresponding claim about the entire historical global run
cannot be verified without the original witness archive. This is **not** a
claim that such vectors cannot exist. Broaden the described acceptance rules
to the exact certificates actually published here, or supply the historical
certificates. The five-template classification itself has no unresolved cases.

## Reproduction and confidence limits

From `verification_v10`, install the two requirements files and provide
`g++`, nauty `geng`, nauty development headers/library, and `pkg-config`:

```sh
python verify.py --census --global-ghz --uniqueness --strict
python code/replay_global_ghz.py
python -m unittest discover -s tests -v
python code/make_manifest.py --check
```

The complete recorded run has **98 passed checks and one failed claim check**;
the separate GHZ follow-up replay passes all six of its checks. The first
command is expected to exit **1**, specifically because the
manuscript CND accounting check fails. Inspect the individual checks, not
the exit code alone. Fresh output changes archived checksums; check the
delivered manifest before regenerating data, or use `--output` for a new run.
The separate GHZ replay requires only the core Python dependencies. Extension
replay needs igraph but no numerical SDP solver. Full installation details
and an extension replay command are in the top-level README.

All 71 verifier tests passed in the observed environment. They include
zero-pivot PSD cases, false/parameter-dependent witnesses, forged Gram data,
missing or repeated search records, false duplicate claims, incorrect theta
node bindings, overflow guards, and independent small-universe comparisons.
Numerical optimization is used only to discover rational certificates;
exact algebra controls every acceptance. Solver failure retains candidates.

A final independent code review also rechecked all 1,649 separators through
a different exact PSD routine, verified their traces and archive coverage,
and confirmed the source/input hashes; no additional blocking defect was
found. Running the core entry point from `/tmp` with a separate output folder
passed all 92 core checks, confirming that the caller's working directory is
not required to be this project. The archived full run was not overwritten.

The observed toolchain is recorded in `results/toolchain.json`. A clean
installation and an external author's reproduction remain release checks,
not completed actions. Primary citations were checked for their precise
hypotheses and complex-field applicability, not assumed from titles.

## Publication handoff

`code/`, `data/`, `tests/`, `results/`, `reports/`, and `docs/` are portable
within this folder. No Wolfram installation, original audit directory, or
network request is required to run the supplied calculations. Archive this
folder with its SHA-256 manifest after author review. Add author-approved
code/data licenses, contributor metadata, citation information and article/
archive identifiers. None were invented, and no external publication or
upload has been performed. See `docs/RELEASE_CHECKLIST.md`.
