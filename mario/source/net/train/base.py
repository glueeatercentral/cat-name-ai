import numpy as np
from collections import Counter
names=open('names.txt').read().split(); perm=np.random.RandomState(0).permutation(len(names)); nv=len(names)//10; va=[names[i] for i in perm[:nv]]; tr=[names[i] for i in perm[nv:]]
def seq(L): 
    for n in L:
        s='...'+n+('.' if len(n)<10 else '')
        for i in range(3,len(s)): yield s[:i],s[i]
def lp(n):
    C=[Counter() for _ in range(n)]; T=[Counter() for _ in range(n)]
    for c,y in seq(tr):
        for k in range(n): a=c[len(c)-k:]; C[k][a+y]+=1; T[k][a]+=1
    best=9
    for lam in (1,2,4,8,16):
        t=0;N=0
        for c,y in seq(va):
            p=1/27
            for k in range(n): a=c[len(c)-k:]; p=(C[k][a+y]+lam*p)/(T[k][a]+lam)
            t-=np.log(p);N+=1
        best=min(best,t/N)
    return best
print({n:round(lp(n),3) for n in (1,2,3,4)},len(tr),len(va))
