# Contract Validation and Security

Validate contracts before dispatch and again when results return.

Reject unknown versions, missing acceptance criteria, negative or absent budgets, dependency cycles, output paths escaping the workspace, wildcard write scopes without explicit policy, and permissions outside project policy.

A contract is a declaration, not an enforcement mechanism. The orchestrator validates semantics; the runtime enforces actual operating-system and provider boundaries. Treat all inputs as untrusted until provenance and integrity are checked.

## Handoff requirements

A handoff preserves task ID, source and destination worker, state, completed work, artifact references and digests, decisions, blockers, next actions, and unresolved questions. A handoff must not upgrade permissions or silently convert unverified work into verified work.