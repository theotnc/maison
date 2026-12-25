"""Registre des pièces et de la boulonnerie, export compact (gzip en base64) + JSON."""
import numpy as np, json, gzip, os, base64
from kit import finish, mirror, A
import cage as _cage
PARTS, ORDER, BOLTS = {}, [], []
EXCLUS, OMIS = ('E40', 'P825'), set()   # variantes hors sujet : la voiture est un 2.5 TD à pont Dana 35
_T = [None]
def repere(R=None, t=(0, 0, 0)):
    """Repère local actif (matrice R, origine t) appliqué aux pièces et fixations créées ensuite ; repere() l'annule."""
    _T[0] = None if R is None else (np.asarray(R, float), np.asarray(t, float))
def _tm(m): return m if _T[0] is None else (m[0] @ _T[0][0].T + _T[0][1], m[1], *[n @ _T[0][0].T for n in m[2:]])
def _tp(p): return p if _T[0] is None else [round(float(v), 2) for v in _T[0][0] @ np.asarray(p, float) + _T[0][1]]
def _tv(p): return p if _T[0] is None else [round(float(v), 5) for v in _T[0][0] @ np.asarray(p, float)]
def _tc(c):
    """Repère d'un mouvement : o = point ; a, u, w, v = directions."""
    if not c or _T[0] is None: return c
    c = dict(c); 
    if 'o' in c: c['o'] = _tp(c['o'])
    for k in 'auwv':
        if k in c: c[k] = _tv(c[k])
    return c
def part(id, nom, asm, geo, out=(0, 0, 0), cfg=None, fig='', it='', en='', **k):
    """geo : dict matériau->maillage. out : translation d'éclaté (mm) relative à l'ensemble. cfg : 'E40','ETD','AUTO','MAN'… (None = commun)."""
    if id in PARTS: raise KeyError(id)
    if cfg in EXCLUS or (k.get('ref') and k['ref'][0] in OMIS): OMIS.add(id); return id
    g, cg = {}, []
    for m, x in geo.items():
        x = x if isinstance(x, list) else [x]; c = [y for y in x if isinstance(y, _cage.Cage)]; x = [y for y in x if y is not None and not isinstance(y, _cage.Cage)]
        for n in sorted({y.niv for y in c}): c_ = _cage.unir(*[y for y in c if y.niv == n]); c_ = c_ if _T[0] is None else c_.deplacee(*_T[0]); cg.append((m, c_.V, c_.Q, n))
        if len(x) > 1:
            from kit import join
            x = [join(*x)]
        if x and len(x[0][1]): g[m] = _tm(x[0])
    if cg: k['cages'] = cg
    for q in ('cin', 'mv'):
        if q in k: k[q] = _tc(k[q])
    if k.get('ref') and _T[0] is not None and any(k['ref'][2]): k['ref'] = (k['ref'][0], k['ref'][1], _tv(k['ref'][2]))
    PARTS[id] = dict(id=id, nom=nom, en=en, asm=asm, out=[round(float(v)) for v in out], cfg=cfg, fig=fig, it=str(it), geo=g, **k); ORDER.append(id); return id
def pair(id, nom, asm, geo, out, **k):
    """Pièce droite (+Y) et son symétrique gauche. nom contient {} pour droit/gauche ; it2 = repère catalogue gauche."""
    e = k.pop('acc', ('droit', 'gauche')); en = k.pop('en', ''); it2 = k.pop('it2', None); cg = k.pop('cin_g', None)
    part(id + '_d', nom.format(e[0]), asm, geo, out, en=en + (' RH' if en else ''), **k)
    if it2 is not None: k['it'] = it2
    if cg: k['cin'] = cg
    elif 'cin' in k: k['cin'] = _mir(k['cin'])
    if 'mv' in k: k['mv'] = _mir(k['mv'])
    part(id + '_g', nom.format(e[1]), asm, {}, (out[0], -out[1], out[2]), en=en + (' LH' if en else ''), ref=(id + '_d', -1, (0, 0, 0)), **k)
def _mir(m):
    """Symétrique d'un mouvement (rotation ou translation) par rapport au plan médian."""
    m = dict(m)
    if 'o' in m: m['o'] = [m['o'][0], -m['o'][1], m['o'][2]]
    if 'a' in m: m['a'] = [-m['a'][0], m['a'][1], -m['a'][2]]
    if 'v' in m: m['v'] = [m['v'][0], -m['v'][1], m['v'][2]]
    if isinstance(m.get('par'), str) and m['par'].endswith('_d'): m['par'] = m['par'][:-2] + '_g'
    return m
def copy(id, src, nom, asm, t, out, mir=False, **k):
    """Pièce identique à src, déplacée de t (et symétrisée si mir)."""
    return part(id, nom, asm, {}, out, ref=(src, -1 if mir else 1, t), **k)
def bolt(pid, d, L, pos, dir, kind='hf', t=None, n='', key=None, grp=None):
    """Fixation tenant la pièce pid. d diamètre mm, L longueur sous tête, dir = sens de dévissage. kind: hf vis à embase, hx vis 6 pans, nut écrou, stud goujon, ph cruciforme, tx Torx, ln écrou de roue, clip."""
    q = np.asarray(_tv(dir), float); q = q / np.linalg.norm(q); pos = _tp(pos); BOLTS.append(dict(p=pid, d=d, L=L, o=[round(float(v), 1) for v in pos], a=[round(float(v), 4) for v in q], k=kind, t=t, n=n, s=key, g=grp))
def bolts(pid, d, L, pts, dir, **k):
    for p in pts: bolt(pid, d, L, p, dir, **k)
def bolts2(id, d, L, pts, dir, **k):
    """Fixations symétriques d'une paire."""
    for p in pts:
        bolt(id + '_d', d, L, p, dir, **k); bolt(id + '_g', d, L, (p[0], -p[1], p[2]), (dir[0], -dir[1], dir[2]), **k)

def _oct(N):
    N = N / np.abs(N).sum(1, keepdims=True); x, y = N[:, 0].copy(), N[:, 1].copy(); neg = N[:, 2] < 0
    sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1); xx = np.where(neg, (1 - np.abs(y)) * sx, x); yy = np.where(neg, (1 - np.abs(x)) * sy, y)
    return np.round(np.c_[xx, yy] * 2047).astype(np.int16)   # 12 bits : 8 pour toutes les matières, 4 de plus pour les surfaces brillantes
def _deoct(n):
    x, y = n[:, 0] / 2047., n[:, 1] / 2047.; z = 1 - np.abs(x) - np.abs(y); g = z < 0; X = np.where(g, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x); Y = np.where(g, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y); N = np.c_[X, Y, z]; return N / np.linalg.norm(N, axis=1, keepdims=True)
def _reorder(V, N, F):
    """Sommets dans l'ordre de première utilisation (compression)."""
    u, first = np.unique(F.reshape(-1), return_index=True); o = u[np.argsort(first)]; r = np.empty(len(V), int); r[o] = np.arange(len(o)); return V[o], N[o], r[F]
def decouper(mat, m, ang, id='', court=.6):
    """Normales, tri spatial et découpe en paquets de 40 000 triangles d'un maillage (V, F[, normales connues])."""
    V, N, F = finish(m, ang, court); c = V[F].mean(1); F = F[np.lexsort(np.floor((c - V.min(0)) / 60).astype(int).T)] if len(F) > 3000 else F; out = []
    for s in range(0, len(F), 40000):
        v, n, f = _reorder(V, N, F[s:s + 40000])
        if len(v) > 65535: raise ValueError(id)
        out.append((mat, v.astype(np.float32), _oct(n), f.astype(np.int32)))
    return out
def _lisser(mat, V, Q, niv):
    """Maillage prêt à écrire d'une cage subdivisée niv fois."""
    v, f, n = _cage.Cage(V, Q, niv); v, n, f = _reorder(v, n, f)
    if len(v) > 65535: raise ValueError(f'cage trop dense : {len(v)} sommets')
    return mat, v.astype(np.float32), _oct(n), f.astype(np.int32)
def preparer():
    """Calcule normales et découpe des maillages (étape coûteuse, faite dans chaque processus)."""
    for id in ORDER:
        p = PARTS[id]
        if p.get('ref') or 'fini' in p: continue
        fini = [_lisser(*c) for c in p.get('cages', ())]      # les tôles en cage d'abord, lissées
        for mat, m in p['geo'].items():
            fini += decouper(mat, m, p.get('ang', 38), id)
        p['fini'] = fini; p['geo'] = None
def alleger(ids, ao):
    """Version pour téléphones : les pièces moulées, les pneus et la sellerie sont décimés ; la carrosserie et les vitrages restent intacts."""
    import fast_simplification as fs; from scipy.spatial import cKDTree; F_, A_, CH = {}, {}, {}
    for id in ids:
        p = PARTS[id]
        if p.get('ref'): continue
        G = {}; nc = len(p.get('cages', ()))
        for j, (mat, v, n, f) in enumerate(p['fini'][nc:], nc): G.setdefault(mat, []).append((j, v, n, f))
        out, ch, mc = [], [], []
        for j, (mat, V, Q, niv) in enumerate(p.get('cages', ())): x = _lisser(mat, V, Q, max(niv - 1, 1)); out.append(x[1:]); ch.append(((j,), cKDTree(p['fini'][j][1]).query(x[1])[1])); mc.append(mat)      # cage : un niveau de moins
        for mat, L in G.items():
            nf = sum(len(x[3]) for x in L); garde = mat.startswith('peinture') and p['asm'] in ('CAR', 'OUV', 'STR') or mat.startswith('verre') or mat in ('rouge', 'ambre', 'miroir', 'blanc_optique') or nf < 700
            if garde: out += [x[1:] for x in L]; ch += [((x[0],), None) for x in L]; continue
            V = np.concatenate([x[1] for x in L]); o = np.cumsum([0] + [len(x[1]) for x in L]); F = np.concatenate([x[3] + k for x, k in zip(L, o)]); q, inv = np.unique(np.round(V, 2), axis=0, return_inverse=True); f = inv.reshape(-1)[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
            v2, f2 = fs.simplify(q.astype(np.float32), f.astype(np.int32), target_count=max(600, int(nf * (.24 if nf > 9000 else .4))), agg=5)
            v3, n3, f3 = finish((v2.astype(float), f2), p.get('ang', 38)); v3, n3, f3 = _reorder(v3, n3, f3); i = cKDTree(V).query(v3)[1]
            if len(v3) > 65535 or len(f3) >= nf: out += [x[1:] for x in L]; ch += [((x[0],), None) for x in L]; continue
            out.append((v3.astype(np.float32), _oct(n3), f3.astype(np.int32))); ch.append((tuple(x[0] for x in L), i))
        mats = mc + [m for m, L in G.items() for _ in ([0] if any(c[1] is not None and c[0][0] == L[0][0] for c in ch) else L)]; F_[id] = [(m, *g) for m, g in zip(mats, out)]; CH[id] = ch
    for id in ids:
        src = PARTS[id]['ref'][0] if PARTS[id].get('ref') else id
        for k, (js, i) in enumerate(CH[src]):
            a = [np.concatenate([np.asarray(ao[(id, j)][c]) for j in js]) for c in (0, 1)]; A_[(id, k)] = a if i is None else [x[i] for x in a]
    return F_, A_
MORCEAU = 24_000_000   # taille maximale d'un fichier de géométrie
def ecrire(out, nom, ids, fini, ao):
    """Écrit nom.txt, nom_2.txt… (données) et nom.json (découpage)."""
    import occlusion
    head, P, NN, I, AO, FI = [], [], [], [], [], []; tris = 0; BB = {}
    for id in ids:
        p = PARTS[id]; prims = []; lo = np.full(3, 1e9); hi = -lo
        for j in range(len(fini[p['ref'][0]] if p.get('ref') else fini[id])): AO.append(ao[(id, j)])
        if p.get('ref'):
            src, my, t = p['ref']; bb = BB[src]; y0, y1 = sorted((bb[1] * my, bb[4] * my)); t = [round(float(v), 1) for v in t]
            head.append(dict(id=id, ref=src, my=my, t=t, bb=[round(v) for v in (bb[0] + t[0], y0 + t[1], bb[2] + t[2], bb[3] + t[0], y1 + t[1], bb[5] + t[2])])); continue
        for mat, v, n, f in fini[id]:
            a, b = v.min(0).astype(float), v.max(0).astype(float); e = np.maximum((b - a) / 65535, .008); q = np.round((v - a) / e).astype(np.int64); lo = np.minimum(lo, a); hi = np.maximum(hi, b)   # pas de 8 µm au moins
            P.append(q); NN.append(n if fine(mat) else np.clip(np.round(n / 16.118), -127, 127).astype(np.int16)); FI.append(fine(mat)); I.append(f.reshape(-1).astype(np.int64)); prims.append([mat, len(v), len(f) * 3, *[round(float(x), 3) for x in a], *[round(float(x), 6) for x in e], *([1] if fine(mat) else [])]); tris += len(f)
        BB[id] = [float(x) for x in (*lo, *hi)]; head.append(dict(id=id, pr=prims, bb=[round(x) for x in BB[id]]))
    buf = []
    def zz(d): return ((d << 1) ^ (d >> 63)).astype(np.uint32)
    def plans(x, n): [buf.append(((x >> s) & 255).astype(np.uint8).tobytes()) for s in range(0, 8 * n, 8)]
    pos = np.concatenate([zz(np.diff(q, axis=0, prepend=0)) for q in P])
    for k in range(3): plans(pos[:, k], 3)
    n = np.concatenate([zz((np.diff(x.astype(np.int64) >> (4 if f_ else 0), axis=0, prepend=0) + 128) % 256 - 128) for x, f_ in zip(NN, FI)]); plans(n[:, 0], 1); plans(n[:, 1], 1); b_ = [(x & 15) for x, f_ in zip(NN, FI) if f_]; b_ = np.concatenate(b_) if b_ else np.zeros((0, 2), int); buf.append((b_[:, 0] | b_[:, 1] << 4).astype(np.uint8).tobytes())
    idx = np.concatenate([zz(np.diff(i, prepend=0)) for i in I]); plans(idx, 3); na = sum(len(a) for a, _ in AO)
    for k in (0, 1): plans(np.concatenate([zz(np.diff(a[k].astype(np.int64), prepend=0)) for a in AO]), 1)
    raw = b''.join(buf); gz = gzip.compress(raw, 9); b64 = base64.b64encode(gz); k = -(-len(b64) // MORCEAU)   # texte : servi partout, contrairement à un .bin
    for i in range(k): open(f'{out}/{nom}{f"_{i + 1}" if i else ""}.txt', 'wb').write(b64[i * len(b64) // k:(i + 1) * len(b64) // k])
    json.dump(dict(v=len(pos), i=len(idx), o=na, f=len(b_), octets=len(b64), n=k, sol=occlusion.ARG['cadre'], parts=head), open(f'{out}/{nom}.json', 'w'), separators=(',', ':'))
    return head, tris, len(pos), gz
def export(out, only=None):
    """geometrie.txt : plans d'octets (positions, normales, index, occlusion) compressés ; geometrie.json : découpage par pièce."""
    import occlusion; from PIL import Image
    os.makedirs(out, exist_ok=True); preparer(); L = []; ids = [i for i in ORDER if not only or only(PARTS[i])]
    for id in ids:      # maillages en place, pièces symétriques comprises
        p = PARTS[id]; r = p.get('ref'); src = PARTS[r[0]] if r else p; S = np.array([1, r[1], 1.]) if r else 1.; t = np.array(r[2], float) if r else 0.
        for j, (mat, v, n, f) in enumerate(src['fini']): L.append(((id, j), v * S + t, _deoct(n) * S, f, mat in occlusion.VITRES, mat not in occlusion.VITRES and not id.startswith(('capot', 'logo_capot'))))
    ao, sol = occlusion.cuire(L); h, w = sol.shape; bord = np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]) / h, np.minimum(np.arange(w), np.arange(w)[::-1]) / w); Image.fromarray(np.uint8(255 * (1 - sol) * np.clip(bord / .22, 0, 1) ** 1.3)).save(f'{out}/../decor/ombre_sol.png', optimize=True)
    if not only:
        from asseoir import asseoir
        for (p_, n_), k_ in asseoir(PARTS, BOLTS).items(): print('   sans appui :', p_, n_, k_)
    for b in BOLTS:
        if b['p'] in PARTS: b['ao'] = None
    vis = [b for b in BOLTS if 'ao' in b]
    if vis: q = occlusion.calcul(occlusion.SC['tout'], np.array([np.add(b['o'], np.multiply(b['a'], b['d'] * 1.1 + 1)) for b in vis]), np.array([b['a'] for b in vis], float), 128, z0=0.); [b.update(ao=int(round(float(x) * 99))) for b, x in zip(vis, q)]
    head, tris, nv, gz = ecrire(out, 'geometrie', ids, {id: PARTS[id].get('fini') for id in ids}, ao)
    if not only: fl, al = alleger(ids, ao); _, tl, _, gl = ecrire(out, 'geometrie_legere', ids, fl, al); print(f'version allégée : {tl} triangles, {len(gl)/1e6:.2f} Mo')
    meta(out, {h['id'] for h in head})
    print(f'{len(head)} pièces, {tris} triangles, {nv} sommets, {len(BOLTS)} fixations, {len(gz)/1e6:.2f} Mo'); return head

FINES = ('peinture', 'miroir', 'verre', 'chrome', 'reflecteur', 'jante', 'laque_noire', 'rouge', 'ambre', 'ecran', 'alu_poli', 'logo', 'blanc_optique', 'ampoule', 'catadioptre', 'enjoliveur')
def fine(mat): return mat.startswith('verre') or mat in FINES
CLES = ('nom', 'en', 'asm', 'out', 'cfg', 'fig', 'it', 'mv', 'cin')
def _net(v):
    """Valeurs JSON propres : flottants arrondis, tableaux numpy convertis."""
    if isinstance(v, dict): return {k: _net(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)): return [_net(x) for x in v]
    if isinstance(v, (float, np.floating)): v = round(float(v), 4); return int(v) if v == int(v) else v
    if isinstance(v, np.integer): return int(v)
    return v
def meta(out, ids):
    """pieces.json : fiches des pièces et boulonnerie (groupes d'éléments identiques + positions)."""
    pcs = []
    for id in ORDER:
        if id in ids: p = PARTS[id]; pcs.append(dict(id=id, **{k: _net(p[k]) for k in CLES if p.get(k) not in (None, '', [])}))
    G, L = {}, []
    for b in BOLTS:
        if b['p'] not in PARTS: raise KeyError('fixation orpheline : ' + b['p'])
        if b['p'] not in ids: continue
        k = (b['p'], b['k'], b['d'], b['L'], b['t'], b['n'], b['s']); G.setdefault(k, []).append([*b['o'], *b['a'], b.get('ao', 99)])
    for (p, k, d, l, t, n, s), pos in G.items(): L.append({q: v for q, v in dict(p=p, k=k, d=_net(d), L=_net(l), t=_net(t), n=n, s=s, pos=_net(pos)).items() if v is not None and v != ''})
    json.dump(dict(pieces=pcs, fixations=L), open(f'{out}/pieces.json', 'w'), separators=(',', ':'), ensure_ascii=False)
