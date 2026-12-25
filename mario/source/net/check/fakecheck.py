"""runs check.py's logic on a fake NES made from mynet (bug=True plants one wrong weight: the checker must complain)"""
import sys,types; from mynet import *; import check as K, random; from syms import *
im,sym=random_image(seed=3); sym=dict(sym,seed=0x10)
class E:
    def __init__(s): s.ram=np.zeros(2048,np.uint8)
    def save(s): return 0
    def load(s,x): pass
class Fake:
    def __init__(s,net,adv): s.n=net; s.e=E(); s.r=[' '*32]*30; s.y=2; s.x=1; s.put('NAME> '); s.w=''; s.last=0; s.sd=0x1234; s.adv=adv; s.q=[]; s.prompt='NAME>'
    def seed(s): return s.sd
    def nl(s): s.y=(s.y+1)%30; s.x=1; s.r[s.y]=' '*32
    def put(s,t):
        for c in t: s.r[s.y]=s.r[s.y][:s.x]+c+s.r[s.y][s.x+1:]; s.x+=1
        if s.x>30: s.nl()
    def fr(s,p2=0,p1=0):
        if s.q:
            c=s.q.pop(0); s.nl() if c=='\n' else s.put(c); return
        s.sd=rstep(s.sd,8)
        if p2 and p2!=s.last:
            c=p2^255
            if c==ENTER:
                w,s.sd=s.n.gen(rstep(s.sd,s.adv),K.effective(s.w)); s.q=['\n',*w,'\n','NAME> ']; s.w=''
            elif c!=BACK: s.w+=R[c]; s.put(R[c])
        s.last=p2
    def idle(s,n): [s.fr() for _ in range(n)]
    def type(s,t): 
        for c in enc(t): s.fr(c^255); s.fr()
    def screen(s): return [x.rstrip() for x in s.r]
def go(bug):
    good=Net(im,sym); bad=Net(im,sym)
    if bug: bad.W2[3]=[-v for v in bad.W2[3]]
    t=Fake(bad,0); log=K.Log(t); n=ok=0
    for p in ['','A','MO','LU','','Q']*12:
        L,s,f=K.enter(t,log,p); x=[K.predict(good,s,a,p,False,1)[0]==K.words(L) for a in range(0,17)]; n+=1; ok+=any(x)
    return ok,n
print('fake NES, correct:',go(0),' with one wrong weight row:',go(1))
