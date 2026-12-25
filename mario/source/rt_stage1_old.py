"""Stage 1: pad input only, from the frame after the trigger to the cat.
Per frame the game runs [P1 P2 00] at $06FC with A=$06 X=$FF Y=$32.  We build a 15-byte loader in zero page with
STA/STX/STY/INC/DEC/ASL/LSR, jump to it, it pushes 43 bytes (stage 2) on the stack from pad 2, RTIs into them, and
stage 2 streams fork C's picture program from both pads.  stage1(emu) -> list of (p1,p2) in emulator bit order."""
import sys,os,random,itertools,pickle
H=os.path.dirname(os.path.abspath(__file__))
rev=lambda v:int(f'{v:08b}'[::-1],2)
OPS={'STA':0x8d,'STX':0x8e,'STY':0x8c,'INC':0xee,'DEC':0xce,'ASL':0x0e,'LSR':0x4e}
def chains():
    """cheapest op chain for every (start value, target value)"""
    f=dict(STA=lambda v:6,STX=lambda v:255,STY=lambda v:0x32,INC=lambda v:(v+1)&255,DEC=lambda v:(v-1)&255,ASL=lambda v:v*2&255,LSR=lambda v:v>>1)
    import heapq; out={}
    for s in range(256):
        d={s:(0,())}; q=[(0,s)]
        while q:
            c,v=heapq.heappop(q)
            if c>d[v][0]: continue
            for n,g in f.items():
                w=g(v); k=c+(1.15 if n=='INC' else 1.0)
                if w not in d or k<d[w][0]-1e-9: d[w]=(k,d[v][1]+(n,)); heapq.heappush(q,(k,w))
        out[s]=d
    return out
CH=chains()
HI20=range(0x20,0x40); LO2=range(2,0x100,8)
TUNE=dict(nop=2,f6=1,lnop=1)   # cycle padding so the $2002 poll does not hit the exact start of vblank
def loader():
    n=TUNE['lnop']
    W=[(0x2c,0xad,0xae,0xac,0xaf)],[LO2],[HI20],[(0x10,)],[(0xfb,)],[(0x20,)],[(0x5c,)],[(0x8e,)],[(0x8c,0x8e)],[(0x4b,)],[(7,15,23,31)],*[[(0xea,)]]*n,[(0x48,)],[(0xd0,)],[(0xf2-n,)],[(0x40,)]
    return [w[0] for w in W]
def best(v0,opts): return min(((CH[v0][t][0],t) for t in opts))
def pads_ok(b,mask): return (b&0x30&mask)==0
def schedule(todo,m1,m2,rnd):
    """todo: {addr:[opnames]} -> list of (opcode,addr), inserting a NOP only when every op would lose a button"""
    todo={a:list(o) for a,o in todo.items() if o}; out=[]
    while todo:
        c=[(len(o),a) for a,o in todo.items() if pads_ok(OPS[o[0]],m1) and pads_ok(a,m2)]
        if not c: out.append((0x0c,0)); m1,m2=0x0c,0; continue
        inc=sum(o.count('INC') for o in todo.values())
        def score(t):
            n,a=t; o=OPS[todo[a][0]]; 
            return n+2*bool(o&0x20)+1.5*bool(a&0x30)+rnd.random()*4
        n,a=max(c,key=score); o=OPS[todo[a].pop(0)]
        if not todo[a]: del todo[a]
        out.append((o,a)); m1,m2=o,a
    return out,m1,m2
def stage2(start,q):
    lo,hi=start&255,start>>8
    code=[0x8c,0x4a,7,0x8c,0x4b,7,0x2c,2,0x20,0x10,0xfb,0x20,0x5c,0x8e,0xc8,0x91,q,0x88,0xad,0xfc,6,0x91,q]+[0xea]*TUNE['nop']+([0xf6,q-1] if TUNE['f6']>0 else [0xe6,q])+([0xf6,q-1] if TUNE['f6']>1 else [0xe6,q])
    code+=[0xd0,(-(len(code)+2))&255]; code+=[0xe6,q+1,0xa5,q+1,0xc9,7]; code+=[0xd0,(-(len(code)+2))&255]; code+=[0x4c,lo,hi]
    assert 0 not in code; return code
def plan(zp,start,m1,m2,tries=3000,seed=1):
    """choose the zero-page places and the op order"""
    L=loader(); c=[]
    for z in range(0x0a,0xe1):
        b=[best(zp[z+i],o) for i,o in enumerate(L)]; c.append((sum(x[0] for x in b),z,[x[1] for x in b]))
    c.sort(); res=None; rnd=random.Random(seed)
    for cost,z,b in c[:4]:
        w=min((best(zp[q],[start&255])[0]+best(zp[q+1],[start>>8])[0],q) for q in range(0x0a,0xee) if q+1<z or q>z+15)
        q=w[1]; todo={z+i:CH[zp[z+i]][t][1] for i,t in enumerate(b)}
        todo[q]=CH[zp[q]][start&255][1]; todo[q+1]=CH[zp[q+1]][start>>8][1]
        for _ in range(tries):
            s,a1,a2=schedule(todo,m1,m2,rnd); 
            if not(pads_ok(0x4c,a1) and pads_ok(z,a2)): s=s+[(0x0c,0)]
            if res is None or len(s)<len(res[0]): res=(s,z,q,b,cost+w[0])
    return res
def stage1(e,log=print):
    s=open(H+'/build/cat_stream.bin','rb').read(); start=0x700-len(s); r=e.ram; out=[]
    def fr(p1,p2): out.append((rev(p1),rev(p2))); e.frame(*out[-1])==0 or 1/0
    ops,z,q,b,cost=plan([int(x) for x in r[:256]],start,int(r[0x74a]),int(r[0x74b]))
    log(f'loader at ${z:02X}, pointer ${q:02X}, {len(ops)} build frames (weight {cost:.1f})')
    for o,a in ops: fr(o,a)
    assert [int(x) for x in r[z:z+len(b)]]==b,('loader wrong',r[z:z+len(b)],b); assert int(r[q])|int(r[q+1])<<8==start
    fr(0x4c,z)                                   # JMP loader
    c=stage2(start,q); sp=0xf9; base=sp-len(c)+1; seq=c[::-1]+[1,base,0]; i=0
    while i<len(seq):
        want=0x100+sp-i; old=int(r[want]); mark=(seq[i]+1)&255
        r[want]  # (read only; progress is checked with the bytes below)
        fr(0,seq[i]); n=pushed(e,sp,seq)
        if n<=i: pass
        i=max(i,n) if n else i+(int(r[want])==seq[i])
    log(f'stage 2: {len(c)} bytes at $01{base:02X}'); a1=len(out)
    k=0
    while k<len(s)//2:
        k=((int(r[q])|int(r[q+1])<<8)-start)//2
        if k<len(s)//2: fr(s[2*k],s[2*k+1])
        assert len(out)<1500
    log(f'total {len(out)} frames: build {len(ops)}, stack {a1-len(ops)-1}, picture stream {len(out)-a1}')
    return out
def pushed(e,sp,seq):
    r=e.ram; n=0
    while n<len(seq) and int(r[0x100+sp-n])==seq[n]: n+=1
    return n
if __name__=='__main__':
    from nes_emu import Emu; from PIL import Image
    TUNE.update(eval(sys.argv[1]) if len(sys.argv)>1 else {}); pre=[tuple(x) for x in pickle.load(open(H+'/build/vr_hits.pkl','rb'))['ctr47_then46']]; e=Emu()
    for a in pre: e.frame(*a)
    o=stage1(e); hold=[(0,0)]*300; full=pre+o+hold
    pickle.dump(full,open(H+'/build/full_run.pkl','wb')); print('full run',len(full),'frames')
    # blind replay from power-on, nothing poked
    e=Emu(headless=False)
    for i,a in enumerate(full): assert e.frame(*a)==0,i
    Image.fromarray(e.video()).resize((768,720),0).save(H+'/build/rt_final.png')
