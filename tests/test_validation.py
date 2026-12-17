import json
from pathlib import Path

import pytest

from zerg_contracts.validation import ContractError, load_json, validate_document


SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["name"],
    "additionalProperties": False,
    "properties": {"name": {"type": "string", "minLength": 1}},
}


def test_valid_document(tmp_path: Path):
    schema = tmp_path / "schema.json"
    schema.write_text(json.dumps(SCHEMA))
    assert validate_document({"name": "task"}, schema) == []


def test_rejects_schema_violation(tmp_path: Path):
    schema = tmp_path / "schema.json"
    schema.write_text(json.dumps(SCHEMA))
    assert validate_document({"name": "", "extra": True}, schema)


def test_rejects_duplicate_keys(tmp_path: Path):
    doc = tmp_path / "duplicate.json"
    doc.write_text('{"name":"one","name":"two"}')
    with pytest.raises(ContractError, match="duplicate"):
        load_json(doc)


def test_rejects_oversized_document(tmp_path: Path):
    doc = tmp_path / "large.json"
    doc.write_bytes(b" " * (1_048_577))
    with pytest.raises(ContractError, match="byte limit"):
        load_json(doc)


def test_existing_repository_example_is_valid():
    from zerg_contracts.validation import validate_file
    example = Path(__file__).parent / "fixtures" / "task-contract-0.1.example.json"
    _, errors = validate_file(example)
    assert errors == []


def test_runtime_contract_v02_is_valid(tmp_path: Path):
    from zerg_contracts.validation import validate_file
    doc = {
        "contract_version": "0.2.0", "contract_id": "task-001", "parent_intent_id": None,
        "objective": "Add a deterministic parser check", "role": "implementer", "runtime_adapter": "subprocess",
        "allowed_read_paths": ["src"], "allowed_write_paths": ["src/module.py"], "forbidden_paths": [".git", ".env"],
        "network_policy": {"mode": "deny_all", "allowlist": []},
        "budgets": {"max_wall_seconds": 30, "max_tokens_in": 0, "max_tokens_out": 0, "max_usd": 0, "max_spawned_children": 0},
        "verification_gates": [{"gate_id": "unit", "argv": ["python", "-m", "pytest", "-q"], "expected_exit_codes": [0], "required": True}]
    }
    path = tmp_path / "contract.json"
    path.write_text(json.dumps(doc))
    _, errors = validate_file(path)
    assert errors == []


def test_unknown_contract_version_fails_closed(tmp_path: Path):
    from zerg_contracts.validation import validate_file
    path = tmp_path / "unknown.json"
    path.write_text('{"contract_version":"9.9.9"}')
    with pytest.raises(ContractError, match="unsupported"):
        validate_file(path)


def test_verification_receipt_schema_fixture_is_valid():
    from zerg_contracts.validation import validate_receipt_file
    fixture = Path(__file__).parent / "fixtures" / "verification-receipt.schema-valid-only.json"
    _, errors = validate_receipt_file(fixture)
    assert errors == []


def test_verification_receipt_rejects_bad_patch_digest(tmp_path: Path):
    from zerg_contracts.validation import validate_receipt_file
    fixture = json.loads((Path(__file__).parent / "fixtures" / "verification-receipt.schema-valid-only.json").read_text())
    fixture["patch_sha256"] = "not-a-sha256"
    path = tmp_path / "bad-receipt.json"
    path.write_text(json.dumps(fixture))
    _, errors = validate_receipt_file(path)
    assert errors


def test_verification_receipt_requires_gate_results(tmp_path: Path):
    from zerg_contracts.validation import validate_receipt_file
    fixture = json.loads((Path(__file__).parent / "fixtures" / "verification-receipt.schema-valid-only.json").read_text())
    fixture["gate_results"] = []
    path = tmp_path / "empty-gates.json"
    path.write_text(json.dumps(fixture))
    _, errors = validate_receipt_file(path)
    assert errors
