"""forbidden continuations: (letters before, forbidden next symbol); '^' = start of name, '.' = end"""
F=[(w[:-1],w[-1]) for w in 'FUCK FUK SHIT CUNT CUN COCK COK DICK DIK PISS PUSS TITT TITS TIT. ARSE ARSS CUM FAG NIG RAPE SEX SLUT WHOR TWAT WANK PORN ANUS ^ANAL PENI PENU VAGI BOOB CRAP BITC BASTA BASTE TURD NAZI COON SPIC. SPICS KIKE DYKE DIKE JIZ PIMP SUCK SPERM PUBE SKAN CLIT WOG FART KILL DEAD MURD ^ASS. ^HOE BUTT. BUTTS BUTTH BUM. BUMS BUMM BUTTE. ^DIE. HELL. SNOT POOP POO. PEE. PEEP ^PIS ^THE HITL KKK HORN SEMEN SATAN SLAG HOMO ^GAY. TITI WHER ^THAT ^THAN COCC NIGA NIGG SNIG BUMA BUMB. BUMBU CUMB FAGG JIZZ RAPER RAPI SCUM ANAL. NUD PIMPE TOAW FUC. PUSS SHIT. BASTO BASTY BASTI BITCO SPICH SPICK'.split()]
def make(K):
    import numpy as np
    s=lambda c:0 if c in'^.' else ord(c)-64
    return [([s(c) for c in a][-K:],a[0]=='^',s(b)) for a,b in F]
def batch(N,K,n,rs):
    import numpy as np
    X=np.zeros((n,K),int); Y=np.zeros(n,int)
    for r in range(n):
        a,st,b=N[rs.randint(len(N))]; f=K-len(a); Y[r]=b; X[r,f:]=a
        if f and not st:
            k=rs.randint(0,f+1); X[r,f-k:f]=rs.randint(1,27,k)
    return X,Y
def bad(m): 
    t='^'+m+'.'; return any(a+b in t for a,b in F)
if __name__=='__main__':
    n=[x for x in open('names.txt').read().split() if bad(x)]; print(n)
