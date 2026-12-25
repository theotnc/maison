"""Règles d'assemblage appliquées par ajuster.py, dans l'ordre : (geste, pièces, obstacles, …). Les noms sont des expressions régulières."""
T, P, G, E = 'tailler', 'pousser', 'glisser', 'ecarter'; HAUT, BAS, AV, AR = (0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0)
import numpy as np
REGLES = [
    # ---------- caisse
    (T, 'longeron_d', 'ressort_av_.|coupelle_av_.', dict(jeu=4, enveloppe=True)), (P, 'plancher_av', 'tablier', AR, 1., 120.), (P, 'plancher_ar', 'hayon|jupe_ar', AV, 2., 90.),
    (P, 'traverse_sup', 'capot', BAS, 5., 60., 30.), (P, 'isolant_capot', 'capot', BAS, 1.5, 60., 15.), (P, 'auvent', 'capot|pare_brise', BAS, 2., 30., 45.),
    (P, 'doublure_aile_d', 'bac_batterie|batterie|boitier_fusibles|reservoir_da25|boite_air_.*|vase_expansion25|pcm', 'ext', 3., 185., 30., dict(zone=lambda v: (v[:, 2] > 880) & (abs(v[:, 1]) > 556))), (P, 'porte_calandre', 'calandre|phare_.', AR, 1.5, 24., 14.),
    (G, 'retro_interieur', 'pare_brise', (1, 0, -.3), .5, 40.), (G, 'essuie_(conducteur|passager)', 'pare_brise|auvent', (-.55, 0, .83), .3, 30.),
    # ---------- garnitures : de la tôle vers l'habitacle
    (P, 'moquette_av', 'plancher_a.|longeron_.|traverse_siege_.*|ressort_ar_.|chape_ressort_.', HAUT, 2., 70., 25.), (P, 'moquette_av', 'tablier', (1, 0, .3), 3., 70., 20.),
    (P, 'moquette_coffre', 'plancher_ar|longeron_.|passage_roue_ar_.|goulotte', HAUT, 2., 60., 25.), (P, 'habillage_passage_roue_d', 'passage_roue_ar_.', 'int', 2., 40., 20.),
    (P, 'seuil_porte_d', 'moquette_av|traverse_siege_.*', HAUT, 1., 60., 20.), (P, 'tapis', 'moquette_av|traverse_siege_.*', HAUT, 1., 50., 10.), (G, 'module_airbag', 'moquette_av', HAUT, .5, 40.), (P, 'console', 'moquette_av|plancher_av', HAUT, .5, 60.),
    # ---------- sièges
    (P, 'garniture_montant_a_d', 'montant_a_.|pavillon|arceau_.', ('int', .35, -.45), 2., 85., 30.), (P, 'garniture_hayon', 'hayon', (-1, 0, -.15), 2., 80., 20.),
]
# Couples laissés tels quels : engrènements, joints souples comprimés, pièces solidaires
SAUF = ['^(vitre|lunette|coulisse|pare_brise|triangle_retro)', '^banquette', '^siege_av_(assise|dossier|appuitete)', '^volant airbag', '^joint_porte', '^joint_hayon', 'couronne .*pignon', 'satellites', '^film_porte', '^etiquettes']
# Pièces qu'on voit : jamais raccourcies par une tôle, à peine percées par un volume
INTACTES = 'capot|aile_av|porte_a[vr]_[dg]|hayon|pavillon|custode_[dg]|cote_caisse|calandre|porte_calandre|vitre|lunette|pare_brise|jupe|bas_caisse|elargisseur|embout|phare|clignotant|feu|tdb_dessus|garniture_porte|siege|banquette|ciel_toit|baguette|barre_toit|pare_chocs|montant_a|tdb_|console'
