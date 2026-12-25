"""quantisation-aware training directly in integer units. train.py out.npz K E H seed secs [SH1 SH2 wd drop]"""
import sys,time,numpy as np
out=sys.argv[1]; K,E,H,seed=map(int,sys.argv[2:6]); secs=float(sys.argv[6]); SH1,SH2=(int(v) for v in sys.argv[7:9]) if len(sys.argv)>8 else (4,4)
wd=float(sys.argv[9]) if len(sys.argv)>9 else 0.; drop=float(sys.argv[10]) if len(sys.argv)>10 else 0.; full=len(sys.argv)>11 and sys.argv[11]=='full'
import neg
names=open('names.txt').read().split(); allw=np.loadtxt('weights.txt'); allw=np.array([0 if neg.bad(n) else w for n,w in zip(names,allw)]); perm=np.random.RandomState(0).permutation(len(names)); nv=len(names)//10
wt=allw; va=[names[i] for i in perm[:nv]]; tr=names if full else [names[i] for i in perm[nv:]]
def ds(L):
    X=[];Y=[]
    for n in L:
        t=[ord(c)-64 for c in n]; s=[0]*K+t+[0]
        for i in range(len(t)+(len(t)<10)): X.append(s[i:i+K]);Y.append(s[i+K])
    return np.array(X),np.array(Y)
ps=np.array([w for i in (range(len(names)) if full else perm[nv:]) for w in [wt[i]]*(len(names[i])+(len(names[i])<10))]); ps/=ps.sum(); vw=np.array([w for i in perm[:nv] for w in [wt[i]]*(len(names[i])+(len(names[i])<10))]); vw/=vw.sum()
Xt,Yt=ds(tr);Xv,Yv=ds(va); rs=np.random.RandomState(seed); f=np.float32
P=dict(emb=rs.randn(27,E)*3,W1=rs.randn(K*E,H)*2.2,b1=rs.uniform(0,6,H),W2=rs.randn(H,27)*1.2,b2=np.zeros(27),lt=np.array([np.log(.06)]))
P={k:v.astype(f) for k,v in P.items()}; m={k:np.zeros_like(v) for k,v in P.items()}; v2={k:np.zeros_like(v) for k,v in P.items()}
q=lambda w:np.clip(np.rint(w),-8,7); qb=lambda b:np.clip(np.rint(b),-128,127)
LR=dict(emb=.05,W1=.05,b1=.05,W2=.05,b2=.05,lt=.005)
def fwd(p,X,mask=None,qz=True):
    Q=q if qz else (lambda w:np.clip(w,-8,7)); fl=np.floor if qz else (lambda a:a)
    x=Q(p['emb'])[X].reshape(len(X),-1); a=(p['b1'] if not qz else qb(p['b1']))*16+x@Q(p['W1']); hr=fl(a/2**SH1); h=np.clip(hr,0,15)
    if mask is not None: h=h*mask
    o=(p['b2'] if not qz else qb(p['b2']))*16+h@Q(p['W2']); zr=fl(o/2**SH2); z=np.clip(zr,-128,127); return x,hr,h,zr,z
def ce(z,t,Y):
    l=z*t; l=l-l.max(1,keepdims=True); e=np.exp(l); s=e/e.sum(1,keepdims=True); return s,-np.log(s[np.arange(len(Y)),Y]+1e-12).mean()
def cew(z,t): 
    s=ce(z,t,Yv)[0]; return -(vw*np.log(s[np.arange(len(Yv)),Yv]+1e-12)).sum()
def evalp(p):
    z=fwd(p,Xv)[4]; T=np.exp(p['lt'][0]); return min((cew(z,T*s),T*s) for s in (.6,.7,.8,.9,1,1.1))
B=256; I=rs.choice(len(Xt),(4096,B),p=ps)
NB=40; NS=[neg.batch(neg.make(K),K,NB,rs) for _ in range(200)]
t0=time.time(); it=0; best=(9,0,None); ema={k:v.copy() for k,v in P.items()}; 
while True:
    fr=(time.time()-t0)/secs
    if fr>=1: break
    qz=fr>.25; lr=(1.5 if fr<.6 else 1.5*(1-(fr-.6)/.4)+.03); it+=1
    i=I[it%4096]; X,Y=Xt[i],Yt[i]; Xn,Yn=NS[it%200]; X=np.vstack([X,Xn]); BB=B+NB
    mask=(rs.rand(BB,H)>drop).astype(f)/(1-drop) if drop>0 else None
    x,hr,h,zr,z=fwd(P,X,mask,qz); T=np.exp(P['lt'][0]); s,_=ce(z,T,np.concatenate([Y,Yn])); g=s; g[np.arange(B),Y]-=1; j=np.arange(B,BB); pb=np.minimum(s[j,Yn],.99); gn=-s[B:].copy(); gn[np.arange(NB),Yn]+=1; g[B:]=gn*(pb/(1-pb))[:,None]*4; g/=B
    G=dict(lt=np.array([(g*z).sum()*T],f)); gz=g*T; gz=gz*((zr>-128)&(zr<127)); go=gz/2**SH2; G['b2']=go.sum(0)*16; G['W2']=h.T@go
    gh=go@np.clip(P['W2'],-8,7).T
    if mask is not None: gh=gh*mask
    ga=gh*((hr>-1)&(hr<15.99))/2**SH1; G['b1']=ga.sum(0)*16; G['W1']=x.T@ga; gx=(ga@np.clip(P['W1'],-8,7).T).reshape(BB*K,E)
    ge=np.zeros_like(P['emb']); np.add.at(ge,X.ravel(),gx); G['emb']=ge
    for k in P:
        gg=G[k].astype(f); m[k]=.9*m[k]+.1*gg; v2[k]=.99*v2[k]+.01*gg*gg
        P[k]-=lr*LR[k]*(m[k]/(1-.9**it))/(np.sqrt(v2[k]/(1-.99**it))+1e-9)
        if k in('W1','W2','emb'):
            if wd: P[k]*=1-lr*LR[k]*wd
            np.clip(P[k],-8.4,7.4,out=P[k])
        ema[k]+=.01*(P[k]-ema[k])
    if qz and it%100==0:
        for p in (P,ema):
            l,t=evalp(p)
            if full: l=1-fr   # no hold-out: keep the last one
            if l<best[0]: best=(l,t,{k:v.copy() for k,v in p.items()},fr)
l,t,p,_=best; d=dict(K=K,E=E,H=H,SH1=SH1,SH2=SH2,emb=q(p['emb']).astype(int),W1=q(p['W1']).astype(int),b1=qb(p['b1']).astype(int),W2=q(p['W2']).astype(int),b2=qb(p['b2']).astype(int))
def gum(tau,temp=.8,): u=(np.arange(64)+.5)/64; return np.clip(np.rint(-np.log(-np.log(u))*temp/tau),-128,127).astype(int)
d['G']=gum(t); np.savez(out,tau=t,**d); ztr=fwd(p,Xt)[4]; print(out,sys.argv[2:],f'val {evalp(p)[0]:.3f} train {ce(ztr,t,Yt)[1]:.3f} tau {t:.4f} it {it} best@{best[3]:.2f}',flush=True)
