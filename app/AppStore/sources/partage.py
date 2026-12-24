"""Bannière avec texte pour le web et les réseaux (1200 × 630). Pas destinée à l'App Store."""
import os, subprocess, tempfile
I = os.path.dirname(os.path.abspath(__file__))
for l, t, s in (("fr", "Votre maison et votre jardin, en 3D", "Scan LiDAR pour iPad Pro · FBX, OBJ, plans, vidéo"), ("en", "Your house and garden, in 3D", "LiDAR scanning for iPad Pro · FBX, OBJ, plans, video")):
    p = os.path.join(tempfile.gettempdir(), f"partage-{l}.html")
    open(p, "w").write(f'''<meta charset="utf-8"><style>*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;overflow:hidden;position:relative;background:url(file://{I}/../banniere/entete-3840x1646.png) 62% 50%/auto 118%;font-family:'Inter Display','Inter',sans-serif;color:#F6F1E6}}
.v{{position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,17,21,.94) 6%,rgba(9,17,21,.55) 34%,rgba(9,17,21,0) 58%)}}.t{{position:absolute;left:56px;right:56px;bottom:46px;display:flex;gap:28px;align-items:center}}
img{{width:128px;border-radius:29px;box-shadow:0 10px 30px rgba(0,0,0,.5)}}h1{{font-size:54px;line-height:1.06;font-weight:800;letter-spacing:-1.3px}}p{{font:500 25px 'Inter',sans-serif;color:#C6D6DA;margin-top:12px}}</style><div class="v"></div><div class="t"><img src="file://{I}/../../icone.png"><div><h1>{t}</h1><p>{s}</p></div></div>''')
    subprocess.run(["node", I + "/rendre.js", p, f"{I}/../banniere/partage-{l}-1200x630.png", "1200", "630"], check=True)
