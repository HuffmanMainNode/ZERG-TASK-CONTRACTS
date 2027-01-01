"""Deterministic, fail-closed write-path conflict analysis."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Any

from .validation import ContractError, load_json


def canonical_write_path(root: Path, raw_path: str) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ContractError("write path must be a non-empty string")
    if "\\" in raw_path or raw_path.startswith("/") or re.match(r"^[A-Za-z]:", raw_path):
        raise ContractError(
            f"write path must be repository-relative POSIX syntax: {raw_path!r}"
        )
    # A single trailing slash is accepted for existing directory-style contracts.
    normalized_path = raw_path[:-1] if raw_path.endswith("/") else raw_path
    raw_parts = normalized_path.split("/")
    pure = PurePosixPath(normalized_path)
    if any(part in ("", ".", "..") for part in raw_parts) or pure.is_absolute():
        raise ContractError(f"write path contains an unsafe component: {raw_path!r}")
    reserved = {"CON", "PRN", "AUX", "NUL"} | {
        f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)
    }
    for part in pure.parts:
        device_base = part.split(".", 1)[0].upper()
        if (
            ":" in part
            or part.endswith((".", " "))
            or any(ord(char) < 32 for char in part)
            or device_base in reserved
        ):
            raise ContractError(f"write path contains a non-portable component: {raw_path!r}")
    candidate = root.joinpath(*pure.parts)
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ContractError(
            f"write path escapes repository root through a symlink: {raw_path!r}"
        ) from exc
    return resolved


def _write_paths(
    contract: Any, label: str, root: Path
) -> list[tuple[str, Path]]:
    if not isinstance(contract, dict):
        raise ContractError(f"{label}: contract root must be an object")
    permissions = contract.get("permissions")
    if isinstance(permissions, dict):
        paths = permissions.get("write_paths")
    else:
        paths = contract.get("allowed_write_paths")
    if not isinstance(paths, list):
        raise ContractError(
            f"{label}: write paths are missing or are not an array"
        )
    return [(str(path), canonical_write_path(root, path)) for path in paths]


def check_conflicts(
    path_a: str | Path, path_b: str | Path, root: str | Path = "."
) -> list[str]:
    root_path = Path(root).resolve(strict=True)
    if not root_path.is_dir():
        raise ContractError(f"repository root is not a directory: {root_path}")
    contract_a = load_json(path_a)
    contract_b = load_json(path_b)
    writes_a = _write_paths(contract_a, str(path_a), root_path)
    writes_b = _write_paths(contract_b, str(path_b), root_path)
    conflicts: list[str] = []
    for raw_a, resolved_a in writes_a:
        parts_a = tuple(
            unicodedata.normalize("NFC", part).casefold()
            for part in resolved_a.relative_to(root_path).parts
        )
        for raw_b, resolved_b in writes_b:
            parts_b = tuple(
                unicodedata.normalize("NFC", part).casefold()
                for part in resolved_b.relative_to(root_path).parts
            )
            overlaps = (
                parts_a == parts_b
                or parts_a == parts_b[: len(parts_a)]
                or parts_b == parts_a[: len(parts_b)]
            )
            if overlaps:
                conflicts.append(
                    f"write conflict: {path_a}:{raw_a} overlaps {path_b}:{raw_b}"
                )
    return sorted(set(conflicts))
