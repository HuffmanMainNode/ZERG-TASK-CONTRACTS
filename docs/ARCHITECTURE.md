# Task Contract Architecture

## Purpose
Define a stable, machine-readable boundary between project intent and worker authority. The contract is consumed by orchestration and translated into runtime enforcement.

## Main objects
- Task contract: objective, scope, inputs, dependencies, permissions, budgets, outputs, acceptance, evidence, expiry, cancellation.
- Handoff: source/destination worker, prior state, completed work, artifacts, decisions, blockers, next actions, and evidence status.
- Validation result: schema and semantic findings with policy version.
- Dispatch binding: approved contract bound to worker, execution instance, workspace, and lease.

## Validation pipeline
Decode -> schema validate -> semantic validate -> authorize -> dependency/resource/workspace admission -> runtime enforcement -> result validation.

## Trust boundary
Contract data may itself be malicious or malformed. Validate before use. External content cannot modify granted permissions. A contract is a request/authorization record, not an enforcement mechanism.

## Permission semantics
Permissions must be explicit and narrow. Define read/write paths, allowed tools, process/network capabilities, secret handles, and approval-required operations. The adapter must reject capabilities it cannot enforce.

## Versioning
Schemas declare version and compatibility rules. Breaking field or semantic changes require a new major version or explicit migration. Producers and consumers report supported versions.

## Failure handling
Invalid, expired, unauthorized, over-budget, dependency-blocked, or cancelled contracts are not dispatched. Partial outputs remain pending. Retries create separate attempt records.

## Status
Schema and validation specification foundation. Runtime enforcement and conformance tests remain implementation work.