import pymupdf,sys,json,numpy as np,cv2
from scipy import ndimage as ndi
d=pymupdf.open(sys.argv[1]); p=d[1]
S=72/25.4*5; R=50  # px per m
W,H=int(p.rect.width/S*R)+1,int(p.rect.height/S*R)+1
def P(pt): return (pt.x/S*R, pt.y/S*R)
def polys(x):
    out=[]
    for it in x['items']:
        if it[0]=='l': out.append([P(it[1]),P(it[2])])
        elif it[0]=='re': r=it[1]; out.append([P(r.tl),P(r.tr),P(r.br),P(r.bl)])
        elif it[0]=='qu': q=it[1]; out.append([P(q.ul),P(q.ur),P(q.lr),P(q.ll)])
        elif it[0]=='c': out.append([P(it[1]),P(it[2]),P(it[3]),P(it[4])])
    return out
excl=[(185,212,243,227),(282,238,350,253),(193,779,260,793)]  # label text boxes (pt)
def inex(r):
    cx,cy=(r.x0+r.x1)/2,(r.y0+r.y1)/2
    return cy<110 or any(a<=cx<=c and b<=cy<=e for a,b,c,e in excl)
BATH=(31.9,42.7,38.95,47.4)
wall=np.zeros((H,W),np.uint8); green=[]; bath=np.zeros((H,W),np.uint8); lines=np.zeros((H,W),np.uint8)
for x in p.get_drawings():
    r=x['rect']
    if inex(r): continue
    if x['type']=='f' and x['fill']==(0,0,0):
        if any(it[0]=='c' for it in x['items']): continue
        # fill: draw each item path as one polygon (assumes subpaths)
        pts=[]
        for pl in polys(x): pts+=pl
        # use the pdf path closure: fill by item polygons collectively
        cv2.fillPoly(wall,[np.int32(np.round(pl)) for pl in polys(x) if len(pl)>2] or [np.int32(np.round(pts))],255)
        if all(it[0]=='l' for it in x['items']):
            cv2.fillPoly(wall,[np.int32(np.round(pts))],255)
    elif x['type']=='f' and x['fill'][1]>0.7:
        green.append([[a/R,b/R] for pl in polys(x) for a,b in pl])
    elif x['type']=='s':
        mx=(r.x0+r.x1)/2/S; my=(r.y0+r.y1)/2/S
        rr=[v/S for v in (r.x0,r.y0,r.x1,r.y1)]
        if rr[0]>=BATH[0]-.1 and rr[2]<=BATH[2]+.1 and rr[1]>=BATH[1]-.1 and rr[3]<=BATH[3]+.1:
            for pl in polys(x): cv2.polylines(bath,[np.int32(np.round(pl))],False,255,1)
        if r.x0/S>2 and r.x1/S<40 and r.y1/S<58:
            for pl in polys(x): cv2.polylines(lines,[np.int32(np.round(pl))],False,255,1)
cv2.imwrite('/tmp/r10/wall_raw.png',wall)
k=lambda n: cv2.getStructuringElement(cv2.MORPH_RECT,(n,n))
wallo=cv2.morphologyEx(wall,cv2.MORPH_OPEN,k(3))
bathc=cv2.morphologyEx(bath,cv2.MORPH_CLOSE,k(6)); batho=cv2.morphologyEx(bathc,cv2.MORPH_OPEN,k(3))
cv2.imwrite('/tmp/r10/wall.png',wallo); cv2.imwrite('/tmp/r10/bath.png',batho)
np.save('/tmp/r10/lines.npy',lines|wall)
json.dump({'green':green,'W':W,'H':H,'R':R},open('/tmp/r10/green.json','w'))
