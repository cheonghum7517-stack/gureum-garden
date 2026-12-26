"""재롱 영상 끝 컷 → 서기 첫 컷(mot_idle_l01) 사이 이어 주기 컷(12-26). 영상 끝 자세가 서기 컷과 달라 돌아갈 때 '툭' 바뀌는 걸 막는다.
서기 컷을 재롱 캔버스 좌표로 옮긴 뒤, 양방향 광류(DIS)로 한 장씩 밀어 맞춘다(앞쪽은 끝 컷, 뒤쪽은 서기 컷 — 섞지 않음 → 유령 없음). 손(알파 254)은 뺀다.
사용: python3 -I trick_tween_end.py <몸 폴더> <그룹> <마지막 번호> <장수> <재롱 W> <H> <offx> <ms> <서기 W> <H> <서기 ms> [넓히기 전 재롱 W]"""
import sys,os,numpy as np,cv2
from PIL import Image
d,g,last,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
TW,TH,offx,ms,SW,SH,sms=int(sys.argv[5]),int(sys.argv[6]),float(sys.argv[7]),float(sys.argv[8]),int(sys.argv[9]),int(sys.argv[10]),float(sys.argv[11])
A=np.asarray(Image.open(f'{d}/mot_{g}_s{last:02d}.webp').convert('RGBA')).astype(np.float32)/255
A[...,3]=np.where(np.abs(A[...,3]-254/255)<1e-3,0,A[...,3])
B0=np.asarray(Image.open(f'{d}/mot_idle_l01.webp').convert('RGBA')).astype(np.float32)/255
W0=int(sys.argv[12]) if len(sys.argv)>12 else TW   # 양옆을 넓혀 뽑은 캔버스: 가로 보정은 넓히기 전 폭 기준
k=sms/ms; tx=(-SW/2*sms)/ms+TW/2-offx*W0; ty=(TH-1)-(SH-1)*k
M=np.float32([[k,0,tx],[0,k,ty]])
pm=lambda p: np.concatenate([p[...,:3]*p[...,3:4],p[...,3:4]],2)
B=cv2.warpAffine(pm(B0),M,(TW,TH),flags=cv2.INTER_CUBIC,borderValue=0)
Ap=pm(A)
def gray(p): return (cv2.cvtColor(p[...,:3]+0.92*(1-p[...,3:4]),cv2.COLOR_RGB2GRAY)*255).clip(0,255).astype(np.uint8)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
fab=dis.calc(gray(Ap),gray(B),None); fba=dis.calc(gray(B),gray(Ap),None)
yy,xx=np.mgrid[0:TH,0:TW].astype(np.float32)
def bw(img,f,t): return cv2.remap(img,xx-t*f[...,0],yy-t*f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
for i in range(1,n+1):
    t=i/(n+1)
    # 한 장에서만 밀어 맞춘다(두 장을 고르거나 섞으면 코·다리가 끊기거나 겹친다): 앞쪽 절반은 끝 컷, 뒤쪽은 서기 컷
    m=bw(Ap,fab,t) if t<=0.5 else bw(B,fba,1-t)
    m=np.clip(m,0,1); al=m[...,3:4]
    rgb=np.where(al>1e-4,m[...,:3]/np.maximum(al,1e-4),0)
    o=(np.concatenate([np.clip(rgb,0,1),al],2)*255+0.5).astype(np.uint8)
    o[...,3]=np.where(o[...,3]>=250,255,np.minimum(o[...,3],253))   # 254는 손 표시라 쓰지 않음
    Image.fromarray(o,'RGBA').save(f'{d}/mot_{g}_s{last+i:02d}.webp','WEBP',quality=92,method=6)
print('tween',g,last+1,'~',last+n)
