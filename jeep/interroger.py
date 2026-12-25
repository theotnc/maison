#!/usr/bin/env python3
"""Interroge la base du Cherokee depuis un terminal.
  python3 interroger.py démarreur            recherche par nom, français ou anglais
  python3 interroger.py 56041822AA           recherche par référence d'usine
  python3 interroger.py --id demarreur40     fiche complète d'une pièce
  option --moteur E40|ETD et --pont P825|D35 pour filtrer la configuration"""
import json, os, re, sys, unicodedata, argparse
D = os.path.dirname(os.path.abspath(__file__)); J = lambda p: json.load(open(f'{D}/{p}', encoding='utf-8'))
base, cat, mod, geo = J('data/base.json'), J('data/catalogue.json'), J('modele/pieces.json'), J('modele/geometrie.json')
P = {p['id']: p for p in mod['pieces']}; BB = {p['id']: p['bb'] for p in geo['parts']}; PROC = {p['id']: p for p in base['proc']}; F = {}
for f in mod['fixations']: F.setdefault(f['p'], []).append(f)
norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()).strip()
def ok(c, a): return not c or c in (a.moteur, a.pont) or not (a.moteur or a.pont) or (c in ('E40', 'ETD') and not a.moteur) or (c in ('P825', 'D35') and not a.pont)
def chaine(pid, a, vu, L):
    if pid in vu: return
    vu.add(pid); p = PROC[pid]
    if not ok(p.get('cfg'), a): return
    for q in p.get('pre') or []: chaine(q, a, vu, L)
    L.append(p)
def fiche(i, a):
    p, f, b = P[i], base['fiches'].get(i, {}), BB[i]; pr = PROC.get(f.get('p')); a2 = argparse.Namespace(moteur=a.moteur or (p.get('cfg') if p.get('cfg') in ('E40', 'ETD') else 'E40'), pont=a.pont or (p.get('cfg') if p.get('cfg') in ('P825', 'D35') else 'P825'))
    print(f"\n{p['nom']}  [{i}]\n  {p.get('en', '')}, système {p['asm']}, {p.get('cfg') or 'toutes configurations'}\n  encombrement {b[3]-b[0]} × {b[4]-b[1]} × {b[5]-b[2]} mm (long, large, haut), centre x={(b[0]+b[3])//2} y={(b[1]+b[4])//2} z={(b[2]+b[5])//2}")
    for r in f.get('r') or []: r = cat['rows'][r]; print(f"  réf. {r[2]:12s} ×{r[3]}  {r[4]}  (figure {r[0]}, repère {r[1]}{', moteurs ' + r[6] if r[6] else ''})")
    if f.get('n'): print('  note :', f['n'])
    for x in F.get(i, []): print(f"  fixation : {len(x['pos'])} × {x['n']}, Ø {x['d']} × {x['L']} mm, clé {x.get('s')}, {x.get('t', 'sans couple')} N·m")
    if pr:
        L = []; chaine(pr['id'], a2, set(), L); print(f"  dépose : {pr['t']} (difficulté {pr['niv']}/4), manuel p. {', '.join(map(str, pr['src']))}")
        if L[:-1]: print('  avant :', ', '.join(x['t'] for x in L[:-1]))
        for n, x in enumerate(pr['pas'], 1): print(f'   {n}. {x}')
        for x in pr.get('att') or []: print('   ATTENTION', x)
        if pr.get('astuce'): print('   astuce :', pr['astuce'])
def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('mots', nargs='*'); A.add_argument('--id'); A.add_argument('--moteur', choices=['E40', 'ETD']); A.add_argument('--pont', choices=['P825', 'D35']); a = A.parse_args()
    if a.id: return fiche(a.id, a) if a.id in P else print('Identifiant inconnu.')
    if not a.mots: return A.print_help()
    q = ' '.join(a.mots); m = [re.sub(r'(s|x)$', '', x) if len(x) > 4 else x for x in norm(q).split()]; brut = q.replace(' ', '').lower(); lignes = [i for i, r in enumerate(cat['rows']) if (len(brut) > 3 and brut in r[2].lower()) or all(x in norm(r[4] + ' ' + r[5]) for x in m)]; s = set(lignes) if any(brut in cat['rows'][i][2].lower() for i in lignes) else set()
    H = [i for i, p in P.items() if ok(p.get('cfg'), a) and (all(x in norm(p['nom'] + ' ' + p.get('en', '') + ' ' + i) for x in m) or s & set(base['fiches'].get(i, {}).get('r') or []))]
    for i in H[:3]: fiche(i, a)
    if H[3:]: print('\nAutres pièces du modèle :', ', '.join(f"{P[i]['nom']} [{i}]" for i in H[3:30]))
    if lignes: print('\nCatalogue :')
    for i in lignes[:25]: r = cat['rows'][i]; print(f'  {r[2]:12s} ×{r[3]}  {r[4]}  (figure {r[0]} repère {r[1]})')
    if not H and not lignes: print('Rien trouvé.')
if __name__ == '__main__':
    import signal; signal.signal(signal.SIGPIPE, signal.SIG_DFL) if hasattr(signal, 'SIGPIPE') else None; main()
