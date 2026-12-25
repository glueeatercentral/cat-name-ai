"""Play an input list from power-on on the accurate emulator (nothing poked) and record an MP4.
usage: rec.py inputs.pkl [more.pkl ...] -o out.mp4 [--start F] [--end F] [--hex F] [--cap A:B:TEXT ...] [--hold SEC] [--run N]
Pickles hold a list of (p1,p2) or plain p1 ints, bit order A=1..RIGHT=128; several are joined.
--end is exclusive. --run plays N extra frames with no buttons; --hold freezes the last picture, silent.
Frames are shown one per 1/60 s (NES is 60.0988 fps), and the sound is slowed by the same 0.16%, so nothing drifts."""
import argparse,pickle,subprocess,tempfile,os,numpy as np
import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../../duo/C')
from nes_emu import Emu,ROM
NES=39375000/655171; W,GH,PH,CH=1098,960,132,52   # 240*4*8/7: true pixel shape, 8 columns trimmed each side
chr_=open(ROM,'rb').read()[16+0x8000+0x1000:]
EX={"'":'0818100000000000',',':'0000000000181830','.':'0000000000181800','?':'3c66060c18001800',':':'0018180018180000','/':'02060c183060c000','(':'0c18303030180c00',')':'30180c0c0c183000','+':'0018187e18180000','-':'0000007e00000000','!':'1818181818001800','=':'00007e007e000000'}
def glyph(c):
    c=c.upper(); i='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'.find(c)
    if i>=0: b=[chr_[i*16+k]|chr_[i*16+8+k] for k in range(8)]
    elif c==' ': b=[0]*8
    elif c in EX: b=bytes.fromhex(EX[c])
    else: raise SystemExit(f'caption character not available: {c!r}')
    return np.array([[v>>(7-k)&1 for k in range(8)] for v in b],bool)
def text(im,s,x,y,col,z):
    m=np.concatenate([glyph(c) for c in s],1).repeat(z,0).repeat(z,1); im[y:y+m.shape[0],x:x+m.shape[1]][m]=col
def rect(im,x,y,w,h,c): im[y:y+h,x:x+w]=c
YEL,OFF,RED,DRED=(255,206,58),(66,66,72),(255,62,48),(104,24,28)
rev=lambda v:int(f'{v:08b}'[::-1],2)
def pad(im,x,name,v,hx):
    w=W//2-18; rect(im,x,8,w,PH-16,(172,172,168)); rect(im,x+8,38,w-16,PH-54,(24,24,28))
    text(im,name,x+12,12,(24,24,28),3)
    if hx: text(im,'%02X'%rev(v),x+w-60,12,(150,16,24),3)
    on=lambda b:YEL if v&b else OFF; X,Y,s=x+50,49,19
    rect(im,X+s,Y+s,s,s,OFF); rect(im,X+s,Y,s,s,on(16)); rect(im,X+s,Y+2*s,s,s,on(32)); rect(im,X,Y+s,s,s,on(64)); rect(im,X+2*s,Y+s,s,s,on(128))
    rect(im,x+178,72,52,13,on(4)); rect(im,x+246,72,52,13,on(8))
    for k,(c,b) in enumerate((('B',2),('A',1))):
        q=x+370+k*76; rect(im,q,48,58,58,RED if v&b else DRED); text(im,c,q+13,61,(255,255,255),4)
e=8+np.arange(W)*240/W; I0=e.astype(int); I1=np.minimum((8+(np.arange(W)+1)*240/W-1e-9).astype(int),247)
F=np.where(I1>I0,(I1-e)*W/240,1.)[None,:,None].astype(np.float32); BL=np.nonzero(I1>I0)[0]
def game(v):
    o=v[:,I0].copy(); f=F[:,BL]; o[:,BL]=(v[:,I0[BL]]*f+v[:,I1[BL]]*(1-f)+.5).astype(np.uint8); return o.repeat(4,0)
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('pkl',nargs='+'); p.add_argument('-o',required=True)
    for n,d,t in(('start',0,int),('end',None,int),('hex',None,int),('hold',0,float),('run',0,int),('crf',16,int)): p.add_argument('--'+n,default=d,type=t)
    p.add_argument('--cap',action='append',default=[]); a=p.parse_args()
    inp=[x if isinstance(x,(tuple,list)) else (x,0) for f in a.pkl for x in pickle.load(open(f,'rb'))]
    inp=[(int(x[0]),int(x[1])) for x in inp][:a.end]+[(0,0)]*a.run
    caps=[(int(s),int(t),x) for s,t,x in(c.split(':',2) for c in a.cap)]
    for _,_,x in caps:
        if len(x)*24>W: raise SystemExit(f'caption too long ({len(x)}>{W//24}): {x}')
    H=GH+PH+(CH if caps else 0); emu=Emu(headless=False); aud=[]; n=0; td=tempfile.mkdtemp(); vt=td+'/v.mp4'
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-threads','8','-preset','veryfast','-crf',str(a.crf),'-profile:v','high','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120',vt],stdin=subprocess.PIPE)
    tot=0; jam=None
    for i,(b1,b2) in enumerate(inp):
        r=emu.frame(b1,b2); s=emu.audio(); tot+=len(s)
        if r and jam is None: jam=i; print('CPU halted at frame',i)
        if i<a.start: continue
        im=np.zeros((H,W,3),np.uint8); im[:GH]=game(emu.video()); y=GH
        if caps:
            for s0,s1,t in caps:
                if s0<=i<s1: text(im,t,(W-len(t)*24)//2,GH+14,(255,255,255),3)
            y+=CH
        hx=a.hex is not None and i>=a.hex; bar=im[y:]; bar[:]=(40,40,44); pad(bar,9,'1P',b1,hx); pad(bar,W//2+9,'2P',b2,hx)
        ff.stdin.write(im.tobytes()); aud.append(s); n+=1
    for _ in range(round(a.hold*60)): ff.stdin.write(im.tobytes()); n+=1
    ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg failed')
    raw=np.concatenate(aud); rate=tot/len(inp)*60   # samples per 1/60 s frame => same length as the picture
    x=raw-raw.mean(); pk=float(abs(x).max()); f=min(300,len(x)); x[:f]*=np.linspace(0,1,f); x[-f:]*=np.linspace(1,0,f)
    if pk>0: x*=.7/pk
    x=np.concatenate([x,np.zeros(max(0,round(n/60*rate)-len(x)),np.float32)])
    out=np.interp(np.arange(n*800)*rate/48000,np.arange(len(x)),x).astype('<f4'); out.tofile(td+'/a.f32')
    subprocess.run(['ffmpeg','-v','error','-y','-i',vt,'-f','f32le','-ar','48000','-ac','1','-i',td+'/a.f32','-c:v','copy','-c:a','aac','-b:a','160k','-ac','2','-movflags','+faststart',a.o],check=True)
    for q in('v.mp4','a.f32'): os.remove(td+'/'+q)
    os.rmdir(td)
    print(f'{a.o}: {n} frames, {n/60:.2f}s, {os.path.getsize(a.o)/1e6:.1f} MB; emulator audio {rate*NES/60:.0f} Hz, raw peak {pk:.3f} (normalised to 0.7); left ROM: {emu.ram_pc()>=0}')
if __name__=='__main__': main()
