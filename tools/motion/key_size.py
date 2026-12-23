"""견종 키 컷 크기 맞추기(12-23 사용자: "모든 모션의 크기가 같아야 함, 중간에 하나씩 크거나 작은 거 땜에 불룩거림").
뮤즈 컷은 포메 같은 컷에 맞춰 키는 같게 들어오지만 컷마다 몸·머리 덩치가 들쭉날쭉하다.
컷마다 '견종 컷 넓이 ÷ 포메 같은 컷 넓이'를 재면 자세 차이는 지워지고 덩치 차이만 남는다.
이 비율을 견종 중앙값에 딱 맞추도록 컷 전체를 키우거나 줄인다(발바닥 선·가로 가운데 고정, 키우기 최대 8%, 줄이기 최대 14%).
넓이가 60% 넘게 다른 컷은 그림 자체가 다른 것이라 건드리지 않고 다시 그릴 목록에 올린다.
(눈·코로 재던 방식은 요크셔·비글처럼 검은 무늬가 있는 견종에서 무늬를 눈으로 잡아 버려서 버림.)
사용: python3 -I key_size.py <견종 key 폴더> [--dry]"""
import sys, os, numpy as np
from PIL import Image
d=sys.argv[1]; dry='--dry' in sys.argv; R='/home/user/gureum-garden/assets/room3d'
def ref(k): return f'{R}/{k}.webp' if k.startswith('pome_walk') else f'{R}/mot_{k}.webp'
def area(im): return float((np.asarray(im)[...,3]>128).sum())
ks=sorted(f[:-4] for f in os.listdir(d) if f.endswith('.png') and not f.startswith('pome_walk') and os.path.exists(ref(f[:-4])))
rat={k:area(Image.open(f'{d}/{k}.png').convert('RGBA'))/area(Image.open(ref(k)).convert('RGBA')) for k in ks}
med=float(np.median(list(rat.values()))); redo=[]
for k in ks:
    r=rat[k]/med; s=1.0
    if abs(r-1)>0.60: redo.append(k)
    else: s=min(1.08,max(0.86,r**-0.5))
    if abs(r-1)>0.25: redo.append(k+'(줄임)')
    print(f'{k}:{r:.2f}>{s:.2f}',end=' ')
    if dry or abs(s-1)<0.004: continue
    p=f'{d}/{k}.png'; im=Image.open(p).convert('RGBA'); bb=im.getbbox(); sub=im.crop(bb)
    nw,nh=round(sub.width*s),round(sub.height*s); sub=sub.resize((nw,nh),Image.LANCZOS)
    cx=(bb[0]+bb[2])/2; x=int(round(cx-nw/2)); y=bb[3]-nh
    o=Image.new('RGBA',im.size,(0,0,0,0)); o.alpha_composite(sub.crop((max(0,-x),max(0,-y),min(nw,im.width-x),min(nh,im.height-y))),(max(0,x),max(0,y))); o.save(p)
print('\nREDO',redo)
