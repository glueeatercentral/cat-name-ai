import sys,os,re; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../..']
import ref0,mk,subprocess
def budget(syss=H+'../../sys/sys.s'):
    """exact bytes left for emb+W1+b1+W2+b2+G when ZP is filled up with code/data"""
    n=ref0.rand(4,8,4); os.makedirs(H+'rt2',exist_ok=True); ref0.inc(n,H+'rt2/weights.inc')
    b,s,u=mk.build(syss,H+'rt2/weights.inc',None); w=s['shade']-s['emb']; core=u['CODE']-((s['core_init'] if 0 else s['emb'])-512)-w
    return dict(ZP_used=u['ZP'],sys=(s['core_init'] if 0 else s['emb'])-512,core_code=core,weights_max_code_only=1536-((s['core_init'] if 0 else s['emb'])-512)-core,weights_max_with_zp=1792-u['ZP']-((s['core_init'] if 0 else s['emb'])-512)-core)
if __name__=='__main__': print(budget())
