# Reaktionstest — original analysis and restoration

## Static decoding

The original archive has two HUNKs: a 548-byte loader and one packed DATA hunk with enough allocation for expansion. Its loader implements a PowerPacker-style backwards decoder with 9/10/11/11 offsets. The packed data occupies file $254 through $14223; the final long contains output length $17674 and 27 skipped bits.

- Archive SHA-256: `f91a2dea7a70f021243450794211a1d11cd4ce408b1f5b3282534c791e25408e`
- Decoded executable: 95,860 bytes; SHA-256 `a98265a2d726dda8a4f9176f7220f7544c371424b76e0d80099f0722753b25a9`
- A single 95,548-byte CODE hunk and 65 HUNK_RELOC32 entries targeting that hunk.
- Two inner ByteKiller-compatible graphics streams:
  - code offsets $42a–$ab1: 9,440 bytes, checksum zero, SHA-256 `e52da82f27cc4651f41f1189331cdc6c3d82df4d1d75e6fd1d8f5308126b0f85`.
  - code offsets $ab2–$3c2d: 60,480 bytes, checksum zero, SHA-256 `c838791880aad7a32d597a867c25bd8f8763e0403bf29a9b2ba92e960f554873`.

The recipe `python3 tools/decode-reaction.py` reproduces these three files and hashes under `analysis/generated/decoded/`. It only accepts this exact archived executable. No modification of the original is required.

## Code map (offsets in decoded HUNK_CODE)

| Offset | Purpose |
| --- | --- |
| $0000 | Entry, exec Forbid, graphics.library opening, archive data copied into fixed RAM |
| $00da | PCM register setup |
| $0142 | Fade-in and logo animation |
| $0186 | Test left mouse (CIAA bit 6) or port 2 fire (bit 7) |
| $01a0 | Move logo bitplane addresses by $d20 per iteration |
| $020c | Fade out and return from intro |
| $02a2 | Intro Copperlist |
| $032a | Graphics decompressor |
| $03e2 | Short fade and call game |
| $042a–$3c2d | Two compressed artwork streams |
| $3c32–$15033 | Sample bytes, 70,658 |
| $15034 | Reaction test, fixed bitplanes and graphics.library structures |
| $151a4 | Ten trials using variable raster-derived wait |
| $15200 | Growing 3D bar masks and score counter |
| $152b2 | Compute mean score, display completion prompt |
| $15374 | Game Copperlist with dual playfield |
| $15408 | graphics.library Move/Text to display score |
| $1546a | Board artwork, 3 planes x 47 rows x 40 bytes |
| $16a72 | Right side artwork, 3 planes x 23 rows x 40 bytes (only 3 bytes per row used) |

## Memory and DMA

The original intro clears $54000–$77fff and expands the logo at $664df, title at $50000. The rotating logo starts display at $664e0 (one byte after the raw decoded block's starting address); its three planes each contain 1,120 bytes and the pointer advances 3,360 bytes. The pointer increments through 17 active frames then wraps at $74400. The title is copied into two 8,000-byte plane slots, with a display pointer 800 bytes before the artwork, preserving 20 blank rows. Intro Copperlist is copied to $55000, and channel 0/1 sample pointer is $550ce. Period $166 gives approximately 9,907.5 samples/second.

The game uses a 44-byte stride and three fixed board planes spaced $2c00 apart, plus two separate mutable score/bar planes spaced $2e00 apart. Original graphics.library BitMap and RastPort structures are at $6fe00 and $6ff00, respectively. All of these historical RAM destinations are replaced by linker symbols and appropriate CHIP/BSS sections. The original display used part of the Copperlist memory as its first board plane; the Refined buffers are separate. No visible difference was observed in matched screenshots.

The PCM data matches the Arvika Demo 1 sample byte-for-byte: `da745c375a57a09753feb12b7be44dc705fe6b1e3daff45d6b3a9c231960412c`. The bytes alone do not identify the original recording. Fenzie confirms Stéphanie of Monaco as the performer; the [Arvika Demo 1 Demozoo comment](https://demozoo.org/productions/1321/) identifies the track as “Young Ones Everywhere” (1986), not independently audio-matched.

## Verification

- A500 KS1.3 PAL 512 KiB Chip: original intro screenshot at 30 s, matching Refined logo frame 9 from dump starting 26 s: all 386,640 pixels identical.
- A500 original and Refined ADF run with left click 28 s and capture at 60 s: both show ten full-height bars scored 182, average 182, prompt. All 386,640 pixels identical.
- A500 click prompt at 60 s: intro displayed again at 65 s.
- A500 direct startup with audio enabled, right click at 20 s: return status 0 at 22.790 s.
- A500 original ADF and Refined direct playback: nine half-second aligned left-channel windows (Refined 9–17 s) yield correlation 0.999934–0.999966 with fixed lag 10.969727891 s. No claim of sample-exact emulator output.
- A1000 KS1.2 PAL 512 KiB Chip: kick disk swap at 40 s, left click 80 s, screenshot 110 s: ten completed trials, structurally identical display to A500. A separate run clicked right at 80 s, returned to the DOS 1.2 prompt at 85 s.
- 25 tests pass including the complete archive decode, checksummed inner streams, asset verification and bounds checks.
- Historical reaction score is a count of drawing iterations, not milliseconds. No timing calibration or later CPU validation claimed.

- A500 active reaction click at 30.65 s after entering at 28 s: first bar stops with displayed score 073; subsequent nine timeouts 182 and mean 171, confirming actual interactive response and average calculation.
- Standalone build from only src/ and assets/ completed with vasm/vlink.

## Score-font correction

The original executable uses InitRastPort at $15132, SetAPen and Text, but never chooses a font. Its full ten-trial screenshot on A1000/KS1.2 is pixel-identical to the A500/KS1.3 original: the default font renders three digits too wide for the result boxes and average. This depends on the system font, not on the original positioning or restoration.

Refined opens the resident 8-pixel Topaz font through OpenFont and applies it with SetFont only to the score RastPort. Both the individual score positions and average coordinates are unchanged. The prompt uses the original default font, and the explicit font is released through CloseFont when exiting. Rendered all-timeout A500 and A1000 output is pixel-identical across models: all ten numbers have 4–5 display pixels of horizontal clearance from their yellow boundaries, average is inside its blue box. Relative to the pre-fix original image, exactly 5,544 pixels changed, all within the two numeric rows; the bars, artwork and prompt are unchanged.

A500 click at 30.65 s gives displayed score 074, followed by nine 182s and average 171. The scoring counter and logic are unmodified; fewer pixels per text operation can slightly alter the iteration cadence, which was never calibrated in milliseconds. Direct right-click exit returned status 0 at 22.758 s, and all 25 tests passed after the font correction.

## Authorship

Robert Palmqvist (Fenzie) confirmed on 23 December 2026 that he created the entire production, including its graphics. Fenzie also confirmed that he sampled Stéphanie of Monaco; the exact release date remains undocumented.
