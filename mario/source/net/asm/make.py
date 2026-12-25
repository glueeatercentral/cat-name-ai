"""make.py [weights.npz] : packs weights (G as nibbles) + net.s + sys/sys.s -> net.bin/.sym/.lst"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../..',H+'../train']
import ref,ref0,mk,re,numpy as np
def net(f):
    R=ref.Net(f); return R,ref0.Net(R.emb,R.W1,R.b1,R.W2,R.b2,R.G,R.SH1,R.SH2,R.K)
def make(f=H+'../train/weights.npz',out=H+'net',syss=None,defs=()):
    syss=syss or H+'../../sys/sys.s'; R,n=net(f); os.makedirs(H+'w',exist_ok=True); ref0.inc(n,H+'w/weights.inc')
    b,s,u=mk.build(syss,H+'w/weights.inc',out,defs); print(f'{out}.bin: H={R.H}, data {ref0.size(n)}, ZP {u["ZP"]}/256, CODE {u["CODE"]}/1536, free {1536-u["CODE"]}'); return b,s,R
if __name__=='__main__': make(*sys.argv[1:2])
