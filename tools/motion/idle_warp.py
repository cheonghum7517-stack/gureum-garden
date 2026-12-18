"""서있기(idle) 14프레임 루프: 기존 idle1 한 장을 부위별(머리·꼬리·몸통 호흡) 부드러운 변형으로 움직인다.
사용: python3 -I idle_warp.py <src.webp> <out_dir> [N]"""
import sys, os, math
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

src, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 14
os.makedirs(out, exist_ok=True)
im = np.asarray(Image.open(src).convert('RGBA')).astype(np.float64) / 255.0
H, W = im.shape[:2]
a = im[..., 3:4]
pre = np.concatenate([im[..., :3] * a, a], axis=2)   # premultiplied

yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)

def smooth(d, r0, r1):
    t = np.clip((r1 - d) / (r1 - r0), 0, 1)
    return t * t * (3 - 2 * t)

GROUND = 240.0
HEAD_C = (105.0, 98.0);  NECK = (118.0, 158.0)
TAIL_C = (242.0, 82.0);  TAIL_BASE = (222.0, 122.0)
w_head = smooth(np.hypot(xx - HEAD_C[0], yy - HEAD_C[1]), 62, 84)
w_tail = smooth(np.hypot(xx - TAIL_C[0], yy - TAIL_C[1]), 40, 58)
w_tail *= smooth(np.abs(np.minimum(yy - 135, 0)) * 0 + np.maximum(yy - 112, 0), 0, 18)  # 몸통 쪽(아래)으로 갈수록 0
w_body = smooth(np.maximum(yy - 196, 0), 0, 1e-9) * 0 + np.clip((212 - yy) / 24, 0, 1)  # 발(아래)은 고정

def rot_src(px, py, c, th, t=(0.0, 0.0)):
    # 출력 점 p가 원본 어디서 오는지: p = R(th)(s - c) + c + t  →  s = R(-th)(p - c - t) + c
    dx, dy = px - c[0] - t[0], py - c[1] - t[1]
    ct, st = math.cos(-th), math.sin(-th)
    return ct * dx - st * dy + c[0], st * dx + ct * dy + c[1]

for k in range(N):
    ph = 2 * math.pi * k / N
    breath = math.sin(ph)                    # 한 루프에 숨 한 번
    sy = 1 + 0.014 * breath                  # 몸통 세로 호흡
    # 1) 호흡: 바닥 기준 세로 스케일 (발 쪽은 고정)
    by = GROUND + (yy - GROUND) / sy
    sx_, sy_ = xx.copy(), yy + w_body * (by - yy)
    # 2) 머리: 목 기준 살짝 갸웃 + 호흡 따라 위아래
    th_h = math.radians(2.6) * math.sin(ph + 0.6)
    hx, hy = rot_src(sx_, sy_, NECK, th_h, (0.0, -0.9 * breath))
    sx_ = sx_ + w_head * (hx - sx_); sy_ = sy_ + w_head * (hy - sy_)
    # 3) 꼬리: 한 루프에 두 번 살랑
    th_t = math.radians(7.5) * math.sin(2 * ph)
    tx, ty = rot_src(sx_, sy_, TAIL_BASE, th_t)
    sx_ = sx_ + w_tail * (tx - sx_); sy_ = sy_ + w_tail * (ty - sy_)
    ch = [map_coordinates(pre[..., c], [sy_, sx_], order=3, mode='constant', cval=0.0) for c in range(4)]
    o = np.clip(np.stack(ch, axis=2), 0, 1)
    al = o[..., 3:4]
    rgb = np.where(al > 1e-4, o[..., :3] / np.maximum(al, 1e-4), 0)
    res = np.concatenate([np.clip(rgb, 0, 1), al], axis=2)
    Image.fromarray((res * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(out, f'mot_idle_l{k+1:02d}.webp'), 'WEBP', quality=88, method=6)
print('ok', N, W, H)
