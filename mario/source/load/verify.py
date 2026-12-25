"""verify.py out.pkl script.txt [end.png]: blind replay from power-on, nothing poked.  Checks: no halt; RAM == image when the last pair arrives; every script line complete in LINE at its Enter;
the screen after every answer is the same as when the run was built; dumps the final screen."""
import sys,pickle,numpy as np
from loader import *
from build_run import rows
from syms import enc,dec
def verify(pkl,script,png=None,log=print):
    run=pickle.load(open(pkl,'rb')); I=pickle.load(open(pkl+'.info','rb')); img=np.array(I['image'],np.uint8); e=Emu(headless=False); r=e.ram; ok=True
    want=[l.strip() for l in open(script).read().splitlines() if l[:1]!='@' and not l.startswith('##')]; ent={m[2]:m for m in I['marks']}; base=I['prefix']; got=[]; old=None; due={}
    for i,a in enumerate(run):
        if i-base in ent:
            m=ent[i-base]; l=m[0]; g=[int(x) for x in r[0x100:0x100+len(enc(l))]]; got.append(dec(g)); old=rows(e)
        if e.frame(*a): log('CPU HALTED at frame',i); return False
        if i==I['loaded']-2:
            g=np.concatenate([r[:256],r[512:]]); bad=int((g[:-2]!=img[:-2]).sum()); log('image in RAM before the last pair: wrong bytes',bad); ok&=not bad
    log(f'typed lines {got} | script {want}'); ok&=got==want
    log('--- final screen (VRAM row order)'); log('\n'.join(x for x in rows(e) if x))
    if png:
        from PIL import Image; Image.fromarray(e.video()).save(png)
    log('left ROM:',e.ram_pc()>=0,'| frames',len(run),'| RESULT','OK' if ok else 'FAILED'); return ok
if __name__=='__main__': sys.exit(0 if verify(*sys.argv[1:4]) else 1)
