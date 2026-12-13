"""기존 bg_day.png 에서 나무·연못·무지개 스프라이트를 떼어낸다 (배경은 투명 처리).

새 맵에서 화풍이 100% 같도록 원본 픽셀을 그대로 재사용한다.
배경 제거는 '가장자리에서 배경색으로 이어진 픽셀만 지우는' 플러드필 방식이라
나뭇잎 안쪽의 같은 색 픽셀은 살아남는다.
"""
import os
from collections import deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'map-assets', 'bg_day.png')
OUT = os.path.join(ROOT, 'map-assets', '_kit')
os.makedirs(OUT, exist_ok=True)

CREAM = {(253, 238, 213), (255, 250, 239), (246, 228, 200), (243, 223, 192),
         (235, 203, 174), (223, 192, 158), (250, 234, 208), (43, 128, 222)}
GRASS = {(132, 158, 57), (147, 172, 70), (167, 188, 86), (108, 138, 44),
         (127, 168, 69), (99, 144, 58), (70, 112, 50)}

TREES = {
    'tree_a': ((62, 64, 148, 154), CREAM),
    'tree_b': ((571, 64, 657, 154), CREAM),
    'tree_c': ((58, 719, 144, 817), GRASS),
    'tree_d': ((478, 720, 556, 804), GRASS),
    'tree_e': ((571, 1225, 657, 1317), GRASS),
    'tree_f': ((214, 1240, 291, 1322), GRASS),
}


def cut(im, bg, keep_colors=()):
    a = np.array(im.convert('RGB'))
    h, w, _ = a.shape
    bgm = np.zeros((h, w), bool)
    for c in bg:
        bgm |= (a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1]) & (a[:, :, 2] == c[2])
    for c in keep_colors:
        bgm &= ~((a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1]) & (a[:, :, 2] == c[2]))
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bgm[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bgm[y, x] and not seen[y, x]:
                seen[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and bgm[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True; q.append((ny, nx))
    out = np.array(im.convert('RGBA'))
    out[seen, 3] = 0
    return Image.fromarray(out)


im = Image.open(SRC).convert('RGB')

KEEP = {(70, 112, 50), (99, 144, 58), (127, 168, 69), (49, 84, 40), (34, 72, 36),
        (30, 60, 34), (62, 92, 36), (108, 135, 49), (131, 155, 69), (118, 144, 58),
        (107, 74, 52), (138, 90, 68), (92, 58, 44), (58, 35, 24), (188, 188, 152),
        (183, 181, 144), (176, 188, 140), (189, 196, 169),
        (255, 156, 172), (250, 142, 157), (244, 143, 177), (255, 233, 101),
        (255, 179, 105), (255, 246, 232), (212, 104, 143), (249, 214, 107),
        (195, 166, 232), (112, 191, 253), (133, 221, 157), (121, 201, 143),
        (215, 122, 135), (215, 140, 82), (201, 138, 46), (246, 194, 91)}


def keep_only(im, keep):
    a = np.array(im.convert('RGBA'))
    m = np.zeros(a.shape[:2], bool)
    for c in keep:
        m |= (a[:, :, 0] == c[0]) & (a[:, :, 1] == c[1]) & (a[:, :, 2] == c[2])
    a[~m, 3] = 0
    a[a[:, :, 3] == 0, :3] = 0
    return Image.fromarray(a)


for k, (box, bg) in TREES.items():
    keep_only(im.crop(box), KEEP).save(os.path.join(OUT, k + '.png'))

# 무지개 — 색 띠 + 외곽선만 남기기
RAINBOW_COLORS = {
    (255, 156, 172), (250, 142, 157), (255, 179, 105), (250, 163, 96),
    (255, 233, 101), (246, 212, 92), (133, 221, 157), (121, 201, 143),
    (112, 191, 253), (102, 174, 230), (191, 132, 225), (174, 120, 205),
    (195, 166, 232), (127, 182, 232), (149, 103, 176), (153, 105, 180),
    (244, 143, 177), (255, 234, 168), (249, 214, 107), (255, 246, 232),
    (215, 122, 135), (215, 140, 82),
}
rb = cut(im.crop((272, 562, 450, 716)), {(42, 27, 34)} | CREAM)
# 외곽선은 색 띠에 붙은 것만 남긴다
ra = np.array(rb)
rgb = (ra[:, :, :3] == np.array([42, 27, 34])).all(axis=2)
colored = np.zeros(rgb.shape, bool)
for c in RAINBOW_COLORS:
    colored |= (ra[:, :, :3] == np.array(c)).all(axis=2)
from scipy import ndimage as ndi  # noqa: E402
near = ndi.binary_dilation(colored, iterations=2)
ra[rgb & ~near, 3] = 0
# 무지개 색띠와 이어진 가장 큰 덩어리만 남긴다 (주변 회색 외곽선 조각 제거)
lab, n = ndi.label(ra[:, :, 3] > 10)
if n > 1:
    sizes = ndi.sum(ra[:, :, 3] > 10, lab, range(1, n + 1))
    keep = int(np.argmax(sizes)) + 1
    ra[lab != keep, 3] = 0
# 투명 픽셀의 RGB 는 0 으로
ra[ra[:, :, 3] == 0, :3] = 0
Image.fromarray(ra).save(os.path.join(OUT, 'rainbow.png'))

# 연못 — 물빛 경계 상자만 크롭
a = np.array(im)
water = (a[:, :, 0] == 44) & (a[:, :, 1] == 104) & (a[:, :, 2] == 132)
ys, xs = np.where(water)
box = (xs.min() - 8, ys.min() - 6, xs.max() + 9, ys.max() + 9)
cut(im.crop(box), GRASS).save(os.path.join(OUT, 'pond.png'))
print('pond box', box)

print('kit written:', sorted(os.listdir(OUT)))
