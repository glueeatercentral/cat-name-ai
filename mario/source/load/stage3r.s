.debuginfo +
; Stage 3 (Ruby): lives in the stack page, no zero page.  2 bytes per frame (pad 1, pad 2) -> $0000-$00FF, $0200-$07FF, then JMP $0200.
; Every pair is also shown as two background tiles; screen stays on, NMI is off.
b1 = $0100
b2 = $0101
.segment "KZP"
     lda #0
     sta $4015          ; silence
     tay
w:
.repeat SLOW            ; slow poll: reading $2002 just when vblank starts loses the flag
     jsr ret
.endrepeat
     bit $2002
     bpl w
strobe:
     lda #1
     sta $4016
     lsr a
     sta $4016
     ldx #8
r:   lda $4016
     lsr a
     rol b1
     lda $4017
     lsr a
     rol b2
     dex
     bne r
got: lda s1+2           ; RAM page 0,2,3..7 -> screen page 0,1,2,3,0,1,2
     beq :+
     clc
     sbc #0
:    and #3
     ora #$20
     sta $2006
     sty $2006
     lda b1
s1:  sta $0000,y
     sta $2007
     iny
     lda b2
s2:  sta $0000,y
     sta $2007
     ldx #$20           ; scroll back to the top left
     stx $2006
     ldx #0
     stx $2006
     iny
     bne w
     inc s1+2
     inc s2+2
     lda s1+2
     lsr a
     beq skip           ; page 1 is this code: skip it
     cmp #4             ; page 8 = done
     bne w
     jmp $0200
skip: inc s1+2
     inc s2+2
     bne w
ret: rts
