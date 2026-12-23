"""걷기 8컷 크기 맞추기(12-23 사용자: "다른 개로 해결하지 말고 크기가 다른 애들 크기를 맞추면 된다").
견종이 그린 원본 컷을 그대로 쓰고, 컷마다 얼굴 크기(두 눈·코 삼각형 둘레)와 몸 면적을 8컷 중앙값과 비교해, 둘의 차이를 반반 섞은 만큼 컷 전체를 키우거나 줄인다.
뮤즈 그림은 컷마다 전체 키는 같게 들어왔지만 얼굴 크기가 달라서 걸을 때 머리가 불룩거렸다.
발바닥 선·가로 가운데는 고정. 눈·코를 못 찾았거나 차이가 25% 넘는 컷(그림 자체가 다른 컷)은 건드리지 않는다. 얼굴 차이의 제곱근만큼(얼굴·몸 반반), 최대 ±7%.
사용: python3 -I walk_size.py <원본 폴더> <출력 폴더>"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
def face(im):
    A=np.asarray(im).astype(float); a=A[...,3]>128
    L=(0.299*A[...,0]+0.587*A[...,1]+0.114*A[...,2])/255
    lab,n=ndi.label((L<0.2)&a)
    if n<3: return None
    s=ndi.sum((L<0.2)&a,lab,range(1,n+1)); idx=np.argsort(-s)[:3]
    c=[ndi.center_of_mass(lab==i+1) for i in idx]
    d=lambda p,q: np.hypot(p[0]-q[0],p[1]-q[1])
    return d(c[0],c[1])+d(c[1],c[2])+d(c[0],c[2])
area=lambda im:float((np.asarray(im)[...,3]>128).sum())
ims=[Image.open(os.path.join(src,f'pome_walk_f{i}.webp')).convert('RGBA') for i in range(1,9)]
F=[face(im) for im in ims]; med=float(np.median([f for f in F if f]))
AR=[area(im) for im in ims]; mea=float(np.median(AR))
for i,(im,f,ar) in enumerate(zip(ims,F,AR)):
    s=1.0
    sf=(med/f)**0.5 if f and abs(med/f-1)<=0.25 else 1.0   # 얼굴 차이 절반
    sa=(mea/ar)**0.25                                        # 몸 면적 차이 절반(길이 기준)
    s=min(1.07,max(0.93,sf*sa))
    if abs(s-1)>0.005:
        bb=im.getbbox(); sub=im.crop(bb); nw,nh=round(sub.width*s),round(sub.height*s)
        sub=sub.resize((nw,nh),Image.LANCZOS); cx=(bb[0]+bb[2])/2
        x=int(round(cx-nw/2)); y=bb[3]-nh
        o=Image.new('RGBA',im.size,(0,0,0,0)); o.alpha_composite(sub.crop((max(0,-x),max(0,-y),min(nw,im.width-x),min(nh,im.height-y))),(max(0,x),max(0,y))); im=o
    im.save(os.path.join(out,f'pome_walk_f{i+1}.webp'),'WEBP',quality=92,method=6)
    print(f'f{i+1} x{s:.2f}',end='  ')
print()
