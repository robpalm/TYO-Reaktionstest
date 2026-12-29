; Director's Cut: original dual-playfield board and ten reaction trials.
; Measure elapsed PAL frames plus the raster line at the mouse press.
; Bar height advances at 50 Hz independently of the measured milliseconds.
InitBitMap equ -390
InitRastPort equ -198
SetAPen equ -342
MovePen equ -240
DrawText equ -60
SetFont equ -66
OpenFont equ -72
CloseFont equ -78
GameStride equ 44
GamePlaneSize equ $2c00
PALRasterLines equ 312
PALFrameMs equ 20
CueRaster equ 232          ; first two bar rows appear at display lines 231-232
TrialFrames equ 20          ; 400 ms, matches measured historical growth
TrialMaxMs equ TrialFrames*PALFrameMs
PromptWidth equ 38

PrepareGameArtwork:
        ; Three planes of the 320x47 board, inside 44-byte display rows.
        lea GameBoard,a0
        lea GamePlane1+$1ff8,a2
        moveq #2,d1
.plane:
        move.l a2,a1
        moveq #46,d3
.row:
        moveq #39,d2
.byte:
        move.b (a0)+,(a1)+
        dbra d2,.byte
        addq.l #4,a1
        dbra d3,.row
        adda.l #GamePlaneSize,a2
        dbra d1,.plane
        ; Right edge of the board (3 bytes from each 40-byte source row).
        lea GameSide,a0
        lea GamePlane1+$2020,a2
        moveq #2,d1
.sidePlane:
        move.l a2,a1
        moveq #22,d3
.sideRow:
        move.b (a0)+,(a1)+
        move.b (a0)+,(a1)+
        move.b (a0)+,(a1)+
        lea 41(a1),a1
        lea 37(a0),a0
        dbra d3,.sideRow
        adda.l #GamePlaneSize,a2
        dbra d1,.sidePlane
        rts

ReactionTest:
        ; Blank the two mutable playfield planes; board artwork is static.
        move.w #$0180,DMACON
        move.l GraphicsBase,a6
        jsr WaitBlit(a6)
        lea GamePlane2,a0
        move.w #($5c00/4)-1,d0
.clear:
        clr.l (a0)+
        dbra d0,.clear
        move.l #2,TrialOffset
        clr.l TotalScore
        clr.w ValidTrials
        lea GameBitmap,a0
        moveq #1,d0
        move.l #344,d1
        move.l #256,d2
        jsr InitBitMap(a6)
        move.l #GamePlane2,GameBitmap+8
        move.l #GamePlane4,GameBitmap+12
        lea GameRastPort,a1
        jsr InitRastPort(a6)
        move.l #GameBitmap,GameRastPort+4
        lea GameRastPort,a1
        moveq #1,d0
        jsr SetAPen(a6)
        ; Independent RastPort keeps the prompt in the historical default font.
        lea ScoreRastPort,a1
        jsr InitRastPort(a6)
        move.l #GameBitmap,ScoreRastPort+4
        lea ScoreRastPort,a1
        moveq #1,d0
        jsr SetAPen(a6)
        lea ScoreRastPort,a1
        move.l ScoreFont,a0
        jsr SetFont(a6)
        lea GamePointer2,a0
        move.l #GamePlane2,d0
        bsr.w PatchPointer
        lea GamePointer4,a0
        move.l #GamePlane4,d0
        bsr.w PatchPointer
        lea GamePointer1,a0
        move.l #GamePlane1,d0
        bsr.w PatchPointer
        lea GamePointer3,a0
        move.l #GamePlane3,d0
        bsr.w PatchPointer
        lea GamePointer5,a0
        move.l #GamePlane5,d0
        bsr.w PatchPointer
        lea GameCopper,a0
        bsr.w InstallCopper
        lea ReadyText(pc),a0
        bsr.w WritePrompt
        move.l #$2ffff,d0
.entryDelay:
        btst #2,POTGOR
        beq.w .quit
        rept 8
        subi.l #1,d0
        beq.w .entryDelayDone
        endr
        bra.w .entryDelay
.entryDelayDone:
        moveq #10,d3
.nextTrial:
        lea GamePlane2+$2050,a2
        lea GamePlane4+$2050,a3
        adda.l TrialOffset,a2
        adda.l TrialOffset,a3
        addq.l #4,TrialOffset
        ; Keep the original variable waiting period. Early clicks abort.
        moveq #0,d5
        move.w #$ffff,d5
.delayA:
        btst #2,POTGOR
        beq.w .quit
        rept 8
        subi.w #1,d5
        beq.w .delayADone
        endr
        bra.w .delayA
.delayADone:
        move.b $dff006,d5
        addi.l #15,d5
        mulu #$2ff,d5
.delayB:
        btst #2,POTGOR
        beq.w .quit
        rept 8
        btst #6,CIAA_PRA
        beq.w .early
        subi.l #1,d5
        beq.w .delayBDone
        endr
        bra.w .delayB
.delayBDone:

        ; Begin the visible cue in a known frame. Two original bevel steps
        ; are drawn during blanking, before the beam reaches the bar.
        bsr.w WaitBlankOrClick
        cmpi.b #2,d0
        beq.w .quit
        tst.b d0
        bne.w .early
        bsr.w GrowOne
        bsr.w GrowOne
.waitCue:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        beq.w .early
        bsr.w ReadRasterLine
        cmpi.w #CueRaster,d0
        blo.s .waitCue
        move.w d0,d2               ; previous raster line
        moveq #0,d5                ; whole PAL field wraps since the cue
        moveq #0,d4                ; completed 20 ms visual updates
.measure:
        btst #2,POTGOR
        beq.w .quit
        ; Poll throughout the field; no OS text rendering during timing.
        ; A coherent 9-bit raster sample detects every vertical wrap.
        bsr.w ReadRasterLine
        cmp.w d2,d0
        bhs.s .sameField
        addq.w #1,d5
.sameField:
        move.w d0,d2
        btst #6,CIAA_PRA
        beq.s .clicked
        ; Count completed intervals relative to the cue, not VBlank.
        move.w d5,d0
        cmpi.w #CueRaster,d2
        bhs.s .ticks
        subq.w #1,d0
.ticks:
        cmp.w d4,d0
        bls.s .measure
        addq.w #1,d4
        ; 2 initial rows + 20*9 = 182, exactly the historical bar height.
        bsr.w GrowNine
        cmpi.w #TrialFrames,d4
        blo.s .measure
        bra.s .timeout
.clicked:
        ; Elapsed raster lines = field wraps*312 + line - cue line.
        ; Round to the nearest millisecond at nominal PAL 50 Hz.
        moveq #0,d6
        move.w d5,d6
        mulu #PALRasterLines,d6
        add.w d2,d6
        subi.w #CueRaster,d6
        mulu #PALFrameMs,d6
        addi.l #PALRasterLines/2,d6
        divu #PALRasterLines,d6
        andi.l #$ffff,d6
        cmpi.w #TrialMaxMs,d6
        bhs.s .timeout
        add.l d6,TotalScore
        addq.w #1,ValidTrials
        bsr.w FormatScore
        bra.s .finishTrial
.timeout:
        btst #2,POTGOR
        beq.w .quit
        ; A timeout is not a measured reaction. Fill the bar and show ---.
        cmpi.w #TrialFrames,d4
        bhs.s .dash
        bsr.w GrowNine
        addq.w #1,d4
        bra.s .timeout
.dash:
        bsr.w FormatTimeout
.finishTrial:
        bsr.w WriteTrialScore
.waitRelease:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        beq.s .waitRelease
        subq.b #1,d3
        bne.w .nextTrial

        ; Average successful trials only, rounded to the nearest ms.
        moveq #0,d0
        move.w ValidTrials,d0
        beq.s .noAverage
        move.l TotalScore,d6
        move.w d0,d1
        lsr.w #1,d1
        add.w d1,d6
        divu d0,d6
        bsr.w FormatScore
        bra.s .average
.noAverage:
        bsr.w FormatTimeout
.average:
        move.l #156,d0
        move.l #228,d1
        bsr.w WriteScore
        lea ResultText(pc),a0
        bra.s .prompt
.early:
        lea EarlyText(pc),a0
.prompt:
        bsr.w WritePrompt
.releasePrompt:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        beq.s .releasePrompt
.pressPrompt:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        bne.s .pressPrompt
        ; Wait for release so returning to intro does not re-enter the game.
.releaseAgain:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        beq.s .releaseAgain
        jsr WaitBlit(a6)
        move.w #$0180,DMACON
        moveq #0,d0
        rts
.quit:
        moveq #1,d0                 ; caller restores DOS directly
        rts

GrowNine:
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        bsr.w GrowOne
        ; fall through for the ninth row
GrowOne:
        ; Original bevel masks: one assignment followed by four ORs.
        lea BarMaskA(pc),a0
        lea BarMaskB(pc),a1
        move.w (a0)+,(a2)
        move.w (a1)+,(a3)
        move.w (a0)+,d0
        move.w (a1)+,d1
        or.w d0,44(a2)
        or.w d1,44(a3)
        move.w (a0)+,d0
        move.w (a1)+,d1
        or.w d0,88(a2)
        or.w d1,88(a3)
        move.w (a0)+,d0
        move.w (a1)+,d1
        or.w d0,132(a2)
        or.w d1,132(a3)
        move.w (a0)+,d0
        or.w d0,176(a2)
        andi.w #7,176(a3)
        lea -44(a2),a2
        lea -44(a3),a3
        rts

; VPOSR contains the ninth vertical bit, VHPOSR the lower eight.
; Retry if the ninth bit changes between the two bus reads.
ReadRasterLine:
.retry:
        move.l VPOSR,d0
        move.l d0,d1
        swap d1
        btst #0,d1
        beq.s .low
        btst #0,VPOSR+1
        beq.s .retry
        bra.s .decode
.low:
        btst #0,VPOSR+1
        bne.s .retry
.decode:
        lsr.l #8,d0
        andi.l #$1ff,d0
        rts

WaitBlankOrClick:
.high:
        btst #2,POTGOR
        beq.s .quit
        btst #6,CIAA_PRA
        beq.s .clicked
        btst #0,VPOSR+1
        beq.s .high
.low:
        btst #2,POTGOR
        beq.s .quit
        btst #6,CIAA_PRA
        beq.s .clicked
        btst #0,VPOSR+1
        bne.s .low
        moveq #0,d0
        rts
.clicked:
        moveq #1,d0
        rts
.quit:
        moveq #2,d0
        rts

WriteTrialScore:
        move.l TrialOffset,d0
        subq.b #4,d0
        mulu #8,d0
        subq.b #5,d0
        move.l #205,d1
        ; fall through
WriteScore:
        lea ScoreRastPort,a1
        jsr MovePen(a6)
        lea ScoreText,a0
        moveq #3,d0
        lea ScoreRastPort,a1
        jsr DrawText(a6)
        rts

FormatScore:
        moveq #0,d0
        move.w d6,d0
        divu #100,d0
        addi.b #48,d0
        move.b d0,ScoreText
        clr.w d0
        swap d0
        divu #10,d0
        addi.b #48,d0
        move.b d0,ScoreText+1
        clr.w d0
        swap d0
        addi.b #48,d0
        move.b d0,ScoreText+2
        rts

BarMaskA: dc.w 0,1,2,4,$fff8
BarMaskB: dc.w $1fff,$3fff,$7ffe,$fffc
FormatTimeout:
        move.b #45,ScoreText
        move.b #45,ScoreText+1
        move.b #45,ScoreText+2
        rts

WritePrompt:
        ; Equal-width padded messages overwrite the previous bottom line.
        move.l a0,-(sp)
        moveq #16,d0
        move.l #246,d1
        lea ScoreRastPort,a1
        jsr MovePen(a6)
        move.l (sp)+,a0
        moveq #PromptWidth,d0
        lea ScoreRastPort,a1
        jsr DrawText(a6)
        rts

ReadyText: dc.b "  Time (ms) | Click on cue | R: Quit  "
ResultText: dc.b " ms | --- timeout | L: Title R: Quit  "
EarlyText: dc.b "    Too early! L: Title | R: Quit     "
        even
