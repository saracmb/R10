# Builds R10.blend from R10.glb (exported from the three.js viewer) with
# physically based Cycles materials, sun/sky, night lights, rejiband and cameras.
# NOTE (18-12): also run remove_bajantes.py after rebuilding.
# NOTE: after rebuilding, run tray_blender.py (galvanized tray) and floor_uniform.py (Sara 18-12).
# Run: Blender -b -P build_blend.py
import bpy, os, json, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
CX, CY, H = 20.94, 37.68, 2.5
def P(x, y, h):  # plan coords (m) -> Blender world
    return Vector((x - CX, CY - y, h))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'R10.glb'))
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.type == 'LIGHT':
        bpy.data.objects.remove(o)

# ---------------------------------------------------------------- helpers
def new_mat(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (300, 0)
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs

def hexc(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    lin = [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
    return (*lin, a)

def simple(name, col, rough=0.5, metal=0.0, **kw):
    m, nt, bs = new_mat(name)
    bs.inputs['Base Color'].default_value = hexc(col)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): bs.inputs[k].default_value = v
    return m

def node(nt, t, loc, **props):
    n = nt.nodes.new(t); n.location = loc
    for k, v in props.items(): setattr(n, k, v)
    return n

def wood(name, light, dark, axis='X', grain_scale=40.0, rough=0.45, coat=0.0, mapping_scale=(1, 1, 1)):
    """procedural wood: wave bands perpendicular to `axis` (object coordinates)."""
    m, nt, bs = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    mp = node(nt, 'ShaderNodeMapping', (-1200, 0)); mp.inputs['Scale'].default_value = mapping_scale
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    wv = node(nt, 'ShaderNodeTexWave', (-900, 100), wave_type='BANDS', bands_direction=axis, wave_profile='SIN')
    wv.inputs['Scale'].default_value = grain_scale; wv.inputs['Distortion'].default_value = 7
    wv.inputs['Detail'].default_value = 4; wv.inputs['Detail Scale'].default_value = 1.2
    nt.links.new(mp.outputs[0], wv.inputs[0])
    ns = node(nt, 'ShaderNodeTexNoise', (-900, -200)); ns.inputs['Scale'].default_value = 3; ns.inputs['Detail'].default_value = 6
    nt.links.new(mp.outputs[0], ns.inputs[0])
    mix = node(nt, 'ShaderNodeMath', (-650, 0), operation='MULTIPLY_ADD')
    nt.links.new(wv.outputs['Fac'], mix.inputs[0]); mix.inputs[1].default_value = 0.75; nt.links.new(ns.outputs['Fac'], mix.inputs[2])
    ramp = node(nt, 'ShaderNodeValToRGB', (-400, 0))
    ramp.color_ramp.elements[0].color = hexc(dark); ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].color = hexc(light); ramp.color_ramp.elements[1].position = 0.95
    nt.links.new(mix.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Coat Weight'].default_value = coat
    bp = node(nt, 'ShaderNodeBump', (0, -250)); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.001
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m, nt, bs, mp

def tiles(name, col, joint, w, h, rough=0.35, offset=0.0, noise_amt=0.06, coords='Object', vary=1.06):
    """tile grid via Brick texture; w/h in metres."""
    m, nt, bs = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    br = node(nt, 'ShaderNodeTexBrick', (-900, 0), offset=offset, offset_frequency=2, squash=1.0, squash_frequency=2)
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.0025
    br.inputs['Mortar Smooth'].default_value = 0.3
    br.inputs['Brick Width'].default_value = w; br.inputs['Row Height'].default_value = h
    br.inputs['Bias'].default_value = 0
    c1 = hexc(col); c2 = tuple(min(1, x*vary) for x in c1[:3]) + (1,)
    br.inputs['Color1'].default_value = c1; br.inputs['Color2'].default_value = c2
    br.inputs['Mortar'].default_value = hexc(joint)
    nt.links.new(tc.outputs[coords], br.inputs[0])
    ns = node(nt, 'ShaderNodeTexNoise', (-900, -300)); ns.inputs['Scale'].default_value = 1.5; ns.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs[coords], ns.inputs[0])
    ov = node(nt, 'ShaderNodeMix', (-500, 0), data_type='RGBA', blend_type='OVERLAY')
    ov.inputs['Factor'].default_value = noise_amt
    nt.links.new(br.outputs['Color'], ov.inputs['A']); nt.links.new(ns.outputs['Color'], ov.inputs['B'])
    nt.links.new(ov.outputs['Result'], bs.inputs['Base Color'])
    rr = node(nt, 'ShaderNodeMapRange', (-500, -300))
    nt.links.new(br.outputs['Fac'], rr.inputs[0]); rr.inputs['To Min'].default_value = rough; rr.inputs['To Max'].default_value = 0.8
    nt.links.new(rr.outputs[0], bs.inputs['Roughness'])
    bp = node(nt, 'ShaderNodeBump', (0, -300), invert=True); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    return m

def emission(name, col, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (400, 0)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = hexc(col); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0]); return m

def mat_of(o):
    return o.material_slots[0].material.name.split('.')[0] if o.material_slots and o.material_slots[0].material else ''

# ---------------------------------------------------------------- materials
M = {}
M['Floor'] = tiles('R10_Porcelanico_60x60', '#cdc9c1', '#a7a29a', 0.6, 0.6, rough=0.4, noise_amt=0.0, vary=1.0)  # uniform colour (Sara 18-12)
M['FloorRasilla'] = None  # built below
M['BathFloor'] = tiles('R10_Bano_30x30_antracita', '#3b3c3e', '#26272a', 0.3, 0.3, rough=0.4)
M['Wall'] = simple('R10_Pintura_blanca', '#f2f0ec', 0.85)
M['Pillar'] = simple('R10_Pilar_blanco', '#ecebe7', 0.8)
M['PillarF'] = simple('R10_Pilar_fachada_negro', '#151515', 0.55)
M['Mull'] = simple('R10_Aluminio_negro', '#1d1d1f', 0.3, 0.9)
M['Bath'] = simple('R10_Tabique_bano', '#f5f5f3', 0.6)
M['Ceil'] = simple('R10_Techo_forjado_blanco', '#f4f3f0', 0.9)
M['Ground'] = simple('R10_Exterior_acera', '#9d9a93', 0.9)
M['ACWhite'] = simple('R10_Split_blanco', '#f4f4f2', 0.35, **{'Coat Weight': 0.2})
M['BlindRail'] = simple('R10_Riel_cortina', '#ededeb', 0.4)
M['Lamp'] = simple('R10_Luminaria_cuerpo', '#efefef', 0.35)
M['LampFace'] = emission('R10_Luminaria_difusor', '#fff5e8', 0.0)
M['Led'] = emission('R10_Tira_LED', '#fff0dd', 0.0)
M['Emerg'] = emission('R10_Emergencia', '#f4fff4', 0.0)
M['Steel'] = simple('R10_Rejiband_galvanizado', '#b9bcbe', 0.38, 1.0)

# glass: thin-walled transmission (single planes)
g = simple('R10_Vidrio', '#eef4f2', 0.0, **{'Transmission Weight': 1.0, 'Thin Wall': True, 'IOR': 1.52})
M['Glass'] = g
# grey spandrel glass in front of the panels (outside face)
M['Spandrel'] = simple('R10_Vidrio_gris_spandrel', '#3f4346', 0.05, 0.0, **{'Coat Weight': 1.0, 'Coat Roughness': 0.02})

# vertical-grain oak panel under the windows (local X = length, Z = height)
m, nt, bs = new_mat('R10_Panel_madera_vertical')       # light natural oak, vertical grain (Sara 18-12, photo 1)
tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0)); sp = node(nt, 'ShaderNodeSeparateXYZ', (-1200, 0)); nt.links.new(tc.outputs['Object'], sp.inputs[0])
ux = node(nt, 'ShaderNodeMath', (-1000, 100), operation='MULTIPLY'); ux.inputs[1].default_value = 1/0.5; nt.links.new(sp.outputs['X'], ux.inputs[0])
uz = node(nt, 'ShaderNodeMath', (-1000, -100), operation='MULTIPLY'); uz.inputs[1].default_value = 0.7; nt.links.new(sp.outputs['Z'], uz.inputs[0])
cb = node(nt, 'ShaderNodeCombineXYZ', (-800, 0)); nt.links.new(ux.outputs[0], cb.inputs['X']); nt.links.new(uz.outputs[0], cb.inputs['Y'])
oc = node(nt, 'ShaderNodeTexImage', (-500, 100)); oc.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'roble_v_col.png')); oc.interpolation = 'Cubic'
oh = node(nt, 'ShaderNodeTexImage', (-500, -200)); oh.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'roble_v_h.png')); oh.image.colorspace_settings.name = 'Non-Color'
for n in (oc, oh): nt.links.new(cb.outputs[0], n.inputs[0])
nt.links.new(oc.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6
bp = node(nt, 'ShaderNodeBump', (-200, -200)); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.0005
nt.links.new(oh.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], bs.inputs['Normal'])
M['PanelWood'] = m
# wood-look porcelain 60x20 border: grain along length (bands across Y) + 60 cm joints
mb, ntb, bsb, mpb = wood('R10_Borde_porcelanico_madera', '#cfa982', '#946c48', axis='Y', grain_scale=90, rough=0.3)
br = node(ntb, 'ShaderNodeTexBrick', (-900, -500), offset=0.5)
br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = 0.002
br.inputs['Brick Width'].default_value = 0.6; br.inputs['Row Height'].default_value = 0.2
ntb.links.new(mpb.outputs[0], br.inputs[0])
mixb = node(ntb, 'ShaderNodeMix', (-150, 0), data_type='RGBA', blend_type='MIX')
ramp = [n for n in ntb.nodes if n.type == 'VALTORGB'][0]
ntb.links.new(br.outputs['Fac'], mixb.inputs['Factor']); ntb.links.new(ramp.outputs[0], mixb.inputs['A'])
mixb.inputs['B'].default_value = hexc('#5b4330')
ntb.links.new(mixb.outputs['Result'], bsb.inputs['Base Color'])
M['BorderWood'] = mb

# variant B: anthracite panel + strip
M['PanelAnthr'] = simple('R10_Panel_antracita', '#2f3134', 0.5)
M['BorderAnthr'] = tiles('R10_Borde_porcelanico_antracita', '#34363a', '#202124', 0.6, 0.2, rough=0.3, offset=0.5)

# rasilla 28x14, uniform terracotta + light thin joints (Sara 18-12, photo 2), textures from gen_textures.py
# 4.48 m period, per-piece tiny tone variation + very soft large-scale variation
def rasilla_mat(name, prefix):
    m, nt, bs = new_mat(name)
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    mp = node(nt, 'ShaderNodeMapping', (-1200, 0)); mp.inputs['Scale'].default_value = (1/4.48, 1/4.48, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    def timg(fn, loc, noncolor=False):
        n = node(nt, 'ShaderNodeTexImage', loc); n.image = bpy.data.images.load(os.path.join(HERE, 'tex', fn))
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        n.interpolation = 'Cubic'; nt.links.new(mp.outputs[0], n.inputs[0]); return n
    ic = timg(prefix + '_hr_col.png', (-900, 200)); ih = timg(prefix + '_hr_h.png', (-900, -300), True); ir = timg(prefix + '_hr_r.png', (-900, -50), True)
    nz = node(nt, 'ShaderNodeTexNoise', (-900, 500)); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs[0])
    vr = node(nt, 'ShaderNodeMapRange', (-650, 500)); vr.inputs['From Min'].default_value = 0.3; vr.inputs['From Max'].default_value = 0.7
    vr.inputs['To Min'].default_value = 0.97; vr.inputs['To Max'].default_value = 1.03; nt.links.new(nz.outputs['Fac'], vr.inputs[0])
    hsv = node(nt, 'ShaderNodeHueSaturation', (-450, 250)); nt.links.new(ic.outputs[0], hsv.inputs['Color'])
    nt.links.new(vr.outputs[0], hsv.inputs['Value']); nt.links.new(hsv.outputs[0], bs.inputs['Base Color'])
    nt.links.new(ir.outputs[0], bs.inputs['Roughness'])            # satin, ~0.5 (sealed terracotta)
    bp = node(nt, 'ShaderNodeBump', (-300, -300)); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.003
    nt.links.new(ih.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], bs.inputs['Normal'])
    bs.inputs['Specular IOR Level'].default_value = 0.5
    return m
m = rasilla_mat('R10_Rasilla_espiga_28x14', 'espiga')
M['FloorRecta'] = rasilla_mat('R10_Rasilla_recta_28x14', 'recta')
M['FloorRasilla'] = m

# blind fabric: cream, thin-walled translucent
fab = simple('R10_Cortina_tejido_crema', '#efe5cf', 0.9, **{'Transmission Weight': 0.25, 'Thin Wall': True, 'Sheen Weight': 0.3})
M['BlindFabric'] = fab

# AC grille: keep the viewer's grille image but make it PBR-ish
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for s in o.material_slots:
        if s.material and s.material.name.startswith('ACGrille'):
            s.material.name = 'R10_Split_frontal_rejillas'
            bsdf = [n for n in s.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            bsdf.inputs['Roughness'].default_value = 0.35

# tag objects (by original material) for variants, then assign
for o in bpy.data.objects:
    if o.type == 'MESH':
        o['r10'] = mat_of(o)
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for s in o.material_slots:
        if not s.material: continue
        base = s.material.name.split('.')[0]
        if base in M and M[base] is not None:
            s.material = M[base]
        elif base == 'Material_41':
            s.material = M['Ground']
    o.data.update()


# ---------------------------------------------------------------- blinds at 60 deg (open slats let the sun in)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.material_slots and o.material_slots[0].material == M['BlindFabric']:
        mw = o.matrix_world.copy(); loc = mw.to_translation()
        o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(80), 4, 'Z') @ Matrix.Translation(-loc) @ mw

# ---------------------------------------------------------------- rejiband 400x60 (wire tray) + LED area lights
LI = json.load(open(os.path.join(HERE, 'lights.json')))
TRAY_W, TRAY_H, DROP = 0.40, 0.06, 0.10
tb = H - DROP - TRAY_H
cu = bpy.data.curves.new('Rejiband', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0022; cu.bevel_resolution = 2
def wire(p, q):
    sp = cu.splines.new('POLY'); sp.points.add(1)
    sp.points[0].co = (*p, 1); sp.points[1].co = (*q, 1)
col_light = bpy.data.collections.new('R10_Luces_noche'); sc.collection.children.link(col_light)
for r in LI['regiban']:
    x1, y1, x2, y2 = r['seg']; n = Vector((r['n'][0], r['n'][1]))
    a = Vector((x1, y1)); b = Vector((x2, y2)); L = (b - a).length; d = (b - a).normalized()
    pt = lambda t, o, h: P(*(a + d*t + n*o), h)
    offs = [(i*0.05, tb) for i in range(9)] + [(o, tb + dz) for o in (0, TRAY_W) for dz in (0.03, TRAY_H)]
    for o, h in offs: wire(pt(0, o, h), pt(L, o, h))
    t = 0.0
    while t <= L:
        wire(pt(t, 0, tb+TRAY_H), pt(t, 0, tb)); wire(pt(t, 0, tb), pt(t, TRAY_W, tb)); wire(pt(t, TRAY_W, tb), pt(t, TRAY_W, tb+TRAY_H)); t += 0.10
    t = 0.3
    while t < L:
        for o in (0.02, TRAY_W-0.02): wire(pt(t, o, tb), pt(t, o, H))
        t += 1.5
    # LED strip light: area light (rectangle) facing down
    mid = (a + b)/2
    ld = bpy.data.lights.new('LED', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = L; ld.size_y = 0.03
    ld.color = (1.0, 0.89, 0.78); ld.energy = 0
    lo = bpy.data.objects.new('LED_tira', ld); col_light.objects.link(lo)
    lo.location = P(mid.x, mid.y, tb - 0.02); lo.rotation_euler = (0, 0, -math.atan2(y2 - y1, x2 - x1))
    lo['night'] = 18.0 * L
reji = bpy.data.objects.new('Rejiband', cu); sc.collection.objects.link(reji); cu.materials.append(M['Steel'])

for x, y in LI['spots']:
    ld = bpy.data.lights.new('Spot', 'SPOT'); ld.spot_size = math.radians(100); ld.spot_blend = 0.6
    ld.color = (1.0, 0.9, 0.8); ld.energy = 0; ld.shadow_soft_size = 0.06
    lo = bpy.data.objects.new('Aplique_techo', ld); col_light.objects.link(lo); lo.location = P(x, y, H - 0.09); lo['night'] = 22.0
for x, y in LI['down']:
    ld = bpy.data.lights.new('Down', 'SPOT'); ld.spot_size = math.radians(90); ld.spot_blend = 0.5
    ld.color = (1.0, 0.92, 0.84); ld.energy = 0; ld.shadow_soft_size = 0.04
    lo = bpy.data.objects.new('Downlight_bano', ld); col_light.objects.link(lo); lo.location = P(x, y, H - 0.02); lo['night'] = 9.0

# ---------------------------------------------------------------- sun + sky
sun = bpy.data.objects.new('Sol', bpy.data.lights.new('Sol', 'SUN')); sc.collection.objects.link(sun)
sun.data.angle = math.radians(0.6)
sun_dir = Vector((-34, -26, 16)).normalized()   # same sun as the web viewer
sun.rotation_euler = sun_dir.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('R10_Cielo'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
try:
    sky.sun_elevation = math.asin(sun_dir.z); sky.sun_rotation = math.atan2(sun_dir.x, sun_dir.y) * -1 + math.pi/2
    sky.sun_disc = False
except Exception as e: print('sky', e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
sc['sun_dir'] = list(sun_dir)

# ---------------------------------------------------------------- cameras
def cam(name, eye, target, lens=18):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c)
    c.data.lens = lens; c.data.sensor_width = 36; c.location = eye
    c.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    c.data.clip_start = 0.05
    return c
cam('Cam_1_Sala_central', (-4.0, 4.0, 1.55), (-10, -8.6, 1.1), 18)
cam('Cam_2_Fachada_oeste', (-6.0, 0.4, 1.55), (-17, -0.5, 1.2), 20)
cam('Cam_3_Fachada_inclinada', (13.0, -12.5, 1.55), (4.4, -15.5, 1.1), 18)
cam('Cam_4_Zona_norte', (-13.0, 6.0, 1.55), (-7.5, 15.5, 1.2), 18)
cam('Cam_6_Detalle_suelo', (-4.0, 4.0, 1.35), (-6.5, -1.5, 0.0), 28)
c = cam('Cam_5_Aerea', (-22, -34, 30), (0, 0, 0), 32)
sc.camera = bpy.data.objects['Cam_1_Sala_central']

# ---------------------------------------------------------------- render settings
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('gpu', e)
sc.cycles.samples = 256; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.diffuse_bounces = 5; sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 8
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('vt', e)
for m in bpy.data.materials:
    if m.name.startswith('R10_'): m.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'R10.blend'))
print('SAVED', len(bpy.data.objects))
