#!/usr/bin/env python3
"""A neural network that invents cat names, running INSIDE Super Mario Bros.  Type to it live from your Mac keyboard.

    /usr/bin/python3 play.py            then a browser page opens (only reachable from this Mac)

The unmodified game is run in the emulator; the recorded button presses in run.bin play Mario, trigger the glitch and load the network.
After that every key you press becomes one button combination on controller 2.  Needs nothing but the Python that comes with macOS.
Options: run file (.bin or .pkl, default run.bin), --watch (Mario at normal speed), --port N, --no-open,
         --image prog.bin (put a program into RAM directly, for development), --pack in.pkl out.bin (convert an input list)"""
import sys,os,ctypes as C,threading,time,json,struct,pickle,argparse,webbrowser,collections
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H)
from syms import S,ENTER,BACK
FPS=39375000/655171; GLITCH=3893
rev=[int(f'{v:08b}'[::-1],2) for v in range(256)]
def load_run(p):
    if p.endswith('.pkl'): return [(int(a),int(b)) for a,b in pickle.load(open(p,'rb'))]
    d=open(p,'rb').read(); return list(zip(d[::2],d[1::2]))
class Emu:
    L=None
    def __init__(s,rom):
        if Emu.L is None:
            L=Emu.L=C.CDLL(H+'libcatemu.dylib'); P=C.c_void_p
            for n,r,a in [('new',P,[C.c_char_p,C.c_size_t,C.c_int]),('free',None,[P]),('trace',None,[P,C.c_size_t]),('frame',C.c_int,[P,C.c_ubyte,C.c_ubyte]),('ram',P,[P]),('video',None,[P,P]),
                ('audio',C.c_size_t,[P,P,C.c_size_t]),('trace_get',C.c_size_t,[P,P,C.c_size_t]),('save',P,[P]),('load',C.c_int,[P,P]),('save_free',None,[P]),('set_pc',None,[P,C.c_uint16])]:
                f=getattr(L,'emu_'+n); f.restype=r; f.argtypes=a
        s.rom=rom; s.e=Emu.L.emu_new(rom,len(rom),0); assert s.e,'the emulator could not start'
        s.vb=(C.c_ubyte*(256*240*4))(); s.ab=(C.c_float*8192)(); s.tb=(C.c_ubyte*(7*40000))(); s.ram=(C.c_ubyte*2048).from_address(Emu.L.emu_ram(s.e))
    def frame(s,p1,p2): return Emu.L.emu_frame(s.e,p1,p2)
    def video(s): Emu.L.emu_video(s.e,s.vb); return bytes(s.vb)
    def audio(s): n=Emu.L.emu_audio(s.e,s.ab,8192); return C.string_at(s.ab,n*4)
    def readers(s):
        """addresses of the instructions that read a controller port, in RAM and ROM"""
        o=set()
        for m,b in ((bytes(s.ram),0),(s.rom[16:16+32768],0x8000)):
            for port in (b'\x16\x40',b'\x17\x40'):
                i=m.find(port)
                while i>0:
                    if m[i-1] in (0xad,0xbd,0xb9,0xae,0xac): o.add(b+i-1)
                    i=m.find(port,i+1)
        return o
    def traced(s,p1,p2,pcs):
        """run a frame; did the program read the controllers in it?"""
        L=Emu.L; L.emu_trace(s.e,40000); r=L.emu_frame(s.e,p1,p2); n=L.emu_trace_get(s.e,s.tb,40000); L.emu_trace(s.e,0)
        t=C.string_at(s.tb,n*7); lo,hi=t[0::7],t[1::7]; hit=False
        for a in pcs:
            x,y=bytes((a&255,)),a>>8; i=lo.find(x)
            while i>=0 and not hit:
                hit=hi[i]==y; i=lo.find(x,i+1)
            if hit: break
        return r,hit
    def free(s): Emu.L.emu_free(s.e); s.e=None
class Game(threading.Thread):
    def __init__(s,run,rom,watch,image):
        super().__init__(daemon=True); s.run_,s.rom,s.image=run,rom,image; s.cv=threading.Condition(); s.keys=collections.deque(); s.held=s.line=0; s.pad=collections.deque(); s.cmd='watch' if watch else 'skip'
        s.seq=0; s.frame=None; s.sound=collections.deque(maxlen=12); s.aseq=0; s.state={}; s.saved=None; s.e=None
    def publish(s,p1,p2,snd=True):
        v=s.e.video(); a=s.e.audio() if snd else b''
        with s.cv:
            s.seq+=1; s.frame=(p1,p2,v)
            if any(a): s.aseq+=1; s.sound.append((s.aseq,a))
            s.cv.notify_all()
    def type(s,t):
        """queue keys: letters (10 a line at most), Enter, Backspace; everything else is ignored"""
        for c in t:
            if len(s.keys)>=2000: return
            if c=='\n': s.keys.append(ENTER); s.line=0
            elif c=='\b': s.keys.append(BACK); s.line=max(0,s.line-1)
            elif c.isascii() and c.isalpha() and s.line<10: s.keys.append(S[c.upper()]); s.line+=1
    def status(s,**k):
        with s.cv: s.state=k; s.cv.notify_all()
    def boot(s,watch):
        if s.e: s.e.free()
        s.keys.clear(); s.e=Emu(s.rom); R=s.run_[:GLITCH] if s.image else s.run_; n=len(R); t=time.perf_counter(); step=1 if watch else 24
        for i,(a,b) in enumerate(R):
            if s.cmd=='skip' and watch: watch=False; step=24; s.cmd=None
            elif s.cmd: return False
            if s.e.frame(a,b): raise RuntimeError(f'The NES crashed at frame {i}.')
            if i%step==0:
                s.publish(a,b,watch)
                if i%(step*4)==0: s.status(phase='mario' if i<GLITCH else 'load',done=i,total=n,watch=watch)
                if watch:
                    t+=1/FPS; d=t-time.perf_counter()
                    if d>0: time.sleep(d)
                    elif d<-.25: t=time.perf_counter()
        if s.image:
            d=open(s.image,'rb').read(); assert len(d)==1792; s.e.ram[:256]=d[:256]; s.e.ram[512:]=d[256:]; Emu.L.emu_set_pc(s.e.e,0x200)
        for _ in range(60):
            if s.e.frame(0,0): raise RuntimeError('The NES crashed.')
        return True
    def run(s):
        while True:
            try:
                w=s.cmd=='watch'; quick=s.cmd=='restart' and s.saved; s.cmd=None
                if quick: assert Emu.L.emu_load(s.e.e,s.saved)==0; s.keys.clear()
                else:
                    if not s.boot(w): continue
                    if s.saved: Emu.L.emu_save_free(s.saved)
                    s.saved=Emu.L.emu_save(s.e.e)
                s.play()
            except Exception as x:
                s.status(phase='error',text=f'{x} Press Restart.'); print(x,flush=True)
                while not s.cmd: time.sleep(.05)
    def play(s):
        pcs=s.e.readers(); gap=False; n=0; s.line=0; t=time.perf_counter(); s.status(phase='ready',queue=0); lastq=0; hold=0; s.held=0; s.pad.clear()
        while not s.cmd:
            if s.pad and hold<=0: s.held=s.pad.popleft(); hold=3   # every change of the arrow keys lasts at least 3 frames
            hold-=1; p1=s.held; p2=0
            if s.keys and not gap: p2=s.keys[0]^255
            if s.keys or gap:                                    # a key stays down until the program has read it in 2 frames, then 2 empty frames that were read
                r,hit=s.e.traced(rev[p1],rev[p2],pcs)
                n+=hit or not pcs
                if n==2:
                    n=0
                    if gap: gap=False
                    elif s.keys: s.keys.popleft(); gap=True
            else: r=s.e.frame(rev[p1],rev[p2])
            if r: raise RuntimeError('The NES crashed.')
            s.publish(rev[p1],rev[p2]); q=len(s.keys)
            if q!=lastq: lastq=q; s.status(phase='ready',queue=q)
            t+=1/FPS; d=t-time.perf_counter()
            if d>0: time.sleep(d)
            elif d<-.25: t=time.perf_counter()
class Web(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def ok(s): return s.headers.get('Host','').split(':')[0] in ('127.0.0.1','localhost') and s.headers.get('Origin','').split('//')[-1].split(':')[0] in ('','127.0.0.1','localhost')
    def send(s,b,t='text/plain',code=200):
        s.send_response(code); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.send_header('Cache-Control','no-store'); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if not s.ok(): return s.send(b'no',code=403)
        if s.path=='/': return s.send(open(H+'page.html','rb').read(),'text/html; charset=utf-8')
        if s.path!='/stream': return s.send(b'',code=404)
        s.send_response(200); s.send_header('Content-Type','application/octet-stream'); s.send_header('Cache-Control','no-store'); s.send_header('Connection','close'); s.end_headers(); s.close_connection=True
        G=s.server.game; seq=-1; aseq=G.aseq; st=old=None
        try:
            while True:
                with G.cv:
                    G.cv.wait_for(lambda: G.seq!=seq or G.state is not st,1); f=G.frame; q=G.seq; new=[a for a in G.sound if a[0]>aseq]; z=G.state
                o=b''
                if z is not st: st=z; j=json.dumps(z).encode(); o+=struct.pack('<BBBBI',3,0,0,0,len(j))+j
                if q!=seq and f:
                    seq=q; same=f[2]==old; old=f[2]; o+=struct.pack('<BBBBI',1,f[0],f[1],0,0 if same else len(old))+(b'' if same else old)
                for n,a in new: aseq=n; o+=struct.pack('<BBBBI',2,0,0,0,len(a))+a
                if o: s.wfile.write(o); s.wfile.flush()
        except OSError: pass
    def do_POST(s):
        d=s.rfile.read(min(int(s.headers.get('Content-Length',0)),4000)).decode('utf8','replace')
        if not s.ok(): return s.send(b'no',code=403)
        G=s.server.game
        if s.path=='/type':
            if G.state.get('phase')!='ready': return s.send(b'not ready',code=409)
            G.type(d)
        elif s.path=='/pad': G.pad.append(int(d)&255)
        elif s.path in ('/restart','/watch','/skip'): G.cmd=s.path[1:]
        else: return s.send(b'',code=404)
        s.send(b'')
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('run',nargs='?',default=H+'run.bin'); p.add_argument('--watch',action='store_true'); p.add_argument('--port',type=int,default=8641); p.add_argument('--no-open',action='store_true'); p.add_argument('--image'); p.add_argument('--pack',nargs=2)
    p.add_argument('--rom',default=os.environ.get('SMB_ROM',os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'))); a=p.parse_args()
    if a.pack:
        r=load_run(a.pack[0]); i=a.pack[0]+'.info'
        if os.path.exists(i): r=r[:int(pickle.load(open(i,'rb'))['loaded'])]                 # leave out letters typed by a script
        open(a.pack[1],'wb').write(bytes(v for f in r for v in f)); print(a.pack[1],len(r),'frames'); return
    for f in (a.rom,a.run):
        if not os.path.exists(f): sys.exit('File not found: '+f)
    g=Game(load_run(a.run),open(a.rom,'rb').read(),a.watch,a.image)
    for port in range(a.port,a.port+20):
        try: w=ThreadingHTTPServer(('127.0.0.1',port),Web); break
        except OSError: continue
    else: sys.exit('no free port')
    w.daemon_threads=True; w.game=g; g.start(); u=f'http://127.0.0.1:{port}/'; print('The cat namer is running at',u,'\nPress Ctrl+C here to stop.',flush=True)
    if not a.no_open: webbrowser.open(u)
    try: w.serve_forever()
    except KeyboardInterrupt: print()
if __name__=='__main__': main()
