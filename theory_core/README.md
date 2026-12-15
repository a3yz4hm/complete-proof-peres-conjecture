# Three-dimensional census and reproduction pointers

`census_claims_v12.json` records the numerical claims and source SHA-256 of
the supplied v12 manuscript. Manuscript excerpt files are kept outside GitHub.
Search domains and reconstruction commands are in [RECONSTRUCTION.txt](../RECONSTRUCTION.txt).

For the current Appendix B.2, see the [independent replay](../ks3_b2_degree4/README.md)
and its [census](../ks3_b2_degree4/results/census.tsv). With the degree capped
at four, 6,548 of the 7,093 skeletons have a universal stable transversal.
A uniform edge search rules out uncolorable completions for the remaining 545.
The v12 JSON preserves the historical split of those 545 cases into 543 SAT
proofs and two separate cases. The new search does not use those proofs.

The large **m3 >= 25** computational archive is distributed separately because
of its size and is available from the authors on request. It covers the
order-23/order-24 outputs, 7,632 SAT proofs (7,089+543), 91 through-order-23
terminal identities, 1,996 high-degree terminal class certificates and
validation records. The v12 counts describe that archive. Only the subset
identified above and the 10 universal witnesses for degree cap five were
rechecked here.

The complete GHZ3 computational package is included at
[g3_lower_bound_14](../g3_lower_bound_14/README.md) and in its
[checked ZIP](../g3_lower_bound_14_checked.zip). Both enumerations were rerun
through order 13; marked-graph multisets agree, the filtered counts are
(4,144,3732), and all 4,429 larger-list candidates were exactly excluded.
See [GHZ3_VERIFICATION.md](../docs/GHZ3_VERIFICATION.md). The original full
ZIP, which includes a manuscript excerpt, is kept locally outside GitHub.

The complete earlier **m3 >= 19** computational packet is retained as
[ks3-independent-review.zip](../ks3-independent-review.zip) and its extracted
[directory](../legacy_ks3_independent_review/START_HERE.txt). Its selected
terminal gives the exact contradiction `2 p_11 = -1`; the top-level checker
replays that terminal, not the full earlier census.

For a faithful full orthogonality graph of distinct rays over C, edges mean
orthogonality and the exact Gram rank is three once a complete triangle is
present. Intermediate constraint graphs may allow non-faithful representations
over C of Gram rank at most three. Acceptance rules are in
[CERTIFICATE_FORMAT.txt](../CERTIFICATE_FORMAT.txt).
