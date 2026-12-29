; Game: preserve the historical dual-playfield layout and ten reaction trials.
; The random wait uses the raster position and the original 68000 delay loop.
; The score counts bar/text-update iterations, not calibrated milliseconds.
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
        moveq #0,d2
        move.b #182,d2
        moveq #0,d6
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
        beq.w .prompt
        subi.l #1,d5
        beq.w .delayBDone
        endr
        bra.w .delayB
.delayBDone:
.grow:
        btst #2,POTGOR
        beq.w .quit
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
        addq.b #1,d6
        addq.l #1,TotalScore
        btst #6,CIAA_PRA
        beq.s .finishTrial
        bsr.w FormatScore
        move.l TrialOffset,d0
        subq.b #4,d0
        mulu #8,d0
        subq.b #5,d0
        move.l #205,d1
        bsr.w WriteScore
        subq.b #1,d2
        bne.w .grow
.finishTrial:
        bsr.w FormatScore
.waitRelease:
        btst #2,POTGOR
        beq.w .quit
        btst #6,CIAA_PRA
        beq.s .waitRelease
        subq.b #1,d3
        bne.w .nextTrial

        move.l TotalScore,d6
        divu #10,d6
        bsr.w FormatScore
        move.l #156,d0
        move.l #228,d1
        bsr.w WriteScore
.prompt:
        move.l #78,d0
        move.l #246,d1
        lea GameRastPort,a1
        jsr MovePen(a6)
        lea PromptText(pc),a0
        moveq #23,d0
        lea GameRastPort,a1
        jsr DrawText(a6)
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
        move.b d6,d0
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
PromptText: dc.b "Left: Title Right: Quit"
        even
