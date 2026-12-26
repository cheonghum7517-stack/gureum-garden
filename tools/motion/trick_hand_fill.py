# 손 표시 다듬기: 손이 아닌 쪽에서 강아지 몸과 이어지지 않은 작은 조각(손 가장자리 얼룩) = 손
import sys,glob,numpy as np
from PIL import Image
from scipy import ndimage as ndi
for f in sorted(glob.glob(sys.argv[1]+'/mot_*_s*.webp')):
    a=np.array(Image.open(f).convert('RGBA')); al=a[...,3]
    hand=al==254
    if hand.sum()<50: continue
    op=al>40; rest=op&~hand
    lb,n=ndi.label(rest)
    if n<2: continue
    sz=ndi.sum(rest,lb,range(1,n+1)); big=int(np.argmax(sz))+1
    near=ndi.binary_dilation(hand,iterations=3)
    add=np.zeros_like(hand)
    for k in range(1,n+1):
        if k==big or sz[k-1]>1500: continue
        m=lb==k
        if (m&near).any(): add|=m
    a[...,3]=np.where(add&(al>=250),254,al)
    Image.fromarray(a,'RGBA').save(f,'WEBP',quality=92,method=6)
    print(f.split('/')[-1],int(add.sum()))
