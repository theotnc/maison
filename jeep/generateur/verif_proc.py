import json,re
from procedures import L,ETAPES
d=json.load(open('../modele/pieces.json')); ids=[p['id'] for p in d['pieces']]; own={}; I={p['id']:i for i,p in enumerate(L)}
for i,p in enumerate(L):
    n=0
    for m in p['pcs']:
        k=[x for x in ids if re.fullmatch(m,x) and x not in own]
        if not k: print('motif vide',p['id'],m)
        for x in k: own[x]=p['id']; n+=1
    for q in p['pre']:
        if q not in I: print('préalable inconnu',p['id'],q)
print('orphelines',[x for x in ids if x not in own]); print(len(L),'procédures')
def cyc(a,st):
    if a in st: print('cycle',st+[a]); return
    for b in L[I[a]]['pre']:
        if b in I: cyc(b,st+[a])
for a in I: cyc(a,[])
for p in L:
    for q in p['pre']:
        if L[I[q]]['e']>p['e']: print('étape après',p['id'],p['e'],'<-',q,L[I[q]]['e'])
