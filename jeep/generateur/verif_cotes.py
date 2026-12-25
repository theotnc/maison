"""Compare le modèle exporté aux cotes publiées. Usage : python3 verif_cotes.py [chemin/geometrie.json]"""
import json, re, sys, os
D = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(sys.argv[1] if len(sys.argv) > 1 else D + '/../modele/geometrie.json')); BB = {p['id']: p['bb'] for p in G['parts']}
def U(rx):
    q = [b for i, b in BB.items() if re.fullmatch(rx, i)]; assert q, rx
    return [min(b[k] for b in q) for k in range(3)] + [max(b[k] for b in q) for k in range(3, 6)]
c = lambda i, a: (BB[i][a] + BB[i][a + 3]) / 2
ext = U('.*(?<!antenne)'); corps = U(r'porte_a[vr]_[dg]|aile_av_[dg]|custode_[dg]|elargisseur_.*')
pc = U('embout_pc_.*|pc_.*|bouclier.*|barre_pc.*'); toit = U('pavillon')
L = [('Empattement', 2576, c('disque_d', 0) * -1 + c('tambour_d', 0)), ('Voie (plan médian des jantes)', 1473, c('jante_avd', 1) - c('jante_avg', 1)), ('Longueur hors tout, entre pare-chocs', 4255, pc[3] - pc[0]), ('Largeur de caisse', 1760, corps[4] - corps[1]), ('Hauteur au pavillon', 1626, toit[5]),
     ('Diamètre de pneu 225/75 R15', 718, BB['pneu_avd'][3] - BB['pneu_avd'][0]), ('Diamètre de jante au rebord', 419, BB['jante_avd'][3] - BB['jante_avd'][0]), ('Disque avant', 279, BB['disque_d'][3] - BB['disque_d'][0]), ('Alésage 4.0', 98.4, BB['piston40_1'][4] - BB['piston40_1'][1]), ('Alésage 2.5 TD', 92, BB['piston25_1'][4] - BB['piston25_1'][1])]
for n, a, b in L: print(f'{n:42s} publié {a:7.1f}  modèle {b:7.1f}  écart {b - a:+6.1f} mm')
