import sys,os,time,pickle,numpy as np
import os,sys; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../..']
sys.path.insert(0,H+'../../../duo/C'); import nes_emu
import ref0,mk,term
from nes_emu import Emu
import nes_emu
def test(net,n=6,names=1):
    d=H+'rt'; os.makedirs(d,exist_ok=True); ref0.inc(net,d+'/weights.inc'); b,s,u=mk.build(H+'sysstub.s',d+'/weights.inc',None,[f'NAMES={names}'])
    e=Emu(); 
    for a in pickle.load(open(term.C+'build/vr_hits.pkl','rb'))['ctr47_then46']: e.frame(*[int(x) for x in a])
    r=e.ram; r[:256]=b[:256]; r[512:]=b[256:]; nes_emu.L.emu_set_pc(e.e,0x200); e.frame(0,0); rng=np.random.default_rng(1); ok=0
    for t in range(n):
        assert e.pc==s['trap'] or e.pc==s['trap']+0,hex(e.pc)
        sd=int(rng.integers(1,65536)); pre=[int(x) for x in rng.integers(1,27,rng.integers(0,5))]
        r[s['seed']]=sd&255; r[s['seed']+1]=sd>>8; r[0]=0; r[0x100:0x100+len(pre)+1]=[p+9 for p in pre]+[0xfe]; nes_emu.L.emu_set_pc(e.e,s['trapend'])
        f=0
        while True:
            assert e.frame(0,0)==0,'halt'; f+=1
            if e.pc==s['trap'] : break
            assert f<400,'hang'
        o=[int(x) for x in r[0x7c0:0x7c0+int(r[0])]]; w,fs=net.gen(sd,pre); got=[x-9 for x in o if x!=0xfe]; se=int(r[s['seed']])|int(r[s['seed']+1])<<8
        good=got==w and se==fs; ok+=good; print('OK' if good else 'BAD',f,'frames',round(f/max(1,len(w)+(len(w)<10)-len(pre)),2),'per letter',''.join(chr(64+x) for x in w), '' if good else got)
    return ok,n,u
if __name__=='__main__':
    for k,(K,E,Hh) in enumerate(((4,8,28),(3,8,33),(6,4,30),(5,4,31))): print(K,E,Hh,test(ref0.rand(K,E,Hh,k)))
