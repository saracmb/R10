# Builds the R10 site pages in ../github: index.html (portada), plantas.html, renders.html.
# The 3D viewer lives in modelo3d.html (made by patch_viewer.py; this script adds its "← Inicio" button).
# Renders: every image in the folder "NANO BANANA-gemini renders-DONEBYSARA" (site_renders.py); add images there and run again.
import os, json, html
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'github')

PLANOS = [  # file in github/planos/, code, title  (set "R10 261217 PAV BANY ELEC CLIMA")
    ('01_P1_divisiones.jpg', 'P1', 'Obra: divisions cartró guix'),
    ('02_PP2_pavimento_60x60.jpg', 'P.P2', 'Paviment porcelànic 60×60'),
    ('03_IP1_pas_instalaciones_planta.jpg', 'I.P1', 'Pas instal·lacions · planta'),
    ('04_IP2_pas_instalaciones_detalles.jpg', 'I.P2', 'Pas instal·lacions · detalls'),
    ('05_F1_muro_cortina_planta.jpg', 'F1', 'Mur cortina · planta'),
    ('06_F1_muro_cortina_alzados.jpg', 'F1', 'Mur cortina · alçats i ampits'),
    ('07_B1_banos.jpg', 'B.1', 'Banys · cotes'),
    ('08_B2_banos_iluminacion_mobiliario.jpg', 'B.2', 'Banys · il·luminació + mobiliari'),
    ('09_IE1_iluminacion.jpg', 'I.E1', 'Instal·lacions · il·luminació'),
    ('10_IE2_iluminacion.jpg', 'I.E2', 'Il·luminació · variant endolls mur cortina: canal'),
    ('11_IC1_clima_open_plan.jpg', 'I.C1', 'Clima · planta open plan'),
    ('12_IC2_clima_despachos.jpg', 'I.C2', 'Clima · planta despatxos (16 u.)'),
    ('13_IC3_clima_cubierta.jpg', 'I.C3', 'Clima · coberta, unitats exteriors'),
]
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import site_renders
RENDERS = site_renders.scan()   # Sara's renders only, in name order (18-12)

HEAD = '''<!DOCTYPE html>
<html lang="es"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="R10">
<meta name="robots" content="noindex">
<title>{title}</title>
<link rel="stylesheet" href="assets/site.css">
</head><body>
'''
TB = '''<div class="tb{cls}"><div class="big">R10</div><div class="txt"><div class="t1">Rehabilitació local</div><div class="t2">Av. Roma 10 · Barcelona</div></div></div>'''
FOOT = '<footer>Sara Bossaert · arquitecture · planos 17-12-26</footer>'

def page(name, title, body):
    open(os.path.join(G, name), 'w', encoding='utf-8').write(HEAD.format(title=title) + body + '\n</body></html>\n')
    print('wrote', name)

e = html.escape

# ---------- portada ----------
tiles = [('plantas.html', '01', 'Plantas', f'{len(PLANOS)} planos del proyecto · zoom y desplazamiento', 'planos/' + PLANOS[0][0], 'background-size:contain;background-color:#fff'),
         ('modelo3d.html', '02', 'Vista 3D', 'Modelo interactivo · recorrido, variantes, día / noche', 'assets/vista3d.jpg', ''),
         ('renders.html', '03', 'Renders', f'{len(RENDERS)} renders del proyecto', 'renders/' + RENDERS[0][0], '')]
t = ''.join(f'<a class="tile" href="{h}"><div class="img" style="background-image:url(\'{img}\');{st}"></div>'
            f'<div class="lab"><span class="n">{n}</span><span class="name">{nm}</span></div><span class="d">{d}</span></a>'
            for h, n, nm, d, img, st in tiles)
page('index.html', 'R10 · Rehabilitació local · Av. Roma 10, Barcelona',
     f'<div class="wrap">{TB.format(cls="")}\n<nav class="menu">{t}</nav>\n{FOOT}</div>')

# ---------- galleries ----------
LB = open(os.path.join(G, 'assets', 'lightbox.js'), encoding='utf-8').read()
def gallery(name, title, heading, note, items, cls):
    data = json.dumps(items, ensure_ascii=False)
    cards, sec = '', None
    for i, it in enumerate(items):
        if it.get('sec') != sec:
            if sec is not None or cards: cards += '</div>'
            sec = it.get('sec'); cards += (f'<h2 class="sec">{e(sec)}</h2>' if sec else '') + '<div class="grid">'
        elif not cards: cards += '<div class="grid">'
        cards += (f'<a class="card {it.get("cls", cls)}" href="{it["src"]}" data-i="{i}"><img src="{it["src"]}" loading="lazy" alt="{e(it["cap"])}">'
                  f'<div class="cap">{it["code"] and "<b>" + e(it["code"]) + "</b>"}{e(it["cap"])}</div></a>')
    cards += '</div>'
    page(name, title, f'''<div class="wrap">
<header class="top"><a class="back" href="index.html">← Inicio</a>{TB.format(cls=" small")}</header>
<h1 class="page">{heading}</h1><p class="note">{note}</p>
{cards}
{FOOT}</div>
<script>{LB}</script>
<script>
const IMGS=document.querySelectorAll('.card img');
const ITEMS={data}.map((it,i)=>({{src:IMGS[i].currentSrc||IMGS[i].src||it.src,cap:(it.code?it.code+' · ':'')+it.cap}}));
document.querySelectorAll('.card').forEach(a=>a.addEventListener('click',ev=>{{ev.preventDefault();R10Lightbox(ITEMS,+a.dataset.i);}}));
</script>''')

gallery('plantas.html', 'R10 · Plantas', 'Plantas',
        'Pulsa un plano para verlo grande. Zoom: pellizcar en iPad, rueda o + / − en Mac, doble toque. Desplazar: arrastrar.',
        [{'src': 'planos/' + f, 'code': c, 'cap': cap} for f, c, cap in PLANOS], 'plan')
gallery('renders.html', 'R10 · Renders', 'Renders',
        'Pulsa una imagen para verla a pantalla completa. Desliza en iPad o usa las flechas ← → en Mac.',
        [{'src': 'renders/' + f, 'code': '', 'cap': cap, 'cls': 'big'} for f, cap in RENDERS], '')

# ---------- "← Inicio" in the 3D viewer ----------
p = os.path.join(G, 'modelo3d.html'); s = open(p, encoding='utf-8').read()
a = '<div id="bar"><button id="tog"'
if 'id="home"' not in s:
    assert s.count(a) == 1
    s = s.replace(a, '<div id="bar"><a id="home" href="index.html" title="Volver al menú principal">← Inicio</a><button id="tog"')
    s = s.replace('#bar button{', '#bar a{font:inherit;font-size:14px;padding:8px 12px;background:rgba(255,255,255,.94);box-shadow:0 2px 10px rgba(0,0,0,.12);border-radius:8px;color:#222;text-decoration:none;display:inline-flex;align-items:center}\n  #bar button{', 1)
    open(p, 'w', encoding='utf-8').write(s); print('added Inicio to modelo3d.html')
