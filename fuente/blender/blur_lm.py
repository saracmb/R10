import bpy, sys, numpy as np
for fn in sys.argv[sys.argv.index('--')+1:]:
    im = bpy.data.images.load(fn); w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    b = a[:, :, :3] ** 2.2
    for k in (3, 6, 10):
        b = sum(np.roll(np.roll(b, i, 0), j, 1) for i in (-k, 0, k) for j in (-k, 0, k)) / 9.0
    a[:, :, :3] = b ** (1/2.2); im.pixels[:] = a.ravel(); im.filepath_raw = fn; im.file_format = 'JPEG'; im.save(); print('BLUR', fn)
