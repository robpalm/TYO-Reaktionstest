import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "init-demo.py"


class InitDemoCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "original").mkdir()
        self.source = self.root / "original" / "a demo.dms"
        self.relative = str(self.source.relative_to(self.root))

    def invoke(self, name=None):
        return subprocess.run([sys.executable, str(SCRIPT), name or self.relative],
                              cwd=self.root, capture_output=True, text=True)

    def initialize(self):
        return subprocess.run([sys.executable, str(SCRIPT)], cwd=self.root,
                              capture_output=True, text=True)

    def test_auto_initializes_and_preserves_metadata(self):
        self.source.write_bytes(b"demo")
        (self.source.parent / ".gitkeep").touch()
        (self.source.parent / ".DS_Store").touch()
        result = self.initialize()
        self.assertEqual(result.returncode, 0, result.stderr)
        target = self.root / "demo.json"
        config = json.loads(target.read_text())
        self.assertEqual(config["original"], {"path": self.relative,
                                             "sha256": hashlib.sha256(b"demo").hexdigest()})
        config["title"] = "Handwritten title"
        text = json.dumps(config, indent=4)
        target.write_text(text)
        (self.source.parent / "another").write_bytes(b"data")
        result = self.initialize()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(target.read_text(), text)
        self.source.write_bytes(b"changed")
        self.assertIn("SHA-256 mismatch", self.initialize().stderr)
        self.assertEqual(target.read_text(), text)
        self.assertEqual(self.reports(), [])

    def test_auto_rejects_missing_and_ambiguous_originals(self):
        self.assertIn("No original found", self.initialize().stderr)
        self.source.write_bytes(b"demo")
        (self.source.parent / "another").write_bytes(b"data")
        result = self.initialize()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(self.source.name, result.stderr)
        self.assertIn("another", result.stderr)
        self.assertFalse((self.root / "demo.json").exists())

    def test_auto_rejects_symlinked_source_and_metadata(self):
        outside = self.root / "outside"
        outside.write_bytes(b"demo")
        self.source.symlink_to(outside)
        self.assertNotEqual(self.initialize().returncode, 0)
        target = self.root / "demo.json"
        self.assertFalse(target.exists())
        self.source.unlink()
        self.source.write_bytes(b"demo")
        target.symlink_to(outside)
        self.assertNotEqual(self.initialize().returncode, 0)
        self.assertEqual(outside.read_bytes(), b"demo")

    def reports(self):
        return sorted((self.root / "analysis").glob("*.json"))

    def test_hunk_with_misleading_extension_and_marker_across_chunk_boundary(self):
        data = b"\x00\x00\x03\xf3" + b"\x00" * (65534 - 4) + b"SABB"
        self.source.write_bytes(data)
        settings = self.root / "project-settings.txt"
        settings.write_bytes(b"my settings")
        first = self.invoke()
        self.assertEqual(first.returncode, 0, first.stderr)
        report, = self.reports()
        parsed = json.loads(report.read_text())
        self.assertEqual(parsed["format"], "Amiga HUNK executable signature")
        self.assertEqual(parsed["sabb_marker_offset"], 65534)
        self.assertEqual(parsed["size_bytes"], len(data))
        self.assertEqual(parsed["sha256"], hashlib.sha256(data).hexdigest())
        mtime = report.stat().st_mtime_ns
        second = self.invoke()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("already current", second.stdout)
        self.assertEqual(self.reports(), [report])
        self.assertEqual(report.stat().st_mtime_ns, mtime)
        self.assertEqual(settings.read_bytes(), b"my settings")
        self.assertEqual(self.source.read_bytes(), data)

    def test_unknown_is_reported_without_replacing_edited_report(self):
        self.source.write_bytes(b"unknown")
        first = self.invoke()
        self.assertEqual(first.returncode, 0, first.stderr)
        report, = self.reports()
        self.assertEqual(json.loads(report.read_text())["format"], "unknown")
        report.write_text("local edits")
        second = self.invoke()
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(report.read_text(), "local edits")

    def test_symlink_and_outside_input_rejected_without_writing(self):
        outside = self.root / "outside.bin"
        outside.write_bytes(b"DMS!")
        self.source.symlink_to(outside)
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertNotEqual(self.invoke("original/../outside.bin").returncode, 0)
        self.assertFalse((self.root / "analysis").exists())

    def test_symlink_analysis_is_not_followed(self):
        self.source.write_bytes(b"DMS!")
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "analysis").symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
