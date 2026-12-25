import sys,random,ctypes as C,threading,time; run=sys.argv[1]; sys.argv=['x']
import play as P; from syms import R
rom=open(P.os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'),'rb').read(); g=P.Game(P.load_run(run),rom,False,None)
random.seed(4); N=[''.join(random.choice('AABLMOZ') for _ in range(random.randint(1,9))) for _ in range(120)]; got=[]; T=P.time; T.sleep=lambda d:None
class X: perf_counter=staticmethod(lambda:0.); sleep=staticmethod(lambda d:None)
P.time=X; L=None; g.cmd=None; assert g.boot(False); L=P.Emu.L; L.emu_vram.restype=C.c_ubyte; L.emu_vram.argtypes=[C.c_void_p,C.c_uint16]
for n in N:
    g.type(n+'\n')
pub=g.publish; k=[0]
def publish(a,b,snd=True):
    k[0]+=1
    if not g.keys: k.append(0)
    if len(k)>60: g.cmd='stop'
    if k[0]%5==0:
        t=[''.join(R.get(L.emu_vram(g.e.e,0x2000+r*32+c),'~') for c in range(32)).strip() for r in range(30)]
        for x in t:
            if x and x not in seen: seen.add(x)
seen=set(); g.publish=publish; g.play(); miss=[n for n in N if n not in seen]; print('names',len(N),'frames',k[0],'missing on screen',miss[:10])
