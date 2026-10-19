import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools.prepare_release import prepare


class ReleaseVersionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repository = Path(__file__).resolve().parents[1]
        self.project = self.root / "Manager/SecondaryMotion.Manager.csproj"
        self.native = self.root / "src/version.rc"
        for path in (self.project, self.native):
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.repository / path.relative_to(self.root), path)
        prepare(self.root, "v3.2.0")
        self.last = self.root / "dist/last_version.txt"
        self.last.parent.mkdir()
        self.last.write_text("v3.2.0\n")

    def test_default_advances_and_synchronizes_metadata(self):
        self.assertEqual(prepare(self.root), "v3.2.1")
        project = self.project.read_text(encoding="utf-8")
        self.assertIn("<Version>3.2.1</Version>", project)
        self.assertIn("<AssemblyVersion>3.2.1.0</AssemblyVersion>", project)
        self.assertIn("<FileVersion>3.2.1.0</FileVersion>", project)
        self.assertIn("#define SM_VERSION_PATCH 1", self.native.read_text(encoding="utf-8"))
        self.assertIn("Tool v3.2.1", self.native.read_text(encoding="utf-8"))

    def test_retry_reuses_prepared_version_without_recording_success(self):
        prepare(self.root)
        before = self.project.read_bytes(), self.native.read_bytes()
        self.assertEqual(prepare(self.root), "v3.2.1")
        self.assertEqual((self.project.read_bytes(), self.native.read_bytes()), before)
        self.assertEqual(self.last.read_text().strip(), "v3.2.0")

    def test_next_successful_release_advances_again(self):
        prepare(self.root)
        self.last.write_text("v3.2.1\n")
        self.assertEqual(prepare(self.root), "v3.2.2")

    def test_higher_project_version_is_preserved(self):
        prepare(self.root, "v3.3.0")
        self.assertEqual(prepare(self.root), "v3.3.0")

    def test_first_package_uses_project_version(self):
        self.last.unlink()
        self.assertEqual(prepare(self.root), "v3.2.0")

    def test_explicit_version_can_rebuild_a_release(self):
        self.assertEqual(prepare(self.root, "3.2.0"), "v3.2.0")
        self.assertEqual(prepare(self.root, "v4.0.0"), "v4.0.0")
        self.assertEqual(self.last.read_text().strip(), "v3.2.0")

    def test_invalid_input_preserves_metadata(self):
        before = self.project.read_bytes(), self.native.read_bytes()
        for requested in ("v3.2", "other", "v3.2.999999"):
            with self.assertRaises(ValueError):
                prepare(self.root, requested)
        self.last.write_text("corrupt")
        with self.assertRaises(ValueError):
            prepare(self.root)
        self.assertEqual((self.project.read_bytes(), self.native.read_bytes()), before)

    def test_bad_native_metadata_does_not_partially_update_manager(self):
        self.native.write_text(self.native.read_text(encoding="utf-8").replace("SM_VERSION_PATCH 0", "MISSING_PATCH 0"), encoding="utf-8")
        before = self.project.read_bytes(), self.native.read_bytes()
        with self.assertRaises(ValueError):
            prepare(self.root)
        self.assertEqual((self.project.read_bytes(), self.native.read_bytes()), before)

    @unittest.skipUnless(os.name == "nt", "Windows publish batch")
    def test_batch_default_explicit_and_invalid_version(self):
        helper = self.root / "tools/prepare_release.py"
        helper.parent.mkdir()
        shutil.copyfile(self.repository / "tools/prepare_release.py", helper)
        source = (self.repository / "publish_release.bat").read_text(encoding="utf-8")
        prefix = source[:source.index("echo [1/5] Building runtime")]
        script = self.root / "check.bat"
        script.write_text(prefix + "exit /b 0\n", encoding="ascii")
        for args, code, expected in (([], 0, "Version: v3.2.1"),
                                     (["v3.2.4"], 0, "Version: v3.2.4"),
                                     (["invalid"], 1, "[ERROR] Could not prepare release version")):
            result = subprocess.run(["cmd", "/d", "/c", str(script), *args],
                                    capture_output=True, text=True, errors="replace")
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            self.assertIn(expected, result.stdout)


if __name__ == "__main__":
    unittest.main()
