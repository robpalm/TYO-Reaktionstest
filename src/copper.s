        section ReactionCopper,data_c
IntroCopper:
IntroLogoPointers:
        dc.w $00e0,$0000
        dc.w $00e2,$0000
        dc.w $00e4,$0000
        dc.w $00e6,$0000
        dc.w $00e8,$0000
        dc.w $00ea,$0000
        dc.w $0100,$3200
        dc.w $0108,$0000
        dc.w $0102,$0000
        dc.w $0092,$0038
        dc.w $0094,$00d0
        dc.w $008e,$2c81
        dc.w $0090,$f4c1
        dc.w $0180,$0000
        dc.w $01a2,$0000
        dc.w $01a4,$0000
        dc.w $01a6,$0000
        dc.w $0182,$0a60
        dc.w $0184,$0ca3
        dc.w $0186,$0da4
        dc.w $0188,$0ed6
        dc.w $018a,$0ee7
        dc.w $018c,$0ff8
        dc.w $018e,$0fff
        dc.w $4801,$fffe
        dc.w $0100,$2200
IntroTitlePointers:
        dc.w $00e0,$0000
        dc.w $00e2,$0000
        dc.w $00e4,$0000
        dc.w $00e6,$0000
        dc.w $0182,$0000
        dc.w $0184,$0e4a
        dc.w $0186,$0fff
        dc.w $ffff,$fffe
GameCopper:
        dc.w $0100,$5600
        dc.w $0108,$0000
        dc.w $010a,$0000
        dc.w $0102,$0000
        dc.w $0104,$0040
        dc.w $0092,$0031
        dc.w $0094,$00d8
        dc.w $008e,$2c74
        dc.w $0090,$2cc5           ; 256 rows from $2c, no DMA past the game planes
GamePointer2:
        dc.w $00e4,$0000
        dc.w $00e6,$0000
GamePointer4:
        dc.w $00ec,$0000
        dc.w $00ee,$0000
GamePointer1:
        dc.w $00e0,$0000
        dc.w $00e2,$0000
GamePointer3:
        dc.w $00e8,$0000
        dc.w $00ea,$0000
GamePointer5:
        dc.w $00f0,$0000
        dc.w $00f2,$0000
        dc.w $0180,$0000
        dc.w $01a2,$0000
        dc.w $01a4,$0000
        dc.w $01a6,$0000
        dc.w $0182,$0000
        dc.w $0184,$0ff0
        dc.w $0186,$0000
        dc.w $0188,$000c
        dc.w $018a,$00bf
        dc.w $018c,$0fff
        dc.w $018e,$0f19
        dc.w $0192,$0a53
        dc.w $0194,$0ff0
        dc.w $0196,$0f90
        dc.w $ef01,$fffe
        dc.w $018e,$008f
        dc.w $0192,$0fff
        dc.w $ffff,$fffe
