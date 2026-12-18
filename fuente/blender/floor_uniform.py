# 60x60 porcelain floor in one uniform colour (Sara 18-12): no alternating tile tones, no mottling.
# Blender -b R10.blend -P floor_uniform.py
import bpy
m = bpy.data.materials['R10_Porcelanico_60x60']; nt = m.node_tree
for n in nt.nodes:
    if n.type == 'BRICK_TEX': n.inputs['Color2'].default_value = n.inputs['Color1'].default_value[:]
    if n.type == 'MIX' and n.blend_type == 'OVERLAY': n.inputs['Factor'].default_value = 0.0
bpy.ops.wm.save_mainfile(); print('FLOOR OK')
