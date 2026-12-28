import json
from pathlib import Path
import unittest

from tools.case_contracts import validate_active_cases


ROOT = Path(__file__).resolve().parents[1]


def case(identity_ref="identity-1", start_date="2026-01-01", end_date="2026-03-01"):
    return {
        "identity_ref": identity_ref,
        "start_date": start_date,
        "end_date": end_date,
    }


class ActiveCaseContractTests(unittest.TestCase):
    def test_accepts_valid_case_with_existing_identity(self):
        self.assertEqual(
            [],
            validate_active_cases([case()], {"identity-1"}),
        )

    def test_accepts_exactly_90_days(self):
        self.assertEqual(
            [],
            validate_active_cases(
                [case(start_date="2026-01-01", end_date="2026-04-01")],
                {"identity-1"},
            ),
        )

    def test_rejects_lifetime_over_90_days(self):
        errors = validate_active_cases(
            [case(start_date="2026-01-01", end_date="2026-04-02")],
            {"identity-1"},
        )

        self.assertTrue(any("must not exceed 90 days" in error for error in errors))

    def test_rejects_end_date_before_start_date(self):
        errors = validate_active_cases(
            [case(start_date="2026-04-01", end_date="2026-03-31")],
            {"identity-1"},
        )

        self.assertTrue(any("must not precede start_date" in error for error in errors))

    def test_rejects_duplicate_active_identity_references(self):
        errors = validate_active_cases(
            [case(), case(start_date="2026-02-01", end_date="2026-03-01")],
            {"identity-1"},
        )

        self.assertIn("identity_ref must be unique across active cases", errors)

    def test_rejects_identity_reference_not_in_existing_set(self):
        errors = validate_active_cases([case()], set())

        self.assertTrue(any("must reference an existing identity" in error for error in errors))

    def test_rejects_invalid_date_values(self):
        errors = validate_active_cases(
            [case(start_date="2026-02-30")],
            {"identity-1"},
        )

        self.assertTrue(any("start_date must be an ISO date" in error for error in errors))

    def test_rejects_noncanonical_iso_date_format(self):
        errors = validate_active_cases(
            [case(start_date="20260101")],
            {"identity-1"},
        )

        self.assertTrue(any("YYYY-MM-DD format" in error for error in errors))

    def test_rejects_missing_identity_reference(self):
        active_case = case()
        del active_case["identity_ref"]

        errors = validate_active_cases([active_case], {"identity-1"})

        self.assertTrue(any("identity_ref must be a non-empty string" in error for error in errors))

    def test_schema_is_valid_json(self):
        schema_path = ROOT / "schemas" / "case.schema.json"

        self.assertEqual("object", json.loads(schema_path.read_text())["type"])

    def test_schema_limits_quota_to_supported_counters(self):
        schema_path = ROOT / "schemas" / "case.schema.json"
        quota_schema = json.loads(schema_path.read_text())["properties"]["quota"]

        self.assertEqual(
            {"requests_per_minute", "tokens_per_minute"},
            set(quota_schema["properties"]),
        )
        self.assertFalse(quota_schema["additionalProperties"])


class ExampleCaseContractTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads((ROOT / "schemas" / "case.schema.json").read_text())
        self.example = json.loads(
            (ROOT / "schemas" / "examples" / "non-deployable-case.json").read_text()
        )

    def test_example_has_required_and_only_schema_properties(self):
        self.assertTrue(set(self.schema["required"]).issubset(self.example))
        self.assertTrue(set(self.example).issubset(self.schema["properties"]))

    def test_example_is_explicitly_non_deployable_and_attested(self):
        metadata = self.example["fixture_metadata"]

        self.assertFalse(metadata["deployable"])
        self.assertTrue(metadata["example_only"])
        self.assertTrue(self.example["synthetic_or_anonymized_data_attested"])

    def test_example_uses_only_fixture_selections_and_preview_is_off(self):
        self.assertTrue(self.example["identity_ref"].startswith("fixture-"))
        selections = (
            self.example["model_selections"]
            + self.example["tool_selections"]
            + self.example["pattern_selections"]
        )

        self.assertTrue(selections)
        self.assertTrue(all(selection.startswith("fixture-") for selection in selections))
        self.assertEqual([], self.example["preview_features"])
        self.assertEqual([], self.example["preview_management_paths"])


if __name__ == "__main__":
    unittest.main()
