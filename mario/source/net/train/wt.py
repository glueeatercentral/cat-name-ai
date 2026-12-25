"""weights per name: cat-like lines count more"""
L=[l.split() for l in open('raw.txt')]; W={}
hi={'garfield','rocky','blue','honey','cheddar','pasta','apple','pumpkin','fluffy','tabby','mittsy','pumpernickel','luna','milo','scout','abby','baby','gizmo'}; lo={'winston','beethoven','elvis','apollo','sasha','pierre','agatha','hemingway','harry'}
for l in L:
    k=l[0]; w=3 if k in hi else .6 if k in lo else 1
    for x in l: W.setdefault(x.upper(),w)
names=open('names.txt').read().split(); out=[W[n] for n in names]
cat=set('BUTTONS BUBBLES CUDDLES FLUFFY GIGGLES KIBBLES KISSES KITTEN MITTENS MOUSER NIBBLES PAWS PURDY SNICKERS SNUGGLES SOCKS SPARKLES TINKER TIGER TOOTSIE TWINKLE WHISKERS WIGGLES WINKY ZIGGY PIPPIN POPPET POPCORN'.split())
open('weights.txt','w').write('\n'.join(str(3 if n in cat else w) for n,w in zip(names,out)))
from collections import Counter; print(Counter(out))
import re
hum={'winston','beethoven','elvis','sasha','pierre','agatha','hemingway','harry','alice'}
al={'addie','andy','barney','bailey','beatrice','abby','casey','cassie','ellie','gabby','hailey','iggy','jackie','lacey','mabel','rags','sabine','val','wallace','yang','zach','earnest','fabio','quackers','paddington','oakley','nacho','daffodil','taffy','ulysses','baby','xander'}
catty=re.compile('(Y|IE|OO|LE|LES|ERS|ENS|INS|INGS|KIN|KINS|PS|O|FF|KS|ES|IT|EY|A)$')
soft=re.compile('(FF|ZZ|PP|TT|BB|MM|NN|DD|GG|OO|PUR|WHI|MEO|PAW|CLAW|SNU|FLU|MIT|MOU|TIG|KIT|NIB|PIP|TWI|WIG|WAF|MUF|CUP|COO|BIS|NOOD|PEA|BUT|MIS|SMO|SOC|BOO)')
r=[]
for n,w in zip(names,out):
    w=5 if n in cat else 3 if w==3 else .15 if w<1 else .8
    if catty.search(n): w*=1.4
    else: w*=.5
    if soft.search(n): w*=2
    r.append(w)
open('weights.txt','w').write('\n'.join('%.2f'%w for w in r))
