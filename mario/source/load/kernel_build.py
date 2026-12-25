"""Assemble kern.s -> dict(code bytes, start address, symbols); make the six RAM tables from a picture."""
import subprocess,os,re,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'
def assemble(src='kern.s',org=0,**defs):
    o=H+f'kbuild/{os.getpid()}'; os.makedirs(o,exist_ok=True); b=src[:-2]
    open(f'{o}/{b}.cfg','w').write('MEMORY { M: start = $%04X, size = $0200, file = %%O, define = yes; }\nSEGMENTS { KZP: load = M, type = rw; }\n'%org)
    subprocess.run(['ca65','--cpu','6502X',H+src,'-o',f'{o}/{b}.o','-l',f'{o}/{b}.lst',*[x for k,v in defs.items() for x in ('-D',f'{k}={v}')]],check=True)
    subprocess.run(['ld65','-C',f'{o}/{b}.cfg',f'{o}/{b}.o','-o',f'{o}/{b}.bin','--dbgfile','/dev/null','-Ln',f'{o}/{b}.sym'],check=True)
    sym={m[2].lstrip('.'):int(m[1],16) for m in (re.match(r'al (\w+) (\S+)',l) for l in open(f'{o}/{b}.sym')) if m}
    r=dict(code=np.fromfile(f'{o}/{b}.bin',np.uint8),org=org,sym=sym); import shutil; shutil.rmtree(o); return r
def blank_cells(nt,pt):
    """fill the reserved cells: NT1 row 24 (shown after lines of table 0) and row 25 (after lines of table 1), columns 1-20.
    With mixed tables no tile is blank in both, so tiles are chosen for the fewest stray pixels at a table change."""
    nt=nt.copy(); used=set(np.unique(pt)); mix=len(used)>1; c=np.arange(1,21); first=c%4==1
    if 0 in used: nt[1024+24*32+c]=np.where(first,0xfc,0x6b) if mix else 0xfc
    if 1 in used: nt[1024+25*32+c]=np.where(first,0x32,0x3e) if mix else 0x24
    return nt
def used_cells(hi,lo,cols=22):
    """2x32x32 bool: nametable cells the picture shows"""
    u=np.zeros((2,32,32),bool)
    for h,l in zip(np.asarray(hi).astype(int),np.asarray(lo).astype(int)):
        v=(h&0x37)<<8|l; c=(((v>>5)&32)+(v&31)+np.arange(cols))&63; u[c>>5,(v>>5)&31,c&31]=True
    return u
def dim_strays(nt,hi,lo,col,pt):
    """stray pixels at table changes have colour 3 of the palette given by the reserved cells' attributes: choose the darkest where those attributes are free"""
    lum=np.fromfile(H+'nespal.bin',np.uint8).reshape(512,3)[:64].astype(float).sum(1); u=used_cells(hi,lo)[1]; nt=nt.copy(); col=np.asarray(col).astype(int)&63; pt=np.asarray(pt)
    for k in range(4):
        ls=[L for L in range(4,240) if L%4==k and pt[L]!=pt[L-1]]
        if not ls: continue
        q=int(np.argmin([sum(lum[col[L-((L-p)&3),2]] for L in ls) for p in range(4)]))
        for pair in (2*k,2*k+3):
            if pair<16 and not u[24:26,2*pair:2*pair+2].any():
                a=1024+0x3c0+48+(pair>>1); sh=(pair&1)*2; nt[a]=int(nt[a])&~(3<<sh)&255|q<<sh
    return nt
def check(hi,lo,pt):
    """list of broken data rules"""
    u=used_cells(hi,lo)[1]; pt=np.asarray(pt); r=[]
    for t,row in ((0,24),(1,25)):
        if (pt==t).any() and u[row,1:21].any(): r.append(f'picture uses reserved cells NT1 row {row} columns {(np.where(u[row,1:21])[0]+1).tolist()}')
    v=((np.asarray(hi).astype(int)&0x37)<<8)|np.asarray(lo).astype(int); c1=((((v>>5)&32)|(v&31))-1)&63
    b=np.where((pt==1)&(c1>31)&((v>>5&31)>=24)&((v>>12)==3))[0]
    if len(b): r.append(f'coloured bar at x=1..19 on lines {b.tolist()} (pt=1, NT1, row>=24, fine Y 3)')
    return r
def tables(hi,lo,col,on,pt):
    """-> 6x256 bytes for $0200-$07FF (offsets 0-14 of every page are free)"""
    hi,lo,on,pt=[np.asarray(a).astype(int).copy() for a in (hi,lo,on,pt)]; col=np.asarray(col).astype(int)&0x3f; pt&=1
    v=((hi&0x37)<<8)|lo; cx=((v>>5)&32)|(v&31); cx=(cx-1)&63                      # start column - 1
    v=(v&~0x41f)|((cx&32)<<5)|(cx&31)
    v=np.append(v,v[-1]); p=np.append(pt,pt[0]); L=np.arange(241); old=np.roll(p,1); c=np.vstack([col,col[:1]]); e=np.append(on&0xe1,0)
    t=np.zeros((6,256),np.uint8)
    t[0,15:]=0x80|((L%3!=0)*0x40)|(v>>8)|(p<<3); t[1,15:]=v&255
    for i in range(3): t[2+i,15:]=c[:,i]
    t[5,15:]=e|8|(old<<4)|((L&3)<<1); return t
