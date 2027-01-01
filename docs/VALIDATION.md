# Task Contract Validation and Enforcement

**Document status:** specification guidance  
**Applies to:** task-contract and handoff schema consumers  
**Schema family:** JSON Schema draft 2020-12 unless a schema declares otherwise

## 1. Validation pipeline

Validation is layered. A contract is not dispatchable merely because it parses.

1. **Decode:** reject invalid encoding, malformed JSON, duplicate keys where the parser can detect them, and oversized payloads.
2. **Schema validation:** validate the declared schema version and structural constraints.
3. **Semantic validation:** check cross-field consistency, task identity, dependencies, deadline ordering, budget values, output requirements, and permission policy.
4. **Admission validation:** confirm worker identity, role compatibility, dependency readiness, resource availability, workspace allocation, and human approval.
5. **Runtime enforcement:** translate permissions into filesystem, process, network, secret, and provider controls.
6. **Result validation:** verify returned artifacts, changed-file scope, required evidence, test outcomes, and acceptance criteria.

A successful earlier layer does not imply a later layer succeeded.

## 2. Mandatory rejection conditions

Reject or defer a contract when:
- schema version is unknown or unsupported;
- task identity or objective is missing;
- acceptance criteria are absent or non-testable for the requested work;
- required inputs or dependencies are unresolved;
- dependency graph contains a cycle;
- budget is missing where policy requires it, negative, malformed, or exceeds project policy;
- deadline or lease is invalid or already expired;
- permissions exceed the caller's authority;
- path scopes are ambiguous, non-canonical, or escape the assigned workspace;
- wildcard access is requested without an explicit policy grant;
- required runtime controls cannot be enforced;
- cancellation or expiry cannot revoke the task's execution authority.

The rejection record should identify the failed rule, policy version, relevant field path, and whether remediation is possible.

## 3. Permission enforcement

A task contract describes requested and granted capabilities. It does not enforce them. The orchestrator MUST map the approved contract to runtime controls. If the runtime cannot enforce a required restriction, the task MUST NOT be dispatched under the assumption that the restriction will be respected.

Filesystem scope must account for path normalization, symlinks, mount boundaries, case sensitivity, and platform-specific path rules. Network access must be denied by default where feasible and explicitly scoped when allowed. Secrets must be referenced through controlled handles and never embedded in the contract.

## 4. Handoff validation

A handoff must preserve:
- task ID and contract version;
- source and destination worker/execution instance;
- prior state and handoff reason;
- completed work and artifact references/digests;
- decisions and assumptions;
- blockers and unresolved questions;
- next actions and acceptance criteria;
- evidence state for every completion claim.

A handoff MUST NOT grant new permissions, erase a failed attempt, or promote unverified work to verified.

## 5. Required negative tests

Implementations should test malformed payloads, unknown schema versions, missing acceptance criteria, dependency cycles, expired leases, over-budget requests, permission escalation, path traversal, symlink escape, wildcard scopes, unsupported runtime controls, cancellation races, duplicate dispatch, partial handoffs, and contradictory evidence.

## 6. Validation report

Each validation run should record implementation version, schema version, test environment, command, test identifiers, result, exit status, and limitations. If no executable validation was run, state NOT_RUN. Do not report a schema as secure solely because it passes a validator.


## Worker capability declarations

Task Contract 0.2.0 may declare an optional unique list of required capability identifiers. This list is a dispatch-matching requirement, not an authorization grant. A worker's registered capability set must contain every required identifier before Hive may lease the task. The worker's capability declaration is an operator-provided claim; it is not proof of competence, trust, or permission to access a resource.

Adapters and the runtime policy layer remain responsible for checking whether a capability is actually available and authorized. Missing capabilities must result in the task remaining undispatched, not silent fallback to a general worker. Capability identifiers should be stable, namespaced strings such as language.test, repo.patch, or security.review.
