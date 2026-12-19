"""모션 프레임 체구 맞추기 (2026-12-19, 사용자 제보: 강아지가 동작마다 작아졌다 커졌다 함)

원인: 동작 키 컷(AI 시트)마다 강아지가 그려진 크기가 달라서, 같은 동작 안에서도 키가 바뀔 때
몸이 최대 ±12% 튀었다(예: idleq 키1은 큰 머리, 키2~5는 작은 몸, carry는 전체가 큼).

방법: 서 있기(stand) 체구를 1.00으로 두고 키 컷마다 맞는 배율(FS)을 눈으로 맞춰 정했다
(같은 바닥선에 서 있기와 나란히 놓고 머리·발 크기 비교). 동작 안 배율 중 가장 큰 값을 그 동작의
MOT_SCALE로 올리고, 나머지 키는 그 비율만큼 '줄여서' 다시 굽는다(늘리지 않아 잘림·흐림 없음).
축소 기준점은 캔버스의 바닥선(아래 여백 gnd) + 강아지 가로 중심이라 발이 뜨지 않는다.

원본은 git의 기준 커밋에서 읽으므로 여러 번 돌려도 결과가 같다.
사용: python3 -I tools/motion/normalize_scale.py [기준커밋]  → 바꾼 MOT_SCALE 값을 출력
"""
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE_REF = sys.argv[1] if len(sys.argv) > 1 else 'd570876'
BODIES = {'pome': 'assets/room3d/', 'maltese': 'assets/room3d/breeds/maltese/'}

# 기존 MOT_SCALE(그룹 배율)과 캔버스 아래 여백(px, MOT_TABLE 3번째 값)
OLD_SCALE = {'walk': 1.00, 'eat': 1.12, 'drink': 1.11, 'pet': 1.00, 'belly': 1.02, 'sleep': 1.06,
             'lie': 1.05, 'idleq': 1.05, 'stand': 1.05, 'chew': 1.06, 'play': 1.04, 'carry': 1.32}
GND = {'eat': 7, 'drink': 7, 'pet': 6, 'belly': 7, 'sleep': 7, 'lie': 7, 'idleq': 7,
       'chew': 6, 'play': 6, 'carry': 6}
# 그룹: (파일 접두어, 프레임 수, 프레임 → 키 번호)
def pingpong(nk, sub, n):
    seq = list(range(nk)) + list(range(nk - 2, 0, -1))
    return [seq[i // sub] for i in range(n)]
def straight(nk, sub, n):
    return [min(nk - 1, i // sub) for i in range(n)]
GROUPS = {
    'idleq': ('mot_idleq_s', 12, straight(6, 2, 12)),
    'eat':   ('mot_eat_s',   16, pingpong(3, 4, 16)),
    'drink': ('mot_drink_s', 16, pingpong(3, 4, 16)),
    'chew':  ('mot_chew_s',  16, pingpong(3, 4, 16)),
    'play':  ('mot_play_s',  16, pingpong(3, 4, 16)),
    'carry': ('mot_carry_s', 12, straight(3, 4, 12)),
    'pet':   ('mot_pet_s',   14, pingpong(2, 7, 14)),
    'belly': ('mot_belly_s', 12, pingpong(4, 2, 12)),
    'lie':   ('mot_lie_s',   12, pingpong(4, 2, 12)),
    'sleep': ('mot_sleep_s', 14, pingpong(2, 7, 14)),
}
# 키 컷별 체구 배율(서 있기 = 1.00 기준, 기존 MOT_SCALE 위에 곱함)
FS = {
    'idleq': [1.00, 0.93, 1.05, 1.10, 1.10, 1.12],
    'eat':   [0.88, 0.92, 0.98],
    'drink': [0.92, 0.92, 0.95],
    'chew':  [1.00, 1.05, 0.92],
    'play':  [1.00, 1.00, 1.00],
    'carry': [0.90, 0.88, 0.92],
    'pet':   [0.97, 0.97],
    'belly': [0.92, 1.00, 1.05, 1.00],
    'lie':   [1.00, 1.06, 1.00, 1.00],
    'sleep': [1.00, 1.00],
}
FS_BODY = {'maltese': {'carry': [0.94, 0.94, 0.92]}}   # 말티즈 그림에서 다르게 보이는 키
WALK_SCALE = 0.96                                       # 걷기 8프레임은 키가 고르게 커서 그룹 배율만 낮춘다


def git_image(path):
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{BASE_REF}:{path}'],
                         check=True, capture_output=True).stdout
    return Image.open(io.BytesIO(raw)).convert('RGBA')


def shrink(img, s, gnd):
    """바닥선·가로 중심을 고정하고 강아지를 s(≤1)배로 줄인다 (premultiplied로 가장자리 테두리 방지)."""
    if abs(s - 1) < 1e-4:
        return img
    a = np.asarray(img).astype(np.float64) / 255.0
    pre = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], axis=2)
    H, W = a.shape[:2]
    xs = np.where(a[..., 3].max(0) > 0.1)[0]
    cx = (xs.min() + xs.max()) / 2.0
    gy = H - 1 - gnd
    nw, nh = W * s, H * s
    small = Image.fromarray((pre * 255 + 0.5).astype(np.uint8), 'RGBA').resize(
        (max(1, round(nw)), max(1, round(nh))), Image.LANCZOS)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(small, (round(cx - cx * s), round(gy - gy * s)))
    p = np.asarray(out).astype(np.float64) / 255.0
    al = p[..., 3:]
    rgb = np.where(al > 1e-4, p[..., :3] / np.maximum(al, 1e-4), 0)
    return Image.fromarray((np.concatenate([rgb, al], 2).clip(0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def main():
    new_scale = {'walk': round(OLD_SCALE['walk'] * WALK_SCALE, 3), 'stand': OLD_SCALE['stand']}
    for g, (pre, n, kmap) in GROUPS.items():
        top = max(max(FS_BODY.get(b, {}).get(g, FS[g])) for b in BODIES)
        new_scale[g] = round(OLD_SCALE[g] * top, 3)
        for body, d in BODIES.items():
            fs = FS_BODY.get(body, {}).get(g, FS[g])
            for i in range(n):
                name = f'{pre}{i + 1:02d}.webp'
                img = git_image(d + name)
                s = fs[kmap[i]] / top
                if abs(s - 1) < 1e-4:
                    continue                       # 배율 1인 프레임은 원본 그대로(다시 압축하지 않음)
                out = shrink(img, s, GND[g])
                out.save(os.path.join(ROOT, d, name), 'WEBP', quality=88, method=6)
    print('MOT_SCALE =', new_scale)


if __name__ == '__main__':
    main()
