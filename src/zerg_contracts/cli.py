"""Command-line interface for Zerg task contracts."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .conflicts import check_conflicts
from .rusty_adapter import export_rusty_task
from .validation import ContractError, validate_file, validate_receipt_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zerg-contract",
        description="Validate Zerg task contracts and detect write conflicts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser(
        "validate", help="strictly validate a contract JSON document"
    )
    validate.add_argument("file", type=Path)
    validate.add_argument("--schema", type=Path, default=None)
    import_rusty = sub.add_parser(
        "import-rusty",
        help="convert a Rusty task TOML file into a validated ZERG contract",
    )
    import_rusty.add_argument("file", type=Path)
    import_rusty.add_argument("--output", type=Path, required=True)
    receipt = sub.add_parser(
        "validate-receipt",
        help="strictly validate a signed verification receipt document",
    )
    receipt.add_argument("file", type=Path)
    conflicts = sub.add_parser(
        "check-conflicts",
        help="detect overlapping write scopes between two contracts",
    )
    conflicts.add_argument("contract_a", type=Path)
    conflicts.add_argument("contract_b", type=Path)
    conflicts.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="repository root used to resolve paths",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            _, errors = validate_file(args.file, args.schema)
            if errors:
                for error in errors:
                    print(f"REJECT: {error}", file=sys.stderr)
                return 2
            print("VALID: contract conforms to the selected Draft 2020-12 schema")
            return 0
        if args.command == "import-rusty":
            export_rusty_task(args.file, args.output)
            print(f"EXPORTED: validated ZERG contract written to {args.output}")
            return 0
        if args.command == "validate-receipt":
            _, errors = validate_receipt_file(args.file)
            if errors:
                for error in errors:
                    print(f"REJECT: {error}", file=sys.stderr)
                return 2
            print("VALID: verification receipt conforms to the receipt schema")
            return 0
        conflicts = check_conflicts(args.contract_a, args.contract_b, args.root)
        if conflicts:
            for conflict in conflicts:
                print(f"REJECT: {conflict}", file=sys.stderr)
            return 3
        print("NO_CONFLICT: no overlapping write scopes detected")
        return 0
    except ContractError as exc:
        print(f"REJECT: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
