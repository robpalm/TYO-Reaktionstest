        include "src/hardware.i"
        section ReactionCode,code
        xdef Start,IntroLoop,ReactionTest

; Refined Reaktionstest: no runtime packers or fixed absolute RAM.
; The AmigaDOS loader allocates all DMA-visible data in CHIP hunks.
Start:
        movem.l d2-d7/a2-a6,-(sp)
        move.l 4.w,a6
        lea GraphicsName(pc),a1
        moveq #0,d0
        jsr OpenLibrary(a6)
        move.l d0,GraphicsBase
        beq.w NoGraphics
        ; Use the resident 8-pixel Topaz explicitly for narrow score boxes.
        move.l d0,a6
        lea ScoreFontAttr(pc),a0
        jsr OpenFont(a6)
        move.l d0,ScoreFont
        beq.w CloseBusy
        bsr.w ReservePaula
        tst.l d0
        bne.w CloseBusy
        move.l GraphicsBase,a6
        jsr WaitBlit(a6)
        move.w DMACONR,d0
        andi.w #$07ff,d0
        move.w d0,SavedDMA
        move.l GfxView(a6),SavedView
        move.l GfxLOF(a6),SavedLOF
        suba.l a1,a1
        jsr LoadView(a6)
        jsr WaitTOF(a6)
        jsr WaitTOF(a6)
        move.l 4.w,a6
        jsr Forbid(a6)
        move.w #$01af,DMACON
        move.w #$8240,DMACON
        bsr.w TakePaulaRegisters
        bsr.w PrepareIntroArtwork
        bsr.w PrepareGameArtwork

RestartIntro:
        bsr.w SetupIntro
        move.w #1,Volume
.fadeIn:
        bsr.w SetVolume
        bsr.w AdvanceLogo
        bsr.w CheckIntroButtons
        tst.b d0
        bne.s IntroAction
        addq.w #1,Volume
        cmpi.w #65,Volume
        bne.s .fadeIn
        move.w #64,Volume
IntroLoop:
        bsr.w AdvanceLogo
        bsr.w CheckIntroButtons
        tst.b d0
        beq.s IntroLoop
IntroAction:
        cmpi.b #2,d0
        beq.w ExitIntro
        ; Left click: quick fade out, then the ten-trial reaction test.
        bsr.w FadeFast
        bsr.w StopSample
        tst.b d0
        bne.w Shutdown
        bsr.w ReactionTest
        tst.b d0
        bne.w Shutdown
        bra.w RestartIntro
ExitIntro:
        ; Right click: keep animating during the original slow volume fade.
        bsr.w SetVolume
        bsr.w AdvanceLogo
        subq.w #1,Volume
        bne.s ExitIntro
        bsr.w StopSample

Shutdown:
        ; The game is already silent. Do not restart the intro or fade
        ; a zero volume; both exit paths restore the same OS state.
        move.l GraphicsBase,a6
        jsr WaitBlit(a6)
        move.w #$01af,DMACON
        bsr.w RestorePaulaRegisters
        move.l GraphicsBase,a6
        move.l SavedLOF,GfxLOF(a6)
        move.l SavedView,a1
        jsr LoadView(a6)
        move.l GfxCopInit(a6),COP1LC
        move.l GfxCopInit(a6),COP2LC
        clr.w COPJMP1
        move.w #$07ff,DMACON
        move.w SavedDMA,d0
        ori.w #$8000,d0
        move.w d0,DMACON
        move.l 4.w,a6
        jsr Permit(a6)
        move.l GraphicsBase,a6
        jsr WaitTOF(a6)
        jsr WaitTOF(a6)
        bsr.w ReleasePaula
        moveq #0,d7
        bra.s CloseGraphics
CloseBusy:
        moveq #20,d7
CloseGraphics:
        move.l ScoreFont,d0
        beq.s .noFont
        move.l d0,a1
        move.l GraphicsBase,a6
        jsr CloseFont(a6)
.noFont:
        move.l GraphicsBase,a1
        move.l 4.w,a6
        jsr CloseLibrary(a6)
        move.l d7,d0
        bra.s ReturnDOS
NoGraphics:
        moveq #20,d0
ReturnDOS:
        movem.l (sp)+,d2-d7/a2-a6
        rts

CheckIntroButtons:
        moveq #0,d0
        btst #2,POTGOR                 ; right click has priority
        beq.s .exit
        btst #7,CIAA_PRA                ; original joystick/port 2 fire
        beq.s .exit
        btst #6,CIAA_PRA
        bne.s .done
        moveq #1,d0
        rts
.exit:
        moveq #2,d0
.done:
        rts

; Install a CHIP Copperlist and ensure previous DMA has stopped.
InstallCopper:
        move.w #$0180,DMACON
        move.l GraphicsBase,a6
        move.l a0,GfxLOF(a6)
        move.l a0,COP1LC
        clr.w COPJMP1
        move.w #$83c0,DMACON
        rts

; Patch a high/low pair in a Copper list (A0=first register, D0=pointer).
PatchPointer:
        move.w d0,6(a0)
        swap d0
        move.w d0,2(a0)
        swap d0
        rts

GraphicsName: dc.b "graphics.library",0
ScoreFontName: dc.b "topaz.font",0
        even
ScoreFontAttr: dc.l ScoreFontName
        dc.w 8
        dc.b 0,0
        even
        include "src/audio-device.s"
        include "src/intro.s"
        include "src/reaction.s"
        include "src/copper.s"

        section ReactionState,bss
GraphicsBase: ds.l 1
ScoreFont: ds.l 1
SavedView: ds.l 1
SavedLOF: ds.l 1
SavedDMA: ds.w 1
SavedPaulaIRQ: ds.w 1
SavedModulation: ds.w 1
Volume: ds.w 1
LogoCursor: ds.l 1
TrialOffset: ds.l 1
TotalScore: ds.l 1
ValidTrials: ds.w 1
ScoreText: ds.b 4
GameBitmap: ds.b 40
GameRastPort: ds.b 128
ScoreRastPort: ds.b 128
AudioPort: ds.b 34
AudioIO: ds.b 68

        section ReactionDMA,bss_c
TitlePlaneA: ds.b 8000
TitlePlaneB: ds.b 8000
GamePlane1: ds.b $2c00
GamePlane3: ds.b $2c00
GamePlane5: ds.b $2c00
GamePlane2: ds.b $2e00
GamePlane4: ds.b $2e00
GameDMAEnd:

        section ReactionAssets,data
TitleArtwork: incbin "assets/display/title-planes.bin"
GameBoard: incbin "assets/display/reaction-board-planes.bin"
GameSide: incbin "assets/display/reaction-side-planes.bin"
        even

        section ReactionAssetsChip,data_c
LogoFrames: incbin "assets/display/tyo-logo-frames.bin"
LogoFramesEnd:
        even
MusicSample: incbin "assets/audio/reaction-sample.s8"
MusicSampleEnd:
        even
