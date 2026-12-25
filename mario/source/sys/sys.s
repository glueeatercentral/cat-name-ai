; UI for the cat name network. putc: A -> screen, keeps X,Y, one char per frame, no wrap.  newline keeps X only.
; getline: A = prompt char; -> LINE ended by $FE (max 10 letters; pad 2 must send only A-Z, Enter, Back: nothing else is filtered).  lfsr: one step of the 16-bit seed, keeps X,Y.
.include "syms.inc"
.import core_init
.export putc, newline, getline, sys_end, lfsr, wait, scroll, clrrow
.exportzp seed, inkey, cl
LINE = $0100
MAXL = 10
CUR  = $27             ; red block
.ifndef HAND
HAND = 0                ; 1 = pad 1 can type too (Up/Down choose, Right accepts, Left deletes, Start = Enter)
.endif
.segment "ZP" : zeropage
seed: .word $CA75
pl:   .word $2023        ; VRAM address of the cursor
cl:   .word $2063        ; start of the row after it (always kept empty)
scy:  .byte 0
left: .byte 26           ; new lines before the screen starts to scroll
lastk:.byte 0
p1:   .byte 0
inkey:
p2:   .byte 0
len:  .byte 0
ta:   .byte 0
cand: .byte 0            ; letter chosen with pad 1
      .res 2
.segment "CODE"
reset:
     ldx #0
     stx $2000
     stx $2001
     dex
     txs
     lda #$20
     sta $2006
     inx
     stx $2006
     ldy #4
     lda #cSPACE
:    sta $2007
     inx
     bne :-
     dey
     bne :-
     lda #$3F
     sta $2006
     stx $2006
     ldx #32
:    txa
     and #3
     tay
     lda pal,y
     sta $2007
     dex
     bne :-
:    lda bann,x
     bmi :+
     jsr putraw
     inx
     bne :-
:    jsr newline
     lda #$10
     sta $2000
     lsr a               ; $08 = background only
     sta $2001
     jmp core_init
pal:  .byte $0F,$16,$06,$30   ; background, colour 3 (red), colour 2 (dark red), colour 1 (white): tiles $24, $27, $26, $25
bann: .byte LTR 'N',LTR 'E',LTR 'U',LTR 'R',LTR 'A',LTR 'L',cSPACE,LTR 'N',LTR 'E',LTR 'T',cSPACE,LTR 'C',LTR 'A',LTR 'T',cSPACE,LTR 'N',LTR 'A',LTR 'M',LTR 'E',LTR 'S',$FF
wait: bit $2002
     bpl wait
     rts
putc: jsr wait
putraw: jsr poke         ; print A at the cursor (in vblank); returns Z = 0
     inc pl
     rts
poke: sta ta
     lda pl+1
     sta $2006
     lda pl
     sta $2006
     lda ta
     sta $2007
scroll:
     lda #0
     sta $2005
     lda scy
     sta $2005
     rts
newline:                 ; destroys A
     jsr wait
     lda cl
     sta pl
     clc
     adc #32
     sta cl
     lda cl+1
     sta pl+1
     adc #0              ; leaves C = 0
     dec left
     bpl clrrow
     inc left
     tay
     lda scy             ; scroll one row; the first step is where the 30 rows wrap round
     bne :+
     ldy #$03
     sty cl
     ldy #$20
:    adc #8
     cmp #240
     bcc :+
     lda #0
:    sta scy
     tya
clrrow:                  ; clear the row at cl; call in vblank with A = cl+1; destroys A, Y
     sta cl+1
     sta $2006
     lda cl
     sta $2006
     ldy #31
     lda #cSPACE
:    sta $2007
     dey
     bne :-
     beq scroll
lfsr: lsr seed+1
     ror seed
     bcc :+
     lda seed+1
     eor #$B4
     sta seed+1
:    rts
; --- keyboard: pad 2 = codes; pad 1 = by hand: Up/Down choose, Right accepts, Left deletes, Start = Enter
getline:
     jsr putc
     ldx #0
     stx len
none:
.if HAND
     lda #CUR
     sta cand
.endif
idle:
.if HAND
     lda cand            ; the cursor: a red block or the chosen letter
.else
     lda #CUR
.endif
     jsr poke
gl:  jsr lfsr            ; new seed every frame
     jsr wait
     ldx #9
     stx $4016           ; strobe 1-0
     dex
     stx $4016
:    lda $4016
.if HAND
     lsr a
     rol p1
.endif
     lda $4017
     lsr a
     rol p2
     dex
     bne :-
.if HAND
     lda p1
     eor p2
.else
     lda p2
.endif
     cmp lastk
     sta lastk
     beq idle
.if HAND
     lda p2
.endif
     eor #$FF
     cmp #$FF
     beq hand
key: ldx len
     cmp #cBACK
     bcs ctl
.if HAND
     cmp #36
     bcs idle
.endif
     cpx #MAXL
     bcs idle
     sta LINE,x
     inc len
     jsr putraw
     bne none            ; always
ctl: sta LINE,x
     lda #cSPACE
     jsr poke
     lda LINE,x
     lsr a
     bcs bs
     jmp newline         ; Enter
bs:  txa
     beq idle
     dec len
     dec pl
     bne none
.if HAND
hand: ldx cand
     txa
     lsr p1
     bcs key             ; Right
     lda #cBACK
     lsr p1
     bcs key             ; Left
     lsr p1
     bcc :+
     dex                 ; Down
:    lsr p1
     bcc :+
     inx                 ; Up
:    lda lastk           ; released: change nothing
     beq hop
     cpx #36
     bcs :+
     cpx #10
     bcs :++
:    ldx #10
:    stx cand
     lsr p1
     lda #cENTER
     bcs key             ; Start
hop: jmp idle
.else
hand = idle
.endif
sys_end:
