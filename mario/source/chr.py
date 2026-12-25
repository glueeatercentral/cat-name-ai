import os
from PIL import Image,ImageDraw
rom=open(os.path.expanduser('~/Downloads/Super Mario Bros. (World).nes'),'rb').read()
for nm,off in (('bg',0x1000),('spr',0)):
    c=rom[16+0x8000+off:][:4096]; Z=5; W=16*(8*Z+10)+30; im=Image.new('RGB',(W,16*(8*Z+10)+20),(40,0,60)); d=ImageDraw.Draw(im)
    pal=[(0,0,0),(255,255,255),(120,190,255),(230,120,40)]
    for t in range(256):
        x0=30+t%16*(8*Z+10); y0=18+t//16*(8*Z+10)
        for y in range(8):
            for x in range(8):
                v=(c[t*16+y]>>(7-x)&1)|(c[t*16+8+y]>>(7-x)&1)*2; d.rectangle([x0+x*Z,y0+y*Z,x0+x*Z+Z-1,y0+y*Z+Z-1],fill=pal[v])
    for i in range(16): d.text((30+i*(8*Z+10)+14,3),'%X'%i,fill=(255,255,0)); d.text((4,18+i*(8*Z+10)+14),'%X0'%i,fill=(255,255,0))
    im.save(nm+'.png')
