"""real.py [npz] : trainer's network on the 6502 (stub UI) against net/train/ref.py"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../..',H+'../train']
import ref,ref0,t0,numpy as np
f=sys.argv[1] if len(sys.argv)>1 else H+'../train/weights.npz'
R=ref.Net(f); n=ref0.Net(R.emb,R.W1,R.b1,R.W2,R.b2,R.G,R.SH1,R.SH2,R.K)
class W:
    def __getattr__(s,k): return getattr(n,k)
    def gen(s,seed,pre):
        w,r=R.gen(seed,''.join(chr(64+c) for c in pre)); return [ord(c)-64 for c in w],r
print(R.K,R.E,R.H,'data bytes',ref0.size(n),t0.test(W(),int(sys.argv[2]) if len(sys.argv)>2 else 20))
# does the 8-bit clamp of z ever act?  all contexts
S=np.array(np.meshgrid(*[range(27)]*3,indexing='ij')).reshape(3,-1).T; m=0; lo=0
for c0 in range(27):
    x=np.concatenate([np.repeat(R.emb[c0][None],len(S),0)]+[R.emb[S[:,i]] for i in range(3)],1); a=R.b1*16+x@R.W1; h=np.clip(a>>R.SH1,0,15); o=R.b2*16+h@R.W2; m=max(m,abs(a).max(),abs(o).max()); z=o>>R.SH2; lo=max(lo,(z).max(),(-1-z).max())
print('all 27^4 contexts: largest accumulator',m,'| largest |z|',lo,'(clamp never acts)' if lo<=127 else 'CLAMP ACTS: net.s has none!')
