"""마지막 크기 맞춤(12-23 검수 게이트 '크기 ±3%'를 통과시키는 단계). 방에서 쓰는 최종 프레임 폴더에 바로 적용.
프레임마다 '견종 프레임 넓이 ÷ 포메 같은 이름 프레임 넓이'의 제곱근(길이 배율)을 재서, 견종 전체 중앙값에 딱 맞게 컷 전체를 키우거나 줄인다.
발바닥 선·가로 가운데 고정. 25% 넘게 다른 프레임은 그림 자체가 다른 것이라 건드리지 않는다(검수에서 빨강으로 남아 다시 그릴 목록으로).
사용: python3 -I final_size.py <견종 프레임 폴더>"""
import sys, os, re, numpy as np
from PIL import Image
D=sys.argv[1]; R='/home/user/gureum-garden/assets/room3d'
use=re.compile(r'^(pome_walk_f\d|mot_idle_l\d+|mot_\w+_s\d+|mot_snk\d|mot_down\d)\.webp$')
fs=[f for f in sorted(os.listdir(D)) if use.match(f) and os.path.exists(f'{R}/{f}')]
area=lambda im:float((np.asarray(im)[...,3]>128).sum())
def area2(p,f):    # 쓰다듬기 컷은 위쪽 35%(사람 손)를 빼고 잰다(검수 게이트와 같은 자)
    A=np.asarray(Image.open(p).convert('RGBA'))[...,3]>128
    return float(A[int(A.shape[0]*0.35):].sum() if f.startswith('mot_pet') else A.sum())
lin={f:(area2(f'{D}/{f}',f)/area2(f'{R}/{f}',f))**0.5 for f in fs}
med=float(np.median(list(lin.values()))); n=0; skip=[]; clipped=[]
def room(f):   # 잘리지 않고 키울 수 있는 최대 배율(발바닥·가운데 고정). 쓰다듬기 컷은 위에서 들어오는 손이라 위쪽은 안 봄
    im=Image.open(f'{D}/{f}'); b=im.getbbox(); W,H=im.size; cx=(b[0]+b[2])/2
    side=min(cx,W-cx)/max(1,(b[2]-b[0])/2); top=9 if f.startswith('mot_pet') else b[3]/max(1,b[3]-b[1])
    return max(1.0,min(top,side))
ok=[f for f in fs if abs(lin[f]/med-1)<=0.25]
T=min([med]+[lin[f]*room(f) for f in ok])   # 모든 컷이 캔버스 안에 들어가는 가장 큰 공통 크기(걷기·서기 컷이 귀 때문에 꽉 차면 견종 전체가 조금 작아짐)
small=[]
for f in fs:
    if abs(lin[f]/med-1)>0.25: skip.append(f); continue
    s=T/lin[f]
    if s>1:
        rm=room(f)
        if s>rm: small.append(f[:-5]); s=rm
    if abs(s-1)<0.005: continue
    im=Image.open(f'{D}/{f}').convert('RGBA'); bb=im.getbbox()
    def scaled(s):
        sub=im.crop(bb); nw,nh=max(1,round(sub.width*s)),max(1,round(sub.height*s)); sub=sub.resize((nw,nh),Image.LANCZOS)
        cx=(bb[0]+bb[2])/2; x=int(round(cx-nw/2)); y=bb[3]-nh
        o=Image.new('RGBA',im.size,(0,0,0,0)); o.alpha_composite(sub.crop((max(0,-x),max(0,-y),min(nw,im.width-x),min(nh,im.height-y))),(max(0,x),max(0,y))); return o
    o=scaled(s)
    if f.startswith('mot_pet'):        # 손을 뺀 자는 배율에 딱 비례하지 않아서, 잰 값이 목표에 맞을 때까지 두 번 더 고쳐 잼
        pa=area2(f'{R}/{f}',f)
        for _ in range(3):
            A=np.asarray(o)[...,3]>128; got=(A[int(A.shape[0]*0.35):].sum()/pa)**0.5
            if abs(got/T-1)<0.005: break
            s*=T/got; o=scaled(s)
    o.save(f'{D}/{f}','WEBP',quality=92,method=6); n+=1
# 쓰다듬기 컷: 위에서 들어오는 손이 캔버스 위 끝에서 칼로 자른 듯 끊기지 않게 위쪽 16px을 부드럽게 흐림
nf=0
for f in fs:
    if not f.startswith('mot_pet'): continue
    im=Image.open(f'{D}/{f}').convert('RGBA'); A=np.asarray(im).copy()
    if (A[0,:,3]>128).sum()<5: continue
    g=np.clip(np.arange(A.shape[0])/16.0,0,1)[:,None]; A[...,3]=(A[...,3]*g).astype(np.uint8)
    Image.fromarray(A,'RGBA').save(f'{D}/{f}','WEBP',quality=92,method=6); nf+=1
print(os.path.basename(D.rstrip('/')),f'공통 크기 {T/med:.3f}×중앙값','손 끝 흐림',nf,'고침',n,'그대로(25% 넘음)',skip,'잘릴까 봐 덜 키움',small)
