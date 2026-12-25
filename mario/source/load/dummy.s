p = $20
k = $21
last = $22
.segment "KZP"
     ldx #$ff
     txs
     lda #0
     sta $2000
     sta $2001
     sta p
     bit $2002
     lda #$20
     sta $2006
     lda #0
     sta $2006
     lda #$24
     ldx #4
     ldy #0
:    sta $2007
     iny
     bne :-
     dex
     bne :-
     lda #$23           ; attributes 0
     sta $2006
     lda #$c0
     sta $2006
     lda #0
     ldy #64
:    sta $2007
     dey
     bne :-
     lda #$3f
     sta $2006
     sty $2006
     ldx #0
:    lda pal,x
     sta $2007
     inx
     cpx #4
     bne :-
     lda #$21
     sta $2006
     lda #0
     sta $2006
     sta $2005
     sta $2005
main: bit $2002
     bpl main
     lda #$0a
     sta $2001
     lda #1
     sta $4016
     lsr a
     sta $4016
     ldx #8
:    lda $4017
     lsr a
     rol k
     dex
     bne :-
     lda k
     cmp last
     sta last
     beq d
     eor #$ff
     cmp #$ff
     beq d
     cmp #$fe
     beq think


show: ldy #$21
     sty $2006
     ldy p
     sty $2006
     sta $2007
     sta $0100,y
     inc p
d:   lda #0
     sta $2006
     sta $2006
     jmp main
think: ldx #30
     lda #0
     sta p
t1: ldy #0
t2: jsr t3
     dey
     bne t2
     dex
     bne t1
     lda #$28
     jmp show
t3:  jsr t4
t4:  rts
pal: .byte $0f,$30,$0f,$30
