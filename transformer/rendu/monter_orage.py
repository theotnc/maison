"""Monte le film « après l'orage » sur l'export : python monter_orage.py film.blend sortie.blend dossier_tex ciel.exr orage.json [--ech_ciel=.35] [--az=-17] [--face=.6] [--appoint=8] [--cle=62] [--cle_ecart=32] [--cle_haut=5] [--banc=1.25] [--filet=1.3] [--pluie=1] [--degats=dossier de outils/carte_degats.py]

film.blend vient de exporter_robot_blend.py --film=ras.json ; ciel.exr est l'HDRI multiplié par ech_ciel (pour que le soleil tienne en demi-précision) ; orage.json vient de plans.py."""
import bpy, json, math, os, sys, time, numpy as np
from mathutils import Matrix, Vector
R = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [R, os.path.join(R, '..')]; import decor_orage as d, matieres_blender as mb
o = dict(a[2:].split('=') for a in sys.argv[1:] if a[:2] == '--'); src, s, tex, exr, js = [a for a in sys.argv[1:] if a[:2] != '--']; t = time.time(); bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; J = json.load(open(js)); T_ = J[0]['_']; nv = T_.get('niveau', 1.); J = J[1:]; assert len(J) == sc.frame_end; az = float(o.get('az', T_.get('az', -17.))); d.patiner(bpy); mb.abimer(bpy, o['degats'], float(o.get('force_degats', 1))) if 'degats' in o else None; d.mouiller(bpy, mb); d.perler(bpy) if o.get('pluie', '1') == '1' else None
cote = abs(az) > 60      # soleil de côté : le renfort devient la lumière principale, de trois quarts avant, moins orangée ; le ciel derrière la caméra est presque éteint pour garder une vraie ombre
haut = float(o.get('cle_haut', T_.get('cle', {}).get('haut', 5))); az_cle = az + math.copysign(float(o.get('cle_ecart', 32)), az)
k = 1 / float(o.get('ech_ciel', .35)); ec = nv if nv > .9 else nv * float(o.get('eclaire', 1.5)); d.monter(tex, exr, J, az, ec * k, float(o.get('face', .25 if cote else .75)), o.get('pluie', '1') == '1', nv * k, o.get('ville'), float(o.get('projo', 1)))      # le ciel vu s'assombrit plus que celui qui éclaire : le robot reste lisible
d.appoint(az_cle, float(o.get('cle', 62)) * ec, 1.2, haut, d.teinte_soleil(haut)) if cote else d.appoint(*((az + 3, float(o.get('appoint', 9)) * ec, 1.2, 15.) if o.get('ville') else (az - 13, float(o.get('appoint', 9)) * ec)));      # en ville, le renfort passe par l'axe de l'avenue, au-dessus des toits
d.reflecteurs(float(o.get('reflecteurs', 1)), int(math.copysign(1, az)) if cote else 0, float(o.get('banc', 1.25)), float(o.get('filet', 1.3)), az_cle, haut)
for n, c, f in (('ambre', (1., .33, .03, 1), 1.6), ('rouge', (1., .02, .01, 1), 3.)):      # feux de position allumés
    if n in bpy.data.materials: e = bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs; e['Emission Color'].default_value = c; e['Emission Strength'].default_value = f
w = sc.world.mist_settings; w.start, w.depth, w.falloff = 0, 900, 'LINEAR'
ca = sc.camera; ca.animation_data_clear(); ca.data.animation_data_clear(); ca.data.clip_start, ca.data.clip_end = .02, 3000; sur = T_.get('surcadre', 1.); ca.data.sensor_height = 24. * sur; ca.data.dof.use_dof = True; b = lambda v: Vector((v[0], -v[2], v[1]))
nt = bpy.data.materials['phare'].node_tree; nt.animation_data_clear(); en = nt.nodes['Allumage'].inputs[1]
for i, e in enumerate(J):
    p, c = b(e['cam']['p']), b(e['cam']['c']); ca.location = p; ca.rotation_quaternion = (c - p).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(e['cam']['r']), 4, 'Z').to_quaternion(); ca.data.lens = 12. * sur / math.tan(math.radians(e['cam']['f']) / 2); ca.data.dof.focus_distance = e['mise']; ca.data.dof.aperture_fstop = e['ouv']; en.default_value = e['phares'] * 3; f = i + 1
    ca.keyframe_insert('location', frame=f); ca.keyframe_insert('rotation_quaternion', frame=f); ca.data.keyframe_insert('lens', frame=f); ca.data.dof.keyframe_insert('focus_distance', frame=f); ca.data.dof.keyframe_insert('aperture_fstop', frame=f); en.keyframe_insert('default_value', frame=f)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(s), compress=False); print('orage', round(time.time() - t), 's', flush=True)
