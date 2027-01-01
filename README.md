# Zerg Task Contracts

**Machine-readable work agreements and executable validation for bounded multi-agent engineering.**  
Primary concern: define what a worker may do, what it must return, and how its result can be accepted.

## Abstract

A task contract is the enforceable boundary between a project objective and a worker's authority. It packages task identity, context, dependencies, allowed operations, prohibited operations, resource budgets, expected outputs, acceptance criteria, evidence requirements, cancellation, and escalation.

Contracts are runtime-neutral. Adapters translate them into provider-specific tool scopes and operating-system controls. A JSON document alone does not restrict a process.

## Executable tooling

Install from this repository:

```bash
python -m pip install .
zerg-contract --help
```

Validate a contract:

```bash
zerg-contract validate examples/task-contract.example.json

# Convert a Base Camp Rusty TOML task into a validated ZERG contract
zerg-contract import-rusty tasks/research-task.toml --output tasks/research-task.contract.json
zerg-contract validate tasks/research-task.contract.json
```

The validator selects the schema from `contract_version`. Use `--schema PATH` to explicitly select a schema.

Check two task contracts before concurrent dispatch:

```bash
zerg-contract check-conflicts task-a.json task-b.json --root /path/to/repository
```

The conflict checker rejects absolute paths, traversal, Windows drive paths, symlink escapes, identical write paths, and parent/child write overlaps. It resolves in-root symlink aliases before comparison.

The validator rejects invalid UTF-8, malformed JSON, duplicate object keys, documents over 1 MiB, unsupported contract versions, invalid Draft 2020-12 schemas, and schema violations. Exit code 0 means the requested check passed; non-zero means rejection or invalid input.

## Base Camp Rusty adapter

`zerg-contract import-rusty` imports the strict task TOML emitted by HUFFMAN-LINUX-BASE-CAMP Rusty and validates the resulting JSON against the ZERG 0.1.0 schema before writing it. The adapter preserves task identity, objective, worker role, workspace/target references, allowed read paths, forbidden paths, acceptance criteria, deliverables and runtime/output budgets.

The adapter is deliberately conservative: it emits no write-path grants, network access, shell access, or secret references; it requires human approval; it rejects non-empty tool grants rather than silently dropping them; and it refuses to overwrite an existing output. This is a format adapter, not an executor or sandbox. Runtime enforcement remains the responsibility of the accepting worker/runtime.

See [Rusty adapter mapping and limits](docs/RUSTY-ADAPTER.md).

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
| Identity | Which project, task, and execution instance? |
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

## Schema versions

- `0.1.0`: existing contract format retained for compatibility.
- `0.2.0`: runtime-oriented format with explicit adapter, read/write/forbidden paths, network policy, budgets, structured verification-gate argv, and optional required worker capability identifiers. Hive checks that a worker's declared capability set contains all requirements before leasing; declarations are not proof of competence or authorization.

Unknown versions are rejected. Schema migration is explicit; the validator does not silently rewrite contracts.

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

## Failure semantics

Invalid, expired, over-budget, unauthorized, dependency-blocked, cancelled, or incomplete tasks must produce explicit non-success outcomes. Retries require a bounded policy and must preserve attempt lineage.

## Verification receipts

The canonical Ed25519 VerificationReceipt schema is available at [schemas/verification-receipt.schema.json](schemas/verification-receipt.schema.json). Validate a receipt structurally with:

```bash
zerg-contract validate-receipt receipt.json
```

Schema validation does not verify the Ed25519 signature or establish that the verifier is trusted. Signature and trust-key verification are performed by the accepting runtime. The fixture under tests/fixtures is schema-valid only and deliberately does not contain a cryptographically valid signature.

## Current implementation status

The `zerg-contract` CLI now provides strict JSON/schema validation, duplicate-key rejection, receipt-schema validation, write-conflict analysis, and a Base Camp Rusty TOML import adapter. The adapter validates Rusty task sections and fields, rejects unsafe path/network/tool settings, emits a conservative ZERG JSON contract, validates it against the canonical schema, and refuses to overwrite existing output.

Hosted validation passed on exact commit `d8d323519dc7ea49e871fb3d0b4e726843277375` ([test run 53095835012](https://github.com/HuffmanMainNode/ZERG-TASK-CONTRACTS/actions/runs/53095835012)). The independent package workflow also passed, building and installing the wheel and uploading source/wheel/SBOM/checksums ([run 53095835061](https://github.com/HuffmanMainNode/ZERG-TASK-CONTRACTS/actions/runs/53095835061)).

The CLI remains a contract-validation and pre-dispatch analysis tool. It is not an OS sandbox, runtime scheduler, permission enforcement engine, or independent result verifier. The Rusty adapter is a format bridge, not execution authority. Those controls remain separate implementation work.

## Machine-readable interfaces and examples

- [Task contract schema](schemas/task-contract.schema.json).
- [Handoff schema](schemas/handoff.schema.json).
- [Task contract example](examples/task-contract.example.json).
- [Handoff example](examples/handoff.example.json).
- [Validation and enforcement specification](docs/VALIDATION.md).
- [Repository descriptor](zerg-repository.json), [agent contract](AGENTS.md), and [LLM index](llms.txt).

Schema validation is only the first layer. Semantic policy, admission, runtime enforcement, and result verification remain separate.


## Portable write-path policy

The conflict checker rejects traversal, absolute/drive paths, alternate data streams, Windows reserved device names, and trailing-dot/space aliases. It compares normalized Unicode path components case-insensitively to prevent false disjointness on case-insensitive filesystems. This is intentionally conservative on Linux as well. This remains pre-dispatch analysis, not an OS authorization boundary; execution-time enforcement is still required.
