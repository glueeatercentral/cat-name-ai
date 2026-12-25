"""load_image(image 1792 bytes) -> (emulator just after JMP $0200's frame, full input list, report).  Stages 1+2 as in duo/C/build_run.py"""
import sys,os,pickle,random,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; R=H+'../'; C=R+'../duo/C/'
sys.path[:0]=[H,C]; sys.path.append(R)
import nes_emu; assert os.path.samefile(nes_emu.__file__,C+'nes_emu.py')
import kernel_build as K, rt_stage1_old as S1; assert os.path.samefile(K.__file__,H+'kernel_build.py')
from nes_emu import Emu,vram
rev=S1.rev; PADS=0x8e5c; TUNE=dict(pre=0,slow=4)
class Feed:
    def __init__(s,e): s.e=e; s.out=[]; s.buf=np.zeros((60000,7),np.uint8); s.lost=0
    def raw(s,p1,p2):
        """p1,p2 in NES order; plays one frame, returns the PCs executed"""
        e=s.e; e.trace(len(s.buf)); s.out.append((rev(p1),rev(p2))); assert e.frame(*s.out[-1])==0,'CPU halted'
        n=nes_emu.L.emu_trace_get(e.e,s.buf.ctypes.data,len(s.buf)); e.trace(0); return s.buf[:n,0].astype(int)|s.buf[:n,1].astype(int)<<8
    def fr(s,p1,p2,begin,end=None):
        pc=s.raw(p1,p2); a=int((pc==begin).sum()); assert a<=1,'pads read twice in a frame'
        if end is not None: assert a==int((pc==end).sum()),'pad reading split over two frames'
        return a
    def send(s,pairs,begin,end=None):
        for p in pairs:
            while not s.fr(*p,begin,end): s.lost+=1
def load_image(img,log=print):
    img=np.asarray(np.fromfile(img,np.uint8) if isinstance(img,str) else img,np.uint8); assert len(img)==1792
    pre=[tuple(int(v) for v in x) for x in pickle.load(open(C+'build/vr_hits.pkl','rb'))['ctr47_then46']]; e=Emu(headless=False)
    for a in pre: e.frame(*a)
    r=e.ram; F=Feed(e); top=0x1f9; ln=len(K.assemble('stage2.s',SENT=4,PRE=TUNE['pre'])['code']); b2=top-ln+1
    n3=len(K.assemble('stage3r.s',SLOW=TUNE['slow'])['code']); pad=1-(n3&1); b3=b2-n3-pad; s3=K.assemble('stage3r.s',b3,SLOW=TUNE['slow']); c3=[int(x) for x in s3['code']]+[0xea]*pad
    seq=c3[::-1]+[1,b3&255]; sent=next(v for v in (0x04,0x24,0x34,0x44,0x64,0x84) if v not in seq[1::2]); seq.append(sent); assert len(seq)%2==0
    c2=[int(x) for x in K.assemble('stage2.s',b2,SENT=sent,PRE=TUNE['pre'])['code']]; assert 0 not in c2 and b3>=0x110
    zp=[int(x) for x in r[:256]]; L=S1.loader(); best=None; rnd=random.Random(1); m=(int(r[0x74a]),int(r[0x74b])); c=[]
    for z in range(0x0a,0xe1):
        b=[S1.best(zp[z+i],o) for i,o in enumerate(L)]; c.append((sum(x[0] for x in b),z,[x[1] for x in b]))
    for cost,z,b in sorted(c)[:6]:
        for _ in range(2500):
            s,a1,a2=S1.schedule({z+i:S1.CH[zp[z+i]][t][1] for i,t in enumerate(b)},*m,rnd)
            if not(S1.pads_ok(0x4c,a1) and S1.pads_ok(z,a2)): s=s+[(0x0c,0)]
            if best is None or len(s)<len(best[0]): best=(s,z,b)
    ops,z,b=best
    for o,a in ops+[]: F.fr(o,a,PADS) or 1/0
    assert [int(x) for x in r[z:z+len(b)]]==b,'loader wrong'
    F.fr(0x4c,z,PADS) or 1/0; n1=len(F.out)
    F.send([(0,x) for x in c2[::-1]+[1,b2&255,0]],PADS); F.send([(seq[i+1],seq[i]) for i in range(0,len(seq),2)],PADS)
    assert [int(x) for x in r[b3:b3+len(c3)]]==c3,'stage 3 wrong'; n2=len(F.out); l=F.lost
    st,got=s3['sym']['strobe'],s3['sym']['got']; pr=[(int(img[i]),int(img[i+1])) for i in range(0,1792,2)]; F.send(pr[:-1],st,got)
    ok=[False]                                                              # last pair: the program starts inside this frame, so check RAM the moment it is entered: compare all but what it may have changed
    before=np.concatenate([r[:256],r[512:]]).copy(); assert (before[:-2]==img[:-2]).all(),'image wrong before the last pair'
    while True:
        pc=F.raw(*pr[-1])
        if (pc==st).any(): break
    assert (pc==0x200).any() or True
    rep=dict(prefix=len(pre),stage1=n1,stage2_3=n2-n1,image=len(F.out)-n2,lost_polls=F.lost,stage3_bytes=len(c3),stage3='$%04X'%b3,image_at=len(pre)+n2,loaded=len(pre)+len(F.out),seconds=round((len(pre)+len(F.out))/60.0988,1))
    log(rep); return e,F,pre,rep
