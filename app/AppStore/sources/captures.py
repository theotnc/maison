"""Met en page les captures de l'App Store (2752 × 2064, sans transparence).
captures.py <dossier captures fr> <dossier captures en> : écrit dans app/fastlane/screenshots/."""
import html, os, subprocess, sys, tempfile
from PIL import Image
ICI = os.path.dirname(os.path.abspath(__file__)); SORTIE = os.path.join(ICI, "../../fastlane/screenshots")
T = [  # fichier, fond, titre et sous-titre par langue
    ("scan", "nuit", ("Marchez, la maison apparaît", "Les hachures montrent en direct ce qu'il reste à scanner."), ("Walk, and the house appears", "Hatching shows live what is left to scan.")),
    ("modele", "ocre", ("Maison et jardin, à l'échelle", "Textures photo, sol à zéro, nord indiqué."), ("House and garden, to scale", "Photo textures, floor at zero, north marked.")),
    ("visite", "nuit", ("Entrez, comme si vous y étiez", "Une visite à hauteur d'yeux, pièce par pièce."), ("Step inside", "Walk through at eye level, room by room.")),
    ("mesure", "clair", ("Mesurez du bout du doigt", "Distances et notes restent accrochées au modèle."), ("Measure with a fingertip", "Distances and notes stay pinned to the model.")),
    ("coupe", "ocre", ("Soulevez le toit", "Coupez à n'importe quelle hauteur pour voir l'intérieur."), ("Lift off the roof", "Cut at any height to look inside.")),
    ("plan", "clair", ("Un plan coté de chaque niveau", "À exporter en SVG ou DXF, à l'échelle."), ("A dimensioned plan of every level", "Export to SVG or DXF, to scale.")),
    ("export", "nuit", ("FBX, OBJ, GLB, USDZ : tout est inclus", "Et un pack prêt à partager avec Claude."), ("FBX, OBJ, GLB, USDZ: all included", "Plus a pack ready to share with Claude.")),
    ("video", "ocre", ("Un film en 4K, sans montage", "Orbite, survol ou visite sur vos pas."), ("A 4K film, no editing needed", "Orbit, flyover or a walk in your own steps.")),
    ("nature", "clair", ("Murs, sols, toit, végétation : triés", "Chaque type de surface devient un objet séparé à l'export."), ("Walls, floors, roof, plants: sorted", "Each surface type exports as a separate object.")),
]
FOND = {"nuit": ("linear-gradient(170deg,#24404A,#0F1B21)", "#F6F1E6", "#A9C3C9"), "ocre": ("linear-gradient(170deg,#F2B45F,#D07C28)", "#1B1206", "#46300F"), "clair": ("linear-gradient(170deg,#F4F1EA,#DDD6C8)", "#1D2A31", "#56636A")}
CSS = """*{margin:0;box-sizing:border-box}body{width:1376px;height:1032px;overflow:hidden;font-family:'Inter Display','Inter',sans-serif;background:%s;text-align:center}
h1{font-size:62px;font-weight:800;letter-spacing:-1.6px;color:%s;padding-top:52px;line-height:1.08}p{font:500 28px 'Inter',sans-serif;color:%s;margin-top:14px}
.i{position:absolute;left:50%%;top:226px;transform:translateX(-50%%);width:1016px;padding:14px;background:#0b0f11;border-radius:44px;box-shadow:0 0 0 2px #5b666b,0 40px 90px rgba(0,0,0,.42)}img{display:block;width:100%%;border-radius:30px}"""


def main(dossiers):
    for l, (langue, d) in enumerate(zip(("fr-FR", "en-GB"), dossiers)):
        os.makedirs(f"{SORTIE}/{langue}", exist_ok=True); travaux = []
        for n, (f, fond, *t) in enumerate(T, 1):
            src = os.path.join(d, f + ".png")
            if not os.path.exists(src): print("absent", src); continue
            im = Image.open(src).convert("RGB")
            if im.height > im.width:  # le simulateur enregistre l'écran tenu en portrait
                im = im.rotate(90, expand=True)
            src = os.path.join(tempfile.gettempdir(), f"{langue}-{f}-droite.png"); im.save(src)
            titre, sous = t[l]; page = os.path.join(tempfile.gettempdir(), f"{langue}-{f}.html")
            open(page, "w").write(f'<meta charset="utf-8"><style>{CSS % FOND[fond]}</style><h1>{html.escape(titre)}</h1><p>{html.escape(sous)}</p><div class="i"><img src="file://{os.path.abspath(src)}"></div>')
            o = f"{SORTIE}/{langue}/{n:02d}-{f}.png"; travaux.append((o, subprocess.Popen(["node", ICI + "/rendre.js", page, o, "1376", "1032", "non", "2"])))
        for o, p in travaux:
            assert p.wait() == 0; im = Image.open(o).convert("RGB"); assert im.size == (2752, 2064); j = o[:-3] + "jpg"; im.save(j, quality=93, subsampling=0, optimize=True); os.remove(o); print(j[-40:], os.path.getsize(j) // 1000, "ko")


main(sys.argv[1:])
