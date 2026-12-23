"""걷기 8컷 크기 맞추기(12-23 사용자: "다른 개로 해결하지 말고 크기가 다른 애들 크기를 맞추면 된다").
견종이 그린 원본 컷을 그대로 쓰고, 컷마다 '견종 컷 넓이 ÷ 포메 같은 컷 넓이'를 8컷 중앙값에 맞춰 컷 전체를 키우거나 줄인다.
자세 차이는 포메와 나눠서 지워지고 덩치 차이만 남는다. 발바닥 선·가로 가운데 고정, 최대 ±8%, 30% 넘게 다른 컷은 그대로.
사용: python3 -I walk_size.py <원본 폴더> <출력 폴더>"""
import sys, os, numpy as np
from PIL import Image
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True); R='/home/user/gureum-garden/assets/room3d'
area=lambda im:float((np.asarray(im)[...,3]>128).sum())
ims=[Image.open(os.path.join(src,f'pome_walk_f{i}.webp')).convert('RGBA') for i in range(1,9)]
rat=[area(im)/area(Image.open(f'{R}/pome_walk_f{i+1}.webp').convert('RGBA')) for i,im in enumerate(ims)]
med=float(np.median(rat))
for i,im in enumerate(ims):
    r=rat[i]/med; s=1.0 if abs(r-1)>0.30 else min(1.08,max(0.92,r**-0.5))
    if abs(s-1)>0.004:
        bb=im.getbbox(); sub=im.crop(bb); nw,nh=round(sub.width*s),round(sub.height*s)
        sub=sub.resize((nw,nh),Image.LANCZOS); cx=(bb[0]+bb[2])/2
        x=int(round(cx-nw/2)); y=bb[3]-nh
        o=Image.new('RGBA',im.size,(0,0,0,0)); o.alpha_composite(sub.crop((max(0,-x),max(0,-y),min(nw,im.width-x),min(nh,im.height-y))),(max(0,x),max(0,y))); im=o
    im.save(os.path.join(out,f'pome_walk_f{i+1}.webp'),'WEBP',quality=92,method=6)
    print(f'f{i+1} {r:.2f}>x{s:.2f}',end='  ')
print()
