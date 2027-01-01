# Base Camp Rusty adapter

This adapter bridges the local task templates created by Rusty in HUFFMAN-LINUX-BASE-CAMP to the canonical ZERG Task Contracts JSON schema.

## Use

```bash
zerg-contract import-rusty tasks/research-task.toml --output tasks/research-task.contract.json
zerg-contract validate tasks/research-task.contract.json
```

The import command parses TOML using Python 3.11's standard-library `tomllib`, rejects unknown sections/fields and duplicate TOML keys, checks types and resource bounds, and validates the generated contract against the repository's version 0.1.0 JSON Schema before writing it.

## Mapping

| Rusty field | ZERG contract field |
|---|---|
| `task.id` | `task_id` |
| `task.title` | `title` |
| `task.objective` | `objective` |
| `execution.assigned_agent` | `worker_role` |
| `scope.workspace` | `inputs[]` workspace reference |
| `scope.authorized_targets` | `inputs[]` untrusted target references |
| `scope.allowed_paths` | `permissions.read_paths` |
| `scope.denied_paths` | `permissions.forbidden_paths` |
| `execution.max_runtime_seconds` | `resource_budget.max_runtime_seconds` |
| `execution.max_output_bytes` | `resource_budget.max_output_bytes` |
| `acceptance.checks` | `acceptance_criteria` |
| `acceptance.deliverables` | `outputs[]` |

## Conservative defaults

- `permissions.write_paths` is empty.
- Network policy is `deny`.
- Shell policy is `deny`.
- Secret access is `none`.
- Spawned children and cost budget are zero.
- Human approval is required.
- Tool grants are rejected until a separately reviewed tool-capability mapping exists.
- Allowed paths must be relative and remain inside the declared workspace.
- Windows drive paths, backslashes and parent traversal are rejected on every platform.
- Existing output files are never overwritten.

## Boundary

The adapter translates a configuration file and validates its shape. It does not execute the task, authorize the target, grant process capabilities, create a sandbox, or enforce filesystem/network restrictions at runtime. A runtime must independently enforce the resulting contract and produce verifiable evidence.
