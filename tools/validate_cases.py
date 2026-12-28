"""Validate local case files, catalogs, and their supplied offline inventory."""

from __future__ import annotations

import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from jsonschema import Draft202012Validator, FormatChecker, exceptions as schema_errors
import yaml
from yaml.constructor import ConstructorError
from yaml.nodes import MappingNode

if __package__:
    from .case_contracts import (
        validate_catalog_references,
        validate_catalogs,
        validate_inventory,
    )
else:
    from case_contracts import (
        validate_catalog_references,
        validate_catalogs,
        validate_inventory,
    )


ROOT = Path(__file__).resolve().parents[1]
CASE_SUFFIXES = {".json", ".yaml", ".yml"}
CATALOG_PATHS = {
    "models": Path("catalogs/models.yaml"),
    "tools": Path("catalogs/tools.yaml"),
    "patterns": Path("catalogs/patterns.yaml"),
}
SCHEMA_PATH = Path("schemas/case.schema.json")
INVENTORY_PATH = Path("case-inventory.yaml")


class DuplicateJSONKeyError(ValueError):
    """Raised when a JSON object repeats a key."""


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader that leaves date scalars as strings for schema checks."""

    yaml_implicit_resolvers = {
        first: [
            (tag, regexp)
            for tag, regexp in resolvers
            if tag != "tag:yaml.org,2002:timestamp"
        ]
        for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict:
        if not isinstance(node, MappingNode):
            return super().construct_mapping(node, deep=deep)
        self.flatten_mapping(node)
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                hash(key)
            except TypeError as error:
                raise ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    "found an unhashable mapping key",
                    key_node.start_mark,
                ) from error
            if key in seen:
                raise ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"duplicate key {key!r}",
                    key_node.start_mark,
                )
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKeyError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_document(path: Path) -> object:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text, object_pairs_hook=_unique_json_object)
    return yaml.load(text, Loader=UniqueKeyLoader)


def checked_case_path(root: Path, relative: str | Path) -> Path:
    """Resolve a repository-relative case file and reject root escapes."""
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"unsafe case-file path: {relative}")
    path = root / relative
    resolved = path.resolve(strict=True)
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise ValueError(f"case-file path escapes repository root: {relative}") from error
    if not resolved.is_file():
        raise ValueError(f"case-file path is not a file: {relative}")
    return resolved


def discover_case_files(root: Path) -> tuple[list[Path], list[str]]:
    case_dir = root / "cases"
    if not case_dir.exists() and not case_dir.is_symlink():
        return [], []
    if case_dir.is_symlink():
        return [], ["cases/: symlinked case directories are not supported"]
    try:
        resolved_dir = case_dir.resolve(strict=True)
        resolved_dir.relative_to(root.resolve())
    except (OSError, ValueError) as error:
        return [], [f"cases/: unsafe or unavailable case directory: {error}"]
    if not resolved_dir.is_dir():
        return [], ["cases/ must be a directory"]

    files = []
    errors = []
    for path in sorted(resolved_dir.rglob("*")):
        if path.is_symlink() and path.is_dir():
            relative = path.relative_to(root.resolve()).as_posix()
            errors.append(f"{relative}: symlinked case directories are not supported")
            continue
        if path.suffix.lower() not in CASE_SUFFIXES:
            continue
        relative = path.relative_to(root.resolve())
        try:
            files.append(checked_case_path(root, relative))
        except (OSError, ValueError) as error:
            errors.append(f"{relative.as_posix()}: {error}")
    return files, errors


def _read_repository_document(root: Path, relative: Path) -> tuple[object | None, list[str]]:
    path = root / relative
    try:
        return load_document(path), []
    except (
        OSError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        DuplicateJSONKeyError,
        yaml.YAMLError,
    ) as error:
        return None, [f"{relative.as_posix()}: {error}"]


def validate_repository(root: Path) -> tuple[list[str], int]:
    root = Path(root).resolve()
    errors = []

    schema, schema_load_errors = _read_repository_document(root, SCHEMA_PATH)
    errors.extend(schema_load_errors)
    validator = None
    if schema is not None:
        try:
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(
                schema,
                format_checker=FormatChecker(),
            )
        except schema_errors.SchemaError as error:
            errors.append(f"{SCHEMA_PATH.as_posix()}: invalid JSON Schema: {error.message}")

    catalogs = {}
    for group, relative in CATALOG_PATHS.items():
        document, load_errors = _read_repository_document(root, relative)
        errors.extend(load_errors)
        if isinstance(document, dict):
            unexpected = set(document) - {group}
            if unexpected:
                errors.append(
                    f"{relative.as_posix()}: unsupported top-level fields: "
                    + ", ".join(sorted(str(field) for field in unexpected))
                )
            catalogs[group] = document.get(group)
        else:
            catalogs[group] = None
    catalog_index, catalog_errors = validate_catalogs(catalogs)
    for error in catalog_errors:
        if error.startswith("catalogs."):
            group = error.split(".", 2)[1]
            source = CATALOG_PATHS.get(group)
            if source is not None:
                errors.append(f"{source.as_posix()}: {error}")
                continue
        if error.startswith("pattern "):
            errors.append(f"{CATALOG_PATHS['patterns'].as_posix()}: {error}")
        else:
            errors.append(f"catalogs: {error}")

    case_files, discovery_errors = discover_case_files(root)
    errors.extend(discovery_errors)

    inventory = None
    inventory_path = root / INVENTORY_PATH
    if inventory_path.exists():
        inventory, load_errors = _read_repository_document(root, INVENTORY_PATH)
        errors.extend(load_errors)
    elif case_files:
        errors.append("case-inventory.yaml: required when active case files exist")

    identity_refs = set()
    slot_refs = set()
    if inventory is not None:
        identity_refs, slot_refs, inventory_errors = validate_inventory(inventory)
        errors.extend(f"case-inventory.yaml: {error}" for error in inventory_errors)

    cases = []
    case_sources = []
    for path in case_files:
        relative = path.relative_to(root).as_posix()
        try:
            case = load_document(checked_case_path(root, relative))
        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            DuplicateJSONKeyError,
            yaml.YAMLError,
            ValueError,
        ) as error:
            errors.append(f"{relative}: {error}")
            continue
        if not isinstance(case, dict):
            errors.append(f"{relative}: case must be an object")
            continue
        cases.append(case)
        case_sources.append(relative)
        if validator is not None:
            for error in sorted(
                validator.iter_errors(case),
                key=lambda item: tuple(str(part) for part in item.absolute_path),
            ):
                location = ".".join(str(part) for part in error.absolute_path) or "<root>"
                errors.append(f"{relative}:{location}: {error.message}")

    if cases:
        reference_errors = validate_catalog_references(
            cases,
            catalog_index,
            identity_refs,
            slot_refs,
        )
        duplicate_identity_sources = {}
        seen_identity_refs = set()
        for source, case in zip(case_sources, cases):
            identity_ref = case.get("identity_ref")
            if isinstance(identity_ref, str) and identity_ref:
                if identity_ref in seen_identity_refs:
                    duplicate_identity_sources[source] = True
                seen_identity_refs.add(identity_ref)

        for error in reference_errors:
            if error == "identity_ref must be unique across active cases":
                errors.extend(
                    f"{source}: {error}" for source in duplicate_identity_sources
                )
                continue
            if error.startswith("cases["):
                closing = error.find("]")
                try:
                    case_index = int(error[len("cases[") : closing])
                except ValueError:
                    case_index = -1
                if 0 <= case_index < len(case_sources):
                    location = error[closing + 1 :].lstrip(".")
                    errors.append(f"{case_sources[case_index]}:{location}")
                    continue
            errors.append(error)
    return list(dict.fromkeys(errors)), len(case_files)


def main() -> int:
    errors, case_count = validate_repository(ROOT)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    if case_count == 0:
        print("No active case files found; schema and catalogs validated.")
    else:
        print(f"Validated {case_count} active case file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
