# Bakes Cycles lighting (diffuse direct+indirect, no albedo) of floor and ceiling
# into lightmaps for the web viewer. UVs = same planar mapping as the viewer's AO (uv2).
# Blender -b R10.blend -P bake.py -- <day|night> <floor_res> <ceil_res> <samples>
import bpy, bmesh, sys, os, json, numpy as np
args = sys.argv[sys.argv.index('--') + 1:]
tod, RF, RC, SPP = args[0], int(args[1]), int(args[2]), int(args[3])
night = tod == 'night'
HERE = os.path.dirname(bpy.data.filepath)
CX, CY = 20.94, 37.68
x0, y0, x1, y1 = json.load(open(os.path.join(HERE, 'ao_bbox.json')))
sc = bpy.context.scene
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('gpu', e)
# lighting state (same as render.py)
bpy.data.objects['Sol'].data.energy = 0 if night else 5.5
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.02 if night else 1.0
for o in bpy.data.collections['R10_Luces_noche'].objects: o.data.energy = o['night'] if night else 0
for n, s in (('R10_Tira_LED', 12), ('R10_Luminaria_difusor', 25), ('R10_Emergencia', 2)):
    bpy.data.materials[n].node_tree.nodes['Emission'].inputs[1].default_value = s if night else 0
sc.cycles.samples = SPP; sc.cycles.use_denoising = False
sc.render.bake.margin = 8

def bake(tag, res, flip):
    o = [x for x in bpy.data.objects if x.type == 'MESH' and x.get('r10') == tag][0]
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new('bake')
    mw = o.matrix_world
    for f in bm.faces:
        for l in f.loops:
            w = mw @ l.vert.co
            px, py = w.x + CX, CY - w.y
            l[uvl].uv = ((px - x0) / (x1 - x0), 1 - (py - y0) / (y1 - y0))
    bm.to_mesh(me); bm.free()
    me.uv_layers['bake'].active = True
    img = bpy.data.images.new(f'lm_{tag}', res, res, float_buffer=True)
    mat = o.material_slots[0].material
    nd = mat.node_tree.nodes.new('ShaderNodeTexImage'); nd.image = img
    uvn = mat.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'
    mat.node_tree.links.new(uvn.outputs[0], nd.inputs[0])
    for n in mat.node_tree.nodes: n.select = False
    nd.select = True; mat.node_tree.nodes.active = nd
    for x in bpy.context.view_layer.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, uv_layer='bake', use_clear=True, margin=8)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(res, res, 4)[:, :, :3]
    # light denoise: 5x5 box blur (lighting is smooth)
    b = a.copy()
    for k in (1, 2):
        b = sum(np.roll(np.roll(b, i, 0), j, 1) for i in (-k, 0, k) for j in (-k, 0, k)) / 9.0
    lum = b.mean(axis=2)
    scale = float(np.percentile(lum[lum > 1e-4], 80)) / 0.45
    enc = np.clip(b / scale, 0, 1) ** (1 / 2.2)
    out = np.ones((res, res, 4), dtype=np.float32); out[:, :, :3] = enc
    im8 = bpy.data.images.new(f'lm8_{tag}', res, res)
    im8.pixels[:] = out.ravel()
    fn = os.path.join(HERE, 'lightmaps', f'lm_{tag.lower()}_{tod}.jpg')
    im8.filepath_raw = fn; im8.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    im8.save()
    print('BAKED', tag, tod, fn, 'scale', scale)
    return scale

os.makedirs(os.path.join(HERE, 'lightmaps'), exist_ok=True)
res = {'floor': bake('Floor', RF, False), 'ceil': bake('Ceil', RC, True)}
json.dump(res, open(os.path.join(HERE, 'lightmaps', f'scale_{tod}.json'), 'w'))
