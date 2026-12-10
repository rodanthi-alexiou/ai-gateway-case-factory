import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_copilot_setup", ROOT / "tools" / "check_copilot_setup.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


class CopilotSetupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(ROOT / ".github", self.root / ".github")

    def test_complete_bundle_and_its_referenced_assets(self):
        self.assertEqual([], CHECK.validate(self.root))

    def test_missing_phase_and_modified_domain_reference_fail_closed(self):
        phase = self.root / ".github" / "skills" / "rpi-review" / "SKILL.md"
        phase.unlink()
        self.assertTrue(any("Bundle verification failed" in error for error in CHECK.validate(self.root)))
        shutil.copyfile(ROOT / ".github" / "skills" / "rpi-review" / "SKILL.md", phase)
        reference = self.root / ".github" / "skills" / "manage-ai-gateway" / "references" / "policies.md"
        reference.write_text("changed upstream guidance\n", encoding="utf-8")
        self.assertTrue(any("Modified upstream file" in error for error in CHECK.validate(self.root)))

    def test_unpinned_revision_and_omitted_phase_are_rejected(self):
        lock_path = self.root / ".github" / "skills" / "upstream-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["sources"][0]["revision"] = "main"
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        self.assertTrue(any("Unpinned upstream revision" in error for error in CHECK.validate(self.root)))
        lock["sources"][0]["revision"] = "0" * 40
        lock["files"] = [entry for entry in lock["files"] if entry["path"] != ".github/skills/rpi/SKILL.md"]
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        self.assertTrue(any("Missing lock entry" in error for error in CHECK.validate(self.root)))

    def test_assignment_entrypoint_and_outside_path_are_rejected(self):
        entrypoint = self.root / ".github" / "copilot-instructions.md"
        entrypoint.unlink()
        self.assertTrue(any("Missing assignment entrypoint" in error for error in CHECK.validate(self.root)))
        lock_path = self.root / ".github" / "skills" / "upstream-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["files"][0]["path"] = "../outside.md"
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        self.assertTrue(any("Unsafe bundle path" in error for error in CHECK.validate(self.root)))

    def test_asset_omitted_from_lock_and_missing_skill_reference_fail(self):
        lock_path = self.root / ".github" / "skills" / "upstream-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        asset = ".github/skills/use-ai-gateway/references/models.md"
        lock["files"] = [entry for entry in lock["files"] if entry["path"] != asset]
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        self.assertTrue(any("Untracked upstream asset" in error for error in CHECK.validate(self.root)))
        (self.root / asset).unlink()
        self.assertTrue(any("Missing skill reference" in error for error in CHECK.validate(self.root)))


if __name__ == "__main__":
    unittest.main()
