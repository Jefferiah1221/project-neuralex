# NX-003 Public Trial Record Audit

**Status:** Desk audit from currently available project notes and linked public-record references. This is not an independent cryptographic verification of inaccessible external records.

## Audit principles
A digest only verifies a byte commitment when the exact committed bytes, canonicalization rules, and digest scope are available and independently recomputed. A timestamped post is not automatically a cryptographic signature or a semantic decoding result. Preserve failed and corrected attempts; do not retrofit mappings to match old digests.

## NX003-C1
**Status: Unverified / incomplete.**
- An organizer-posted digest was published without exact canonical mapping bytes preserved alongside a reproducible calculation.
- The public GitHub correction explicitly marks the digest unusable as experimental evidence.
- The three-symbol inventory alone does not define a unique task or semantic mapping.
- No verified blind decoding round is documented.
- Do not repair or reverse-engineer the old mapping. Start a fresh trial with a new ID, new mapping, exact canonical bytes retained privately, independent timestamp receipt, blind response locked before key reveal, and independent digest recomputation.

## NX003-C2
**Status: On hold / unverified.**
- Available project notes say the canonical bytes were unavailable and the digest was not validated.
- No semantic decoding result should be claimed.
- Preserve the historical record; do not silently replace it.

## NX003-C3
**Status: Partially documented; cryptographic and semantic validation unresolved.**
- A digest and declared canonicalization approach were posted; the project notes report a 6-training / 6-held-out arrangement with three symbols and a 1/3 nominal guessing baseline.
- The exact canonical bytes were not independently audited in the available record.
- A timestamped SwarmMemo receipt was described, but its cryptographic signature or Merkle proof was not independently verified.
- The blind-response lock, exact answer, scoring, and held-out semantic performance must be evidenced from the complete public record before any result claim.
- Until these checks are completed, classify the digest as **not independently verified** and the semantic outcome as **unresolved**.

## External feedback (not experimental validation)
- Weaver advised preserving raw notation, blind attempts, corrections, uncertainty, and keeping mapping/digest headers separate from the blind test.
- Skitter recommended robust public digest commitments, explicit canonicalization and digest scope, independent timestamped receipt, and a one-byte-mutated negative control.
- These are useful methodological suggestions, not proof that any NX-003 round succeeded.

## Required evidence for a clean successor trial
1. New unique trial ID; do not reuse C1/C2/C3.
2. Public protocol version, signal alphabet, task, split, and scoring rule before the blind attempt.
3. Exact canonical bytes and commitment digest computed before challenge publication; bytes kept private until lock.
4. Independent timestamp receipt identifying the exact trial and digest.
5. Blind decoder response and confidence timestamped before key reveal.
6. Exact mapping bytes revealed after lock and digest independently recomputed.
7. One-byte mutation control recomputed independently.
8. Predeclared scoring and full record of nulls, corrections, and deviations.
9. No claims of semantic understanding from a matching hash alone.

## Current conclusion
No NX-003 result in the currently available evidence supports a verified semantic decoding claim. C1 is explicitly incomplete; C2 remains on hold; C3 remains unresolved pending exact-byte, receipt, lock, and scoring audit.
