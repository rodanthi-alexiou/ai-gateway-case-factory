import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import unittest
from unittest.mock import patch

import yaml

from tools.validate_cases import (
    checked_case_path,
    load_document,
    main,
    validate_repository,
)


SOURCE_ROOT = Path(__file__).resolve().parents[1]


def valid_case(**overrides):
    case = {
        "identity_ref": "identity-1",
        "owner_alias": "owner",
        "partner_alias": "partner",
        "customer_codename": "sample",
        "model_selections": ["model-a"],
        "tool_selections": ["tool-a"],
        "pattern_selections": ["pattern-a"],
        "quota": {"requests_per_minute": 1},
        "monthly_usd_budget": 0,
        "guardrails": ["synthetic data only"],
        "data_classification": "synthetic",
        "showcase_features": ["text"],
        "start_date": "2026-01-01",
        "end_date": "2026-04-01",
        "graduation_target": "review",
        "synthetic_or_anonymized_data_attested": True,
        "preview_features": [],
        "preview_management_paths": [],
    }
    case.update(overrides)
    return case


class CaseValidationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary_directory.name)
        self.root = self.base / "repo"
        (self.root / "schemas").mkdir(parents=True)
        (self.root / "catalogs").mkdir()
        (self.root / "schemas" / "case.schema.json").write_bytes(
            (SOURCE_ROOT / "schemas" / "case.schema.json").read_bytes()
        )
        self.write_yaml(
            "catalogs/models.yaml",
            {"models": [{"id": "model-a", "deployable": True, "preview": False}]},
        )
        self.write_yaml(
            "catalogs/tools.yaml",
            {"tools": [{"id": "tool-a", "deployable": True, "preview": False}]},
        )
        self.write_yaml(
            "catalogs/patterns.yaml",
            {"patterns": [{"id": "pattern-a", "deployable": True, "preview": False}]},
        )
        self.write_yaml(
            "case-inventory.yaml",
            {
                "identity_refs": ["identity-1"],
                "configuration_slot_refs": ["slot-a"],
            },
        )

    def tearDown(self):
        self.temporary_directory.cleanup()

    def write_yaml(self, relative_path, document):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
        return path

    def write_case(self, case=None, name="case.yaml"):
        return self.write_yaml(
            Path("cases") / name,
            valid_case() if case is None else case,
        )

    def errors(self):
        return validate_repository(self.root)[0]

    def test_accepts_valid_case_and_exactly_90_days(self):
        self.write_case()

        self.assertEqual(([], 1), validate_repository(self.root))

    def test_rejects_case_schema_violations_and_inventory_membership(self):
        self.write_case(
            valid_case(
                identity_ref="missing-identity",
                quota={"requests_per_minute": 0},
                monthly_usd_budget=-1,
                synthetic_or_anonymized_data_attested=False,
            )
        )

        errors = self.errors()

        self.assertTrue(any("identity_ref must reference an existing identity" in item for item in errors))
        self.assertTrue(any("quota.requests_per_minute" in item for item in errors))
        self.assertTrue(any("monthly_usd_budget" in item for item in errors))
        self.assertTrue(any("synthetic_or_anonymized_data_attested" in item for item in errors))

    def test_rejects_invalid_date_boundaries_and_date_manipulation(self):
        for case in (
            valid_case(end_date="2026-04-02"),
            valid_case(start_date="2026-04-02", end_date="2026-04-01"),
            valid_case(start_date="20260101"),
        ):
            with self.subTest(case=case):
                self.write_case(case)
                self.assertTrue(self.errors())
                (self.root / "cases" / "case.yaml").unlink()

    def test_rejects_duplicate_active_identities(self):
        self.write_case(name="one.yaml")
        self.write_case(
            valid_case(start_date="2026-02-01", end_date="2026-03-01"),
            name="two.yaml",
        )

        self.assertTrue(any("identity_ref must be unique" in item for item in self.errors()))

    def test_rejects_duplicate_yaml_keys_in_cases_and_catalogs(self):
        case_path = self.root / "cases" / "duplicate.yaml"
        case_path.parent.mkdir()
        case_path.write_text("owner_alias: first\nowner_alias: second\n", encoding="utf-8")

        self.assertTrue(any("duplicate key" in item for item in self.errors()))

        case_path.unlink()
        (self.root / "catalogs" / "models.yaml").write_text(
            "models: []\nmodels: []\n",
            encoding="utf-8",
        )
        self.assertTrue(any("catalogs/models.yaml" in item and "duplicate key" in item for item in self.errors()))

    def test_rejects_duplicate_json_keys(self):
        path = self.root / "duplicate.json"
        path.write_text('{"value": 1, "value": 2}', encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load_document(path)

    def test_rejects_unknown_and_non_deployable_catalog_selections(self):
        self.write_case(valid_case(model_selections=["missing-model"]))
        self.assertTrue(any("unknown model" in item for item in self.errors()))

        self.write_case()
        model_catalog = yaml.safe_load((self.root / "catalogs" / "models.yaml").read_text())
        model_catalog["models"][0]["deployable"] = False
        self.write_yaml("catalogs/models.yaml", model_catalog)
        self.assertTrue(any("non-deployable model" in item for item in self.errors()))

    def test_enforces_only_explicit_pattern_compatibility(self):
        pattern_catalog = {
            "patterns": [
                {
                    "id": "pattern-a",
                    "deployable": True,
                    "preview": False,
                    "compatible_models": ["model-a"],
                    "compatible_tools": ["tool-a"],
                }
            ]
        }
        self.write_yaml("catalogs/patterns.yaml", pattern_catalog)
        self.write_case()
        self.assertEqual([], self.errors())

        models = yaml.safe_load((self.root / "catalogs" / "models.yaml").read_text())
        models["models"].append(
            {"id": "model-b", "deployable": True, "preview": False}
        )
        self.write_yaml("catalogs/models.yaml", models)
        pattern_catalog["patterns"][0]["compatible_models"] = ["model-b"]
        self.write_yaml("catalogs/patterns.yaml", pattern_catalog)
        self.assertTrue(any("incompatible with model 'model-a'" in item for item in self.errors()))

    def test_preview_entries_require_opt_in_and_must_be_selected(self):
        models = yaml.safe_load((self.root / "catalogs" / "models.yaml").read_text())
        models["models"][0]["preview"] = True
        self.write_yaml("catalogs/models.yaml", models)

        self.write_case()
        self.assertTrue(any("must opt in" in item for item in self.errors()))

        self.write_case(valid_case(preview_features=["model-a"]))
        self.assertEqual([], self.errors())

        self.write_case(valid_case(preview_features=["other-preview"]))
        self.assertTrue(any("unselected or non-preview" in item for item in self.errors()))

    def test_preview_management_paths_match_inventory_slots(self):
        self.write_case(valid_case(preview_management_paths=["slot-a"]))
        self.assertEqual([], self.errors())

        self.write_case(valid_case(preview_management_paths=["unknown-slot"]))
        self.assertTrue(any("unknown slot" in item for item in self.errors()))

    def test_missing_and_malformed_inventory_fail_when_cases_exist(self):
        self.write_case()
        (self.root / "case-inventory.yaml").unlink()
        self.assertTrue(any("required when active case files exist" in item for item in self.errors()))

        (self.root / "case-inventory.yaml").write_text("identity_refs: [", encoding="utf-8")
        self.assertTrue(any("case-inventory.yaml" in item for item in self.errors()))

        self.write_yaml("case-inventory.yaml", {})
        errors = self.errors()
        self.assertTrue(any("inventory.identity_refs must be a list" in item for item in errors))
        self.assertTrue(any("inventory.configuration_slot_refs must be a list" in item for item in errors))

        self.write_yaml(
            "case-inventory.yaml",
            {
                "identity_refs": ["identity-1", "identity-1"],
                "configuration_slot_refs": ["slot-a"],
            },
        )
        self.assertTrue(any("identity_refs must not contain duplicates" in item for item in self.errors()))

    def test_empty_case_set_without_inventory_still_checks_schema_and_catalogs(self):
        (self.root / "case-inventory.yaml").unlink()
        output = io.StringIO()
        with patch("tools.validate_cases.ROOT", self.root), contextlib.redirect_stdout(output):
            result = main()

        self.assertEqual(0, result)
        self.assertIn("No active case files found", output.getvalue())

        self.write_yaml("catalogs/models.yaml", {"models": "not-a-list"})
        self.assertTrue(any("catalogs.models must be a list" in item for item in self.errors()))
        self.write_yaml("catalogs/models.yaml", {"models": [], "unexpected": []})
        self.assertTrue(any("unsupported top-level fields" in item for item in self.errors()))

    def test_cli_fails_visibly_for_invalid_inputs(self):
        self.write_case(valid_case(model_selections=["missing-model"]))
        output = io.StringIO()
        with patch("tools.validate_cases.ROOT", self.root), contextlib.redirect_stderr(output):
            result = main()

        self.assertEqual(1, result)
        self.assertIn("cases/case.yaml", output.getvalue())

    def test_cli_does_not_create_bytecode_in_the_repository(self):
        root = self.base / "clean-repository"
        tools_dir = root / "tools"
        tools_dir.mkdir(parents=True)
        shutil.copy2(SOURCE_ROOT / "tools" / "validate_cases.py", tools_dir)
        shutil.copy2(SOURCE_ROOT / "tools" / "case_contracts.py", tools_dir)
        shutil.copytree(SOURCE_ROOT / "schemas", root / "schemas")
        shutil.copytree(SOURCE_ROOT / "catalogs", root / "catalogs")
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            item
            for item in (sysconfig.get_paths()["purelib"], env.get("PYTHONPATH", ""))
            if item
        )

        result = subprocess.run(
            [sys.executable, str(tools_dir / "validate_cases.py")],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("No active case files found", result.stdout)
        self.assertFalse(
            any(path.name == "__pycache__" for path in root.rglob("__pycache__"))
        )

    def test_rejects_invalid_json_schema(self):
        (self.root / "schemas" / "case.schema.json").write_text(
            json.dumps({"type": "unsupported"}),
            encoding="utf-8",
        )

        self.assertTrue(any("invalid JSON Schema" in item for item in self.errors()))

    def test_case_paths_reject_absolute_parent_symlink_escape_and_non_file(self):
        (self.root / "cases").mkdir()
        outside = self.base / "outside.json"
        outside.write_text("{}", encoding="utf-8")

        for path in (outside, Path("../outside.json")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                checked_case_path(self.root, path)

        (self.root / "cases" / "escape.json").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "escapes repository root"):
            checked_case_path(self.root, "cases/escape.json")

        with self.assertRaisesRegex(ValueError, "not a file"):
            checked_case_path(self.root, "cases")

    def test_discovery_reports_symlinked_case_files_that_escape_root(self):
        (self.root / "cases").mkdir()
        outside = self.base / "outside.yaml"
        outside.write_text("{}", encoding="utf-8")
        (self.root / "cases" / "escape.yaml").symlink_to(outside)

        self.assertTrue(any("escapes repository root" in item for item in self.errors()))

    def test_discovery_rejects_symlinked_case_directories(self):
        outside = self.base / "outside-cases"
        outside.mkdir()
        (outside / "case.yaml").write_text("{}", encoding="utf-8")
        (self.root / "cases").symlink_to(outside, target_is_directory=True)

        self.assertTrue(
            any("symlinked case directories are not supported" in item for item in self.errors())
        )


if __name__ == "__main__":
    unittest.main()
