"""check.py [image.bin] [-j4] [-n N]: NES names against mynet.py; also ref.py. Exit code 0 = all equal."""
import sys,os,argparse,time,random,re,glob
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/'; R=H+'../../'; sys.path[:0]=[H,R]
import numpy as np
from mynet import *
from syms import enc
clean=lambda l:re.sub(r'[~ ]+$','',l).strip()
class Log:
    """lines of the ring-buffer screen in the order they were written"""
    def __init__(s,t): s.t=t; s.snap=t.screen(); s.cur=max([i for i,x in enumerate(s.snap) if x.strip(' ~')] or [1]); s.lines=[s.snap[s.cur]]
    def scan(s):
        n=s.t.screen()
        if n==s.snap: return False
        if n[s.cur]!=s.snap[s.cur]: s.lines[-1]=n[s.cur]
        f=max([x for x in ((i-s.cur)%30 for i in range(30) if n[i]!=s.snap[i] and n[i].strip(' ~')) if x<=22],default=0)
        s.lines+=[n[(s.cur+k)%30] for k in range(1,f+1)]; s.cur=(s.cur+f)%30; s.snap=n; return True
def seedaddr(k):
    lo=next((k[q] for q in ('seed','rnd','rng','seedlo','seed_lo','lfsr') if q in k),None); return lo
def enter(t,log,typed,maxf=900):
    """types, presses Enter; -> output lines, seed before Enter, frames until the prompt is back"""
    for i in range(0,len(typed),16): t.type(typed[i:i+16],gap=2,hold=2); log.scan()
    t.idle(random.randint(1,9)); log.scan(); m=len(log.lines); sd=[t.seed()]; w=enc(effective(typed)); t.lineok=[int(v) for v in t.e.ram[256:256+len(w)]]==w; t.fr(1); sd.append(t.seed()); t.fr(1); q=0
    for f in range(maxf):
        q=0 if log.scan() else q+1
        if len(log.lines)>m and q>=6 and clean(log.lines[-1])==t.prompt: return [clean(x) for x in log.lines[m:-1]],sd,f-q
        t.fr()
    return ['<HANG>']+[clean(x) for x in log.lines[m:]],sd,maxf
_t=None
def term(image,sym):
    global _t
    if _t is None:
        from term import Term
        _t=Term(image); k={a.lower():b for a,b in sym.items()}; a=seedaddr(k); _t.sa=a; _t.seed=lambda:int(_t.e.ram[a])|int(_t.e.ram[a+1])<<8
        _t.base=_t.e.save(); _t.prompt=clean(Log(_t).lines[-1])
    return _t
def work(a):
    image,sym,sd,items=a; random.seed(sd); t=term(image,sym); t.e.load(t.base); t.idle(random.randint(1,200)); log=Log(t); o=[]
    for typed in items:
        try: L,s,f=enter(t,log,typed); o.append((typed,L,s,f,t.e.ram[:256].copy(),t.e.ram[256:].copy(),t.lineok))
        except AssertionError as e: o.append((typed,['<'+str(e)+'>'],[1,1],0,None,None,False)); break
    return o
def effective(t):
    o=''
    for c in t: o=o[:-1] if c=='\b' else o+c
    return o
def predict(net,s,n,pre,sk,cnt):
    s=rstep(s,n); r=[]
    for _ in range(cnt): w,s=net.gen(s,pre,sk); r.append(w)
    return r,s
words=lambda L:[w for l in L for w in re.findall('[A-Z]+',l)]
def main():
    p=argparse.ArgumentParser(); p.add_argument('image',nargs='?',default=R+'net/asm/net.bin'); p.add_argument('-j',type=int,default=4); p.add_argument('-n',type=int,default=360); p.add_argument('-v',action='store_true'); a=p.parse_args(); T0=time.time()
    b=a.image[:-4]; sf=next(x for x in (b+'.sym',b+'.lbl') if os.path.exists(x)); sym=symbols(sf); im=np.fromfile(a.image,np.uint8); net=Net(im,sym,lst=b+'.lst'); print('K E H SH1 SH2 =',net.K,net.E,net.H,net.S1,net.S2)
    rnd=random.Random(5); pre=['','','','A','M','S','MO','LU','PRI','WHIS','K','B','ZZ','Q','X','FLUFFY','MITTENS','CHAIRMAN','OLIVERXYZ','ABCDEFGHI','MARIO','CAT','MEPHI','MONTI']
    edge=['ABCDEFGHIJ','ABCDEFGHIJKL','MO\bI','MOO\b\b\bLU','\b\bB','A\b','123','M1','A B','-','SIR MEOW','"HI"','ABCDEFGHIJKLMNOPQRSTUVWXYZ'*2]
    J=[(a.image,sym,i,[rnd.choice(pre) for _ in range(12)]) for i in range(a.n//12)]+[(a.image,sym,900+i,['','MO']+edge[i::4]+['']) for i in range(4)]
    with Pool(min(a.j,4)) as P: rs=P.map(work,J,1)
    al=[x for r in rs for x in r]; plain=[x for x in al if re.fullmatch('[A-Z\b]*',x[0]) and len(effective(x[0]))<=10]; odd=[x for x in al if not any(x is y for y in plain)]
    cnt=max(1,min(8,int(np.median([len(words(x[1])) for x in plain])))); print('names per Enter:',cnt,' median frames per Enter:',np.median([x[3] for x in al]))
    # find seed offset (bit steps between the last frame before Enter and the start) and variant
    best=(-1,)
    for sk in (False,True):
        for n in (0,8,1,2,3,4,5,6,7,16,24):
            q=sum(any(predict(net,sd,n,effective(x[0]),sk,1)[0]==words(x[1])[:1] for sd in x[2]) for x in plain[:40]); best=max(best,(q,-n,sk))
    q,n,sk=best; n=-n; print(f'seed offset {n} bit steps, forbidden end uses up a random byte: {sk}; {q}/{min(40,len(plain))} of the first names equal')
    bad=[]; good=0; hs=[0,0]
    for x in plain:
        pr=[predict(net,sd,n,effective(x[0]),sk,cnt)[0] for sd in x[2]]; ok=words(x[1]) in pr; good+=ok
        if not ok: bad.append((x,pr))
        elif x[4] is not None and ('h' not in sym or True):
            lg=[]; s=rstep(x[2][pr.index(words(x[1]))],n)
            for _ in range(cnt): w,s=net.gen(s,effective(x[0]),sk,lg)
            nn=max(net.H,27); nn+=nn&1; ad=0x140+2*nn+16-256     # inp in net.s = hidden layer after the last step
            if lg: hs[1]+=1; hs[0]+=[int(v) for v in x[5][ad:ad+net.H]]==lg[-1][1]
    print(f'NES = my model: {good}/{len(plain)} Enters ({cnt*good} names); last hidden layer in RAM equal: {hs[0]}/{hs[1]}; largest accumulator {net.maxacc} (limit 32767); typed text in LINE before Enter: {sum(x[6] for x in plain)}/{len(plain)}')
    for w in ('MEPHI','MONTI'): print(w,'->',[l for x in al if x[0]==w for l in x[1] if l][:15])
    print('unusual input:'); [print('  ',repr(x[0]),'->',x[1],f'{x[3]} frames') for x in odd]
    hang=[x for x in al if any('<' in l and '>' in l for l in x[1])]; txt=''
    for x,pr in bad[:20]: txt+=f'typed {x[0]!r} seed ${x[2][0]:04X}/${x[2][1]:04X}: NES {x[1]}  expected {pr}\n'
    if hang: txt+='HANG/CRASH: '+repr([(x[0],x[1]) for x in hang[:10]])+'\n'
    print(txt or 'no failures'); print(f'{time.time()-T0:.0f} s')
    if txt: open(R+'net/asm/FAILS.txt','w').write(time.strftime('%H:%M:%S ')+a.image+'\n'+txt)
    sys.exit(bool(bad or hang))
if __name__=='__main__': main()
