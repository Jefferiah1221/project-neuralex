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
- [ ] Receiver packet is constructed from an allowlist, not by copying a sender object and deleting selected fields.
- [ ] No mapping or answer-key value appears in receiver inputs, prompts, filenames, environment, or logs.
- [x] Synthetic receiver workspace excludes sender-private artifacts; a private-file sentinel test checks access denial.
- [ ] Model/provider/version and prompt/configuration hashes are recorded without storing credentials.
- [x] Synthetic receiver predictions are contract-validated and separately locked before reveal.
- [ ] Lock receipt and prediction bytes are independently verified.
- [ ] A no-training control and a shuffled-label control are planned.
- [ ] Cross-family replication is considered and shared-prior limitations are reported.
- [ ] Public artifacts are reviewed for secrets, private mappings, and personal data.

## Limitations

### Current NX-AI-01 synthetic boundary

The offline baseline uses a separate process under the unprivileged `nobody` UID, a fresh Linux network namespace, a minimal environment, a receiver-owned temporary directory, read-only receiver input/runtime files, and process resource limits. The sender mapping and answer key remain in a separate caller-owned mode-0700 directory. Tests probe private-file access and validate the receiver output contract.

This is not a complete container or hostile-code sandbox. There is no mount namespace, chroot, filesystem remount confinement, or cgroup quota. Other world-readable host files remain readable, and the unprivileged worker can write to other paths permitted to `nobody`. The worker is fixed trusted repository code. These protections must not be presented as safe for arbitrary untrusted receiver code or live hosted-model adapters.

A schema validates structure; it does not sandbox a model. A Python callback can access ambient process state unless it is executed in a separately constrained process. For stronger isolation, use restricted mounts or a container, a private writable output mount, cgroup resource limits, minimal environment variables, network disabled by default, and a narrowly defined input/output channel. Document the actual boundary used in every run.

Never claim that an AI receiver was blind merely because its prompt omitted the mapping. Audit the full information path.
