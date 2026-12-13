#!/usr/bin/env python3
"""구름별 정원 배경 v5 — 4단 도트 맵을 '한 장의 그림'처럼 다시 그린다 (2026-12-13).

v4의 문제
  · grass_texture: 512px 타일에 세로획 26,000개 → 칼로 그은 세로 줄무늬 + 흰 점 노이즈
  · 64px 잔디깎기 줄무늬(비석존 잔디) → 세로 띠, 화강암 32px 흰 격자 → 욕실 타일
  · 장식 오브젝트를 key_bg(테두리 flood)로만 뽑아 잎 사이 크림색이 남음 → 밤에 네모 박스
  · 비석존/쉼터 사이 게이트가 회색 사각형 → 이음새가 칼로 자른 듯

v5 방식
  · 잔디 = 단색 바탕 + 아주 낮은 대비의 짧은 잔결(2px) + 드문 풀포기·꽃뭉치. 카모 얼룩 없음
  · 장식은 key_flat 으로 배경(크림)을 완전히 지우고 발밑에 부드러운 그림자를 깐다
  · 비석존 = 잔디 + 대리석 중앙로 + 화강암 진입광장 / 쉼터 = 잔디 + 흙 산책로 + 연못
  · 두 구역 사이 = 화강암 테라스 + 돌계단 3단 + 화단 + 회양목 울타리 (칼로 자른 이음새 제거)
  · 밤 = 곱하기 대신 달빛 리니어 변환(녹색 보존) + 램프 글로우

좌표계: 인게임과 같은 아트 픽셀 1080×2900 (월드 = ×1.25). 슬롯 60칸 좌표는 v4와 동일.
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

import map_kit as K

BASE = K.BASE
MAPW, MAPH = 1080, 2900
CREAM = (247, 239, 222)
PIX_DECO = 4.4                     # 원화(5.5px 아트) → 맵 1px 밀도에 가깝게 (≈1.25배)

Z = {
    'cloud':  (58, 100, 1022, 758),
    'bridge': (58, 752, 1022, 904),
    'grave':  (60, 900, 1020, 2040),
    'meadow': (60, 2080, 1020, 2840),
}
TERRACE = (60, 2040, 1020, 2094)   # 비석존↔쉼터 완충 테라스
STAIR = (434, 586)                 # 계단/울타리 통로 x (걷기 WALK_GATE 470~550 을 품는다)
STEP_H = 12

# ── 인게임 슬롯(빈자리) 좌표 — index.html 과 같은 값 (아트 px) ──
GRAVE_SLOT_X = [168, 305, 442, 638, 775, 912]
GRAVE_SLOT_Y = [1120, 1240, 1360, 1480, 1600, 1720, 1840, 1960]
SHELTER_SLOT_X = [200, 420, 660, 880]
SHELTER_SLOT_Y = [2180, 2300, 2420]
SLOT_PAD_X = 20
SLOT_UP = 62
SLOT_DOWN = 6

# 인게임에서 JS가 그리는 오브젝트 — 배경 장식이 겹치면 안 된다 (아트 px, 발밑 중앙 기준)
JS_OBJ = [
    ('booth',   196, 992, 64, 96),
    ('board',   902, 1002, 92, 96),
    ('archive', 800, 318, 152, 156),
    ('mailbox', 736, 668, 30, 42), ('mailbox', 806, 866, 30, 42),
    ('mailbox', 300, 1006, 30, 42), ('mailbox', 620, 2140, 30, 42),
    ('bench',   300, 2562, 46, 30), ('bench', 816, 2562, 46, 30), ('bench', 392, 566, 46, 30),
    ('lamp',    240, 600, 24, 40), ('lamp', 840, 600, 24, 40),
    ('lamp',    190, 2620, 24, 40), ('lamp', 890, 2620, 24, 40),
    ('lamp',    150, 2200, 24, 40), ('lamp', 930, 2200, 24, 40),
    ('sign',    700, 690, 76, 42), ('sign', 742, 1058, 76, 42), ('sign', 452, 2132, 76, 42),
]

DECOR = []          # 배치 기록(절대 아트 px): {'name','x0','y0','x1','y1'}
LANTERNS = []       # 밤 글로우 계산용 (절대 좌표, 불빛 중심)
CUR_OFF = [0, 0]    # 지금 그리는 레이어의 맵 원점 (place 기록용)

# ── 파스텔 팔레트 ────────────────────────────────────────────
G_BASE = (152, 195, 118)
G_DARK = (137, 181, 103)
G_MID = (145, 188, 110)
G_LITE = (168, 208, 133)
G_DEEP = (118, 158, 88)
DIRT = [(172, 140, 106), (186, 155, 118), (198, 168, 132), (208, 180, 146)]
STONE = [(185, 178, 166), (196, 189, 177), (203, 196, 184), (211, 204, 193)]
MARBLE = [(221, 214, 202), (229, 223, 211), (236, 230, 219), (242, 237, 227)]
WATER = [(76, 148, 190), (102, 176, 212), (138, 202, 230), (194, 230, 245)]
CLOUD = [(219, 212, 234), (238, 232, 244), (250, 246, 241), (255, 255, 255)]
SKY_TOP, SKY_BOT = (170, 210, 238), (196, 226, 245)
PINK = (246, 193, 201); APRICOT = (248, 213, 184); BUTTER = (250, 235, 194)
MINT = (203, 232, 210); POWDER = (194, 220, 240)
BLOOM = [(250, 226, 232), (252, 236, 196), (228, 216, 246), (246, 244, 238), (250, 214, 214), (252, 242, 210)]
HEDGE_D = (84, 124, 62); HEDGE = (102, 146, 74); HEDGE_L = (128, 174, 94)


# ── 노이즈 ───────────────────────────────────────────────────
def _smooth(t):
    return t * t * (3 - 2 * t)


def noise2(w, h, cell, seed):
    rnd = np.random.default_rng(seed)
    gw, gh = w // cell + 3, h // cell + 3
    g = rnd.random((gh, gw))
    xs = np.arange(w) / float(cell); ys = np.arange(h) / float(cell)
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int)
    fx = _smooth(xs - x0)[None, :]; fy = _smooth(ys - y0)[:, None]
    a = g[np.ix_(y0, x0)]; b = g[np.ix_(y0, x0 + 1)]
    c = g[np.ix_(y0 + 1, x0)]; d = g[np.ix_(y0 + 1, x0 + 1)]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def fbm(w, h, cell, seed, octaves=3, persistence=0.5):
    total = np.zeros((h, w)); amp = 1.0; norm = 0.0
    for i in range(octaves):
        total += amp * noise2(w, h, max(2, int(cell / (2 ** i))), seed + i * 131)
        norm += amp; amp *= persistence
    return total / norm


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0


def bayer_field(w, h):
    return np.tile(BAYER, (int(np.ceil(h / 4.0)), int(np.ceil(w / 4.0))))[:h, :w]


def to_img(arr):
    return Image.fromarray(arr, 'RGB')


def organic_mask(size, rect, radius, seed, wobble=0.34, cell=30):
    """둥근 사각형 테두리를 노이즈로 살짝 흔든 유기적 실루엣."""
    w, h = size
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle(rect, radius=radius, fill=255)
    blur = m.filter(ImageFilter.GaussianBlur(2.4))
    n = fbm(w, h, cell, seed, 2) - 0.5
    base = np.asarray(blur, dtype=np.float32) / 255.0
    out = (base + n * wobble > 0.5).astype(np.uint8) * 255
    return Image.fromarray(out, 'L')


def sofft(layer, mask, col, width, alpha=255):
    inner = mask.filter(ImageFilter.MinFilter(width * 2 + 1))
    ring = ImageChops.subtract(mask, inner)
    lay = Image.new('RGBA', mask.size, col + (255,))
    lay.putalpha(ring.point(lambda v: alpha if v else 0))
    return lay


# ── 잔디 ─────────────────────────────────────────────────────
def grass_arr(w, h, seed, lite=0.0, dens=20.0, flowers=0.0, avoid=None):
    """잔디 — 단색 + 아주 옅은 큰 얼룩 + 짧은 잔결. 세로 줄무늬·카모 얼룩 없음."""
    base = [G_BASE[i] + (G_LITE[i] - G_BASE[i]) * lite for i in range(3)]
    big = fbm(w, h, 54, seed, 2) - 0.5
    arr = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        arr[:, :, i] = base[i] + big * 5.0
    im = to_img(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed + 1)
    n = int(w * h / dens)
    for _ in range(n):
        x = int(r.integers(1, w - 3)); y = int(r.integers(1, h - 2))
        if avoid is not None and avoid.getpixel((x, y)) > 40:
            continue
        c = G_DARK if r.random() < 0.70 else G_LITE
        k = r.random()
        if k < 0.52:
            d.point((x, y), fill=c); d.point((x + 1, y), fill=c)
        elif k < 0.82:
            d.point((x, y), fill=c); d.point((x + 1, y - 1), fill=c)
        else:
            d.point((x, y), fill=c); d.point((x, y - 1), fill=c); d.point((x + 1, y - 1), fill=c)
    for _ in range(int(w * h / 300)):                      # 풀포기
        cx = int(r.integers(3, w - 6)); cy = int(r.integers(3, h - 4))
        if avoid is not None and avoid.getpixel((cx, cy)) > 40:
            continue
        for _k in range(int(r.integers(3, 6))):
            x = cx + int(r.integers(0, 6)); y = cy + int(r.integers(0, 5))
            d.point((x, y), fill=G_MID)
            d.point((x, y - 1), fill=G_MID)
    if flowers:
        im = stamp_flowers(im, seed + 9, int(flowers), avoid=avoid)
    return im


def flower_at(d, x, y, col, big=False):
    """5px 들꽃 — 꽃잎 4~8장 + 금빛 수술 + 줄기."""
    d.point((x, y + 2), fill=(104, 146, 84))
    if big:
        d.point((x - 2, y), fill=col); d.point((x + 2, y), fill=col)
        d.point((x, y - 2), fill=col); d.point((x, y + 2), fill=col)
        d.point((x - 1, y - 1), fill=col); d.point((x + 1, y - 1), fill=col)
        d.point((x - 1, y + 1), fill=col); d.point((x + 1, y + 1), fill=col)
    else:
        d.point((x - 1, y), fill=col); d.point((x + 1, y), fill=col)
        d.point((x, y - 1), fill=col); d.point((x, y + 1), fill=col)
    d.point((x, y), fill=(246, 206, 120))
    if big:
        d.point((x - 1, y + 2), fill=(120, 164, 94)); d.point((x + 1, y + 2), fill=(120, 164, 94))


def stamp_flowers(im, seed, count, avoid=None, pal=None):
    """들꽃 뭉치 — 3~6송이씩 모아서 (한 점씩 흩뿌린 흰 노이즈 금지)."""
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    w, h = im.size
    pal = pal or BLOOM
    placed = 0; guard = 0
    while placed < count and guard < count * 60:
        guard += 1
        cx = rnd.randrange(14, w - 14); cy = rnd.randrange(14, h - 14)
        if avoid is not None and avoid.getpixel((cx, cy)) > 40:
            continue
        col = rnd.choice(pal)
        for _ in range(rnd.randrange(3, 7)):
            x = cx + rnd.randrange(-9, 9); y = cy + rnd.randrange(-7, 7)
            if x < 4 or y < 4 or x > w - 5 or y > h - 5:
                continue
            if avoid is not None and avoid.getpixel((x, y)) > 40:
                continue
            flower_at(d, x, y, col, big=True)
        placed += 1
    return im


# ── 돌바닥 ───────────────────────────────────────────────────
def paving(w, h, seed, pal=STONE, row=(20, 26), block=(46, 78), speckle=280, moss=0):
    """큰 판석 — 줄눈 1px, 하이라이트 최소, 폭·높이를 흔들어 격자 느낌 제거."""
    rnd = random.Random(seed)
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = pal[0]
    im = to_img(arr)
    d = ImageDraw.Draw(im)
    y = 0
    while y < h:
        bh = rnd.randrange(row[0], row[1] + 1)
        x = -rnd.randrange(0, block[1])
        while x < w:
            bw = rnd.randrange(block[0], block[1] + 1)
            ci = rnd.choices([1, 2, 3], [3, 9, 3])[0]
            d.rectangle((x + 1, y + 1, x + bw - 2, y + bh - 2), fill=pal[ci])
            x += bw
        y += bh
    # 큰 얼룩 — 판석 위 아주 옅은 마모 자국 (벽이 아니라 바닥으로 읽히게)
    t = fbm(w, h, 26, seed + 3, 2) - 0.5
    px_a = np.asarray(im).astype(np.int16) + (t * 6)[:, :, None]
    im = Image.fromarray(np.clip(px_a, 0, 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im)
    if speckle:
        for _ in range(int(w * h / speckle)):
            d.point((rnd.randrange(w), rnd.randrange(h)), fill=rnd.choice([pal[1], pal[3]]))
    if moss:
        for _ in range(int(w * h / 700)):
            px = rnd.randrange(w); py = rnd.randrange(h)
            if im.getpixel((px, py)) == pal[0]:
                d.point((px, py), fill=(150, 188, 116))
    return im


def marble_road(w, h, seed):
    return paving(w, h, seed, pal=MARBLE, row=(24, 30), block=(62, 94), speckle=1100)


def dirt_road(w, h, seed):
    rnd = random.Random(seed)
    arr = np.zeros((h, w, 3), np.float32)
    t = fbm(w, h, 30, seed, 3)
    for i in range(3):
        arr[:, :, i] = DIRT[2][i] + (t - 0.5) * 26
    im = to_img(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for _ in range(int(w * h / 120)):          # 자갈·모래
        x = rnd.randrange(w); y = rnd.randrange(h)
        d.point((x, y), fill=rnd.choice([(210, 202, 188), (194, 184, 168), (230, 224, 210)]))
    for _ in range(int(w * h / 260)):          # 잔결
        x = rnd.randrange(w - 3); y = rnd.randrange(h)
        d.point((x, y), fill=DIRT[1]); d.point((x + 1, y), fill=DIRT[1])
    for _ in range(int(w * h / 900)):          # 마른 풀
        x = rnd.randrange(w); y = rnd.randrange(h)
        d.point((x, y), fill=(176, 190, 130))
    return im


def water_img(w, h, seed):
    arr = np.zeros((h, w, 3), np.float32)
    t = fbm(w, h, 34, seed, 3)
    for i in range(3):
        arr[:, :, i] = WATER[2][i] + (t - 0.5) * 34
    im = to_img(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed + 9)
    for _ in range(int(w * h / 300)):
        x = rnd.randrange(w - 8); y = rnd.randrange(h)
        d.line([(x, y), (x + rnd.choice([3, 5, 7]), y)], fill=(206, 236, 248))
    return im



def blend_shape(layer, kind, box, col, alpha, **kw):
    """RGBA 레이어에 반투명 도형을 '진짜로' 블렌딩한다.
    (Pillow 는 RGBA 이미지에 alpha 잉크를 주면 블렌딩하지 않고 그대로 덮어써서
     나중에 합성할 때 창백한 얼룩이 된다 — 2026-12-13 발견)"""
    tmp = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    if kind == 'ellipse':
        td.ellipse(box, fill=col + (alpha,))
    else:
        td.rectangle(box, fill=col + (alpha,))
    layer.alpha_composite(tmp)


# ── 장식 ─────────────────────────────────────────────────────
def load_props():
    objs = {}
    defs = dict(K.OBJ_DEF)
    defs['bush'] = ('tiles-meadow.png', (950, 268, 1055, 366))
    defs['bush2'] = ('tiles-meadow.png', (1075, 262, 1210, 366))
    defs['stump'] = ('tiles-meadow.png', (735, 280, 835, 375))
    defs['sapling'] = ('tiles-meadow.png', (845, 275, 935, 375))
    defs['flowerbed'] = ('tiles-meadow.png', (640, 1058, 852, 1180))
    for k, (f, box) in defs.items():
        src = Image.open(os.path.join(K.SRC, f))
        im = K.snap(src, box, pix=PIX_DECO, colors=64)
        im = K.trim(K.key_flat(im, tol=24))
        if im.width > 2 and im.height > 2:
            objs[k] = im
    return objs


def drop_shadow(layer, cx, by, w, alpha=54):
    rx = max(4, int(w * 0.40)); ry = max(2, int(rx * 0.30))
    blend_shape(layer, 'ellipse', (cx - rx, by - ry, cx + rx, by + ry), (58, 84, 48), alpha)


def place(layer, objs, key, cx, by, sc=1.0, flip=False, name=None, shadow=True):
    if key not in objs:
        return None
    im = objs[key]
    if sc != 1.0:
        im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    x = int(cx - im.width // 2); y = int(by - im.height)
    if shadow:
        drop_shadow(layer, int(cx), int(by), im.width)
    layer.alpha_composite(im, (x, y))
    DECOR.append({'name': name or key, 'x0': x + CUR_OFF[0], 'y0': y + CUR_OFF[1],
                  'x1': x + im.width + CUR_OFF[0], 'y1': y + im.height + CUR_OFF[1]})
    return (x, y, x + im.width, y + im.height)



def edge_grass(lay, x0, x1, y, seed, n=None, dark=False):
    """돌바닥 가장자리에 잔디가 기어오른 자국 — 칼로 자른 경계를 지운다."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(lay)
    n = n or max(8, int((x1 - x0) / 3.4))
    for _ in range(n):
        x = rnd.randrange(int(x0), int(x1))
        dy = rnd.choice([-2, -2, -1, -1, 0, 0, 1])
        c = rnd.choice([G_MID, G_DARK, G_LITE])
        d.point((x, y + dy), fill=c)
        d.point((x + 1, y + dy - rnd.choice([0, 1])), fill=c)
        if rnd.random() < 0.35:
            d.point((x - 1, y + dy - 1), fill=c)


def curb(layer, x0, x1, y, top=True, col_hi=(238, 232, 222), col_lo=(150, 142, 132)):
    d = ImageDraw.Draw(layer, 'RGBA')
    if top:
        d.line([(x0, y - 2), (x1, y - 2)], fill=col_hi + (255,))
        d.line([(x0, y - 1), (x1, y - 1)], fill=col_lo + (255,))
    else:
        d.line([(x0, y), (x1, y)], fill=col_hi + (255,))
        d.line([(x0, y + 1), (x1, y + 1)], fill=col_lo + (255,))


# ── 구름나라 ─────────────────────────────────────────────────
def build_cloud(objs):
    x0, y0, x1, y1 = Z['cloud']
    w, h = x1 - x0, y1 - y0
    size = (w, h)
    CUR_OFF[0], CUR_OFF[1] = x0, y0
    mask = organic_mask(size, (0, 0, w - 1, h - 1), 76, 4001, wobble=0.55, cell=44)
    md = ImageDraw.Draw(mask)
    for i in range(44):
        px = 18 + i * (w - 36) / 43.0
        r = 18 + (i % 4) * 6
        md.ellipse((px - r, -r * 0.5, px + r, r * 0.95), fill=255)
        md.ellipse((px - r, h - r * 0.95, px + r, h + r * 0.4), fill=255)

    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    sky = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / float(h)
        sky[y, :, :] = [int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3)]
    lay.paste(to_img(sky), (0, 0))

    # 구름 바닥 — 메타볼 실루엣(틈 없음) + 뭉게별 그늘/하이라이트(결 살리기)
    rnd = random.Random(515)
    puffs = []
    for row_y in range(int(h * 0.30), h + 20, 26):
        for cx in range(-30, w + 40, 40):
            puffs.append((cx + rnd.randint(-12, 12), row_y + rnd.randint(-8, 8), rnd.randint(24, 34)))
    mm = Image.new('L', size, 0)
    mdd = ImageDraw.Draw(mm)
    for (cx, cy, r) in puffs:
        mdd.ellipse((cx - r, cy - r * 0.66, cx + r, cy + r * 0.84), fill=255)
    mdd.rectangle((0, int(h * 0.62), w, h), fill=255)
    mm = mm.filter(ImageFilter.GaussianBlur(6))
    mm = mm.point(lambda v: 255 if v > 112 else 0).filter(ImageFilter.GaussianBlur(0.7))
    mm = mm.point(lambda v: 255 if v > 90 else 0)
    body = np.zeros((h, w, 3), np.float32)
    for y in range(h):
        t = min(1.0, max(0.0, (y / float(h) - 0.24) / 0.76))
        for i in range(3):
            body[y, :, i] = CLOUD[3][i] + (CLOUD[1][i] - CLOUD[3][i]) * (t ** 0.7)
    cloud_img = to_img(np.clip(body, 0, 255).astype(np.uint8)).convert('RGBA')
    cloud_img.putalpha(mm)
    shade = Image.new('L', size, 0)
    shd = ImageDraw.Draw(shade)
    for (cx, cy, r) in puffs:
        shd.ellipse((cx - r * 0.92, cy + r * 0.30, cx + r * 0.92, cy + r * 0.9), fill=110)
    shade = ImageChops.multiply(shade.filter(ImageFilter.GaussianBlur(2.4)), mm)
    cloud_img.paste(Image.new('RGBA', size, CLOUD[0] + (255,)), (0, 0), shade)
    light = Image.new('L', size, 0)
    lgd = ImageDraw.Draw(light)
    for (cx, cy, r) in puffs:
        lgd.ellipse((cx - r * 0.72, cy - r * 0.62, cx + r * 0.72, cy - r * 0.02), fill=140)
    light = ImageChops.multiply(light.filter(ImageFilter.GaussianBlur(2.2)), mm)
    cloud_img.paste(Image.new('RGBA', size, CLOUD[3] + (255,)), (0, 0), light)
    dep = Image.new('L', size, 0)
    dd2 = ImageDraw.Draw(dep)
    for i in range(26):
        dd2.line([(0, h - i), (w, h - i)], fill=int(80 * (1 - i / 26.0)))
    cloud_img.paste(Image.new('RGBA', size, CLOUD[0] + (255,)), (0, 0), dep.filter(ImageFilter.GaussianBlur(7)))
    lay.alpha_composite(cloud_img)

    # 별가루 — 손으로 몇 개만
    dd = ImageDraw.Draw(lay, 'RGBA')
    for (sx, sy, s) in [(212, 236, 2), (330, 196, 1), (470, 272, 2), (700, 304, 1), (832, 254, 2),
                        (150, 384, 1), (600, 214, 2), (900, 424, 1), (380, 562, 2), (740, 604, 1)]:
        dd.line([(sx - s, sy), (sx + s, sy)], fill=(255, 253, 236, 200))
        dd.line([(sx, sy - s), (sx, sy + s)], fill=(255, 253, 236, 200))

    lay.putalpha(ImageChops.multiply(lay.split()[3], mask))
    # 위쪽 26px 은 하늘로 서서히 사라지게 — 앱 하늘과 경계선이 보이지 않게
    fade = Image.new('L', size, 255)
    fd = ImageDraw.Draw(fade)
    for i in range(26):
        fd.line([(0, i), (w, i)], fill=int(255 * (i / 26.0) ** 0.8))
    lay.putalpha(ImageChops.multiply(lay.split()[3], fade))
    lay.alpha_composite(_rim(mask, (255, 253, 246), 3, 200))
    lay.alpha_composite(_rim(mask, (224, 216, 240), 1, 160))
    for (cx, cy, sc, key) in [(130, 700, 0.95, 'puff2'), (890, 706, 0.85, 'puff')]:
        place(lay, objs, key, cx, cy, sc, False, '구름')
    return lay, mask


def _rim(mask, col, width, alpha=255):
    inner = mask.filter(ImageFilter.MinFilter(width * 2 + 1))
    ring = ImageChops.subtract(mask, inner)
    lay = Image.new('RGBA', mask.size, col + (255,))
    lay.putalpha(ring.point(lambda v: alpha if v else 0))
    return lay


# ── 무지개다리 ───────────────────────────────────────────────
def build_bridge():
    x0, y0, x1, y1 = Z['bridge']
    w, h = x1 - x0, y1 - y0
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, 'RGBA')
    bands = [PINK, APRICOT, BUTTER, MINT, POWDER]
    bh = h / float(len(bands))
    for i, col in enumerate(bands):
        top = i * bh
        pts_top = [(x, top + math.sin(x / 52.0 + i * 0.9) * 4.0) for x in range(0, w + 2, 3)]
        pts_bot = [(x, top + bh + math.sin(x / 52.0 + (i + 1) * 0.9) * 4.0) for x in range(0, w + 2, 3)]
        d.polygon(pts_top + pts_bot[::-1], fill=col + (255,))
    arr = np.asarray(lay.convert('RGB')).astype(np.int16)
    n = (bayer_field(w, h) - 0.5) * 16
    lay = Image.fromarray(np.clip(arr + n[:, :, None], 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    fade = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for y in range(0, 15):
        fd.line([(0, y), (w, y)], fill=(255, 253, 246, int(255 * (1 - y / 15.0) ** 1.5)))
        fd.line([(0, h - 1 - y), (w, h - 1 - y)], fill=(240, 236, 228, int(225 * (1 - y / 15.0) ** 1.5)))
    lay.alpha_composite(fade.filter(ImageFilter.GaussianBlur(0.5)))
    # 왼쪽·오른쪽 끝을 구름 배경으로 부드럽게 페이드 — 칼로 자른 듯한 직각 경계 제거
    alpha_mask = lay.split()[3].copy()
    am_px = alpha_mask.load()
    for x in range(0, 36):
        t = x / 36.0
        a = int(255 * (t ** 1.6))
        for y in range(h):
            am_px[x, y] = min(am_px[x, y], a)
            am_px[w - 1 - x, y] = min(am_px[w - 1 - x, y], a)
    lay.putalpha(alpha_mask)
    # 위·아래·좌우 끝에 구름 뭉치 — 하늘/화강암과 칼로 자른 경계를 없앤다
    prnd = random.Random(4711)
    for edge_y, dirn in ((2, -1), (h - 2, 1)):
        x = -14
        while x < w + 14:
            r = prnd.randint(7, 15)
            cy = edge_y + prnd.randint(-3, 3)
            blend_shape(lay, 'ellipse', (x - r, cy + r * 0.15, x + r, cy + r * 0.75), (176, 168, 196), 70)
            ImageDraw.Draw(lay).ellipse((x - r, cy - r * 0.62, x + r, cy + r * 0.46), fill=CLOUD[2] + (235,))
            ImageDraw.Draw(lay).ellipse((x - r * 0.72, cy - r * 0.6, x + r * 0.72, cy - r * 0.02),
                                        fill=CLOUD[3] + (255,))
            x += prnd.randint(11, 20)
    for edge_x in (6, w - 6):
        y = 10
        while y < h - 8:
            r = prnd.randint(10, 17)
            cx = edge_x + prnd.randint(-4, 4)
            ImageDraw.Draw(lay).ellipse((cx - r, y - r, cx + r, y + r), fill=CLOUD[2] + (235,))
            ImageDraw.Draw(lay).ellipse((cx - r * 0.75, y - r * 0.85, cx + r * 0.75, y + r * 0.55), fill=CLOUD[3] + (255,))
            y += prnd.randint(12, 20)
    dd = ImageDraw.Draw(lay, 'RGBA')
    for (sx, sy, s) in [(120, 40, 2), (300, 96, 1), (470, 34, 2), (560, 108, 1),
                        (680, 48, 2), (840, 92, 1), (250, 116, 1), (760, 118, 1)]:
        dd.line([(sx - s, sy), (sx + s, sy)], fill=(255, 255, 250, 190))
        dd.line([(sx, sy - s), (sx, sy + s)], fill=(255, 255, 250, 190))
    return lay


# ── 추모 비석 ────────────────────────────────────────────────
def build_grave(objs):
    x0, y0, x1, y1 = Z['grave']
    w, h = x1 - x0, y1 - y0
    size = (w, h)
    CUR_OFF[0], CUR_OFF[1] = x0, y0
    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    lay.paste(grass_arr(w, h, 9001, flowers=26).convert('RGBA'), (0, 0))

    pw = 136
    px = (w - pw) // 2
    apron_h = 106
    walk_y = h - 66                                  # 아래 가로 산책로 (1974~2040)

    # 1) 진입 광장
    ap = paving(w, apron_h + 4, 9131, pal=STONE, row=(34, 42), block=(104, 150), speckle=300, moss=1)
    apm = Image.new('L', size, 0)
    ImageDraw.Draw(apm).rectangle((0, 0, w, apron_h), fill=255)
    ap_rgba = Image.new('RGBA', size, (0, 0, 0, 0))
    ap_rgba.paste(ap.convert('RGBA'), (0, 0))
    ap_rgba.putalpha(ImageChops.multiply(ap_rgba.split()[3], apm.filter(ImageFilter.GaussianBlur(0.7))))
    lay.alpha_composite(ap_rgba)
    blend_shape(lay, 'rect', (0, apron_h, w, apron_h + 3), (72, 96, 54), 60)
    edge_grass(lay, 0, w, apron_h, 9141, n=260)

    # 2) 아래 가로 산책로
    wk = paving(w, h - walk_y, 9133, pal=STONE, row=(34, 42), block=(104, 150), speckle=300, moss=1)
    wkm = Image.new('L', size, 0)
    ImageDraw.Draw(wkm).rectangle((0, walk_y, w, h), fill=255)
    wk_rgba = Image.new('RGBA', size, (0, 0, 0, 0))
    wk_rgba.paste(wk.convert('RGBA'), (0, walk_y))
    wk_rgba.putalpha(ImageChops.multiply(wk_rgba.split()[3], wkm.filter(ImageFilter.GaussianBlur(0.7))))
    lay.alpha_composite(wk_rgba)
    blend_shape(lay, 'rect', (0, walk_y - 3, w, walk_y), (72, 96, 54), 54)
    edge_grass(lay, 0, w, walk_y, 9143, n=260)

    # 3) 대리석 중앙로
    road = marble_road(pw, h, 9177)
    lay.alpha_composite(road.convert('RGBA'), (px, 0))
    d = ImageDraw.Draw(lay, 'RGBA')
    d.line([(px - 1, 0), (px - 1, h)], fill=(176, 168, 156, 255))
    d.line([(px + pw, 0), (px + pw, h)], fill=(176, 168, 156, 255))
    d.line([(px + 1, 0), (px + 1, h)], fill=(240, 234, 224, 255))
    blend_shape(lay, 'rect', (px - 2, 0, px - 2, h), (58, 84, 48), 70)

    # 4) 광장 앞 꽃뭉치 — 길 양옆 잔디에 자연스럽게
    rndb = random.Random(9200)
    for side in (-1, 1):
        for k in range(3):
            cx = px + (side * (pw // 2 + 34 + k * 38)) + rndb.randint(-6, 6)
            cy = apron_h + rndb.randint(12, 58)
            for _ in range(9):
                flower_at(d, cx + rndb.randint(-15, 15), cy + rndb.randint(-9, 9),
                          rndb.choice(BLOOM), big=True)

    # 5) 석등 — 슬롯 열 사이 넓은 통로(로컬 176 · 666)에만
    for gy in (260, 500, 740, 980):
        place(lay, objs, 'lantern', 176, gy, 0.9, False, '석등')
        place(lay, objs, 'lantern', 666, gy, 0.9, True, '석등')
        LANTERNS.append((x0 + 176, y0 + gy - 34))
        LANTERNS.append((x0 + 666, y0 + gy - 34))

    # 6) 소나무 — 양옆 가장자리 (슬롯 패드 밖 · 게시판 자리는 비켜서)
    for i, gy in enumerate(range(176, h - 130, 158)):
        place(lay, objs, 'pine' if i % 2 == 0 else 'pine2', 24, gy, 0.9, False, '소나무')
        if gy > 260:
            place(lay, objs, 'pine2' if i % 2 == 0 else 'pine', w - 24, gy + 74, 0.94, True, '소나무')
    # 7) 덤불 — 가장자리만 배치 (비석 위 얼룩처럼 보이던 수국 화분 제거)
    for (cx, by, key, sc, fl) in [(34, 640, 'bush', 1.0, False), (w - 34, 700, 'bush2', 1.0, True),
                                  (34, 1210, 'bush2', 0.95, True), (w - 34, 1268, 'bush', 0.95, False),
                                  (36, walk_y - 26, 'bush', 1.0, False),
                                  (w - 36, walk_y - 26, 'bush2', 1.0, True)]:
        place(lay, objs, key, cx, by, sc, fl, '화분·덤불')
    # 8) 중앙로 옆 들꽃 — 길을 따라 드문드문
    rnd = random.Random(9300)
    for gy in range(200, walk_y - 40, 96):
        for side in (-1, 1):
            cx = px + (-7 if side < 0 else pw + 7) + rnd.randrange(-5, 5)
            for _ in range(3):
                flower_at(d, cx + rnd.randrange(-7, 7), gy + rnd.randrange(-16, 16),
                          rnd.choice(BLOOM), big=True)

    mask = organic_mask(size, (0, 0, w - 1, h - 1), 24, 9401, wobble=0.42, cell=34)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, h - 3, w, h), fill=255)      # 테라스와 맞물리는 아래 모서리는 일자로
    md.rectangle((0, h - 36, 36, h), fill=255)
    md.rectangle((w - 36, h - 36, w, h), fill=255)
    lay.putalpha(ImageChops.multiply(lay.split()[3], mask))
    lay.alpha_composite(_rim(mask, (255, 253, 246), 2, 170))
    lay.alpha_composite(_rim(mask, (206, 197, 182), 1, 120))
    return lay, mask


# ── 테라스 (비석존 → 쉼터) ───────────────────────────────────
def flower_bed(lay, x0, x1, y0, hgt, seed):
    """돌 테 화단 — 흙 위를 잎과 꽃이 덮게 (갈색 막대처럼 보이지 않게)."""
    d = ImageDraw.Draw(lay, 'RGBA')
    rnd = random.Random(seed)
    d.rounded_rectangle((x0, y0, x1, y0 + hgt), radius=3, fill=(158, 124, 90, 255))
    # 잎 바탕 — 아래쪽 3분의 2를 덮는 잎덩이
    bx = x0 + 2
    while bx < x1 - 2:
        r = rnd.randint(3, 5)
        gy = y0 + hgt - 6 + rnd.randint(-2, 1)
        d.ellipse((bx - r, gy - r, bx + r, gy + r), fill=(112, 158, 88, 255))
        d.ellipse((bx - r + 1, gy - r, bx + r - 1, gy - 1), fill=(134, 180, 102, 255))
        bx += rnd.randint(6, 9)
    for _ in range(int((x1 - x0) / 2.2)):
        d.point((rnd.randrange(x0 + 3, x1 - 2), rnd.randrange(y0 + 2, y0 + 3)),
                fill=rnd.choice([(176, 142, 106), (140, 108, 78)]))
    d.line([(x0 - 1, y0 - 1), (x1 + 1, y0 - 1)], fill=(228, 222, 212, 255))
    d.line([(x0 - 1, y0), (x1 + 1, y0)], fill=(196, 188, 176, 255))
    # 꽃 — 촘촘히, 두세 색
    col = rnd.choice(BLOOM)
    fx = x0 + 5
    while fx < x1 - 5:
        flower_at(d, fx + rnd.randint(-2, 2), y0 + rnd.randint(3, hgt - 5),
                  col if rnd.random() < 0.65 else rnd.choice(BLOOM), big=True)
        fx += rnd.randint(7, 11)


def hedge_row(lay, w, cy, gap, seed=9560):
    """회양목 울타리 — 겹친 원으로 만든 뭉게 윗면·아랫면 (계단 통로는 비운다)."""
    d = ImageDraw.Draw(lay, 'RGBA')
    rnd = random.Random(seed)
    # 그림자
    x = -8
    while x < w + 8:
        if not (gap[0] - 8 < x < gap[1] + 8):
            blend_shape(lay, 'ellipse', (x - 9, cy + 5, x + 9, cy + 12), (58, 84, 48), 92)
        x += 9
    # 밑동
    d.rectangle((0, cy - 2, gap[0], cy + 9), fill=HEDGE_D + (255,))
    d.rectangle((gap[1], cy - 2, w, cy + 9), fill=HEDGE_D + (255,))
    # 뭉게 (아랫단 → 윗단)
    x = -8
    while x < w + 8:
        if not (gap[0] - 8 < x < gap[1] + 8):
            r = rnd.randint(8, 10)
            d.ellipse((x - r, cy - r * 0.95, x + r, cy + r * 0.95), fill=HEDGE + (255,))
        x += rnd.randint(9, 11)
    x = -6
    while x < w + 6:
        if not (gap[0] - 6 < x < gap[1] + 6):
            r = rnd.randint(5, 7)
            d.ellipse((x - r, cy - r * 1.15, x + r, cy + r * 0.2), fill=HEDGE_L + (255,))
        x += rnd.randint(8, 10)
    # 잎 결
    for _ in range(int(w / 3)):
        x = rnd.randrange(0, w)
        if gap[0] - 8 < x < gap[1] + 8:
            continue
        d.point((x, rnd.randrange(cy - 6, cy + 8)), fill=rnd.choice([HEDGE_L, HEDGE_D]))
    # 통로 양옆 단면
    for gx, sgn in ((gap[0] - 2, -1), (gap[1] + 2, 1)):
        d.rectangle((gx, cy - 2, gx + 3 * sgn, cy + 9), fill=HEDGE_D + (255,)) if sgn > 0 else \
            d.rectangle((gx - 3, cy - 2, gx, cy + 9), fill=HEDGE_D + (255,))


def build_terrace(objs):
    tx0, ty0, tx1, ty1 = TERRACE
    w, h = tx1 - tx0, ty1 - ty0          # 960 x 54
    size = (w, h)
    CUR_OFF[0], CUR_OFF[1] = tx0, ty0
    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    lay.paste(grass_arr(w, h, 9501).convert('RGBA'), (0, 0))
    d = ImageDraw.Draw(lay, 'RGBA')

    sx0, sx1 = STAIR[0] - tx0, STAIR[1] - tx0       # 로컬 374..526

    # 1) 계단 양옆 — 자연스러운 꽃밭 뭉치 + 관목 (긴 갈색 화단 막대 대신)
    rnd0 = random.Random(9541)
    for side in range(2):
        x_from, x_to = (14, sx0 - 30) if side == 0 else (sx1 + 30, w - 14)
        for k in range(2):
            cx = x_from + (x_to - x_from) * (k + 1) / 3.0
            cx += rnd0.randint(-14, 14)
            blend_shape(lay, 'ellipse', (cx - 26, 22, cx + 26, 28), (58, 84, 48), 40)   # 바닥 그늘 먼저
            for _ in range(7):
                fx = int(cx + rnd0.randint(-11, 11)); fy = rnd0.randint(4, 24)
                flower_at(d, fx, fy, rnd0.choice(BLOOM), big=True)
        bx = (x_from + 16) if side == 0 else (x_to - 16)
        place(lay, objs, 'bush', bx, 22, 1.0, side == 1, '화단 덤불')
        px2 = (x_to - 10) if side == 0 else (x_from + 10)
        place(lay, objs, 'rock2', px2, 26, 0.9, False, '화단 돌')

    # 2) 돌계단 3단 — 비석존 산책로(2040)에서 쉼터로 내려간다
    y = -2
    for i in range(3):
        inset = i * 5
        x0 = sx0 + inset; x1 = sx1 - inset
        d.rectangle((x0 - 9, y - 1, x1 + 9, y + STEP_H - 1), fill=(166, 158, 146, 255))   # 옆 벽
        d.rectangle((x0 - 8, y - 1, x0 - 2, y + STEP_H - 1), fill=(204, 196, 184, 255))
        d.rectangle((x1 + 2, y - 1, x1 + 8, y + STEP_H - 1), fill=(204, 196, 184, 255))
        d.rectangle((x0, y, x1, y + STEP_H - 3), fill=(236, 229, 217, 255))               # 디딤판
        d.line([(x0, y), (x1, y)], fill=(250, 245, 236, 255))
        d.line([(x0, y + 1), (x1, y + 1)], fill=(244, 238, 228, 255))
        d.rectangle((x0, y + STEP_H - 2, x1, y + STEP_H - 1), fill=(158, 150, 138, 255))  # 챌면 그늘
        for k in range(x0 + 16, x1 - 10, 30):                                             # 판 이음
            d.line([(k, y + 4), (k, y + STEP_H - 4)], fill=(222, 215, 203, 255))
        y += STEP_H
    # 계단 아래 그늘 (흙길 위로)
    blend_shape(lay, 'rect', (sx0 + 6, y - 1, sx1 - 6, y + 1), (86, 74, 60), 90)
    # 계단 양옆 낮은 돌턱
    d.rectangle((sx0 - 9, 0, sx0 - 3, y + 1), fill=(196, 188, 176, 255))
    d.rectangle((sx1 + 3, 0, sx1 + 9, y + 1), fill=(196, 188, 176, 255))
    d.line([(sx0 - 9, 0), (sx0 - 3, 0)], fill=(226, 220, 210, 255))
    d.line([(sx1 + 3, 0), (sx1 + 9, 0)], fill=(226, 220, 210, 255))

    # 2b) 계단 아래 흙 — 쉼터 흙길과 같은 폭·중심(510)으로 이어진다
    ph = Image.new('L', size, 0)
    phd = ImageDraw.Draw(ph)
    phd.rectangle((465, y - 2, 555, h), fill=255)
    ph = ph.filter(ImageFilter.GaussianBlur(1.8))
    pn = fbm(w, h, 6, 9581, 2) - 0.5
    pb = np.asarray(ph, np.float32) / 255.0 + pn * 0.42
    ph = Image.fromarray((pb > 0.5).astype(np.uint8) * 255, 'L')
    pr = dirt_road(w, h, 9582).convert('RGBA')
    pr.putalpha(ImageChops.multiply(pr.split()[3], ph))
    lay.alpha_composite(pr)
    lay.alpha_composite(_rim(ph, (150, 184, 118), 1, 120))

    # 3) 회양목 울타리 — 쉼터 위 모서리를 덮는다 (통로는 비움)
    hedge_row(lay, w, h - 12, (sx0 - 12, sx1 + 12))

    # 4) 화단 앞 잔디에 풀포기·꽃 한 줌
    rnd = random.Random(9570)
    for _ in range(40):
        gx = rnd.randrange(6, w - 6)
        if sx0 - 30 < gx < sx1 + 30:
            continue
        gy = rnd.randrange(30, max(31, h - 24))
        flower_at(d, gx, gy, rnd.choice(BLOOM), big=rnd.random() < 0.4)

    mask = Image.new('L', size, 255)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, 0, w, 36), fill=255)
    md.rectangle((0, h - 3, w, h), fill=255)
    nm = fbm(w, h, 9, 9571, 2) - 0.5
    soft = (np.asarray(mask, np.float32) / 255.0 + nm * 0.10)
    mask = Image.fromarray((soft > 0.5).astype(np.uint8) * 255, 'L')
    lay.putalpha(ImageChops.multiply(lay.split()[3], mask))
    return lay, mask


# ── 꽃잔디 쉼터 ──────────────────────────────────────────────
def build_meadow(objs):
    x0, y0, x1, y1 = Z['meadow']
    w, h = x1 - x0, y1 - y0
    size = (w, h)
    CUR_OFF[0], CUR_OFF[1] = x0, y0

    # 흙길 마스크 먼저 (잔디 잔결이 길 위로 새지 않게)
    roadmask = Image.new('L', size, 0)
    rd = ImageDraw.Draw(roadmask)
    rd.rounded_rectangle((474, -20, 546, 316), radius=10, fill=255)   # 게이트 → 고리, 폭 일정
    rd.ellipse((160, 296, 800, 572), fill=255)
    rd.ellipse((258, 352, 702, 516), fill=0)
    roadmask = roadmask.filter(ImageFilter.GaussianBlur(2.6))
    n = fbm(w, h, 8, 9902, 2) - 0.5
    bm = np.asarray(roadmask, dtype=np.float32) / 255.0 + n * 0.55
    roadmask = Image.fromarray((bm > 0.5).astype(np.uint8) * 255, 'L')

    pond = Image.new('L', size, 0)
    ImageDraw.Draw(pond).ellipse((124, 618, 288, 712), fill=255)
    pond = pond.filter(ImageFilter.GaussianBlur(1.6))
    pond = Image.fromarray(((np.asarray(pond, np.float32) / 255.0 +
                             (fbm(w, h, 7, 9904, 2) - 0.5) * 0.24) > 0.5).astype(np.uint8) * 255, 'L')

    avoid = ImageChops.lighter(roadmask, pond)
    lay = grass_arr(w, h, 9901, flowers=34, avoid=avoid).convert('RGBA')

    # 모래 테두리 → 물 → 돌
    ring = ImageChops.subtract(pond.filter(ImageFilter.MaxFilter(11)), pond)
    sand = Image.new('RGBA', size, (226, 208, 172, 255))
    sand.putalpha(ring.point(lambda v: int(v * 0.9)))
    lay.alpha_composite(sand)
    wl = Image.new('RGBA', size, (0, 0, 0, 0))
    wl.paste(water_img(200, 120, 9905).convert('RGBA'), (108, 606))
    wl.putalpha(ImageChops.multiply(wl.split()[3], pond))
    lay.alpha_composite(wl)

    # 흙길
    road = dirt_road(w, h, 9903).convert('RGBA')
    road.putalpha(ImageChops.multiply(road.split()[3], roadmask))
    lay.alpha_composite(road)
    lay.alpha_composite(_rim(roadmask, (146, 180, 114), 1, 130))

    d = ImageDraw.Draw(lay, 'RGBA')
    rnd = random.Random(9910)
    # 물가 돌
    for ang in range(0, 360, 15):
        a = math.radians(ang)
        cx = 206 + math.cos(a) * 86; cy = 665 + math.sin(a) * 50
        r = rnd.randint(3, 5)
        d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=(172, 164, 152, 255))
        d.ellipse((cx - r + 1, cy - r * 0.8 + 1, cx + r - 1, cy + r * 0.8 - 1), fill=(208, 201, 189, 255))
    for (lx, ly, lr) in [(170, 650, 8), (236, 686, 6), (200, 700, 5), (152, 690, 4)]:
        d.ellipse((lx - lr, ly - lr * 0.5, lx + lr, ly + lr * 0.5), fill=(126, 180, 100, 255),
                  outline=(92, 140, 78, 255))
        d.line([(lx, ly), (lx + lr * 0.6, ly)], fill=(92, 140, 78, 255))
    for (gx, gy) in [(140, 640), (272, 700), (214, 626)]:
        for k in range(3):
            d.line([(gx + k * 2, gy), (gx + k * 2 + rnd.choice([-2, 2]), gy - 7)], fill=(104, 158, 92, 255))

    # 나무·덤불 — 아래 절반과 가장자리
    for (cx, by, key, sc, fl) in [(52, 700, 'tree', 1.1, False), (270, 712, 'tree2', 1.15, True),
                                  (740, 706, 'tree', 1.05, False), (912, 716, 'tree2', 1.1, True),
                                  (30, 300, 'tree2', 1.0, True), (930, 300, 'tree', 1.0, False),
                                  (34, 512, 'bush2', 1.0, False), (926, 500, 'bush', 1.0, True),
                                  (150, 742, 'bush', 1.0, False), (420, 736, 'bush2', 1.0, True),
                                  (560, 744, 'bush', 1.0, False), (860, 744, 'bush2', 1.05, True),
                                  ]:
        place(lay, objs, key, cx, by, sc, fl, '나무·덤불')
    for (cx, by, key, sc, fl) in [(110, 578, 'rock', 0.95, False), (900, 620, 'rock2', 1.0, False),
                                  (500, 700, 'stump', 1.0, False), (660, 742, 'rock2', 0.85, False),
                                  (560, 300, 'sapling', 0.95, False)]:
        place(lay, objs, key, cx, by, sc, fl, '바위·나무통')

    # 아래 나무 울타리
    fy = h - 18
    for fx in range(4, w - 4, 42):
        d.rectangle((fx, fy - 15, fx + 3, fy), fill=(178, 134, 96, 255))
        d.rectangle((fx, fy - 15, fx + 1, fy), fill=(208, 168, 126, 255))
    d.rectangle((0, fy - 12, w, fy - 10), fill=(200, 156, 112, 255))
    d.rectangle((0, fy - 5, w, fy - 3), fill=(200, 156, 112, 255))
    d.rectangle((0, fy - 10, w, fy - 9), fill=(168, 126, 90, 255))
    d.rectangle((0, fy - 3, w, fy - 2), fill=(168, 126, 90, 255))

    mask = organic_mask(size, (0, 0, w - 1, h - 1), 32, 9951, wobble=0.42, cell=36)
    md = ImageDraw.Draw(mask)
    md.rectangle((0, 0, w, 36), fill=255)
    lay.putalpha(ImageChops.multiply(lay.split()[3], mask))
    lay.alpha_composite(_rim(mask, (255, 253, 246), 2, 170))
    lay.alpha_composite(_rim(mask, (196, 188, 170), 1, 110))
    return lay, mask


# ── 조립 ─────────────────────────────────────────────────────
def soft_shadow(page, pm, dy=11, blur=9, alpha=34):
    sh = Image.new('RGBA', page.size, (0, 0, 0, 0))
    lay = Image.new('RGBA', page.size, (70, 48, 34, 0))
    lay.putalpha(pm.point(lambda v: int(v * alpha / 255.0)))
    sh.paste(lay, (0, dy), lay)
    page.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))


def compose():
    objs = load_props()
    DECOR.clear()
    LANTERNS.clear()

    t = fbm(MAPW, MAPH, 60, 3001, 2)
    arr = np.zeros((MAPH, MAPW, 3), np.uint8)
    for i in range(3):
        arr[:, :, i] = np.clip(CREAM[i] + (t - 0.5) * 8.0, 0, 255).astype(np.uint8)
    page = to_img(arr).convert('RGBA')

    parts = []
    cloud, cmask = build_cloud(objs); parts.append(('cloud', Z['cloud'], cloud, cmask))
    grave, gmask = build_grave(objs); parts.append(('grave', Z['grave'], grave, gmask))
    # 무지개다리는 비석존 위에 깔아야 끝 구름이 광장에 앉는다
    parts.append(('bridge', Z['bridge'], build_bridge(), None))
    meadow, mmask = build_meadow(objs); parts.append(('meadow', Z['meadow'], meadow, mmask))
    terrace, tmask = build_terrace(objs); parts.append(('terrace', TERRACE, terrace, tmask))

    for key, (ox, oy, _, _), lay, mask in parts:
        if mask is not None:
            pm = Image.new('L', (MAPW, MAPH), 0)
            pm.paste(mask, (ox, oy))
            soft_shadow(page, pm)
    for key, (ox, oy, _, _), lay, mask in parts:
        page.alpha_composite(lay, (ox, oy))
    return page.convert('RGB')


# ── 밤 ───────────────────────────────────────────────────────
# 채도·색상은 두고 값(明度)만 달빛 아래로 내린 뒤 차가운 남색 키를 살짝 씌운다.
# 잔디는 초록으로, 대리석은 달빛 청람으로 남아 밤에도 재질이 읽힌다.
TINT_DEEP = np.array((0.50, 0.74, 1.02), np.float32)   # 색이 있는 면에 씌우는 밤 키
TINT_PALE = np.array((0.78, 0.87, 1.03), np.float32)   # 구름·대리석 같은 옅은 면은 덜 물들인다
MOON = np.array((176, 198, 236), np.float32)
NIGHT_V = (0.045, 0.385)          # V' = a + b·V  (달빛 아래로 내린 값)


def night_grade(day):
    arr = np.asarray(day).astype(np.float32)
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    mx = arr.max(axis=2, keepdims=True)
    mn = arr.min(axis=2, keepdims=True)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    v = mx / 255.0
    vn = NIGHT_V[0] + NIGHT_V[1] * v
    out = arr * (vn / np.maximum(v, 0.004))
    k = np.clip(sat / 0.22, 0.0, 1.0)
    tint = TINT_PALE * (1.0 - k) + TINT_DEEP * k
    out = out * tint
    # 디테일(잔결·벽돌 이음새)을 살린다 — 어두워지면 뭉개지는 결을 고주파로 되살림
    det = out - np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
                           .filter(ImageFilter.GaussianBlur(1.3)), np.float32)
    out = out + det * 0.42
    # S 커브 — 어두운 곳은 더 깊게, 밝은 곳은 뜨개
    t = np.clip(out / 255.0, 0, 1)
    out = 255.0 * (t * t * (3.0 - 2.0 * t) * 0.40 + t * 0.60)
    # 무지개다리 — 밤에도 파스텔 빛깔이 하나하나 읽히도록 색상은 살리고 값만 내린다
    br = arr[740:935]
    bv = br.max(axis=2, keepdims=True) / 255.0
    bo = br * ((0.13 + 0.55 * bv) / np.maximum(bv, 0.004))
    bm = bo.mean(axis=2, keepdims=True)
    bo = (bm + (bo - bm) * 1.62) * np.array((0.95, 0.97, 1.05), np.float32)
    out[740:935] = bo
    # 하늘 띠의 선명한 파랑은 밤에 혼자 튄다 — 남회색으로 가라앉힌다
    skyish = ((arr[:, :, 2] - arr[:, :, 0] > 35) & (arr[:, :, 1] > arr[:, :, 0]) & (lum > 0.60))
    skyish = skyish[..., None].astype(np.float32) * 0.55
    skyish[735:940] = 0.0          # 무지개다리는 밤에도 색을 잃지 않는다
    out = out * (1.0 - skyish) + np.array((26, 40, 68), np.float32) * skyish
    # 달빛 — 아주 밝은 면(구름·대리석·흰 꽃)만 달빛을 받아 청람으로 뜬다
    mk = (np.clip((lum - 0.76) / 0.24, 0.0, 1.0) ** 1.4)[..., None] * 0.42
    out = out + (255.0 - out) * mk * (MOON / 255.0)
    # 맵 맨 위 하늘 띠만은 앱의 밤 하늘(#070c15~#121e33)에 이어지도록 더 깊게
    hgt = np.arange(MAPH, dtype=np.float32)[:, None, None]
    sky = np.clip(1.0 - hgt / 150.0, 0.0, 1.0)
    out = out * (1.0 - sky * 0.60) + np.array((8, 12, 26), np.float32) * (sky * 0.60)

    # 석등·가로등·공중전화 불빛 — 바닥까지 따뜻하게 번지는 빛
    yy = np.arange(MAPH, dtype=np.float32)[:, None]
    xx = np.arange(MAPW, dtype=np.float32)[None, :]
    glow = np.zeros((MAPH, MAPW, 3), np.float32)
    sources = [(lx, ly, 46, 34, 0.60) for (lx, ly) in LANTERNS]
    sources += [(lx, ly - 26, 40, 30, 0.46) for lx, ly in
                [(240, 600), (840, 600), (190, 2620), (890, 2620), (150, 2200), (930, 2200)]]
    sources += [(196, 992 - 52, 34, 28, 0.52)]          # 공중전화 부스 창문
    warm = np.array((255, 190, 104), np.float32)
    for (cx, cy, rx, ry, inten) in sources:
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        f = np.clip(1.0 - d, 0.0, 1.0)
        glow += (f ** 2.0)[..., None] * warm * inten
        # 불빛 아래 바닥으로 넓게 번지는 풀
        d2 = np.sqrt(((xx - cx) / (rx * 1.9)) ** 2 + ((yy - (cy + ry * 0.55)) / (ry * 1.5)) ** 2)
        f2 = np.clip(1.0 - d2, 0.0, 1.0)
        glow += (f2 ** 3.0)[..., None] * warm * inten * 0.30
    out = 255.0 - (255.0 - out) * (255.0 - np.clip(glow, 0, 255)) / 255.0
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
    im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=24, threshold=3))
    im = im.convert('RGBA')

    d = ImageDraw.Draw(im, 'RGBA')
    rnd = random.Random(777)
    for _ in range(46):
        x = rnd.randrange(90, 990); y = rnd.randrange(980, 2790)
        a = rnd.choice([70, 100, 150])
        d.point((x, y), fill=(255, 240, 170, a))
    for _ in range(70):
        x = rnd.randrange(80, 1000); y = rnd.randrange(40, 300)
        d.point((x, y), fill=(255, 250, 232, rnd.choice([120, 170, 210])))
    return im.convert('RGB')


# ── 검사 ────────────────────────────────────────────────────
def slot_rects():
    out = []
    for x in GRAVE_SLOT_X:
        for y in GRAVE_SLOT_Y:
            out.append((x, y))
    for x in SHELTER_SLOT_X:
        for y in SHELTER_SLOT_Y:
            out.append((x, y))
    return [{'x0': x - SLOT_PAD_X, 'x1': x + SLOT_PAD_X, 'y0': y - SLOT_UP, 'y1': y + SLOT_DOWN}
            for (x, y) in out]


def check_overlaps():
    bad = []
    for s in slot_rects():
        for d in DECOR:
            if d['x0'] < s['x1'] and d['x1'] > s['x0'] and d['y0'] < s['y1'] and d['y1'] > s['y0']:
                bad.append(('slot', d['name'], d['x0'], d['y0'], d['x1'], d['y1'], s['x0'], s['y0']))
    for (nm, x, y, w, h) in JS_OBJ:
        box = (x - w / 2, y - h, x + w / 2, y)
        for d in DECOR:
            if d['x0'] < box[2] and d['x1'] > box[0] and d['y0'] < box[3] and d['y1'] > box[1]:
                bad.append(('jsobj', nm, d['name'], d['x0'], d['y0'], d['x1'], d['y1']))
    return bad


def main():
    day = compose()
    bad = check_overlaps()
    print('겹침:', len(bad))
    for b in bad[:24]:
        print('  ', b)
    os.makedirs(os.path.join(BASE, 'map-assets'), exist_ok=True)
    day.save(os.path.join(BASE, 'map-assets', 'bg_day.png'), optimize=True)
    night = night_grade(day)
    # 하위 2비트를 덜어 PNG 용량을 줄인다 (밤 색은 눈에 띄는 차이 없이 845KB → 855KB 수준)
    night = Image.fromarray((np.asarray(night).astype(np.uint16) & 0xFC).astype(np.uint8), 'RGB')
    night.save(os.path.join(BASE, 'map-assets', 'bg_night.png'), optimize=True)
    day.resize((432, 1160), Image.NEAREST).save(os.path.join(BASE, '_study', 'new_bg_small.png'))
    night.resize((432, 1160), Image.NEAREST).save(os.path.join(BASE, '_study', 'new_bg_night_small.png'))
    print('saved bg_day / bg_night')
    return bad


if __name__ == '__main__':
    main()
