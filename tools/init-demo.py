#!/usr/bin/env python3
"""Inspect an original Amiga demo without altering it or running external tools."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

HUNK_MAGIC = b"\x00\x00\x03\xf3"
SABB = b"SABB"


def require_dir(path):
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise ValueError(f"Not a real directory: {str(path)!r}")


def open_regular(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"Not a regular file (symlinks are not allowed): {str(path)!r}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Not a regular file: {str(path)!r}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def inspect(root, relative):
    path = Path(relative)
    if path.is_absolute() or len(path.parts) != 2 or path.parts[0] != "original" or ".." in path.parts:
        raise ValueError("Pass an existing file directly under original/, e.g. original/demo_xyz")
    require_dir(root / "original")
    source = root / path
    digest = hashlib.sha256()
    size, head, prev, marker = 0, b"", b"", None
    with open_regular(source) as handle:
        before = os.fstat(handle.fileno())
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
            if size == 0:
                head = chunk[:4]
            if marker is None:
                joined = prev + chunk
                at = joined.find(SABB)
                if at >= 0:
                    marker = size - len(prev) + at
                prev = joined[-3:]
            size += len(chunk)
        after = os.fstat(handle.fileno())
    if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
        after.st_size, after.st_mtime_ns, after.st_ctime_ns
    ) or size != after.st_size:
        raise ValueError("The original changed during inspection; no report was written.")
    fmt = ("Amiga HUNK executable signature" if head == HUNK_MAGIC else
           "DMS disk-image signature" if head == b"DMS!" else "unknown")
    return {"schema_version": 1, "source": path.as_posix(), "size_bytes": size,
            "sha256": digest.hexdigest(), "signature_hex": head.hex(), "format": fmt,
            "sabb_marker_offset": marker,
            "notes": ["Signature only, not a validation of the executable or disk image.",
                      "A literal SABB marker alone does not establish that the file is packed."]}


def write_report(root, report):
    directory = root / "analysis"
    directory.mkdir(exist_ok=True)
    require_dir(directory)
    payload = (json.dumps(report, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    target = directory / ("init-" + hashlib.sha256(payload).hexdigest() + ".json")

    def unchanged():
        with open_regular(target) as existing:
            if existing.read(len(payload) + 1) != payload:
                raise ValueError(f"Existing report differs; not overwriting {target.name}")
        return target, False

    try:
        return unchanged()
    except FileNotFoundError:
        pass
    fd, temporary = tempfile.mkstemp(prefix=".init-demo-", dir=directory)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        try:
            os.link(temporary, target)
        except FileExistsError:
            return unchanged()
        return target, True
    finally:
        os.unlink(temporary)


def validate_metadata(root, target):
    with open_regular(target) as handle:
        metadata = json.load(handle)
    if not isinstance(metadata, dict) or type(metadata.get("schema_version")) is not int or metadata["schema_version"] != 1:
        raise ValueError("Unsupported demo.json schema version")
    original = metadata.get("original")
    if (not isinstance(original, dict) or not isinstance(original.get("path"), str)
            or not isinstance(original.get("sha256"), str)):
        raise ValueError("demo.json must set original.path and original.sha256")
    report = inspect(root, original["path"])
    if report["sha256"] != original["sha256"]:
        raise ValueError("Original SHA-256 mismatch; demo.json was not changed")
    return report


def initialize(root):
    target = root / "demo.json"
    try:
        # lstat distinguishes absence from a dangling symlink or missing original.
        target.lstat()
    except FileNotFoundError:
        pass
    else:
        return validate_metadata(root, target), target, False

    directory = root / "original"
    require_dir(directory)
    candidates = sorted(p.name for p in directory.iterdir()
                        if not p.name.startswith(".") and not stat.S_ISDIR(p.lstat().st_mode))
    if not candidates:
        raise ValueError("No original found; put one file directly under original/")
    if len(candidates) != 1:
        raise ValueError("Multiple originals found; keep one under original/: "
                         + ", ".join(repr(name) for name in candidates))
    report = inspect(root, "original/" + candidates[0])
    metadata = {"schema_version": 1, "original": {
        "path": report["source"], "sha256": report["sha256"],
    }}
    payload = (json.dumps(metadata, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    fd, temporary = tempfile.mkstemp(prefix=".init-demo-", dir=root)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        try:
            os.link(temporary, target)
        except FileExistsError:
            return validate_metadata(root, target), target, False
        return report, target, True
    finally:
        os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", nargs="?", help="optional original/<filename> for a standalone fingerprint report")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="project root (default: cwd)")
    args = parser.parse_args()
    try:
        root = args.repo.resolve(strict=True)
        require_dir(root)
        if args.original is None:
            report, target, created = initialize(root)
            caption = "Metadata written" if created else "Metadata already current"
        else:
            report = inspect(root, args.original)
            target, created = write_report(root, report)
            caption = "Report written" if created else "Report already current"
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"init-demo: {exc}\n")
    print(f"{report['format']}; {report['size_bytes']} bytes; SHA-256 {report['sha256']}")
    print(f"{caption}: {target.relative_to(root)}")


if __name__ == "__main__":
    main()
