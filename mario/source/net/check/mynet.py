"""independent integer model, written only from NET.md. Weights come from the bytes of the built image + its symbol file."""
import re,numpy as np
def symbols(p):
    d={}
    for l in open(p):
        m=re.match(r'al\s+([0-9A-Fa-f]+)\s+\.?(\S+)',l)
        if m: d[m[2]]=int(m[1],16)
    return d
def CONST(f=None):
    import os
    if f and os.path.exists(f):
        d={}
        for l in open(f,errors='ignore'):
            m=re.search(r'\s(K|E|H|SH1|SH2)\s*=\s*(\d+)\s*$',l)
            if m: d.setdefault(m[1],int(m[2]))
        if len(d)==5: return d
    return {m[1]:int(m[2]) for m in re.finditer(r'(?m)^(K|E|H|SH1|SH2)\s*=\s*(\d+)',open(os.path.dirname(os.path.abspath(__file__))+'/../train/weights.inc').read())}
def nib(b,n):   # n signed 4-bit values, low nibble first
    o=[]
    for i in range(n): v=(int(b[i>>1])>>(4*(i&1)))&15; o.append(v-16 if v>7 else v)
    return o
s8=lambda v:int(v)-256 if v>127 else int(v)
def rstep(s,n=1):
    for _ in range(n): c=s&1; s>>=1; s^=0xB400 if c else 0
    return s
class Net:
    def __init__(s,image,sym,dims=None,lst=None):
        """image: 1792 bytes = $0000-$00FF then $0200-$07FF"""
        g=lambda a,n:[int(x) for x in image[(a if a<256 else a-256):][:n]]
        k=dict(sym); C={n:k[n] for n in ('K','E','H','SH1','SH2') if n in k and 'SH1' in k} or CONST(lst)
        K,E,H,s.S1,s.S2=dims or [C[x] for x in ('K','E','H','SH1','SH2')]; s.K,s.E,s.H=K,E,H; X=K*E
        L=lambda n:k[{'emb':'emb','w1':'W1','b1':'b1','w2':'W2','b2':'b2','g':'G'}[n]]
        if 'SH1' not in k: assert (L('w1')-L('emb'),L('b1')-L('w1'),L('w2')-L('b1'),L('b2')-L('w2'),L('g')-L('b2'))==(27*((E+1)//2),X*((H+1)//2),H,H*14,27),'weights in the image do not fit the sizes in weights.inc'
        eb=(E+1)//2; hb=(H+1)//2; q=g(L('emb'),27*eb); s.emb=[nib(q[i*eb:],E) for i in range(27)]
        q=g(L('w1'),X*hb); s.W1=[nib(q[i*hb:],H) for i in range(X)]; s.b1=[s8(v) for v in g(L('b1'),H)]
        q=g(L('w2'),H*14); s.W2=[nib(q[i*14:],27) for i in range(H)]; s.b2=[s8(v) for v in g(L('b2'),27)]
        gl=min([v for v in k.values() if v>L('g')] or [L('g')+64])-L('g'); s.packedG=gl==32
        s.G=[(v>>(4*i))&15 for v in g(L('g'),32) for i in (0,1)] if s.packedG else [s8(v) for v in g(L('g'),64)]; s.k=k; s.maxacc=0
    def step(s,ctx):
        x=[v for c in ctx for v in s.emb[c]]; acc=[]
        for j in range(s.H): acc.append(s.b1[j]*16+sum(x[i]*s.W1[i][j] for i in range(len(x))))
        h=[min(15,max(0,a>>s.S1)) for a in acc]; ao=[s.b2[o]*16+sum(h[j]*s.W2[j][o] for j in range(s.H)) for o in range(27)]
        z=[min(127,max(-128,a>>s.S2)) for a in ao]; s.maxacc=max(s.maxacc,*map(abs,acc),*map(abs,ao)); return h,z
    def gen(s,seed,prefix='',skipdraw=False,log=None):
        """skipdraw: a random byte is also used up for the forbidden end symbol"""
        w=[ord(c)-64 for c in prefix.upper()]
        while len(w)<10:
            h,z=s.step(([0]*s.K+w)[-s.K:]); best=None
            for o in range(27):
                if o==0 and len(w)<3:
                    if skipdraw: seed=rstep(seed,8)
                    continue
                seed=rstep(seed,8); v=z[o]+s.G[seed&63]
                if best is None or v>best[0]: best=(v,o)
            if log is not None: log.append((list(w),h,z,best[1]))
            if best[1]==0: break
            w.append(best[1])
        return ''.join(chr(64+c) for c in w),seed
def random_image(K=4,E=8,H=16,seed=0):
    """fake image with random weights, for testing without the real build"""
    r=np.random.default_rng(seed); im=r.integers(0,256,1792).astype(np.uint8); a=0x200; sym={'K':K,'E':E,'H':H,'SH1':5,'SH2':5}
    for n,l in (('emb',27*(E+1>>1)),('W1',K*E*(H+1>>1)),('b1',H),('W2',H*14),('b2',27),('G',64)): sym[n]=a; a+=l
    assert a<=0x800,hex(a); im[sym['G']-256:][:64]=[int(np.clip(-6*np.log(-np.log((i+.5)/64)),-128,127))&255 for i in range(64)]; return im,sym
