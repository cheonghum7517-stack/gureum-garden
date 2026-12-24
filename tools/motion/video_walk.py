"""영상(초록 배경, 제자리 걷기)에서 걷기 컷 뽑기(12-24: 따로 그린 8컷이 컷마다 다른 개라 버벅여서 영상 방식으로).
1) 프레임마다 다리(아래 40%) 모양을 비교해 걸음 한 바퀴 길이와 가장 잘 이어지는 시작 프레임을 찾고
2) 그 한 바퀴를 N컷으로 고르게 뽑아 초록을 빼고
3) 모든 컷에 '같은' 배율·위치를 써서 포메 걷기 캔버스(284×250)에 넣는다(컷마다 따로 맞추면 크기가 다시 튐).
   배율 = 포메 걷기 8컷 평균 넓이에 맞춤, 발바닥 = 한 바퀴 중 가장 낮은 발 → 캔버스 아래 선, 가로 = 포메 평균 중심.
   12-24: 머리가 위아래로 움직여 284×250에 넣으면 5% 작아져서, 영상 걷기는 300×272 캔버스(같은 픽셀 배율)에 walkv_f*.webp로 따로 저장.
사용: python3 -I video_walk.py <영상 프레임 폴더(png)> <출력 폴더> <컷 수> [기준 폴더(지금 걷기 webp)] [캔버스 폭 높이]"""
import sys, os, glob, numpy as np
from PIL import Image
from scipy import ndimage as ndi
src,out,N=sys.argv[1],sys.argv[2],sys.argv[3]   # N='all' = 한 바퀴 영상 프레임 전부(12-24 사용자: 컷을 더 잘게)
ref=sys.argv[4] if len(sys.argv)>4 and sys.argv[4]!='-' else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','room3d')
os.makedirs(out,exist_ok=True)
fs=sorted(glob.glob(os.path.join(src,'*.png')))
def key(path):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float); r,g,b=a[...,0],a[...,1],a[...,2]
    alpha=np.clip(1-(g-np.maximum(r,b)-25)/90,0,1); m=alpha>0.5
    lb,n=ndi.label(m); sz=ndi.sum(m,lb,range(1,n+1)); keep=np.isin(lb,1+np.nonzero(sz>=sz.max()*0.015)[0]); keep=ndi.binary_fill_holes(keep)
    alpha=alpha*ndi.binary_dilation(keep,iterations=2)
    mx=np.maximum(r,b); g2=np.where(g>mx,mx,g)
    core=ndi.binary_erosion(alpha>0.5,iterations=3); band=(alpha>0.02)&~core
    dist=ndi.distance_transform_edt(alpha>0.5); spill=(dist<14)&(alpha>0.02); g2=np.where(spill,np.minimum(g2,(r+b)/2+4),g2)
    alpha=np.where(band,np.minimum(alpha,ndi.gaussian_filter(core.astype(float),1.2)*1.4),alpha).clip(0,1)
    if core.any():
        _,(iy,ix)=ndi.distance_transform_edt(~core,return_indices=True); e=~core
        r=np.where(e,r[iy,ix],r); b=np.where(e,b[iy,ix],b); g2=np.where(e,g2[iy,ix],g2); alpha=np.where(e,alpha**1.3,alpha)
    return np.dstack([r,g2,b,alpha*255]).clip(0,255).astype(np.uint8)
# 1) 한 바퀴 찾기(작게 줄인 마스크로)
small=[]
for f in fs:
    a=np.asarray(Image.open(f).convert('RGB').resize((320,180))).astype(int)
    small.append(~((a[...,1]>150)&(a[...,0]<120)&(a[...,2]<120)))
S=np.array(small); n=len(S); L=S[:,108:,:]
iou=lambda a,b:(a&b).sum()/max(1,(a|b).sum())
per=max(range(12,40),key=lambda p:np.mean([iou(L[i],L[i+p]) for i in range(n-p)]))
st=max(range(4,n-per-4),key=lambda s:iou(S[s],S[s+per]))      # 처음·끝 몇 장은 빼고, 한 바퀴 끝이 시작과 가장 닮은 곳
N=per if N=='all' else int(N)
idx=[st+round(i*per/N) for i in range(N)]
# 2) 키
K=[key(fs[i]) for i in idx]
# 3) 같은 배율·위치
P=[np.asarray(Image.open(os.path.join(ref,f'pome_walk_f{i}.webp')).convert('RGBA')) for i in range(1,9)]
pa=np.mean([(p[...,3]>128).sum() for p in P]); pcx=np.mean([np.nonzero(p[...,3]>128)[1].mean() for p in P]); W,H=P[0].shape[1],P[0].shape[0]
if len(sys.argv)>6: W2,H2=int(sys.argv[5]),int(sys.argv[6]); pcx+= (W2-W)/2; W,H=W2,H2
ka=np.mean([(k[...,3]>128).sum() for k in K]); s_area=(pa/ka)**0.5
U=np.zeros(K[0].shape[:2],bool)
for k in K: U|=k[...,3]>8
uy,ux=np.nonzero(U); s_fit=min((W-6)/(ux.max()-ux.min()+1),(H-4)/(uy.max()-uy.min()+1))
s=min(s_area,s_fit)                                   # 캔버스에 안 잘리게(귀·꼬리·코 끝)
bot=max(np.nonzero((k[...,3]>128).any(1))[0].max() for k in K)
kcx=np.mean([np.nonzero(k[...,3]>128)[1].mean() for k in K])
for i,k in enumerate(K):
    im=Image.fromarray(k,'RGBA'); im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    c=Image.new('RGBA',(W,H),(0,0,0,0)); ox=round(pcx-kcx*s); ox=max(3-round(ux.min()*s),min(W-3-round((ux.max()+1)*s),ox))
    c.alpha_composite(im,(ox,round(H-1-bot*s)))
    c.save(os.path.join(out,f'walkv_f{i+1}.webp'),'WEBP',quality=92,method=6)
# 4) 발이 땅을 미는 속도(발바닥 줄 픽셀이 컷마다 옆으로 가는 거리) → 방에서 미끄러지지 않는 이동 속도
import json
outs=[np.asarray(Image.open(os.path.join(out,f'walkv_f{i+1}.webp')))[...,3]>128 for i in range(N)]
def shift(a,b):
    A=a[H-14:H].any(0).astype(float); B=b[H-14:H].any(0).astype(float)
    return max(range(-25,26),key=lambda d:(A*np.roll(B,-d)).sum())
sh=[shift(outs[i],outs[(i+1)%N]) for i in range(N)]
fps=24.0; dt=per/fps/N; pxs=float(np.median([x for x in sh if x>0] or [0]))/dt
json.dump({'n':N,'period_s':per/fps,'frame_dt':dt,'foot_px_s':pxs,'foot_m_s':pxs*0.62/250,'shifts':sh},open(os.path.join(out,'walk.json'),'w'))
print('컷',N,'한 바퀴',round(per/fps,3),'초 · 컷 간격',round(dt*1000,1),'ms · 발 속도',round(pxs*0.62/250,3),'m/s',sh)
print('넓이 맞춤 배율',round(s_area,3),'안 잘리는 배율',round(s_fit,3),'→ 포메 대비 크기',round(s/s_area,3),'한 바퀴',per,'프레임, 시작',st,'뽑은 프레임',idx,'배율',round(s,3))
