.debuginfo +
; Stage 2: 24 bytes on the stack, no zero byte.  Every vblank it PUSHES pad 2 then pad 1, so stage 3 grows down below it.
; The last three pushes are entry high, entry low, P = SENT; then RTI jumps to stage 3.  Entered with Y = 0.
.segment "KZP"
s2:  sty $074a          ; else the game drops Select/Start held over from the last frame
     sty $074b
w:
.repeat PRE
     nop
.endrepeat
     bit $2002
     bpl w
     jsr $8e5c          ; game's ReadJoypads: $06FC = P1, A = P2, Y = 0
     pha
     lda $06fc
     pha
     cmp #SENT
     bne s2
     rti
