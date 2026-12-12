# NEURALEX Agent Isolation Threat Model

**Status:** Design checklist for offline harness development. This is not a claim that a prompt alone provides a secure sandbox.

## Security objective

Prevent the blind receiver from obtaining the sender's private mapping, answer key, private instructions, or any equivalent information before its predictions are locked. Preserve enough provenance to audit the boundary after the run.

## Protected assets

- Private sender mapping and answer key.
- Sender-only instructions and configuration.
- Receiver predictions before reveal.
- Unmodified raw signals and training/test labels.
- API credentials and private provider configuration.
- Confidential prompts, personal information, and non-public artifacts.

## Trust boundaries

1. **Sender boundary:** may access the mapping and construct signals.
2. **Transfer boundary:** exports only the permitted signal records and public task metadata.
3. **Receiver boundary:** may access task instructions, labeled training examples, and unlabeled held-out signals.
4. **Lock boundary:** freezes receiver outputs and records a cryptographic commitment before reveal.
5. **Reveal boundary:** releases the mapping only after successful lock verification.
6. **Auditor boundary:** checks provenance, leakage, controls, and scoring using stage-appropriate access.

A shared conversation, shared filesystem, shared process memory, or combined prompt containing both sender and receiver information violates the intended blind boundary.

## Threats and mitigations

| Threat | Example | Required mitigation |
|---|---|---|
| Prompt leakage | Sender's hidden mapping copied into receiver prompt | Separate role-specific prompt construction; allowlisted receiver packet |
| File leakage | Private mapping stored beside receiver inputs | Separate directories or storage scopes; explicit artifact allowlist |
| Environment leakage | Mapping passed through environment variables | Receiver process receives a minimal environment; never export secrets |
| Log leakage | Debug logs include private values | Redact secrets; audit logs and artifacts before publication |
| Filename/metadata leakage | Token names or file names encode the answer | Opaque identifiers; inspect metadata and paths |
| Shared context | One model session sees sender and receiver roles | Fresh isolated sessions/processes; no cross-role chat history |
| Tool leakage | Receiver has a tool that can read sender files | Least-privilege tools and filesystem permissions |
| Timing/side channel | Response timing exposes a hidden class | Measure and control timing; avoid exposing unnecessary metadata |
| Shared priors | Same-family models already know a convention | Cross-family replication and no-training/shuffled-label controls |
| Post-lock mutation | Predictions edited after answer-key reveal | Immutable lock receipt, hash verification, append-only corrections |

## Minimum receiver packet

The receiver may receive only:
- Run ID and protocol version.
- Task description and allowed output format.
- Labeled training examples.
- Unlabeled held-out signals.
- Necessary public model-independent metadata.

The receiver must not receive:
- Private mapping, answer key, or sender-only instructions.
- Test labels or scoring outcomes.
- Auditor-only notes.
- Environment variables, paths, filenames, or logs that reveal protected values.
- Hidden reasoning or private prompts from another model.

Use an explicit schema and reject unexpected top-level or nested fields. See `schemas/receiver-packet.schema.json`.

## Verification checklist

- [x] Synthetic NX-AI-01 receivers use separate OS processes and unprivileged UID.
- [x] Receiver packet is constructed from an explicit allowlist and validated against the runtime contract and JSON Schema.
- [x] Sender mapping and answer-key files are not mounted into the receiver container; the container receives only a read-only packet mount and separate output mount.
- [x] A private-file sentinel test verifies that a sender-side host path is not readable inside the receiver container.
- [ ] Model/provider/version and prompt/configuration hashes are recorded without storing credentials.
- [x] Synthetic receiver predictions are contract-validated and separately locked before reveal.
- [x] Both prediction locks are verified before decoder comparison and answer-key reveal.
- [x] No-training and shuffled-label controls are implemented and tested.
- [x] Cross-family replication and shared-prior limitations are included in the live-study draft.
- [x] Public project artifacts are reviewed for accidental private mappings and credentials; no live secrets are stored in the repository.

## Limitations

### Current NX-AI-01 synthetic boundary

The offline baseline runs each decoder in a separate Docker container as the unprivileged `nobody` UID/GID. The container has `--network none`, a read-only root filesystem, all capabilities dropped, no-new-privileges, bounded memory/CPU/process count, file-size and open-file limits, and a small private temporary tmpfs. Its only host mounts are a read-only input directory containing the receiver packet and a separate writable prediction-output directory. Sender mapping and answer key are never mounted. The resulting container image ID is recorded in run metadata.

This is stronger than a same-process or process-only boundary, but it is not a virtual machine or a guarantee against host-kernel or container-runtime vulnerabilities. The Docker daemon and host administrator remain trusted. Disk I/O throughput is not separately throttled, and the base image tag is not yet pinned by digest. The worker remains fixed, reviewed synthetic code; do not run arbitrary hostile receiver code or live hosted-model adapters in this harness.

A schema validates structure; it does not sandbox a model. A Python callback can access ambient process state unless it is executed in a separately constrained process. For stronger production use, pin and audit the base image digest, add storage I/O quotas, review daemon configuration and seccomp policy, and independently assess the container boundary. Document the exact boundary and image ID used in every run.

A schema validates structure; it does not sandbox a model. A Python callback can access ambient process state unless it is executed in a separately constrained process. For stronger isolation, use restricted mounts or a container, a private writable output mount, cgroup resource limits, minimal environment variables, network disabled by default, and a narrowly defined input/output channel. Document the actual boundary used in every run.

Never claim that an AI receiver was blind merely because its prompt omitted the mapping. Audit the full information path.
