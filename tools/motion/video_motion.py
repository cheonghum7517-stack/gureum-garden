"""영상(초록 배경) 한 개에서 방 모션 컷 뽑기(12-24). 서기 영상과 같은 카메라·크기라고 보고,
서기 컷의 영상→캔버스 대응(stand_map.json)을 그대로 써서 모든 모션이 같은 체구·같은 바닥선에 선다.
방(room3d) 쪽 규칙: 모션 g의 캔버스 크기 = MOT_TABLE, 픽셀 1개의 월드 크기 = DOG_H/250*MOT_SCALE[g],
가로 = 캔버스 가운데 + MOT_OFFX[g]*폭, 세로 = 아래 여백(gnd) 선이 바닥. 서기(stand)는 MOT_SCALE 1.05, 여백 7.
사용: python3 -I video_motion.py <영상 프레임 폴더> <stand_map.json> <출력 폴더> <이름 접두> <W> <H> <gnd> <ms> <offx> <프레임 번호,...>
프레임 번호는 1부터(ffmpeg %03d.png). 출력 = <접두>01.webp ... 순서대로."""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
here=os.path.dirname(os.path.abspath(__file__))
code=open(os.path.join(here,'video_walk.py')).read(); kd=code[code.index('def key('):code.index('# 1)')]
ns={'np':np,'Image':Image,'ndi':ndi}; exec(kd,ns); key=ns['key']
src,mapf,out,pre=sys.argv[1:5]; W,H,G=int(sys.argv[5]),int(sys.argv[6]),int(sys.argv[7]); ms=float(sys.argv[8]); offx=float(sys.argv[9])
idx=[int(x) for x in sys.argv[10].split(',')]
M=json.load(open(mapf)); s_s,oxs,oys,Ws,Hs=M['s'],M['ox'],M['oy'],M['W'],M['H']
r=1.05/ms; s=s_s*r
ox=(oxs-Ws/2)*r+W/2-offx*W
oy=(H-G)-(Hs-7-oys)*r
os.makedirs(out,exist_ok=True)
K=[]
for i in idx:
    k=Image.fromarray(key(os.path.join(src,f'{i:03d}.png')),'RGBA')
    K.append(k.resize((round(k.width*s),round(k.height*s)),Image.LANCZOS))
# 캔버스가 모자라면(긴 털·꼬리) 가로는 양쪽 같게, 세로는 위로만 늘린다 → 바닥선·가운데(월드 위치)는 그대로
# 바닥: 영상마다 강아지가 카메라 쪽으로 조금 다가오면 발이 화면 아래로 내려간다 → 모션마다 가장 낮은 곳(발·배)을 바닥선에 맞춘다
yb=max(oy+np.nonzero(np.asarray(im)[...,3]>128)[0].max() for im in K)
oy+=(H-1-G)-yb
x0=y0=1e9; x1=-1e9
for im in K:
    ys,xs=np.nonzero(np.asarray(im)[...,3]>8)
    if xs.size: x0=min(x0,ox+xs.min()); x1=max(x1,ox+xs.max()); y0=min(y0,oy+ys.min())
p=int(max(0,np.ceil(3-x0),np.ceil(x1-(W-4)))); t=int(max(0,np.ceil(3-y0)))
# 쓰담처럼 손이 화면 끝에서 들어오는 모션은 MAXPAD로 늘리는 폭을 막는다(팔은 캔버스 끝에서 잘려 들어온다 = 예전 컷과 같음)
if os.environ.get('MAXPAD'): p=min(p,int(os.environ['MAXPAD'])); t=min(t,int(os.environ['MAXPAD']))
W2,H2=W+2*p,H+t; ox+=p; oy+=t
for j,im in enumerate(K):
    c=Image.new('RGBA',(W2,H2),(0,0,0,0)); c.alpha_composite(im,(round(ox),round(oy)))
    c.save(os.path.join(out,f'{pre}{j+1:02d}.webp'),'WEBP',quality=92,method=6)
dj=os.path.join(out,'dims.json'); D=json.load(open(dj)) if os.path.exists(dj) else {}
D[pre]=[W2,H2,G]; json.dump(D,open(dj,'w'))
print(pre,'컷',len(idx),'배율',round(s,4),'캔버스',W,H,'→',W2,H2)
