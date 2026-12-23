# Amiga Demo Restoration Toolkit

Amiga-Demo-Template is the upstream for reusable tools, project structure, VS Code tasks and documentation. Adopt reviewed changes selectively and record the upstream commit. A demo checkout vendors the tools it needs; building or analyzing a demo must not require access to this private template.

## Baseline and lessons

- The initializer fingerprints the original and recognizes signatures. A HUNK signature is not a parsed executable, and absence of SABB is not evidence that a file is unpacked. The existing verifier compares one CODE hunk, including relocations. The shared VS Code build/launch/ADF setup already exists.
- Mighty Copperlist demonstrates a useful archival check: 57,748 identical code/data bytes and 46 matching relocations. This is separate from runtime behavior and from later refinements.
- Arvika demonstrates checksum-checked unpacking and extraction from known layouts. Its unpacker is specific to that original and needs stricter bounds and no-clobber output before reuse. The VBlank fix also shows why direct launch and ADF boot must be tested separately.
- Test The Sprite has a short B2 byte-run unpacker, not SABB. A recipe tied to the exact original is safer than guessing based on a marker in the data.

## Delivery sequence

1. **Pilot: Test The Sprite.** Define versioned demo metadata, hash and parse the supported HUNK, decode the reviewed recipe, run IRA, and report hashes, addresses, relocations and printable-ASCII candidates. Keep the original and recovered source untouched. Check the decoded payload against an offline reference, then compare it independently with emulator RAM at entry. A linear IRA listing is not recovered source.
2. **Broaden format support.** Add a bounded multi-hunk parser for CODE/DATA/BSS, memory flags and relocation variants. Add safe SABB support using Arvika as a separate regression, and explicit handling for plain, unsupported and ambiguous inputs. Keep each format and its synthetic fixtures in a small PR.
3. **Improve source recovery.** Report candidate credits and custom-chip references with offsets and evidence. Keep annotations separate from generated output. Describe graphics/audio layouts declaratively where verified, then export assets and previews without asserting unknown layouts.
4. **Build, verify and document.** Compare archival builds independently from intentional fixes. Add bootable ADF and emulator checks with exact machine, Kickstart and launch method. Generate reproducible documentation fragments without replacing hand-written history or credits.
5. **Collection.** After individual restorations, prototype a two-demo bootable disk and confirm return-to-menu behavior before adding menu music and graphics.

Changes go through PRs here first. Distribute only reviewed files; never bulk-replace per-demo settings, original binaries, assets or source. Keep a project’s original SHA-256, external tool version and runtime status distinct from heuristics and reference matches.
