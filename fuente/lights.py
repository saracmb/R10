import cv2,numpy as np,json
R=100; DX,DY=0.017,0.432
red=cv2.imread('/tmp/r10/red.png',0); _im=cv2.imread('/tmp/r10/L9.png').astype(int); _b,_g,_r=_im[:,:,0],_im[:,:,1],_im[:,:,2]
gray=((abs(_r-_g)<10)&(abs(_g-_b)<10)&(_r>150)&(_r<240)).astype(np.uint8)*255
H,W=red.shape
def ok(x,y): return y>18.3 and not (x>32 and y<31.5)
# LED thick lines
thick=cv2.morphologyEx(red,cv2.MORPH_OPEN,np.ones((4,4),np.uint8))
segs=cv2.HoughLinesP(thick,1,np.pi/180,80,minLineLength=150,maxLineGap=25)
L=[]
for s in segs.reshape(-1,4):
    x1,y1,x2,y2=[v/R for v in s]
    if not(ok(x1,y1) and ok(x2,y2)): continue
    L.append([x1,y1,x2,y2])
# merge collinear duplicates: snap axis-aligned
def merge(L):
    out=[]
    for x1,y1,x2,y2 in L:
        if abs(y1-y2)<0.05: k=('h',round((y1+y2)/2/0.3)); a,b=sorted([x1,x2])
        elif abs(x1-x2)<0.05: k=('v',round((x1+x2)/2/0.3)); a,b=sorted([y1,y2])
        else: continue
        out.append([k,a,b,(y1+y2)/2 if k[0]=='h' else (x1+x2)/2])
    out.sort(key=lambda t:(t[0],t[1]))
    res=[]
    for k,a,b,c in out:
        if res and res[-1][0]==k and a<=res[-1][2]+0.3: res[-1][2]=max(res[-1][2],b)
        else: res.append([k,a,b,c])
    segs=[]
    for k,a,b,c in res:
        if b-a<1.0: continue
        if k[0]=='v' and c>31: continue  # bathroom hatch
        segs.append([a,c,b,c] if k[0]=='h' else [c,a,c,b])
    return segs
led=merge(L)
# regiban side: probe gray density on each side
regi=[]
for x1,y1,x2,y2 in led:
    d=np.array([x2-x1,y2-y1]); l=np.linalg.norm(d); d/=l; n=np.array([-d[1],d[0]])
    best=None
    for sgn in (1,-1):
        for off in np.arange(0.15,0.8,0.02):
            cnt=0;tot=0
            for t in np.linspace(0.1,l-0.1,60):
                p=np.array([x1,y1])+d*t+n*sgn*off
                px,py=int(p[0]*R),int(p[1]*R)
                tot+=1; cnt+= gray[max(0,py-1):py+2,max(0,px-1):px+2].max()>0
            if best is None or cnt/tot>best[0]: best=(cnt/tot,sgn,off)
    regi.append({'seg':[float(round(v,3)) for v in (x1+DX,y1+DY,x2+DX,y2+DY)],'n':[float(v) for v in n*best[1]],'w':float(round(best[2],2)),'score':float(round(best[0],2))})
# symbols
b=cv2.GaussianBlur(red,(3,3),0)
C=cv2.HoughCircles(b,cv2.HOUGH_GRADIENT,dp=1,minDist=15,param1=100,param2=14,minRadius=7,maxRadius=16)[0]
spots=[];down=[]
def near(L,x,y): return any((x-a)**2+(y-c)**2<0.25**2 for a,c in L)
for x,y,r in C:
    cx,cy=x/R,y/R
    if not ok(cx,cy): continue
    xi,yi=int(x),int(y); k=int(r*0.5)
    corners=sum(red[yy-1:yy+2,xx-1:xx+2].any() for xx,yy in ((xi-k,yi-k),(xi+k,yi-k),(xi-k,yi+k),(xi+k,yi+k)))
    inbath = cx>32.0 and 42.3<cy+DY<47.4
    k2=int(r*0.85)
    corners2=sum(red[yy-1:yy+2,xx-1:xx+2].any() for xx,yy in ((xi-k2,yi-k2),(xi+k2,yi-k2),(xi-k2,yi+k2),(xi+k2,yi+k2)))
    if (inbath and corners2>=2) or (not inbath and corners>=3): continue
    X,Y=round(float(cx+DX),3),round(float(cy+DY),3)
    if inbath:
        if not near(down,X,Y): down.append([X,Y])
    else:
        if not red[yi-5:yi+6,xi-5:xi+6].any(): continue
        if not near(spots,X,Y): spots.append([X,Y])
n,lab,st,cen=cv2.connectedComponentsWithStats(red)
emerg=[]
for i in range(1,n):
    x,y,w,h,a=st[i]; cx,cy=cen[i]/R
    if ok(cx,cy) and 0.03<=w/R<=0.09 and 0.03<=h/R<=0.09 and a/(w*h)>0.6 and not near(spots,cx+DX,cy+DY) and not near(down,cx+DX,cy+DY):
        emerg.append([round(float(cx+DX),3),round(float(cy+DY),3)])
# dedupe parallel led segments
ded=[]
for r_ in regi:
    s_=r_['seg']
    if any(abs(s_[0]-q['seg'][0])<0.12 and abs(s_[1]-q['seg'][1])<0.12 and abs(s_[2]-q['seg'][2])<0.12 and abs(s_[3]-q['seg'][3])<0.12 for q in ded): continue
    r_['w']=0.40; ded.append(r_)
regi=ded
json.dump({'led':[r['seg'] for r in regi],'regiban':regi,'spots':spots,'down':down,'emerg':emerg},open('/tmp/r10/lights.json','w'))
for r in regi: print(r)
print('spots',len(spots),'down',len(down),'emerg',len(emerg))
