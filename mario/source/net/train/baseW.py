import numpy as np,neg
from collections import Counter
names=open('names.txt').read().split(); w=np.loadtxt('weights.txt'); w=np.array([0 if neg.bad(n) else v for n,v in zip(names,w)]); perm=np.random.RandomState(0).permutation(len(names)); nv=len(names)//10; va=perm[:nv]; tr=perm[nv:]; w=w/w[tr].mean()
def seq(L):
    for i in L:
        n=names[i]; s='....'+n+('.' if len(n)<10 else '')
        for k in range(4,len(s)): yield s[:k],s[k],w[i]
def lp(n):
    C=[Counter() for _ in range(n)]; T=[Counter() for _ in range(n)]
    for c,y,v in seq(tr):
        for k in range(n): a=c[len(c)-k:]; C[k][a+y]+=v; T[k][a]+=v
    best=9
    for lam in (.5,1,2,4,8,16):
        t=0;N=0
        for c,y,v in seq(va):
            p=1/27
            for k in range(n): a=c[len(c)-k:]; p=(C[k][a+y]+lam*p)/(T[k][a]+lam)
            t-=v*np.log(p);N+=v
        best=min(best,t/N)
    return round(best,3)
print('weighted n-gram held-out',{n:lp(n) for n in (1,2,3,4,5)})
