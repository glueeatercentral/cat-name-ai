"""Python wrapper round the emulator library: frames, savestates, RAM, tracing."""
import ctypes as C, os, numpy as np
H=os.path.dirname(os.path.abspath(__file__))
L=C.CDLL(H+'/../kemu/target/release/libcatemu.dylib')
P=C.c_void_p
for n,r,a in [('new',P,[C.c_char_p,C.c_size_t,C.c_int]),('free',None,[P]),('trace',None,[P,C.c_size_t]),('frame',C.c_int,[P,C.c_ubyte,C.c_ubyte]),
 ('ram_pc',C.c_int,[P,C.c_int]),('pc',C.c_int,[P]),('ram',P,[P]),('video',None,[P,P]),('audio',C.c_size_t,[P,P,C.c_size_t]),
 ('trace_get',C.c_size_t,[P,P,C.c_size_t]),('save',P,[P]),('load',C.c_int,[P,P]),('save_free',None,[P])]:
    f=getattr(L,'emu_'+n); f.restype=r; f.argtypes=a
A,B,SEL,START,UP,DOWN,LEFT,RIGHT=1,2,4,8,16,32,64,128
ROM=os.environ.get('SMB_ROM',H+'/../../smb.nes')
class State:
    def __init__(s,p): s.p=p
    def __del__(s):
        if L is not None: L.emu_save_free(s.p)
class Emu:
    def __init__(s,rom=None,headless=True):
        d=open(rom or ROM,'rb').read(); s.e=L.emu_new(d,len(d),int(headless)); assert s.e
    @property
    def ram(s): return np.ctypeslib.as_array(C.cast(L.emu_ram(s.e),C.POINTER(C.c_ubyte)),(2048,))
    def frame(s,p1=0,p2=0): return L.emu_frame(s.e,p1,p2)
    def save(s): return State(L.emu_save(s.e))
    def load(s,st): assert L.emu_load(s.e,st.p)==0
    def ram_pc(s,reset=False): return L.emu_ram_pc(s.e,int(reset))
    @property
    def pc(s): return L.emu_pc(s.e)
    def video(s):
        b=np.zeros((240,256,4),np.uint8); L.emu_video(s.e,b.ctypes.data); return b[...,:3]
    def audio(s):
        b=np.zeros(8192,np.float32); return b[:L.emu_audio(s.e,b.ctypes.data,8192)].copy()
    def trace(s,cap): L.emu_trace(s.e,cap)
    def trace_get(s,n):
        b=np.zeros((n,7),np.uint8); k=L.emu_trace_get(s.e,b.ctypes.data,n); b=b[:k]
        return [(int(r[0])|int(r[1])<<8,*map(int,r[2:])) for r in b]
L.emu_frame_log.restype=C.c_size_t; L.emu_frame_log.argtypes=[P,C.c_ubyte,C.c_ubyte,P,C.c_size_t]
L.emu_index.restype=None; L.emu_index.argtypes=[P,P]; L.emu_vram.restype=C.c_ubyte; L.emu_vram.argtypes=[P,C.c_uint16]
def frame_log(e,cap=20000):
    b=np.zeros((cap,4),np.uint16); n=L.emu_frame_log(e.e,0,0,b.ctypes.data,cap); assert n<2**60,'CPU jam'; return b[:n].astype(int)
def index(e):
    b=np.zeros((240,256),np.uint16); L.emu_index(e.e,b.ctypes.data); return b
def vram(e,a,n=1): return np.array([L.emu_vram(e.e,a+i) for i in range(n)],np.uint8)
L.emu_set_pc.restype=None; L.emu_set_pc.argtypes=[P,C.c_uint16]
