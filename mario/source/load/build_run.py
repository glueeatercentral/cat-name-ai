"""build_run.py image.bin script.txt out.pkl [--hold 2] [--gap 2] [--jit 2] [--start 60] [--end 150]
Power-on -> Mario -> glitch -> load the image -> type the script on pad 2.  out.pkl = list of (p1,p2) per frame, emulator bit order (A=1..Right=128).
Script: every line is typed + Enter; an EMPTY line = just Enter; `@90` = pause 90 frames (also changes the random seed); `@speed HOLD GAP JIT` = typing speed;
`@keys TEXT` = type without Enter; `@scan N` = before the next Enter only LIST what 0..N-1 extra frames of waiting would give (nothing chosen); `@enter D` = wait D extra frames before the next Enter; `##` comment.
Every key is held until the program has really read the pads `hold` times, and released until it has read them `gap` times.  Before Enter the LINE buffer ($0100) must equal the line.
After Enter it waits until the program is back in its key-waiting loop (for 4 frames all executed addresses are ones seen while idle at the first prompt), so thinking time does not matter."""
import sys,pickle,random,argparse,numpy as np
import loader
from loader import *
from syms import enc,dec,ENTER
def strobes(img):
    m=np.zeros(2048,int); m[:256]=img[:256]; m[512:]=img[256:]
    return np.array([i for i in range(2046) if m[i] in(0x8c,0x8d,0x8e) and m[i+1]==0x16 and m[i+2]==0x40]+[0x8e5e])
def rows(e): return [''.join(' ' if v==0x27 else dec([v]) for v in x[1:]).rstrip() for x in vram(e,0x2000,960).reshape(30,32)]   # $27 = the cursor block
class Typist:
    def __init__(s,e,F,img,log=print): s.e,s.F,s.log=e,F,log; s.st=strobes(img); s.rnd=random.Random(3); s.marks=[]
    def f(s,k=0,p1=0): s.pc=s.F.raw(p1,k); return bool(np.isin(s.pc,s.st).any())
    def held(s,k,n,cap=600):
        i=j=0
        while i<n:
            i+=s.f(k); j+=1; assert j<cap,'program does not read the pads'
    def pause(s,n): [s.f() for _ in range(n)]
    def learn(s,n=100):
        for _ in range(600):
            if s.f(): break
        s.pause(30); q=[]
        for _ in range(n): s.f(); q.append(s.pc)
        s.idle=np.unique(np.concatenate(q))
    def wait(s,cap=7200):
        q=[]                                                             # back at the prompt = 10 idle frames in a row that read the pads at least 4 times (the poll may miss every other frame)
        for i in range(cap):
            r=s.f(); q=q+[r] if np.isin(s.pc,s.idle).all() else []
            if len(q)>=10 and sum(q[-10:])>=4: return i+1
        raise SystemExit('program never came back to the prompt\n'+s.screen())
    def screen(s): return '\n'.join(x for x in rows(s.e) if x)
    def keys(s,t,hold,gap,jit):
        for c in t: s.held(c^255,hold); s.held(0,gap+s.rnd.randint(0,jit))
    def script(s,lines,hold=2,gap=2,jit=2,check=True):
        scan=late=0
        for l in lines:
            if l.startswith('##'): continue
            if l[:1]=='@':
                w=l[1:].split(None,1)
                if w[0]=='speed': hold,gap,jit=map(int,w[1].split())
                elif w[0]=='scan': scan=int(w[1])
                elif w[0]=='enter': late=int(w[1])
                elif w[0]=='keys': s.keys(enc(w[1]),hold,gap,jit)
                else: s.pause(int(w[0]))
                continue
            l=l.strip(); t=enc(l); a=len(s.F.out); s.keys(t,hold,gap,jit)
            if check: g=[int(x) for x in s.e.ram[0x100:0x100+len(t)]]; assert g==t,f'typed {l!r}, LINE holds {dec(g)!r}'
            old=rows(s.e)
            if scan:
                st=s.e.save(); n0=len(s.F.out)
                for d in range(scan):
                    s.e.load(st); s.pause(d); s.keys([ENTER],hold,gap,0); s.wait(); s.log(f'  scan {l!r} @enter {d}: {[y for x,y in zip(old,rows(s.e)) if x!=y and y]}')
                s.e.load(st); del s.F.out[n0:]; scan=0
            s.pause(late); late=0; b=len(s.F.out); s.keys([ENTER],hold,gap,0); n=s.wait(); new=[y for x,y in zip(old,rows(s.e)) if x!=y and y]; s.marks.append((l,a,b,n,new)); s.log(f'{l!r}: Enter at {b}, answer took {n} frames, changed rows {new}')
def build(img,lines,log=print,start=60,end=150,**kw):
    img=np.fromfile(img,np.uint8) if isinstance(img,str) else img; e,F,pre,rep=load_image(img,log); t=Typist(e,F,img,log); t.learn(max(start,60)); t.script(lines,**kw); t.pause(end)
    full=pre+F.out; rep.update(total=len(full),total_seconds=round(len(full)/60.0988,1),marks=t.marks); return full,rep
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('image'); p.add_argument('script'); p.add_argument('out')
    for n,d in (('hold',2),('gap',2),('jit',2),('start',60),('end',150)): p.add_argument('--'+n,type=int,default=d)
    p.add_argument('--nocheck',action='store_true'); a=p.parse_args()
    full,rep=build(a.image,open(a.script).read().splitlines(),start=a.start,end=a.end,hold=a.hold,gap=a.gap,jit=a.jit,check=not a.nocheck)
    pickle.dump(full,open(a.out,'wb')); pickle.dump(dict(rep,image=[int(x) for x in np.fromfile(a.image,np.uint8)]),open(a.out+'.info','wb')); print(a.out,len(full),'frames =',rep['total_seconds'],'s; record with --start 32 --hex',rep['prefix'])
