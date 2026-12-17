import pymupdf,sys,json,numpy as np,cv2
d=pymupdf.open(sys.argv[1]); S=72/25.4*5; R=100; DX,DY=0.665,0.58
pm=d[10].get_pixmap(matrix=pymupdf.Matrix(R/S,R/S))
im=np.frombuffer(pm.samples,np.uint8).reshape(pm.height,pm.width,pm.n)[:,:,:3].astype(int)
r,g,b=im[:,:,0],im[:,:,1],im[:,:,2]
m=((b-r>50)&(b>120)).astype(np.uint8)*255
mc=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
n,lab,st,cen=cv2.connectedComponentsWithStats(mc)
units=[]
for i in range(1,n):
    x,y,w,h,a=st[i]
    W,H=w/R,h/R
    if max(W,H)<0.4 or max(W,H)>1.6 or min(W,H)>0.4: continue
    cy=(y+h/2)/R; cx=(x+w/2)/R
    if cy<18: continue  # legend / labels
    sub=m[y:y+h,x:x+w]; dens=(sub>0).mean()
    lum=im[y:y+h,x:x+w][sub>0].mean()
    units.append({'x':round(float(cx+DX),3),'y':round(float(cy+DY),3),'w':round(float(W),2),'h':round(float(H),2),'dens':round(float(dens),2),'lum':round(float(lum),0)})
for u in units: print(u)
json.dump(units,open('/tmp/r10/clima_raw.json','w'))
