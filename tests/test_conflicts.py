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
    try:
        (tmp_path / "escape").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlink creation is unavailable on this platform")
    a = write(tmp_path / "a.json", contract("escape/secret.txt"))
    b = write(tmp_path / "b.json", contract("safe/file"))
    with pytest.raises(ContractError, match="symlink"):
        check_conflicts(a, b, tmp_path)


def test_rejects_windows_drive_path(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("C:/outside.txt"))
    b = write(tmp_path / "b.json", contract("safe/file"))
    with pytest.raises(ContractError, match="repository-relative"):
        check_conflicts(a, b, tmp_path)


def test_detects_symlink_alias_to_same_internal_target(tmp_path: Path):
    (tmp_path / "src").mkdir()
    try:
        (tmp_path / "alias").symlink_to(tmp_path / "src", target_is_directory=True)
    except OSError:
        pytest.skip("symlink creation is unavailable on this platform")
    a = write(tmp_path / "a.json", contract("src/module.py"))
    b = write(tmp_path / "b.json", contract("alias/module.py"))
    assert check_conflicts(a, b, tmp_path)


def test_normalizes_single_trailing_directory_separator(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("tests/config/"))
    b = write(tmp_path / "b.json", contract("tests/config/file.py"))
    assert check_conflicts(a, b, tmp_path)


def test_detects_case_insensitive_conflicts_portably(tmp_path: Path):
    a = write(tmp_path / "a.json", contract("src/Module.py"))
    b = write(tmp_path / "b.json", contract("src/module.py"))
    assert check_conflicts(a, b, tmp_path)


@pytest.mark.parametrize(
    "unsafe",
    [
        "payload.bin:alternate-stream",
        "folder/trailing.",
        "folder/trailing ",
        "CON.txt",
        "NUL",
        "COM1.log",
        "LPT9",
    ],
)
def test_rejects_windows_nonportable_path_components(tmp_path: Path, unsafe: str):
    a = write(tmp_path / "a.json", contract(unsafe))
    b = write(tmp_path / "b.json", contract("safe/file"))
    with pytest.raises(ContractError, match="non-portable"):
        check_conflicts(a, b, tmp_path)
