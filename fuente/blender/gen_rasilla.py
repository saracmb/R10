# Generates a tileable, high-res herringbone "rasilla" 28x14 cm texture set, brick by brick.
# Period = 32 units of 14 cm = 4.48 m (512 different bricks), 128 px per 14 cm (~0.9 px/mm).
# Blender -b -P gen_rasilla.py   -> tex/rasilla_hr_col.png, _h.png, _r.png, web/ jpgs
import bpy, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1710)
N, U = 32, 128; S = N * U          # 4096 px = 4.48 m
J = 4                               # half joint (px) -> ~9 mm joint

def srgb2lin(c): c = np.asarray(c, np.float32); return np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c*12.92, 1.055*c**(1/2.4)-0.055)
def hx(h): return [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]

def blur(a, k, it=2):
    for _ in range(it):
        a = sum(np.roll(np.roll(a, i, 0), j, 1) for i in (-k, 0, k) for j in (-k, 0, k)) / 9.0
    return a
def fbm(octaves):
    out = np.zeros((S, S), np.float32)
    for cells, amp in octaves:
        g = rng.random((cells, cells)).astype(np.float32)
        up = np.kron(g, np.ones((S//cells, S//cells), np.float32))
        out += amp * blur(up, max(1, S//cells//3), 3)
    return out
print('noise')
n_fine = fbm([(512, .5), (1024, .5)])           # grain / pores
n_mid = fbm([(64, .6), (128, .4)])              # firing clouds within bricks
mortar_n = fbm([(256, .5), (64, .5)])

tones = [hx(h) for h in ('#b8714a', '#c27c52', '#ad6743', '#c98a5f', '#b06c47', '#bf7650', '#a15d3e', '#cf9467', '#b5683f', '#c4835a')]
col = np.zeros((S, S, 3), np.float32); hgt = np.zeros((S, S), np.float32); rough = np.full((S, S), 0.95, np.float32)
mortar_col = srgb2lin(hx('#b3a796'))
col[:] = mortar_col * (0.85 + 0.3 * mortar_n[..., None])
hgt[:] = 0.08 * mortar_n

yy, xx = np.mgrid[0:2*U, 0:2*U].astype(np.float32)
def brick(X, Y, w, h):
    W, H = w*U - 2*J, h*U - 2*J
    y, x = yy[:H, :W], xx[:H, :W]
    base = srgb2lin(tones[rng.integers(len(tones))]) * (0.9 + 0.2*rng.random())
    tint = 1 + 0.05*(rng.random(3) - 0.5)
    # gradient across the brick (uneven firing)
    gx, gy = rng.normal(0, .08, 2)
    grad = 1 + gx*(x/W - .5) + gy*(y/H - .5)
    # edges slightly darker/worn
    d = np.minimum(np.minimum(x, W-1-x), np.minimum(y, H-1-y))
    edge = np.clip(d/10, 0, 1)
    rows = (np.arange(Y*U+J, Y*U+J+H)) % S; cols = (np.arange(X*U+J, X*U+J+W)) % S
    ix = np.ix_(rows, cols)
    clouds = 0.85 + 0.3*n_mid[ix]
    grain = 0.9 + 0.2*n_fine[ix]
    pores = (n_fine[ix] < 0.18 + 0.05*rng.random()).astype(np.float32)
    shade = grad * clouds * grain * (0.88 + 0.12*edge) * (1 - 0.35*pores)
    c = base * tint
    # occasional darker / burnt brick
    if rng.random() < 0.08: c = c * 0.78
    mask = np.ones((H, W), bool)
    # chipped corners
    for cy, cx in ((0, 0), (0, W-1), (H-1, 0), (H-1, W-1)):
        if rng.random() < 0.18:
            r = rng.integers(4, 14); mask &= ((y-cy)**2 + (x-cx)**2) > r*r
    sub = col[ix]; sub[mask] = (c[None, None, :] * shade[..., None])[mask]; col[ix] = sub
    tilt = rng.normal(0, .05, 2)
    hb = 0.75 + 0.15*np.sqrt(edge) + tilt[0]*(x/W-.5) + tilt[1]*(y/H-.5) + 0.06*(n_fine[ix]-.5) - 0.1*pores
    sh = hgt[ix]; sh[mask] = hb[mask]; hgt[ix] = sh
    sr = rough[ix]; sr[mask] = (0.68 + 0.12*rng.random() + 0.1*pores)[mask]; rough[ix] = sr

print('bricks')
for n in range(-N*2, N*2):
    for m in range(-N, N):
        X, Y = n + 2*m, n - 2*m
        if 0 <= X < N and 0 <= Y < N:
            brick(X, Y, 2, 1)       # horizontal 28x14
            brick(X, Y+1, 1, 2)     # vertical 14x28

def save(arr, name, colorspace='sRGB', size=None):
    a = arr if arr.ndim == 3 else np.repeat(arr[..., None], 3, 2)
    if size and size != S:
        f = S // size; a = a.reshape(size, f, size, f, 3).mean((1, 3))
    s = a.shape[0]
    rgba = np.ones((s, s, 4), np.float32); rgba[..., :3] = a[::-1]   # Blender images are bottom-up
    im = bpy.data.images.new(name, s, s); im.colorspace_settings.name = 'sRGB' if colorspace == 'sRGB' else 'Non-Color'
    im.pixels[:] = rgba.ravel()
    fn = os.path.join(HERE, 'tex', name); im.filepath_raw = fn
    im.file_format = 'JPEG' if fn.endswith('.jpg') else 'PNG'; im.save(); print('saved', fn)

col_s = lin2srgb(col)
save(col_s, 'rasilla_hr_col.png')
save(np.clip(hgt, 0, 1), 'rasilla_hr_h.png', 'Non-Color')
save(np.clip(rough, 0, 1), 'rasilla_hr_r.png', 'Non-Color')
bpy.context.scene.render.image_settings.quality = 85
save(col_s, 'rasilla_web_col.jpg', size=2048)
save(np.clip(hgt, 0, 1), 'rasilla_web_h.jpg', 'Non-Color', size=2048)
