.include "syms.inc"
.import core_init
.export putc, newline, getline, lfsr
.exportzp seed, cl
.export wait, scroll, clrrow
.segment "ZP" : zeropage
n: .res 1
seed: .word $ACE1
cl: .res 2
.res 11
.segment "CODE"
; stub: reset waits for $0150.. protocol: test pokes LINE, sets n; output goes to $01C0?  -> buffer OUT in ROM-free RAM $07C0
reset: ldx #$ff
 txs
 sei
 lda #0
 sta $2000
 cld
 jmp core_init
putc: stx sx+1
 ldx n
 sta $07c0,x
 inc n
sx: ldx #0
 pha
 lda #1
 pla
 php
 pla
 and #$fd
 pha
 plp
 rts
newline: pha
 lda #$fe
 jsr putc
 pla
 rts
wait: bit $2002
 bpl wait
scroll:
clrrow: rts
getline: 
trap: jmp trap
trapend: rts
.export trap, trapend
lfsr: lsr seed+1
 ror seed
 bcc :+
 lda seed+1
 eor #$B4
 sta seed+1
: rts
