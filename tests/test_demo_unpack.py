import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from demo_unpack import MAX_OUTPUT_SIZE, decode_b2


class DecodeB2Tests(unittest.TestCase):
    def test_literal_escape_and_runs(self):
        stream = bytes.fromhex("41 b2 00 b2 02 42 b2 ff b2 b2 01")
        self.assertEqual(decode_b2(stream, 259), b"A\xb2BB" + b"\xb2" * 255)

    def test_empty_valid_stream(self):
        self.assertEqual(decode_b2(b"\xb2\x01", 0), b"")

    def test_malformed_stream(self):
        for stream, expected_size, reason in (
            (b"\xb2", 0, "truncated B2 marker"),
            (b"\xb2\x02", 2, "truncated B2 run"),
            (b"A", 1, "missing B2 terminator"),
            (b"\xb2\x01A", 0, "trailing bytes"),
            (b"\xb2\x01", 1, "decoded 0 bytes"),
            (b"A\xb2\x01", 0, "exceeds expected_size"),
            (b"\xb2\xffA\xb2\x01", 2, "exceeds expected_size"),
        ):
            with self.subTest(stream=stream):
                with self.assertRaisesRegex(ValueError, reason):
                    decode_b2(stream, expected_size)

    def test_rejects_invalid_size_before_decoding(self):
        for size in (-1, MAX_OUTPUT_SIZE + 1, 0.0, False):
            with self.subTest(size=size):
                with self.assertRaisesRegex(ValueError, "expected_size must"):
                    decode_b2(b"\xb2\x01", size)
