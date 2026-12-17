import pymupdf,sys,json,numpy as np,cv2
d=pymupdf.open(sys.argv[1]); p=d[3]; S=72/25.4*20; R=100
DX,DY=29.57,38.32
m=np.zeros((1200,1200),np.uint8)
for x in p.get_drawings():
  if x['type']=='s' and x['color'] and x['color'][0]>0.9:
    for it in x['items']:
      a,b=it[1],it[2]
      cv2.line(m,(int(a.x/S*R),int(a.y/S*R)),(int(b.x/S*R),int(b.y/S*R)),255,1)
k=cv2.getStructuringElement(cv2.MORPH_RECT,(5,5))
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,k)
cv2.imwrite('/tmp/r10/hatch.png',255-m)
cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
polys=[]
for c in cs:
  if cv2.contourArea(c)<20: continue
  c=cv2.approxPolyDP(c,1.5,True)
  polys.append([[pt[0][0]/R+DX,pt[0][1]/R+DY] for pt in c])
print(len(polys))
json.dump(polys,open('/tmp/r10/bath.json','w'))
