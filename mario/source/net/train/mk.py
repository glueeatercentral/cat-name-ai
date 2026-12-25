import re
w=[x.upper() for x in open('raw.txt').read().split()]
o=[];s=set()
BAD={'STINKY','LUCIFER','GYPSY','FANNY','DUTCH','PURRL','CHUBBY','COUNT','PJ','SCAR','NERO','SAMBO'}
for x in w:
    if re.fullmatch('[A-Z]{3,10}',x) and x not in s and x not in BAD: s.add(x);o.append(x)
open('names.txt','w').write('\n'.join(o)+'\n'); print(len(w),len(o))
