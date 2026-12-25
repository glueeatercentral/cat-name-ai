"""my model against net/train/ref.py: random contexts and whole names. usage: refcheck.py image.bin"""
import sys,os,random; from mynet import *
H=os.path.dirname(os.path.abspath(__file__))+'/'; T=os.path.abspath(H+'../train'); net=Net(np.fromfile(sys.argv[1],np.uint8),symbols(sys.argv[1][:-4]+'.sym'),lst=sys.argv[1][:-4]+'.lst')
sys.path.insert(0,T); os.chdir(T); import ref
r=random.Random(2); b=0
for i in range(2000):
    c=[r.randrange(27) for _ in range(net.K)]; h,z=net.step(c); q=ref.step(c); hh,zz=[[int(v) for v in x] for x in q[:2]]
    if hh!=h or zz!=z: b+=1; b==1 and print('first step difference',c,'\n mine',h,z,'\n ref ',hh,zz)
print('step differences:',b,'/ 2000'); g=0
for i in range(1000):
    s=r.randrange(1,65536); p=r.choice(['','','A','MO','WHI','FLUFFY','OLIVERXYZ','ABCDEFGHIJ']); m=net.gen(s,p,True); q=ref.gen(s,p); q=(q[0],int(q[1]))
    if q!=m: g+=1; g<4 and print('gen difference seed',s,repr(p),'mine',m,'ref',q)
print('gen differences:',g,'/ 1000'); sys.exit(bool(b or g))
