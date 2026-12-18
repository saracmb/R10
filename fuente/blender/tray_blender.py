# Replaces the Rejiband wire tray in R10.blend with a galvanized perforated sheet-steel tray (Sara 18-12).
# Same route (lights.json "regiban"), 400 x 60 mm, hung 10 cm below the ceiling, folded return lips,
# threaded-rod hangers every 1.5 m, no lid. LED area lights are left as they are.
# Blender -b R10.blend -P tray_blender.py
import bpy, bmesh, json, os, math, random
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
CX, CY, H = 20.94, 37.68, 2.5
TRAY_W, TRAY_H, DROP, T, LIP = 0.40, 0.06, 0.10, 0.0015, 0.012
tb = H - DROP - TRAY_H
def P(x, y, h): return Vector((x - CX, CY - y, h))
LI = json.load(open(os.path.join(HERE, 'lights.json')))
sc = bpy.context.scene

# remove the old wire tray and any previous run of this script
for name in ('Rejiband', 'Bandeja_galvanizada', 'Bandeja_colgadores'):
    o = bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.curves):
    if c.users == 0: bpy.data.curves.remove(c)

# ---------- perforation + spangle image (tile = 0.50 m along x 0.25 m across) ----------
W, Hh = 512, 256
img = bpy.data.images.get('R10_bandeja_perforada') or bpy.data.images.new('R10_bandeja_perforada', W, Hh, alpha=True)
img.scale(W, Hh)
random.seed(3)
px = [0.0] * (W * Hh * 4)
spang = [[0.0] * W for _ in range(Hh)]
for _ in range(220):  # soft polygon-ish spangle flakes
    cx, cy, r, g = random.random()*W, random.random()*Hh, 6 + random.random()*22, (random.random()-0.5)*0.10
    for y in range(int(cy-r), int(cy+r)+1):
        for x in range(int(cx-r), int(cx+r)+1):
            if (x-cx)**2 + (y-cy)**2 < r*r: spang[y % Hh][x % W] = g
def slot(x, y):  # oblong slot 28 x 8 px (~27 x 8 mm), rows every 64 px, staggered
    for row in range(4):
        cy = 32 + row*64
        for col in range(8):
            cx = 32 + col*64 + (row % 2)*32
            dx, dy = abs(((x - cx + W/2) % W) - W/2), abs(y - cy)
            if dy < 4 and (dx < 10 or (dx - 10)**2 + dy*dy < 16): return True
    return False
for y in range(Hh):
    for x in range(W):
        i = (y*W + x)*4; v = 0.70 + spang[y][x]
        px[i:i+4] = [v, v*1.01, v*1.03, 0.0 if slot(x, y) else 1.0]
img.pixels = px; img.pack()

def tray_mat(name, perforated):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_fake_user = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Metallic'].default_value = 0.7; bs.inputs['Roughness'].default_value = 0.42
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Closest' if perforated else 'Linear'
    hue = nt.nodes.new('ShaderNodeMixRGB'); hue.blend_type = 'MULTIPLY'; hue.inputs[0].default_value = 1.0
    hue.inputs[2].default_value = (1.0, 1.02, 1.05, 1)
    nt.links.new(tx.outputs['Color'], hue.inputs[1]); nt.links.new(hue.outputs[0], bs.inputs['Base Color'])
    if perforated:
        nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
        try: m.blend_method = 'CLIP'
        except Exception: pass
    return m
M_base = tray_mat('R10_Bandeja_galvanizada_perforada', True)
M_side = tray_mat('R10_Bandeja_galvanizada', False)

# ---------- geometry ----------
me = bpy.data.meshes.new('Bandeja_galvanizada'); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
me.materials.append(M_base); me.materials.append(M_side)
def box(a, d, n, L, o0, o1, z0, z1, mat):
    """box along the tray: t in [0,L], across o in [o0,o1], height z in [z0,z1]"""
    c = lambda t, o, z: P(*(a + d*t + n*o), z)
    v = [bm.verts.new(c(t, o, z)) for t in (0, L) for o in (o0, o1) for z in (z0, z1)]
    idx = lambda ti, oi, zi: v[ti*4 + oi*2 + zi]
    faces = [((0,0,1),(1,0,1),(1,1,1),(0,1,1)), ((0,0,0),(0,1,0),(1,1,0),(1,0,0)),   # top, bottom
             ((0,0,0),(1,0,0),(1,0,1),(0,0,1)), ((0,1,0),(0,1,1),(1,1,1),(1,1,0)),   # sides (o0, o1)
             ((0,0,0),(0,0,1),(0,1,1),(0,1,0)), ((1,0,0),(1,1,0),(1,1,1),(1,0,1))]   # ends
    for k, fv in enumerate(faces):
        try: f = bm.faces.new([idx(*q) for q in fv])
        except ValueError: continue
        f.material_index = mat
        for lp, q in zip(f.loops, fv):
            t = q[0]*L; o = (o0, o1)[q[1]]; z = (z0, z1)[q[2]]
            lp[uv].uv = (t/0.5, o/0.25) if k < 2 else (t/0.5, (z - tb)/0.25 + (o/0.25 if k >= 4 else 0))
cu = bpy.data.curves.new('Bandeja_colgadores', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 2
for r in LI['regiban']:
    x1, y1, x2, y2 = r['seg']; n = Vector((r['n'][0], r['n'][1]))
    a = Vector((x1, y1)); b = Vector((x2, y2)); L = (b - a).length; d = (b - a).normalized()
    box(a, d, n, L, 0, TRAY_W, tb, tb + T, 0)                                        # perforated bottom
    for o0, o1, l0, l1 in ((0, T, T, T + LIP), (TRAY_W - T, TRAY_W, TRAY_W - T - LIP, TRAY_W - T)):
        box(a, d, n, L, o0, o1, tb, tb + TRAY_H, 1)                                   # side wall
        box(a, d, n, L, l0, l1, tb + TRAY_H - T, tb + TRAY_H, 1)                      # folded return lip
    t = 0.3
    while t < L:                                                                      # M8 threaded rods
        for o in (-0.012, TRAY_W + 0.012):
            p = a + d*t + n*o; sp = cu.splines.new('POLY'); sp.points.add(1)
            sp.points[0].co = (*P(p.x, p.y, tb - 0.01), 1); sp.points[1].co = (*P(p.x, p.y, H), 1)
        # cross channel under the tray
        q0, q1 = a + d*t + n*(-0.02), a + d*t + n*(TRAY_W + 0.02)
        box(Vector(q0), (q1 - q0).normalized(), -d, (q1 - q0).length, -0.02, 0.02, tb - 0.012, tb, 1)
        t += 1.5
bm.to_mesh(me); bm.free()
for poly in me.polygons: poly.use_smooth = False
tray = bpy.data.objects.new('Bandeja_galvanizada', me); sc.collection.objects.link(tray)
cu.materials.append(M_side)
rods = bpy.data.objects.new('Bandeja_colgadores', cu); sc.collection.objects.link(rods)
bpy.ops.wm.save_mainfile()
print('TRAY OK', len(me.polygons), 'faces')
