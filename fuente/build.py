import json
m=json.load(open('/tmp/r10/model.json'))
# dedupe glass
seen=set(); gl=[]
for g in m['glass']:
    key=tuple(round(v,1) for v in g['a']+g['b'])
    if key in seen: continue
    seen.add(key); gl.append(g)
m['glass']=gl
for w in m['walls']:
    a=w['a']; wh=w['wh']
    w['t']='mull' if a<0.1 else ('pillar' if a<1.3 and max(wh)<1.7 and not w['h'] else 'wall')
    if w['t']=='pillar':
        import numpy as np
        P=np.array(w['o']); c=P.mean(0); r=np.abs(P-c).max()
        def dseg(g):
            A=np.array(g['a']);B=np.array(g['b']);d=B-A;t=np.clip(((c-A)@d)/(d@d),0,1);return np.linalg.norm(A+t*d-c)
        if min(dseg(g) for g in m['glass'])<r+0.45: w['t']='pfach'
three=open('/tmp/three/package/build/three.min.js').read()
orbit=open('/tmp/three/package/examples/js/controls/OrbitControls.js').read()
html=open('/tmp/r10s/viewer.html').read()
rect=open('/tmp/three/package/examples/js/lights/RectAreaLightUniformsLib.js').read()
lights=open('/tmp/r10/lights.json').read()
html=html.replace('/*ROOMENV*/',open('/tmp/three/package/examples/js/environments/RoomEnvironment.js').read()).replace('/*AO*/',open('/tmp/r10/ao.json').read())
html=html.replace('/*CLIMA*/',open('/tmp/r10/clima.json').read())
html=html.replace('/*RECTLIB*/',rect).replace('/*LIGHTS*/',lights)
html=html.replace('/*THREE*/',three).replace('/*ORBIT*/',orbit).replace('/*MODEL*/',json.dumps(m,separators=(',',':')))
open('/tmp/r10/out/R10_modelo3D.html','w').write(html)
print(len(html)//1024,'KB, glass',len(gl))
