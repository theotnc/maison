"""Studio de prise de vue et réglages Cycles, communs aux images fixes et au film."""
import bpy, math
from mathutils import Vector


def degrade(nt):
    """Fond de studio : dégradé sombre, calé sur l'image."""
    N = nt.nodes.new; li = nt.links.new; tc = N('ShaderNodeTexCoord'); m = N('ShaderNodeMapping'); m.inputs['Location'].default_value = (-.5, -.52, 0); li(tc.outputs['Window'], m.inputs[0]); le = N('ShaderNodeVectorMath'); le.operation = 'LENGTH'; li(m.outputs[0], le.inputs[0]); ra = N('ShaderNodeValToRGB'); li(le.outputs['Value'], ra.inputs[0]); c = ra.color_ramp; c.elements[0].color = (.085, .098, .115, 1); c.elements[1].color = (.007, .008, .010, 1); c.elements[1].position = .72; c.interpolation = 'EASE'; return ra.outputs[0]


def studio(c, ent, hdr=None, sol=(1.6, 7.5)):
    """Boîtes à lumière autour du point c, reflets d'un vrai studio (HDRI Poly Haven), fond en dégradé ; ent : sujet entier, posé au sol."""
    sc = bpy.context.scene
    # studio : grande boîte chaude, deux liserés froids derrière, réflecteur au sol, fond en dégradé
    for ob in [ob for ob in bpy.data.objects if ob.type == 'LIGHT']: bpy.data.objects.remove(ob)
    if 'Sol' in bpy.data.objects: bpy.data.objects['Sol'].visible_camera = ent
    if ent:      # sol de studio sombre et satiné, qui se fond dans le décor avec la distance
        nt = bpy.data.materials['sol'].node_tree; N = lambda t: nt.nodes.new(t); li = nt.links.new; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.013, .015, .018, 1); b.inputs['Roughness'].default_value = .30; b.inputs['Specular IOR Level'].default_value = .38; so = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        gp = N('ShaderNodeNewGeometry'); v = N('ShaderNodeVectorMath'); v.operation = 'DISTANCE'; v.inputs[1].default_value = (c.x, c.y, 0); li(gp.outputs['Position'], v.inputs[0]); f = N('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHERSTEP'; f.inputs['From Min'].default_value, f.inputs['From Max'].default_value = sol; li(v.outputs['Value'], f.inputs['Value'])
        lp, no, em, mi = N('ShaderNodeLightPath'), N('ShaderNodeMath'), N('ShaderNodeEmission'), N('ShaderNodeMixShader'); no.operation = 'MULTIPLY'; li(f.outputs[0], no.inputs[0]); li(lp.outputs['Is Camera Ray'], no.inputs[1]); li(degrade(nt), em.inputs['Color'])      # au loin, le sol prend exactement la teinte du fond
        li(no.outputs[0], mi.inputs[0]); li(b.outputs[0], mi.inputs[1]); li(em.outputs[0], mi.inputs[2]); li(mi.outputs[0], so.inputs['Surface'])
    def boite(nom, az_, el_, r, lx, ly, e, col):
        if ent: r, lx, ly, e = r * 2.1, lx * 2., ly * 1.7, e * 4.6      # tout le studio grandit avec le sujet
        a_, h_ = math.radians(az_), math.radians(el_); q = c + Vector((-math.cos(a_) * math.cos(h_), math.sin(a_) * math.cos(h_), math.sin(h_))) * r; L = bpy.data.lights.new(nom, 'AREA'); L.shape = 'RECTANGLE'; L.size, L.size_y = lx, ly; L.energy = e; L.color = col; b = bpy.data.objects.new(nom, L); b.location = q; b.rotation_euler = (c - q).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(b); b.visible_camera = False
    boite('Clé', -48, 38, 4.2, 2.2, 2.6, 620, (1., .93, .84)); boite('Débouchage', 62, 12, 5., 1.2, 3.4, 200, (.80, .89, 1.)); boite('Liseré gauche', -142, 24, 4.4, .6, 3.4, 330, (.70, .84, 1.)); boite('Liseré droit', 138, 30, 4.4, .6, 3.4, 330, (1., .86, .70)); boite('Zénith', 180, 80, 4., 2.4, 1.2, 260, (1., 1., 1.))
    if not ent: boite('Sol', 0, -42, 4.5, 3., 1.4, 90, (.86, .92, 1.))
    w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = lambda t: nt.nodes.new(t); li = nt.links.new; sor = N('ShaderNodeOutputWorld'); mx = N('ShaderNodeMixShader'); lp = N('ShaderNodeLightPath'); b1, b2 = N('ShaderNodeBackground'), N('ShaderNodeBackground'); li(lp.outputs['Is Camera Ray'], mx.inputs[0]); li(b1.outputs[0], mx.inputs[1]); li(b2.outputs[0], mx.inputs[2]); li(mx.outputs[0], sor.inputs[0])
    if hdr: e = N('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(hdr); tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(110)); li(tc.outputs['Generated'], mp.inputs[0]); li(mp.outputs[0], e.inputs[0]); li(e.outputs[0], b1.inputs[0])
    else: b1.inputs[0].default_value = (.32, .36, .42, 1)
    b1.inputs[1].default_value = .55; li(degrade(nt), b2.inputs[0])


def reglages(ech, seuil=.02, fils=3, film=False):
    """Lancer de rayons au processeur ; passes de débruitage gardées dans l'image."""
    sc = bpy.context.scene
    r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = ech; cy.use_adaptive_sampling = True; cy.adaptive_threshold = seuil; cy.use_denoising = False; cy.max_bounces = 8; cy.glossy_bounces = 5; cy.diffuse_bounces = 3; cy.transmission_bounces = 6; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = .5
    vl = bpy.context.view_layer; vl.cycles.denoising_store_passes = True; vl.use_pass_normal = True; vl.use_pass_diffuse_color = not film; vl.use_pass_glossy_color = not film; vl.use_pass_vector = vl.use_pass_z = vl.use_pass_mist = film
    r.threads_mode = 'FIXED'; r.threads = fils; s = r.image_settings
    try: s.media_type = 'MULTI_LAYER_IMAGE'
    except Exception as x: print(x)
    s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; return r, cy
