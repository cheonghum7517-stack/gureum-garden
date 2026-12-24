"""마지막 털색 맞춤(검수 게이트 '색 ΔE 5'를 통과시키는 단계). 게이트와 같은 자로 잰다:
기준 프레임(서기 첫 컷)의 가장 넓은 털 색 덩어리와 같은 색 픽셀들의 평균 Lab을 프레임마다 재서, 그 픽셀들만 기준 평균으로 옮긴다(결은 그대로).
쓰다듬기 컷은 위쪽 35%에 사람 손이 있어 재지도 옮기지도 않는다. 사용: python3 -I final_color.py <견종 프레임 폴더> [컷 이름 앞부분]"""
import sys, os, re, numpy as np, cv2
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from handmask import hand_mask
D=sys.argv[1]
use=re.compile(r'^(pome_walk_f\d|walkv_f\d+|mot_idle_l\d+|mot_\w+_s\d+|mot_snk\d|mot_down\d)\.webp$')
fs=[f for f in sorted(os.listdir(D)) if use.match(f) and (len(sys.argv)<3 or f.startswith(sys.argv[2]))]   # 둘째 인자 = 이 이름으로 시작하는 컷만(예: walkv_)
W=np.array([0.6,1,1],np.float32)
def lab(A): return cv2.cvtColor(np.ascontiguousarray(A[...,:3].astype(np.float32)/255),cv2.COLOR_RGB2LAB)
RA=np.asarray(Image.open(f'{D}/mot_idle_l01.webp').convert('RGBA')); RL=lab(RA); m=(RA[...,3]>128)&(RL[...,0]>22)
_,lb,C=cv2.kmeans((RL[m]*W).astype(np.float32),3,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5),4,cv2.KMEANS_PP_CENTERS)
C=C/W; main=int(np.argmax(np.bincount(lb.ravel(),minlength=3)))
def sel(A,L,f):
    m=(A[...,3]>128)&(L[...,0]>22)
    if f.startswith('mot_pet'): m[:int(A.shape[0]*0.35)]=False; m&=~hand_mask(A,L)
    d=np.stack([np.linalg.norm((L-C[i])*W,axis=2) for i in range(3)],2)
    return m&(d.argmin(2)==main)&(d[...,main]<30), d[...,main]
ref=None
A0=RA; L0=RL; s0,_=sel(A0,L0,'mot_idle_l01'); ref=L0[s0].mean(0)
n=0
for f in fs:
    A=np.asarray(Image.open(f'{D}/{f}').convert('RGBA')); L=lab(A); s,dist=sel(A,L,f)
    if s.sum()<200: continue
    dl=ref-L[s].mean(0)
    if np.linalg.norm(dl)<2.0: continue
    w=np.clip((36-dist)/6,0,1)*((A[...,3]>0)&(L[...,0]>22))      # 털 덩어리 가까운 곳만, 경계는 부드럽게
    if f.startswith('mot_pet'): w=w*(1-cv2.GaussianBlur(hand_mask(A,L).astype(np.float32),(0,0),3))   # 손만 빼고 머리까지 맞춤(12-23 진도 머리 띠)
    O=L+w[...,None]*dl[None,None,:]; O[...,0]=np.clip(O[...,0],0,100)
    rgb=np.clip(cv2.cvtColor(O.astype(np.float32),cv2.COLOR_LAB2RGB),0,1)
    out=np.concatenate([(rgb*255+0.5).astype(np.uint8),A[...,3:4]],2)
    Image.fromarray(out,'RGBA').save(f'{D}/{f}','WEBP',quality=92,method=6); n+=1
print(os.path.basename(D.rstrip('/')),'털색 고침',n)
