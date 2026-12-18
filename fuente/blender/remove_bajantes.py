# Removes the 4 downpipes (bajantes) drawn as small circles in front of pillars / wall (Sara 18-12).
# Blender -b R10.blend -P remove_bajantes.py   (plan coords below, metres)
import bpy, mathutils
B = [(33.0, 56.44), (31.23, 52.42), (13.82, 39.64), (8.73, 35.12)]
n = 0
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    vs = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    x0, x1 = min(v.x for v in vs), max(v.x for v in vs); y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
    if x1 - x0 < 0.12 and y1 - y0 < 0.12:
        px, py = (x0 + x1)/2 + 20.94, 37.68 - (y0 + y1)/2
        if any(abs(px - bx) < 0.1 and abs(py - by) < 0.1 for bx, by in B):
            bpy.data.objects.remove(o, do_unlink=True); n += 1
bpy.ops.wm.save_mainfile(); print('BAJANTES REMOVED', n)
