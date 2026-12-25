"""Registre des pièces et de la boulonnerie, export compact (gzip en base64) + JSON."""
import numpy as np, json, gzip, os, base64
from kit import finish, mirror, A
PARTS, ORDER, BOLTS = {}, [], []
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
    g = {}
    for m, x in geo.items():
        if isinstance(x, list):
            from kit import join
            x = join(*x)
        if x is not None and len(x[1]): g[m] = _tm(x)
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
    return np.round(np.c_[xx, yy] * 127).astype(np.int8)
def _reorder(V, N, F):
    """Sommets dans l'ordre de première utilisation (compression)."""
    u, first = np.unique(F.reshape(-1), return_index=True); o = u[np.argsort(first)]; r = np.empty(len(V), int); r[o] = np.arange(len(o)); return V[o], N[o], r[F]
def preparer():
    """Calcule normales et découpe des maillages (étape coûteuse, faite dans chaque processus)."""
    for id in ORDER:
        p = PARTS[id]
        if p.get('ref') or 'fini' in p: continue
        fini = []
        for mat, m in p['geo'].items():
            V, N, F = finish(m, p.get('ang', 38)); c = V[F].mean(1); F = F[np.lexsort(np.floor((c - V.min(0)) / 60).astype(int).T)] if len(F) > 3000 else F
            for s in range(0, len(F), 40000):
                v, n, f = _reorder(V, N, F[s:s + 40000])
                if len(v) > 65535: raise ValueError(id)
                fini.append((mat, v.astype(np.float32), _oct(n), f.astype(np.int32)))
        p['fini'] = fini; p['geo'] = None
def export(out, only=None):
    os.makedirs(out, exist_ok=True); head = []; P, NN, I = [], [], []; tris = 0; preparer(); BB = {}
    for id in ORDER:
        p = PARTS[id]
        if only and not only(p): continue
        prims = []; lo = np.full(3, 1e9); hi = -lo
        if p.get('ref'):
            src, my, t = p['ref']; bb = BB[src]; y0, y1 = sorted((bb[1] * my, bb[4] * my)); t = [round(float(v), 1) for v in t]
            head.append(dict(id=id, ref=src, my=my, t=t, bb=[round(v) for v in (bb[0] + t[0], y0 + t[1], bb[2] + t[2], bb[3] + t[0], y1 + t[1], bb[5] + t[2])])); continue
        for mat, v, n, f in p['fini']:
            a, b = v.min(0).astype(float), v.max(0).astype(float); e = np.maximum(b - a, 1e-3); q = np.round((v - a) / e * 65535).astype(np.int64); lo = np.minimum(lo, a); hi = np.maximum(hi, b)
            P.append(q); NN.append(n); I.append(f.reshape(-1).astype(np.int64)); prims.append([mat, len(v), len(f) * 3, *[round(float(x), 2) for x in a], *[round(float(x), 3) for x in e]]); tris += len(f)
        BB[id] = [float(x) for x in (*lo, *hi)]; head.append(dict(id=id, pr=prims, bb=[round(x) for x in BB[id]]))
    buf = bytearray()
    def zz(d): return ((d << 1) ^ (d >> 63)).astype(np.uint32)
    pos = np.concatenate([zz(np.diff(q, axis=0, prepend=0)) for q in P]); 
    for k in range(3):
        for s in (0, 8, 16): buf += ((pos[:, k] >> s) & 255).astype(np.uint8).tobytes()
    n = np.concatenate(NN); buf += n[:, 0].tobytes() + n[:, 1].tobytes()
    idx = np.concatenate([zz(np.diff(i, prepend=0)) for i in I])
    for s in (0, 8, 16): buf += ((idx >> s) & 255).astype(np.uint8).tobytes()
    raw = bytes(buf); gz = gzip.compress(raw, 9); open(f'{out}/geometrie.txt', 'wb').write(base64.b64encode(gz))   # texte : servi partout, contrairement à un .bin
    json.dump(dict(v=len(pos), i=len(idx), octets=4 * ((len(gz) + 2) // 3), parts=head), open(f'{out}/geometrie.json', 'w'), separators=(',', ':'))
    from asseoir import asseoir
    if not only:
        for (p_, n_), k_ in asseoir(PARTS, BOLTS).items(): print('   sans appui :', p_, n_, k_)
    meta(out, {h['id'] for h in head})
    print(f'{len(head)} pièces, {tris} triangles, {len(pos)} sommets, {len(BOLTS)} fixations, {len(gz)/1e6:.2f} Mo'); return head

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
        k = (b['p'], b['k'], b['d'], b['L'], b['t'], b['n'], b['s']); G.setdefault(k, []).append([*b['o'], *b['a']])
    for (p, k, d, l, t, n, s), pos in G.items(): L.append({q: v for q, v in dict(p=p, k=k, d=_net(d), L=_net(l), t=_net(t), n=n, s=s, pos=_net(pos)).items() if v is not None and v != ''})
    json.dump(dict(pieces=pcs, fixations=L), open(f'{out}/pieces.json', 'w'), separators=(',', ':'), ensure_ascii=False)
