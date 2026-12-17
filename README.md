# Zerg Task Contracts

**Machine-readable work agreements for bounded multi-agent engineering.**  
Primary concern: define what a worker may do, what it must return, and how its result can be accepted.

## Abstract

A task contract is the enforceable boundary between a project objective and a worker's authority. It packages task identity, context, dependencies, allowed operations, prohibited operations, resource budgets, expected outputs, acceptance criteria, evidence requirements, cancellation, and escalation.

Contracts are intended to be runtime-neutral. Adapters translate them into provider-specific tool scopes and operating-system controls. A JSON document alone does not restrict a process.

## Contract lifecycle

1. Author the task from approved project intent.
2. Validate syntax and semantic policy.
3. Resolve repository, branch, dependency, and workspace references.
4. Evaluate permission and resource admission.
5. Bind the contract to a worker/execution instance.
6. Record dispatch and lease metadata.
7. Receive output, evidence, or blocker.
8. Validate output against acceptance criteria.
9. Accept, reject, request revision, or escalate.
10. Preserve contract and handoff history.

## Core contract domains

| Domain | Required design question |
|---|---|
| Identity | Which project, task, worker, and execution instance? |
| Objective | What exact outcome is requested? |
| Context | Which files, facts, and versions are authoritative? |
| Scope | Which paths, tools, commands, and network actions are allowed? |
| Constraints | What is prohibited or requires approval? |
| Dependencies | What must be complete before dispatch? |
| Resources | What are the limits for time, tokens, cost, CPU, memory, and retries? |
| Outputs | Which artifacts and formats must be returned? |
| Acceptance | What observable criteria determine pass/fail? |
| Evidence | Which logs, diffs, tests, and provenance records are required? |
| Recovery | What checkpoint and handoff data must survive interruption? |

## Repository layout

- `schemas/task-contract.schema.json`: task contract JSON Schema.
- `schemas/handoff.schema.json`: structured handoff schema.
- `examples/task-contract.example.json`: synthetic example.
- `docs/VALIDATION.md`: validation, semantic checks, and enforcement boundary.

## Security invariants

- Deny by default; grant only named capabilities.
- Workers cannot edit their own permissions or budgets.
- Path scopes must be canonicalized before enforcement.
- Tool names and arguments must be checked by the adapter.
- External content must not override the contract.
- Secrets are referenced through scoped handles, never embedded.
- Cancellation and expiry invalidate further dispatch authority.
- Output is pending until acceptance gates complete.

## Validation layers

1. JSON Schema: structure and field constraints.
2. Semantic validation: cross-field consistency and policy.
3. Admission: permissions, dependencies, budgets, and identity.
4. Runtime enforcement: filesystem, process, network, and secret boundaries.
5. Result validation: artifacts, tests, review, and acceptance.

Passing layer 1 does not imply passing layers 2-5.

## Example contract flow

A reviewer task might receive read-only access to a patch and test instructions, no write permission, a fixed deadline, and required findings with file/line references. A code worker might receive write access only to assigned paths in an isolated workspace, no secret access, and an acceptance test suite. The two contracts are different because the roles and risk are different.

## Failure semantics

Invalid, expired, over-budget, unauthorized, dependency-blocked, cancelled, or incomplete tasks must produce explicit non-success outcomes. Retries require a bounded policy and must preserve attempt lineage.

## Current status

Initial schema drafts and examples. Runtime enforcement, compatibility tests, fuzzing, and a conformance suite remain separate implementation work. Do not treat schema validation as a sandbox or security certification.

## Machine-readable interfaces and examples

- [Task contract schema](schemas/task-contract.schema.json).
- [Handoff schema](schemas/handoff.schema.json).
- [Task contract example](examples/task-contract.example.json).
- [Handoff example](examples/handoff.example.json).
- [Validation and enforcement specification](docs/VALIDATION.md).
- [Repository descriptor](zerg-repository.json), [agent contract](AGENTS.md), and [LLM index](llms.txt).

Schema validation is only the first layer. Semantic policy, admission, runtime enforcement, and result verification remain separate.
