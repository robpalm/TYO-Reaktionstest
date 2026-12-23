# Restoration tools

Keep project-specific unpackers, extractors and reconstruction tools here.
Document their inputs, outputs, dependencies and exact invocation. Generated
intermediate build outputs belong in `build/`, not `original/`.

## Single-hunk verification

`verify_hunk.py` is copied from The Mighty Copperlist. It compares allocation
size, code/data bytes embedded in a single CODE hunk, and relocation entries
in two supported Amiga HUNK executables. It does not establish runtime
compatibility or full file identity. It intentionally rejects unsupported
formats, including multi-hunk files and memory-flagged allocations.

```sh
python3 tools/verify_hunk.py original/NAME build/historical/NAME
```

Use a suitable project-specific verifier for packed or multi-hunk binaries.
Do not expect the refined executable to match the historical original.

## Initialize or inspect an original

Run **Amiga: Initialize Demo** in VS Code, or run `python3 tools/init-demo.py`
from the project root. With one visible file in `original/`, the tool
creates `demo.json` with its relative path and SHA-256. If there are multiple
candidates it lists them and asks you to resolve the ambiguity. If `demo.json`
already exists, it validates the pinned input and leaves the metadata unchanged.

For the standalone fingerprint report, use an explicit path instead:

```sh
python3 tools/init-demo.py "original/demo_xyz"
```

The script writes a JSON report under `analysis/` with the filename, size,
SHA-256, file signature and the offset of a literal SABB marker, if found.
It recognizes a HUNK header even on a file named `.dms`. A signature or
marker alone does not validate the executable or prove it is packed.
It never modifies, executes or unpacks the original. Rerunning with the same
input reuses the report and refuses to overwrite an edited copy.

Run the initializer tests with:

```sh
python3 -m unittest discover -s tests -p test_init_demo.py -v
```

## First-pass analysis

Python 3.8+; install IRA on PATH only for assembly listings. Start in the demo
checkout and put the unchanged executable in `original/`. The demo's versioned
`demo.json` supplies the exact hashes and unpacking recipe. Schema version 1:

- `original.path`: project-relative path strictly under `original/`.
- `original.sha256`: SHA-256 of that exact executable.
- `unpack.format` (optional): currently only `rle-b2-v1`, for a reviewed byte-run stub.
- `unpack.code_offset`: zero-based byte offset inside `HUNK_CODE`, not a file offset.
- `unpack.load_address`, `unpack.size_bytes`, `unpack.sha256`: expected load address,
  decoded size and independently recorded reference hash. JSON integers are decimal.

```sh
python3 tools/analyze-demo.py
python3 tools/analyze-demo.py --no-ira   # static analysis only; no external tools
python3 -m unittest discover -s tests -v
```

Run **Amiga: Analyze Original** in VS Code or use the commands above. Open
`analysis/generated/report.json`. When available, the decoded bytes and IRA
listing are `analysis/generated/payload.raw` and `analysis/generated/disassembly.asm`.
Hashes appear in the report, not in directory names. The generated folder is
Git-ignored; keep manual annotations outside it. Existing output may only be
updated or removed when it still matches what the tool previously generated.
Move a conflicting edited artifact aside rather than overwriting it.

The analyzer inventories one supported CODE hunk. Unknown input, an unsupported
unpack recipe or missing IRA does not turn a partial result into a verified
one: see the statuses in the report. An original or reference hash mismatch
is an error. ASCII matches are candidates, not credits, and neither a reference
hash nor an IRA listing proves correct runtime behavior.
