"""live2.py [npz]: real UI: types prefixes through pad 2, compares every name on screen with ref.py, saves pictures p_*.png"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../..',H+'../train',H+'../../../duo/C']
D=H; os.environ['SMB_ROM']=os.path.abspath(D+'../../../smb.nes'); from term import *; import nes_emu,make,numpy as np,re; H=D
nx=lambda a:(a>>1)^(0xB400 if a&1 else 0)
def run(w,prefixes=('','MI','','PUR','B','SIR','FLUF','T'),pics=True,names=3,**k):
    b,s,R=make.make(w,**k); t=Term(b,headless=False); r=t.e.ram; sd=lambda:int(r[s['seed']])|int(r[s['seed']+1])<<8; ok=n=0
    t.png(H+'p_start.png')
    for j,p in enumerate(prefixes):
        t.type(p,gap=2,hold=2); t.idle(5); hist=[sd()]; t.fr(1); t.fr(1); f=2; hist.append(sd())
        while f<1500:                                    # back at the prompt = the seed makes single steps again
            t.fr(); f+=1; hist.append(sd())
            if pics and f==60 and j<4: t.png(H+f'p_{j}.png')
            if f>24 and len(set(hist[-4:]))>=3 and all(c in (a,nx(a)) for a,c in zip(hist[-4:],hist[-3:])): break
        rows=[x.strip() for x in t.screen() if x.strip()]; S=hist[0]; good=False
        for _ in range(6):
            q=S; want=[]
            for _ in range(names): a,q=R.gen(q,p); want.append(a)
            rr=rows+rows; good=any(rr[i:i+names]==want for i in range(len(rows)))
            if good: break
            S=nx(S)
        ok+=good; n+=1; print('OK ' if good else 'BAD',repr(p),'->',want if good else rows[-8:],f,'frames',round(f/sum(len(x)-len(p)+1 for x in want),1) if good else ''); t.idle(20)
    t.png(H+'p_end.png'); print(ok,'of',n,'prompts identical to ref.py'); return ok==n
if __name__=='__main__': sys.exit(0 if run(sys.argv[1] if len(sys.argv)>1 else H+'../train/weights.npz') else 1)
