"""Rendu Blender des bannières : la maison d'exemple, moitié fil de fer, moitié photo.
blender -b -P rendu_banniere.py -- modele.glb sortie.png largeur hauteur [ex ey ez  cx cy cz  focale  coupe]"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
glb, out, W, H = a[0], a[1], int(a[2]), int(a[3])
n = [float(v) for v in a[4:]] or [-8.5, -18.5, 6.8, 0.3, -0.4, 1.5, 28, -1.5]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
S = bpy.context.scene
obs = [o for o in S.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.join(); photo = bpy.context.object
fil = photo.copy(); fil.data = photo.data.copy(); S.collection.objects.link(fil)
fil.data.materials.clear()
bpy.context.view_layer.objects.active = fil
w = fil.modifiers.new("s", "WELD"); w.merge_threshold = 0.002
d = fil.modifiers.new("d", "DECIMATE"); d.ratio = 0.05
BIAIS, COUPE = 0.28, n[7]          # plan de balayage légèrement incliné

def commun(N, L):
    """distance signée au plan de balayage, et fondu vers les bords du jardin"""
    g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], s.inputs[0])
    m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY_ADD"; L.new(s.outputs[1], m.inputs[0]); m.inputs[1].default_value = BIAIS; L.new(s.outputs[0], m.inputs[2])
    k = N.new("ShaderNodeMath"); k.operation = "SUBTRACT"; L.new(m.outputs[0], k.inputs[0]); k.inputs[1].default_value = COUPE
    c = N.new("ShaderNodeCombineXYZ"); L.new(s.outputs[0], c.inputs[0]); L.new(s.outputs[1], c.inputs[1])
    r = N.new("ShaderNodeVectorMath"); r.operation = "LENGTH"; L.new(c.outputs[0], r.inputs[0])
    f = N.new("ShaderNodeMapRange"); L.new(r.outputs["Value"], f.inputs[0]); f.interpolation_type = "SMOOTHSTEP"
    f.inputs[1].default_value = 8.5; f.inputs[2].default_value = 14.5; f.inputs[3].default_value = 1; f.inputs[4].default_value = 0
    # On efface l'arbre du premier plan, à gauche, qui masquerait la maison.
    z = N.new("ShaderNodeMath"); z.operation = "GREATER_THAN"; L.new(s.outputs[2], z.inputs[0]); z.inputs[1].default_value = .3
    y = N.new("ShaderNodeMath"); y.operation = "LESS_THAN"; L.new(s.outputs[1], y.inputs[0]); y.inputs[1].default_value = -7.6
    e = N.new("ShaderNodeMath"); e.operation = "MULTIPLY"; L.new(z.outputs[0], e.inputs[0]); L.new(y.outputs[0], e.inputs[1])
    q = N.new("ShaderNodeMath"); q.operation = "LESS_THAN"; L.new(s.outputs[0], q.inputs[0]); q.inputs[1].default_value = -3.2
    t = N.new("ShaderNodeMath"); t.operation = "MULTIPLY"; L.new(e.outputs[0], t.inputs[0]); L.new(q.outputs[0], t.inputs[1]); e = t
    v = N.new("ShaderNodeMath"); v.operation = "SUBTRACT"; v.use_clamp = True; L.new(f.outputs[0], v.inputs[0]); L.new(e.outputs[0], v.inputs[1])
    return k.outputs[0], v.outputs[0], g

def lisse(N, L, v, a0, a1, b0, b1):
    f = N.new("ShaderNodeMapRange"); f.interpolation_type = "SMOOTHSTEP"; L.new(v, f.inputs[0])
    for i, x in enumerate((a0, a1, b0, b1)): f.inputs[1 + i].default_value = x
    return f.outputs[0]

def matiere(mat, image=None):
    mat.use_nodes = True; N, L = mat.node_tree.nodes, mat.node_tree.links; N.clear()
    d, fondu, g = commun(N, L); em = N.new("ShaderNodeEmission"); tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); o = N.new("ShaderNodeOutputMaterial")
    al = N.new("ShaderNodeMath"); al.operation = "MULTIPLY"; L.new(fondu, al.inputs[0])
    c = N.new("ShaderNodeMix"); c.data_type = "RGBA"
    if image:
        t = N.new("ShaderNodeTexImage"); t.image = image; L.new(t.outputs[0], c.inputs[6]); c.inputs[7].default_value = (1, .86, .58, 1)
        L.new(lisse(N, L, d, 0, .16, .97, 0), c.inputs[0]); L.new(lisse(N, L, d, -.004, 0, 0, 1), al.inputs[1])
    else:
        w = N.new("ShaderNodeWireframe"); w.use_pixel_size = True; w.inputs[0].default_value = 1.7 * W / 3840
        dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; L.new(g.outputs["Normal"], dot.inputs[0]); dot.inputs[1].default_value = (-.35, -.62, .70)
        b = N.new("ShaderNodeMix"); b.data_type = "RGBA"; L.new(lisse(N, L, dot.outputs["Value"], -.6, 1, 0, 1), b.inputs[0])
        b.inputs[6].default_value = (.006, .015, .020, 1); b.inputs[7].default_value = (.028, .066, .080, 1); L.new(b.outputs[2], c.inputs[6]); c.inputs[7].default_value = (.20, .46, .52, 1); L.new(w.outputs[0], c.inputs[0])
        L.new(lisse(N, L, d, -.004, 0, 1, 0), al.inputs[1])
    # Second passage : le faisceau seul, pour le halo.
    p = N.new("ShaderNodeMix"); p.data_type = "RGBA"; p.name = "passage"; p.inputs[0].default_value = 0; L.new(c.outputs[2], p.inputs[6])
    if image: L.new(lisse(N, L, d, 0, .16, 1, 0), p.inputs[7])
    else: p.inputs[7].default_value = (0, 0, 0, 1)
    L.new(p.outputs[2], em.inputs[0]); L.new(al.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])

for m in photo.data.materials:
    im = next((x.image for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image), None); matiere(m, im)
mf = bpy.data.materials.new("fil"); matiere(mf); fil.data.materials.append(mf)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam
cam.location = n[0:3]; cam.rotation_euler = (Vector(n[3:6]) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = n[6]; cam.data.clip_start = 8
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 12; S.cycles.use_denoising = False; S.cycles.max_bounces = 0; S.cycles.transparent_max_bounces = 24
S.render.film_transparent = True; S.view_settings.view_transform = "Standard"
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = W, H, 100
S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.filepath = out
bpy.ops.render.render(write_still=True)
for m in bpy.data.materials:
    if m.use_nodes and "passage" in m.node_tree.nodes: m.node_tree.nodes["passage"].inputs[0].default_value = 1
S.cycles.samples = 4; S.render.resolution_percentage = 50; S.render.filepath = out.replace(".png", "-halo.png")
bpy.ops.render.render(write_still=True)
