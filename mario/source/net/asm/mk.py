"""mk.py sys.s weightsdir out  -> out.bin/.sym/.lst"""
import subprocess,sys,os,re,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'
def build(syss,winc,out,defs=()):
    o=f'{H}o{os.getpid()}'; os.makedirs(o,exist_ok=True)
    open(o+'/c.cfg','w').write('MEMORY { Z: start=$0000,size=$0100,type=rw,file="%s/z",fill=yes; C: start=$0200,size=$0600,type=rw,file="%s/c",fill=yes; }\nSEGMENTS { ZP: load=Z,type=rw; CODE: load=C,type=rw; }\n'%(o,o))
    D=[x for d in defs for x in ('-D',d)]
    for s,n in ((syss,'sys'),(H+'net.s','net')): subprocess.run(['ca65','--cpu','6502X','-I',os.path.dirname(winc),'-I',H+'../..',s,'-o',f'{o}/{n}.o','-l',f'{o}/{n}.lst',*(D if n=='net' else ())],check=True)
    subprocess.run(['ld65','-C',o+'/c.cfg',o+'/sys.o',o+'/net.o','-m',o+'/map','-Ln',o+'/sym'],check=True)
    b=np.concatenate([np.fromfile(o+'/z',np.uint8),np.fromfile(o+'/c',np.uint8)]); assert len(b)==1792
    m=open(o+'/map').read(); use={k:int(v,16) for k,v in re.findall(r'^(ZP|CODE)\s+\w+\s+\w+\s+(\w+)',m,re.M)}
    sym={x[2].lstrip('.'):int(x[1],16) for x in (re.match(r'al (\w+) (\S+)',l) for l in open(o+'/sym')) if x}
    if out:
        b.tofile(out+'.tmp'); os.replace(out+'.tmp',out+'.bin'); os.replace(o+'/sym',out+'.sym'); os.replace(o+'/net.lst',out+'.lst')
    import shutil; shutil.rmtree(o); return b,sym,use
if __name__=='__main__':
    b,s,u=build(*sys.argv[1:4]); print(u,'free ZP',256-u['ZP'],'free CODE',1536-u['CODE'])
