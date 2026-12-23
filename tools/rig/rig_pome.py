"""시안(12-23 '그림 1장 움직이기'): 포메 서 있는 그림 1장(mot_idle1)을 머리·몸·꼬리·다리 4개로 잘라
코드로 걷기 8컷·서 있기(숨쉬기·꼬리) 14컷을 만든다. 같은 그림이 움직이니 컷마다 다른 개가 될 수 없다.
출력: <출력 폴더>/pome_walk_f1~8.webp, mot_idle_l01~14.webp (지금 포메 그림과 같은 크기·바닥선에 맞춤)"""
import sys, os, math, numpy as np
from PIL import Image, ImageFilter
R='/home/user/gureum-garden/assets/room3d'; out=sys.argv[1]; os.makedirs(out,exist_ok=True)
src=Image.open(f'{R}/mot_idle1.webp').convert('RGBA'); W,H=src.size
A=np.asarray(src).copy(); a=A[...,3]
yy,xx=np.mgrid[0:H,0:W]
def layer(mask,feather=1.2):
    m=Image.fromarray((mask*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather))
    L=A.copy(); L[...,3]=(a.astype(float)*np.asarray(m)/255).astype(np.uint8); return Image.fromarray(L,'RGBA')
CUT=190
# 다리 띠(가로 범위) — 실측: 앞다리 먼쪽 74~122, 앞다리 가까운쪽 121~172, 뒷다리 먼쪽 184~213, 가까운쪽 211~252
legs={'ff':(72,122,172),'nf':(121,173,174),'fb':(183,214,180),'nb':(211,253,180)}   # x0,x1,축 y
legmask={k:((xx>=x0)&(xx<x1)&(yy>=py-6)) for k,(x0,x1,py) in legs.items()}
belowcut=(yy>=CUT)
TC=(242,86,41)                                   # 꼬리 공 원(가운데 x,y, 반지름)
tailmask=((((xx-TC[0])**2+(yy-TC[1])**2)<=TC[2]**2))&(a>0)
junction=(yy>100)                                # 꼬리가 몸에 붙는 곳: 몸 그림은 남겨 밑받침
headmask=(((xx-100)/72.0)**2+((yy-92)/70.0)**2)<=1
from scipy import ndimage as ndi
bodym=layer(~(belowcut&(xx>=72)&(xx<253)))                 # 다리 아래만 부드럽게 잘라 냄
BA=np.asarray(bodym).copy(); BA[...,3][tailmask&~junction]=0; body=Image.fromarray(BA,'RGBA')   # 꼬리 바깥쪽만 몸에서 빼고, 붙는 곳은 밑받침으로 남김
head=layer(headmask,2.0)
tail=layer(((((xx-TC[0])**2+(yy-TC[1])**2)<=(TC[2]+3)**2))&(a>0)&~(junction&~tailmask),2.0)   # 구멍 가장자리보다 3px 크게 덮음
leg={k:layer(m) for k,m in legmask.items()}
def rot(im,ang,piv,dx=0,dy=0):
    return im.rotate(ang,resample=Image.BICUBIC,center=piv,translate=(dx,dy))
def frame(t,walk):
    c=Image.new('RGBA',(W,H),(0,0,0,0)); p=2*math.pi*t
    bob=(-1.6*math.cos(2*p)) if walk else (-0.8*math.sin(p))
    tw=7*math.sin(2*p) if walk else 9*math.sin(p)
    for k in ['fb','ff','nb','nf']:                       # 먼 다리 → 가까운 다리 순
        x0,x1,py=legs[k]; px=(x0+x1)/2
        if walk:
            ph=p+(0 if k in('nf','fb') else math.pi); ang=15*math.sin(ph); lift=-3.0*max(0,math.cos(ph))
        else: ang,lift=0,0
        c.alpha_composite(rot(leg[k],ang,(px,py),0,lift+bob*0.3))
    c.alpha_composite(rot(body,0,(0,0),0,bob))
    c.alpha_composite(rot(tail,tw*0.6,(222,114),0,bob))
    hb=bob+(0.6*math.sin(2*p-0.8) if walk else 0.5*math.sin(p-0.6))
    c.alpha_composite(rot(head,(1.2*math.sin(p) if walk else 0),(100,150),0,hb))
    return c
def fit(im,ref):
    r=Image.open(ref).convert('RGBA'); rb=r.getbbox(); b=im.getbbox(); sub=im.crop(b)
    s=(rb[3]-rb[1])/(b[3]-b[1]); sub=sub.resize((round(sub.width*s),round(sub.height*s)),Image.LANCZOS)
    o=Image.new('RGBA',r.size,(0,0,0,0)); cx=(rb[0]+rb[2])/2
    o.alpha_composite(sub,(max(0,int(round(cx-sub.width/2))),rb[3]-sub.height)); return o
for i in range(8):
    fit(frame(i/8,True),f'{R}/pome_walk_f{i+1}.webp').save(f'{out}/pome_walk_f{i+1}.webp','WEBP',quality=92,method=6)
for i in range(14):
    fit(frame(i/14,False),f'{R}/mot_idle1.webp').save(f'{out}/mot_idle_l{i+1:02d}.webp','WEBP',quality=92,method=6)
print('ok')
