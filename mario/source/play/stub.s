; test program: echoes pad 2 keys to the screen; Enter = new row, after 90 frames of "thinking" without reading the pads
.include "syms.inc"
.zeropage
b1: .res 1
b2: .res 1
old: .res 1
lo: .res 1
hi: .res 1
.code
 ldx #$ff
 txs
 lda #0
 sta $2000
 sta $2001
 sta old
 lda #$21
 sta lo
 lda #$20
 sta hi
 jsr vb
 ldx #0
 lda #$3f
 sta $2006
 stx $2006
pl: lda pal,x
 sta $2007
 inx
 cpx #4
 bne pl
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ldy #4
 tax
 lda #$24
cl: sta $2007
 inx
 bne cl
 dey
 bne cl
 lda #$10
 sta $2000
 jsr home
 jsr vb
 lda #$0a
 sta $2001
main: jsr vb
 jsr rd
 lda b2
 cmp old
 beq main
 sta old
 eor #$ff
 cmp #$ff
 beq main
 cmp #cENTER
 beq ent
 pha
 lda hi
 sta $2006
 lda lo
 sta $2006
 pla
 sta $2007
 inc lo
 jsr home
 jmp main
ent: lda lo
 and #$e0
 clc
 adc #$41
 sta lo
 bcc :+
 inc hi
: ldy #90
: jsr vb
 dey
 bne :-
 jmp main
home: lda #0
 sta $2006
 sta $2006
 sta $2005
 sta $2005
 rts
vb: bit $2002
: bit $2002
 bpl :-
 rts
rd: lda #1
 sta $4016
 lsr
 sta $4016
 ldx #8
: lda $4016
 lsr
 rol b1
 lda $4017
 lsr
 rol b2
 dex
 bne :-
 rts
pal: .byte $0f,$30,$0f,$30
