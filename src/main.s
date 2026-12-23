; Amiga executable smoke test. Replace with the recovered entry point.
; Return successfully to AmigaDOS without touching custom hardware.
        section demo,code
        moveq   #0,d0
        rts
