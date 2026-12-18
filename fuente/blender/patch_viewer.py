# Adds Blender-baked lighting (floor + ceiling lightmaps) and a renders gallery to the web viewer.
# python3 patch_viewer.py <in.html> <out.html> [embed]   (embed = put lightmaps inline as base64)
import sys, os, json, base64
HERE = os.path.dirname(os.path.abspath(__file__))
src, dst = sys.argv[1], sys.argv[2]
embed = len(sys.argv) > 3 and sys.argv[3] == 'embed'
s = open(src, encoding='utf-8').read()
assert 'Luz Blender' not in s, 'already patched'

def rep(old, new):
    global s
    assert s.count(old) == 1, ('anchor not unique/found', old[:60])
    s = s.replace(old, new)

renders = [('01_sala_central_dia', 'Sala central · día'), ('02_sala_central_noche', 'Sala central · noche'),
           ('03_variante_A_rasilla_dia', 'Variante A · rasilla'), ('04_variante_B_antracita_dia', 'Variante B · antracita'),
           ('05_fachada_inclinada_dia', 'Fachada inclinada · día'), ('06_zona_norte_dia', 'Zona norte · día'),
           ('07_fachada_oeste_noche', 'Fachada oeste · noche'), ('08_vista_aerea', 'Vista aérea'), ('09_variante_A_rasilla_detalle', 'Rasilla espiga · detalle'),
           ('10_variante_A2_rasilla_recta_dia', 'Variante A2 · rasilla recta'), ('11_variante_A2_rasilla_recta_detalle', 'Rasilla recta · detalle')]
# (18-12) the viewer gallery shows Sara's renders (folder NANO BANANA ...), not the Blender ones
sys.path.insert(0, HERE); import site_renders
renders = [(os.path.splitext(f)[0], t) for f, t in site_renders.scan()]
gal = ''.join(f'<a href="renders/{f}.jpg" target="_blank"><img src="renders/{f}.jpg" loading="lazy" alt="{t}" title="{t}"></a>' for f, t in renders)
rep('<div class="row"><button id="lDay" class="on">Día</button><button id="lNight">Noche (luces encendidas)</button></div>',
    '<div class="row"><button id="lDay" class="on">Día</button><button id="lNight">Noche (luces encendidas)</button></div>\n'
    '  <label><input type="checkbox" id="tBaked" checked> Luz Blender (sol y sombras calculados en Cycles)</label>\n'
    '  <h2>Renders</h2>\n'
    f'  <div id="gal">{gal}</div>')
rep('#ui h2{', '#gal{display:grid;grid-template-columns:repeat(4,1fr);gap:4px}#gal img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:4px;display:block}\n  #ui h2{')
rep('<input type="range" id="ba" min="0" max="90" step="1" value="0">', '<input type="range" id="ba" min="0" max="90" step="1" value="80">')
rep('const BL={open:0, angle:0,', 'const BL={open:0, angle:80,')

if embed:
    def b64(n):
        return 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(HERE, 'lightmaps', n), 'rb').read()).decode()
    lm = {k: b64(f'lm_{k}.jpg') for k in ('floor_day', 'ceil_day', 'floor_night', 'ceil_night')}
    lm['scale'] = {t: json.load(open(os.path.join(HERE, 'lightmaps', f'scale_{t}.json'))) for t in ('day', 'night')}
    LM = json.dumps(lm)
else:
    LM = '/*LIGHTMAPS*/'

block = r"""
// ---------- Blender / Cycles baked lighting: floor + ceiling lightmaps (Sara 17-12) ----------
const LM=__LM__;
const LMK={day:{floor:5.2,ceil:9.0},night:{floor:1.3,ceil:1.6}};               // calibration Cycles -> this viewer's exposure
const LB=THREE.ShaderChunk.lights_fragment_begin;
const LB_BAKED=LB.slice(0,LB.indexOf('#if ( NUM_POINT_LIGHTS'))+
  '#if defined( RE_IndirectDiffuse )\n vec3 iblIrradiance = vec3( 0.0 );\n vec3 irradiance = vec3( 0.0 );\n#endif\n'+
  LB.slice(LB.indexOf('#if defined( RE_IndirectSpecular )'));
const lmTex={}; const _tl=new THREE.TextureLoader();
['floor_day','ceil_day','floor_night','ceil_night'].forEach(k=>{const t=_tl.load(LM[k]); t.encoding=THREE.sRGBEncoding; lmTex[k]=t;});
const bakedMats=[{m:matFloor,k:'floor',env:.18},{m:matCeil,k:'ceil',env:0}];
bakedMats.forEach(b=>{ b.ao=b.m.aoMap; b.env0=b.m.envMapIntensity; });
let isNight=false;
function applyBaked(){
  const t=isNight?'night':'day';
  bakedMats.forEach(b=>{
    const m=b.m, on=$('tBaked').checked && (b.k==='ceil' || G.ceil.visible); // floor bake assumes the ceiling is there
    if(on){ m.lightMap=lmTex[b.k+'_'+t]; m.lightMapIntensity=LM.scale[t][b.k]*LMK[t][b.k]; m.aoMap=null;
      m.onBeforeCompile=sh=>{sh.fragmentShader=sh.fragmentShader.replace('#include <lights_fragment_begin>',LB_BAKED);};
      m.customProgramCacheKey=()=>'baked';
      m.userData.env0=b.env; m.envMapIntensity=b.env*(isNight?0.06:1); }
    else { m.lightMap=null; m.aoMap=b.ao; m.onBeforeCompile=()=>{}; m.customProgramCacheKey=()=>'live';
      m.userData.env0=b.env0; m.envMapIntensity=b.env0*(isNight?0.06:1); }
    m.needsUpdate=true;
  });
}
const _setLightLive=setLight;
setLight=function(night){ isNight=night; _setLightLive(night); applyBaked(); };
$('lDay').onclick=()=>setLight(false); $('lNight').onclick=()=>setLight(true);
$('tBaked').onchange=applyBaked;
const _setModeLive=setMode; setMode=function(m){ _setModeLive(m); applyBaked(); };
const _tCeilLive=$('tCeil').onchange; $('tCeil').onchange=e=>{ _tCeilLive(e); applyBaked(); };
applyBaked();
""".replace('__LM__', LM)
rep("$('lDay').onclick=()=>setLight(false); $('lNight').onclick=()=>setLight(true);",
    "$('lDay').onclick=()=>setLight(false); $('lNight').onclick=()=>setLight(true);" + block)

# textures from gen_textures.py (Sara 18-12): uniform rasilla (espiga + recta) and light oak, vertical grain
rep('<button id="vB">Variante B: tablero y franja antracita</button>',
    '<button id="vB">Variante B: tablero y franja antracita</button>\n    <button id="vA2">Variante A2: rasilla 28×14 recta</button>')
if embed:
    def b64t(n):
        return 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(HERE, 'tex', n), 'rb').read()).decode()
    TEX = json.dumps({k: {'col': b64t(f'{f}_web_col.jpg'), 'h': b64t(f'{f}_web_h.jpg')} for k, f in (('espiga', 'espiga'), ('recta', 'recta'), ('oak', 'roble_v'))})
else:
    TEX = '/*TEXTURES*/'
tex_block = r"""
// ---------- rasilla 28x14 uniforme (espiga y recta) + roble claro veta vertical (Blender gen_textures.py, Sara 18-12) ----------
(function(){
  const T=__TEX__;
  const load=src=>new Promise(r=>{const i=new Image(); i.onload=()=>r(i); i.src=src;});
  const hmap=(img,w,h,k)=>{const c=document.createElement('canvas'); c.width=w; c.height=h; c.getContext('2d').drawImage(img,0,0,w,h); return normalFromHeight(c,k);};
  const texRecta=new THREE.Texture(); texRecta.wrapS=texRecta.wrapT=THREE.RepeatWrapping; texRecta.encoding=THREE.sRGBEncoding; texRecta.anisotropy=8; texRecta.repeat.set(1/4.48,1/4.48);
  VAR.A2=false;
  const _applyVar0=applyVariants;
  applyVariants=function(){ _applyVar0();
    if(VAR.A){ matFloor.roughness=0.55; }
    if(VAR.A2){ matFloor.map=texRecta; matFloor.normalMap=texRecta.userData.normal||nFloor; matFloor.roughness=0.55; matFloor.normalScale.set(1,1); matFloor.needsUpdate=true; }
    $('vA2').classList.toggle('on',VAR.A2); if(VAR.A2) $('vBase').classList.remove('on'); };
  $('tGrid').onchange=applyVariants;
  $('vA').onclick=()=>{VAR.A=!VAR.A; if(VAR.A) VAR.A2=false; applyVariants();};
  $('vA2').onclick=()=>{VAR.A2=!VAR.A2; if(VAR.A2) VAR.A=false; applyVariants();};
  $('vBase').onclick=()=>{VAR.A=VAR.B=VAR.A2=false; applyVariants();};
  Promise.all([T.espiga.col,T.espiga.h,T.recta.col,T.recta.h,T.oak.col,T.oak.h].map(load)).then(([ec,eh,rc,rh,oc,oh])=>{
    texRasilla.image=ec; texRasilla.repeat.set(1/4.48,1/4.48); texRasilla.needsUpdate=true;
    const en=hmap(eh,1024,1024,2); en.repeat.set(1/4.48,1/4.48); texRasilla.userData.normal=en;
    texRecta.image=rc; texRecta.needsUpdate=true;
    const rn=hmap(rh,1024,1024,2); rn.repeat.set(1/4.48,1/4.48); texRecta.userData.normal=rn;
    const on=hmap(oh,256,512,0.6);
    varPanels.forEach(p=>{ const len=p.m.geometry.parameters.width;
      const t=new THREE.Texture(oc); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.encoding=THREE.sRGBEncoding; t.anisotropy=8; t.repeat.set(len/0.5,0.7); t.needsUpdate=true;
      const n=on.clone(); n.needsUpdate=true; n.repeat.copy(t.repeat);
      p.mat.map=t; p.mat.normalMap=n; p.mat.normalScale.set(.3,.3); p.mat.roughness=0.6; p.mat.needsUpdate=true; });
    applyVariants();
  });
})();
""".replace('__TEX__', TEX)
rep("$('tBaked').onchange=applyBaked;", "$('tBaked').onchange=applyBaked;" + tex_block)


# menu minimise + full screen (Sara 18-12)
rep('<meta name="viewport" content="width=device-width, initial-scale=1">', '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n<meta name="apple-mobile-web-app-title" content="R10 3D">')
rep('#tog{position:absolute;left:14px;top:14px;display:none;font-size:18px;padding:8px 12px;background:rgba(255,255,255,.94)}',
    '#bar{position:absolute;left:14px;top:14px;display:flex;gap:6px;z-index:5}\n'
    '  #bar button{font-size:14px;padding:8px 12px;background:rgba(255,255,255,.94);box-shadow:0 2px 10px rgba(0,0,0,.12)}\n'
    '  #tog{font-size:18px}\n  #bar button.on{background:rgba(34,34,34,.9);color:#fff}')
rep('@media (pointer:coarse){#tog{display:block} #ui{top:60px}}', '#ui{top:62px;max-height:calc(100vh - 110px)}\n  body.clean #note,body.clean #help{display:none}\n  body.clean #bar button:not(:hover){opacity:.55}')
rep('<button id="tog" title="Menú">☰</button>',
    '<div id="bar"><button id="tog" title="Mostrar / ocultar menú (tecla M)">☰</button><button id="fs" title="Pantalla completa (tecla F)">⛶ Pantalla completa</button></div>')
fs_js = r"""
// ---------- minimizar menú + pantalla completa (Sara 18-12) ----------
(function(){
  const ui=$('ui'), fsb=$('fs'), de=document.documentElement;
  const isFs=()=>!!(document.fullscreenElement||document.webkitFullscreenElement);
  const canFs=!!(de.requestFullscreen||de.webkitRequestFullscreen);
  const store=v=>{ try{ localStorage.setItem('r10_menu_hidden',v?'1':'0'); }catch(e){} };
  const setTog=()=>{ $('tog').textContent=ui.classList.contains('hid')?'☰ Menú':'✕'; };
  const setMenu=(hid,save)=>{ ui.classList.toggle('hid',hid); setTog(); if(save) store(hid); };
  $('tog').onclick=()=>setMenu(!ui.classList.contains('hid'),true);
  let pseudo=false;   // if the browser refuses (e.g. inside a frame), hide every overlay instead
  function toggleFs(){
    if(pseudo){ pseudo=false; upd(); return; }
    if(isFs()){ (document.exitFullscreen||document.webkitExitFullscreen).call(document); return; }
    try{ const p=(de.requestFullscreen||de.webkitRequestFullscreen).call(de); if(p&&p.catch) p.catch(()=>{}); }catch(e){}
    setTimeout(()=>{ if(!isFs()){ pseudo=true; upd(); } },400);
  }
  function upd(){ const on=isFs()||pseudo; fsb.textContent=on?'⤡ Salir de pantalla completa':'⛶ Pantalla completa'; fsb.classList.toggle('on',on);
    document.body.classList.toggle('clean',on); if(on) setMenu(true,false); setTimeout(resize,60); }
  if(!canFs) fsb.style.display='none';   // e.g. iPhone Safari
  fsb.onclick=toggleFs;
  document.addEventListener('fullscreenchange',upd); document.addEventListener('webkitfullscreenchange',upd);
  addEventListener('keydown',e=>{ if(e.target.tagName==='INPUT') return; if(e.code==='KeyM'||e.code==='KeyH') $('tog').click(); if(e.code==='KeyF') toggleFs(); });
  let saved=null; try{ saved=localStorage.getItem('r10_menu_hidden'); }catch(e){}
  setMenu(saved!=null ? saved==='1' : matchMedia('(max-width:700px)').matches, false);
})();
"""

# galvanized tray instead of Rejiband (Sara 18-12)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tray_patch.py'), encoding='utf-8').read())
i0 = s.index(TRAY_OLD_START); i1 = s.index(TRAY_OLD_END)
assert s.count(TRAY_OLD_START) == 1 and i1 > i0
s = s[:i0] + TRAY_NEW + s[i1:]
rep("LI.regiban.forEach(r=>{", TRAY_LIB + "LI.regiban.forEach(r=>{")
rep("Rejiband + tira LED + luminarias", "Bandeja galvanizada + tira LED + luminarias")
rep("new THREE.LineBasicMaterial({color:0x8a8d90})", "new THREE.LineBasicMaterial({color:0x6f7376})")

# 60x60 floor in one uniform colour (Sara 18-12): drop the mottled tone overlay
rep("// mottled cement tone in the colour map too\n", "// (Sara 18-12) floor colour kept uniform: no mottled overlay\nif(false)")

# remove the 4 downpipes (bajantes) in front of pillars / wall (Sara 18-12)
rep("M.walls.forEach(w=>{", "{ const BAJ=[[33.0,56.44],[31.23,52.42],[13.82,39.64],[8.73,35.12]];\n  M.walls=M.walls.filter(w=>{ const n=w.o.length, cx=w.o.reduce((s,p)=>s+p[0],0)/n, cy=w.o.reduce((s,p)=>s+p[1],0)/n; return !BAJ.some(([x,y])=>Math.hypot(cx-x,cy-y)<0.1); }); }\nM.walls.forEach(w=>{")
rep("requestAnimationFrame(loop);\n</script>", "requestAnimationFrame(loop);\n" + fs_js + "</script>")

open(dst, 'w', encoding='utf-8').write(s)
print('patched', dst, len(s)//1024, 'KB')
