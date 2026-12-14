# NX-BLIND-01 Timestamping and Preregistration Plan

**Status:** Preparation only. No protocol registration or timestamp proof has been created. Do not stamp a real mapping or prediction file until the owner approves the final run plan.

## 1. Recommended no-cost timestamp method: OpenTimestamps

OpenTimestamps is a timestamp-proof standard that anchors a file hash to the Bitcoin blockchain. Its public calendar services are described as free to use and do not require an account or API key. The browser stamper hashes the file locally; the calendar receives an opaque commitment rather than the file contents.

Official resources:
- Website and browser stamper/verifier: https://opentimestamps.org/
- Client installation and commands: https://github.com/opentimestamps/opentimestamps-client

### Command-line workflow

Install the client on a trusted computer:

```bash
python -m pip install opentimestamps-client
```

Create a timestamp proof for a file:

```bash
ots stamp path/to/file
```

This creates a companion `.ots` proof. Check its status:

```bash
ots verify path/to/file.ots
```

Calendar responses may initially be pending while the proof is anchored. Upgrade and verify again:

```bash
ots upgrade path/to/file.ots
ots verify path/to/file.ots
```

Do not treat a pending calendar response as a completed blockchain timestamp. Wait until verification reports a successful Bitcoin attestation. The client documentation notes that confirmation may take several hours. Preserve both the exact original file and its `.ots` proof; verification checks that the file still matches the committed digest.

### Browser workflow

The OpenTimestamps website also provides an in-browser stamper and verifier. It calculates the hash in the browser and offers a proof file. This is the simplest route on a phone or computer without a local Bitcoin node. For the sender, stamp the combined public commitment. Keep the prediction file private when stamping it. Download the proof and verify it before relying on it.

The command-line client documentation notes that full Bitcoin verification may require access to a local Bitcoin Core node (or another supported independent verification method). Do not assume the CLI verification command will work on every device. Use the browser verifier or arrange independent verification before the reveal.

### Privacy and limitations

- The calendar receives a digest, not the raw file contents, but timestamp metadata can reveal when related artifacts were created.
- Do not include names, credentials, private prompts, participant identifiers, or other unnecessary personal data in a file being timestamped.
- A timestamp proves that the committed bytes existed no later than the attested blockchain time. It does not prove who created the file, that the file is truthful, that the mapping was random, or that a receiver decoded anything.
- A timestamp on a digest manifest proves the manifest existed; a timestamp on the exact original file provides the clearest evidence that those exact bytes existed.
- Keep the exact file, digest, byte length, proof file, verification output, and UTC notes together in the audit record.

## 2. Where timestamps belong in NX-BLIND-01

### Before the first signal
1. Freeze the final experiment protocol and preregistration draft.
2. Compute and record SHA-256 digests for the exact frozen files.
3. Timestamp the protocol and analysis plan.
4. Follow the [operator guide](NX_BLIND_01_OPERATOR_GUIDE.md) to create the private schedule, mapping and combined public commitment.
5. Timestamp the exact `public-commitment.json` and verify the proof. Preserve an independent copy before training. Never publish the order seed, sender schedule, mapping or a bare mapping digest before lock.
6. Publish the frozen protocol information, public commitment (including the split seed and selected split) and approved proof reference before the first signal.

### Before mapping reveal
1. The receiver exports the complete 32-row prediction record.
2. Preserve the original prediction file and canonical JSON bytes.
3. Compute the prediction digest and byte length.
4. Timestamp the exact prediction file.
5. Wait until the timestamp proof verifies successfully.
6. Record the UTC lock time, digest, proof filename, and verification result in the lock receipt.
7. Only then reveal the private schedule and mapping to the auditor for replay against the pre-training commitment.

The receiver's prediction file must not contain the true held-out labels or private mapping.

## 3. Preregistration candidate: OSF Registries

OSF Registries is a candidate location for the final preregistration. OSF's current help documentation describes registrations as time-stamped, read-only records. It supports public registration or an embargo of up to four years; a DOI is assigned to a public registration. The OSF documentation also notes that the Registries service continues through its broader Projects transition.

Official guidance:
- https://help.osf.io/article/330-create-a-preregistration
- https://help.osf.io/article/770-registrations

Important: a submitted registration is a frozen record. A public registration cannot simply be changed back to private; withdrawal leaves a public record that it was withdrawn. Choose public release or embargo deliberately, check current OSF terms and interface, and do not submit until the protocol, analysis plan, consent language, and publication scope are final and approved.

## 4. Fallback and audit trail

If OpenTimestamps calendars are unavailable, stop and document the blocker. Do not silently substitute an ordinary local timestamp. A public Git commit or approved public hash receipt may provide a secondary human-readable record, but it should not be described as equivalent to a verified blockchain timestamp.

For each stamped artifact, record:
- exact filename and SHA-256 digest;
- canonical byte length where applicable;
- UTC time the stamp was requested;
- proof filename and proof status;
- UTC time of successful verification;
- tool/version and method used;
- any failure, retry, or deviation.

No timestamping service, OSF registration, or external publication has been activated by this draft.
