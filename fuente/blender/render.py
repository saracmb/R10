# Blender -b R10.blend -P render.py -- <variant base|A|B> <day|night> <camera> <samples> <width> <out.png>
import bpy, sys
args = sys.argv[sys.argv.index('--') + 1:]
variant, tod, camname, samples, width, out = args[0], args[1], args[2], int(args[3]), int(args[4]), args[5]
sc = bpy.context.scene
mats = bpy.data.materials
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'METAL'; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('gpu', e)

def setmat(tag, mat):
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.get('r10') == tag:
            for s in o.material_slots: s.material = mat
setmat('Floor', mats['R10_Rasilla_espiga_28x14'] if variant == 'A' else mats['R10_Rasilla_recta_28x14'] if variant == 'A2' else mats['R10_Porcelanico_60x60'])
setmat('PanelWood', mats['R10_Panel_antracita'] if variant == 'B' else mats['R10_Panel_madera_vertical'])
setmat('BorderWood', mats['R10_Borde_porcelanico_antracita'] if variant == 'B' else mats['R10_Borde_porcelanico_madera'])

night = tod == 'night'
sun = bpy.data.objects['Sol']; sun.data.energy = 0 if night else 5.5
bg = sc.world.node_tree.nodes['Background']; bg.inputs[1].default_value = 0.02 if night else 1.0
for o in bpy.data.collections['R10_Luces_noche'].objects:
    o.data.energy = o['night'] if night else 0
for n, s in (('R10_Tira_LED', 12), ('R10_Luminaria_difusor', 25), ('R10_Emergencia', 2)):
    mats[n].node_tree.nodes['Emission'].inputs[1].default_value = s if night else 0
sc.view_settings.exposure = (0.4 if night else 2.3) if 'Aerea' not in camname else (0.3 if night else -0.4)

try:
    v = sc.view_settings; v.use_white_balance = True
    v.white_balance_temperature = 5600 if night else 7000
except Exception as e: print('wb', e)
aerial = 'Aerea' in camname
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('r10') == 'Ceil': o.hide_render = aerial
    if o.name in ('Rejiband', 'Bandeja_galvanizada', 'Bandeja_colgadores'): o.hide_render = aerial

sc.camera = bpy.data.objects[camname]
sc.cycles.samples = samples
sc.render.resolution_x = width; sc.render.resolution_y = int(width * 9 / 16)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
