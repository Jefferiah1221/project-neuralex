# Grok Free Chat — Independent NEURALEX Review Prompt

Use Grok's ordinary free chat interface at https://grok.com/ . Do not use the xAI API, Grok Build paid features, or any paid subscription. This prompt is for a manual, user-initiated review. Free-chat quotas and features can change; if the account requests payment or an upgrade, stop.

## Exact review targets

Review these exact source revisions. If you cannot access a revision or its files, state that limitation and do not pretend you reviewed them.

- Main: `a54d60813c4dc5229cad694bd3a5d5192f7dead8`
- PR #13, branch `docs/copilot-agent-guidance`: `782c1696877493ab6a5e10427313683dd445103a`
- PR #14, branch `research/nx-blind-01-synthetic-dry-run`: `6e165c16019a90f138616a6a78184e810526f5c2`
- PR #15, branch `fix/nx-blind-prediction-lock-coverage`: `cc5b9bab54c7977906dc81d33f3961fe8382c1cc`

Repository: https://github.com/Jefferiah1221/project-neuralex

If repository browsing is available, inspect source and diffs at those revisions. If not, ask for specific files or use the linked PRs. Do not invent source access. Do not edit files, launch agents, call APIs, publish, or merge.

## Review scope

### PR #13 — AI-first architecture and NX-AI-01

Inspect architecture, threat model, preregistration draft, JSON Schemas, `tools/nx_ai_lab.py`, `tools/nx_ai_isolation.py`, `tools/nx_ai_receiver_worker.py`, `tools/Dockerfile.nx-ai-receiver`, tests, and `.github/workflows/three-agent-review.yml`.

Challenge the Docker boundary: `--network none`, read-only root, exact input/output mounts, unprivileged UID/GID, dropped capabilities, no-new-privileges, tmpfs, resource limits, output validation, cleanup, and image provenance. Identify ways sender mapping, answer key, environment variables, or host files could leak. Consider host-kernel and Docker-daemon trust, missing storage I/O quotas, and unpinned base-image digest.

Assess decoder independence honestly: they are different algorithms but exploit the same designed synthetic convention. Their agreement is not independent scientific replication or AI discovery.

### PR #14 — NX-BLIND-01 synthetic rehearsal

Inspect `scripts/nx_blind_01_dry_run.py`, tests, and documentation. Verify split generation, graph structure, balance, mapping commitment, lock/reveal, and scoring. The synthetic oracle knows the mapping; perfect synthetic decoding is expected and is not evidence of emergent communication.

### PR #15 — prediction-lock hardening

Inspect `tools/lock_predictions.py`, `tools/generate_nx_blind_mapping.py`, `tools/export_expected_signals.py`, tests, and operator guide. Check exact TST-01..TST-32 coverage, expected-signal matching, CSV header allowlisting, mapping secrecy, private parent directories, path traversal/symlinks, cleanup, and CLI bypasses.

### Main protocol and statistics

Inspect the main NX-BLIND-01 protocol and independently reproduce:
- Claimed 72 qualifying splits and graph degree/connectivity.
- Token role/value identifiability from the training graph.
- Four-repeat plurality chance calculation with ties counted incorrect.
- Training/test counts, AB/BA balance, and possible trial-level pseudoreplication.
- Commitment canonicalization, hash scope, lock/reveal timing, and leakage paths.

## Required report

Return these sections:
1. **Verdict:** GO / REVISE / STOP separately for offline rehearsal, live AI experiment readiness, and publication claims.
2. **Critical / major / minor issues:** exact file, function, and line/section.
3. **Calculations and derivations:** arithmetic, assumptions, and reproducible method.
4. **Tests actually performed:** exact commands/results; say clearly if none were run.
5. **Edits recommended:** minimal, actionable corrections.
6. **Remaining uncertainty:** what repository evidence cannot establish.

Be adversarial and evidence-driven. Distinguish designed code from emergent conventions, a software control from proof it works, and observations from interpretation. Do not infer hidden model states, consciousness, or intent. Do not request private prompts, credentials, hidden reasoning, or confidential data.