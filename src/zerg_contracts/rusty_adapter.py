"""Strict adapter from Base Camp Rusty TOML tasks to ZERG contracts."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any

from .validation import ContractError, SCHEMA_BY_VERSION, validate_document

MAX_RUSTY_TASK_BYTES = 1_048_576
MAX_RUNTIME_SECONDS = 86_400
MAX_OUTPUT_BYTES = 10_485_760

SECTION_KEYS = {
    "task": {"id", "title", "objective", "status"},
    "scope": {
        "workspace",
        "allowed_paths",
        "denied_paths",
        "authorized_targets",
        "network",
    },
    "execution": {
        "assigned_agent",
        "allowed_tools",
        "max_runtime_seconds",
        "max_output_bytes",
        "human_approval_required",
    },
    "acceptance": {"checks", "deliverables"},
}


def _read_toml(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    try:
        metadata = source.lstat()
        if source.is_symlink() or not source.is_file():
            raise ContractError("Rusty task must be a regular file, not a symlink")
        if metadata.st_size > MAX_RUSTY_TASK_BYTES:
            raise ContractError("Rusty task exceeds the 1 MiB size limit")
        raw = source.read_bytes()
    except OSError as exc:
        raise ContractError(f"cannot read Rusty task {source}: {exc}") from exc
    if len(raw) > MAX_RUSTY_TASK_BYTES:
        raise ContractError("Rusty task exceeds the 1 MiB size limit")
    try:
        document = tomllib.loads(raw.decode("utf-8", errors="strict"))
    except UnicodeDecodeError as exc:
        raise ContractError("Rusty task must be valid UTF-8") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ContractError(f"invalid Rusty TOML: {exc}") from exc
    if not isinstance(document, dict):
        raise ContractError("Rusty task root must be a TOML table")
    if set(document) != set(SECTION_KEYS):
        missing = sorted(set(SECTION_KEYS) - set(document))
        unknown = sorted(set(document) - set(SECTION_KEYS))
        raise ContractError(f"Rusty task sections mismatch; missing={missing}, unknown={unknown}")
    for section_name, allowed in SECTION_KEYS.items():
        section = document[section_name]
        if not isinstance(section, dict):
            raise ContractError(f"[{section_name}] must be a table")
        unknown = sorted(set(section) - allowed)
        missing = sorted(allowed - set(section))
        if unknown or missing:
            raise ContractError(
                f"[{section_name}] fields mismatch; missing={missing}, unknown={unknown}"
            )
    return document


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{field} must be a non-empty string")
    return value


def _string_list(value: Any, field: str, *, allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ContractError(f"{field} must be an array of non-empty strings")
    if not allow_empty and not value:
        raise ContractError(f"{field} must not be empty")
    return value


def _safe_relative(value: str) -> PurePosixPath:
    if (
        not value
        or value.startswith("~")
        or value.startswith("/")
        or "\\" in value
        or ":" in value
    ):
        raise ContractError(f"unsafe relative path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ContractError(f"unsafe relative path: {value!r}")
    return path


def _inside_workspace(workspace: PurePosixPath, candidate: PurePosixPath) -> bool:
    return candidate.parts[: len(workspace.parts)] == workspace.parts


def build_rusty_contract(source: str | Path) -> dict[str, Any]:
    document = _read_toml(source)
    task = document["task"]
    scope = document["scope"]
    execution = document["execution"]
    acceptance = document["acceptance"]

    task_id = _string(task["id"], "task.id")
    title = _string(task["title"], "task.title")
    objective = _string(task["objective"], "task.objective")
    _string(task["status"], "task.status")

    workspace_text = _string(scope["workspace"], "scope.workspace")
    workspace = _safe_relative(workspace_text)
    allowed_paths = _string_list(
        scope["allowed_paths"], "scope.allowed_paths", allow_empty=False
    )
    for item in allowed_paths:
        if not _inside_workspace(workspace, _safe_relative(item)):
            raise ContractError(
                f"allowed path {item!r} is outside workspace {workspace_text!r}"
            )
    denied_paths = _string_list(scope["denied_paths"], "scope.denied_paths")
    authorized_targets = _string_list(
        scope["authorized_targets"], "scope.authorized_targets"
    )
    if type(scope["network"]) is not bool or scope["network"]:
        raise ContractError("Rusty task network access must remain disabled")

    worker_role = _string(execution["assigned_agent"], "execution.assigned_agent")
    allowed_tools = _string_list(execution["allowed_tools"], "execution.allowed_tools")
    if allowed_tools:
        raise ContractError(
            "Rusty-to-ZERG adapter currently supports no shell/tool grants; "
            "remove allowed_tools or add a separately reviewed tool policy"
        )
    runtime = execution["max_runtime_seconds"]
    output_bytes = execution["max_output_bytes"]
    if type(runtime) is not int or not 1 <= runtime <= MAX_RUNTIME_SECONDS:
        raise ContractError("execution.max_runtime_seconds is outside supported bounds")
    if type(output_bytes) is not int or not 1 <= output_bytes <= MAX_OUTPUT_BYTES:
        raise ContractError("execution.max_output_bytes is outside supported bounds")
    if type(execution["human_approval_required"]) is not bool or not execution[
        "human_approval_required"
    ]:
        raise ContractError("human approval must remain required")

    checks = _string_list(acceptance["checks"], "acceptance.checks", allow_empty=False)
    deliverables = _string_list(
        acceptance["deliverables"], "acceptance.deliverables", allow_empty=False
    )

    inputs = [
        {"kind": "workspace", "reference": workspace_text, "trust": "unknown"}
    ]
    inputs.extend(
        {"kind": "authorized-target", "reference": target, "trust": "untrusted"}
        for target in authorized_targets
    )
    contract = {
        "contract_version": "0.1.0",
        "task_id": task_id,
        "title": title,
        "objective": objective,
        "worker_role": worker_role,
        "inputs": inputs,
        "dependencies": [],
        "permissions": {
            "read_paths": allowed_paths,
            "write_paths": [],
            "forbidden_paths": denied_paths,
            "network": "deny",
            "shell": "deny",
            "secrets": "none",
        },
        "outputs": [
            {"kind": "artifact", "description": item, "path": None}
            for item in deliverables
        ],
        "acceptance_criteria": checks,
        "resource_budget": {
            "max_runtime_seconds": runtime,
            "max_parallel_children": 0,
            "max_cost_usd": 0.0,
            "max_output_bytes": output_bytes,
        },
        "status_policy": "human_approval_required",
    }

    schema_path = SCHEMA_BY_VERSION["0.1.0"]
    errors = validate_document(contract, schema_path)
    if errors:
        raise ContractError("generated ZERG contract failed schema validation: " + "; ".join(errors))
    return contract


def export_rusty_task(source: str | Path, output: str | Path) -> dict[str, Any]:
    contract = build_rusty_contract(source)
    destination = Path(output)
    if destination.exists() or destination.is_symlink():
        raise ContractError(f"refusing to overwrite existing output: {destination}")
    if not destination.parent.is_dir():
        raise ContractError(f"output directory does not exist: {destination.parent}")
    try:
        with destination.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(contract, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    except OSError as exc:
        try:
            destination.unlink(missing_ok=True)
        except OSError:
            pass
        raise ContractError(f"cannot write ZERG contract {destination}: {exc}") from exc
    return contract
