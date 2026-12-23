# Amiga demo restoration workflow

The goal is to preserve the original production and recover readable source,
not rewrite the demo from scratch. Keep historical reconstruction distinct
from intentional modern fixes. Document discoveries and credit contributors.

## 1. Preserve and identify

Use **Amiga: Initialize Demo** and **Amiga: Analyze Original** for the first pass.
Read `analysis/generated/report.json`; save manual notes outside that generated directory.

- Save the original executable unchanged in `original/`; retain source disk
  provenance, production title, group, date, credits and archive links.
- Record byte length and SHA-256 (`shasum -a 256 original/NAME` on macOS).
- Test the original on its intended machine and Kickstart; record symptoms,
  emulator/version, memory configuration and launch method.
- Inspect executable format and compression before attempting disassembly.

## 2. Recover

See the [toolkit roadmap](TOOLKIT.md) and [analysis tool](tools/README.md#first-pass-analysis)
for the automated first pass on supported originals.

- Unpack if necessary using a production-specific tool; record memory origin,
  output size and checksums. Preserve useful intermediate analysis in `analysis/`.
- Disassemble 68000 code and distinguish instructions, tables, graphics, music,
  workspace and relocation entries. Keep uncertain interpretations labelled.
- Extract binary assets into `assets/`; document formats, sizes and offsets.
  Put human-readable PNG/WAV previews in `assets/preview/`.
- Reconstruct an archival source in `analysis/` where feasible. Verify against
  the unpacked image or executable content using a suitable comparison tool.
  Record exactly what is identical and what differs.

## 3. Refine in small steps

- Place maintained source in `src/`. Start with a minimally changed baseline.
- Replace hardcoded addresses with labels and correct allocations where needed.
- Understand CODE, DATA, DATA_C and BSS placement before changing sections;
  DMA-visible buffers need Chip RAM. Preserve original timing and visuals.
- Audit interrupt sources, vectors, pending requests, DMA and OS state; save and
  restore what the demo changes. Do not rely on floppy boot side effects.
- Add a clean exit and allocation failure paths where practical. Ensure DMA
  can no longer access memory before freeing it.
- Split source by purpose only when it improves readability; keep include order
  and layout dependencies explicit. Use English comments explaining intent.
- Commit each verified step; keep functional fixes separate from reorganization.

## 4. Validate

Record results rather than assuming success. Compare original and refined on
FS-UAE and Copperline, A1000/Kickstart 1.2 and A500/Kickstart 1.3 when relevant.
Compare direct and ADF launch, visual effects, music tempo, exit, repeated
launches and memory requirements. Note untested configurations explicitly.

## 5. Document and publish

Use the following outline for the production README (replace placeholders with
verified facts, omit irrelevant sections):

```markdown
# Production title
**Group · Place/date · Original author/alias**
Restored and modernized by Fenzie in YYYY.

## History and credits
Original release, archive links, original authors and contributors.

## Preservation and restoration
Original provenance, size and SHA-256; recovery method and limitations.

## Technical architecture
Hardware effects, memory, graphics and audio; meaningful diagrams or previews.

## Project layout
Actual directories, source modules and binary assets.

## Build and run
Requirements, project settings, shared tasks and launch configurations.
Copy the relevant build/run sections from the template README.

## Compatibility and verification
Test matrix with observed results; historical reconstruction verification.

## Restoration history
Milestones, intentional changes, unresolved issues and discoveries.

## Acknowledgements
Credit original contributors, tools and external debugging assistance.

## Rights and licensing
State applicable terms only after checking ownership and permissions.
```

Before publication, inspect `git status`, tracked assets, hashes, relative
README links and build instructions. Confirm a fresh checkout can build and
run where supported. Keep ROMs, emulator binaries, credentials, personal
absolute paths and generated build output out of the repository. Document any
unresolved issues rather than silently claiming compatibility.
