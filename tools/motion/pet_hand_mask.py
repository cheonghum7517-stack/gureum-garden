"""쓰담 컷(mot_pet_s*.webp)의 사람 손을 알파 254로 표시 — dog-look.js recolorCanvas가 254는 털색을 안 입힌다. 사용: python3 -I pet_hand_mask.py <견종 폴더>..."""
import sys,glob,numpy as np
from PIL import Image
from scipy import ndimage as ndi
def handmask(a):
    r,g,b=[a[...,i].astype(float) for i in range(3)]; al=a[...,3]
    mx=np.maximum(np.maximum(r,g),b); mn=np.minimum(np.minimum(r,g),b); d=mx-mn+1e-6
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60; s=(mx-mn)/(mx+1e-6); L=mx/255
    import os; HM=float(os.environ.get("HAND_HMAX","28")); SMIN=float(os.environ.get("HAND_SMIN","0.2")); SMAX=float(os.environ.get("HAND_SMAX","0.47")); LMIN=float(os.environ.get("HAND_LMIN","0.55"))
    skin=(al>20)&(h>=5)&(h<=HM)&(s>SMIN)&(s<SMAX)&(L>LMIN)
    skin=ndi.binary_opening(ndi.binary_closing(skin,iterations=1),iterations=1)
    lb,n=ndi.label(skin)
    seeds=set(np.unique(lb[:,:3]))|set(np.unique(lb[:3,:int(a.shape[1]*0.6)]))
    seeds.discard(0)
    m=np.isin(lb,list(seeds))
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=4))&(al>20)
    return ndi.binary_dilation(m,iterations=1)&(al>20)
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d+'/mot_pet_s*.webp')):
        a=np.array(Image.open(f).convert('RGBA'))
        m=handmask(a); a[...,3]=np.where(a[...,3]==254,255,a[...,3]); a[...,3]=np.where(m,np.minimum(a[...,3],254),a[...,3])
        # 254 = 손(털색 안 입힘) 표시. 손 가장자리 반투명(<254)은 그대로라 거의 안 물듦
        a[...,3]=np.where(m&(a[...,3]>=250),254,a[...,3])
        Image.fromarray(a,'RGBA').save(f,'WEBP',quality=92,method=6)
    print(d,'ok')
