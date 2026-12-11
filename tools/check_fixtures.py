#!/usr/bin/env python3
"""Validate the shared fixtures and their schemas."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("install jsonschema: python -m pip install jsonschema")

ROOT = Path(__file__).resolve().parent.parent
VERSION = int((ROOT / "VERSION").read_text(encoding="utf-8").strip())
SCHEMA = ROOT / "schema" / f"v{VERSION}"
FIXTURE = ROOT / "fixtures" / f"v{VERSION}"


def load(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(load(SCHEMA / name))


def check_schema(name: str, document: Path) -> None:
    errors = sorted(validator(name).iter_errors(load(document)), key=str)
    if errors:
        for error in errors:
            print(f"{document}: {error.json_path}: {error.message}")
        raise SystemExit(1)


def code_point_key(value: str) -> list[int]:
    return [ord(char) for char in value]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def check_contract(document: Any, name: str) -> None:
    require(isinstance(document, dict), f"{name}: object expected")
    require(document.get("contract") == VERSION, f"{name}: wrong contract")


def check_repo(case: Path) -> None:
    expect_path = case / "expect.json"
    require(expect_path.is_file(), f"{case}: expect.json missing")
    expect = load(expect_path)
    check_contract(expect, str(expect_path))
    check_schema("repository.schema.json", expect_path)
    paths = [task["path"] for task in expect["tasks"]]
    require(paths == sorted(paths, key=code_point_key), f"{expect_path}: tasks not sorted")
    require(len(paths) == len(set(paths)), f"{expect_path}: duplicate task path")
    require(
        len(paths) == len({task["id"] for task in expect["tasks"]}),
        f"{expect_path}: duplicate id",
    )
    require(
        expect["invalid"] == sorted(expect["invalid"], key=code_point_key),
        f"{expect_path}: invalid not sorted",
    )
    readmes = [readme["path"] for readme in expect["readmes"]]
    require(readmes == sorted(readmes, key=code_point_key), f"{expect_path}: readmes not sorted")
    tasks_dir = case / "tasks"
    for path in expect["invalid"]:
        require((tasks_dir / path).is_file(), f"{expect_path}: missing invalid {path}")
    for path in readmes:
        require((tasks_dir / path).is_file(), f"{expect_path}: missing readme {path}")


def check_operation(case: Path) -> None:
    operation = case / "operation.json"
    require((case / "before" / "tasks").is_dir(), f"{case}: before/tasks missing")
    require((case / "after" / "tasks").is_dir(), f"{case}: after/tasks missing")
    check_contract(load(operation), str(operation))
    check_schema("operations.schema.json", operation)


def main() -> None:
    for name in ("task", "config", "order", "repository", "text-cases", "write-cases", "operations"):
        load(SCHEMA / f"{name}.schema.json")

    text_cases = FIXTURE / "text_cases.json"
    check_contract(load(text_cases), str(text_cases))
    check_schema("text-cases.schema.json", text_cases)

    write_cases = FIXTURE / "write_cases.json"
    check_contract(load(write_cases), str(write_cases))
    check_schema("write-cases.schema.json", write_cases)

    for case in sorted((FIXTURE / "repos").iterdir()):
        if case.is_dir():
            check_repo(case)
    for case in sorted((FIXTURE / "operations").iterdir()):
        if case.is_dir():
            check_operation(case)

    print(f"contract v{VERSION}: fixtures valid")


if __name__ == "__main__":
    main()
