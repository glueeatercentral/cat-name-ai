.include "syms.inc"
.import putc,newline,getline
.export core_init
.segment "CODE"
core_init:
     lda #cMINUS
     jsr getline
     ldy #0
:    lda $0100,y
     cmp #cENTER
     beq :+
     jsr putc
     iny
     bne :-
:    jsr newline
     jmp core_init
