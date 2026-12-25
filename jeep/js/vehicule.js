// Le véhicule : pièces, fixations, éclaté, dépose, mouvements et mécanique en marche.
// Toutes les données sont en millimètres dans le repère du véhicule (X vers l'arrière, Y vers la droite, Z vers le haut).
import * as THREE from 'three';
import { chargerGeometrie } from './geometrie.js';
import { creerMateriaux, communs, copie } from './materiaux.js';

export const SYSTEMES = { CAR: 'Carrosserie', OUV: 'Portes, capot, hayon', VIT: 'Vitrages', ECL: 'Éclairage', STR: 'Caisse et structure', HAB: 'Habitacle', MOT: 'Moteur', REF: 'Refroidissement', TRA: 'Transmission et ponts', SUS: 'Suspension', DIR: 'Direction', FRE: 'Freins', ROU: 'Roues', ECH: 'Échappement', CAB: 'Carburant et admission', ELE: 'Électricité', CLI: 'Chauffage et climatisation' };
// Décalage de chaque système dans la vue éclatée complète.
const DECAL = { STR: [0, 0, 1500], CAR: [0, 0, 1500], OUV: [0, 0, 1500], VIT: [0, 0, 1900], ECL: [-250, 0, 1500], HAB: [0, 0, 1150], MOT: [-300, 0, 350], REF: [-900, 0, 350], ELE: [-300, 0, 350], CLI: [-300, 0, 750], CAB: [0, 0, 0], ECH: [0, 0, -350], TRA: [0, 0, 0], SUS: [0, 0, -150], DIR: [0, 0, 0], FRE: [0, 0, 0], ROU: [0, 0, -150] };
const PARTIC = [[/^(reservoir|sangles|module_pompe|jauge_carb|goulotte|bouchon_carb|canalisations_carb)/, [0, 0, -500]], [/^(papillon|injecteurs|rampe_inj|boite_air|filtre_air|conduit_air|pompe_injection|tubes_hp|retour_f|cable_acc|filtre_gaz|canister)/, [-300, 0, 350]], [/^(combine|vitre_combine|commande_|autoradio|commodos|antivol|contacteur_|module_airbag|haut_parleur|plafonnier|barre_son|faisceau_tdb|boite_fusibles_hab)/, [0, 0, 1150]], [/^(volant$|airbag_cond|colonne_dir|support_pedales|pedale|frein_main$|pedale_acc|levier_b|emetteur)/, [0, 0, 1150]], [/^(moteur_essuie|lave_glace|batterie|bac_batterie|boitier_fusibles|pcm|avertisseur|faisceau_)/, [-100, 0, 900]], [/^(caisson_hvac|pulseur|radiateur_chauffage|evaporateur|gaines_air|commande_clim)/, [0, 0, 1150]], [/^(servofrein|maitre_cyl|repartiteur|depression40|bloc_abs)/, [0, 0, 700]]];
const HABITABLE = new Set(['CAR', 'OUV', 'VIT', 'ECL', 'STR', 'HAB']);
// Pièces entraînées par l'ouverture d'une autre.
const SUIT = [[/^porte_av_([dg])$/, s => new RegExp(`^(?:monogramme_${s === 'd' ? 'droit' : 'gauche'}$|(vitre_porte_av|coulisse_av|poignee_ext_av|poignee_int_av|film_porte_av|leve_vitre_av|serrure_porte_av|barillet_av|retro|triangle_retro|garniture_porte_av|commande_vitre_av|haut_parleur_av|baguette_porte_av)_${s}$)`)], [/^porte_ar_([dg])$/, s => new RegExp(`^(vitre_porte_ar|vitre_fixe_ar|coulisse_ar|poignee_ext_ar|poignee_int_ar|film_porte_ar|leve_vitre_ar|serrure_porte_ar|garniture_porte_ar|commande_vitre_ar|baguette_porte_ar)_${s}$`)],
  [/^hayon$/, () => /^(lunette|poignee_hayon|serrure_hayon|essuie_ar|moteur_essuie_ar|feu_stop3|garniture_hayon|jonc_plaque|plaque_ar)$/], [/^capot$/, () => /^(logo_capot|isolant_capot|gache_capot_[dg])$/], [/^boite_gants$/, () => /^bac_boite_gants$/], [/^siege_av_dossier_([dg])$/, s => new RegExp(`^siege_av_appuitete_${s}$`)], [/^volant$/, () => /^airbag_conducteur$/]];
// Organes internes : inutiles à dessiner tant que leurs carters sont fermés.
const CACHES = [[/^(piston40|bielle40|vilebrequin40|coussinets40|chapeaux40|renfort_paliers40|arbre_cames40|pous40|tige40|culb40|ponts_culb|soupape40|ress40|chaine40|pignon_vilo40|pignon_cames40|pompe_huile40)/, ['bloc40', 'culasse40', 'couvre_culasse40', 'carter_distrib40', 'carter_huile40']],
  [/^(piston25|bielle25|vilebrequin25|coussinets25|paliers25|arbre_cames25|pous25|tige25|culb25|supports_culb|soup25|ress25|chemise25|pignon_\w+25|pompe_huile25|crepine25)/, ['bloc25', 'culasse25_1', 'couvre_culasse25', 'carter_distrib25', 'carter_huile25']],
  [/^(pompe_aw4|embrayages_|trains_aw4|freins_aw4|arbre_sortie_aw4|bloc_hydraulique|crepine_aw4)/, ['cloche_aw4', 'carter_aw4', 'carter_huile_aw4', 'adaptateur_aw4']], [/^(arbre_primaire_nv|arbre_inter_nv|fourchettes_nv$|fourchettes_nv_)/, ['carter_nv3550']], [/^(planetaire_nv231|arbre_ar_nv231|chaine_nv231|arbre_av_nv231|fourchettes_nv231)/, ['carter_av_nv231', 'carter_ar_nv231']],
  [/^av_(couronne|boitier|satellites|roul|pignon)/, ['pont_av_carter', 'pont_av_couvercle']], [/^ar_825_(couronne|boitier|satellites|roul|pignon)/, ['pont_ar_825', 'pont_ar_couvercle_825']], [/^ar_d35_(couronne|boitier|satellites|roul|pignon)/, ['pont_ar_d35', 'pont_ar_couvercle_d35']], [/^(radiateur_chauffage|evaporateur)$/, ['caisson_hvac_haut', 'caisson_hvac_bas']]];
// Vis recouvertes par une autre pièce (ou par la leur) tant que la voiture est fermée.
/** Vis à finition noire : intérieur et carrosserie visible. */
const INTERIEUR = /^(combine|commande_|autoradio|cendrier|haut_parleur|poignee_int|commodos|coquilles)/, NOIRCIES = /^(calandre|clignotant|feu_|phare|retro_|elargisseur|jupe|auvent|barre_toit|rail_toit|embout_pc|garniture|plafonnier|aile_av)/;
const COUVERTES = [[/^aile_av_/, /doublure/, 'capot'], [/^porte_calandre$/, /supérieure/, 'capot'], [/^(calandre|auvent)$/, /./, 'capot'], [/^embout_pc_/, /./, null]];
/** Ce qui reste plein quand la mécanique tourne, et ce qui sert de silhouette. */
export const TOURNE = /^(courroie|chaine|ress(40|25)|arbre_roue|galet|poulie|ponts_culb|supports_culb|convertisseur|flexplate|volant_diesel|jante|pneu|disque_[dg]|tambour)/, SILHOUETTE = /^(bloc|culasse|couvre_culasse|carter_|cloche|adaptateur|pont_a|longeron|aile_av|capot$|porte_a[vr]_[dg]$|pavillon|custode|hayon$|bouclier|montant_a|pare_brise|encadrement)/;
export const CARTERS = /^(bloc|culasse|couvre_culasse|carter_|cloche_aw4|adaptateur_aw4|pont_av_c|pont_ar_|support_filtre|collecteur_|joint_|plaque_adaptation|palier_ar25|convertisseur|separateur|faisceau_)/;
const V = a => new THREE.Vector3(a[0] / 1000, a[2] / 1000, -a[1] / 1000), U = a => new THREE.Vector3(a[0], a[2], -a[1]).normalize();
const T1 = new THREE.Matrix4(), T2 = new THREE.Matrix4(), T3 = new THREE.Matrix4(), QA = new THREE.Quaternion(), VA = new THREE.Vector3(), VB = new THREE.Vector3(), VC = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), RAD = Math.PI / 180;
const rotation = (o, a, r, M = T1) => { M.makeRotationAxis(a, r); VA.copy(o).applyMatrix4(M).negate().add(o); return M.setPosition(VA); };
const doux = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
export const cote = id => (/(?:_|_av|_ar)([dg])$/.exec(id) || [])[1];

/** Fini d'une vis : [teinte, brillance, part de métal]. Une même série est de même origine, chaque vis a vieilli à sa façon. */
const hache = t => { let h = 2166136261; for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); h = Math.imul(h ^ h >>> 15, 2246822519); h = Math.imul(h ^ h >>> 13, 3266489917); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
const FINIS = { zinc: ['#a9aba6', .34, 1], jaune: ['#94835a', .38, 1], noir: ['#2b2b2a', .4, .6], brun: ['#54473b', .6, .4], rouille: ['#553526', .8, .1], blanc: ['#a3a199', .8, .15], peint: ['#141516', .3, .1] };
function fini(P, f, j) {
  const serie = hache(P.id + f.n), x = hache(P.id + f.n + j), y = hache(j + f.n + P.id + 'b'), chaud = /ech|turbo|silencieux|catal/.test(P.id), dessous = P.asm === 'SUS' || P.asm === 'TRA' || P.asm === 'ECH', caisse = P.asm === 'CAR' || P.asm === 'OUV' || P.asm === 'STR';
  let k = serie < .44 ? 'zinc' : serie < .66 ? 'jaune' : serie < .9 ? 'noir' : 'brun'; if (caisse) k = serie < .72 ? 'peint' : 'noir'; if (x < (chaud ? .85 : dessous ? .45 : .1)) k = chaud || y < .4 ? 'rouille' : 'brun'; if (/eau25|thermostat|adm(ission)?25|culasse25|alternateur|serrure|traverse_sup/.test(P.id) && !(k === 'noir' && x > .5)) k = y < .72 ? 'blanc' : 'zinc'; // alliage piqué : les têtes sont blanchies d'oxyde
  const [c, r, m] = FINIS[k], C = new THREE.Color(c).multiplyScalar(.72 + .5 * y); return ['#' + C.getHexString(), Math.min(1, r + (x - .4) * .3), m * (1 - .3 * x)];
}

/** Têtes de fixation unitaires (diamètre 1), axe +Y vers l'extérieur. */
function tetes() {
  const fus = gs => { let nv = 0, ni = 0; gs = gs.map(g => g.index ? g : g); for (const g of gs) { nv += g.attributes.position.count; ni += g.index.count; } const p = new Float32Array(nv * 3), n = new Float32Array(nv * 3), ix = new Uint16Array(ni); let v = 0, i = 0; for (const g of gs) { p.set(g.attributes.position.array, v * 3); n.set(g.attributes.normal.array, v * 3); for (let k = 0; k < g.index.count; k++) ix[i + k] = g.index.array[k] + v; v += g.attributes.position.count; i += g.index.count; } const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(p, 3)); r.setAttribute('normal', new THREE.BufferAttribute(n, 3)); r.setIndex(new THREE.BufferAttribute(ix, 1)); return r; };
  const cy = (r1, r2, h, y, s = 20) => new THREE.CylinderGeometry(r1, r2, h, s).translate(0, y + h / 2, 0), six = (af, h, y) => new THREE.CylinderGeometry(af / 1.732, af / 1.732, h, 6).translate(0, y + h / 2, 0), pointe = (r1, r2, h, y) => new THREE.CylinderGeometry(r1, r2, h, 6).translate(0, y + h / 2, 0);
  const boite = (x, y, z, h) => new THREE.BoxGeometry(x, h, z).translate(0, y, 0);
  // six pans à arêtes abattues : le chanfrein tournant découpe des arcs dans chaque pan ; trou : profondeur de la cuvette centrale
  const pans = (af, h, y, trou = 0) => {
    const p = [], n = 24, R = i => { const a = (i / n * 360) % 60 - 30; return af / 2 / Math.cos(a * RAD); }, P = (r, i, z) => [r * Math.cos(i / n * 2 * Math.PI), z, r * Math.sin(i / n * 2 * Math.PI)], r1 = af / 2 * .95, q = (a, b, c, d) => p.push(...a, ...c, ...b, ...a, ...d, ...c);
    for (let i = 0; i < n; i++) { const a = R(i), b = R(i + 1), za = y + h - (a - r1) * .62, zb = y + h - (b - r1) * .62; q(P(a, i, y), P(b, i + 1, y), P(b, i + 1, zb), P(a, i, za)); q(P(a, i, za), P(b, i + 1, zb), P(r1, i + 1, y + h), P(r1, i, y + h)); if (trou) { const r2 = r1 * .72; q(P(r1, i, y + h), P(r1, i + 1, y + h), P(r2, i + 1, y + h), P(r2, i, y + h)); q(P(r2, i, y + h), P(r2, i + 1, y + h), P(r2 * .8, i + 1, y + h - trou), P(r2 * .8, i, y + h - trou)); p.push(...P(r2 * .8, i, y + h - trou), ...P(r2 * .8, i + 1, y + h - trou), 0, y + h - trou, 0); } else p.push(...P(r1, i, y + h), ...P(r1, i + 1, y + h), 0, y + h, 0); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.computeVertexNormals(); const N = g.attributes.normal; for (let i = 0; i < N.count; i += 3) if (N.getY(i) < -.01) { for (let k = 0; k < 3; k++) N.setXYZ(i + k, -N.getX(i + k), -N.getY(i + k), -N.getZ(i + k)); } g.setIndex([...Array(p.length / 3).keys()]); return g;
  }, filet = (r, y0, y1, t) => new THREE.LatheGeometry([[0, y1], [r * .82, y1], ...Array.from({ length: t * 2 }, (_, i) => [r * (i % 2 ? .87 : 1), y1 - (i + .6) / (t * 2) * (y1 - y0)]), [r * .87, y0]].map(q => new THREE.Vector2(...q)).reverse(), 14);
  return { hf: fus([cy(1.12, 1.16, .1, 0, 24), cy(.9, 1.12, .07, .1, 24), pans(1.6, .56, .15, .09)]), hx: fus([cy(1.02, 1.02, .16, 0, 24), pans(1.6, .66, .16, .07)]), nut: fus([cy(1.14, 1.16, .1, 0, 24), cy(.92, 1.14, .06, .1, 24), pans(1.6, .74, .14), filet(.5, .8, 1.36, 4)]), stud: fus([filet(.5, 0, 1.4, 9)]), ph: fus([cy(.75, 1, .42, 0), boite(.9, .43, .18, .05), boite(.18, .43, .9, .05)]), tx: fus([cy(.7, 1.05, .5, 0), pointe(.42, .42, .03, .5)]), ln: fus([cy(.95, .8, .3, 0), six(1.5, 1.2, .3), cy(.35, .72, .35, 1.5)]), clip: fus([cy(1, 1.2, .25, 0), cy(.5, .55, .2, .25)]), ring: new THREE.TorusGeometry(.6, .07, 8, 28).rotateX(Math.PI / 2) };
}

export class Vehicule {
  constructor() { this.groupe = new THREE.Group(); this.M = creerMateriaux(); this.parts = new Map(); this.boulons = []; this.e = 0; this.eSys = {}; this.masques = new Set(); this.sysOff = new Set(); this.isoles = null; this.fantomes = null; this.rayonx = false; this.sel = null; this.ouvertures = new Map(); this.theta = 0; this.route = 0; this.garder = false; this.coupe = false; this.lifts = []; this.dep = new Map(); this.cartersFantomes = false; }

  #maillages(P, prims) { for (const [mat, bg] of prims) { const m = new THREE.Mesh(bg, this.M[mat] || this.M.acier); m.userData = { id: P.id, mat }; m.castShadow = !/verre/.test(mat); m.receiveShadow = true; m.updateMatrix(); m.matrixAutoUpdate = false; P.grp.add(m); P.mesh.push(m); } }
  /** Remplace les maillages par l'autre niveau de détail, sans toucher à l'état de la vue. */
  async detailler(leger, progres) {
    const geo = await chargerGeometrie(this.base + 'modele/', progres, leger); this.leger = leger;
    for (const P of this.parts.values()) { const g = geo.get(P.id); if (!g) continue; for (const m of P.mesh) { P.grp.remove(m); m.geometry.dispose(); } P.mesh.length = 0; this.#maillages(P, g.prims); P.mode = ''; } this.maj();
  }

  async charger(base, progres, leger = false) {
    this.base = base; this.leger = leger; const [geo, meta] = await Promise.all([chargerGeometrie(base + 'modele/', progres, leger), fetch(base + 'modele/pieces.json').then(r => r.json())]);
    this.fantome = fantome(); this.mSel = {}; this.mFond = {}; this.mFin = {};
    for (const k in this.M) { const m = this.M[k], s = this.mSel[k] = copie(m); s.emissive = new THREE.Color('#ff3b1f'); s.emissiveIntensity = .55; if (s.transparent) s.opacity = Math.max(.5, s.opacity); const f = this.mFond[k] = copie(m); f.transparent = true; f.userData.op = m.transparent ? m.opacity : 1; }
    for (const p of meta.pieces) {
      const g = geo.get(p.id); if (!g) continue; const grp = new THREE.Group(); grp.matrixAutoUpdate = false; grp.name = p.id; const mesh = [];
      const pd = (PARTIC.find(([r]) => r.test(p.id)) || [])[1] || DECAL[p.asm] || [0, 0, 0], bb = g.bb.length === 6 && g.bb;
      const P = { ...p, grp, mesh, bb, out: V(p.out || [0, 0, 0]), dec: V(pd), D: new THREE.Matrix4(), mode: 'n', b: [], hab: HABITABLE.has(p.asm) }; this.#maillages(P, g.prims);
      if (p.cin) { const c = p.cin; P.cin = { ...c, o: c.o && V(c.o), a: c.a && U(c.a), u: c.u && U(c.u), w: c.w && U(c.w), R: c.R / 1000, l: c.l / 1000, h: c.h / 1000, pist: c.m === 'p' && c.R !== undefined }; }
      if (p.mv) P.mv = p.mv.t === 'rot' ? { ...p.mv, o: V(p.mv.o), a: U(p.mv.a) } : { ...p.mv, v: V(p.mv.v) };
      this.parts.set(p.id, P); this.groupe.add(grp);
    }
    for (const [r, f] of SUIT) for (const P of this.parts.values()) { const m = r.exec(P.id); if (!m) continue; const q = f(m[1]); for (const c of this.parts.values()) if (q.test(c.id)) c.pere = P; }
    for (const [r, l] of CACHES) for (const P of this.parts.values()) if (r.test(P.id)) P.caches = l.map(i => this.parts.get(i)).filter(Boolean);
    for (const s of ['d', 'g']) { const P = this.parts.get('verin_hayon_' + s); if (P) { const y = (P.bb[1] + P.bb[4]) / 2; P.verin = { a: V([3100, y, 1520]), b: V([3280, y, 1130]), h: this.parts.get('hayon') }; } }
    this.solAO = geo.sol; this.#boulonnerie(meta.fixations); this.maj(); return this;
  }
  #boulonnerie(F) {
    const G = tetes(), par = {}; let nt = 0;
    for (const f of F) { const P = this.parts.get(f.p); if (!P) continue; const k = G[f.k] ? f.k : 'hf', grp = { ...f, part: P, i: this.boulons.length }; grp.teinte = f.k !== 'nut' && (P.asm === 'HAB' || INTERIEUR.test(f.p)) ? '#1b1b1b' : f.k !== 'nut' && NOIRCIES.test(f.p) ? '#2a2a2a' : ''; P.b.push(grp); const cv = COUVERTES.find(([r, n]) => r.test(f.p) && n.test(f.n)); if (cv) grp.couv = cv[2] ? this.parts.get(cv[2]) : P; f.pos.forEach((q, j) => { const o = V(q), a = U(q.slice(3, 6)), b = { ao: (q[6] ?? 99) * 2.55,  f: grp, j, o, a, q: new THREE.Quaternion().setFromUnitVectors(Y, a), k, n: (par[k] = (par[k] ?? -1) + 1), t: k === 'ring' || k === 'clip' ? -1 : nt++ }; [b.teinte, b.br, b.me] = grp.teinte ? [grp.teinte, .3, .7] : fini(P, f, j); this.boulons.push(b); }); }
    const mat = this.mBoulon = this.M.boulon, occ = (g, l) => { const a = new Uint8Array(l.length * 2).fill(255), h = new Uint8Array(l.length * 2); l.forEach((b, i) => { a[i * 2] = b.ao; h[i * 2] = Math.max(0, b.br) * 255; h[i * 2 + 1] = b.me * 255; }); g.setAttribute('ao', new THREE.InstancedBufferAttribute(a, 2, true)); g.setAttribute('alea', new THREE.InstancedBufferAttribute(h, 2, true)); }; this.tetes = {};
    for (const k in par) { const li = this.boulons.filter(b => b.k === k); occ(G[k], li); const m = this.tetes[k] = new THREE.InstancedMesh(G[k], k === 'clip' ? this.M.plastique_noir : mat, par[k] + 1); m.frustumCulled = false; m.receiveShadow = true; m.userData.tete = k; m.userData.liste = li; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); for (let i = 0; i <= par[k]; i++) m.setColorAt(i, new THREE.Color(li[i].teinte)); this.groupe.add(m); }
    const gt = new THREE.CylinderGeometry(.5, .46, 1, 18).translate(0, -.5, 0); occ(gt, this.boulons.filter(b => b.t >= 0)); this.tiges = new THREE.InstancedMesh(gt, this.M.boulon, nt); this.tiges.frustumCulled = false; this.tiges.receiveShadow = true; this.tiges.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.groupe.add(this.tiges);
  }
  /** Contraste des silhouettes transparentes selon le fond. */
  fond(sombre) { this.fantome.uniforms.c.value.set(sombre ? '#b9c6d0' : '#5b6670'); this.fantome.uniforms.op.value = sombre ? .03 : .025; }

  // ---- cinématique
  #cin(P, M) {
    const c = P.cin, th = this.theta, R = c.R; let r;
    if (c.m === 'r') r = th * c.r; else if (c.m === 'v') r = -this.route * (c.r || 1); else if (c.m === 't' || (c.m === 'p' && !c.pist)) r = this.route * 3.55 * (c.r || 1);
    if (r !== undefined) return rotation(c.o, c.a, r * RAD, M);
    if (c.m === 'p' || c.m === 'b') {
      const al = (th - c.ph) * RAD, a0 = -c.ph * RAD, x = a => R * Math.cos(a) + Math.sqrt(c.l * c.l - (R * Math.sin(a)) ** 2);
      if (c.m === 'p') { VA.copy(c.u).multiplyScalar(x(al) - x(a0)); return M.makeTranslation(VA.x, VA.y, VA.z); }
      const pin = (a, v) => v.copy(c.o).addScaledVector(c.u, R * Math.cos(a)).addScaledVector(c.w, -R * Math.sin(a)), t = a => Math.asin(-R * Math.sin(a) / c.l); pin(a0, VB); pin(al, VC); rotation(VB, c.a, t(al) - t(a0), M); T3.makeTranslation(VC.x - VB.x, VC.y - VB.y, VC.z - VB.z); return M.premultiply(T3);
    }
    let d = ((th - c.ph) % 720 + 720) % 720; if (d > 360) d -= 720; const L = Math.abs(d) < c.d ? .5 + .5 * Math.cos(Math.PI * d / c.d) : 0;
    if (c.m === 's') { VA.copy(c.u).multiplyScalar(c.h * L); return M.makeTranslation(VA.x, VA.y, VA.z); }
    return rotation(c.o, c.a, c.g * L * RAD, M);
  }
  #mv(P, M) { const k = doux(this.ouvertures.get(P.id) || 0); if (!k) return null; if (P.mv.t === 'rot') return rotation(P.mv.o, P.mv.a, P.mv.d * k * RAD, M); return M.makeTranslation(P.mv.v.x * k, P.mv.v.y * k, P.mv.v.z * k); }
  facteur(P) { return Math.max(this.e, this.eSys[P.asm] || 0); }
  decalage(P, v = new THREE.Vector3()) { const e = this.facteur(P), d = this.dep.get(P.id) || 0; v.copy(P.out).multiplyScalar(doux(e * 1.15) + doux(d) * (P.out.length() < .25 ? 2.2 : 1.15)).addScaledVector(P.dec, doux((this.e - .08) / .92)); if (d && P.out.lengthSq() < 1e-6) v.y += doux(d) * .5; for (const l of this.lifts) if (l.set.has(P.id)) v.addScaledVector(l.v, doux(l.k)); return v; }

  /** Recalcule positions, visibilité et matériaux. */
  maj() {
    let ote = 0; for (const d of this.dep.values()) if (d > 0) ote += d; communs.uOcc.value = Math.min(1 - .72 * doux(Math.max(this.e * 6, ote / 70)), this.isoles || this.sysOff.size > 3 ? .5 : 1); // plus la voiture se vide, plus la lumière entre
    const vis = P => !this.sysOff.has(P.asm) && !this.masques.has(P.id);
    for (const P of this.parts.values()) {
      const D = P.D.identity(); if (P.cin && (this.theta || this.route)) D.copy(this.#cin(P, T2)); let mv;
      if (P.mv && (mv = this.#mv(P, T2))) D.premultiply(mv); if (P.pere?.mv && (mv = this.#mv(P.pere, T2))) D.premultiply(mv);
      if (P.verin && (this.ouvertures.get('hayon') || 0) > 0) { const { a, b, h } = P.verin, b2 = VB.copy(b).applyMatrix4(this.#mv(h, T2)), l0 = a.distanceTo(b), d0 = VC.copy(b).sub(a).normalize().clone(), d1 = b2.clone().sub(a), l1 = d1.length(); d1.normalize(); QA.setFromUnitVectors(d0, d1); D.makeTranslation(a.x, a.y, a.z).multiply(T1.makeRotationFromQuaternion(QA)).multiply(etire(d0, l1 / l0)).multiply(T1.makeTranslation(-a.x, -a.y, -a.z)); }
      const o = this.decalage(P, VB); if (o.lengthSq()) D.premultiply(T3.makeTranslation(o.x, o.y, o.z));
      P.grp.matrix.copy(D); P.grp.matrixWorldNeedsUpdate = true;
      const d = this.dep.get(P.id) || 0; let mode = 'n';
      if (!vis(P)) mode = 'x'; else if (d >= 1 && !this.garder) mode = 'x';
      else if (this.isoles && !this.isoles.has(P.id)) mode = 'x'; else if (this.sel === P.id) mode = 's'; else if (d > .72 && !this.garder) mode = 'f'; else if (this.fantomes && !this.fantomes.has(P.id)) mode = 'g'; else if (this.gene?.has(P.id) && !(d > 0)) mode = 'g'; else if (this.rayonx && P.hab) mode = 'g'; else if (this.cartersFantomes && CARTERS.test(P.id) && !(d > 0)) mode = 'g';
      P.op = d > .72 ? 1 - doux((d - .72) / .28) : 1; P.etat = mode;
    }
    for (const P of this.parts.values()) if (P.etat === 'n' && P.caches && this.facteur(P) === 0 && !this.coupe && !(this.dep.get(P.id) > 0) && P.caches.every(c => (c.etat === 'n' || c.etat === 's') && !(this.dep.get(c.id) > 0))) P.etat = 'x';
    for (const P of this.parts.values()) { const m = P.etat; P.grp.visible = m !== 'x'; if (m === 'x') { P.mode = m; continue; } if (P.mode !== m) { for (const q of P.mesh) { const k = q.userData.mat; q.material = m === 'n' ? this.M[k] || this.M.acier : m === 's' ? this.mSel[k] || this.mSel.acier : m === 'g' ? this.fantome : this.mFond[k] || this.mFond.acier; q.castShadow = m !== 'g' && !/verre/.test(k); q.renderOrder = m === 'g' ? 5 : 0; } P.mode = m; } if (m === 'f') for (const q of P.mesh) { const x = q.material; x.opacity = x.userData.op * P.op; } }
    this.#poserBoulons();
  }
  #poserBoulons() {
    const M = T1, S = VC, C = new THREE.Color(), tete = this.boulonSel;
    for (const b of this.boulons) {
      const P = b.f.part, d = this.dep.get(P.id) || 0, e = this.facteur(P), H = this.tetes[b.k], dv = b.f.dv ?? 0, L = b.f.L / 1000, dia = b.f.d / 1000, montre = P.etat === 'n' || P.etat === 's' || (P.etat === 'f' && P.op > .5), i = this.dvis?.get(P.id) || 0;
      const u = Math.max(doux(e * 1.6), doux(i * 1.6 - (b.j % 8) * .06)); let s = montre ? 1 : 0; if (i >= 1 && !this.garder && d > .25) s = 0; const cv = b.f.couv; if (cv && !e && !i && !d && !this.coupe && P.etat !== 's' && cv.etat === 'n' && !(this.ouvertures.get(cv.id) > .02) && !(this.dep.get(cv.id) > 0)) s = 0;
      VA.copy(b.o).addScaledVector(b.a, u * (L + .035)).applyMatrix4(P.D); QA.setFromRotationMatrix(P.D).multiply(b.q); if (u > 0 && u < 1) QA.multiply(new THREE.Quaternion().setFromAxisAngle(Y, u * 25));
      M.compose(VA, QA, S.setScalar(s * dia)); H.setMatrixAt(b.n, M); if (b.t >= 0) { M.compose(VA, QA, S.set(s * dia, s * L, s * dia)); this.tiges.setMatrixAt(b.t, M); }
      const c = tete === b.f ? '#ff5a3c' : i > 0 && i < 1 ? '#ffb27a' : b.teinte; if (b.c !== c) { b.c = c; H.setColorAt(b.n, C.set(c)); H.instanceColor.needsUpdate = true; }
    }
    for (const k in this.tetes) this.tetes[k].instanceMatrix.needsUpdate = true; this.tiges.instanceMatrix.needsUpdate = true;
  }
  /** Boîte englobante (mètres, scène) d'un ensemble de pièces dans leur position actuelle. */
  boite(ids, ignorer = false) { const B = new THREE.Box3(), b = new THREE.Box3(); for (const id of ids) { const P = this.parts.get(id); if (!P || !P.bb) continue; if (!ignorer && P.etat === 'x') continue; const q = P.bb; b.setFromPoints([V([q[0], q[1], q[2]]), V([q[3], q[4], q[5]])]); b.applyMatrix4(P.grp.matrix); B.union(b); } return B; }
  /** Cherche la direction d'où un groupe de pièces est le mieux visible, et les pièces qui le cachent encore. */
  degager(ids, pref, dist = 6) {
    this.groupe.updateMatrixWorld(); // les pièces viennent peut-être de bouger sans avoir été dessinées
    const cible = new Set(ids), pts = [], b = new THREE.Box3(), h = new THREE.Vector3(), R = this.rd || (this.rd = new THREE.Raycaster()), v = new THREE.Vector3();
    for (const id of ids.slice(0, 6)) { const P = this.parts.get(id), m = P.mesh.reduce((a, q) => q.geometry.attributes.position.count > a.geometry.attributes.position.count ? q : a), a = m.geometry.attributes.position, n = ids.length > 3 ? 2 : 6; for (let i = 0; i < n; i++) pts.push(v.fromBufferAttribute(a, Math.floor((i + .5) / n * a.count)).applyMatrix4(m.matrix).applyMatrix4(P.grp.matrix).clone()); }
    const obst = []; for (const P of this.parts.values()) { if (cible.has(P.id) || P.etat === 'x' || P.etat === 'g' || (this.dep.get(P.id) || 0) > .5) continue; const q = P.bb; obst.push([P, new THREE.Box3().setFromPoints([V([q[0], q[1], q[2]]), V([q[3], q[4], q[5]])]).applyMatrix4(P.grp.matrix)]); }
    const p0 = pref.clone().normalize(), D = [p0]; for (const el of [.12, .5, 1.05, -.45]) for (let k = 0; k < 8; k++) { const az = k * Math.PI / 4 + .35; D.push(new THREE.Vector3(Math.cos(el) * Math.cos(az), Math.sin(el), Math.cos(el) * Math.sin(az))); }
    let best = null; for (const d of D) { const gene = new Map(); let mal = (1 - d.dot(p0)) * 1.6 + (d.y < 0 ? 1.4 : 0); for (const p of pts) { R.set(h.copy(p).addScaledVector(d, dist).clone(), d.clone().negate()); R.far = dist - .004; for (const [P, B] of obst) { if (gene.get(P) === true || !R.ray.intersectsBox(B)) continue; if (R.intersectObjects(P.mesh, false).length) { gene.set(P, true); mal += P.hab ? .5 : 1; } } if (best && mal > best.mal) break; } if (!best || mal < best.mal) best = { mal, d, gene: new Set([...gene.keys()].map(P => P.id)) }; }
    return best;
  }
  /** Première pièce ou fixation touchée par un rayon. */
  viser(ray, plan) {
    this.groupe.updateMatrixWorld();
    const c = [], b = new THREE.Box3(), h = new THREE.Vector3(); for (const P of this.parts.values()) { if (P.etat === 'x' || P.etat === 'g' || (P.etat === 'f')) continue; const q = P.bb; b.setFromPoints([V([q[0], q[1], q[2]]), V([q[3], q[4], q[5]])]).applyMatrix4(P.grp.matrix); if (ray.ray.intersectBox(b, h)) c.push([b.containsPoint(ray.ray.origin) ? 0 : h.distanceTo(ray.ray.origin), P]); }
    c.sort((x, y) => x[0] - y[0]); let best = null; const garde = r => r.find(i => !plan || plan.distanceToPoint(i.point) >= 0);
    for (const [d, P] of c) { if (best && d > best.distance) break; const r = garde(ray.intersectObjects(P.mesh, false)); if (r && (!best || r.distance < best.distance)) best = { ...r, id: P.id }; }
    for (const k in this.tetes) { this.tetes[k].computeBoundingSphere(); const r = garde(ray.intersectObject(this.tetes[k], false)); if (r && (!best || r.distance < best.distance + .002)) best = { ...r, boulon: this.tetes[k].userData.liste[r.instanceId].f, id: this.tetes[k].userData.liste[r.instanceId].f.p }; }
    return best;
  }
}
/** Matière « rayons X » : seules les arêtes de profil restent visibles. */
const fantome = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, clipping: true, uniforms: { c: { value: new THREE.Color('#5b6670') }, op: { value: .025 } },
  vertexShader: '#include <clipping_planes_pars_vertex>\nvarying vec3 n; varying vec3 v; void main(){ vec4 mvPosition = modelViewMatrix * vec4(position, 1.); n = normalMatrix * normal; v = -mvPosition.xyz; gl_Position = projectionMatrix * mvPosition;\n#include <clipping_planes_vertex>\n}',
  fragmentShader: '#include <clipping_planes_pars_fragment>\nuniform vec3 c; uniform float op; varying vec3 n; varying vec3 v; void main(){\n#include <clipping_planes_fragment>\nfloat f = 1. - abs(dot(normalize(n), normalize(v))); gl_FragColor = vec4(c, op + 11. * op * f * f * f * f); }' });
const etire = (d, s) => { const k = s - 1, { x, y, z } = d; return new THREE.Matrix4().set(1 + k * x * x, k * x * y, k * x * z, 0, k * x * y, 1 + k * y * y, k * y * z, 0, k * x * z, k * y * z, 1 + k * z * z, 0, 0, 0, 0, 1); };
