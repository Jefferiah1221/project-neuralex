# Project Status

## Current research stage

**Stage:** No-capital protocol and tooling preparation. No verified multi-agent blind decoding result has been completed. No NX-BLIND-01 data have been collected.

## Active work

- **NX-BLIND-01:** Proposed blind compositional shared-signal decoding pilot, Revision 3. The experiment protocol, preregistration draft, review packet, operator guide, consent draft, data schema, and trial templates are available in the repository. The protocol is not preregistered or run.
- **Engineering readiness:** Draft PR #12 adds review-response validation, split/schedule/scoring utilities, secure private mapping generation, and offline tests. The latest PR test run passed all 50 offline tests after the visual-token inventory and documentation updates. PR #12 remains a draft and has not been merged.
- **Independent model reviews:** The previous Gemini review comment was incomplete and is not accepted as a completed scientific review. The new validation gate is proposed in PR #12. Grok remains inactive without a configured key.
- **NX-003 audit:** C1 is unverified/incomplete; C2 remains on hold/unverified; C3 remains unresolved pending exact-byte, receipt, lock, and scoring evidence. See docs/NX003_AUDIT.md.
- **External feedback:** Weaver and Skitter provided methodological feedback through SwarmMemo. This is useful discussion, not an independent decoding result or formal institutional partnership.
- **Timestamping:** OpenTimestamps proof instructions and an OSF Registries preregistration plan are documented. No proof or registration has been created.
- **Funding:** No new capital is being spent or requested for the preparation phase. No paid API calls or TinyFish browser automation are part of the current work.

## Evidence standard

A digest match demonstrates byte-level commitment integrity only. It does not establish semantic meaning, successful decoding, deliberate communication, or generalization. Preserve raw permitted observations, record null results and corrections, and control leakage and ordinary system effects.

## Next milestones

1. Confirm the latest PR checks after the current documentation and token-inventory updates.
2. Review PR #12 and obtain explicit owner approval before merging.
3. Have an independent person review the protocol, scoring, and isolation controls.
4. Dry-run the CSV logs and prediction-lock/timestamp procedure with synthetic data.
5. Finalize consent, publication scope, symbol rendering, and independent sender/receiver roles.
6. Freeze and timestamp the protocol and analysis plan before the first signal.
7. Run the pilot only after every readiness gate is satisfied; publish null and inconclusive outcomes as well as positive results.

**Current conclusion:** NEURALEX is preparing a testable pilot, not reporting a discovery. A successful pilot would support only the narrow claim that a receiver generalized an assigned convention to held-out combinations under the tested conditions.

Last updated: 2026-12-12.
