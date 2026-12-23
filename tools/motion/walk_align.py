"""걷기 8컷 몸통 위치 맞추기(12-23 청훈 폰 녹화: "애들이 전부다 버벅거림").
뮤즈가 컷마다 따로 그려서 같은 자세라도 몸통이 컷마다 좌우로 5~10px씩 다른 데 그려졌다.
걸어가는 동안 한 바퀴(8컷)마다 몸이 뒤로 끌렸다 앞으로 튀어 버벅여 보인다.
포메(사용자가 잘 뽑았다고 한 기준)는 컷 사이 몸통 이동이 작다.
방법: 머리·몸통(위쪽 60%, 다리 뺌)만 보고 컷마다 1번 컷과 가장 겹치는 가로 위치를 찾고,
포메도 같은 방식으로 잰 '1번 컷 대비 몸통 흐름'을 더해 그 자리로 옮긴다(세로·발바닥 선은 그대로).
캔버스 밖으로 밀려 잘리는 픽셀이 생기면 그만큼 덜 옮긴다.
사용: python3 -I walk_align.py <견종 폴더> [--dry]"""
import sys, os, numpy as np
from PIL import Image
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','assets','room3d')
def load(p): return np.asarray(Image.open(p).convert('RGBA'))
def upper(a):
    m=a[...,3]>128; ys=np.nonzero(m.any(1))[0]; top,bot=ys.min(),ys.max()
    u=m.copy(); u[int(top+(bot-top)*0.6):]=False; return u
def best_shift(ref,mov,rng=14):
    best=(-1,0)
    for s in range(-rng,rng+1):
        sh=np.roll(mov,s,1)
        if s>0: sh[:,:s]=False
        elif s<0: sh[:,s:]=False
        iou=(ref&sh).sum()/max(1,(ref|sh).sum())
        if iou>best[0]: best=(iou,s)
    return best[1]
def flow(frames):   # 1번 컷 대비 몸통 위치(+면 오른쪽에 그려짐)
    U=[upper(f) for f in frames]; return [-best_shift(U[0],U[i]) for i in range(8)]
d=sys.argv[1]; dry='--dry' in sys.argv
P=[load(f'{R}/pome_walk_f{i}.webp') for i in range(1,9)]; pf=flow(P)
F=[load(f'{d}/pome_walk_f{i}.webp') for i in range(1,9)]; bf=flow(F)
want=[pf[i]-pf[0] for i in range(8)]
sh=[want[i]-bf[i] for i in range(8)]
sh=[s-int(round(np.mean(sh))) for s in sh]          # 전체 위치는 그대로
out=[]
for i,(a,s) in enumerate(zip(F,sh)):
    al=a[...,3]>8; cols=np.nonzero(al.any(0))[0]
    room_r=a.shape[1]-1-cols.max(); room_l=cols.min()
    s2=max(-room_l,min(room_r,s))
    b=np.roll(a,s2,1)
    if s2>0: b[:,:s2]=0
    elif s2<0: b[:,s2:]=0
    out.append(s2)
    if not dry: Image.fromarray(b,'RGBA').save(f'{d}/pome_walk_f{i+1}.webp','WEBP',quality=92,method=6)
print(os.path.basename(d.rstrip('/')),'pome흐름',pf,'견종흐름',bf,'옮김',out)
