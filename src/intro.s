; Intro: 17 rotating TYO logo frames, two-plane title, mono PCM on both sides.
LogoPlaneBytes equ 1120
LogoFrameBytes equ LogoPlaneBytes*3
LogoFrameCount equ 17
SampleWords equ $8a01

PrepareIntroArtwork:
        lea TitleArtwork,a0
        lea TitlePlaneA+800,a1
        move.w #4720-1,d0
.copyA:
        move.b (a0)+,(a1)+
        dbra d0,.copyA
        lea TitlePlaneB+800,a1
        move.w #4720-1,d0
.copyB:
        move.b (a0)+,(a1)+
        dbra d0,.copyB
        rts

SetupIntro:
        move.l #LogoFrames,LogoCursor
        lea IntroLogoPointers,a0
        move.l #LogoFrames,d0
        bsr.w SetLogoPointers
        lea IntroTitlePointers,a0
        move.l #TitlePlaneA,d0
        bsr.w PatchPointer
        lea 8(a0),a0
        move.l #TitlePlaneB,d0
        bsr.w PatchPointer
        lea IntroCopper,a0
        bsr.w InstallCopper
        move.w #$0003,DMACON
        clr.w AUD0VOL
        clr.w AUD1VOL
        move.l #MusicSample,AUD0LCH
        move.l #MusicSample,AUD1LCH
        move.w #SampleWords,AUD0LEN
        move.w #SampleWords,AUD1LEN
        move.w #$166,AUD0PER
        move.w #$166,AUD1PER
        move.w #$8203,DMACON
        rts

SetLogoPointers:
        bsr.w PatchPointer
        lea 8(a0),a0
        addi.l #LogoPlaneBytes,d0
        bsr.w PatchPointer
        lea 8(a0),a0
        addi.l #LogoPlaneBytes,d0
        bsr.w PatchPointer
        rts

AdvanceLogo:
        move.l LogoCursor,d0
        addi.l #LogoFrameBytes,d0
        cmpi.l #LogoFrames+LogoFrameCount*LogoFrameBytes,d0
        bne.s .next
        move.l #LogoFrames,d0
.next:
        move.l d0,LogoCursor
        ; Historical loop is ~40ms on the original 7 MHz 68000.
        ; Keep the 25Hz PAL cadence independently of CPU speed.
        bsr.w WaitFrame
        lea IntroLogoPointers,a0
        move.l LogoCursor,d0
        bsr.w SetLogoPointers
        bsr.w WaitFrame
        rts

SetVolume:
        move.w Volume,AUD0VOL
        move.w Volume,AUD1VOL
        rts

FadeFast:
        btst #2,POTGOR
        beq.s .quit
        bsr.s SetVolume
        move.w #$e00,d0
.delay:
        subi.w #1,d0
        bne.s .delay
        subq.w #1,Volume
        bne.s FadeFast
        moveq #0,d0
        rts
.quit:
        moveq #1,d0
        rts

StopSample:
        clr.w AUD0VOL
        clr.w AUD1VOL
        move.w #$0003,DMACON
        rts

WaitFrame:
.high:
        btst #0,VPOSR+1
        beq.s .high
.low:
        btst #0,VPOSR+1
        bne.s .low
        rts
