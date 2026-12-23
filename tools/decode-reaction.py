#!/usr/bin/env python3
"""Statically decode the preserved Reaktionstest executable and both graphics blocks.

The outer loader is PowerPacker-style (9/10/11/11 offsets); the graphics
blocks use a backwards ByteKiller-compatible stream and XOR checksum.
No emulation or external unpacker is required. This recipe is archive-specific.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

ORIGINAL_SHA = "f91a2dea7a70f021243450794211a1d11cd4ce408b1f5b3282534c791e25408e"
HUNK_SHA = "a98265a2d726dda8a4f9176f7220f7544c371424b76e0d80099f0722753b25a9"
TITLE_SHA = "e52da82f27cc4651f41f1189331cdc6c3d82df4d1d75e6fd1d8f5308126b0f85"
LOGO_SHA = "c838791880aad7a32d597a867c25bd8f8763e0403bf29a9b2ba92e960f554873"

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def unpack_outer(data):
    if len(data) < 8 or len(data) % 4:
        raise ValueError("invalid packed size")
    cursor = len(data)-4
    size = int.from_bytes(data[-4:-1], "big")
    skip = data[-1]
    if not 0 < size <= 0x80000 or skip > 31:
        raise ValueError("invalid output size or padding")
    out = bytearray(size)
    pos = size
    buffer = available = 0

    def bit():
        nonlocal cursor, buffer, available
        if not available:
            cursor -= 4
            if cursor < 0:
                raise ValueError("truncated stream")
            buffer = int.from_bytes(data[cursor:cursor+4], "big")
            available = 32
        value = buffer & 1
        buffer >>= 1
        available -= 1
        return value

    def bits(n):
        value = 0
        for _ in range(n):
            value = value * 2 + bit()
        return value

    bits(skip)
    while pos:
        if not bit():
            count = 1
            while True:
                n = bits(2)
                count += n
                if count > pos:
                    raise ValueError("literal overflow")
                if n != 3:
                    break
            for _ in range(count):
                pos -= 1
                out[pos] = bits(8)
            if not pos:
                break
        kind = bits(2)
        count = kind + 2
        width = (9,10,11,11)[kind]
        if kind == 3 and not bit():
            width = 7
        distance = bits(width) + 1
        if kind == 3:
            while True:
                n = bits(3)
                count += n
                if count > pos:
                    raise ValueError("run overflow")
                if n != 7:
                    break
        if count > pos or distance > size-pos:
            raise ValueError("invalid back-reference")
        for _ in range(count):
            pos -= 1
            out[pos] = out[pos+distance]
    if cursor:
        raise ValueError("unused stream words")
    return bytes(out)

def unpack_graphics(data):
    if len(data) < 12 or len(data) % 4:
        raise ValueError("invalid graphics stream")
    cursor = len(data) - 8
    checksum, size = struct.unpack_from(">II",data,cursor)
    if not 0 < size <= 0x80000:
        raise ValueError("invalid graphics length")
    out = bytearray(size)
    pos = size

    def word():
        nonlocal cursor, checksum
        cursor -= 4
        if cursor < 0:
            raise ValueError("truncated graphics stream")
        value = struct.unpack_from(">I",data,cursor)[0]
        checksum ^= value
        return value

    buffer = word()
    def bit():
        nonlocal buffer
        c = buffer & 1
        buffer >>= 1
        if not buffer:
            v = word()
            c = v & 1
            buffer = (v >> 1)|0x80000000
        return c

    def bits(n):
        value = 0
        for _ in range(n):
            value = value*2 + bit()
        return value

    while pos:
        distance = None
        if not bit():
            if not bit():
                count = bits(3)+1
            else:
                count, distance = 2, bits(8)
        else:
            kind = bits(2)
            if kind == 3:
                count = bits(8)+9
            elif kind == 2:
                count, distance = bits(8)+1,bits(12)
            else:
                count, distance = kind+3,bits(kind+9)
        if count > pos or (distance is not None and not 0<distance<=size-pos):
            raise ValueError("invalid graphics run")
        for _ in range(count):
            pos -= 1
            out[pos] = bits(8) if distance is None else out[pos+distance]
    if cursor or checksum:
        raise ValueError("graphics length/checksum mismatch")
    return bytes(out)

def decode(original):
    if sha(original) != ORIGINAL_SHA:
        raise ValueError("unsupported original SHA-256")
    hunk = unpack_outer(original[0x254:-4])
    if sha(hunk) != HUNK_SHA:
        raise ValueError("unexpected unpacked HUNK")
    code = hunk[32:32+0x5d4f*4]
    title = unpack_graphics(code[0x42a:0xab2])
    logo = unpack_graphics(code[0xab2:0x3c2e])
    if (sha(title),sha(logo)) != (TITLE_SHA,LOGO_SHA):
        raise ValueError("unexpected artwork")
    return hunk,title,logo

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,default=Path.cwd())
    root = parser.parse_args().repo.resolve()
    meta = json.loads((root/"demo.json").read_text())
    source = (root/meta["original"]["path"]).resolve()
    if source.parent != (root/"original").resolve():
        raise ValueError("original must be under original/")
    hunk,title,logo = decode(source.read_bytes())
    directory = root/"analysis/generated/decoded"
    directory.mkdir(exist_ok=True,parents=True)
    records = {}
    for name,data in (("unpacked.hunk",hunk),("title.raw",title),("logo.raw",logo)):
        (directory/name).write_bytes(data)
        records[name] = {"size_bytes":len(data),"sha256":sha(data)}
    (directory/"report.json").write_text(json.dumps(records,indent=2)+"\n")
    print("Decoded and verified outer HUNK + two graphics streams")

if __name__ == "__main__":
    main()
