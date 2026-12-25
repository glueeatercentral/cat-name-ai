import os,numpy as np
from PIL import Image,ImageDraw,ImageFilter
rom=open(os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'),'rb').read(); c=np.frombuffer(rom[16+0x9000:][:4096],np.uint8).reshape(256,2,8)
b=np.unpackbits(c[:,0,:,None],axis=2); g=b.astype(float)   # colour 1 and 3 lit, 2 dark
G={'=':'........|.xxxxxx.|.xxxxxx.|........|.xxxxxx.|.xxxxxx.|........|........','<':'....xx..|...xx...|..xx....|.xx.....|..xx....|...xx...|....xx..|........','>':'..xx....|...xx...|....xx..|.....xx.|....xx..|...xx...|..xx....|........',
'{':'...xxx..|..xx....|..xx....|.xx.....|..xx....|..xx....|...xxx..|........','}':'..xxx...|....xx..|....xx..|.....xx.|....xx..|....xx..|..xxx...|........','"':'.xx.xx..|.xx.xx..|.xx.xx..|........|........|........|........|........',
'?':'..xxxx..|.xx..xx.|.....xx.|....xx..|...xx...|........|...xx...|........',':':'........|...xx...|...xx...|........|........|...xx...|...xx...|........',',':'........|........|........|........|........|...xx...|...xx...|..xx....','+':'........|...xx...|...xx...|.xxxxxx.|.xxxxxx.|...xx...|...xx...|........','[':'..xxxx..|..xx....|..xx....|..xx....|..xx....|..xx....|..xxxx..|........',']':'..xxxx..|....xx..|....xx..|....xx..|....xx..|....xx..|..xxxx..|........','&':'..xx....|.xx.xx..|..xx....|.xxx.xx.|xx.xxx..|xx..xx..|.xxx.xx.|........','#':'.xx.xx..|.xx.xx..|xxxxxxx.|.xx.xx..|xxxxxxx.|.xx.xx..|.xx.xx..|........'}
def bl(a):
    p=np.pad(a,1); return sum(p[1+y:9+y,1+x:9+x]*w for y in(-1,0,1) for x in(-1,0,1) for w in [(2-abs(y))*(2-abs(x))/16])
B=np.array([bl(x) for x in g]).reshape(256,-1); B0=B-B.mean(1,keepdims=True)
im=Image.new('RGB',(1300,14*66),(60,0,90)); d=ImageDraw.Draw(im)
def put(a,x,y): im.paste(Image.fromarray((a*255).astype(np.uint8)).resize((48,48),0),(x,y))
for r,(k,s) in enumerate(G.items()):
    t=np.array([[ch=='x' for ch in l] for l in s.split('|')],float); q=bl(t).ravel(); q=q-q.mean(); sc=(B0@q)/(np.linalg.norm(B0,axis=1)*np.linalg.norm(q)+1e-6)-.004*((B-bl(t).ravel())**2).sum(1)
    put(t,4,r*66+2)
    for i,j in enumerate(np.argsort(-sc)[:18]): put(g[j],70+i*66,r*66+2); d.text((70+i*66,r*66+51),'%02X'%j,fill=(255,255,0))
im.save('sym2.png')
