"""Assemble les données de l'application : data/base.json (fiches, procédures, technique) et data/catalogue.json (catalogue 2000 filtré conduite à droite, 4 portes)."""
import json, os, re
from catalogue import ROWS, IDX, FIGS, refs, rhd, compat, BM, BA
from procedures import L, ETAPES
from lexique import TETE, MOTS, CHAP
from technique import TECH, SURVEILLER, SOURCES
ICI = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(f'{ICI}/../modele/pieces.json')); ids = [p['id'] for p in D['pieces']]
os.makedirs(f'{ICI}/../data', exist_ok=True)
def tete(d): return re.split(r'[,—(]| - |(?<=[A-Z]{3}) ?[-](?= )', d)[0].strip().upper()
def fr(d):
    """Traduction courte d'une désignation du catalogue."""
    if d.startswith('CLAMP, Cylinder Head'): return 'Bride de culasse'
    if d.startswith('BOLT, Cylinder Head'): return 'Vis de culasse'
    if re.match(r'(NUT|WASHER)\b.*\bLock\b', d): return 'Écrou autofreiné' if d[0] == 'N' else 'Rondelle frein'
    h = tete(d); t = TETE.get(h) or TETE.get(h.rstrip('S')) or TETE.get(h.replace(' PACKAGE', '').replace(' KIT', ''))
    if not t: t = next((v for k, v in TETE.items() if h.startswith(k + ' ') or h.endswith(' ' + k)), '')
    reste = d[len(h):].upper(); m = []
    for w in re.findall(r"[A-Z]+", reste):
        v = MOTS.get(w)
        if v and v not in m and v != t: m.append(v)
    return (t[:1].upper() + t[1:] + (' · ' + ', '.join(m[:5]) if m else '')) if t else ''
def nette(d): return re.sub(r'\s*[\]>}]?\s*$', '', d).replace('[]', '').strip(' —') if d.count('[') == d.count(']') else d
def ligne(x):
    e = ''.join(c for c, k in (('D', 'ENC'), ('E', 'ERH'), ('P', 'EPE')) if k in x['e']); t = ('M' if x['t'] & BM else '') + ('A' if x['t'] & BA else '')
    return [x['f'], x['i'], x['pn'], x['q'] if re.fullmatch(r'\d{1,2}', x['q'] or '') else '', x['d'], fr(x['d']), e, t]
CL, KI = [], {}
for x in ROWS:
    if not rhd(x): continue
    l = ligne(x)
    if l[6] and 'D' not in l[6]: continue   # réservé aux moteurs essence
    k = tuple(l[:5])
    if k not in KI: KI[k] = len(CL); CL.append(l)
SPE = {'etriers_ressort_d': ['52006440'], 'etriers_ressort_g': ['52006440'], 'boite_fusibles_hab': ['56007573AE']}
REM = {'etriers_ressort_d': 'Le catalogue ne donne pas de repère : 52006440 est celui du Dana 35 (codes DRJ, DRM).', 'bougies40': 'Champion RC12ECC, écartement 0,89 mm, filetage 14 mm, clé de 16.', 'batterie': 'Pièce de rechange courante : 12 V, borne positive côté aile. Mesurer le bac avant achat.',
       'pneu': '225/75 R15 (215/75 R15 sur certaines finitions). Vérifier l’étiquette de pression sur la porte.', 'barre_accouplement': 'Vendue avec ses embouts dans la figure 019-410 du catalogue. Mesurer le diamètre des embouts avant commande.', 'capteur_vilo40': 'Référence absente de la partie lisible du catalogue. À demander avec le VIN : le connecteur change selon la boîte.',
       'plaque_ar': 'Support seul, sans la plaque. Son logement fait environ 285 × 170 mm dans le modèle : relever le format de la plaque montée avant d’en refaire une.', 'support_pedales': 'Non vendu seul dans le catalogue 2000 : pièce d’occasion ou pédalier complet.', 'reservoir_depression': 'Non trouvé dans le catalogue numérisé. En conduite à droite, il est derrière l’embout gauche du pare-chocs avant.', 'entretoise_boitier': 'Référence non trouvée : pièce propre à la conduite à droite, à chercher d’occasion ou avec le VIN.',
       'relais_prechauffage': 'Référence non trouvée dans le catalogue numérisé : demander avec le VIN.', 'compresseur40_embrayage': 'Vendu avec le compresseur ou séparément selon la date de fabrication (figure 024-410).', 'bloc25': 'Bloc nu non vendu séparément dans le catalogue : moteur VM 425 complet.', 'secours_pneu': '225/75 R15, identique aux quatre autres.'}
prop = {}
for p in L:
    for m in p['pcs']:
        for i in ids:
            if i not in prop and re.fullmatch(m, i): prop[i] = p['id']
F = {}
for p in D['pieces']:
    r, fig = refs(p); s = SPE.get(p['id'])
    if s: r = [x for x in ROWS if x['pn'] in s]; fig = r[0]['f'] if r else fig
    K = []
    for x in r:
        l = ligne(x); k = tuple(l[:5])
        if k not in KI: KI[k] = len(CL); CL.append(l)
        if KI[k] not in K: K.append(KI[k])
    if len(K) > 24: K = K[:24]
    o = dict(r=K, f=fig, p=prop.get(p['id'])); c = re.sub(r'_[dg]$', '', p['id']); n = REM.get(p['id']) or REM.get(c) or REM.get(c + '_d') or (REM['pneu'] if c.startswith('pneu') else None)
    if n: o['n'] = n
    F[p['id']] = o
# ordre du désossage complet : étape par étape, préalables d'abord
I = {p['id']: p for p in L}
def ordre(cfg):
    fait, out = set(), []
    def f(i):
        p = I[i]
        if i in fait or (p['cfg'] and p['cfg'] not in cfg): return
        fait.add(i)
        for q in p['pre']: f(q)
        out.append(i)
    for e in range(len(ETAPES)):
        for p in L:
            if p['e'] == e: f(p['id'])
    return out
def propre(p): return {k: v for k, v in p.items() if v not in (None, [], '')}
base = dict(etapes=ETAPES, proc=[propre(p) for p in L], fiches=F, ordre=ordre({'ETD', 'D35'}), tech=[dict(t=t['t'], l=[x[:3] for x in t['l'] if len(x) < 4 or x[3] not in ('E40', 'P825')]) for t in TECH], surveiller=[s for s in SURVEILLER if s[2] is None or s[2] in ids or not s[2].endswith('40')], sources=SOURCES)
J = lambda o, f: open(f'{ICI}/../data/{f}', 'w').write(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
J(base, 'base.json'); J(dict(figs={f: [v['t'], v['p'], next((c for k, c in sorted(CHAP.items(), key=lambda z: -len(z[0])) if f.startswith(k)), '')] for f, v in FIGS.items()}, rows=CL), 'catalogue.json')
if __name__ == '__main__':
    print(len(CL), 'lignes ;', sum(1 for l in CL if l[5]), 'traduites ;', sum(1 for f in F.values() if f['r']), 'pièces référencées sur', len(F)); print(len(base['ordre']), 'étapes'); print([os.path.getsize(f'{ICI}/../data/{f}') for f in ('base.json', 'catalogue.json')])
