import sys,numpy as np,ref
names=set(open('names.txt').read().split())
RUDE='FUCK SHIT CUNT COCK DICK PISS TITS TITT ARSE ASS BUM CUM FAG NIG RAPE SEX SLUT WHOR TWAT WANK PORN ANUS ANAL PENI VAGI BOOB BUTT CRAP DAMN HELL BITC BAST PUSS POO PEE TURD KKK NAZI HITL COON SPIC CHIN KIKE GOOK DYKE HOMO JIZ SEM ORG KILL DEAD DIE MURD HOE PIMP SUCK SPERM PUBE TARD GOY JAP PAKI LSD METH COKE WEED NUT FANN SKANK CLIT CRACK DAGO WOG WOP DILD FART TIT'.split()
def G(tau,temp,cap=63.5): 
    u=np.minimum((np.arange(64)+.5)/64,cap/64); return np.clip(np.rint(-np.log(-np.log(u))*temp/tau),-128,127).astype(int)
def stats(f,temp,n=3000,show=30,seed=0x1234,cap=63.5):
    d=dict(np.load(f)); tau=float(d.pop('tau')); d['G']=G(tau,temp,cap); N=ref.Net(d); r=seed; o=[]
    for _ in range(n): m,r=N.gen(r); o.append(m)
    new=[m for m in o if m not in names]; L=np.mean([len(m) for m in o]); bad=[m for m in o if any(w in m for w in RUDE)]
    print(f'{f} T={temp} new {len(new)/n:.2f} distinct {len(set(o))/n:.2f} len {L:.1f} len10+ {np.mean([len(m)>=10 for m in o]):.3f} rude-ish {len(bad)}'); print('  ',' '.join(o[:show])); return o,bad,d
if __name__=='__main__':
    for f in sys.argv[1].split(','):
        for t in map(float,sys.argv[2].split(',')): stats(f,t)
