import json
from pathlib import Path

import pytest

from zerg_contracts.conflicts import check_conflicts
from zerg_contracts.validation import ContractError


def contract(path: str) -> dict:
    return {"permissions": {"write_paths": [path]}}


def write(path: Path, value: dict) -> Path:
    path.write_text(json.dumps(value))
    return path


def test_detects_identical_and_parent_child_conflicts(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("src"))
    b = write(tmp_path / "b.json", contract("src/module.py"))
    assert check_conflicts(a, b, tmp_path)


def test_allows_disjoint_paths(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("src/a.py"))
    b = write(tmp_path / "b.json", contract("docs/b.md"))
    assert check_conflicts(a, b, tmp_path) == []


def test_rejects_parent_traversal(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("../outside"))
    b = write(tmp_path / "b.json", contract("safe/file"))
    with pytest.raises(ContractError, match="unsafe"):
        check_conflicts(a, b, tmp_path)


def test_rejects_symlink_escape(tmp_path: Path):
    outside = tmp_path.parent / "zerg-outside"
    outside.mkdir(exist_ok=True)
    (tmp_path / "escape").symlink_to(outside, target_is_directory=True)
    a = write(tmp_path / "a.json", contract("escape/secret.txt"))
    b = write(tmp_path / "b.json", contract("safe/file"))
    with pytest.raises(ContractError, match="symlink"):
        check_conflicts(a, b, tmp_path)
