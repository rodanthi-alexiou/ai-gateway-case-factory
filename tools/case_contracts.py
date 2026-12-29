"""Pure checks for active case date and identity-reference invariants."""

from collections.abc import Collection, Mapping, Sequence
from datetime import date


MAX_CASE_LIFETIME_DAYS = 90


def _parse_date(value: object, field: str, errors: list[str]) -> date | None:
    if not isinstance(value, str):
        errors.append(f"{field} must be an ISO date")
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        errors.append(f"{field} must be an ISO date")
        return None
    if parsed.isoformat() != value:
        errors.append(f"{field} must use YYYY-MM-DD format")
        return None
    return parsed


def validate_active_cases(
    cases: Sequence[Mapping[str, object]],
    existing_identity_refs: Collection[str],
) -> list[str]:
    """Return invariant violations for active cases and supplied existing identities."""
    errors = []
    seen_identity_refs = set()

    for index, case in enumerate(cases):
        if not isinstance(case, Mapping):
            errors.append(f"cases[{index}] must be an object")
            continue

        identity_ref = case.get("identity_ref")
        if not isinstance(identity_ref, str) or not identity_ref.strip():
            errors.append(f"cases[{index}].identity_ref must be a non-empty string")
        else:
            if identity_ref not in existing_identity_refs:
                errors.append(
                    f"cases[{index}].identity_ref must reference an existing identity"
                )
            if identity_ref in seen_identity_refs:
                errors.append("identity_ref must be unique across active cases")
            seen_identity_refs.add(identity_ref)

        start_date = _parse_date(
            case.get("start_date"), f"cases[{index}].start_date", errors
        )
        end_date = _parse_date(case.get("end_date"), f"cases[{index}].end_date", errors)
        if start_date is None or end_date is None:
            continue
        if end_date < start_date:
            errors.append(f"cases[{index}] end_date must not precede start_date")
            continue
        if (end_date - start_date).days > MAX_CASE_LIFETIME_DAYS:
            errors.append(f"cases[{index}] lifetime must not exceed 90 days")

    return errors


def validate_inventory(inventory: object) -> tuple[set[str], set[str], list[str]]:
    """Return identity and slot references from a validated offline inventory."""
    errors = []
    if not isinstance(inventory, Mapping):
        return set(), set(), ["inventory must be an object"]

    refs = {}
    for field in ("identity_refs", "configuration_slot_refs"):
        values = inventory.get(field)
        if not isinstance(values, list):
            errors.append(f"inventory.{field} must be a list")
            refs[field] = set()
            continue
        valid_values = [value for value in values if isinstance(value, str) and value.strip()]
        if len(valid_values) != len(values):
            errors.append(f"inventory.{field} must contain non-empty strings")
        if len(set(valid_values)) != len(valid_values):
            errors.append(f"inventory.{field} must not contain duplicates")
        refs[field] = set(valid_values)

    unexpected = set(inventory) - {"identity_refs", "configuration_slot_refs"}
    if unexpected:
        errors.append(
            "inventory contains unsupported fields: "
            + ", ".join(sorted(str(field) for field in unexpected))
        )
    return refs["identity_refs"], refs["configuration_slot_refs"], errors


def validate_catalogs(
    catalogs: object,
) -> tuple[dict[str, dict[str, Mapping[str, object]]], list[str]]:
    """Validate catalog structure and explicit pattern compatibility declarations."""
    errors = []
    if not isinstance(catalogs, Mapping):
        return {}, ["catalogs must be an object"]

    expected = {"models", "tools", "patterns"}
    unexpected = set(catalogs) - expected
    missing = expected - set(catalogs)
    if unexpected:
        errors.append(
            "catalogs contain unsupported groups: "
            + ", ".join(sorted(str(group) for group in unexpected))
        )
    if missing:
        errors.append(
            "catalogs are missing groups: " + ", ".join(sorted(missing))
        )

    index: dict[str, dict[str, Mapping[str, object]]] = {}
    for group in sorted(expected):
        entries = catalogs.get(group)
        if not isinstance(entries, list):
            errors.append(f"catalogs.{group} must be a list")
            index[group] = {}
            continue
        group_index: dict[str, Mapping[str, object]] = {}
        for position, entry in enumerate(entries):
            prefix = f"catalogs.{group}[{position}]"
            if not isinstance(entry, Mapping):
                errors.append(f"{prefix} must be an object")
                continue
            item_id = entry.get("id")
            if not isinstance(item_id, str) or not item_id.strip():
                errors.append(f"{prefix}.id must be a non-empty string")
                continue
            if item_id in group_index:
                errors.append(f"{prefix}.id duplicates catalog id {item_id!r}")
                continue
            for flag in ("deployable", "preview"):
                if not isinstance(entry.get(flag), bool):
                    errors.append(f"{prefix}.{flag} must be a boolean")
            group_index[item_id] = entry
        index[group] = group_index

    for pattern_id, pattern in index.get("patterns", {}).items():
        for field, group in (
            ("compatible_models", "models"),
            ("compatible_tools", "tools"),
        ):
            if field not in pattern:
                continue
            values = pattern[field]
            if (
                not isinstance(values, list)
                or any(not isinstance(value, str) or not value.strip() for value in values)
            ):
                errors.append(f"pattern {pattern_id!r}.{field} must be a list of non-empty strings")
                continue
            if len(set(values)) != len(values):
                errors.append(f"pattern {pattern_id!r}.{field} must not contain duplicates")
            for value in values:
                if value not in index.get(group, {}):
                    errors.append(
                        f"pattern {pattern_id!r}.{field} references unknown {group[:-1]} {value!r}"
                    )

    return index, errors


def validate_catalog_references(
    cases: Sequence[Mapping[str, object]],
    catalogs: Mapping[str, Mapping[str, Mapping[str, object]]],
    identity_refs: Collection[str],
    configuration_slot_refs: Collection[str],
) -> list[str]:
    """Validate selected catalog, preview, identity, and slot references."""
    errors = []
    errors.extend(validate_active_cases(cases, identity_refs))

    for case_index, case in enumerate(cases):
        prefix = f"cases[{case_index}]"
        selected_by_group = {}
        for field, group in (
            ("model_selections", "models"),
            ("tool_selections", "tools"),
            ("pattern_selections", "patterns"),
        ):
            selections = case.get(field)
            if not isinstance(selections, list):
                selected_by_group[group] = []
                continue
            selected = []
            for item_id in selections:
                if not isinstance(item_id, str):
                    continue
                entry = catalogs.get(group, {}).get(item_id)
                if entry is None:
                    errors.append(f"{prefix}.{field} references unknown {group[:-1]} {item_id!r}")
                    continue
                if entry.get("deployable") is not True:
                    errors.append(f"{prefix}.{field} selects non-deployable {group[:-1]} {item_id!r}")
                    continue
                selected.append((item_id, entry))
            selected_by_group[group] = selected

        models = {item_id for item_id, _ in selected_by_group["models"]}
        tools = {item_id for item_id, _ in selected_by_group["tools"]}
        selected_preview_ids = set()
        for group, selections in selected_by_group.items():
            for item_id, entry in selections:
                if entry.get("preview") is True:
                    selected_preview_ids.add(item_id)
                    preview_features = case.get("preview_features", [])
                    if isinstance(preview_features, list) and item_id not in preview_features:
                        errors.append(
                            f"{prefix}.preview_features must opt in to preview selection {item_id!r}"
                        )
                if group == "patterns":
                    if "compatible_models" in entry:
                        compatible_models = entry["compatible_models"]
                        if isinstance(compatible_models, list) and all(
                            isinstance(value, str) for value in compatible_models
                        ):
                            for model_id in sorted(models - set(compatible_models)):
                                errors.append(
                                    f"{prefix}.pattern_selections {item_id!r} is incompatible with model {model_id!r}"
                                )
                    if "compatible_tools" in entry:
                        compatible_tools = entry["compatible_tools"]
                        if isinstance(compatible_tools, list) and all(
                            isinstance(value, str) for value in compatible_tools
                        ):
                            for tool_id in sorted(tools - set(compatible_tools)):
                                errors.append(
                                    f"{prefix}.pattern_selections {item_id!r} is incompatible with tool {tool_id!r}"
                                )

        preview_features = case.get("preview_features", [])
        if isinstance(preview_features, list):
            for feature in preview_features:
                if isinstance(feature, str) and feature not in selected_preview_ids:
                    errors.append(
                        f"{prefix}.preview_features references unselected or non-preview entry {feature!r}"
                    )

        management_paths = case.get("preview_management_paths", [])
        if isinstance(management_paths, list):
            for path_ref in management_paths:
                if isinstance(path_ref, str) and path_ref not in configuration_slot_refs:
                    errors.append(
                        f"{prefix}.preview_management_paths references unknown slot {path_ref!r}"
                    )

    return errors
