// Accès à la base : fiches, procédures, catalogue, recherche, chaînes de dépose, numéro de série.
import { cote } from './vehicule.js';
export const norm = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/œ/g, 'oe').replace(/[^a-z0-9]+/g, ' ').trim();
const SYN = { neiman: 'antivol', cardan: 'arbre transmission croisillon', demi: 'arbre roue', bougie: 'bougies', durite: 'durites', turbo: 'turbocompresseur turbo', embrayage: 'embrayage disque mecanisme butee', pare: 'pare', silent: 'silentbloc', silentblocs: 'silentbloc', bva: 'aw4', bvm: 'nv3550', automatique: 'aw4', manuelle: 'nv3550', mecanique: 'nv3550', transfert: 'nv231', cremaillere: 'boitier', autoradio: 'autoradio radio', clim: 'climatisation', chauffage: 'chauffage', joints: 'joint', plaquette: 'plaquettes', machoire: 'machoires', amortisseurs: 'amortisseur', ressorts: 'ressort lames', lames: 'lames', pneus: 'pneu', roue: 'jante pneu', feux: 'feu', ampoule: 'feu phare', phares: 'phare', retroviseur: 'retro retroviseur', retroviseurs: 'retroviseur', essuie: 'essuie', hayon: 'hayon', coffre: 'hayon coffre', catalyseur: 'catalyseur', pot: 'silencieux echappement', silencieux: 'silencieux', injecteur: 'injecteurs', cardans: 'croisillon arbre', soufflet: 'soufflet', biellettes: 'biellette', thermostat: 'thermostat calorstat', calorstat: 'thermostat', sonde: 'capteur sonde', pmh: 'capteur vilebrequin', radiateur: 'radiateur', viscocoupleur: 'coupleur visqueux', visco: 'coupleur visqueux', starter: 'demarreur', brake: 'frein brake', bonnet: 'capot', gearbox: 'boite' };
const VIDES = new Set('de du des la le les un une et a au aux en pour sur dans avec est ce que qui quoi quel quelle quels quelles comment ou d l mon ma mes je faut il son sa ses se on peut demonter deposer retirer enlever changer remplacer remonter reference references numero piece pieces voiture jeep cherokee xj couple serrage outil outils cle combien vis ecrou boulon boulons ecrous'.split(' '));

const CODES = { DRA: 'pont 8¼', DRJ: 'pont Dana 35', DRM: 'pont Dana 35', DMM: 'rapport 3,07', DMD: 'rapport 3,55', DME: 'rapport 3,73', DMF: 'rapport 4,10', BGK: 'avec ABS', BGA: 'sans ABS', DSA: 'autobloquant', DHN: '4 roues motrices Command-Trac', SDU: 'amortisseurs à gaz', AHB: 'version police' };
/** Codes d'options d'usine d'une désignation, en français. */
export const options = d => [...new Set((/\[([^\]]*)\]?/.exec(d)?.[1] || '').split(/\W+/).map(x => CODES[x]).filter(Boolean))].join(', ');

export class Donnees {
  constructor(veh) { this.veh = veh; }
  async charger(base) {
    const [b, c] = await Promise.all(['data/base.json', 'data/catalogue.json'].map(u => fetch(base + u).then(r => { if (!r.ok) throw new Error(u + ' introuvable'); return r.json(); })));
    const { proc: listeProc, ...reste } = b; Object.assign(this, reste); this.cat = c; for (const r of c.rows) if (r[5]) { const [t, ...x] = r[5].split(/ · |, /), n = norm(t); r[5] = [t, ...new Set(x.filter(m => m && !n.includes(norm(m))))].join(', '); } this.procs = new Map(listeProc.map(p => [p.id, p])); this.parProc = new Map(listeProc.map(p => [p.id, []])); this.parLigne = new Map();
    for (const [id, f] of Object.entries(b.fiches)) { this.parProc.get(f.p)?.push(id); for (const r of f.r || []) (this.parLigne.get(r) || this.parLigne.set(r, []).get(r)).push(id); }
    this.idx = [...this.veh.parts.values()].map(P => { const pr = this.procs.get(b.fiches[P.id]?.p); return { id: P.id, n: norm(P.nom), x: norm([P.id.replace(/_/g, ' '), P.en, pr?.t, ...new Set(P.b.map(b => b.n))].join(' ')), P }; });
    this.idxCat = c.rows.map((r, i) => ({ i, pn: r[2].toLowerCase(), n: norm(r[5]), x: norm(r[4] + ' ' + (c.figs[r[0]]?.[0] || '') + ' ' + (c.figs[r[0]]?.[2] || '')) }));
    return this;
  }
  get cle() { return this.veh.cfg.moteur + this.veh.cfg.pont; }
  fiche(id) { return this.fiches[id] || {}; }
  proc(id) { return this.procs.get(this.fiche(id).p); }
  nom(id) { return this.veh.parts.get(id)?.nom || id; }
  valide(p) { const c = this.veh.cfg; return !p.cfg || p.cfg === c.moteur || p.cfg === c.pont; }
  piecesDe(pid) { return (this.parProc.get(pid) || []).filter(i => { const P = this.veh.parts.get(i); return P && this.veh.actif(P); }); }
  /** Lignes du catalogue d'une pièce, limitées à la configuration : moteur, pont arrière, ABS et, pour le diesel, rapport de 3,73. */
  lignes(id) {
    const { moteur: m, pont } = this.veh.cfg, a = r => (/\[([^\]]*)\]?/.exec(r[4])?.[1] || '').split(/\W+/), va = (c, tous, bons) => !c.some(x => tous.includes(x)) || c.some(x => bons.includes(x));
    const L = (this.fiche(id).r || []).map(i => this.cat.rows[i]).filter(r => (!r[6] || r[6].includes(m === 'ETD' ? 'D' : 'E') || !/[DE]/.test(r[6])) && va(a(r), ['DRA', 'DRJ', 'DRM'], pont === 'D35' ? ['DRJ', 'DRM'] : ['DRA']) && va(a(r), ['BGA', 'BGK'], pont === 'D35' ? ['BGK'] : ['BGA']));
    const X = m === 'ETD' ? L.filter(r => va(a(r), ['DMM', 'DMD', 'DME', 'DMF'], ['DME'])) : L, R = X.length ? X : L, tags = R.flatMap(r => /^AXLE/.test(r[4]) ? r[4].match(/\d{8}[A-Z]{2}/g) || [] : []), vus = new Set();
    return R.filter(r => (!tags.length || !/With Tag/.test(r[4]) || tags.some(t => r[4].includes(t))) && !vus.has(r[2]) && vus.add(r[2]));
  }
  get pointsFaibles() { return this.surveiller.filter(s => !s[2] || !this.veh.parts.has(s[2]) || this.veh.actif(this.veh.parts.get(s[2]))); }

  /** Mots utiles d'une question, avec synonymes. */
  mots(q) { return norm(q).split(' ').filter(m => m.length > 1 && !VIDES.has(m)); }
  chercher(q, max = 40) {
    const brut = q.trim().toLowerCase().replace(/\s+/g, ''), mots = this.mots(q), S = [];
    const note = (n, x, m) => { const w = new RegExp('(^| )' + m), t = m.length > 4 ? m.replace(/(aux|s|x|e|es)$/, '') : m; if (w.test(n)) return n.startsWith(m) ? 6 : 5; if (t !== m && new RegExp('(^| )' + t).test(n)) return 4.5; if (w.test(x)) return 2.5; if (m.length > 3 && (n.includes(m) || x.includes(m))) return 1; return 0; };
    const total = (n, x) => { let s = 0, ok = 0; for (const m of mots) { let v = note(n, x, m); if (SYN[m]) for (const a of SYN[m].split(' ')) v = Math.max(v, note(n, x, a) * .85); if (v) ok++; s += v; } return ok === mots.length ? s + 4 : ok >= Math.max(1, mots.length * .5) ? s * ok / mots.length * .6 : 0; };
    if (mots.length) for (const o of this.idx) { if (!this.veh.actif(o.P)) continue; const s = total(o.n, o.x); if (s > 2) S.push([s - o.n.length * .012, o.id]); }
    S.sort((a, b) => b[0] - a[0]); const L = [];
    if (mots.length || brut.length > 3) for (const o of this.idxCat) { const s = brut.length > 3 && o.pn.includes(brut) ? 20 : mots.length ? total(o.n, o.x) : 0; if (s > 3) L.push([s, o.i]); }
    L.sort((a, b) => b[0] - a[0]);
    // une référence d'usine ouvre directement les pièces qui la portent
    const parRef = L.filter(l => l[0] >= 20).flatMap(l => this.parLigne.get(l[1]) || []).filter(i => this.veh.actif(this.veh.parts.get(i)));
    return { pieces: [...new Set([...parRef, ...S.map(s => s[1])])].slice(0, max), lignes: L.slice(0, max).map(l => l[1]), score: S[0]?.[0] || 0 };
  }

  /** Chaîne ordonnée de procédures pour sortir une pièce : [{proc, ids}], la cible en dernier. */
  chaine(id) {
    const P = this.veh.parts.get(id), but = this.proc(id); if (!but) return []; const s = cote(id), cx = P.bb ? (P.bb[0] + P.bb[3]) / 2 : null, vu = new Set(), L = [];
    const garde = i => { const k = cote(i); if (s && k && k !== s) return false; const m = /_(av|ar)[dg]$/.exec(i); if (m && cx !== null && (Math.abs(cx) < 700 || Math.abs(cx - 2576) < 700)) return (m[1] === 'av') === (Math.abs(cx) < 700); return true; };
    const va = pid => { if (vu.has(pid)) return; vu.add(pid); const p = this.procs.get(pid); if (!p || !this.valide(p)) return; for (const q of p.pre || []) va(q); const ids = this.piecesDe(pid).filter(garde); if (ids.length || p.dep) L.push({ proc: p, ids, cible: pid === but.id }); };
    va(but.id); return L;
  }
  complet() { return this.ordre[this.cle].map(i => this.procs.get(i)).map(proc => ({ proc, ids: this.piecesDe(proc.id) })).filter(s => s.ids.length || s.proc.dep); }
  fixations(ids) { return ids.flatMap(i => this.veh.parts.get(i)?.b || []); }
  outils(etapes) { const s = new Set(), e = new Set(); for (const { proc, ids } of etapes) { for (const f of this.fixations(ids)) if (f.s) s.add(String(f.s)); for (const o of proc.out || []) e.add(o); } return { cles: [...s].sort((a, b) => (parseFloat(a) || 99) - (parseFloat(b) || 99)).map(nomCle), extras: [...e] }; }
  page(n, m = 'fsm') { return `https://archive.org/details/${this.sources[m].id}/page/n${n - 1}/mode/1up`; }
  surveille(id) { const b = s => s.replace(/_[dg]$/, ''); return this.surveiller.filter(s => s[2] && b(s[2]) === b(id)); }
}
export const nomCle = k => /^\d+$/.test(k) ? 'Clé ou douille de ' + k : /^T\d/.test(k) ? 'Torx ' + k : /^E\d/.test(k) ? 'Torx femelle ' + k : /^PH/.test(k) ? 'Cruciforme ' + k : /^6 pans/.test(k) ? k.replace('6 pans creux', 'Clé Allen de') : k === 'levier' ? 'Levier à agrafes' : k[0].toUpperCase() + k.slice(1);
const POUCES = { 6.35: '1/4 po', 6.3: '1/4 po', 7.9: '5/16 po', 7.94: '5/16 po', 9.5: '3/8 po', 9.53: '3/8 po', 11.1: '7/16 po', 12.7: '1/2 po', 14.3: '9/16 po' };
const fr = n => String(+n.toFixed(1)).replace('.', ',');
export const taille = f => f.k === 'clip' ? `Agrafe Ø ${fr(f.d)} mm` : f.k === 'ring' ? `Jonc Ø ${fr(f.d)} mm` : f.k === 'nut' ? `${f.d % 1 ? 'Ø ' + fr(f.d) + ' mm' + (POUCES[f.d] ? ` (${POUCES[f.d]})` : '') : 'M' + f.d}` : f.d % 1 ? `Ø ${fr(f.d)} × ${fr(f.L)} mm${POUCES[f.d] ? ` (${POUCES[f.d]})` : ''}` : `M${f.d} × ${fr(f.L)}`;

/** Décodage local du numéro de série (table export conduite à droite du manuel 2000, p. 11). */
export function vin(v) {
  v = v.toUpperCase().replace(/[^A-Z0-9]/g, ''); if (v.length !== 17) return { err: `Un numéro de série compte 17 caractères, il y en a ${v.length}.` }; if (/[IOQ]/.test(v)) return { err: 'Les lettres I, O et Q n’existent pas dans un numéro de série : vérifiez 1 et 0.' };
  const T = (o, c, d = 'code non répertorié') => o[c] || `${c} : ${d}`; const L = [];
  L.push(['Constructeur', v.startsWith('1J') ? 'Jeep, États-Unis' : v.slice(0, 3)], ['Gamme', T({ F: 'Cherokee 4x4, conduite à gauche', J: 'Cherokee 4x4 export, conduite à droite', N: 'Cherokee 4x4, conduite à droite', B: 'Cherokee 4x2, conduite à droite', T: 'Cherokee 4x2, conduite à gauche' }, v[4])], ['Boîte ou finition (6e)', T({ N: 'Boîte manuelle 5 rapports', A: 'Boîte automatique 3 rapports', B: 'Boîte automatique 4 rapports', 4: 'Sport', 5: 'Classic', 6: 'Limited ou Country' }, v[5])], ['Carrosserie', T({ 7: '2 portes', 8: '4 portes' }, v[6])], ['Moteur', T({ M: '2.5 turbo diesel VM (ENC)', P: '2.5 essence', S: '4.0 essence (ERH)' }, v[7])], ['Millésime', T({ X: '1999', Y: '2000', 1: '2001', W: '1998', V: '1997' }, v[9])], ['Usine', T({ L: 'Toledo, Ohio' }, v[10])], ['Numéro de série', v.slice(11)]);
  return { l: L, moteur: { M: 'ETD', S: 'E40' }[v[7]], an: v[9], ligne: v[4] };
}
