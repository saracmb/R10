import json,numpy as np,cv2
R=50
wall=cv2.imread('/tmp/r10/wall.png',0)
lines=np.load('/tmp/r10/lines.npy')
g=json.load(open('/tmp/r10/green.json'))
H,W=wall.shape
# floor
k=lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
bar=cv2.dilate(lines,k(9))
for poly in g['green']:
    cv2.polylines(bar,[np.int32(np.array(poly)*R)],True,255,2)
# crop to building zone (avoid page frame and neighbor lines)
x0,y0,x1,y1=int(2.6*R),int(18.45*R),int(39.3*R),int(57.2*R)
zone=np.zeros_like(bar); zone[y0:y1,x0:x1]=1
barc=cv2.morphologyEx(bar*zone,cv2.MORPH_CLOSE,k(int(2.6*R)))
ff=np.where(barc>0,255,0).astype(np.uint8).copy()
mask=np.zeros((H+2,W+2),np.uint8)
cv2.floodFill(ff,mask,(10,10),128)
out=(ff==128).astype(np.uint8)
free=(cv2.dilate(bar*zone,k(3))==0).astype(np.uint8)
# zone outside is free too
free[zone==0]=1
for i in range(int(1.5*R)//2):
    out=cv2.dilate(out,k(5))&(free|out)
floor=np.where(out>0,0,255).astype(np.uint8)
floor=cv2.morphologyEx(floor,cv2.MORPH_OPEN,k(25));floor=cv2.morphologyEx(floor,cv2.MORPH_CLOSE,k(40))
n,lab,st,_=cv2.connectedComponentsWithStats(floor)
big=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); floor=np.where(lab==big,255,0).astype(np.uint8)
cv2.imwrite('/tmp/r10/floor.png',floor)
def polys(m,eps=1.0,minarea=2):
    cs,hi=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    out=[]
    if hi is None: return out
    hi=hi[0]
    for i,c in enumerate(cs):
        if hi[i][3]!=-1 or cv2.contourArea(c)<minarea: continue
        outer=cv2.approxPolyDP(c,eps,True)[:,0]/R
        holes=[]; j=hi[i][2]
        while j!=-1:
            if cv2.contourArea(cs[j])>=minarea: holes.append((cv2.approxPolyDP(cs[j],eps,True)[:,0]/R).round(3).tolist())
            j=hi[j][0]
        a=cv2.contourArea(c)/R/R; x,y,w,h=cv2.boundingRect(c)
        out.append({'o':outer.round(3).tolist(),'h':holes,'a':round(a,3),'wh':[w/R,h/R]})
    return out
fl=polys(floor,eps=2)
wl=polys(wall)
bath=json.load(open('/tmp/r10/bath.json'))
# glass along green segments, outward offset
glass=[]
for poly in g['green']:
    P=np.array(poly); 
    # principal axis endpoints
    c=P.mean(0); u,s,vt=np.linalg.svd(P-c); d=vt[0]; t=(P-c)@d
    a=c+d*t.min(); b=c+d*t.max()
    if np.linalg.norm(b-a)<0.3: continue
    nrm=np.array([-d[1],d[0]])
    probe=c+nrm*0.6
    if floor[int(probe[1]*R),int(probe[0]*R)]>0: nrm=-nrm  # point outward
    glass.append({'a':a.round(3).tolist(),'b':b.round(3).tolist(),'n':nrm.round(4).tolist()})
area=cv2.countNonZero(floor)/R/R
json.dump({'floor':fl,'walls':wl,'bath':bath,'glass':glass,'H':2.5},open('/tmp/r10/model.json','w'))
print('floor m2',round(area,1),'walls',len(wl),'glass',len(glass),'bath',len(bath))
