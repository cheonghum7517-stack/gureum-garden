# 재롱 컷: 프레임마다 강아지 발 끝을 같은 바닥(서기 컷과 같은 높이)에 맞춘다. 손은 왼쪽 열 무시.
import sys,glob,numpy as np
from PIL import Image
d,pre,colmin,gap=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
fs=sorted(glob.glob(f'{d}/{pre}*.webp'))
A=[np.asarray(Image.open(f).convert('RGBA')).copy() for f in fs]
g=[]
for a in A:
    ys=np.nonzero((a[:,colmin:,3]>128).any(1))[0]; g.append(a.shape[0]-1-ys.max())
g=np.array(g,float); sh=g-gap
k=np.convolve(np.pad(sh,1,mode='edge'),[1/3]*3,mode='valid'); k=np.round(k).astype(int)
for f,a,s in zip(fs,A,k):
    b=np.zeros_like(a)
    if s>0: b[s:]=a[:-s]
    elif s<0: b[:s]=a[-s:]
    else: b=a
    Image.fromarray(b,'RGBA').save(f,'WEBP',quality=92,method=6)
print(pre,'gap',g.astype(int).tolist(),'shift',k.tolist())
