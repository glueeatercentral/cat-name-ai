"""build.py CORE.s OUT.bin [SYS.s] : sys + core -> 1792-byte load image ($0000-$00FF, $0200-$07FF), OUT.sym, OUT.lst (core), OUT.syslst.
Segments: .segment "ZP" : zeropage (sys has $00-$0F, core follows at $10) and .segment "CODE" (from $0200).
Linker symbols for the core: .import __CODE_RUN__, __CODE_SIZE__ (first free byte = RUN+SIZE)"""
import sys,os,subprocess,re,tempfile,shutil,numpy as np
R=os.path.dirname(os.path.abspath(__file__))+'/'
CFG='''MEMORY { Z: start=$0, size=$100, type=rw, file=%O, fill=yes; M: start=$200, size=$600, type=rw, file=%O, fill=yes; }
SEGMENTS { ZP: load=Z, type=rw, define=yes; CODE: load=M, type=rw, define=yes; }
'''
def build(core,out,sysf=R+'sys/sys.s',log=print,defs={},inc=()):
    t=tempfile.mkdtemp(); D=[x for k,v in defs.items() for x in('-D',f'{k}={v}')]
    try:
        open(t+'/c.cfg','w').write(CFG); b=os.path.splitext(os.path.abspath(out))[0]
        for s,o,l in((sysf,'s',b+'.syslst'),(core,'c',b+'.lst')):
            I=[x for p in(*inc,R,os.path.dirname(os.path.abspath(s)),R+'net/train') for x in('-I',p)]
            subprocess.run(['ca65','--cpu','6502X','-g',*I,*D,s,'-o',f'{t}/{o}.o','-l',l],check=True)
        subprocess.run(['ld65','-C',t+'/c.cfg',t+'/s.o',t+'/c.o','-o',t+'/o.bin','-Ln',b+'.sym'],check=True)
        d=np.fromfile(t+'/o.bin',np.uint8); assert len(d)==1792; d.tofile(out)
    finally: shutil.rmtree(t)
    y={m[2].lstrip('.'):int(m[1],16) for m in(re.match(r'al (\w+) (\S+)',l) for l in open(b+'.sym')) if m}
    n=y['__CODE_SIZE__']; log(f"{out}: ZP {y['__ZP_SIZE__']}/256, CODE {n}/1536 (sys {y['sys_end']-0x200}), free {1536-n}"); return d,y
if __name__=='__main__': build(*[a for a in sys.argv[1:] if '=' not in a],defs=dict(a.split('=') for a in sys.argv[1:] if '=' in a))
