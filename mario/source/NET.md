# The network, exactly
Program = sys/sys.s (UI) + net/asm/net.s (exports `core_init`, owns ZP $10-$FF and the rest of CODE) + net/train/weights.inc (generated).
## What the user sees
Banner, then prompt. Type the first letters (or nothing) + Enter -> the network continues them letter by letter into a name; prints it on a new line. Empty Enter = a name from nothing. If cheap: after Enter print several names (3), and a row of tiles showing the hidden activations live while it thinks.
## Model (integers, must be bit-exact between Python and 6502)
- symbols: 0 = end/pad, 1-26 = A-Z. Context = last K symbols (padded with 0). K, E, H chosen by the trainer (start K=4 E=8 H=28; constants in weights.inc: K,E,H,SH1,SH2). ALL weights signed 4-bit (-8..7), packed two per byte, low nibble first.
- emb[27][E]  -> x[K*E] int4 (oldest symbol first)
- hidden: acc_j (16-bit signed) = b1_j*16 + sum_i x_i*W1[i][j];  h_j = clamp(acc_j >> SH1 (arithmetic), 0, 15)
- output: acc_o (16-bit) = b2_o*16 + sum_j h_j*W2[j][o];  z_o = acc_o >> SH2 (arithmetic), must fit signed 8-bit (clamp -128..127)
- b1,b2: signed 8-bit. W1, W2 stored COLUMN order: for each input i, the weights to all outputs in order (padded to a whole byte per input). Fast 6502 way: per input value build the 16 products a*w once, then one table look-up + 16-bit add per weight.
- sampling = Gumbel-max: for each o: z_o + G[r & 63], r = next random byte; take the largest (first wins ties); compare as signed 16-bit or make sure nothing overflows. G = 64-entry signed table in weights.inc (temperature and tail cut are baked in by the trainer; the gumbel quantiles, scaled to z units). Output 0 = end. After 10 letters stop; an end before 3 letters total is not allowed (skip o=0 then).
- random: 16-bit Galois LFSR seed lo/hi, `lsr hi / ror lo / bcc + / lda hi / eor #$B4 / sta hi`, stepped 8 times per byte, r = lo. Seed changes every frame while waiting for a key; never 0.
- order in weights.inc: labels emb, W1, b1, W2, b2, G
Python reference: net/train/ref.py: load weights.npz, `step(ctx) -> h, z`, `gen(seed, prefix) -> name, final seed`; exactly the above.
Budget: sys <= 330 bytes, net code + variables <= 330 bytes, so about 1100 bytes for all weight data. More room = bigger network.
