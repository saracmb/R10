# High-res textures for R10 (Sara 18-12, photos 1 and 2):
#  - rasilla 28x14 uniform terracotta, light thin joints: herringbone (espiga) and straight stack (recta)
#    period 32 units of 14 cm = 4.48 m, 128 px per 14 cm
#  - light natural oak, fine straight VERTICAL grain (under-window panels), 0.5 m wide x 1.0 m tall
# Blender -b -P gen_textures.py
import bpy, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1812)
N, U = 32, 128; S = N * U
J = 2                                   # half joint px -> ~4 mm light joint

def srgb2lin(c): c = np.asarray(c, np.float32); return np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c*12.92, 1.055*c**(1/2.4)-0.055)
def hx(h): return [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
def blur(a, k, it=2):
    for _ in range(it):
        a = sum(np.roll(np.roll(a, i, 0), j, 1) for i in (-k, 0, k) for j in (-k, 0, k)) / 9.0
    return a
def fbm(octaves, shape=(S, S)):
    out = np.zeros(shape, np.float32)
    for (cy, cx), amp in octaves:
        g = rng.random((cy, cx)).astype(np.float32)
        up = np.kron(g, np.ones((shape[0]//cy, shape[1]//cx), np.float32))
        out += amp * blur(up, max(1, min(shape[0]//cy, shape[1]//cx)//3), 3)
    return out

def save(arr, name, noncolor=False, size=None):
    a = arr if arr.ndim == 3 else np.repeat(arr[..., None], 3, 2)
    if size:
        fy, fx = a.shape[0]//size[0], a.shape[1]//size[1]
        a = a.reshape(size[0], fy, size[1], fx, 3).mean((1, 3))
    h, w = a.shape[:2]
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = a[::-1]
    im = bpy.data.images.new(name, w, h); im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    im.pixels[:] = rgba.ravel()
    fn = os.path.join(HERE, 'tex', name); im.filepath_raw = fn
    im.file_format = 'JPEG' if fn.endswith('.jpg') else 'PNG'; im.save(); print('saved', fn)
bpy.context.scene.render.image_settings.quality = 86

# ---------------------------------------------------------------- terracotta (uniform, photo 2)
n_fine = fbm([((512, 512), .5), ((1024, 1024), .5)])
n_mid = fbm([((64, 64), .6), ((128, 128), .4)])
BASE = srgb2lin(hx('#bf6340'))
JOINT = srgb2lin(hx('#ddd7cd'))
yy, xx = np.mgrid[0:2*U, 0:2*U].astype(np.float32)

def terracotta(pattern):
    col = np.empty((S, S, 3), np.float32); col[:] = JOINT * (0.95 + 0.1*n_mid[..., None])
    hgt = np.full((S, S), 0.05, np.float32); rough = np.full((S, S), 0.85, np.float32)
    def brick(X, Y, w, h):
        W, H = w*U - 2*J, h*U - 2*J
        y, x = yy[:H, :W], xx[:H, :W]
        rows = (np.arange(Y*U+J, Y*U+J+H)) % S; cols = (np.arange(X*U+J, X*U+J+W)) % S
        ix = np.ix_(rows, cols)
        c = BASE * (0.97 + 0.06*rng.random()) * (1 + 0.02*(rng.random(3) - .5))
        d = np.minimum(np.minimum(x, W-1-x), np.minimum(y, H-1-y)); edge = np.clip(d/4, 0, 1)
        shade = (0.97 + 0.06*n_mid[ix]) * (0.98 + 0.04*n_fine[ix]) * (0.95 + 0.05*edge)
        col[ix] = c[None, None, :] * shade[..., None]
        tilt = rng.normal(0, .02, 2)
        hgt[ix] = 0.8 + 0.12*np.sqrt(edge) + tilt[0]*(x/W-.5) + tilt[1]*(y/H-.5) + 0.02*(n_fine[ix]-.5)
        rough[ix] = 0.5 + 0.05*rng.random() + 0.05*(n_mid[ix]-.5)
    if pattern == 'espiga':
        for n in range(-N*2, N*2):
            for m in range(-N, N):
                X, Y = n + 2*m, n - 2*m
                if 0 <= X < N and 0 <= Y < N:
                    brick(X, Y, 2, 1); brick(X, Y+1, 1, 2)
    else:  # recta: straight stack, continuous joints, long side along X
        for Y in range(N):
            for X in range(0, N, 2):
                brick(X, Y, 2, 1)
    return lin2srgb(col), np.clip(hgt, 0, 1), np.clip(rough, 0, 1)

for pat in ('espiga', 'recta'):
    print('terracotta', pat)
    c, h, r = terracotta(pat)
    save(c, f'{pat}_hr_col.png'); save(h, f'{pat}_hr_h.png', True); save(r, f'{pat}_hr_r.png', True)
    save(c, f'{pat}_web_col.jpg', size=(2048, 2048)); save(h, f'{pat}_web_h.jpg', True, size=(2048, 2048))

# ---------------------------------------------------------------- light oak, vertical grain (photo 1)
print('oak')
OH, OW = 4096, 2048                     # 1.0 m tall x 0.5 m wide
y = np.arange(OH, dtype=np.float32)[:, None]; x = np.arange(OW, dtype=np.float32)[None, :]
# smooth, tileable gentle waviness of the grain (straight sawn oak)
warp = np.zeros((OH, OW), np.float32)
for k_y, k_x, amp in ((1, 1, 9.0), (2, 3, 5.0), (3, 2, 3.0), (7, 5, 1.5), (13, 9, 0.8)):
    ph = rng.random(2)*6.28
    warp += amp*np.sin(2*np.pi*k_y*y/OH + ph[0] + 1.5*np.sin(2*np.pi*k_x*x/OW + ph[1]))
xw = x + warp
L = OW
prof = np.zeros(L, np.float32); pos = 0.0
while pos < L:
    pos += rng.uniform(4, 14)
    k = int(pos)
    if k < L: prof[k] += rng.uniform(0.3, 1.0)
k1 = np.exp(-0.5*(np.arange(-4, 5)/1.1)**2); prof = np.convolve(np.tile(prof, 3), k1, 'same')[L:2*L]
band = np.convolve(np.tile(rng.random(L//200 + 1).repeat(200)[:L], 3), np.ones(301)/301, 'same')[L:2*L]
lines = np.interp(xw.ravel() % L, np.arange(L), prof).reshape(OH, OW)
lines *= 0.6 + 0.8*np.interp(xw.ravel() % L, np.arange(L), band).reshape(OH, OW)
lines = np.clip(lines, 0, 1.2)
fleck = fbm([((256, 64), 1.)], (OH, OW))
cath = 0.0
tone = fbm([((4, 2), .7), ((16, 8), .3)], (OH, OW))
light, dark = srgb2lin(hx('#e2c79a')), srgb2lin(hx('#b88e5a'))
t = np.clip(0.18 + 0.75*lines + 0.10*(fleck-.5) + 0.25*(tone-.5), 0, 1)
oak = light*(1-t[..., None]) + dark*t[..., None]
oak_s = lin2srgb(oak)
save(oak_s, 'roble_v_col.png'); save(np.clip(1-t, 0, 1), 'roble_v_h.png', True)
save(oak_s, 'roble_v_web_col.jpg', size=(1024, 512)); save(np.clip(1-t, 0, 1), 'roble_v_web_h.jpg', True, size=(1024, 512))
