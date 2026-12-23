import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "analyze-demo.py"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class AnalyzeDemoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "original").mkdir()
        self.source = self.root / "original" / "sample"
        header = struct.pack(">8I", 0x3F3, 0, 1, 0, 0, 3, 0x3E9, 3)
        self.original = header + b"abHELLO!!!\xb2\x01" + struct.pack(">I", 0x3F2)
        self.source.write_bytes(self.original)
        self.config = {
            "schema_version": 1,
            "original": {"path": "original/sample", "sha256": digest(self.original)},
            "unpack": {"format": "rle-b2-v1", "code_offset": 0, "load_address": 0x4D000,
                       "size_bytes": 10, "sha256": digest(b"abHELLO!!!")},
        }
        self.write_config()
        self.generated = self.root / "analysis" / "generated"
        self.report = self.generated / "report.json"
        self.ira = self.root / "fake ira"

    def write_config(self):
        (self.root / "demo.json").write_text(json.dumps(self.config))

    def make_ira(self):
        self.ira.write_text(
            "#!/bin/sh\n"
            "case \"$1\" in\n"
            '  -BINARY) test "$2" = \'-OFFSET=$4D000\' && test -f "$4" || exit 17; out=$5 ;;\n'
            '  -INFO) test -f original.hunk || exit 18; out=$4 ;;\n'
            '  *) exit 19 ;;\n'
            "esac\n"
            "printf 'IRA Vtest\\n'\n"
            'printf "first pass\\n" > "$out"\n'
        )
        self.ira.chmod(0o755)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            cwd=self.root, capture_output=True, text=True, timeout=15,
        )

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "analysis/generated/report.json")
        return json.loads(self.report.read_text())

    def test_static_report_and_safe_rerun(self):
        report = self.assert_ok(self.run_cli("--no-ira"))
        self.assertEqual(report["hunk"]["segments"][0]["size_bytes"], 12)
        self.assertEqual(report["hunk"]["relocations"], [])
        self.assertEqual(report["disassembly"], {"status": "skipped"})
        self.assertEqual(report["runtime_verification"], "not performed")
        self.assertEqual(report["unpack"]["path"], "analysis/generated/payload.raw")
        self.assertEqual((self.generated / "payload.raw").read_bytes(), b"abHELLO!!!")
        self.assertEqual(report["heuristics"]["printable_ascii"][0]["offset"], 0)
        before = self.report.stat().st_mtime_ns
        self.assertEqual(self.assert_ok(self.run_cli("--no-ira")), report)
        self.assertEqual(self.report.stat().st_mtime_ns, before)
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_wrong_original_and_wrong_output_hash(self):
        self.source.write_bytes(b"modified")
        self.assertIn("original SHA-256 mismatch", self.run_cli("--no-ira").stderr)
        self.source.write_bytes(self.original)
        self.config["unpack"]["sha256"] = "0" * 64
        self.write_config()
        self.assertIn("unpacked SHA-256 mismatch", self.run_cli("--no-ira").stderr)
        self.assertFalse(self.generated.exists())

    def test_missing_ira_and_working_adapter(self):
        report = self.assert_ok(self.run_cli("--ira", str(self.ira)))
        self.assertEqual(report["disassembly"]["status"], "unavailable")
        self.assertEqual(report["unpack"]["status"], "verified")
        self.make_ira()
        report = self.assert_ok(self.run_cli("--ira", str(self.ira)))
        self.assertEqual(report["disassembly"]["version_banner"], "IRA Vtest")
        self.assertEqual(report["disassembly"]["source"], "unpacked payload")
        self.assertEqual((self.generated / "disassembly.asm").read_text(), "first pass\n")
        self.assertEqual(self.assert_ok(self.run_cli("--ira", str(self.ira))), report)

    def test_no_recipe_can_list_the_original(self):
        del self.config["unpack"]
        self.write_config()
        self.make_ira()
        report = self.assert_ok(self.run_cli("--ira", str(self.ira)))
        self.assertEqual(report["hunk"]["status"], "parsed")
        self.assertEqual(report["unpack"]["status"], "not_configured")
        self.assertEqual(report["disassembly"]["source"], "original HUNK")
        self.assertEqual(report["heuristics"]["source"], "HUNK_CODE")
        self.assertFalse((self.generated / "payload.raw").exists())

    def test_unknown_recipe_and_stale_outputs(self):
        self.make_ira()
        self.assert_ok(self.run_cli("--ira", str(self.ira)))
        self.config["unpack"]["format"] = "unknown"
        self.write_config()
        report = self.assert_ok(self.run_cli("--no-ira"))
        self.assertEqual(report["unpack"], {"status": "unsupported", "format": "unknown"})
        self.assertFalse((self.generated / "disassembly.asm").exists())
        self.assertFalse((self.generated / "payload.raw").exists())

    def test_unsupported_format_reports_fingerprint(self):
        self.source.write_bytes(b"DMS!")
        self.config["original"]["sha256"] = digest(b"DMS!")
        self.write_config()
        report = self.assert_ok(self.run_cli("--no-ira"))
        self.assertEqual(report["original"]["signature_hex"], "444d5321")
        self.assertEqual(report["hunk"]["status"], "unsupported")
        self.assertEqual(report["unpack"]["status"], "not_attempted")

    def test_declines_foreign_result_even_when_content_matches(self):
        self.generated.mkdir(parents=True)
        foreign = self.generated / "payload.raw"
        foreign.write_bytes(b"abHELLO!!!")
        result = self.run_cli("--no-ira")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unowned or edited output", result.stderr)
        self.assertEqual(foreign.read_bytes(), b"abHELLO!!!")
        self.assertFalse(self.report.exists())

    def test_edited_outputs_preserved_when_they_would_be_removed(self):
        self.make_ira()
        self.assert_ok(self.run_cli("--ira", str(self.ira)))
        listing = self.generated / "disassembly.asm"
        listing.write_text("manual edit")
        prior_report = self.report.read_bytes()
        result = self.run_cli("--no-ira")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unowned or edited output", result.stderr)
        self.assertEqual(listing.read_text(), "manual edit")
        self.assertEqual(self.report.read_bytes(), prior_report)

    def test_symlink_generated_directory_is_not_followed(self):
        other = self.root / "elsewhere"
        other.mkdir()
        self.generated.parent.mkdir()
        self.generated.symlink_to(other, target_is_directory=True)
        result = self.run_cli("--no-ira")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("symlink paths are not supported", result.stderr)
        self.assertEqual(list(other.iterdir()), [])

    def test_prepare_original_is_verified_and_idempotent(self):
        first = self.run_cli("--prepare-original", "--ira", "nonexistent-ira")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout.strip(), "build/run/original/demo")
        staged = self.root / first.stdout.strip()
        self.assertEqual(staged.read_bytes(), self.original)
        self.assertEqual(self.run_cli("--prepare-original").returncode, 0)
        staged.write_bytes(b"manual change")
        self.assertIn("refusing to overwrite", self.run_cli("--prepare-original").stderr)
        self.assertEqual(staged.read_bytes(), b"manual change")
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_prepare_rejects_source_change_and_staging_symlink(self):
        self.source.write_bytes(b"modified")
        self.assertIn("original SHA-256 mismatch", self.run_cli("--prepare-original").stderr)
        self.source.write_bytes(self.original)
        build = self.root / "build"
        build.symlink_to(self.root / "original", target_is_directory=True)
        failed = self.run_cli("--prepare-original")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("symlink", failed.stderr.lower())
        self.assertFalse((self.root / "original" / "run").exists())
