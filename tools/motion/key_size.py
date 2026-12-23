"""견종 키 컷(46장) 얼굴 크기 맞추기(12-23 사용자: "모든 모션의 크기가 같아야 함, 중간에 하나씩 크거나 작은 거 땜에 불룩거림").
뮤즈 키 컷은 컷마다 전체 키는 같게 맞춰져 있지만 얼굴 크기가 들쭉날쭉하다. 얼굴이 보이는 키 컷마다
두 눈·코 삼각형 둘레를 재서, 서기 키(idle1~6) 중앙값과의 차이의 제곱근만큼 컷 전체를 키우거나 줄인다(얼굴·몸 반반, 최대 ±7%).
발바닥 선·가로 가운데 고정. 얼굴을 못 찾거나 25% 넘게 다른 컷(눈 감음·고개 숙임·뒤집힘)은 건드리지 않는다.
사용: python3 -I key_size.py <견종 key 폴더> [--dry]"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi
d=sys.argv[1]; dry='--dry' in sys.argv
def face(im):
    A=np.asarray(im).astype(float); a=A[...,3]>128
    L=(0.299*A[...,0]+0.587*A[...,1]+0.114*A[...,2])/255
    lab,n=ndi.label((L<0.2)&a)
    if n<3: return None
    s=ndi.sum((L<0.2)&a,lab,range(1,n+1)); idx=np.argsort(-s)[:3]
    if s[idx[2]]<20: return None
    c=[ndi.center_of_mass(lab==i+1) for i in idx]
    D=lambda p,q: np.hypot(p[0]-q[0],p[1]-q[1])
    return D(c[0],c[1])+D(c[1],c[2])+D(c[0],c[2])
ks=sorted(f[:-4] for f in os.listdir(d) if f.endswith('.png') and not f.startswith('pome_walk'))
F={k:face(Image.open(f'{d}/{k}.png').convert('RGBA')) for k in ks}
base=[F[k] for k in ks if k.startswith('idle') and F[k]]
med=float(np.median(base)) if base else float(np.median([v for v in F.values() if v]))
for k in ks:
    f=F[k]; r=(f/med) if f else None; s=1.0
    if r and abs(r-1)<=0.25: s=min(1.07,max(0.93,(1/r)**0.5))
    print(f"{k}:{'--' if r is None else f'{r:.2f}'}>{s:.2f}",end=' ')
    if dry or abs(s-1)<0.005: continue
    p=f'{d}/{k}.png'; im=Image.open(p).convert('RGBA'); bb=im.getbbox(); sub=im.crop(bb)
    nw,nh=round(sub.width*s),round(sub.height*s); sub=sub.resize((nw,nh),Image.LANCZOS)
    cx=(bb[0]+bb[2])/2; x=int(round(cx-nw/2)); y=bb[3]-nh
    o=Image.new('RGBA',im.size,(0,0,0,0)); o.alpha_composite(sub.crop((max(0,-x),max(0,-y),min(nw,im.width-x),min(nh,im.height-y))),(max(0,x),max(0,y))); o.save(p)
print()
