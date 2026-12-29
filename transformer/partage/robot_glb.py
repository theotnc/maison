"""GLB du robot : matières simples (couleur, métal, rugosité), creux assombris, squelette et transformation. robot_glb.py source.blend sortie.glb"""
import bpy, sys, time, os, numpy as np
T = time.time(); dire = lambda *a: print('RG', *a, f'{time.time()-T:.0f} s', flush=True); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene; D = bpy.data
for m in D.materials:
    if not m.node_tree: continue
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); e = next((n for n in nt.nodes if n.type == 'EMISSION'), None); K = {}
    if b: K = {k: (tuple(b.inputs[k].default_value) if hasattr(b.inputs[k].default_value, '__len__') else b.inputs[k].default_value) for k in ('Base Color', 'Metallic', 'Roughness', 'Emission Color', 'Emission Strength', 'Alpha')}
    elif e: K = {'Base Color': (.9, .92, .95, 1), 'Metallic': 0., 'Roughness': .2, 'Emission Color': (1, .95, .85, 1), 'Emission Strength': .0, 'Alpha': .35}
    if not K: continue
    nt.nodes.clear(); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); s = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0], s.inputs[0])
    for k, v in K.items(): b.inputs[k].default_value = v
    b.inputs['Roughness'].default_value = min(1, max(.12 if m.name != 'miroir' else .03, K['Roughness']))
    if m.name in ('peinture', 'peinture_int', 'peinture_noire', 'carrosse'): b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat Roughness'].default_value = .12
for o in list(D.objects):
    if o.type in ('CAMERA', 'LIGHT'): D.objects.remove(o)
for me in D.meshes:
    a = me.color_attributes.get('patine')
    if not a: continue
    c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); t = .3 + .7 * np.clip(c[:, 0], 0, 1); a.data.foreach_set('color', np.c_[t, t, t, np.ones(len(t))].astype(np.float32).ravel()); a.name = 'Color'; me.color_attributes.active_color = a; me.color_attributes.render_color_index = me.color_attributes.active_color_index
sc.frame_start, sc.frame_end = 100, 551; sc.frame_set(551); dire('prêt')      # la voiture est arrêtée : la transformation se joue sur place
bpy.ops.export_scene.gltf(filepath=sys.argv[2], export_format='GLB', export_apply=False, export_yup=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_frame_range=True, export_anim_slide_to_zero=True, export_force_sampling=True, export_optimize_animation_size=True, export_rest_position_armature=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_def_bones=False, export_texcoords=False, export_extras=False, export_cameras=False, export_lights=False)
dire('glb', round(os.path.getsize(sys.argv[2]) / 1048576, 1), 'Mo')
