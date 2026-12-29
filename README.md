# Reaktionstest

**The Young Ones · Fenzie · 1988**

I made this Amiga reaction test as a member of The Young Ones. This restoration preserves its rotating TYO logo, sampled audio and playable ten-trial test.

![Refined title screen](assets/preview/refined-a500.png)

## Historical Background

The original title screen identifies The Young Ones. [Janeway's group entry](https://janeway.exotica.org.uk/author.php?id=5437) lists the production in 1988. I created the entire production, including the code, graphics and audio implementation. I recall developing it in spring 1988 (recollection recorded on 25 December 2026). The exact release date remains unknown.

The audio sample is byte-for-byte identical to the one recovered from Arvika Demo 1, demonstrating a direct connection between the two productions' assets.

## Director's Cut: Reaction Time (2026)

The historical score counts drawing iterations, so it is not a real unit of
time. This branch retains the original title, music, graphics, ten-column
board, random waiting periods and bevelled bars, but displays reaction
times in **milliseconds**.

- The first two bar rows are drawn during blanking. The measurement begins
  when the beam reaches raster line 232, the visible cue at the base of
  the bar. The mouse is polled throughout each PAL field, using a coherent
  nine-bit raster position and counting vertical wraps.
- Nominal PAL time is calculated as
  `round((field_wraps * 312 + raster_line - 232) * 20 / 312)`.
  This gives millisecond readings between the 20 ms visual updates instead
  of artificially restricting every score to a multiple of 20. Display/input
  latency and the nominal PAL clock mean this is not a laboratory-calibrated
  reaction-time instrument.
- The bar grows nine rows per completed 20 ms interval, retaining the original
  full 182-row height (two initial cue rows plus 20 updates). A500 capture
  measured the Refined bar's growth at approximately 400 ms, so the visual
  speed matches the historical game instead of the initial slower DC. Different
  measured times may therefore give the same visible bar height.
- A trial times out at 400 ms, matching the measured historical bar duration. A missed response is shown as `---`, not a
  false measurement. The average is rounded over successful trials only;
  if all ten time out it also reads `---`. The original early-click abort
  is retained, with an explicit message. Right-click exits directly to DOS
  at any time, without returning to the title. No graphics.library text calls are
  made during the measured interval; the score is drawn when it ends.
- The existing three-digit Topaz 8 result boxes stay the same size, with a
  clear unit and timeout explanation at the bottom of the display.

Verification: initial A500/KS1.3 captures recorded 275 ms and 276 ms
with identical bar geometry. After matching the original speed, the HDF
capture shows a 223 ms reaction with the same average and nine timeouts.
The Refined bar filled over 20 captured PAL fields, and the final DC over
21 including the initial cue/display field. A500 and A1000/KS1.2/512 KiB
complete the game; 07D returns to the collection menu. All 27 automated
tests pass. Full overscan removes only the unwanted pixels below the board.

The Original and Refined gameplay remain on `main`; no archived binary,
historical artwork or audio asset has been changed. Director's Cut is
available on `feature/directors-cut`.

## Original and Refined

- **Original:** unchanged archived `original/TYO-Reaktionstest`, an 82,472-byte packed Amiga HUNK executable.
- **Refined:** readable, commented Motorola 68000 source, producing `build/TYO-Reaktionstest-2026` and a bootable ADF.

No packed executable is needed at build or run time.

## The Original Production

The intro displays a 17-frame rotating golden TYO logo above a two-plane pink and white title. The original Copperlist switches bitplane pointers and colour palette at raster line $48. A looping PCM recording plays through Paula channels 0 and 1 and fades in at startup.

Left mouse enters the reaction test. Ten columns grow one at a time after a variable delay derived from the raster counter; click to stop the active column. Without a click a column reaches the original maximum score of 182. The test displays an average after ten attempts. An early click during the final part of the waiting period ends the test, as in the original. Click at the prompt to return to the title.

The game's numeric score counts drawing iterations, not calibrated milliseconds. The original 68000 delay loops are retained, so results depend on CPU speed; later Kickstarts and faster CPUs have not been verified.

![All ten trials completed with the original maximum score](assets/preview/refined-game.png)

## Technical Challenges

The outer loader uses a PowerPacker-style backwards bitstream decoder (offset widths 9, 10, 11 and 11 bits). It reconstructs a 95,860-byte HUNK executable with 65 relocations. The program itself unpacks two further graphics streams with a ByteKiller-compatible backwards decoder and XOR checksum.

The original then clears fixed memory ranges, lays out Copperlists, bitplanes, graphics.library structures and audio data between $50000 and $78000, and modifies the graphics library's Copperlist pointer. The exact archive and all recovered asset hashes are documented in [analysis/baseline.md](analysis/baseline.md).

## Refined Implementation

- No runtime unpacking and no fixed historical RAM addresses.
- All Copperlists, bitplanes and DMA audio data are allocated by the AmigaDOS HUNK loader in CHIP sections.
- Graphics.library is opened and closed dynamically; the system View, Copper pointers and DMA state are restored on exit.
- Audio.device reserves the Paula channels before use, avoiding preemption of other clients; audio interrupts and modulation settings are restored after playback.
- The logo animation uses one update every two PAL frames instead of a CPU busy loop; approximately the original 25Hz speed.
- The original game board, 3D bar masks, variable delay, score and average, and graphics.library text calls are preserved. The original code relied on the default RastPort font: on both tested Kickstarts the wider default font caused the three-digit values to overflow their boxes. Refined explicitly opens resident Topaz 8 for the scores in a separate RastPort (24 pixels per value), retains the original coordinates and closes the font on exit. The prompt still uses the original default font.
- Full overscan: stop the game display after its allocated 256 scanlines. The original Copper window continued beyond the last game-plane row and could fetch neighbouring data, visible as stray pixels below the board. The actual board and timing are unchanged.
- The original exit input is port 2 fire (CIAA bit 7). Refined additionally accepts the right mouse button on port 1 at any point in the program, including waiting periods, active trials and the result screen, returning directly to AmigaDOS. A left click after the results prompt returns to the title only after release, to prevent unintended re-entry; a right click exits directly.

## Recovered Assets

[Title preview](assets/preview/reaction-title.png) · [Rotating logo frame sheet](assets/preview/tyo-logo-frames.png) · [Board preview](assets/preview/reaction-board.png)

The three-plane rotating logo uses 320×28 pixel frames. Seventeen frames are active; the full recovered stream has eighteen frames' worth of storage, including a one-byte alignment offset. The title is a 320×118 two-plane image. The test combines a three-plane fixed board with two dynamic planes in dual-playfield mode, including the original board's right-hand extension.

## Music

The original 70,658-byte signed 8-bit PCM loop is identical to Arvika Demo 1's sample. Both audio channels play it at period $166 and volume $40 (about 9.91 kHz sample rate and 7.13 seconds per loop). I remember that the sampled recording is by Stéphanie of Monaco. A [comment on Arvika Demo 1’s Demozoo entry](https://demozoo.org/productions/1321/) identifies the identical sample as “Young Ones Everywhere” (1986). The title is a strong attribution, but has not been independently verified by matching the commercial recording.

[Original sample as WAV](assets/preview/reaction-sample.wav)

## Build & Run

The common VS Code configuration applies. Configure `amiga.baseDir` and the installed tools/emulators as for the other restorations.

- **Cmd+Shift+B** builds Refined with vasm and vlink.
- **Amiga: ADF Refined** builds a bootable disk.
- **Amiga: ADF Original** wraps the untouched original file.
- Choose **CL 1.3** for direct execution or its ADF variant to boot from disk.
- A1000: load the Kickstart disk and swap to the demo ADF at the Workbench disk prompt.

Refined does not require the private template repository or the original archive at build time.

## Compatibility & Validation

| Configuration | Result |
| --- | --- |
| A500, Kickstart 1.3, PAL, 512 KB Chip | Intro, PCM, all ten attempts, average, return to title, direct exit to DOS |
| A1000, Kickstart 1.2, PAL, 512 KB Chip | Full ten-attempt test and right-click DOS exit verified |
| Later Kickstarts, physical hardware | Not yet tested |

The original and Refined title at the same logo rotation frame match all screen pixels. Before the font fix, the completed ten-trial test (all timeouts, average 182) was also pixel-identical, including the overflowing numbers. After selecting Topaz 8, the ten result boxes and average fit on both tested models; only pixels in the two numeric rows change. Nine aligned half-second audio windows correlate 0.999934–0.999966 at a fixed offset. A timed active click during the first trial stops the bar at 074; nine following timeouts produce an average of 171. All 25 project and decoding tests pass. See [analysis/baseline.md](analysis/baseline.md).

## Original Scrolltext

There is no scrolltext in the original production. The fixed prompt, “Press left mousebutton”, is part of the reconstructed source.

## Preservation & Checksums

The 82,472-byte original remains unchanged, SHA-256 `f91a2dea7a70f021243450794211a1d11cd4ce408b1f5b3282534c791e25408e`. Original graphics, audio and other historical material remain credited to their creators.

## Original Credits

- **Production:** The Young Ones.
- **Code, graphics, design and sound implementation:** Mr Magoo / Fenzie (Robert Palmqvist).
- **Sampled recording:** Stéphanie of Monaco (as I recall); likely “Young Ones Everywhere” (1986).
- Thanks to the original demoscene contributors and those who preserved the executable.
