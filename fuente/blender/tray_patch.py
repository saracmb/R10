# ---------- galvanized sheet-steel cable tray instead of Rejiband (Sara 18-12) ----------
# Applied by patch_viewer.py: replaces the wire-mesh geometry with a perforated U tray 400x60,
# folded return lips, threaded-rod hangers every 1.5 m. Same route, height and LED strip.
TRAY_OLD_START = "  // longitudinal wires: bottom (every 5 cm) + 2 sides x 2 wires\n"
TRAY_OLD_END = "  // hangers every 1.5 m\n"
TRAY_NEW = r"""  // galvanized perforated sheet-steel tray: bottom + 2 sides + folded return lips
  {
    const mid=a.clone().add(b).multiplyScalar(.5), ang=Math.atan2(-(b.y-a.y),b.x-a.x), T=0.0015, LIP=0.012;
    const part=(w,h,o,z,mat)=>{ const c=mid.clone().addScaledVector(N,o); const m=new THREE.Mesh(new THREE.BoxGeometry(len,h,w),mat);
      m.position.copy(W3(c.x,c.y,z)); m.rotation.y=ang; m.castShadow=true; m.receiveShadow=true; G.tray.add(m); return m; };
    const base=part(TRAY_W,T,TRAY_W/2,trayBottom+T/2,trayMat(len,'base'));
    [[T/2,T/2+LIP/2],[TRAY_W-T/2,TRAY_W-T/2-LIP/2]].forEach(([o,ol])=>{
      part(T,TRAY_H,o,trayBottom+TRAY_H/2,trayMat(len,'side'));
      part(LIP,T,ol,trayBottom+TRAY_H-T/2,trayMat(len,'lip'));
    });
  }
"""
TRAY_LIB = r"""
// galvanized sheet texture (spangle + slots), shared by all tray parts
const trayTex=(()=>{
  const mk=(slots)=>{ const c=document.createElement('canvas'); c.width=512; c.height=256; const x=c.getContext('2d');
    x.fillStyle='#b8bcbf'; x.fillRect(0,0,512,256);
    for(let i=0;i<260;i++){ const r=8+Math.random()*26, g=170+Math.random()*45|0; x.fillStyle=`rgba(${g},${g+3},${g+6},.35)`;
      const px=Math.random()*512, py=Math.random()*256; x.beginPath(); for(let k=0;k<6;k++){ const t=k/6*Math.PI*2+Math.random()*.6, rr=r*(.6+Math.random()*.5); x.lineTo(px+Math.cos(t)*rr, py+Math.sin(t)*rr); } x.fill(); }
    if(slots){ x.fillStyle='#2a2c2e'; for(let col=0;col<8;col++) for(let row=0;row<4;row++){ const cx=32+col*64+(row%2)*32, cy=32+row*64; x.beginPath(); x.roundRect?x.roundRect(cx-14,cy-4,28,8,4):x.rect(cx-14,cy-4,28,8); x.fill(); } }
    const t=new THREE.CanvasTexture(c); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.encoding=THREE.sRGBEncoding; t.anisotropy=8; return t; };
  return {base:mk(true), side:mk(false)};
})();
const trayMats={};
function trayMat(len,kind){
  const key=kind+':'+len.toFixed(2); if(trayMats[key]) return trayMats[key];
  const src=kind==='base'?trayTex.base:trayTex.side, t=src.clone(); t.needsUpdate=true;
  t.repeat.set(len/0.5, kind==='base'?TRAY_W/0.25:1);   // 50 cm per tile along the tray, slots ~6 cm apart
  return trayMats[key]=new THREE.MeshStandardMaterial({color:0xffffff,map:t,metalness:0.45,roughness:0.42,envMapIntensity:1.2,emissive:0x34373a,emissiveMap:t});
}
"""
