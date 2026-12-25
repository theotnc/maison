"""python3 genere.py <sortie> module1 module2 … : génère les modules en parallèle (cache par empreinte des sources) puis exporte."""
import sys, time, importlib, hashlib, pickle, os, re, tempfile
from concurrent.futures import ProcessPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__)); CACHE = os.environ.get('JEEP_CACHE') or os.path.join(tempfile.gettempdir(), 'jeep_cache')
MODULES = ['carrosserie', 'carrosserie2', 'caisse', 'trains', 'moteur25', 'transmission', 'peripheriques', 'baie', 'compartiment', 'sellerie', 'planche', 'habitacle']
FINS = dict(caisse=(.8, 2.), trains=(.72, 2.4), moteur25=(.72, 2.4), transmission=(.75, 2.2), peripheriques=(.74, 2.3), baie=(.7, 2.4))
REFLETS = dict(carrosserie=1.5, carrosserie2=1.5)   # tôles brillantes : finesse des reflets
def deps(m, vu=None):
    vu = vu if vu is not None else set()
    if m in vu or not os.path.exists(f'{ICI}/{m}.py'): return vu
    vu.add(m)
    for x in re.findall(r'^\s*(?:from (\w+) import|import ([\w, ]+))', open(f'{ICI}/{m}.py').read(), re.M):
        for y in re.findall(r'\w+', x[0] or x[1]): deps(y, vu)
    return vu
def un(m):
    h = hashlib.sha1(repr((FINS.get(m), REFLETS.get(m))).encode() + b''.join(open(f'{ICI}/{d}.py', 'rb').read() for d in sorted(deps(m)))).hexdigest()[:16]; f = f'{CACHE}/{m}-{h}.pkl'
    if os.path.exists(f): return pickle.load(open(f, 'rb')) + (0.,)
    import reg, kit; kit.MOULE = FINS.get(m, (1., 1.)); kit.REFLET[0] = REFLETS.get(m, 0.); t = time.time(); reg.PARTS.clear(); reg.ORDER.clear(); reg.BOLTS.clear(); reg.OMIS.clear(); reg.repere(); importlib.import_module(m).build(); reg.preparer(); r = ([reg.PARTS[i] for i in reg.ORDER], [b for b in reg.BOLTS if b['p'] not in reg.OMIS])
    os.makedirs(CACHE, exist_ok=True); pickle.dump(r, open(f, 'wb')); return r + (time.time() - t,)
def main(mods, out):
    import reg
    with ProcessPoolExecutor(min(len(mods), os.cpu_count())) as ex: R = list(ex.map(un, mods))
    for m, (ps, bs, dt) in zip(mods, R):
        for p in ps:
            if p['id'] in reg.PARTS: raise KeyError(p['id'])
            reg.PARTS[p['id']] = p; reg.ORDER.append(p['id'])
        reg.BOLTS.extend(bs)
        if dt: print(m, f'{dt:.1f}s', len(ps))
    return reg.export(out)
if __name__ == '__main__': main(sys.argv[2:] or MODULES, sys.argv[1])
