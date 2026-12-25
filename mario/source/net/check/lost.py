"""how many one-frame key presses the terminal misses (keys typed without Enter, erased again)"""
import sys; sys.path[:0]=['.','net/check']; from term import *
t=Term(sys.argv[1]); a=0
for hold,gap in ((1,1),(2,1),(1,2),(2,2)):
    lost=n=0
    for k in range(40):
        for c in 'ABCDEFGH'[:8]:
            t.type(c,gap=gap,hold=hold); n+=1
        t.idle(3); s=[x for x in t.screen() if x.strip()][-1].rstrip(' ~'); w=re.findall('[A-H]*$',s)[0] if (re:=__import__('re')) else ''; lost+=8-len(w)
        for _ in range(12): t.type('\b',gap=3,hold=3)
    print(f'hold {hold} gap {gap}: {lost} of {n} letters lost')
