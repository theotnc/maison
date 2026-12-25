"""Références du catalogue de pièces Jeep Cherokee XJ 2000 : filtrage (conduite à droite, 4 portes, moteur, boîte) et rattachement aux pièces modélisées."""
import json, os, re
from collections import defaultdict
ICI = os.path.dirname(os.path.abspath(__file__)); BRUT = json.load(open(f'{ICI}/../donnees/catalogue_brut.json')); FIGS = BRUT['figs']
ALIAS = {'EN0': 'ENC', 'ENO': 'ENC', 'ER0': 'ERH', 'ERO': 'ERH', 'EP0': 'EPE', 'EPO': 'EPE'}
def tok(s): return {ALIAS.get(w, w) for w in re.findall(r'[A-Z0-9]+', s)}
def net(r):
    """Ligne nettoyée ou None si ce n'est pas une vraie référence (notes, lignes mal lues)."""
    pn = r['pn'].strip('-+ ').replace(' ', '')
    if not re.fullmatch(r'[0-9A-Z]{7,11}', pn) or len(re.findall(r'\d', pn)) < 2: return None
    L = tok(r['line']) & set('JUTB'); B = set(re.findall(r'7[24]', r['body'])); e = tok(r['eng']) & {'ENC', 'ERH', 'EPE'}; t = tok(r['tr'])
    if r['eng'].strip().endswith(','): e |= {'ERH', 'EPE'} | ({'ENC'} if 'ENC' in e else set())      # cellule coupée à la lecture : moteurs suivants
    h = (r.get('h') or '').strip(); d = re.sub(r'\s+', ' ', (h + ' — ' if h else '') + r['d']).strip(' >—')
    mots = d.split(' '); n = len(mots)                                                                # « Left Left Left » → « Left »
    d = ' '.join(w for i, w in enumerate(mots) if not (i and w == mots[i - 1]))
    mots = d.split(' '); n = len(mots); k = next((k for k in range(2, n // 2 + 1) if all(mots[i].strip(',') == mots[i % k].strip(',') for i in range(k, n))), 0)  # désignation répétée
    if k: d = ' '.join(mots[:k])
    if pn in ('52004010', '52006440'): d = 'U BOLT, Rear Spring To Axle — ' + d.split('— ')[-1]                 # repère absent de la planche
    return dict(f=r['fig'], i=r['item'].strip('-+ '), pn=pn, q=r['q'], L=L, B=B, e=e, t=t, trim=r['trim'].strip(), d=d)
ROWS = []
for r in BRUT['rows']:
    x = net(r)
    if not x: continue
    if not x['i'] and ROWS and ROWS[-1]['f'] == x['f']:                                               # ligne de continuation : même repère, même désignation
        a = ROWS[-1]; x['i'], x['d'] = ('', x['d']) if x['d'].startswith('U BOLT') else (a['i'], a['d'].split(' — ')[0] + ' — ' + x['d'])
    ROWS.append(x)
IDX = defaultdict(list)
for x in ROWS: IDX[(x['f'], x['i'])].append(x)
BM = {'DBB', 'DDD', 'DDQ', 'DD0'}; BA = {'DGS', 'DG0'}
def rhd(x): return (not x['L'] or bool(x['L'] & set('UB'))) and (not x['B'] or '74' in x['B'])
def compat(x, cfg, force=False):
    if not force and not rhd(x): return False
    if cfg == 'E40': return (not x['e'] or 'ERH' in x['e']) and (not x['t'] or bool(x['t'] & BA))
    if cfg == 'ETD': return (not x['e'] or 'ENC' in x['e']) and (not x['t'] or bool(x['t'] & BM))
    return (not x['e'] or bool(x['e'] & {'ERH', 'ENC'}))
# pièce modélisée -> « figure:repère » ; « ! » = ligne imprimée pour la conduite à gauche seulement mais pièce commune ; suffixe _d/_g prioritaire
T = '''
elargisseur_av SXJ-420:3,5 | elargisseur_ar SXJ-940:1 | charniere_av_sup DXJ-110:3 | charniere_av_inf DXJ-110:3 | charniere_ar_sup DXJ-210:3 | charniere_ar_inf DXJ-210:3 | joint_porte_av DXJ-610:1 | joint_porte_ar DXJ-620:1
vitre_porte_av DXJ-120:7 | coulisse_av DXJ-610:3 | coulisse_ar DXJ-620:4 | poignee_ext_av DXJ-130:6 | vitre_porte_ar DXJ-220:1,10 | vitre_fixe_ar - | barillet_av 23D-120:2 | trappe_carburant SXJ-920:1,4,3 | gouttiere EXJ-215:6 | pare_brise SXJ-710:6,7
montant_a_d SXJ-820:1,20 | montant_a_g SXJ-820:2,20 | auvent SXJ-620:11,10 | phare 008-1140:9,17,10,20 | clignotant_av 008-1140:1,13 | repetiteur 008-1140:6 | feu_lateral 008-1140:4 | monogramme_4x4 EXJ-310:3 | monogramme_hayon EXJ-110:1 | plaque_av 013-210:22 | lunette SXJ-710:2,1 | jonc_plaque 008-1155:10,9,14 | plaque_ar - | feu_ar 008-1155:1 | feu_stop3 008-1155:5
embout_pc_ar 013-310:8 | support_pc_ar 013-310:6 | support_pc_av 013-210:6,10 | baguette_aile EXJ-215:1 | baguette_porte_av EXJ-215:2 | baguette_porte_ar EXJ-215:5 | rail_toit SXJ-1610:1,8 | barre_toit SXJ-1610:4,3,5 | essuie_conducteur 23D-222:2,1 | essuie_passager 23D-222:2,1 | essuie_ar 23D-320:2,1
antenne 08A-330:4,1,3 | monogramme_droit EXJ-310:3 | monogramme_gauche EXJ-310:3 | longeron SXJ-410:3 | plancher_av SXJ-210:1 | plancher_ar SXJ-210:2 | tablier SXJ-620:8 | caisson_auvent SXJ-620:7,3 | doublure_aile SXJ-410:6,4 | traverse_sup SXJ-410:1 | traverse_inf SXJ-410:2 | support_optique SXJ-410:10
bas_caisse_d SXJ-210:3;SXJ-820:11 | bas_caisse_g SXJ-210:4;SXJ-820:12 | cote_caisse_d SXJ-820:9 | cote_caisse_g SXJ-820:10 | montant_b SXJ-820:5,6 | gache_porte_av SXJ-820:24 | gache_porte_ar SXJ-930:5 | passage_roue_ar SXJ-930:19,1 | custode_int SXJ-930:13,22 | jupe_ar SXJ-210:13 | encadrement_hayon SXJ-930:14;SXJ-210:14 | joint_hayon SXJ-1310:30 | caisson_feu SXJ-930:7
arceau_1 SXJ-1110:4 | arceau SXJ-1110:2 | arceau_5 SXJ-1110:3 | traverse_siege_1_d SXJ-210:5 | traverse_siege_1_g SXJ-210:6 | traverse_siege_2 SXJ-210:28 | chape_ressort 017-110:8 | custode_d SXJ-930:2,20
bac_boite_gants 08A-122:19 | accoudoir 08A-420:9,10,11 | colliers25 007-145:15,23;007-147:6 | genouillere 08A-122:5,4 | cendrier 08A-420:13 | airbag_passager 08A-122:9,16,10 | coquilles_colonne 019-250:7,15 | siege_av_assise IXJ-510:6 | siege_av_dossier IXJ-510:5 | siege_av_glissieres IXJ-810:7 | banquette_assise IXJ-610:20,11 | banquette_dossier IXJ-610:1,5 | ceinture_av IXJ-720:1,6,4 | ceinture_ar IXJ-730:1,2,3
garniture_porte_av IXJ-420:1,8 | garniture_porte_ar IXJ-420:2,8 | poignee_int_av DXJ-130:10 | poignee_int_ar DXJ-230:6,7 | film_porte_av DXJ-610:10,7 | film_porte_ar DXJ-620:5 | leve_vitre_av DXJ-120:9,3 | leve_vitre_ar DXJ-220:2 | serrure_porte_av DXJ-130:1 | serrure_porte_ar DXJ-230:4 | triangle_retro 08A-320:1;IXJ-420:6
ciel_toit IXJ-110:2,1 | console_pavillon 08A-450:10,4,1 | pare_soleil IXJ-120:1,2 | retro_interieur SXJ-710:3,5 | poignee_maintien IXJ-1010:4 | garniture_montant_b_d IXJ-220:5,1 | garniture_montant_b_g IXJ-220:6,2 | seuil_porte IXJ-220:7,8 | garniture_auvent_d IXJ-220:3 | garniture_auvent_g IXJ-220:4 | garniture_custode_d IXJ-225:1 | garniture_custode_g IXJ-225:2 | garniture_montant_d IXJ-225:7,6,5
moquette_coffre IXJ-310:10 | tapis IXJ-310:9 | support_secours 022-430:2,8,7 | cric 022-310:7,6,5,3 | tdb_ossature 08A-122:2,13,20 | aerateurs 08A-122:7,8 | boite_gants 08A-122:19,18
pont_av_carter 002-320:19;002-410:1 | pont_av_couvercle - | av_couronne 002-610:12 | av_pignon 002-610:12 | av_boitier_diff 002-610:20! | av_satellites 002-610:19! | av_roul_diff 002-610:14! | av_roul_pignon 002-610:8!,11!,6! | av_flasque - | croisillon_av 002-210:3! | rotules 002-310:12 | boitier_direction 019-320:2 | entretoise_boitier - | barre_direction 019-410:7 | barre_accouplement -
pont_ar_825 003-210:12;003-110:1 | pont_ar_couvercle_825 003-210:16,18 | ar_825_couronne 003-210:44 | ar_825_pignon 003-210:44,43 | ar_825_boitier_diff 003-210:26,45 | ar_825_satellites 003-210:50 | ar_825_roul_diff 003-210:23,22 | ar_825_roul_pignon 003-210:5,6,28,29 | ar_825_flasque 003-210:3,4,1 | arbre_ar_825 003-210:11 | roul_ar_825 003-210:8,9
pont_ar_d35 003-220:1;003-120:1 | pont_ar_couvercle_d35 003-220:6,8 | ar_d35_couronne 003-230:15 | ar_d35_pignon 003-230:15,5 | ar_d35_boitier_diff 003-230:12;003-240:13 | ar_d35_satellites 003-230:14;003-240:14 | ar_d35_roul_diff 003-230:9 | ar_d35_roul_pignon 003-230:4,7 | ar_d35_flasque 003-230:2 | arbre_ar_d35 003-410:1,2 | roul_ar_d35 003-220:4
ressort_ar 017-110:27,10,18 | etriers_ressort - | platine_ressort 017-110:30 | jumelle 017-110:17,18 | amortisseur_ar 017-110:23,24 | barre_stab_ar 017-110:1,2 | biellette_stab_ar 017-110:3,6 | jante_a 022-120:4,6 | cache_moyeu 022-220:3,1 | arbre_trans_av_croisillons 016-110:5 | arbre_trans_ar_croisillons 016-120:4
bougies40 - | rampe_bobines40 008-1905:6 | capteur_cames40 008-605:19 | capteur_vilo40 - | alternateur40_poulie - | compresseur40_embrayage - | demarreur40 008-105:4 | alternateur25 008-210:1 | alternateur25_poulie - | reservoir_da25 019-755:10,9 | flexplate 4.0L-410:25,26 | carter_aw4 AW4-210:2,39 | cloche_aw4 AW4-210:1,8 | carter_huile_aw4 AW4-210:22,21 | crepine_aw4 AW4-710:1,11
bloc_hydraulique AW4-710:16,6,7 | pompe_aw4 AW4-310:2,3,6 | embrayages_od_aw4 AW4-410:1,14,20 | embrayages_av_aw4 AW4-420:7,11,20 | trains_aw4 AW4-440:1,7 | freins_aw4 AW4-510:1,6 | arbre_sortie_aw4 AW4-440:20 | adaptateur_aw4 AW4-210:20,35 | levier_aw4 AW4-220:8 | refroidisseur_tubes 007-620:3,9,1 | volant_diesel 2.5LD-310:28,26,27 | brides_culasse25 2.5LD-210:14,8,15,17,16,9,13 | supports_culbuteurs25 2.5LD-510:1,5,36 | plaque_adaptation25 2.5LD-310:19,20,16 | palier_ar25 2.5LD-410:16,19 | paliers25 2.5LD-410:26,29 | damper25 2.5LD-410:31,32 | tendeur25 007-415:13,12,15 | support_ventilateur25 007-415:17,10 | collecteur_adm25 2.5LD-810:2,9 | collecteur_ech25_1 2.5LD-810:3,8 | collecteur_ech25_2 2.5LD-810:5,8 | mecanisme_embrayage 006-110:2 | butee_embrayage 006-210:12,11
carter_nv3550 3550-210:1,2;3550-110:1 | arbre_primaire_nv 3550-410:1,14,11 | arbre_inter_nv 3550-410:26,25 | fourchettes_nv 3550-910:1,7,11,10 | carter_av_nv231 231-210:1;231-110:1 | carter_ar_nv231 231-210:29,14 | planetaire_nv231 231-410:10,20 | arbre_ar_nv231 231-410:1 | chaine_nv231 231-410:22 | arbre_av_nv231 231-410:23 | fourchettes_nv231 231-910:4,2,12 | bride_sortie_av 231-410:27 | soufflet_sortie_ar 016-120:5 | capteur_vitesse 008-605:7
levier_transfert 231-1220:17,15 | traverse_boite SXJ-210:30 | silentbloc_boite 009-160:5,4;009-140:1 | sonde_o2 008-605:2 | servofrein 005-310:8,7 | maitre_cylindre 005-310:3,2,1 | repartiteur 005-520:15;005-530:13 | canalisations_frein 005-520:14,6,5,7 | flexibles_av 005-520:10 | flexible_ar 005-540:4,2,5 | bloc_abs 005-410:9,2 | cables_frein_main 004-110:6,14,16 | depression40 005-310:4,7 | batterie -
boitier_fusibles 008-1615:1;008-1210:8 | pcm 008-710:1 | faisceau_batterie 008-1010:1,4,5 | faisceau_moteur 008-1310:1;008-1210:1 | avertisseur_d 008-910:2 | avertisseur_g 008-910:3 | lave_glace 23D-222:14,15,18 | relais_prechauffage - | condenseur 024-270:1;024-290:1 | accumulateur 024-270:5,6 | tubes_clim40 024-270:2,3,4 | durites_chauffage40 024-220:1,3 | durites_chauffage25 024-240:4 | tuyaux_da40 019-740:4,5 | tuyaux_da25 019-755:2,3
reservoir_depression - | commande_feux 008-810:20 | autoradio 08A-310:1,5,3 | colonne_direction 019-250:1,2 | commodos 008-810:6,22 | airbag_conducteur 019-110:2,3 | support_pedales - | pedale_frein 005-610:4,5,2 | pedale_embrayage 005-610:5;006-420:6 | contacteur_stop 008-810:2 | emetteur_embrayage 006-320:1 | pulseur 024-110:4,5 | levier_bva AW4-1210:16,6,9 | levier_bvm 3550-210:4;3550-1210:3,6
levier_bt 231-1220:9,1 | frein_main 004-110:3,4 | module_airbag 08A-120:29 | commande_vitre_av 008-810:12 | commande_vitre_ar 008-810:13 | plafonnier 008-1165:6,8 | secours_jante 022-120:4,2 | secours_pneu - | moteur_essuie_av 23D-222:10,16 | boite_fusibles_hab -
chapeaux40 4.0L-310:1 | bielle40 4.0L-410:29,7 | piston40 4.0L-410:29,31 | carter_distrib40 4.0L-610:3 | joint_distrib40 4.0L-610:5 | spi_av40 4.0L-610:4 | boitier_thermostat40 007-120:10,9 | colliers40 007-120:6,21 | bouchon_radiateur 007-310:6;007-145:2 | vase_expansion40 007-310:5,6 | vase_expansion25 007-145:28,2 | durites_air25 007-147:7,10
boite_air_bas 014-820:1;014-835:1 | boite_air_haut 014-820:3;014-835:2 | filtre_air 014-820:2;014-835:3 | conduit_air40 014-820:5,10 | tube_avant25 011-140:3,9 | catalyseur 011-120:9 | silencieux 011-120:11;011-140:21 | tube_arriere 011-120:11;011-140:21 | silentblocs_echappement 011-120:15,16,17 | colliers_echappement 011-120:18 | ecran_thermique 011-120:4 | reservoir 014-120:1,5 | sangles_reservoir 014-120:2,3
module_pompe 014-520:1 | jauge_carburant25 014-520:1 | canister 025-335:1,3 | canalisations_carburant40 014-310:1;014-320:1 | filtre_gazole 014-325:14,12,15 | canalisations_carburant25 014-325:7,6 | cable_accelerateur 014-720:3,4 | turbo25 014-660:2,1 | tubes_turbo25 014-660:11,4,8 | vanne_egr25 025-220:1,3 | pompe_injection25 014-460:8,11 | injecteurs25 014-440:1,7,2 | tubes_hp25 014-440:6 | retour_fuite25 014-440:3,8
courroie40 007-510:3 | courroie25 019-545:11 | boitier_thermostat25 007-215:8,10 | support_compresseur40 024-510:5! | patte_moteur40 009-150:5,1 | silentbloc_moteur40_g 009-150:4 | silentbloc_moteur40_d 009-150:5 | patte_moteur25 009-130:1,2 | silentbloc_moteur25 009-130:2 | reniflard40 4.0L-910:1,2,3 | poulie_ventilateur40 - | electroventilateur 007-120:23 | radiateur40 007-120:1 | faisceau_tdb 008-1410:1 | pneu -
'''
CARTE = {}
for m in re.split(r'[|\n]', T):
    m = m.split()
    if len(m) == 2: CARTE[m[0]] = m[1]
def base(id):
    """Clé de rattachement la plus précise pour un identifiant."""
    q = id
    while True:
        if q in CARTE: return CARTE[q]
        n = re.sub(r'(_[dg]|_?\d+[ae]?|_adm|_ech|[a-z])$', '', q) if q == id else re.sub(r'(_[dg]|_?\d+[ae]?)$', '', q)
        if q.startswith('jante_a'): return CARTE['jante_a']
        if q.startswith('pneu'): return '-'
        if n == q or not n: return None
        q = n
def refs(p):
    """Références catalogue d'une pièce modélisée : liste de lignes compatibles (côté, moteur, boîte)."""
    if p['id'].startswith('cache_moyeu'): return IDX[('022-220', '3')] + IDX[('022-220', '1')], '022-220'
    k = next((CARTE[q] for q in (p['id'], re.sub(r'_[dg]$', '', p['id']), re.sub(r'(_[dg]|_\d+[ae]?)+$', '', p['id']), re.sub(r'_[a-z]{2,3}[dg]?$', '', p['id']) if p['id'][:5] in ('cache', ) else p['id']) if q in CARTE), None)
    if k is None and p['id'].startswith('jante_'): k = CARTE['jante_a']
    if k is None and p['id'].startswith('pneu_'): k = '-'
    if k is None: k = f"{p.get('fig', '')}:{p.get('it', '')}" if p.get('fig') else '-'
    out = []
    if k == '-': return out, None
    s = 'd' if p['id'].endswith('_d') else 'g' if p['id'].endswith('_g') else None; fig = k.split(':')[0]
    for bloc in k.split(';'):
        f, its = bloc.split(':')
        for it in its.split(','):
            fo = it.endswith('!')
            for x in IDX.get((f, it.strip('!')), []):
                if not compat(x, p.get('cfg'), fo): continue
                R, L = bool(re.search(r'\bRight\b', x['d'])), bool(re.search(r'\bLeft\b', x['d']))
                if s == 'd' and L and not R or s == 'g' and R and not L: continue
                if x not in out: out.append(x)
    return out, fig
