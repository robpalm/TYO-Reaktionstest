#!/usr/bin/env python3
"""Compare the code/data and relocations of two single-hunk Amiga executables."""

import argparse
from collections import Counter
import struct
import sys
from pathlib import Path


def read_hunk(path):
    return read_hunk_bytes(path.read_bytes(), path)


def read_hunk_bytes(data, path="<bytes>"):
    pos = 0

    def word():
        nonlocal pos
        value = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        return value

    def longword():
        nonlocal pos
        value = struct.unpack_from(">I", data, pos)[0]
        pos += 4
        return value

    if longword() != 0x3F3:
        raise ValueError(f"{path}: missing HUNK_HEADER")
    while True:
        name_words = longword()
        if not name_words:
            break
        pos += name_words * 4
    table_size, first, last = longword(), longword(), longword()
    if (table_size, first, last) != (1, 0, 0):
        raise ValueError(f"{path}: expected one hunk numbered 0")
    allocation_words = longword()
    if allocation_words & 0xC0000000:
        raise ValueError(f"{path}: unsupported hunk memory flags")
    if longword() != 0x3E9:
        raise ValueError(f"{path}: expected HUNK_CODE")
    code_length = longword() * 4
    if code_length > len(data) - pos:
        raise ValueError(f"{path}: truncated HUNK_CODE")
    code = data[pos : pos + code_length]
    pos += code_length
    relocations = []

    while True:
        hunk_type = longword()
        if hunk_type == 0x3EC:  # HUNK_RELOC32
            while count := longword():
                target = longword()
                relocations.extend((target, longword()) for _ in range(count))
        elif hunk_type == 0x3F7:  # HUNK_RELOC32SHORT
            while count := word():
                target = word()
                relocations.extend((target, word()) for _ in range(count))
            if pos % 4:
                word()
        elif hunk_type == 0x3F0:  # HUNK_SYMBOL
            while name_words := longword():
                pos += name_words * 4
                longword()
        elif hunk_type == 0x3F1:  # HUNK_DEBUG
            debug_bytes = longword() * 4
            if debug_bytes > len(data) - pos:
                raise ValueError(f"{path}: truncated HUNK_DEBUG")
            pos += debug_bytes
        elif hunk_type == 0x3F2:  # HUNK_END
            if pos != len(data):
                raise ValueError(f"{path}: unexpected data after HUNK_END")
            return allocation_words, code, sorted(relocations)
        else:
            raise ValueError(f"{path}: unsupported hunk type ${hunk_type:08x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("rebuilt", type=Path)
    args = parser.parse_args()
    try:
        original_size, original_code, original_relocs = read_hunk(args.original)
        rebuilt_size, rebuilt_code, rebuilt_relocs = read_hunk(args.rebuilt)
    except (OSError, ValueError, struct.error) as error:
        print(f"Verification failed: {error}", file=sys.stderr)
        return 2

    errors = []
    if original_size != rebuilt_size:
        errors.append(f"allocation differs: {original_size} vs {rebuilt_size} longwords")
    if original_code != rebuilt_code:
        differences = [
            f"${offset:04x}"
            for offset, (expected, actual) in enumerate(zip(original_code, rebuilt_code))
            if expected != actual
        ]
        errors.append(
            f"HUNK_CODE differs ({len(original_code)} vs {len(rebuilt_code)} bytes); "
            f"first differing offsets: {', '.join(differences[:16]) or 'none'}"
        )
    if original_relocs != rebuilt_relocs:
        missing = list((Counter(original_relocs) - Counter(rebuilt_relocs)).elements())
        extra = list((Counter(rebuilt_relocs) - Counter(original_relocs)).elements())
        errors.append(
            f"relocations differ (target hunk, offset); "
            f"missing: {missing[:10]}, unexpected: {extra[:10]}"
        )
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {len(original_code)} code/data bytes and "
          f"{len(original_relocs)} relocations match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
