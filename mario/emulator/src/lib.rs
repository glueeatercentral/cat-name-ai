// Tiny C ABI around tetanes-core so Python can script the console frame by frame.
pub mod fast;
use std::collections::VecDeque;
use tetanes_core::{control_deck::{Config, ControlDeck, HeadlessMode}, input::{JoypadBtnState, Player}, video::VideoFilter};

pub struct Emu { deck: ControlDeck, trace: VecDeque<(u16,u8,u8,u8,u8,u8)>, cap: usize, ram_pc: i32, oob: u16 }

fn btn(v: u8) -> JoypadBtnState {
    // v is in NES serial order: bit0 A,B,Select,Start,Up,Down,Left,Right bit7
    JoypadBtnState::from_bits_truncate(v as _)
}
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_new(p: *const u8, n: usize, headless: i32) -> *mut Emu {
    let rom = unsafe { std::slice::from_raw_parts(p, n) };
    let cfg = Config::default().with_filter(VideoFilter::Pixellate).with_sram_dir(None).with_concurrent_dpad(true);
    let mut deck = ControlDeck::with_config(cfg);
    if headless != 0 { deck.set_headless_mode(HeadlessMode::NO_AUDIO); }
    if deck.load_rom("smb", &mut &rom[..]).is_err() { return std::ptr::null_mut(); }
    Box::into_raw(Box::new(Emu { deck, trace: VecDeque::new(), cap: 0, ram_pc: -1, oob: 0 }))
}
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_free(e: *mut Emu) { drop(unsafe { Box::from_raw(e) }) }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_trace(e: *mut Emu, cap: usize) { let e = unsafe { &mut *e }; e.cap = cap; e.trace.clear(); }
/// Run one video frame. Returns 0 ok, 1 CPU jammed. Records first PC outside ROM in ram_pc.
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_frame(e: *mut Emu, p1: u8, p2: u8) -> i32 {
    let e = unsafe { &mut *e };
    e.deck.joypad_mut(Player::One).buttons = btn(p1);
    e.deck.joypad_mut(Player::Two).buttons = btn(p2);
    e.deck.clear_audio_samples();
    // clock_instr never rebases the u32 master clocks while no NMI runs: they would wrap after 12018 frames and freeze the PPU
    { let b = e.deck.bus_mut(); let m = b.ppu.master_clock.min(b.cpu.master_clock); b.cpu.master_clock -= m; b.ppu.master_clock -= m; }
    let f = e.deck.frame_number();
    while e.deck.frame_number() == f {
        let c = &e.deck.bus().cpu;
        let pc = c.pc;
        if pc < 0x8000 && e.ram_pc < 0 { e.ram_pc = pc as i32; }
        if e.cap > 0 {
            if e.trace.len() == e.cap { e.trace.pop_front(); }
            e.trace.push_back((pc, c.acc, c.x, c.y, c.status.bits(), c.sp));
        }
        if e.deck.clock_instr().is_err() { return 1; }
    }
    0
}
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_ram_pc(e: *mut Emu, reset: i32) -> i32 { let e = unsafe { &mut *e }; let r = e.ram_pc; if reset != 0 { e.ram_pc = -1; } r }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_pc(e: *mut Emu) -> i32 { unsafe { (*e).deck.bus().cpu.pc as i32 } }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_ram(e: *mut Emu) -> *mut u8 { unsafe { (*e).deck.wram_mut().as_mut_ptr() } }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_video(e: *mut Emu, out: *mut u8) { let e = unsafe { &mut *e }; let f = e.deck.frame_buffer(); unsafe { std::ptr::copy_nonoverlapping(f.as_ptr(), out, f.len()) } }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_audio(e: *mut Emu, out: *mut f32, max: usize) -> usize { let a = unsafe { (*e).deck.audio_samples() }; let n = a.len().min(max); unsafe { std::ptr::copy_nonoverlapping(a.as_ptr(), out, n) }; n }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_trace_get(e: *mut Emu, out: *mut u8, max: usize) -> usize {
    let e = unsafe { &mut *e }; let n = e.trace.len().min(max); let o = unsafe { std::slice::from_raw_parts_mut(out, n * 7) };
    for (i, t) in e.trace.iter().skip(e.trace.len() - n).enumerate() { o[i*7..i*7+7].copy_from_slice(&[t.0 as u8, (t.0 >> 8) as u8, t.1, t.2, t.3, t.4, t.5]); }
    n
}
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_save(e: *mut Emu) -> *mut Vec<u8> { let mut v = Vec::new(); unsafe { (*e).deck.serialize_state(&mut v).unwrap() }; Box::into_raw(Box::new(v)) }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_load(e: *mut Emu, s: *const Vec<u8>) -> i32 { let e = unsafe { &mut *e }; e.ram_pc = -1; e.deck.deserialize_state(unsafe { &*s }).is_err() as i32 }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_save_free(s: *mut Vec<u8>) { drop(unsafe { Box::from_raw(s) }) }

// ---------- evolutionary search, compiled ----------
use std::collections::HashMap;
use std::sync::Mutex;
use std::time::{Duration, Instant};
struct Rng(u64);
impl Rng { fn n(&mut self, m: usize) -> usize { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; ((self.0 >> 11) as usize) % m } fn f(&mut self) -> f64 { self.n(1 << 30) as f64 / (1u64 << 30) as f64 } }
const ACT: [u8; 24] = [130,130,130,130,130,128,128,129,129,129,131,131,131,131,131,131,0,1,2,2,66,67,65,32];
fn seq(r: &mut Rng, n: usize, out: &mut Vec<u8>) { let e = out.len() + n; while out.len() < e { let a = ACT[r.n(24)]; let k = [1,2,3,4,6,8,12,16,24][r.n(9)]; for _ in 0..k.min(e - out.len()) { out.push(a); } } }
#[derive(Clone)] struct Ind { inp: Vec<u8>, pk: i32, pi: usize }
#[repr(C)] pub struct Ev { pub kind: i32, pub val: i32, pub frame: i32, pub x: i32, pub peak: i32, pub len: i32 }
fn step(d: &mut ControlDeck, b: u8, b2: u8) -> (bool, i32) {
    d.joypad_mut(Player::One).buttons = btn(b); d.joypad_mut(Player::Two).buttons = btn(b2); d.clear_audio_samples();
    let f = d.frame_number(); let mut rp = -1;
    while d.frame_number() == f { let pc = d.bus().cpu.pc; if pc < 0x8000 && rp < 0 { rp = pc as i32; return (true, rp); } if d.clock_instr().is_err() { return (false, rp); } }
    (true, rp)
}
/// Evolve inputs from `st` to overfill VRAM buffer 1. Reports events: kind 0 = best peaks, 1 = counter value, 2 = PC in RAM.
#[unsafe(no_mangle)] pub unsafe extern "C" fn evolve(rom: *const u8, rn: usize, st: *const Vec<u8>, init: *const u8, il: usize, seconds: f64, threads: usize, seed: u64, lo: i32, hi: i32,
    evs: *mut Ev, maxev: usize, bufs: *mut u8, blen: usize, evals: *mut u64) -> usize {
    let rom = unsafe { std::slice::from_raw_parts(rom, rn) }; let st = unsafe { &*st }; let init = unsafe { std::slice::from_raw_parts(init, il) }.to_vec();
    let arch: Mutex<HashMap<(i32, usize), Ind>> = Mutex::new(HashMap::new()); let out: Mutex<Vec<(i32, i32, usize, i32, i32, Vec<u8>)>> = Mutex::new(vec![]); let cnt = std::sync::atomic::AtomicU64::new(0);
    let seenv: Mutex<HashMap<(i32, i32, i32), u32>> = Mutex::new(HashMap::new());
    let t0 = Instant::now(); let lim = Duration::from_secs_f64(seconds);
    std::thread::scope(|sc| for t in 0..threads { let (arch, out, cnt, seenv, init) = (&arch, &out, &cnt, &seenv, &init); sc.spawn(move || {
        let mut d = ControlDeck::with_config(Config::default().with_filter(VideoFilter::Pixellate).with_sram_dir(None).with_concurrent_dpad(true));
        d.set_headless_mode(HeadlessMode::NO_AUDIO); let _ = d.load_rom("s", &mut &rom[..]);
        let mut r = Rng((seed + 1) * 0x9E3779B97F4A7C15 ^ ((t as u64 + 1) * 0xD1B54A32D192ED03));
        while t0.elapsed() < lim {
            let par: Option<Ind> = { let a = arch.lock().unwrap(); if a.len() < 6 || r.f() < 0.04 { None } else { let mut best: Option<&Ind> = None; let ks: Vec<&Ind> = a.values().collect(); for _ in 0..(1 + r.n(6)) { let c = ks[r.n(ks.len())]; if best.map_or(true, |b| c.pk > b.pk) { best = Some(c); } } best.cloned() } };
            let mut inp; 
            match par { None => { inp = init.clone(); let keep = r.n(inp.len() + 1); inp.truncate(keep.max(inp.len() / 2)); seq(&mut r, 260, &mut inp); }
                Some(p) => { inp = p.inp; for _ in 0..(1 + r.n(3)) { let back = (r.f() * r.f() * 110.0) as usize; let c = p.pi.saturating_sub(back).min(inp.len() - 1);
                    match r.n(10) { 0..=3 => { let k = [1,2,4,8,16,30][r.n(6)]; let mut s = vec![]; seq(&mut r, k, &mut s); for (i, v) in s.into_iter().enumerate() { if c + i < inp.len() { inp[c + i] = v; } } }
                        4 | 5 => { let v = inp[c]; for _ in 0..(1 + r.n(6)) { inp.insert(c, v); } } 6 | 7 => { for _ in 0..(1 + r.n(6)) { if c < inp.len() { inp.remove(c); } } }
                        8 => { for i in 0..(1 + r.n(5)) { if c + i < inp.len() { inp[c + i] ^= 2; } } } _ => { inp.truncate(c); seq(&mut r, 120, &mut inp); } } }
                    if inp.len() < p.pi + 90 { seq(&mut r, 120, &mut inp); } inp.truncate(p.pi + 260); } }
            if d.deserialize_state(st).is_err() { return; }
            let (mut pk, mut pi, mut pkx) = (0i32, 0usize, 0i32); let mut prev = d.wram()[0x3ee]; let mut stop = usize::MAX;
            for i in 0..inp.len() {
                if i > stop { break; }
                let (ok, rp) = step(&mut d, inp[i], 0); let w = d.wram(); let x = w[0x6d] as i32 * 256 + w[0x86] as i32;
                if rp >= 0 { let mut s = seenv.lock().unwrap(); let c = s.entry((2, rp, x >> 4)).or_insert(0); *c += 1; if *c <= 3 { out.lock().unwrap().push((2, rp, i, x, pk, inp[..=i].to_vec())); } break; }
                if !ok || w[0x0e] == 0x0b || w[0x0e] == 6 || w[0xb5] > 1 || w[0x770] != 1 || w[0x756] < 1 || x > hi { break; }
                let v = w[0x300] as i32; if x >= lo && v > pk { pk = v; pi = i; pkx = x; if pk > 63 { stop = i + 200; } }
                let c = w[0x3ee]; if c > 1 && c != prev && !(prev > 1 && c == prev ^ 1) { let mut s = seenv.lock().unwrap(); let k = s.entry((1, c as i32, x >> 4)).or_insert(0); *k += 1; if *k <= 3 { out.lock().unwrap().push((1, c as i32, i, x, pk, inp[..=i].to_vec())); } } prev = c;
            }
            cnt.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            if pk > 20 { let k = (pkx >> 4, pi % 8); let mut a = arch.lock().unwrap(); if a.get(&k).map_or(true, |o| pk > o.pk || (pk == o.pk && r.n(4) == 0)) { a.insert(k, Ind { inp, pk, pi }); } }
        } }); });
    let mut o = out.into_inner().unwrap(); let a = arch.into_inner().unwrap(); let mut b: Vec<&Ind> = a.values().collect(); b.sort_by_key(|i| -i.pk);
    for i in b.iter().take(12) { let e = (i.pi + 1).min(i.inp.len()); o.push((0, i.pk, i.pi, 0, i.pk, i.inp[..e].to_vec())); }
    unsafe { *evals = cnt.load(std::sync::atomic::Ordering::Relaxed); }
    let n = o.len().min(maxev); for (i, e) in o.iter().take(n).enumerate() { let l = e.5.len().min(blen); unsafe { *evs.add(i) = Ev { kind: e.0, val: e.1, frame: e.2 as i32, x: e.3, peak: e.4, len: l as i32 }; std::ptr::copy_nonoverlapping(e.5.as_ptr(), bufs.add(i * blen), l); } }
    n
}
/// Check the fast core against the accurate one: returns first frame whose RAM differs (or -1).
#[unsafe(no_mangle)] pub unsafe extern "C" fn fast_check(e: *mut Emu, inp: *const u8, n: usize, diffs: *mut i32) -> i32 {
    let e = unsafe { &mut *e }; let rom: Vec<u8> = (0x8000..=0xffffu32).map(|a| e.deck.bus().peek(a as u16)).collect(); let inp = unsafe { std::slice::from_raw_parts(inp, n) };
    let mut f = fast::Fast::new(&e.deck.wram()[..], e.deck.bus().cpu.sp); if e.deck.bus().cpu.pc != 0x8057 { return -2 - e.deck.bus().cpu.pc as i32; }
    for i in 0..n { unsafe { emu_frame(e, inp[i], 0); } let r = f.frame(&rom, inp[i], 0); let w = e.deck.wram(); let mut k = 0;
        for a in 0..2048 { if a != 0x1fd && (a < 0x100 || a >= 0x1f0 || (0x100..0x140).contains(&a)) && w[a] != f.r[a] { if k < 16 { unsafe { *diffs.add(k) = a as i32; } } k += 1; } } if k > 0 || r != 0 { return i as i32; } } -1 }
/// Fast core speed test: frames per second.
#[unsafe(no_mangle)] pub unsafe extern "C" fn fast_speed(e: *mut Emu, inp: *const u8, n: usize) -> f64 {
    let e = unsafe { &mut *e }; let rom: Vec<u8> = (0x8000..=0xffffu32).map(|a| e.deck.bus().peek(a as u16)).collect(); let inp = unsafe { std::slice::from_raw_parts(inp, n) };
    let mut f = fast::Fast::new(&e.deck.wram()[..], e.deck.bus().cpu.sp); let t = Instant::now(); for i in 0..n { f.frame(&rom, inp[i], 0); } n as f64 / t.elapsed().as_secs_f64() }
fn fstate(e: *mut Emu, st: *const Vec<u8>) -> (Vec<u8>, fast::Fast) { let e = unsafe { &mut *e }; let _ = e.deck.deserialize_state(unsafe { &*st }); let rom: Vec<u8> = (0x8000..=0xffffu32).map(|a| e.deck.bus().peek(a as u16)).collect(); let f = fast::Fast::new(&e.deck.wram()[..], e.deck.bus().cpu.sp); (rom, f) }
/// Fast version of the overflow search. goal 0: overflow buffer 1 and log counter values; events as in `evolve`.
#[unsafe(no_mangle)] pub unsafe extern "C" fn evolve_fast(e: *mut Emu, st: *const Vec<u8>, init: *const u8, il: usize, seconds: f64, threads: usize, seed: u64, lo: i32, hi: i32, after: usize,
    evs: *mut Ev, maxev: usize, bufs: *mut u8, blen: usize, evals: *mut u64) -> usize {
    let (rom, f0) = fstate(e, st); let init = unsafe { std::slice::from_raw_parts(init, il) }.to_vec();
    let arch: Mutex<HashMap<(i32, usize, i32), Ind>> = Mutex::new(HashMap::new()); let out: Mutex<Vec<(i32, i32, usize, i32, i32, Vec<u8>)>> = Mutex::new(vec![]); let cnt = std::sync::atomic::AtomicU64::new(0);
    let seenv: Mutex<HashMap<(i32, i32, i32), u32>> = Mutex::new(HashMap::new()); let t0 = Instant::now(); let lim = Duration::from_secs_f64(seconds);
    std::thread::scope(|sc| for t in 0..threads { let (arch, out, cnt, seenv, init, rom, f0) = (&arch, &out, &cnt, &seenv, &init, &rom, &f0); sc.spawn(move || {
        let mut r = Rng((seed + 1) * 0x9E3779B97F4A7C15 ^ ((t as u64 + 1) * 0xD1B54A32D192ED03)); let mut elites: Vec<Ind> = vec![]; let mut it = 0u32;
        while t0.elapsed() < lim {
            if it % 64 == 0 { elites = arch.lock().unwrap().values().cloned().collect(); } it += 1;
            let mut inp;
            if elites.len() < 6 || r.f() < 0.03 { inp = init.clone(); let l = inp.len(); if l > 0 { inp.truncate(l / 2 + r.n(l / 2 + 1)); } seq(&mut r, 300, &mut inp); }
            else { let mut b = r.n(elites.len()); for _ in 0..r.n(6) { let c = r.n(elites.len()); if elites[c].pk > elites[b].pk { b = c; } } let p = &elites[b]; inp = p.inp.clone();
                for _ in 0..(1 + r.n(3)) { let back = if p.pk >= 200 && r.n(3) > 0 { -(r.n(after.max(1)) as i64) } else { (r.f() * r.f() * 110.0) as i64 }; let c = ((p.pi as i64 - back).max(0) as usize).min(inp.len() - 1);
                    match r.n(10) { 0..=3 => { let k = [1,2,4,8,16,30][r.n(6)]; let mut s = vec![]; seq(&mut r, k, &mut s); for (i, v) in s.into_iter().enumerate() { if c + i < inp.len() { inp[c + i] = v; } } }
                        4 | 5 => { let v = inp[c]; for _ in 0..(1 + r.n(6)) { inp.insert(c, v); } } 6 | 7 => { for _ in 0..(1 + r.n(6)) { if c < inp.len() - 1 { inp.remove(c); } } }
                        8 => { for i in 0..(1 + r.n(5)) { if c + i < inp.len() { inp[c + i] ^= 2; } } } _ => { inp.truncate(c + 1); seq(&mut r, 140, &mut inp); } } }
                if inp.len() < p.pi + after + 20 { seq(&mut r, after + 60, &mut inp); } inp.truncate(if p.pk >= 100 { p.pi + after + 60 } else { p.pi + 110 }); }
            let mut f = f0.clone(); let (mut pk, mut pi, mut pkx) = (0i32, 0usize, 0i32); let mut prev = f.r[0x3ee]; let mut stop = usize::MAX; let mut last = 0i32; let mut spill = -1i32;
            for i in 0..inp.len() { if i > stop { break; }
                let rc = f.frame(rom, inp[i], 0); let w = &f.r; let x = w[0x6d] as i32 * 256 + w[0x86] as i32;
                if rc == 1 { let mut s = seenv.lock().unwrap(); let c = s.entry((2, f.ram_pc, prev as i32)).or_insert(0); *c += 1; if *c <= 6 { out.lock().unwrap().push((2, f.ram_pc, prev as usize, x, pk, inp[..=i].to_vec())); } break; }
                if rc != 0 || w[0x0e] == 0x0b || w[0x0e] == 6 || w[0xb5] > 1 || w[0x770] != 1 || w[0x756] < 1 || x > hi { break; }
                let off = w[0x300] as i32; let col = w[0x773] == 6; let c0 = w[0x3ee];
                // best: spill on a column-drawing frame, better still if it lands on the brick counter
                let v = if c0 > 1 { 200 } else if off > 63 && col && last <= 63 { { let q = (w[0x340] as i32 - 29) & 255; spill = q; 100 + if (0x90..=0xad).contains(&q) { 60 } else if q >= 0x80 { 30 } else if q >= 0x10 { 10 } else { 0 } } } else if off > 63 { 60 } else if col { off } else { off - 9 }; last = off;
                if c0 <= 1 && stop == usize::MAX && v >= 100 { if let Ok(mut s) = seenv.try_lock() { let k = s.entry((3, spill, 0)).or_insert(0); *k += 1; if *k == 1 { out.lock().unwrap().push((3, spill, i, x, off, inp[..=i].to_vec())); } } }
                if x >= lo && v > pk && (stop == usize::MAX || v == 200) { pk = v; pi = i; pkx = x; if pk >= 100 { stop = i + after; } }
                let c = w[0x3ee]; if c > 1 && c != prev && !(prev > 1 && c == prev ^ 1) { let mut s = seenv.lock().unwrap(); let k = s.entry((1, c as i32, x >> 5)).or_insert(0); *k += 1; if *k <= 3 { out.lock().unwrap().push((1, c as i32, i, x, pk, inp[..=i].to_vec())); } } prev = c;
            }
            cnt.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            if pk > 20 { let k = (pkx >> 4, pi % 8, if pk >= 200 { 1000 + f.r[0x3ee] as i32 } else { if pk >= 100 { 1 + spill } else { 0 } }); let mut a = arch.lock().unwrap(); if a.get(&k).map_or(true, |o| pk > o.pk || (pk == o.pk && r.n(3) == 0)) { a.insert(k, Ind { inp, pk, pi }); } }
        } }); });
    let mut o = out.into_inner().unwrap(); let a = arch.into_inner().unwrap(); let mut b: Vec<&Ind> = a.values().collect(); b.sort_by_key(|i| -i.pk);
    for i in b.iter().take(40) { let e = (i.pi + 1).min(i.inp.len()); o.push((0, i.pk, i.pi, 0, i.pk, i.inp[..e].to_vec())); }
    unsafe { *evals = cnt.load(std::sync::atomic::Ordering::Relaxed); }
    let n = o.len().min(maxev); for (i, e) in o.iter().take(n).enumerate() { let l = e.5.len().min(blen); unsafe { *evs.add(i) = Ev { kind: e.0, val: e.1, frame: e.2 as i32, x: e.3, peak: e.4, len: l as i32 }; std::ptr::copy_nonoverlapping(e.5.as_ptr(), bufs.add(i * blen), l); } }
    n }
/// Run until the frame number changes, logging (pc, scanline, dot at END of each instruction, opcode) as 4 u16 per instruction.
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_frame_log(e: *mut Emu, p1: u8, p2: u8, out: *mut u16, max: usize) -> usize {
    let e = unsafe { &mut *e }; e.deck.joypad_mut(Player::One).buttons = btn(p1); e.deck.joypad_mut(Player::Two).buttons = btn(p2); e.deck.clear_audio_samples();
    let f = e.deck.frame_number(); let mut n = 0usize;
    while e.deck.frame_number() == f { let pc = e.deck.bus().cpu.pc; let op = e.deck.bus().peek(pc); if e.deck.clock_instr().is_err() { return usize::MAX; }
        if n < max { let b = e.deck.bus(); unsafe { *out.add(n*4) = pc; *out.add(n*4+1) = b.ppu.scanline; *out.add(n*4+2) = b.ppu.cycle; *out.add(n*4+3) = op as u16; } n += 1; } }
    n }
/// Raw PPU frame: 256*240 u16 colour indices (emphasis in bits 6-8).
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_index(e: *mut Emu, out: *mut u16) { let e = unsafe { &mut *e }; let f = e.deck.bus().ppu.frame_buffer(); unsafe { std::ptr::copy_nonoverlapping(f.as_ptr(), out, f.len()) } }
/// Peek VRAM/palette through the PPU bus
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_vram(e: *mut Emu, a: u16) -> u8 { let e = unsafe { &mut *e }; e.deck.bus().ppu_bus_peek(a) }
#[unsafe(no_mangle)] pub unsafe extern "C" fn emu_set_pc(e: *mut Emu, a: u16) { unsafe { (*e).deck.bus_mut().cpu.pc = a } }
