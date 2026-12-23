"""밥·물 키 컷의 그릇 자국 지우기(12-23 검수: 입 밑에 하얀 초승달·회색 덩어리가 남음). 털색 견종 전용.
key_green이 지운 그릇 자리(포메 그릇 그림 - 포메 그릇 없는 그림)를 1.7배 넓힌 타원 안에서, 털이 아닌 무채색(흰·회색, 옵션으로 검정) 픽셀을 지우고
몸통에서 떨어진 작은 조각을 치운다. 흰 털 견종(진돗개·비숑·말티즈)은 털과 구분이 안 돼서 쓰지 않는다.
사용: python3 -I bowlclean.py <key 폴더> [--dark]"""
import sys, os, numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
d=sys.argv[1]; dark='--dark' in sys.argv; white='--white' in sys.argv;   # --white: 흰 털 견종은 색으로 못 지우니 몸에서 떨어진 조각만 치움
R='/home/user/gureum-garden/assets/room3d'
for k in ['eat1n','eat2n','eat3n','water1n','water2n','water3n']:
    p=f'{d}/{k}.png'
    if not os.path.exists(p): continue
    A=np.asarray(Image.open(f'{R}/mot_{k[:-1]}.webp').convert('RGBA'))[...,3]>40
    Bm=np.asarray(Image.open(f'{R}/mot_{k}.webp').convert('RGBA'))[...,3]>40
    Dm=A&~Bm; ys,xs=np.nonzero(Dm)
    if not len(xs): continue
    im=np.asarray(Image.open(p).convert('RGBA')).copy(); H,W=im.shape[:2]
    cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; rx,ry=(xs.max()-xs.min())/2*1.7+8,(ys.max()-ys.min())/2*1.7+8
    yy,xx=np.mgrid[0:H,0:W]; reg=((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
    L=cv2.cvtColor(np.ascontiguousarray(im[...,:3].astype(np.float32)/255),cv2.COLOR_RGB2LAB); C=np.hypot(L[...,1],L[...,2])
    CT=float(os.environ.get("BC_C","14")); bad=reg&(im[...,3]>0)&(C<CT)&(L[...,0]>40)
    if dark: bad|=reg&(im[...,3]>0)&(C<12)&(L[...,0]<30)
    if white: bad=reg&(yy>cy+float(os.environ.get('BC_LOW','0')))&(im[...,3]>0)   # 흰 털: 그릇 자리 타원 아래쪽 절반(그릇 앞 테두리가 남는 곳)을 통째로 지움
    im[...,3][bad]=0
    a=im[...,3]>20; lab,n=ndi.label(a)
    if n>1:
        sz=ndi.sum(a,lab,range(1,n+1)); keep=np.argmax(sz)+1
        for i in range(1,n+1):
            if i!=keep and sz[i-1]<400: im[...,3][lab==i]=0
    Image.fromarray(im,'RGBA').save(p); print(k,int(bad.sum()),end='  ')
print()
