import numpy as np,ref,neg,pick
from collections import Counter
import base
N=ref.Net(); names=set(open('names.txt').read().split()); r=0x5EED; o=[]
for _ in range(12000): m,r=N.gen(r); o.append(m)
print('new',np.mean([m not in names for m in o]),'distinct new',len(set(o)-names),'len',np.mean([len(m) for m in o]),'>=10',np.mean([len(m)==10 for m in o]))
c=Counter(m for m in o if any(w in m for w in pick.HARD) or neg.bad(m)); print('flag',sum(c.values()),c.most_common(60)); print('most common',Counter(o).most_common(12))
r=0xACE1; s=[]
for _ in range(40): m,r=N.gen(r); s.append(m)
print('40:',' '.join(s))
for p in ('MEPHI','MONTI','M','MI','PUR','TO','CAT','TOBY','Q','X','WHISK','MARIO','Z'):
    s=[]
    for _ in range(8): m,r=N.gen(r,p); s.append(m)
    print(p,':',' '.join(s))
