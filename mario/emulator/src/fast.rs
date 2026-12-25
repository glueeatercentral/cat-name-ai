// Logic-only SMB1 core: a 6502 with RAM, no picture or sound. One "frame" = one NMI handler run.
#[derive(Clone)] pub struct Fast { pub r: [u8; 2048], pub a: u8, pub x: u8, pub y: u8, pub s: u8, pub p: u8, pub pc: u16, pub bus: u8, pub tog: bool, pub pad: [u8; 2], pub sh: [u8; 2], pub strobe: bool, pub steps: u64, pub ram_pc: i32 }
const C: u8 = 1; const Z: u8 = 2; const I: u8 = 4; const D: u8 = 8; const V: u8 = 64; const N: u8 = 128;
impl Fast {
    pub fn new(ram: &[u8], s: u8) -> Self { let mut r = [0; 2048]; r.copy_from_slice(&ram[..2048]); Fast { r, a: 0, x: 0, y: 0, s, p: 0x24, pc: 0x8057, bus: 0, tog: false, pad: [0; 2], sh: [0; 2], strobe: false, steps: 0, ram_pc: -1 } }
    #[inline(always)] pub fn rd(&mut self, rom: &[u8], a: u16) -> u8 {
        let v = if a >= 0x8000 { rom[(a - 0x8000) as usize] } else if a < 0x2000 { self.r[(a & 0x7ff) as usize] } else if a < 0x4000 {
            if a & 7 == 2 { self.tog = !self.tog; if self.tog { 0x80 } else { 0xC0 } } else { 0 } }
        else if a == 0x4016 || a == 0x4017 { let i = (a & 1) as usize; if self.strobe { self.sh[i] = self.pad[i]; } let b = self.sh[i] & 1; if !self.strobe { self.sh[i] = (self.sh[i] >> 1) | 0x80; } 0x40 | b } else { self.bus };
        self.bus = v; v }
    #[inline(always)] pub fn wr(&mut self, a: u16, v: u8) { self.bus = v; if a < 0x2000 { self.r[(a & 0x7ff) as usize] = v } else if a == 0x4016 { if self.strobe && v & 1 == 0 { self.sh = self.pad; } self.strobe = v & 1 == 1; } }
    #[inline(always)] fn push(&mut self, v: u8) { self.r[0x100 + self.s as usize] = v; self.s = self.s.wrapping_sub(1); }
    #[inline(always)] fn pop(&mut self) -> u8 { self.s = self.s.wrapping_add(1); self.r[0x100 + self.s as usize] }
    #[inline(always)] fn nz(&mut self, v: u8) { self.p = (self.p & !(N | Z)) | (v & N) | if v == 0 { Z } else { 0 }; }
    #[inline(always)] fn fl(&mut self, f: u8, c: bool) { if c { self.p |= f } else { self.p &= !f } }
    fn adc(&mut self, v: u8) { let t = self.a as u16 + v as u16 + (self.p & C) as u16; let r = t as u8; self.fl(C, t > 255); self.fl(V, (self.a ^ r) & (v ^ r) & 0x80 != 0); self.a = r; self.nz(r); }
    fn cmp(&mut self, a: u8, v: u8) { self.fl(C, a >= v); self.nz(a.wrapping_sub(v)); }
    fn sh(&mut self, op: u8, v: u8) -> u8 { let c = self.p & C; let r = match op { 0 => { self.fl(C, v & 128 != 0); v << 1 } 1 => { self.fl(C, v & 128 != 0); (v << 1) | c } 2 => { self.fl(C, v & 1 != 0); v >> 1 } _ => { self.fl(C, v & 1 != 0); (v >> 1) | (c << 7) } }; self.nz(r); r }
    pub fn nmi(&mut self, rom: &[u8]) { let pc = self.pc; self.push((pc >> 8) as u8); self.push(pc as u8); self.push(self.p & !0x10 | 0x20); self.p |= I; self.pc = rom[0x7ffa] as u16 | (rom[0x7ffb] as u16) << 8; }
    /// One instruction; false = halted.
    pub fn step(&mut self, rom: &[u8]) -> bool {
        let pc = self.pc; let op = self.rd(rom, pc); let mut n = pc.wrapping_add(1); self.steps += 1;
        macro_rules! im { () => {{ let v = self.rd(rom, n); n = n.wrapping_add(1); v }}; }
        macro_rules! ab { () => {{ let l = im!() as u16; l | (im!() as u16) << 8 }}; }
        // decode addressing for the regular columns
        let lo = op & 0x1f; let cc = op & 3; let ldstx = op & 0xC0 == 0x80 && cc >= 2; // LDX/STX/SAX/LAX use Y
        let mut ea: u16 = 0; let mut acc = false; let mut imm = false;
        match op { 0x00 | 0x20 | 0x40 | 0x60 | 0x4C | 0x6C => {}
            _ => match lo {
                0x00 | 0x02 | 0x09 | 0x0B if op & 0x9F == 0x80 || op & 0x1f == 0x09 || lo == 0x0B || (op & 0x9F == 0x82) => { ea = n; n = n.wrapping_add(1); imm = true; }
                0x02 | 0x12 => { return false; }
                0x01 | 0x03 => { let z = im!().wrapping_add(self.x); ea = self.r[z as usize] as u16 | (self.r[z.wrapping_add(1) as usize] as u16) << 8; }
                0x04..=0x07 => { ea = im!() as u16; }
                0x0C..=0x0F => { ea = ab!(); }
                0x10 => { let o = im!() as i8; let c = match op >> 6 { 0 => self.p & N != 0, 1 => self.p & V != 0, 2 => self.p & C != 0, _ => self.p & Z != 0 }; if c == (op & 0x20 != 0) { n = n.wrapping_add(o as u16); } self.pc = n; return true; }
                0x11 | 0x13 => { let z = im!(); ea = (self.r[z as usize] as u16 | (self.r[z.wrapping_add(1) as usize] as u16) << 8).wrapping_add(self.y as u16); }
                0x14..=0x17 => { let i = if ldstx { self.y } else { self.x }; ea = im!().wrapping_add(i) as u16; }
                0x19 | 0x1B => { ea = ab!().wrapping_add(self.y as u16); }
                0x1C..=0x1F => { let i = if ldstx { self.y } else { self.x }; ea = ab!().wrapping_add(i as u16); }
                0x0A => acc = op < 0x80, _ => {} } }
        let _ = imm;
        match op {
            0x00 => { let r = pc.wrapping_add(2); self.push((r >> 8) as u8); self.push(r as u8); let p = self.p | 0x30; self.push(p); self.p |= I; n = rom[0x7ffe] as u16 | (rom[0x7fff] as u16) << 8; }
            0x20 => { let l = im!() as u16; let r = n; self.push((r >> 8) as u8); self.push(r as u8); let h = self.rd(rom, n) as u16; n = l | h << 8; }
            0x40 => { self.p = self.pop() & !0x10 | 0x20; let l = self.pop() as u16; n = l | (self.pop() as u16) << 8; }
            0x60 => { let l = self.pop() as u16; n = (l | (self.pop() as u16) << 8).wrapping_add(1); }
            0x4C => { n = ab!(); } 0x6C => { let a = ab!(); let l = self.rd(rom, a) as u16; n = l | (self.rd(rom, (a & 0xff00) | (a.wrapping_add(1) & 0xff)) as u16) << 8; }
            0x08 => { let p = self.p | 0x30; self.push(p) } 0x28 => { self.p = self.pop() & !0x10 | 0x20 } 0x48 => { let a = self.a; self.push(a) } 0x68 => { self.a = self.pop(); let a = self.a; self.nz(a) }
            0x18 => self.p &= !C, 0x38 => self.p |= C, 0x58 => self.p &= !I, 0x78 => self.p |= I, 0xB8 => self.p &= !V, 0xD8 => self.p &= !D, 0xF8 => self.p |= D,
            0x88 => { self.y = self.y.wrapping_sub(1); let v = self.y; self.nz(v) } 0xC8 => { self.y = self.y.wrapping_add(1); let v = self.y; self.nz(v) } 0xCA => { self.x = self.x.wrapping_sub(1); let v = self.x; self.nz(v) } 0xE8 => { self.x = self.x.wrapping_add(1); let v = self.x; self.nz(v) }
            0x8A => { self.a = self.x; let v = self.a; self.nz(v) } 0x98 => { self.a = self.y; let v = self.a; self.nz(v) } 0xAA => { self.x = self.a; let v = self.a; self.nz(v) } 0xA8 => { self.y = self.a; let v = self.a; self.nz(v) } 0xBA => { self.x = self.s; let v = self.x; self.nz(v) } 0x9A => self.s = self.x,
            0x1A | 0x3A | 0x5A | 0x7A | 0xDA | 0xFA | 0xEA => {}
            0x24 | 0x2C => { let v = self.rd(rom, ea); self.fl(Z, self.a & v == 0); self.p = (self.p & 0x3f) | (v & 0xC0); }
            0x84 | 0x94 | 0x8C => { let v = self.y; self.wr(ea, v) } 0x86 | 0x96 | 0x8E => { let v = self.x; self.wr(ea, v) } 0x87 | 0x97 | 0x83 | 0x8F => { let v = self.a & self.x; self.wr(ea, v) }
            0xA0 | 0xA4 | 0xB4 | 0xAC | 0xBC => { let v = self.rd(rom, ea); self.y = v; self.nz(v) } 0xA2 | 0xA6 | 0xB6 | 0xAE | 0xBE => { let v = self.rd(rom, ea); self.x = v; self.nz(v) }
            0xC0 | 0xC4 | 0xCC => { let v = self.rd(rom, ea); let y = self.y; self.cmp(y, v) } 0xE0 | 0xE4 | 0xEC => { let v = self.rd(rom, ea); let x = self.x; self.cmp(x, v) }
            0x0B | 0x2B => { let v = self.rd(rom, ea); self.a &= v; let a = self.a; self.nz(a); self.fl(C, a & 128 != 0) } 0x4B => { let v = self.rd(rom, ea); self.a &= v; let a = self.a; self.a = self.sh(2, a) }
            0x6B => { let v = self.rd(rom, ea); self.a &= v; let a = self.a; let r = (a >> 1) | ((self.p & C) << 7); self.a = r; self.nz(r); self.fl(C, r & 64 != 0); self.fl(V, (r >> 6 ^ r >> 5) & 1 != 0) }
            0xCB => { let v = self.rd(rom, ea); let t = self.a & self.x; self.fl(C, t >= v); self.x = t.wrapping_sub(v); let x = self.x; self.nz(x) } 0x8B => { let v = self.rd(rom, ea); self.a = (self.a | 0xEE) & self.x & v; let a = self.a; self.nz(a) } 0xAB => { let v = self.rd(rom, ea); self.a = v; self.x = v; self.nz(v) }
            0x9B | 0x9C | 0x9E | 0x9F | 0x93 | 0xBB => { return false } // unstable: treat as failure
            _ => match cc {
                1 | 3 if op & 0xE3 == 0x81 => { let v = self.a; self.wr(ea, v) }
                1 => { if op == 0x89 { let _ = self.rd(rom, ea); } else { let v = self.rd(rom, ea); match op >> 5 { 0 => { self.a |= v; let a = self.a; self.nz(a) } 1 => { self.a &= v; let a = self.a; self.nz(a) } 2 => { self.a ^= v; let a = self.a; self.nz(a) } 3 => self.adc(v), 5 => { self.a = v; self.nz(v) } 6 => { let a = self.a; self.cmp(a, v) } _ => self.adc(!v) } } }
                2 => { if op & 0x1f == 0x02 { } else { let k = op >> 5; let v = if acc { self.a } else { self.rd(rom, ea) }; let r = match k { 0..=3 => self.sh(k, v), 6 => { let r = v.wrapping_sub(1); self.nz(r); r } _ => { let r = v.wrapping_add(1); self.nz(r); r } }; if acc { self.a = r } else { self.wr(ea, r) } } }
                3 => { let k = op >> 5; if op == 0xEB { let v = self.rd(rom, ea); self.adc(!v) } else if k == 5 { let v = self.rd(rom, ea); self.a = v; self.x = v; self.nz(v) } else { let v = self.rd(rom, ea); let r = match k { 0..=3 => self.sh(k, v), 6 => v.wrapping_sub(1), _ => v.wrapping_add(1) }; self.wr(ea, r); match k { 0 => { self.a |= r; let a = self.a; self.nz(a) } 1 => { self.a &= r; let a = self.a; self.nz(a) } 2 => { self.a ^= r; let a = self.a; self.nz(a) } 3 => self.adc(r), 6 => { let a = self.a; self.cmp(a, r) } _ => self.adc(!r) } } }
                _ => { if ea != 0 { let _ = self.rd(rom, ea); } } // NOPs
            } }
        self.pc = n; true }
    /// Run one game frame. 0 ok, 1 left ROM (state is at that instruction), 2 halted/too long.
    pub fn frame(&mut self, rom: &[u8], p1: u8, p2: u8) -> i32 { self.pad = [p1, p2]; self.nmi(rom);
        for _ in 0..60000 { if self.pc == 0x8057 { return 0; } if self.pc < 0x8000 { self.ram_pc = self.pc as i32; return 1; } if !self.step(rom) { return 2; } } 2 }
}
