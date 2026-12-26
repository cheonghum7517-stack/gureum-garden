# 재롱 컷 손 표시(알파 254 = 털색 안 입힘). 손이 따로 떨어진 컷에서 손·강아지 색을 배워(QDA) 손이 발에 닿은 컷도 나눈다.
import sys,glob,numpy as np
from PIL import Image
from scipy import ndimage as ndi
src,dst=sys.argv[1],sys.argv[2]; pres=sys.argv[3:]
fs=[f for p in pres for f in sorted(glob.glob(f'{src}/{p}*.webp'))]
A={f:np.array(Image.open(f).convert('RGBA')) for f in fs}
def comps(a):
    op=a[...,3]>40; lb,n=ndi.label(op); H,W=op.shape
    edge=set(np.unique(lb[:,:2]))|set(np.unique(lb[:2,:int(W*.6)])); edge.discard(0)
    sz=ndi.sum(op,lb,range(1,n+1))
    # 양옆을 넓혀 뽑은 캔버스(누운 몸 빵)는 손이 캔버스 끝에 안 닿는다 → 왼쪽 12% 안에서 시작하는 조각도 손(강아지는 거기까지 안 감)
    if n>1:
        big=int(np.argmax(sz))+1
        for k in range(1,n+1):
            if k!=big and k not in edge and sz[k-1]>200 and np.nonzero((lb==k).any(0))[0].min()<W*0.12: edge.add(k)
    return op,lb,n,edge,sz
Xh=[];Xd=[];XL=[];DS=[]
for f,a in A.items():
    op,lb,n,edge,sz=comps(a)
    inner=[k for k in range(1,n+1) if k not in edge]
    if not edge or not inner: 
        if not edge: Xd.append(a[op&(a[...,3]>200)][:, :3][::7])
        continue
    dk=max(inner,key=lambda k:sz[k-1])
    if sz[dk-1]<20000: continue
    hm=np.isin(lb,list(edge))&(a[...,3]>200); hm=ndi.binary_erosion(hm,iterations=2)
    Xh.append(a[hm][:,:3]); Xd.append(a[ndi.binary_erosion(lb==dk,iterations=2)][:,:3][::3])
    XL.append(int(np.nonzero((lb==dk).any(0))[0].min()))
    DS.append(sz[dk-1])   # 손과 떨어진 컷에서 강아지 왼쪽 끝(앞발 뻗은 것 포함)
Xh=np.concatenate(Xh).astype(float); Xd=np.concatenate(Xd).astype(float)
print('train hand',len(Xh),'dog',len(Xd))
def fit(X):
    m=X.mean(0); C=np.cov(X.T)+np.eye(3)*4; Ci=np.linalg.inv(C); return m,Ci,np.log(np.linalg.det(C))
Gh,Gd=fit(Xh),fit(Xd)
XCUT=min(XL) if XL else -1   # 손이 발에 닿은 컷: 이보다 왼쪽은 강아지가 닿은 적 없는 자리 = 손(코기처럼 털색이 살색과 비슷할 때)
DOGSZ=float(np.median(DS)) if DS else 1e9   # 강아지 크기: 이보다 많이 작은 끝 조각은 통째로 손(털색이 살색 같아도)
print('xcut',XCUT)
def ll(P,G):
    m,Ci,ld=G; d=P-m; return -0.5*np.einsum('ij,jk,ik->i',d,Ci,d)-0.5*ld
prior=np.log(0.5)
for f,a in A.items():
    op,lb,n,edge,sz=comps(a)
    a=a.copy(); a[...,3]=np.where(a[...,3]==254,255,a[...,3])
    if edge:
        em=np.isin(lb,list(edge))
        P=a[...,:3].reshape(-1,3).astype(float)
        hp=(ll(P,Gh)>ll(P,Gd)+1.0).reshape(op.shape)
        cand=em&hp
        for k in edge:
            if sz[k-1]<0.75*DOGSZ: cand|=lb==k
        if XCUT>4:
            xs=np.arange(op.shape[1])[None,:]; big=[k for k in edge if sz[k-1]>=0.75*DOGSZ]
            if big: cand|=np.isin(lb,big)&(xs<XCUT-3)
        cand=ndi.binary_opening(cand,iterations=1)
        cl,cn=ndi.label(cand); H,W=op.shape
        keep=set(np.unique(cl[:,:2]))|set(np.unique(cl[:2,:int(W*.6)])); keep.discard(0)
        keep|=set(np.unique(cl[:,:int(W*0.12)]))-{0}   # 넓힌 캔버스: 왼쪽 끝 가까이에서 시작한 손
        hm=np.isin(cl,list(keep))
        hm=ndi.binary_closing(hm,iterations=3)&em
        hm=ndi.binary_fill_holes(hm)&op
        # 손 테두리 반투명까지(가장자리 1px)
        hm=(ndi.binary_dilation(hm,iterations=1)&em)
        a[...,3]=np.where(hm&(a[...,3]>=250),254,a[...,3])
    Image.fromarray(a,'RGBA').save(f.replace(src,dst),'WEBP',quality=92,method=6)
print('ok')
