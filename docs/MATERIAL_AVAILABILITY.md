# Availability of code and data

The [preprint](https://arxiv.org/html/2612.27917v1) describes two
three-dimensional bounds. The **GHZ** search through 13 events is included
here. The complete **KS** search through 24 rays is distributed separately
because of its size.

## What is included

| Result | Materials |
|---|---|
| Ten-event GHZ classification | [Enumeration and exact dual witnesses](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/ten_event_audit/), [Gram data](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/gram_witnesses/) and a [separate retained-family study](../verification_v10/) |
| Three-dimensional GHZ bound $g_3 \ge 14$ | [Both generators, full candidate lists and exact exclusions](../g3_lower_bound_14/) · [Checked ZIP](../g3_lower_bound_14_checked.zip) |
| Three-dimensional KS bound $m_3 \ge 25$ | [Search specifications](../RECONSTRUCTION.txt), [census totals](../theory_core/README.md), [acceptance criteria](../CERTIFICATE_FORMAT.txt) and the [standalone degree-four replay](../ks3_b2_degree4/) |
| Earlier KS bound $m_3 \ge 19$ | [Original ZIP](../ks3-independent-review.zip) and [extracted copy](../legacy_ks3_independent_review/). The [cross-check instructions](../legacy_ks3_independent_review/reference/README.txt) explain how to generate the three required output files. |
| Four-dimensional CEG18 result | [Generator, catalogue, extension trace and checker](../four/) · [Compact ZIP](../ks_v12_small_verification.zip) |
| Five-dimensional lower bound | [Shared exact factors](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/gram_witnesses/templates.json) and the completion argument in Appendix D |
| Six-dimensional LBPC21 result | [Search sources, terminal records, certificates and ray coordinates](../lbpc21_dimension6_uniqueness/lbpc21_reproducibility/) |

## Requesting the full KS search archive

Contact the corresponding author, Zhen-Peng Xu, using the contact details
in the [paper](https://arxiv.org/pdf/2612.27917). Identify the part of
Appendix B needed for verification. The separate archive covers the full
search outputs, SAT files, geometric certificates, symmetry reductions and
validation records. In particular, the ten degree-cap-five witnesses included
here do not verify the 7,089 SAT proofs.

## Provenance

[Source inventories](../source_archives.json) record the original hashes of
four input archives and the paths of the 194 files distributed from them.
The [GHZ3 inventory](../g3_source_archive.json) records the original and
maintained packages. The [validation notes](GHZ3_VERIFICATION.md) describe
the input-domain check added to the GHZ3 verifier. The
[B.2 replay](../ks3_b2_degree4/README.md) supplies its own inputs and expected
outputs. Historical counts, reports and code are labelled by their original
versions. See [the evidence map](CLAIM_MAP.md) for comparison with the paper.

The [root SHA-256 manifest](../SHA256SUMS.release) describes the current tree.
Where a distributed report or manifest differs from its original archive
entry, the source inventory gives the distributed digest as well.
