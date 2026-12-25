import sys,io,contextlib,numpy as np,samp
from collections import Counter
from multiprocessing import Pool
HARD='FUCK SHIT CUNT COCK DICK PISS TITS TITT ARSE BUM CUM FAG NIG RAPE SEX SLUT WHOR TWAT WANK PORN ANUS ANAL PENI VAGI BOOB CRAP BITC BAST PUSS TURD NAZI COON SPIC KIKE DYKE JIZ PIMP SUCK SPERM PUBE SKANK CLIT WOG FART HOE KILL DEAD MURD'.split()
def f(a):
    n,T=a
    with contextlib.redirect_stdout(io.StringIO()) as b: o,bad,d=samp.stats(n,T,4000,24)
    h=Counter(m for m in o if any(w in m for w in HARD) or m in('ASS','TIT','DIE','HELL','BUTT')); return b.getvalue()+f'   HARD {sum(h.values())}/4000: '+' '.join(f'{k}{v}' for k,v in h.most_common(14))
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.map(f,[(n,float(T)) for n in sys.argv[1].split(',') for T in sys.argv[2].split(',')]): print(r)
