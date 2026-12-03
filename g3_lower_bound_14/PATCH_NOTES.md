# Maintained checker validation patch

The original supplied ZIP is retained byte-for-byte locally, outside GitHub.
It contains a manuscript excerpt, which is excluded from this code-only release.
`SHA256SUMS.original` records its original 20-file checksum list for provenance;
it is not the acceptance list for the current distribution. The present
extracted copy has one mathematical checker source patched:
`g3/certificates.py`; the current `SHA256SUMS` identifies the maintained files.

The original checker accepted the malformed tag `['distinct', 0, 0]` as a
strictly positive squared distance, and could therefore accept a fabricated
zero-equals-zero exclusion. None of the 608 supplied rational certificates has
this tag defect: all 6,497 stored terms were scanned and their event indices
and distinctness conditions were valid.

The patch validates tag arity, integer event-index bounds, different indices
for distinct-event and slack rows, the required unmarked orthogonality edge
for slack rows, the cut-vector dimension, and exact finite rational parsing.
Malformed tags or multipliers are explicitly rejected. The valid certificate
identities, positivity requirements, data files, enumerators and geometric
checks are unchanged. Unexpected programming errors are not swallowed.

The audit regression replays all 608 stored rational certificates and tests
constructed invalid tags and coefficients. The integrating release report
records its actual result and the full geometry replay separately. This patch
does not turn a partial enumeration into a complete one or claim existence at
fourteen events.

The code-only distribution also updates README navigation and regenerates the
current checksum list. No candidate data, exact certificates or enumeration
algorithms are changed by excluding the manuscript excerpt.
