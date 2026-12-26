# trames.py [plans...] : écrit les matrices et réglages de chaque plan
import sys, json, os; ICI = os.path.dirname(os.path.abspath(__file__)); D = ICI + '/../travail/'; sys.path[:0] = [ICI + '/..', ICI + '/../../generateur']; import animation as an, film; from concurrent.futures import ProcessPoolExecutor
an.ouvrir(D+'m/robot.json'); N=sys.argv[1:] or [p[0] for p in film.PLANS]
def f(n): return n, film.ecrire(n, D+'trames')
if __name__=='__main__':
    os.makedirs(D+'trames', exist_ok=True)
    json.dump(dict(tour=film.TOUR, dx=0, dz=0, toiles=film.TOILES, ciel=film.CIEL, bas=film.BAS, expo=film.EXPO, plans=film.REGL), open(D+'trames/reglages.json','w'))
    with ProcessPoolExecutor(4) as e: print(dict(e.map(f,N)))
