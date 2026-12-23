"""펠트 강아지 컷에서 두 눈·코 찾기. 털에 검은·회청 무늬가 있는 견종(요크셔 안장, 비글 등)도 무늬를 눈으로 잡지 않게,
아주 어둡고(밝기<0.14) 둥글고 작은 덩어리만, 강아지 키의 위쪽 60% 안에서 고른다."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
def find(im):
    A=np.asarray(im.convert('RGBA')).astype(float); a=A[...,3]>128
    if not a.any(): return None
    ys,xs=np.where(a); y0,y1=ys.min(),ys.max(); H=y1-y0
    L=(0.299*A[...,0]+0.587*A[...,1]+0.114*A[...,2])/255
    lab,n=ndi.label((L<0.14)&a); cand=[]
    for i,sl in enumerate(ndi.find_objects(lab)):
        m=lab[sl]==i+1; ar=m.sum(); h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        cy,cx=ndi.center_of_mass(lab==i+1)
        if ar<15 or ar>0.012*a.sum()+400: continue
        if ar/(h*w)<0.5 or max(h,w)>2.6*min(h,w): continue
        if cy>y0+0.6*H: continue
        cand.append((ar,cy,cx))
    if len(cand)<3: return None
    cand=sorted(cand,reverse=True)[:3]
    return [(c[1],c[2]) for c in cand]
def size(im):
    p=find(im)
    if not p: return None
    D=lambda u,v: float(np.hypot(u[0]-v[0],u[1]-v[1]))
    return D(p[0],p[1])+D(p[1],p[2])+D(p[0],p[2])
