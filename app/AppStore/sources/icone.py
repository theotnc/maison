"""Dessine le logo Moellon (SVG) : une maison en pierres, révélée par la ligne du scanner."""
import sys
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

TONS = ["#F0AE57", "#E79A3E", "#F5C27C", "#DB8A33", "#EFB468", "#E3A24B"]
MAISON = Polygon([(512, 132), (900, 480), (900, 872), (124, 872), (124, 480)])
SCAN = 512
# Joints : lits horizontaux légèrement irréguliers, puis joints verticaux décalés.
JOINTS = [[(60, 700), (420, 710), (640, 692), (960, 703)], [(60, 516), (380, 506), (600, 518), (960, 508)], [(200, 338), (500, 330), (800, 341)],
          [(364, 700), (378, 890)], [(652, 690), (638, 890)], [(280, 512), (264, 706)], [(522, 508), (536, 706)], [(764, 508), (750, 706)],
          [(398, 330), (386, 512)], [(628, 330), (644, 512)]]


def chemin(g):
    parts = []
    for p in getattr(g, "geoms", [g]):
        parts.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in p.exterior.coords) + "Z")
    return "".join(parts)


def pierres(joint=24, rayon=26):
    m = MAISON.difference(unary_union([LineString(j).buffer(joint / 2, cap_style=2) for j in JOINTS]))
    out = []
    for p in m.geoms:
        r = p.buffer(-rayon, join_style=2).buffer(rayon, quad_segs=12)
        if r.area > 2500:
            out.append(r)
    return sorted(out, key=lambda p: (round(p.centroid.y / 60), p.centroid.x))


def svg(variante="clair"):
    P = pierres()
    bas, haut = box(0, SCAN, 1024, 1024), box(0, 0, 1024, SCAN)
    gris = variante == "teintee"
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024"><defs>'
         '<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#24404A"/><stop offset="1" stop-color="#122027"/></linearGradient>'
         '<linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9FE3E6" stop-opacity="0"/><stop offset="1" stop-color="#9FE3E6" stop-opacity=".34"/></linearGradient></defs>']
    if variante == "clair":
        o.append('<rect width="1024" height="1024" fill="url(#f)"/>')
    trait = "#D9D9D9" if gris else "#9CC3CB"
    for i, p in enumerate(P):
        b, h = p.intersection(bas), p.intersection(haut)
        if p.centroid.y < SCAN:
            o.append(f'<path d="{chemin(p.buffer(-9))}" fill="{trait}" fill-opacity=".13" stroke="{trait}" stroke-width="18" stroke-linejoin="round" stroke-opacity="{".6" if gris else ".9"}"/>')
        elif not b.is_empty:
            t = ["#FFFFFF", "#E6E6E6", "#F4F4F4"][i % 3] if gris else TONS[(i * 5 + 1) % len(TONS)]
            o.append(f'<path d="{chemin(p)}" fill="{t}"/>')
    ligne = "#FFFFFF" if gris else "#FFF3DC"
    o.append(f'<rect x="0" y="{SCAN-120}" width="1024" height="120" fill="url(#h)"/>' if variante == "clair" else "")
    o.append(f'<rect x="52" y="{SCAN-11}" width="920" height="22" rx="11" fill="{ligne}"/></svg>')
    return "".join(o)


if __name__ == "__main__":
    for v in ("clair", "sombre", "teintee"):
        open(f"{sys.argv[1]}/icone-{v}.svg", "w").write(svg(v))
