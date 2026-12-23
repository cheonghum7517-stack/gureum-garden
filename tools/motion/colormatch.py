"""견종 컷 털 색 맞추기(12-23 사용자: "강아지가 전부 다 다른 강아지임, 색깔도 막 바뀌고 명도 채도도 바뀜").
뮤즈가 컷마다 따로 그려서 같은 견종인데 털 색·밝기·채도가 컷마다 다르다.
기준 컷(서기 idle1)의 털 색 덩어리(Lab k-평균 3개: 예) 황갈·회청·흰)를 잡고, 각 컷도 털 색 덩어리 3개로 나눈 뒤
가장 가까운 기준 덩어리와 짝지어, 덩어리마다 평균 밝기·색을 기준에 맞게 옮긴다(픽셀 결은 그대로, 평균만 이동).
눈·코처럼 아주 어두운 곳(L<22), 기준 털 색과 너무 먼 것(손·공·개껌 등)은 건드리지 않는다.
사용: python3 -I colormatch.py <기준 png> <폴더> [파일...]   (폴더 안 png·webp 덮어씀)"""
import sys, os, re, itertools, numpy as np, cv2
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from handmask import hand_mask
from PIL import Image
K=3
def lab_of(im):
    A=np.asarray(im.convert('RGBA')).astype(np.float32)/255
    lab=cv2.cvtColor(np.ascontiguousarray(A[...,:3]),cv2.COLOR_RGB2LAB)   # L 0..100, a,b ±127
    return A,lab
def fur_mask(A,lab): return (A[...,3]>0.5)&(lab[...,0]>22)
def km(X,k):
    _,lb,C=cv2.kmeans(X.astype(np.float32),k,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,0.5),4,cv2.KMEANS_PP_CENTERS)
    return lb.ravel(),C
W=np.array([0.6,1.0,1.0],np.float32)   # 밝기보다 색을 더 보고 덩어리를 나눔
ref=sys.argv[1]; d=sys.argv[2]; files=sys.argv[3:] or sorted(f for f in os.listdir(d) if f.endswith(('.png','.webp')))
RA,RL=lab_of(Image.open(ref)); rm=fur_mask(RA,RL); RX=RL[rm]*W
rlb,RC=km(RX,K); RCnt=np.bincount(rlb,minlength=K)/len(rlb)
RC=RC/W
for f in files:
    p=os.path.join(d,f); im=Image.open(p); A,L=lab_of(im); m=fur_mask(A,L)
    ispet=bool(re.match(r'^(mot_)?pet',f)); hm=hand_mask(A,L) if ispet else np.zeros(m.shape,bool)
    ms=m&~hm
    if ispet: ms[:int(A.shape[0]*0.35)]=False   # 쓰다듬기 컷: 색 재기는 손 있는 위쪽 빼고(12-23 골든 손이 갈색 판처럼 변함), 고치기는 손만 빼고 머리까지(12-23 진도 머리 띠)
    if ms.sum()<500: continue
    X=L[ms]*W; lb,C=km(X,K); C=C/W; cnt=np.bincount(lb,minlength=K)/len(lb)
    best=None
    for perm in itertools.permutations(range(K)):
        cost=sum(np.linalg.norm((C[i]-RC[perm[i]])*W)*(cnt[i]+0.05) for i in range(K))
        if best is None or cost<best[0]: best=(cost,perm)
    perm=best[1]; sh=np.zeros((K,3),np.float32)
    for i in range(K):
        dlt=RC[perm[i]]-C[i]; dist=np.linalg.norm(dlt*W)
        if dist>38: continue                      # 털 색이 아닌 덩어리(손·소품) 또는 짝이 안 맞음
        sh[i]=np.clip(dlt,[-14,-10,-10],[14,10,10])
    # 부드러운 소속 가중(덩어리 경계가 갈라지지 않게)
    D=np.stack([np.linalg.norm((L[m]-C[i])*W,axis=1) for i in range(K)],1)
    Wt=np.exp(-(D**2)/(2*12.0**2)); Wt/=Wt.sum(1,keepdims=True)+1e-6
    hw=cv2.GaussianBlur(hm.astype(np.float32),(0,0),3)[m]   # 손 자리는 옮기지 않음(경계 부드럽게)
    out=L.copy(); out[m]=L[m]+(Wt@sh)*(1-hw)[:,None]
    out[...,0]=np.clip(out[...,0],0,100)
    rgb=cv2.cvtColor(out,cv2.COLOR_LAB2RGB); rgb=np.clip(rgb,0,1)
    O=np.concatenate([rgb,A[...,3:4]],2); oi=Image.fromarray((O*255+0.5).astype(np.uint8),'RGBA')
    if f.endswith('.webp'): oi.save(p,'WEBP',quality=92,method=6)
    else: oi.save(p)
    print(f"{f[:-4]}:"+'/'.join(f"{sh[i][0]:+.0f},{np.hypot(sh[i][1],sh[i][2]):.0f}" for i in range(K)),end=' ')
print()
