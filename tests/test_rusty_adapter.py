from __future__ import annotations

import json
from pathlib import Path

import pytest

from zerg_contracts.cli import main
from zerg_contracts.rusty_adapter import build_rusty_contract, export_rusty_task
from zerg_contracts.validation import ContractError, validate_file

VALID_RUSTY_TASK = """[task]
id = "research-001"
title = "Inspect a local library"
objective = "Produce an evidence-backed capability summary."
status = "draft"

[scope]
workspace = "./workspace"
allowed_paths = ["./workspace", "./workspace/docs"]
denied_paths = ["/etc", "~/.ssh"]
authorized_targets = ["local-library"]
network = false

[execution]
assigned_agent = "researcher"
allowed_tools = []
max_runtime_seconds = 600
max_output_bytes = 1048576
human_approval_required = true

[acceptance]
checks = ["Claims have evidence references.", "Tests pass."]
deliverables = ["Capability report.", "Validation summary."]
"""


def write_task(tmp_path: Path, content: str = VALID_RUSTY_TASK) -> Path:
    source = tmp_path / "task.toml"
    source.write_text(content, encoding="utf-8")
    return source


def test_build_rusty_contract_maps_scope_and_denies_execution(tmp_path: Path) -> None:
    source = write_task(tmp_path)
    contract = build_rusty_contract(source)

    assert contract["contract_version"] == "0.1.0"
    assert contract["task_id"] == "research-001"
    assert contract["title"] == "Inspect a local library"
    assert contract["permissions"]["read_paths"] == ["./workspace", "./workspace/docs"]
    assert contract["permissions"]["write_paths"] == []
    assert contract["permissions"]["forbidden_paths"] == ["/etc", "~/.ssh"]
    assert contract["permissions"]["network"] == "deny"
    assert contract["permissions"]["shell"] == "deny"
    assert contract["permissions"]["secrets"] == "none"
    assert contract["resource_budget"]["max_output_bytes"] == 1048576
    assert contract["status_policy"] == "human_approval_required"


def test_export_writes_schema_valid_contract_without_overwriting(tmp_path: Path) -> None:
    source = write_task(tmp_path)
    output = tmp_path / "contract.json"

    export_rusty_task(source, output)
    document, errors = validate_file(output)

    assert errors == []
    assert document["task_id"] == "research-001"
    with pytest.raises(ContractError, match="refusing to overwrite"):
        export_rusty_task(source, output)


def test_network_access_is_rejected(tmp_path: Path) -> None:
    source = write_task(tmp_path, VALID_RUSTY_TASK.replace("network = false", "network = true"))
    with pytest.raises(ContractError, match="network access must remain disabled"):
        build_rusty_contract(source)


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    source = write_task(
        tmp_path,
        VALID_RUSTY_TASK.replace("./workspace/docs", "./workspace/../outside"),
    )
    with pytest.raises(ContractError, match="unsafe relative path"):
        build_rusty_contract(source)


def test_allowed_path_must_remain_inside_workspace(tmp_path: Path) -> None:
    source = write_task(
        tmp_path,
        VALID_RUSTY_TASK.replace("./workspace/docs", "./other"),
    )
    with pytest.raises(ContractError, match="outside workspace"):
        build_rusty_contract(source)


def test_windows_style_path_is_rejected(tmp_path: Path) -> None:
    source = write_task(
        tmp_path,
        VALID_RUSTY_TASK.replace("./workspace/docs", r"..\\outside"),
    )
    with pytest.raises(ContractError, match="unsafe relative path"):
        build_rusty_contract(source)


def test_tool_grants_are_not_silently_dropped(tmp_path: Path) -> None:
    source = write_task(
        tmp_path,
        VALID_RUSTY_TASK.replace("allowed_tools = []", 'allowed_tools = ["shell"]'),
    )
    with pytest.raises(ContractError, match="supports no shell/tool grants"):
        build_rusty_contract(source)


def test_duplicate_toml_keys_are_rejected(tmp_path: Path) -> None:
    source = write_task(
        tmp_path,
        VALID_RUSTY_TASK.replace("network = false", "network = false\nnetwork = true"),
    )
    with pytest.raises(ContractError, match="invalid Rusty TOML"):
        build_rusty_contract(source)


def test_cli_import_rusty_exports_validated_contract(tmp_path: Path) -> None:
    source = write_task(tmp_path)
    output = tmp_path / "cli-contract.json"

    assert main(["import-rusty", str(source), "--output", str(output)]) == 0
    assert json.loads(output.read_text(encoding="utf-8"))["task_id"] == "research-001"
