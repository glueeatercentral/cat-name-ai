"""quality.py image.bin|npz-model : honest figures from my own model. Novelty is measured against EVERY name list found in net/train"""
import sys,os,glob,re,random,collections
from mynet import *
H=os.path.dirname(os.path.abspath(__file__))+'/'
im=np.fromfile(sys.argv[1],np.uint8); net=Net(im,symbols(sys.argv[1][:-4]+'.sym'),lst=sys.argv[1][:-4]+'.lst'); N=int(sys.argv[2]) if len(sys.argv)>2 else 3000
tr=set()
for f in glob.glob(H+'../train/*.txt'):
    w=[re.sub('[^A-Z]','',l.upper()) for l in open(f,errors='ignore').read().split()]; w=[x for x in w if x]; print(os.path.basename(f),len(w),'names'); tr|=set(w)
r=random.Random(1); g=[net.gen(r.randrange(1,65536),'')[0] for _ in range(N)]; c=collections.Counter(g)
print(f'{N} names from nothing: not in training list {sum(x not in tr for x in g)/N:.1%}; different names {len(c)/N:.1%} (repeats {1-len(c)/N:.1%}); average length {sum(map(len,g))/N:.2f}; reached 10 letters {sum(len(x)==10 for x in g)/N:.1%}; no vowel {sum(not re.search("[AEIOUY]",x) for x in g)/N:.1%}')
print('most common:',c.most_common(8)); print('40 random:',' '.join(g[:40]))
for p in ('M','S','LU','PRI','WHI'): print(p,'->',' '.join(net.gen(r.randrange(1,65536),p)[0] for _ in range(8)))
