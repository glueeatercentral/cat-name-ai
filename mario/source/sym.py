import os
from PIL import Image,ImageDraw
rom=open(os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'),'rb').read(); c=rom[16+0x9000:][:4096]
im=Image.new('RGB',(2*1010,2*800),(60,0,90)); d=ImageDraw.Draw(im)
for k,(a,b) in enumerate(((0,0),(0,1),(1,0),(1,1))):
    X,Y=k%2*1010,k//2*800; col=[0,1,a,b]; d.text((X+400,Y+2),f'c2={a} c3={b}',fill=(255,255,0))
    for t in range(0x24,256):
        n=t-0x20; x0=X+8+n%20*50; y0=Y+20+n//20*66; d.text((x0,y0+42),'%02X'%t,fill=(255,255,0))
        for y in range(8):
            for x in range(8):
                v=(c[t*16+y]>>(7-x)&1)|(c[t*16+8+y]>>(7-x)&1)*2; d.rectangle([x0+x*5,y0+y*5,x0+x*5+4,y0+y*5+4],fill=(255,255,255) if col[v] else (0,0,0))
im.save('sym.png')
