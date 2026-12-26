"""Image fixe en lancer de rayons (Cycles) à partir du fichier Blender du robot.

    python image_cycles.py robot.blend sortie.exr image vue largeur hauteur echantillons [studio.hdr]

Sort un EXR à passes (couleur, teinte, normale) ; debruite.py en fait un JPEG."""
import bpy, sys, time, math
from mathutils import Vector, Matrix
VUES = {'face': (0, .02, 0, 0, 4.49, 108, 3.6), 'trois': (34, .03, 0, 0, 4.48, 108, 3.6), 'trois_g': (-36, -.05, 0, 0, 4.48, 108, 3.6), 'regard': (22, .0, -.24, .01, 4.55, 185, 3.0), 'oeil': (26, .02, -.25, .098, 4.557, 300, 1.9), 'buste': (28, -.10, 0, 0, 4.15, 62, 6.0), 'entier': (30, -.02, 0, 0, 2.38, 72, 12.5)}
t0 = time.time(); blend, sortie, im, vue, l, h, ech = sys.argv[1:8]; hdr = sys.argv[8] if len(sys.argv) > 8 else None
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.frame_set(int(im)); print('ouvert', round(time.time() - t0), 's', flush=True)
sq = bpy.data.objects['Squelette']; M = sq.matrix_world @ sq.pose.bones['tete'].matrix @ sq.data.bones['tete'].matrix_local.inverted()      # repos -> pose
az, el, x, y, z, foc, dist = VUES[vue]; ent = vue == 'entier'
if ent: M = Matrix.Translation(((M @ Vector((-.1, 0, 4.4))).x, 0, 0))      # robot entier : repère du sol
a = math.radians(az); c = M @ Vector((x, y, z)); d = M.to_3x3() @ Vector((-math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
ca = bpy.data.cameras.new('Portrait'); o = bpy.data.objects.new('Portrait', ca); sc.collection.objects.link(o); p = c + d * dist; o.matrix_world = Matrix.Translation(p) @ (p - c).to_track_quat('Z', 'Y').to_matrix().to_4x4(); ca.lens = foc; ca.clip_start = .02; sc.camera = o
oe = M @ Vector((-.258, .098 if az >= 0 else -.098, 4.557)); ca.dof.use_dof = not ent; ca.dof.focus_distance = (oe - p).length; ca.dof.aperture_fstop = {'oeil': 11, 'regard': 8}.get(vue, 4.); ca.dof.aperture_blades = 7
# studio : grande boîte chaude, deux liserés froids derrière, réflecteur au sol, fond en dégradé
for ob in [ob for ob in bpy.data.objects if ob.type == 'LIGHT']: bpy.data.objects.remove(ob)
if 'Sol' in bpy.data.objects: bpy.data.objects['Sol'].visible_camera = ent
if ent:      # sol de studio sombre et satiné, qui se fond dans le décor avec la distance
    nt = bpy.data.materials['sol'].node_tree; N = lambda t: nt.nodes.new(t); li = nt.links.new; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.022, .025, .029, 1); b.inputs['Roughness'].default_value = .34; so = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    gp = N('ShaderNodeNewGeometry'); v = N('ShaderNodeVectorMath'); v.operation = 'DISTANCE'; v.inputs[1].default_value = (c.x, c.y, 0); li(gp.outputs['Position'], v.inputs[0]); f = N('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHERSTEP'; f.inputs['From Min'].default_value = 1.6; f.inputs['From Max'].default_value = 7.5; li(v.outputs['Value'], f.inputs['Value'])
    tr, mi = N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'); li(f.outputs[0], mi.inputs[0]); li(b.outputs[0], mi.inputs[1]); li(tr.outputs[0], mi.inputs[2]); li(mi.outputs[0], so.inputs['Surface'])
def boite(nom, az_, el_, r, lx, ly, e, col):
    if ent: r, lx, ly, e = r * 2.1, lx * 2., ly * 1.7, e * 4.6      # tout le studio grandit avec le sujet
    a_, h_ = math.radians(az_), math.radians(el_); q = c + Vector((-math.cos(a_) * math.cos(h_), math.sin(a_) * math.cos(h_), math.sin(h_))) * r; L = bpy.data.lights.new(nom, 'AREA'); L.shape = 'RECTANGLE'; L.size, L.size_y = lx, ly; L.energy = e; L.color = col; b = bpy.data.objects.new(nom, L); b.location = q; b.rotation_euler = (c - q).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(b); b.visible_camera = False
boite('Clé', -48, 38, 4.2, 2.2, 2.6, 620, (1., .93, .84)); boite('Débouchage', 62, 12, 5., 1.2, 3.4, 200, (.80, .89, 1.)); boite('Liseré gauche', -142, 24, 4.4, .6, 3.4, 330, (.70, .84, 1.)); boite('Liseré droit', 138, 30, 4.4, .6, 3.4, 330, (1., .86, .70)); boite('Zénith', 180, 80, 4., 2.4, 1.2, 260, (1., 1., 1.)); boite('Sol', 0, -42, 4.5, 3., 1.4, 90, (.86, .92, 1.))
w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new(t); li = nt.links.new; sor = N('ShaderNodeOutputWorld'); mx = N('ShaderNodeMixShader'); lp = N('ShaderNodeLightPath'); b1, b2 = N('ShaderNodeBackground'), N('ShaderNodeBackground'); li(lp.outputs['Is Camera Ray'], mx.inputs[0]); li(b1.outputs[0], mx.inputs[1]); li(b2.outputs[0], mx.inputs[2]); li(mx.outputs[0], sor.inputs[0])
if hdr: e = N('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(hdr); tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(110)); li(tc.outputs['Generated'], mp.inputs[0]); li(mp.outputs[0], e.inputs[0]); li(e.outputs[0], b1.inputs[0])
else: b1.inputs[0].default_value = (.32, .36, .42, 1)
b1.inputs[1].default_value = .55; tc = N('ShaderNodeTexCoord'); m2 = N('ShaderNodeMapping'); m2.inputs['Location'].default_value = (-.5, -.52, 0); li(tc.outputs['Window'], m2.inputs[0]); le = N('ShaderNodeVectorMath'); le.operation = 'LENGTH'; li(m2.outputs[0], le.inputs[0]); ra = N('ShaderNodeValToRGB'); li(le.outputs['Value'], ra.inputs[0]); ra.color_ramp.elements[0].color = (.085, .098, .115, 1); ra.color_ramp.elements[1].color = (.007, .008, .010, 1); ra.color_ramp.elements[1].position = .72; ra.color_ramp.interpolation = 'EASE'; li(ra.outputs[0], b2.inputs[0])
for n, f in (('oeil', 1.6), ('pupille', 7.)):
    m = bpy.data.materials.get(n)
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = f
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(ech); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = False; cy.max_bounces = 8; cy.glossy_bounces = 5; cy.diffuse_bounces = 3; cy.transmission_bounces = 6; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = .5
vl = bpy.context.view_layer; vl.cycles.denoising_store_passes = True; vl.use_pass_normal = True; vl.use_pass_diffuse_color = True; vl.use_pass_glossy_color = True
r.resolution_x, r.resolution_y, r.resolution_percentage = int(l), int(h), 100; r.threads_mode = 'FIXED'; r.threads = 3; r.use_persistent_data = False
s = r.image_settings
try: s.media_type = 'MULTI_LAYER_IMAGE'
except Exception as x: print(x)
s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; r.filepath = sortie; bpy.ops.render.render(write_still=True); print('rendu', round(time.time() - t0), 's', flush=True)
