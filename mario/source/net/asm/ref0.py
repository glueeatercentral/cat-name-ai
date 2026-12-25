"""independent integer model of NET.md (ASM agent's own copy)"""
import numpy as np
class Net:
    def __init__(s,emb,W1,b1,W2,b2,G,SH1,SH2,K): s.__dict__.update(emb=emb.astype(int),W1=W1.astype(int),b1=b1.astype(int),W2=W2.astype(int),b2=b2.astype(int),G=G.astype(int),SH1=SH1,SH2=SH2,K=K)
    def step(s,ctx):
        x=s.emb[ctx].ravel(); s.h=h=np.clip((s.b1*16+x@s.W1)>>s.SH1,0,15); z=(s.b2*16+h@s.W2)>>s.SH2; return h,z
    def rnd(s):
        for _ in range(8):
            c=s.seed&1; s.seed>>=1
            if c: s.seed^=0xB400
        return s.seed&255
    def gen(s,seed,prefix):
        s.seed=seed; ctx=[0]*s.K; o=[]
        for c in prefix: ctx=ctx[1:]+[c]; o.append(c)
        while len(o)<10:
            h,z=s.step(ctx); best=None
            for k in range(27):
                v=int(z[k])+int(s.G[s.rnd()&63])
                if k==0 and len(o)<3: continue
                if best is None or v>best[0]: best=(v,k)
            if best[1]==0: break
            o.append(best[1]); ctx=ctx[1:]+[best[1]]
        return o,s.seed
def pack(r):
    r=[int(v)&15 for v in r]; r+=[0]*(len(r)&1); return [r[i]|r[i+1]<<4 for i in range(0,len(r),2)]
def inc(n,f):
    assert np.ptp(n.G)<=15
    B=lambda l:'\n'.join('  .byte '+','.join('$%02X'%(int(v)&255) for v in l[i:i+16]) for i in range(0,len(l),16))
    E=n.emb.shape[1]; H=n.W1.shape[1]
    open(f,'w').write(f'K={n.K}\nE={E}\nH={H}\nSH1={n.SH1}\nSH2={n.SH2}\nemb:\n{B(sum(map(pack,n.emb),[]))}\nW1:\n{B(sum(map(pack,n.W1),[]))}\nb1:\n{B(n.b1)}\nW2:\n{B(sum(map(pack,n.W2),[]))}\nb2:\n{B(n.b2)}\nG:\n{B(pack(n.G-n.G.min()))}\n')
def rand(K=4,E=8,H=28,seed=0,SH1=5,SH2=5):
    r=np.random.default_rng(seed); g=np.round(-np.log(-np.log((np.arange(64)+.5)/64))*2.2)
    return Net(r.integers(-8,8,(27,E)),r.integers(-8,8,(K*E,H)),r.integers(-128,128,H),r.integers(-8,8,(H,27)),r.integers(-128,128,27),g,SH1,SH2,K)
def size(n):
    p=lambda M:M.shape[0]*((M.shape[1]+1)//2); return p(n.emb)+p(n.W1)+p(n.W2)+len(n.b1)+len(n.b2)+32
