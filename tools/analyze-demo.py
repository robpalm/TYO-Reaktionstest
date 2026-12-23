#!/usr/bin/env python3
"""Run the first-pass Amiga demo analysis described by demo.json."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from demo_unpack import decode_b2
from verify_hunk import read_hunk_bytes

OUTPUT_DIR = "analysis/generated"
REPORT = "report.json"
PAYLOAD = "payload.raw"
LISTING = "disassembly.asm"
MANIFEST = ".toolkit-outputs.json"
OUTPUT_NAMES = {REPORT, PAYLOAD, LISTING}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def project_path(root, relative, directory):
    path = Path(relative)
    if path.is_absolute() or path.parts[:1] != (directory,) or ".." in path.parts:
        raise ValueError(f"expected a project-relative path under {directory}/")
    path = root / path
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"symlink paths are not supported: {relative}")
    return path


def read_output(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"refusing to alter non-regular output: {path.name}")
    return path.read_bytes() if path.exists() else None


def write_output(path, data, previous):
    if previous == data:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / path.name
        candidate.write_bytes(data)
        if previous is None:
            os.link(candidate, path)
        else:
            if read_output(path) != previous:
                raise ValueError(f"output changed during analysis: {path.name}")
            os.replace(candidate, path)


def publish_outputs(directory, outputs):
    """Publish only reserved files, with no silent adoption of foreign files."""
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / ".toolkit-lock"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError(f"{OUTPUT_DIR} is locked by another analysis") from error
    try:
        manifest = directory / MANIFEST
        previous_manifest = read_output(manifest)
        previous_hashes = {}
        if previous_manifest is not None:
            try:
                previous = json.loads(previous_manifest)
                previous_hashes = previous["files"]
                if (previous["schema_version"] != 1
                        or not isinstance(previous_hashes, dict)
                        or not previous_hashes.keys() <= OUTPUT_NAMES
                        or REPORT not in previous_hashes
                        or any(not re.fullmatch(r"[a-f0-9]{64}", digest)
                               for digest in previous_hashes.values())):
                    raise ValueError("unexpected ownership data")
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(f"invalid ownership manifest: {manifest.name}") from error

        # Preflight the entire set, including files an incomplete run won't
        # produce, before modifying any artifact or its ownership manifest.
        existing = {}
        for name in sorted(OUTPUT_NAMES):
            old = read_output(directory / name)
            if old is not None and sha256(old) != previous_hashes.get(name):
                raise ValueError(f"refusing to overwrite or remove unowned or edited output: {name}")
            existing[name] = old

        for name in (PAYLOAD, LISTING):
            path = directory / name
            if name in outputs:
                write_output(path, outputs[name], existing[name])
            elif existing[name] is not None:
                if read_output(path) != existing[name]:
                    raise ValueError(f"output changed during analysis: {name}")
                path.unlink()

        write_output(directory / REPORT, outputs[REPORT], existing[REPORT])
        content = json_bytes({
            "schema_version": 1,
            "files": {name: sha256(data) for name, data in outputs.items()},
        })
        write_output(manifest, content, previous_manifest)
    finally:
        lock.rmdir()


def ira_listing(executable, data, address):
    ira = shutil.which(executable)
    if not ira:
        return None, {"status": "unavailable", "reason": "IRA was not found on PATH or at --ira"}
    source = "original.hunk" if address is None else PAYLOAD
    options = ["-INFO"] if address is None else ["-BINARY", f"-OFFSET=${address:X}"]
    command = [*options, "-A", source, LISTING]
    with tempfile.TemporaryDirectory(prefix="amiga-ira-") as work:
        work = Path(work)
        (work / source).write_bytes(data)
        try:
            result = subprocess.run(
                [str(Path(ira).resolve()), *command], cwd=work, timeout=60,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return None, {"status": "failed", "reason": type(error).__name__}

        output = work / LISTING
        if result.returncode or not output.is_file() or not output.stat().st_size:
            tail = result.stdout.decode(errors="replace")[-500:].strip()
            return None, {
                "status": "failed", "reason": f"IRA did not produce a listing (exit {result.returncode})",
                "output_tail": tail.replace(str(work), "<temporary directory>"),
            }
        banner = re.search(rb"(?m)^IRA V[^\r\n]+", result.stdout)
        listing = output.read_bytes()
        return listing, {
            "status": "generated",
            "type": "linear IRA listing",
            "source": "original HUNK" if address is None else "unpacked payload",
            "path": f"{OUTPUT_DIR}/{LISTING}",
            "arguments": command,
            "version_banner": banner.group().decode(errors="replace") if banner else None,
            "sha256": sha256(listing),
        }


def unpack_payload(recipe, code):
    if recipe is None:
        return None, {"status": "not_configured", "reason": "no reviewed unpacking recipe"}
    if recipe.get("format") != "rle-b2-v1":
        return None, {"status": "unsupported", "format": recipe.get("format")}
    offset, address = recipe["code_offset"], recipe["load_address"]
    if type(offset) is not int or not 0 <= offset < len(code):
        raise ValueError("invalid unpack offset")
    if type(address) is not int or not 0 <= address <= 0xFFFFFF or address % 2:
        raise ValueError("invalid 68000 load address")
    payload = decode_b2(code[offset:], recipe["size_bytes"])
    payload_hash = sha256(payload)
    if payload_hash != recipe["sha256"]:
        raise ValueError(f"unpacked SHA-256 mismatch: got {payload_hash}")
    if address + len(payload) > 0x1000000:
        raise ValueError("payload exceeds 68000 address space")
    return payload, {
        "status": "verified",
        "format": recipe["format"], "identification": "configured original SHA-256",
        "source_code_offset": offset, "load_address": address, "size_bytes": len(payload),
        "sha256": payload_hash, "matches_reference": True, "path": f"{OUTPUT_DIR}/{PAYLOAD}",
    }


def load_original(root):
    metadata = root / "demo.json"
    if metadata.is_symlink():
        raise ValueError("demo.json must not be a symlink")
    if not metadata.exists():
        raise ValueError("demo.json was not found; run Amiga: Initialize Demo first")
    if not metadata.is_file():
        raise ValueError("demo.json must be a regular file")
    config = json.loads(metadata.read_text(encoding="utf-8"))
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise ValueError("unsupported demo.json schema version")
    original = config["original"]
    source = project_path(root, original["path"], "original")
    if not source.is_file():
        raise ValueError("the configured original is not a regular file")
    data = source.read_bytes()
    digest = sha256(data)
    if digest != original["sha256"]:
        raise ValueError(f"original SHA-256 mismatch: got {digest}")
    return config, data, digest


def analyze(root, executable, no_ira):
    config, data, digest = load_original(root)
    original = config["original"]
    is_hunk = data.startswith(bytes.fromhex("000003f3"))
    sabb = data.find(b"SABB")
    report = {
        "schema_version": 2,
        "original": {
            "path": original["path"], "sha256": digest, "size_bytes": len(data),
            "format": "amiga-hunk" if is_hunk else "unknown",
            "signature_hex": data[:4].hex(),
            "sabb_literal_offset": sabb if sabb >= 0 else None,
        },
        "hunk": {"status": "unsupported", "reason": "not an Amiga HUNK executable"},
        "unpack": {"status": "not_attempted"},
        "disassembly": {"status": "skipped" if no_ira else "not_attempted"},
        "runtime_verification": "not performed",
    }
    outputs = {}
    if is_hunk:
        try:
            allocation, code, relocs = read_hunk_bytes(data, original["path"])
            if any(target != 0 or off % 2 or off + 4 > len(code) for target, off in relocs):
                raise ValueError("invalid single-HUNK relocation target or offset")
        except (ValueError, struct.error) as error:
            report["hunk"] = {"status": "unsupported_or_invalid", "reason": str(error)}
        else:
            report["hunk"] = {
                "status": "parsed",
                "segments": [{"index": 0, "type": "HUNK_CODE",
                              "allocated_bytes": allocation * 4, "size_bytes": len(code),
                              "sha256": sha256(code)}],
                "relocations": [{"target_hunk": target, "code_offset": off}
                                for target, off in relocs],
            }
            payload, report["unpack"] = unpack_payload(config.get("unpack"), code)
            if payload is not None:
                outputs[PAYLOAD] = payload
            sample = payload if payload is not None else code
            report["heuristics"] = {
                "source": "unpacked payload" if payload is not None else "HUNK_CODE",
                "printable_ascii": [
                    {"offset": match.start(), "text": match.group().decode("ascii")}
                    for match in re.finditer(rb"[\x20-\x7e]{8,}", sample)
                ],
            }
            if not no_ira:
                listing, report["disassembly"] = ira_listing(
                    executable, data if payload is None else payload,
                    report["unpack"].get("load_address"),
                )
                if listing is not None:
                    outputs[LISTING] = listing
    outputs[REPORT] = json_bytes(report)
    publish_outputs(project_path(root, OUTPUT_DIR, "analysis"), outputs)
    for step in ("hunk", "unpack", "disassembly"):
        details = report[step]
        if details["status"] in {"unsupported", "unsupported_or_invalid", "unavailable", "failed"}:
            reason = details.get("reason", details.get("format"))
            print(f"{step}: {details['status']} ({reason})", file=sys.stderr)
    return f"{OUTPUT_DIR}/{REPORT}"


def prepare_original(root):
    """Stage a separate copy: Copperline mounts its program directory read/write."""
    _, data, _ = load_original(root)
    if not data.startswith(bytes.fromhex("000003f3")):
        raise ValueError("Copperline Debug Original requires a HUNK executable; use the ADF launch for disk images")

    relative = "build/run/original/demo"
    target = project_path(root, relative, "build")
    target.parent.mkdir(parents=True, exist_ok=True)
    if any(entry.name != target.name for entry in target.parent.iterdir()):
        raise ValueError("unexpected files in build/run/original/; move them aside before launching")
    with tempfile.NamedTemporaryFile(dir=target.parent.parent) as temp:
        temp.write(data)
        temp.flush()
        try:
            os.link(temp.name, target)
        except FileExistsError:
            if target.is_symlink() or not target.is_file() or target.read_bytes() != data:
                raise ValueError(f"refusing to overwrite {relative}; move the old launch copy aside")
    return relative


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--ira", default="ira", help="IRA command or path")
    parser.add_argument("--no-ira", action="store_true", help="write only static analysis")
    parser.add_argument("--prepare-original", action="store_true",
                        help="stage the verified HUNK original for Copperline")
    args = parser.parse_args()
    try:
        root = args.project.resolve()
        report = prepare_original(root) if args.prepare_original else analyze(root, args.ira, args.no_ira)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Analysis failed: {error}", file=sys.stderr)
        return 1
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
