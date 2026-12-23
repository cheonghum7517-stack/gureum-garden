"""쓰다듬기 컷의 사람 손 자리(12-23): 위 35%를 통째로 빼면 머리 털 색이 안 바뀌어 머리 위에 띠가 생김.
손 = 살색(분홍 섞인 베이지)이면서 그림 위쪽 가장자리에 닿아 들어오는 덩어리. 그 덩어리만 빼고 나머지 털은 다 맞춘다."""
import numpy as np, cv2
from scipy import ndimage as ndi
def hand_mask(A,L):
    """A: RGBA float 0..1 또는 uint8, L: Lab(L 0..100). 손 픽셀 True."""
    al=A[...,3] if A.dtype!=np.uint8 else A[...,3]/255.
    a,b=L[...,1],L[...,2]; ch=np.hypot(a,b); hue=np.degrees(np.arctan2(b,a))
    skin=(al>.5)&(L[...,0]>45)&(a>7)&(hue>28)&(hue<66)&(ch>13)&(ch<45)
    h=A.shape[0]; skin[int(h*.55):]=False
    skin=ndi.binary_opening(skin,iterations=2)
    lb,n=ndi.label(skin)
    keep=np.zeros_like(skin)
    for i in range(1,n+1):
        c=lb==i; ys,xs=np.nonzero(c)
        if ys.min()<=int(h*.06) and c.sum()>300: keep|=c       # 위 가장자리에서 들어오는 덩어리만
    return ndi.binary_dilation(keep,iterations=3)
