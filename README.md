# Amiga Demo Template

A reusable restoration workspace for Amiga demos by Mr Magoo / Fenzie
(The Young Ones, later DefJam). Based on the working development setups of
The Mighty Copperlist and Vortex 42 Party Demo 2.

This private template contains no historical demo binaries, graphics, music,
Kickstart images or emulator binaries. Replace this README with the production
README using the outline in [RESTORATION.md](RESTORATION.md).

## Start a project

1. On GitHub, use **Use this template → Create a new repository**. Choose a
   production-specific name, e.g. `TYO-Arvika-Demo1`. Keep it private until
   ready for publication.
2. Clone the new repository and open its root in VS Code.
3. Place exactly one unchanged original in `original/`.
4. Run **Amiga: Initialize Demo** from **Tasks: Run Task**. The task creates
   `demo.json` with the original's project-relative path and SHA-256.
5. Run **Amiga: Analyze Original** and open `analysis/generated/report.json`.
   Follow [RESTORATION.md](RESTORATION.md) before editing `src/main.s`.

Neither task asks you to rename the original or edit VS Code settings. The
existing build and legacy emulator presets still use their `amiga.*` settings.

## Debug the original

Choose **Copperline: Debug Original** in VS Code. Its preparation task checks
the original from `demo.json` and stages a copy at `build/run/original/demo`.
Copperline can write to the directory it launches from, so it only sees the
staging directory, never `original/`. If preparation fails, do not choose
**Debug Anyway**. The existing Kickstart 1.2/ADF configuration remains separate.

This new configuration starts a HUNK executable with the A500/Kickstart 1.3
profile and pauses at its entry. An unpacked `payload.raw` is a memory image,
not a runnable DOS program. For Test The Sprite, set an instruction breakpoint
at `$4D000` after entry and continue to investigate the unpacker handoff.

## Layout

```text
.vscode/        Shared tasks, launch configurations and project settings
original/       Unmodified historical executable
analysis/       Disassembly, archival reconstruction and research notes
assets/         Binary assets consumed by the assembler
  preview/      PNG, WAV and optional video previews
src/            Maintained restored assembly
  main.s        Entry point (initially a smoke test)
tools/          Verification and production-specific restoration scripts
build/          Generated locally; ignored by Git
RESTORATION.md   Restoration workflow and production README outline
```

Empty directories are retained with `.gitkeep`; remove those placeholders when
adding real files if desired. Keep required `.bin` assets tracked in Git.

## Development environment

Install vasm (`vasmm68k_mot`) and vlink on PATH. For macOS, if your tools are
installed in `~/Developer/amiga/tools/bin`, add this to `~/.zprofile` and restart
VS Code:

```sh
export PATH="$HOME/Developer/amiga/tools/bin:$PATH"
```

Use VS Code user settings (not repository settings) for machine-specific paths.
Adjust this example to your own installation. All paths except `amiga.baseDir`
are relative to that directory.

```jsonc
{
    "amiga.baseDir": "/Users/yourname/Developer/amiga",
    "amiga.copperlineBin": "emulators/Copperline.app/Contents/MacOS/copperline",
    "amiga.copperlineCtl": "emulators/Copperline.app/Contents/MacOS/copperline-ctl",
    "amiga.fsUaeBin": "emulators/FS-UAE.app/Contents/MacOS/fs-uae",
    "amiga.bootstrapRom": "firmwares/amiga-boot-a1000.rom",
    "amiga.kickstart1.2": "firmwares/kick33180.A500",
    "amiga.kickstart1.3": "firmwares/kick34005.A500",
    "amiga.kickstartDisk1.2": "firmwares/kickdisks/kickstart-1.2.adf"
}
```

Install the recommended Amiga Assembly extension (`prb28.amiga-assembly`) for
the debug configuration. Use legally obtained firmware images stored outside
this repository.

## Build and run

Press **Cmd+Shift+B** to build. Alternatively, from the repository root:

```sh
mkdir -p build
vasmm68k_mot -m68000 -Fhunk -linedebug -no-opt -o build/GROUP-Demo-2026.o src/main.s
vlink -bamigahunk -Bstatic -kick1 -o build/GROUP-Demo-2026 build/GROUP-Demo-2026.o
```

Replace the sample name with the configured refined filename. The smoke test
returns immediately to AmigaDOS and deliberately displays nothing.

### Tasks

| Task | Purpose |
|---|---|
| Amiga: Prepare | Create build directory |
| Amiga: Assemble | Assemble main.s |
| Amiga: Build | Assemble and link refined executable (default) |
| Amiga: Clean | Remove refined executable and object file; does not remove ADFs |
| Amiga: ADF Original | Create bootable ADF from original using copperline-ctl |
| Amiga: ADF Refined | Build and create bootable ADF |

### Launch configurations

| Emulator | Version | Machine | Method |
|---|---|---|---|
| FS-UAE | Original | A1000 KS1.2 | Executable as virtual floppy |
| FS-UAE | Refined | A1000 KS1.2 | Executable as virtual floppy |
| FS-UAE | Refined | A500 KS1.3 | Executable as virtual floppy |
| Copperline | Original | A1000 KS1.2 | Bootable ADF |
| Copperline | Refined | A1000 KS1.2 | Bootable ADF |
| Copperline | Refined | A500 KS1.3 | Direct --run |
| Copperline | Refined | A500 KS1.3 | Bootable ADF |
| Copperline | Refined | A500 KS1.3 | Amiga Assembly debugger |

For A1000 Copperline launches, boot Kickstart from its disk and switch to the
demo ADF when needed. The original configurations need an actual original file.
Use ADF boot as a compatibility baseline; direct launch may leave different
hardware state. See [Copperline issue #1155](https://github.com/CopperlineHQ/Copperline/issues/1155).

The tasks, launch and extension configurations are copied unchanged from both
existing restoration projects. Test compatibility per production; old demos
may depend on particular machines, Kickstart versions or memory layouts.

## Publication

Keep generated build outputs, ROMs and machine-local configuration out of Git.
Review rights to third-party music, graphics and code before making a repository
public. No blanket licence is included: choose appropriate terms per production.
