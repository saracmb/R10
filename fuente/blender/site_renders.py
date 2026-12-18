# Sara's renders for the site: every image in "NANO BANANA-gemini renders-DONEBYSARA", in name order.
# Makes ~2200 px web copies in github/renders/ (originals untouched) and returns [(file, caption)].
import os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'NANO BANANA-gemini renders-DONEBYSARA')
DST = os.path.join(HERE, '..', 'github', 'renders')
WORDS = {'RASILLA': 'Rasilla en espiga', '60X60': 'Porcelánico 60×60', 'MADERA': 'panel de madera',
         'BLANCO': 'panel blanco', 'BLACK': 'panel negro', 'NEGRO': 'panel negro'}
def caption(stem):
    s = re.sub(r'^R10[-_ ]*', '', stem); m = re.match(r'(.*?)[-_ ]+(\d+)$', s)
    base, num = (m.group(1), m.group(2)) if m else (s, '')
    parts = [WORDS.get(p.upper(), p.capitalize()) for p in re.split(r'\s*\+\s*', base)]
    return ' + '.join(parts) + (f' · {num}' if num else '')
def slug(stem): return re.sub(r'[^a-z0-9]+', '_', re.sub(r'^R10[-_ ]*', '', stem).lower()).strip('_')
def scan():
    os.makedirs(DST, exist_ok=True)
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith(('.jpg', '.jpeg', '.png')) and not f.startswith('.'))
    out = []
    for i, f in enumerate(files, 1):
        stem = os.path.splitext(f)[0]; name = f'{i:02d}_{slug(stem)}.jpg'; dst = os.path.join(DST, name)
        src = os.path.join(SRC, f)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            subprocess.check_call(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '84', '-Z', '2200', src, '--out', dst], stdout=subprocess.DEVNULL)
        out.append((name, caption(stem)))
    keep = {n for n, _ in out}
    for f in os.listdir(DST):          # copies that no longer have an original
        if f.endswith('.jpg') and f not in keep: os.remove(os.path.join(DST, f))
    return out
if __name__ == '__main__':
    for r in scan(): print(r)
