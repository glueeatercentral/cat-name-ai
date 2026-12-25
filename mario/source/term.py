import sys,os,pickle,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H)
os.environ.setdefault('SMB_ROM',H+'../smb.nes')
C=H+'../duo/C/'; sys.path.append(C)
from nes_emu import Emu,vram
import nes_emu
from syms import *
rev=lambda v:int(f'{v:08b}'[::-1],2)
_base=None
class Term:
    """image: path or 1792 bytes ($0000-$00FF, $0200-$07FF). Pokes it into RAM in the post-glitch state."""
    def __init__(s,image,headless=True):
        global _base
        s.e=Emu(headless=headless)
        for a in pickle.load(open(C+'build/vr_hits.pkl','rb'))['ctr47_then46']: s.e.frame(*[int(x) for x in a])
        d=np.fromfile(image,np.uint8) if isinstance(image,str) else np.asarray(image,np.uint8); assert len(d)==1792
        s.e.ram[:256]=d[:256]; s.e.ram[512:]=d[256:]; nes_emu.L.emu_set_pc(s.e.e,0x200); s.inputs=[]; s.idle(60)
    def fr(s,p2=0,p1=0):
        """p1,p2 in NES order (A=bit7..Right=bit0)"""
        a=(rev(p1),rev(p2)); s.inputs.append(a); assert s.e.frame(*a)==0,'CPU halted'
    def idle(s,n): [s.fr() for _ in range(n)]
    def type(s,text,gap=1,hold=1):
        for c in enc(text):
            for _ in range(hold): s.fr(c^255)
            s.idle(gap)
    def screen(s): return [dec(r).rstrip() for r in vram(s.e,0x2000,960).reshape(30,32)]        # raw nametable rows (ring buffer order)
    def text(s,rows=None): return '\n'.join(x[1:] for x in s.screen() if x.strip())
    def run(s,line,maxf=1200,quiet=12):
        """type a line + Enter, wait until the screen has been still for `quiet` frames; returns the screen text"""
        s.type(line+'\n'); last=None; q=0
        for _ in range(maxf):
            s.fr(); t=s.screen(); q=q+1 if t==last else 0; last=t
            if q>=quiet: break
        return s.text()
    def png(s,p):
        from PIL import Image; Image.fromarray(s.e.video()).resize((768,720),0).save(p)
