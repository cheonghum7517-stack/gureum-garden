"""견종 걷기 8컷을 다시 만든다(12-23 사용자 제보: 진돗개가 걸을 때 입이 뻐끔거리고 몸이 불룩·번쩍거림).
뮤즈가 그린 걷기 8컷은 컷마다 입·머리 크기·털색이 달라 이어 붙이면 깜빡인다.
그래서 견종 1번 컷 한 장만 쓰고, 다리만 포메 원본 걷기(같은 자세로 그린 기준)의 움직임을 옮겨 붙인다:
포메 i번 → 포메 1번 광류를 구해, 몸 아래쪽(다리)에만 그만큼 견종 1번 컷을 밀어 끌어온다. 머리·등은 1번 컷 그대로.
끌려 나온 가는 조각·떨어진 조각은 지운다.
사용: python3 -I walk_steady.py <assets/room3d 폴더> <견종 폴더> [출력 폴더(없으면 덮어씀)]"""
import sys, os
import numpy as np, cv2
from PIL import Image

P, src = sys.argv[1], sys.argv[2]
out = sys.argv[3] if len(sys.argv) > 3 else src
os.makedirs(out, exist_ok=True)
L = lambda p: np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) / 255
pome = [L(os.path.join(P, f'pome_walk_f{i}.webp')) for i in range(1, 9)]
ref = L(os.path.join(src, 'pome_walk_f1.webp'))
H, W = ref.shape[:2]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def gray(p):
    rgb = p[..., :3] * p[..., 3:4] + 0.92 * (1 - p[..., 3:4])
    return (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) * 255).astype(np.uint8)
def premul(p): return np.concatenate([p[..., :3] * p[..., 3:4], p[..., 3:4]], axis=2)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
ys, _ = np.where(ref[..., 3] > 0.3)
top, bot = ys.min(), ys.max()
cut = top + 0.50 * (bot - top); band = 0.18 * (bot - top)
w = np.clip((yy - cut) / band, 0, 1)
g0 = gray(pome[0])
ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
for i in range(8):
    if i == 0:
        res = ref
    else:
        f = dis.calc(gray(pome[i]), g0, None)
        f = cv2.GaussianBlur(f, (0, 0), 2.0)
        mx = (xx + f[..., 0] * w).astype(np.float32); my = (yy + f[..., 1] * w).astype(np.float32)
        pm = np.clip(cv2.remap(premul(ref), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
        al = pm[..., 3:4]
        op = cv2.GaussianBlur(cv2.morphologyEx(al[..., 0], cv2.MORPH_OPEN, ker), (3, 3), 0)[..., None]
        al2 = np.minimum(al, np.where(yy[..., None] > cut, op, al))
        n, lab, st, _ = cv2.connectedComponentsWithStats((al2[..., 0] > 0.08).astype(np.uint8), 8)
        if n > 2:
            big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            keep = np.zeros(n, bool); keep[big] = True
            keep[1:] |= st[1:, cv2.CC_STAT_AREA] > 0.25 * st[big, cv2.CC_STAT_AREA]
            al2 = al2 * keep[lab][..., None]
        res = np.concatenate([np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0), al2], axis=2)
    Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(out, f'pome_walk_f{i+1}.webp'), 'WEBP', quality=90, method=6)
print('ok', src)
