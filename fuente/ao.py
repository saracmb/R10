# baked ambient occlusion for floor and ceiling from the wall/pillar mask (+ facade panels)
import json,numpy as np,cv2,base64
R=50
wall=cv2.imread('/tmp/r10/wall.png',0)>0
m=json.load(open('/tmp/r10/model.json'))
floor=cv2.imread('/tmp/r10/floor.png',0)>0
occ=wall.copy().astype(np.uint8)
for g in m['glass']:  # panel line
    a=np.array(g['a'])*R; b=np.array(g['b'])*R
    cv2.line(occ,tuple(a.astype(int)),tuple(b.astype(int)),1,2)
bath=json.load(open('/tmp/r10/bath.json'))
for o in bath: cv2.fillPoly(occ,[np.int32(np.array(o)*R)],1)
# outside of floor also occludes (walls at boundary)
occ=occ|(~floor).astype(np.uint8)
d=cv2.distanceTransform((1-occ).astype(np.uint8),cv2.DIST_L2,5)/R  # metres to nearest occluder
ao=1-0.55*np.exp(-d/0.22)-0.18*np.exp(-d/0.9)
ao=np.clip(ao,0,1)
xs=[p[0] for f in m['floor'] for p in f['o']]; ys=[p[1] for f in m['floor'] for p in f['o']]
x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
crop=ao[int(y0*R):int(y1*R)+1,int(x0*R):int(x1*R)+1]
crop=cv2.resize(crop,None,fx=0.5,fy=0.5,interpolation=cv2.INTER_AREA)  # 4 cm/px
img=(crop*255).astype(np.uint8)
ok,buf=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,85])
json.dump({'bbox':[x0,y0,x1,y1],'img':'data:image/jpeg;base64,'+base64.b64encode(buf).decode()},open('/tmp/r10/ao.json','w'))
cv2.imwrite('/tmp/r10/ao_prev.png',img)
print(img.shape,len(buf)//1024,'KB')
