
; Reserve all four audio.device channels without preempting another client.
; A direct-register caller without audio.device ownership is also protected
; by the separate active-DMA check before taking over the display.
OpenDevice       equ -444
CloseDevice      equ -450
AllocSignal      equ -330
FreeSignal       equ -336
FindTask         equ -294
INTENAR          equ $dff01c
INTENA           equ $dff09a
ADKCONR          equ $dff010
ADKCON           equ $dff09e
PaulaIRQ         equ $0780
PaulaModulation  equ $00ff

ReservePaula:
        movea.l 4.w,a6
        move.w DMACONR,d0
        andi.w #$000f,d0
        bne.s .busy
        moveq #-1,d0
        jsr AllocSignal(a6)
        tst.l d0
        bmi.s .busy
        lea AudioPort,a0
        move.b #4,8(a0)               ; NT_MSGPORT, PA_SIGNAL
        move.b d0,15(a0)
        lea 20(a0),a1
        lea 4(a1),a2
        move.l a2,(a1)               ; empty reply list
        clr.l 4(a1)
        move.l a1,8(a1)
        suba.l a1,a1
        jsr FindTask(a6)
        move.l d0,AudioPort+16
        lea AudioIO,a1
        move.l #AudioPort,14(a1)
        move.w #68,18(a1)
        move.b #$80,9(a1)            ; lowest allocation precedence
        move.b #$40,30(a1)           ; ADIOF_NOWAIT
        move.l #AllChannels,34(a1)
        move.l #1,38(a1)
        lea PaulaName(pc),a0
        moveq #0,d0
        moveq #0,d1
        jsr OpenDevice(a6)
        tst.l d0
        beq.s .done
        bsr.s FreeAudioSignal
.busy:
        moveq #20,d0
.done:
        rts

TakePaulaRegisters:
        move.w INTENAR,d0
        andi.w #PaulaIRQ,d0
        move.w d0,SavedPaulaIRQ
        move.w #PaulaIRQ,INTENA
        move.w ADKCONR,d0
        andi.w #PaulaModulation,d0
        move.w d0,SavedModulation
        move.w #PaulaModulation,ADKCON
        rts

RestorePaulaRegisters:
        move.w #PaulaIRQ,INTREQ
        move.w #PaulaIRQ,INTREQ
        move.w SavedModulation,d0
        ori.w #$8000,d0
        move.w d0,ADKCON
        move.w SavedPaulaIRQ,d0
        ori.w #$8000,d0
        move.w d0,INTENA
        rts

ReleasePaula:
        movea.l 4.w,a6
        lea AudioIO,a1
        jsr CloseDevice(a6)
FreeAudioSignal:
        movea.l 4.w,a6
        moveq #0,d0
        move.b AudioPort+15,d0
        jsr FreeSignal(a6)
        rts

PaulaName:   dc.b "audio.device",0
AllChannels: dc.b $0f
        even
