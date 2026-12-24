"""영상(초록 배경, 가만히 서 있기)에서 서기 루프 14컷 뽑기(12-24).
방의 서기(stand)는 mot_idle_l01..14, 6fps, 캔버스 301×248 아래 여백 7 — 그대로 맞춘다.
영상 24fps에서 4프레임마다 1컷(= 6fps 실제 속도), 시작은 끝 컷이 시작과 가장 닮은 곳.
크기·위치는 모든 컷에 같은 값: 넓이 = 지금 그 견종 서기 14컷 평균, 발 = 가장 낮은 발 → 아래 여백 선, 가로 = 지금 서기 평균 중심.
사용: python3 -I video_stand.py <영상 프레임 폴더> <출력 폴더> <지금 서기 컷 폴더>"""
import sys, os, glob, numpy as np
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec=importlib.util.spec_from_file_location('vw_key',os.path.join(os.path.dirname(os.path.abspath(__file__)),'video_walk.py'))
src,out,ref=sys.argv[1],sys.argv[2],sys.argv[3]
os.makedirs(out,exist_ok=True)
# video_walk.py의 key()만 가져다 쓴다(파일 실행 없이)
code=open(spec.origin).read(); kd=code[code.index('def key('):code.index('# 1)')]
ns={'np':np,'Image':Image}; from scipy import ndimage as ndi; ns['ndi']=ndi; exec(kd,ns); key=ns['key']
fs=sorted(glob.glob(os.path.join(src,'*.png')))
N,STEP=14,4; L=N*STEP
S=[]
for f in fs:
    a=np.asarray(Image.open(f).convert('RGB').resize((320,180))).astype(int); S.append((a[...,1]-np.maximum(a[...,0],a[...,2]))<60)
S=np.array(S); iou=lambda a,b:(a&b).sum()/max(1,(a|b).sum())
st=max(range(0,len(S)-L),key=lambda s:iou(S[s],S[s+L]))
idx=[st+i*STEP for i in range(N)]
K=[key(fs[i]) for i in idx]
P=[np.asarray(Image.open(os.path.join(ref,f'mot_idle_l{i:02d}.webp')).convert('RGBA')) for i in range(1,15)]
W,H=P[0].shape[1],P[0].shape[0]; BOT=7
pa=np.mean([(p[...,3]>128).sum() for p in P]); pcx=np.mean([np.nonzero(p[...,3]>128)[1].mean() for p in P])
ka=np.mean([(k[...,3]>128).sum() for k in K]); s_area=(pa/ka)**0.5
U=np.zeros(K[0].shape[:2],bool)
for k in K: U|=k[...,3]>8
uy,ux=np.nonzero(U); s_fit=min((W-6)/(ux.max()-ux.min()+1),(H-4-BOT)/(uy.max()-uy.min()+1)); s=min(s_area,s_fit)
bot=max(np.nonzero((k[...,3]>128).any(1))[0].max() for k in K); kcx=np.mean([np.nonzero(k[...,3]>128)[1].mean() for k in K])
for i,k in enumerate(K):
    im=Image.fromarray(k,'RGBA'); im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    c=Image.new('RGBA',(W,H),(0,0,0,0)); ox=round(pcx-kcx*s); ox=max(3-round(ux.min()*s),min(W-3-round((ux.max()+1)*s),ox))
    c.alpha_composite(im,(ox,round(H-1-BOT-bot*s))); c.save(os.path.join(out,f'mot_idle_l{i+1:02d}.webp'),'WEBP',quality=92,method=6)
# 다른 모션 컷(video_motion.py)이 같은 크기·자리로 맞추도록: 영상 픽셀 x,y → 서기 캔버스 픽셀 = (ox + x*s, oy + y*s)
import json
json.dump({'s':s,'ox':ox,'oy':round(H-1-BOT-bot*s),'W':W,'H':H,'bot':BOT},open(os.path.join(out,'stand_map.json'),'w'))
print('시작',st,'뽑은',idx,'이음새 IoU',round(iou(S[st],S[st+L]),3),'넓이 배율',round(s_area,3),'안 잘리는',round(s_fit,3),'→ 크기',round(s/s_area,3))
