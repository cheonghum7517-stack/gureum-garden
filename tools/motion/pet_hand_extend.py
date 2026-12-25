# 쓰담 컷 손 마스크 넓히기(12-25): 개 코끝보다 왼쪽 불투명 = 전부 손(254), 손 안 구멍 메우기, 손 테두리 어두운 1~2px. 사용: python3 pet_hand_extend.py <dir>/mot_pet_s*.webp
import sys,os,numpy as np
from PIL import Image
from scipy import ndimage as nd
def dogleft(im):
    a=im[...,3]; op=a>0; hand=a==254
    if hand.sum()<50: return None
    ys,xs=np.nonzero(hand); hb=int(np.percentile(ys,95))+8
    sub=op.copy(); sub[:hb]=False
    lab,n=nd.label(sub); best=None
    for k in range(1,n+1):
        m=lab==k; c=np.nonzero(m.any(0))[0]
        if c.min()<=2 or m.sum()<300: continue
        best=c.min() if best is None else min(best,c.min())
    return best
def apply(f,im,xcut):
    a=im[...,3]; op=a>0; hand=a==254
    add=op.copy(); add[:,max(0,xcut):]=False
    m=hand|add
    lab,n=nd.label(m); keep=np.unique(lab[hand]); keep=keep[keep>0]; m=np.isin(lab,keep)
    m=nd.binary_fill_holes(m)&op
    near=nd.binary_dilation(m,iterations=2)&op&~m
    xx=np.arange(im.shape[1])[None,:]
    L=im[...,:3].astype(float).mean(2)
    near&=(xx<xcut+25)&(L<110)        # 손 테두리 어두운 그림자 1~2px
    m|=near
    a2=a.copy(); a2[m]=254; im[...,3]=a2
    Image.fromarray(im,'RGBA').save(f,'WEBP',quality=92,method=6)
    return int(m.sum()-hand.sum())
by={}
for f in sys.argv[1:]: by.setdefault(os.path.dirname(f),[]).append(f)
for d,fs in by.items():
    fs=sorted(fs); ims={f:np.array(Image.open(f).convert('RGBA')) for f in fs}
    xl={f:dogleft(ims[f]) for f in fs}
    good=[x for x in xl.values() if x]
    med=int(np.median(good)) if good else None
    out=[]
    for f in fs:
        x=xl[f]
        if med is None: out.append('skip'); continue
        if x is None or abs(x-med)>14: x=med
        out.append(f'{x-4}:{apply(f,ims[f],x-4)}')
    print(d.split('/')[-1],'med',med,' '.join(out))
