"""구름별 정원 — 4단 맵(쉼터 > 비석 > 무지개다리 > 구름나라) 배경 도트아트 생성기.

원본 map-assets/bg_day.png (720x1472) 의 화풍·색만 그대로 물려받아 1080x2900 으로 넓힌다.
(2026-12-13 v3: 비석존을 1140px 로 키우고 꽃잔디 쉼터를 아래로 내림)
- 팔레트: 원본에서 뽑은 색만 사용 (밤 이미지는 원본 day→night 팔레트 매핑으로 만든다)
- 나무·무지개·연못은 원본 픽셀을 그대로 떼어 쓴다 (_kit/)
- 뭉게구름 테두리·잔디·보도블록·소나무·꽃은 원본과 같은 도트 규칙으로 새로 그린다
"""
import math
import os
import random

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ── 팔레트 (원본 bg_day.png 에서 추출) ──────────────────────────────
SKY = (43, 128, 222)
SEA = (243, 223, 192)
BODY = (253, 238, 213)
FLOOR = (253, 238, 213)
HILITE = (255, 250, 239)
SHADE = (235, 203, 174)
SHADE2 = (217, 184, 148)
DEEP = (223, 192, 158)
OUTLINE = (42, 27, 34)
GRASS = (132, 158, 57)
GRASS_DK = (108, 138, 44)
GRASS_L = (147, 172, 70)
GRASS_LL = (167, 188, 86)
GRASS_XL = (127, 168, 69)
GRASS_EDGE = (70, 112, 50)
STONE = (250, 234, 208)
STONE2 = (246, 228, 200)
STONE_GR = (223, 192, 158)
STONE_DG = (201, 155, 128)
PATH = (225, 180, 134)
PATH_DK = (201, 155, 128)
PATH_L = (240, 201, 158)
PATH_PEB = (107, 74, 52)
GOLD = (201, 138, 46)
GOLD_L = (246, 194, 91)
GOLD_LL = (255, 233, 101)
TRUNK = (107, 74, 52)
TRUNK_L = (138, 90, 68)
PINE = (70, 112, 50)
PINE_DK = (49, 84, 40)
PINE_XD = (34, 72, 36)
PINE_LL = (99, 144, 58)
PINE_M = (62, 92, 36)
GRAY = (188, 188, 152)
GRAY_L = (189, 196, 169)
SHADOW = (176, 188, 140)
FLOWERS = [(255, 156, 172), (250, 142, 157), (244, 143, 177), (255, 233, 101),
           (255, 179, 105), (255, 246, 232), (212, 104, 143), (249, 214, 107),
           (195, 166, 232), (112, 191, 253), (133, 221, 157)]
SOFT_FLOWERS = [(244, 143, 177), (255, 246, 232), (255, 233, 101), (195, 166, 232),
                (255, 179, 105), (133, 221, 157)]

# ── 맵 크기와 구역 (아트 픽셀) ─────────────────────────────────────
W, H = 1080, 2900
SKY_H = 112
ISLAND_OUT = (58, 100, 1022, 758)     # ☁️ 구름나라 바깥 테두리
ISLAND_FLOOR = (106, 146, 974, 712)
GRAVE = (60, 900, 1020, 2040)         # 🪦 추모 비석(현충원형) — 1140px 높이로 확장
MEADOW = (60, 2080, 1020, 2840)       # 🌿 꽃잔디 쉼터
RAIN_PASTE = (455, 771)               # 무지개다리 붙이는 자리
POND_ANCHOR = (206, 2692)             # 연못(쉼터 산책존 왼쪽)

YY, XX = np.mgrid[0:H, 0:W]


# ── 그리기 도우미 ───────────────────────────────────────────────
def blank():
    a = np.zeros((H, W, 3), np.uint8)
    a[:, :] = SEA
    return a


def rrect_mask(box, r):
    x0, y0, x1, y1 = box
    m = np.zeros((H, W), bool)
    m |= (XX >= x0 + r) & (XX <= x1 - r) & (YY >= y0) & (YY <= y1)
    m |= (YY >= y0 + r) & (YY <= y1 - r) & (XX >= x0) & (XX <= x1)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        m |= (XX - cx) ** 2 + (YY - cy) ** 2 <= r * r
    return m


def ell_mask(cx, cy, rx, ry):
    return ((XX - cx) / max(rx, 0.1)) ** 2 + ((YY - cy) / max(ry, 0.1)) ** 2 <= 1.0


def erode(m, n=1):
    out = m.copy()
    for _ in range(n):
        e = out.copy()
        e[1:, :] &= out[:-1, :]
        e[:-1, :] &= out[1:, :]
        e[:, 1:] &= out[:, :-1]
        e[:, :-1] &= out[:, 1:]
        out = e
    return out


def outline_of(mask):
    return mask & ~erode(mask, 1)


def put(arr, mask, color):
    arr[mask] = color


# ── 뭉게구름 테두리 ─────────────────────────────────────────────
def puff_ring(arr, box, inner, thick=40, seed=7, body=BODY):
    r = random.Random(seed)
    band = rrect_mask(box, thick + 8) & ~rrect_mask(inner, 24)
    puffs = []

    def along(pb, scale=1.0):
        bx0, by0, bx1, by1 = pb
        for yy in (by0, by1):
            x = bx0 + r.uniform(0, 10)
            while x < bx1:
                rad = r.uniform(thick * 0.44, thick * 0.64) * scale
                puffs.append((x, yy, rad))
                x += rad * r.uniform(1.02, 1.42)
        for xx in (bx0, bx1):
            y = by0 + r.uniform(0, 10)
            while y < by1:
                rad = r.uniform(thick * 0.44, thick * 0.64) * scale
                puffs.append((xx, y, rad))
                y += rad * r.uniform(1.02, 1.42)

    along(box)
    ix0, iy0, ix1, iy1 = inner
    along((ix0 - thick * 0.34, iy0 - thick * 0.34, ix1 + thick * 0.34, iy1 + thick * 0.34), 0.90)

    union = band.copy()
    circles = []
    for cx, cy, rad in puffs:
        m = ell_mask(cx, cy, rad, rad * r.uniform(0.80, 0.98))
        circles.append((m, cx, cy, rad))
        union |= m
    put(arr, union, body)

    for m, cx, cy, rad in circles:
        sel = m & union
        ring = sel & ((XX - cx) ** 2 / max(rad, 1) ** 2 + (YY - cy) ** 2 / max(rad, 1) ** 2 >= 0.68) & (YY > cy - rad * 0.30)
        arr[ring] = SHADE
        deep = sel & ((XX - cx) ** 2 / max(rad, 1) ** 2 + (YY - cy) ** 2 / max(rad, 1) ** 2 >= 0.86) & (YY > cy + rad * 0.18)
        arr[deep] = SHADE2
        hl = m & ell_mask(cx - rad * 0.18, cy - rad * 0.34, rad * 0.60, rad * 0.52)
        arr[hl & union & ~ring & ~deep] = HILITE

    arr[outline_of(union)] = OUTLINE
    return union


# ── 잔디 ────────────────────────────────────────────────────────
def grass_fill(arr, mask, seed=3, density=0.26):
    r = np.random.default_rng(seed)
    put(arr, mask, GRASS)
    roll = r.random((H, W))
    arr[mask & (roll < density * 0.58)] = GRASS_L
    arr[mask & (roll >= density * 0.58) & (roll < density * 0.82)] = GRASS_LL
    arr[mask & (roll >= density * 0.82) & (roll < density * 0.93)] = GRASS_DK
    arr[mask & (roll >= density * 0.93) & (roll < density)] = GRASS_XL


# ── 보도블록 ───────────────────────────────────────────────────
def pave(arr, mask, seed=5, bw=30, bh=17):
    """정갈한 현충원 보도블록 — 큰 블록 + 옅은 줄눈."""
    r = np.random.default_rng(seed)
    put(arr, mask, STONE)
    rowi = (YY // bh) % 2
    offx = np.where(rowi == 0, 0, bw // 2)
    grout = ((YY % bh) == 0) | (((XX + offx) % bw) == 0)
    arr[mask & grout] = STONE_GR
    tone = r.random((H, W))
    arr[mask & ~grout & (tone < 0.34)] = STONE2
    arr[mask & ~grout & (tone > 0.965)] = STONE_DG
    # 블록마다 아주 살짝 밝은 모서리
    arr[mask & (((YY % bh) == 1)) & (tone < 0.5)] = (253, 244, 224)


def stone_outline(arr, mask, color=STONE_DG):
    arr[outline_of(mask)] = color


# ── 꽃 ──────────────────────────────────────────────────────────
def flower_cluster(arr, x, y, seed=0, colors=None):
    r = random.Random(seed)
    colors = colors or SOFT_FLOWERS
    for i in range(r.randint(1, 3)):
        fx, fy = x + r.randint(-5, 5), y + r.randint(-3, 3)
        c = colors[r.randint(0, len(colors) - 1)]
        arr[fy, fx] = c
        if r.random() < 0.7:
            arr[fy - 1, fx] = c
        if r.random() < 0.5:
            arr[fy, fx + 1] = c
        if r.random() < 0.4:
            arr[fy + 1, fx] = GRASS_DK
        if r.random() < 0.30:
            arr[fy - 1, fx + 1] = HILITE


def scatter_flowers(arr, mask, n, seed=9, colors=None):
    r = np.random.default_rng(seed)
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return
    for i in r.integers(0, len(ys), n):
        flower_cluster(arr, int(xs[i]), int(ys[i]), seed=int(xs[i] * 7 + ys[i]), colors=colors)


# ── 소나무 (둥근 층) ────────────────────────────────────────────
def pine_tree(arr, x, ybase, height=104, seed=0):
    r = random.Random(seed)
    w0 = height * 0.40
    arr[ell_mask(x, ybase + 1, w0 * 0.60, 5)] = SHADOW
    tw = max(3, int(height * 0.055))
    arr[int(ybase - height * 0.26):ybase, x - tw // 2:x + tw // 2 + 1] = TRUNK
    arr[int(ybase - height * 0.26):ybase, x - tw // 2 - 1:x - tw // 2] = TRUNK_L
    leaf = np.zeros((H, W), bool)
    tiers = 5
    for i in range(tiers):
        t = i / (tiers - 1)                     # 0 바닥 → 1 꼭대기
        cy = ybase - height * (0.26 + 0.62 * t)
        half = w0 * (1.05 - 0.70 * t)
        leaf |= ell_mask(x + r.uniform(-1.5, 1.5), cy, half, half * 0.52)
    arr[leaf] = PINE
    arr[leaf & (YY > ybase - height * 0.52)] = PINE_M
    inner = erode(leaf, 3)
    arr[inner & (YY < ybase - height * 0.55)] = PINE_LL
    # 잎 다발 점
    for i in range(26):
        fx = int(x + r.uniform(-w0, w0))
        fy = int(ybase - height * r.uniform(0.28, 0.92))
        if leaf[fy, fx]:
            arr[fy, fx] = PINE_DK if r.random() < 0.5 else PINE_LL
    arr[outline_of(leaf)] = PINE_XD


def small_tree(arr, x, ybase, h=48, seed=0):
    r = random.Random(seed)
    arr[ell_mask(x, ybase + 1, h * 0.36, 4)] = SHADOW
    arr[int(ybase - h * 0.30):ybase, x - 1:x + 2] = TRUNK
    leaf = np.zeros((H, W), bool)
    for i in range(3):
        cx = x + r.randint(-4, 4)
        cy = ybase - h * (0.44 + i * 0.16)
        rad = h * (0.34 - i * 0.06)
        leaf |= ell_mask(cx, cy, rad, rad * 0.86)
    arr[leaf] = PINE
    arr[leaf & (YY > ybase - h * 0.50)] = PINE_M
    for i in range(8):
        fx = int(x + r.uniform(-h * 0.3, h * 0.3))
        fy = int(ybase - h * r.uniform(0.4, 0.9))
        if leaf[fy, fx]:
            arr[fy, fx] = PINE_LL
    arr[outline_of(leaf)] = PINE_XD


# ── 스프라이트 붙이기 ───────────────────────────────────────────
def paste_sprite(arr, name, x, y, shadow=None):
    """x, y = 바닥 중앙 앵커. 알파 0 은 건너뛴다."""
    im = Image.open(os.path.join(ROOT, 'map-assets', '_kit', name + '.png')).convert('RGBA')
    px = im.load()
    ox, oy = int(x - im.width / 2), int(y - im.height)
    if shadow:
        arr[ell_mask(x, y + 1, shadow, shadow * 0.22)] = (176, 188, 140)
    for yy in range(im.height):
        for xx in range(im.width):
            r, g, b, a = px[xx, yy]
            if a > 10:
                Y, X = oy + yy, ox + xx
                if 0 <= Y < H and 0 <= X < W:
                    arr[Y, X] = (r, g, b)


# ── 길 ──────────────────────────────────────────────────────────
def path_line(arr, pts, width=56, seed=11, color=PATH, wiggle=0.03, edge=True):
    r = np.random.default_rng(seed)
    m = np.zeros((H, W), bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = max(math.hypot(dx, dy), 1)
        steps = int(L)
        for i in range(steps + 1):
            t = i / max(steps, 1)
            cx, cy = x0 + dx * t, y0 + dy * t
            rad = width / 2 * (1 + wiggle * math.sin(t * 9.0 + seed))
            m |= ell_mask(cx, cy, rad, rad)
    put(arr, m, color)
    roll = r.random((H, W))
    arr[m & (roll < 0.16)] = PATH_L
    arr[m & (roll >= 0.16) & (roll < 0.30)] = PATH_DK
    arr[m & (roll > 0.988)] = PATH_PEB
    if edge:
        arr[outline_of(m)] = (198, 158, 112)
    return m


def cloud_blob(arr, cx, cy, w, h, seed=0, body=BODY, edge=DEEP, hi=HILITE, shade=SHADE):
    r = random.Random(seed)
    m = np.zeros((H, W), bool)
    lobes = 3 + r.randint(0, 2)
    for i in range(lobes):
        lx = cx + (i - (lobes - 1) / 2) * (w / lobes) * 0.9
        ly = cy + r.uniform(-h * 0.16, h * 0.16)
        m |= ell_mask(lx, ly, w / lobes * 0.62, h * 0.52)
    m |= ell_mask(cx, cy + h * 0.22, w * 0.40, h * 0.30)
    border = outline_of(m)
    arr[m] = body
    arr[border] = edge
    hl = m & ell_mask(cx - w * 0.06, cy - h * 0.20, w * 0.26, h * 0.22)
    arr[hl] = hi
    arr[m & (YY > cy + h * 0.30)] = shade


def star4(arr, x, y, color=GOLD_L, hi=GOLD_LL):
    for dy, dx in ((-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, -2), (0, -1), (0, 1), (0, 2)):
        Y, X = y + dy, x + dx
        if 0 <= Y < H and 0 <= X < W:
            arr[Y, X] = color
    arr[y, x] = hi


def lantern(arr, x, ybase):
    """석등 — 정갈한 돌 등불 (가운데 길 양옆)."""
    g, gl, dg = (188, 188, 152), (189, 196, 169), (201, 155, 128)
    dark = (140, 132, 118)
    # 받침 (넓게)
    arr[ybase - 4:ybase, x - 9:x + 10] = dg
    arr[ybase - 6:ybase - 4, x - 8:x + 9] = g
    arr[ybase - 6, x - 8:x + 9] = gl
    # 기둥
    arr[ybase - 18:ybase - 6, x - 3:x + 4] = g
    arr[ybase - 18:ybase - 6, x - 3:x - 2] = gl
    arr[ybase - 18:ybase - 6, x + 3:x + 4] = dark
    # 등불 상자 (불빛)
    arr[ybase - 28:ybase - 18, x - 7:x + 8] = g
    arr[ybase - 27:ybase - 19, x - 6:x + 7] = (255, 246, 232)
    arr[ybase - 26:ybase - 20, x - 5:x + 6] = (255, 233, 101)
    arr[ybase - 24:ybase - 22, x - 3:x + 4] = (255, 250, 239)
    arr[ybase - 28:ybase - 18, x - 7:x - 6] = gl
    arr[ybase - 28:ybase - 18, x + 7:x + 8] = dark
    # 지붕 (처마)
    arr[ybase - 33:ybase - 28, x - 9:x + 10] = dg
    arr[ybase - 31:ybase - 30, x - 9:x + 10] = gl
    arr[ybase - 33, x - 9:x + 10] = dark
    # 꼭지
    arr[ybase - 36:ybase - 33, x - 2:x + 3] = dg
    arr[ybase - 36, x - 2:x + 3] = dark
    # 좌우 외곽선
    arr[ybase - 33:ybase, x - 10:x - 9] = dark
    arr[ybase - 33:ybase, x + 10:x + 11] = dark


def fence(arr, x0, x1, y, posts=9):
    """낮은 나무 울타리 — 기둥 + 두 줄 가로대 (1px 외곽선)."""
    step = (x1 - x0) / max(posts - 1, 1)
    m = np.zeros((H, W), bool)
    for i in range(posts):
        fx = int(x0 + i * step)
        m[y - 21:y, fx - 1:fx + 2] = True
    m[y - 17:y - 13, x0:x1 + 1] = True
    m[y - 9:y - 5, x0:x1 + 1] = True
    arr[m] = PATH_DK
    for i in range(posts):
        fx = int(x0 + i * step)
        arr[y - 21:y - 1, fx - 1:fx] = TRUNK
    arr[y - 16:y - 14, x0:x1 + 1] = PATH_L
    arr[y - 8:y - 6, x0:x1 + 1] = PATH_L
    arr[outline_of(m)] = TRUNK


# ═══════════════════════════════════════════════════════════════
# 미리보기용 슬롯(자리) 좌표 — index.html 과 같은 값 (아트 px)
GRAVE_COLS = [185, 301, 417, 663, 779, 895]
GRAVE_ROWS = [1120, 1240, 1360, 1480, 1600, 1720, 1840, 1960]
SHELTER_COLS = [200, 420, 660, 880]
SHELTER_ROWS = [2180, 2300, 2420]


def build(preview=True):
    arr = blank()
    r = np.random.default_rng(21)

    # ── 하늘 띠 ─────────────────────────────────────────────
    arr[0:SKY_H + 24, :] = SKY
    for _ in range(110):
        x = int(r.integers(0, W)); y = int(r.integers(6, SKY_H))
        arr[y, x] = HILITE
        if r.random() < 0.22:
            arr[y - 1, x] = HILITE; arr[y + 1, x] = HILITE
            arr[y, x - 1] = HILITE; arr[y, x + 1] = HILITE
    for _ in range(6):
        star4(arr, int(r.integers(30, W - 30)), int(r.integers(10, SKY_H - 6)), HILITE, (255, 246, 232))

    # ── 바깥 구름바다 ───────────────────────────────────────
    sea = np.ones((H, W), bool)
    for color, p in ((BODY, 0.018), (STONE2, 0.010), (HILITE, 0.006)):
        arr[sea & (r.random((H, W)) < p)] = color
    for i in range(0, W, 8):
        h = 10 + int(7 * math.sin(i * 0.009) + 5 * math.sin(i * 0.031 + 2))
        arr[SKY_H + 24:SKY_H + 24 + h, i:i + 8] = BODY
        arr[SKY_H + 23 + h, i:i + 8] = DEEP

    # ── ☁️ 구름나라 ─────────────────────────────────────────
    puff_ring(arr, ISLAND_OUT, ISLAND_FLOOR, thick=40, seed=77)
    floor = rrect_mask(ISLAND_FLOOR, 26)
    put(arr, floor, FLOOR)
    inner = erode(floor, 8)
    roll = r.random((H, W))
    arr[inner & (roll < 0.022)] = HILITE
    arr[inner & (roll >= 0.022) & (roll < 0.032)] = STONE2

    # 구름 디딤돌 산책길
    for i, (x, y) in enumerate([(300, 486), (410, 424), (540, 392), (670, 424), (780, 486)]):
        cloud_blob(arr, x, y, 92, 38, seed=100 + i, body=SEA, edge=SHADE2, hi=BODY, shade=SHADE)
    for x, y, w, h in ((196, 610, 130, 46), (884, 610, 130, 46), (540, 228, 160, 48),
                       (206, 238, 90, 32), (874, 238, 90, 32), (540, 610, 120, 40)):
        cloud_blob(arr, x, y, w, h, seed=int(x + y), body=SEA, edge=SHADE2, hi=BODY, shade=SHADE)

    # 구름나라 꽃길 (테두리 안쪽 둘레)
    for i in range(30):
        a = math.radians(i * 12)
        fx = int(540 + math.cos(a) * 356)
        fy = int(430 + math.sin(a) * 214)
        if floor[min(max(fy, 0), H - 1), min(max(fx, 0), W - 1)]:
            flower_cluster(arr, fx, fy, seed=i)

    # 나무
    for (tx, ty), nm in (((176, 340), 'tree_a'), ((906, 340), 'tree_b'),
                         ((168, 660), 'tree_c'), ((912, 660), 'tree_f'),
                         ((328, 316), 'tree_d'), ((766, 312), 'tree_e')):
        paste_sprite(arr, nm, tx, ty, shadow=30)
    small_tree(arr, 250, 380, 46, seed=3)
    small_tree(arr, 830, 376, 44, seed=4)

    for i in range(12):
        star4(arr, int(r.integers(150, 930)), int(r.integers(180, 690)))
    for _ in range(70):
        x = int(r.integers(ISLAND_FLOOR[0] + 10, ISLAND_FLOOR[2] - 10))
        y = int(r.integers(ISLAND_FLOOR[1] + 10, ISLAND_FLOOR[3] - 10))
        if floor[y, x]:
            arr[y, x] = HILITE if r.random() < 0.7 else STONE2

    # ── 🌈 무지개다리 ───────────────────────────────────────
    path_line(arr, [(540, 812), (540, 958)], width=52, seed=51, wiggle=0.0)
    paste_sprite(arr, 'rainbow', 540, 916)
    cloud_blob(arr, 424, 892, 52, 24, seed=61)
    cloud_blob(arr, 656, 892, 52, 24, seed=62)

    # ── 🪦 추모 비석 (현충원) ───────────────────────────────
    gx0, gy0, gx1, gy1 = GRAVE
    park = rrect_mask(GRAVE, 20)
    put(arr, park, STONE2)
    arr[park & (r.random((H, W)) < 0.16)] = STONE

    apron = rrect_mask((gx0, gy0, gx1, 1022), 20)
    center = rrect_mask((474, gy0, 606, gy1), 0)
    lower = rrect_mask((gx0, 1996, gx1, gy1), 20)
    for m, sd in ((apron, 72), (center, 73), (lower, 74)):
        pave(arr, m, seed=sd, bw=30, bh=17)
    # 좌우 세로 보도 (갈래길)
    for sx in ((84, 126), (954, 996)):
        side = rrect_mask((sx[0], 1024, sx[1], 1994), 0)
        pave(arr, side, seed=sx[0], bw=22, bh=16)

    # 잔디 블록 (좌·우) — 좌우로 넓혀 3열씩 넣어도 시원하게
    for box, sd in (((128, 1024, 474, 1996), 911), ((606, 1024, 952, 1996), 912)):
        lm = rrect_mask(box, 10)
        grass_fill(arr, lm, seed=sd, density=0.20)
        arr[outline_of(lm)] = GRASS_EDGE
        arr[outline_of(erode(lm, 1)) & ~erode(lm, 1)] = GRASS_EDGE
        # 블록 위 화단 띠
        bed = rrect_mask((box[0] + 8, box[1] + 6, box[2] - 8, box[1] + 26), 5)
        grass_fill(arr, bed, seed=sd + 5, density=0.16)
        scatter_flowers(arr, bed, 34, seed=sd + 7)
        # 블록 안쪽에 드문드문 클로버·꽃 패치
        for px_, py_, rr_ in ((120, 1220, 46), (250, 1400, 40), (170, 1620, 44),
                              (300, 1790, 38), (210, 1930, 34)):
            cx_ = box[0] + px_ * (box[2] - box[0]) / 346.0
            patch = ell_mask(cx_, py_, rr_, rr_ * 0.56) & lm
            scatter_flowers(arr, patch, 9, seed=int(cx_ + py_))

    # 통로를 따라가는 안쪽 화단 (가는 띠)
    for bx0, bx1 in ((450, 472), (608, 630)):
        bed = rrect_mask((bx0, 1032, bx1, 1988), 8)
        grass_fill(arr, bed, seed=bx0, density=0.16)
        arr[outline_of(bed)] = GRASS_EDGE
        scatter_flowers(arr, bed, 46, seed=bx0)

    # 가장자리 소나무 길 (좌·우 대칭)
    for lx in (105, 975):
        for i, y in enumerate((1082, 1246, 1410, 1574, 1738, 1902)):
            pine_tree(arr, lx, y, height=96, seed=lx + i * 7)

    # 다리 발치 꽃
    for fx, fy in ((352, 972), (410, 946), (670, 946), (728, 972)):
        flower_cluster(arr, fx, fy, seed=fx)

    # 석등 (중앙 통로 양옆 대칭 · 길 위에 서도록)
    for y in (1074, 1246, 1418, 1590, 1762, 1934):
        lantern(arr, 506, y)
        lantern(arr, 574, y)

    arr[outline_of(park)] = OUTLINE

    # ── 🌿 꽃잔디 쉼터 ──────────────────────────────────────
    mead = rrect_mask(MEADOW, 26)
    put(arr, mead, GRASS)
    grass_fill(arr, mead, seed=91, density=0.26)
    arr[outline_of(mead)] = OUTLINE
    arr[outline_of(erode(mead, 2)) & ~erode(mead, 2)] = GRASS_EDGE

    # 길: 비석 정원 → 휴식존 → 산책로
    path_line(arr, [(540, 2038), (540, 2250), (540, 2510)], width=58, seed=95, wiggle=0.02)
    loop = []
    for i in range(0, 361, 5):
        a = math.radians(i)
        rr_ = 288 + 10 * math.sin(a * 3 + 1)
        loop.append((600 + math.cos(a) * rr_, 2654 + math.sin(a) * (86 + 5 * math.cos(a * 2))))
    path_line(arr, loop + [loop[0]], width=40, seed=96, wiggle=0.04)
    path_line(arr, [(540, 2506), (546, 2568)], width=46, seed=97, wiggle=0.0)

    paste_sprite(arr, 'pond', 206, 2832)

    for (tx, ty), nm in (((152, 2210), 'tree_c'), ((930, 2198), 'tree_f'),
                         ((276, 2822), 'tree_d'), ((906, 2812), 'tree_e')):
        paste_sprite(arr, nm, tx, ty, shadow=30)
    small_tree(arr, 386, 2792, 50, seed=12)
    small_tree(arr, 762, 2784, 46, seed=13)
    small_tree(arr, 168, 2556, 44, seed=14)
    small_tree(arr, 940, 2530, 40, seed=15)

    ring_band = np.zeros((H, W), bool)
    for i in range(0, 360, 3):
        a = math.radians(i)
        rr_ = 288 + 10 * math.sin(a * 3 + 1)
        ring_band |= ell_mask(600 + math.cos(a) * rr_, 2654 + math.sin(a) * 86, 60, 36)
    scatter_flowers(arr, ring_band & mead, 120, seed=101)
    scatter_flowers(arr, mead & ~ring_band, 110, seed=102)
    # 산책존 안쪽 풀밭에 클로버·꽃 패치
    for cx, cy, n in ((600, 2654, 18), (420, 2620, 12), (780, 2686, 12), (300, 2720, 8), (880, 2600, 8)):
        patch = ell_mask(cx, cy, 96, 52) & mead
        scatter_flowers(arr, patch, n, seed=int(cx + cy))

    fence(arr, 132, 500, 2498, posts=6)
    fence(arr, 582, 948, 2498, posts=6)

    # ── 아래 구름 테두리 ────────────────────────────────────
    bm = np.zeros((H, W), bool)
    x = 24
    r2 = random.Random(303)
    while x < W + 40:
        rad = r2.uniform(16, 26)
        bm |= ell_mask(x, 2852 + r2.uniform(-4, 4), rad, rad * 0.9)
        x += rad * r2.uniform(1.12, 1.5)
    put(arr, bm, BODY)
    arr[outline_of(bm)] = OUTLINE
    arr[bm & (YY < 2844)] = HILITE
    arr[bm & (YY > 2858)] = SHADE

    for cx, cy, w, h in ((170, 208, 104, 34), (912, 170, 118, 38), (556, 236, 92, 30),
                         (300, 2872, 130, 30), (820, 2874, 150, 34), (46, 802, 92, 30),
                         (1034, 816, 86, 30), (500, 822, 70, 26), (968, 2024, 86, 28),
                         (100, 2048, 80, 26), (330, 880, 74, 26), (760, 878, 70, 24)):
        cloud_blob(arr, cx, cy, w, h, seed=int(cx * 3 + cy))

    if preview:
        for x in GRAVE_COLS:
            for y in GRAVE_ROWS:
                paste_sprite(arr, 'obj_grave_preview', x, y)
        for i, x in enumerate(SHELTER_COLS):
            for y in SHELTER_ROWS:
                paste_sprite(arr, 'obj_house_preview', x, y)
                paste_sprite(arr, 'obj_cushion_preview', x + 26, y)

    return Image.fromarray(arr)


def night_table():
    from collections import Counter, defaultdict
    kit = os.path.join(ROOT, 'map-assets', '_kit')
    day = Image.open(os.path.join(kit, '_orig_day.png')).convert('RGB')
    night = Image.open(os.path.join(kit, '_orig_night.png')).convert('RGB')
    d = np.array(day).reshape(-1, 3)
    n = np.array(night).reshape(-1, 3)
    m = defaultdict(Counter)
    for i in range(0, len(d), 2):
        m[tuple(d[i])][tuple(n[i])] += 1
    return {k: v.most_common(1)[0][0] for k, v in m.items()}


if __name__ == '__main__':
    kit = os.path.join(ROOT, 'map-assets', '_kit')
    os.makedirs(kit, exist_ok=True)
    day_p = os.path.join(ROOT, 'map-assets', 'bg_day.png')
    night_p = os.path.join(ROOT, 'map-assets', 'bg_night.png')
    if not os.path.exists(os.path.join(kit, '_orig_day.png')):
        Image.open(day_p).save(os.path.join(kit, '_orig_day.png'))
        Image.open(night_p).save(os.path.join(kit, '_orig_night.png'))

    im = build(preview=True)
    im.save(os.path.join(kit, 'preview_day.png'))
    print('day preview', im.size)

    final = build(preview=False)
    final.save(day_p)

    table = night_table()
    # 새로 쓴 색의 밤 변환 (원본 매핑에 없을 때)
    table.update({
        (176, 188, 140): (84, 63, 101),
        (198, 158, 112): (84, 56, 41),
        (253, 244, 224): (124, 78, 131),
        (34, 72, 36): (2, 22, 26),
        (138, 90, 68): (90, 60, 52),
        (255, 246, 232): (228, 224, 234),
    })
    a = np.array(final)
    out = a.copy()
    uniq = {tuple(c) for c in a.reshape(-1, 3)}
    keys = np.array(list(table.keys()))
    for u in uniq:
        if u in table:
            continue
        d = ((keys - np.array(u)) ** 2).sum(axis=1)
        table[u] = table[tuple(keys[int(np.argmin(d))])]
    for src, dst in table.items():
        m = (a[:, :, 0] == src[0]) & (a[:, :, 1] == src[1]) & (a[:, :, 2] == src[2])
        if m.any():
            out[m] = dst
    Image.fromarray(out).save(night_p)
    Image.fromarray(out).save(os.path.join(kit, 'preview_night.png'))
    print('final day/night written', final.size)
