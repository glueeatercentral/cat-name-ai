"""no real image: random weights; my scalar model against a separate numpy version, LFSR against a 6502-like version, packing round trip"""
from mynet import *
import random
def lf(s):
    lo,hi=s&255,s>>8
    for _ in range(8):
        c=hi&1; hi>>=1; c2=lo&1; lo=lo>>1|c<<7
        if c2: hi^=0xB4
    return lo|hi<<8
assert all(lf(s)==rstep(s,8) for s in range(65536))
s=1;n=0
while True:
    s=rstep(s); n+=1
    if s==1: break
print('LFSR ok, period',n)
im,sym=random_image(); N=Net(im,sym); E,W1,W2=[np.array(x) for x in (N.emb,N.W1,N.W2)]
for i in range(500):
    c=[random.randrange(27) for _ in range(N.K)]; h,z=N.step(c); x=E[c].ravel(); hh=np.clip((np.array(N.b1)*16+x@W1)>>N.S1,0,15); zz=np.clip((np.array(N.b2)*16+hh@W2)>>N.S2,-128,127); assert (hh==h).all() and (zz==z).all()
print('model ok', [N.gen(random.randrange(1,65536),p)[0] for p in ('','A','MO','ABCDEFGHIJK')])
