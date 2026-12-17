"""Strict JSON and JSON Schema validation for Zerg task contracts."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

MAX_DOCUMENT_BYTES = 1_048_576
SCHEMA_DIR = Path(__file__).resolve().parent / "schemas"
SCHEMA_BY_VERSION = {
    "0.1.0": SCHEMA_DIR / "task-contract.schema.json",
    "0.2.0": SCHEMA_DIR / "task-contract-v0.2.schema.json",
}


class ContractError(ValueError):
    """Raised when a contract cannot be safely decoded or validated."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def load_json(path: str | Path) -> Any:
    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise ContractError(f"cannot read {source}: {exc}") from exc
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ContractError(f"document exceeds {MAX_DOCUMENT_BYTES} byte limit")
    try:
        text = raw.decode("utf-8", errors="strict")
        return json.loads(text, object_pairs_hook=_unique_object)
    except UnicodeDecodeError as exc:
        raise ContractError("document must be valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def validate_document(document: Any, schema_path: str | Path) -> list[str]:
    schema = load_json(schema_path)
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise ContractError(f"schema is invalid Draft 2020-12: {exc.message}") from exc
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(
        validator.iter_errors(document),
        key=lambda e: (list(map(str, e.absolute_path)), e.message),
    )
    return [
        f"{('/'.join(map(str, error.absolute_path)) or '$')}: {error.message}"
        for error in errors
    ]


def validate_file(
    contract_path: str | Path, schema_path: str | Path | None = None
) -> tuple[Any, list[str]]:
    document = load_json(contract_path)
    if schema_path is not None:
        schema = Path(schema_path)
    else:
        version = document.get("contract_version") if isinstance(document, dict) else None
        if not isinstance(version, str) or version not in SCHEMA_BY_VERSION:
            raise ContractError(f"unsupported contract_version: {version!r}")
        schema = SCHEMA_BY_VERSION[version]
    if not schema.is_file():
        raise ContractError(f"schema not found: {schema}")
    return document, validate_document(document, schema)


RECEIPT_SCHEMA = SCHEMA_DIR / "verification-receipt.schema.json"


def validate_receipt_file(receipt_path: str | Path) -> tuple[Any, list[str]]:
    document = load_json(receipt_path)
    if not RECEIPT_SCHEMA.is_file():
        raise ContractError(f"verification receipt schema not found: {RECEIPT_SCHEMA}")
    return document, validate_document(document, RECEIPT_SCHEMA)
