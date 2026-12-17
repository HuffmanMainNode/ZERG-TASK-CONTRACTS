# Zerg Task Contracts

Machine-readable work agreements for multi-agent engineering.

A task contract is the boundary between an objective and a worker's authority. It declares the assignment, context, permissions, resources, outputs, and evidence required for acceptance.

## Principles

- Least privilege by default.
- Explicit inputs and outputs.
- Bounded file and tool scopes.
- Declared dependencies and conflicts.
- Machine-checkable budgets and deadlines.
- Cancellation and escalation are first-class.
- Testable acceptance criteria.
- Workers cannot grant themselves permissions.

## Contents

- `schemas/task-contract.schema.json`: JSON Schema draft.
- `schemas/handoff.schema.json`: worker handoff structure.
- `examples/task-contract.example.json`: illustrative contract.
- `docs/VALIDATION.md`: validation and security requirements.

Schema validation does not itself enforce OS permissions. The runtime must independently enforce filesystem, process, network, and secret boundaries.

## Status

Initial schema draft. Validate against a JSON Schema implementation and run compatibility tests before calling it stable.