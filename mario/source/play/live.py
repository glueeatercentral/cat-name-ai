"""headless check of the ship folder: loads by buttons only, types names, prints the NES screen"""
import sys; D=sys.argv[1]; W=sys.argv[2:]; sys.argv=['x']; sys.path.insert(0,D)
import play as P,ctypes as C; from syms import R
assert P.__file__.startswith(D); rom=open(P.os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'),'rb').read(); g=P.Game(P.load_run(D+'/run.bin'),rom,False,None)
class X: perf_counter=staticmethod(lambda:0.); sleep=staticmethod(lambda d:None)
P.time=X; g.cmd=None; assert g.boot(False); L=P.Emu.L; L.emu_vram.restype=C.c_ubyte; L.emu_vram.argtypes=[C.c_void_p,C.c_uint16]
for w in W: g.type(w+'\n')
n=[0,0]
def publish(a,b,snd=True):
    n[0]+=1
    if not g.keys: n[1]+=1
    if n[1]>900: g.cmd='stop'
g.publish=publish; g.play(); print('frames',n[0])
for r in range(30):
    x=''.join(R.get(L.emu_vram(g.e.e,0x2000+r*32+c),'~') for c in range(32)).rstrip()
    if x: print(x)
