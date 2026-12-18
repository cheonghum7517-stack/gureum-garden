"""걷기 8프레임 사이사이에 한 장씩 끼워 16프레임으로 만든다.
이웃한 두 컷은 다리 위치만 조금 다르므로, 양방향 광류(DIS)로 각각 반쯤 밀어 맞춘 뒤 섞는다.
사용: python3 -I walk_tween.py <assets/room3d 폴더> <출력 폴더>"""
import sys, os
import numpy as np, cv2
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
fr = [np.asarray(Image.open(os.path.join(src, f'pome_walk_f{i}.webp')).convert('RGBA')).astype(np.float32) / 255 for i in range(1, 9)]
H, W = fr[0].shape[:2]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)

def gray(p):  # 배경 위에 얹은 밝기(알파 경계도 흐름에 반영)
    rgb = p[..., :3] * p[..., 3:4] + 0.92 * (1 - p[..., 3:4])
    return (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY) * 255).astype(np.uint8)

def premul(p): return np.concatenate([p[..., :3] * p[..., 3:4], p[..., 3:4]], axis=2)

def back_warp(img, flow, t):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mx = xx - t * flow[..., 0]; my = yy - t * flow[..., 1]
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

k = 1
for i in range(8):
    a, b = fr[i], fr[(i + 1) % 8]
    ga, gb = gray(a), gray(b)
    fab = dis.calc(ga, gb, None)   # a→b
    fba = dis.calc(gb, ga, None)   # b→a
    # 중간(t=0.5): a를 a→b 흐름의 반만큼, b를 b→a 흐름의 반만큼 끌어온다(역방향 샘플링 근사)
    wa = back_warp(premul(a), fab, 0.5)
    wb = back_warp(premul(b), fba, 0.5)
    # 섞으면 다리가 두 겹(유령)으로 보여서, 알파가 큰 쪽 한 장만 고른다(밀어 맞춘 a 기준, 비는 곳만 b로 채움)
    pick = (wa[..., 3:4] >= 0.5 * wb[..., 3:4])
    mid = np.clip(np.where(pick, wa, wb), 0, 1)
    al = mid[..., 3:4]
    rgb = np.where(al > 1e-4, mid[..., :3] / np.maximum(al, 1e-4), 0)
    for img in (a, np.concatenate([np.clip(rgb, 0, 1), al], axis=2)):
        Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(out, f'mot_walk_t{k:02d}.webp'), 'WEBP', quality=88, method=6)
        k += 1
print('ok', k - 1, W, H)
