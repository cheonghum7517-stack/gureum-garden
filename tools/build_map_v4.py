#!/usr/bin/env python3
"""구름별 정원 4단 맵 v4 — 64px 타일 + 손맛 디더링으로 bg_day / bg_night 를 새로 그린다.

좌표계: 인게임과 같은 아트 픽셀 1080×2900 (월드 = ×1.25).
구역: 구름나라(58,100-1022,758) · 무지개다리(452,758-628,900) ·
      추모공원(60,900-1020,2040) · 꽃잔디 쉼터(60,2080-1020,2840)
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

import map_kit as K

BASE = K.BASE
MAPW, MAPH = 1080, 2900
CREAM = (247, 239, 222)
OUTLINE = (74, 55, 51)
T = 64                                   # 타일 크기
PIX = 2.75                               # 장식 원화 스냅 배율 (1아트px = 1맵px)

Z = {
    'cloud': (58, 100, 1022, 758),
    'bridge': (58, 752, 1022, 904),
    'grave': (60, 900, 1020, 2040),
    'meadow': (60, 2080, 1020, 2840),
}
GATE = (500, 1980, 580, 2160)

# ── 인게임 슬롯(빈자리) 좌표 — index.html 과 같은 값 (아트 px) ──
# GRAVE_COLS = [168,305,442,638,775,912].map(A) / SHELTER_COLS = [200,420,660,880].map(A)
GRAVE_SLOT_X = [168, 305, 442, 638, 775, 912]
GRAVE_SLOT_Y = [1120, 1240, 1360, 1480, 1600, 1720, 1840, 1960]
SHELTER_SLOT_X = [200, 420, 660, 880]
SHELTER_SLOT_Y = [2180, 2300, 2420]
SLOT_PAD_X = 18          # 점선 묘비 윤곽(±17) + 이름표
SLOT_UP = 62            # 이름표 상단(y-60) + 여유
SLOT_DOWN = 4

# 장식 배치 기록 — 빈자리 슬롯과 겹치면 main()에서 실패로 알린다
DECOR = []

# 파스텔 팔레트
G = {'hi': (168, 208, 132), 'base': (147, 192, 111), 'mid': (128, 172, 95), 'low': (94, 143, 78), 'deep': (66, 108, 62)}
DIRT = {'hi': (231, 201, 154), 'base': (217, 181, 131), 'mid': (198, 160, 112), 'low': (168, 130, 88)}
CLOUD = {'hi': (255, 255, 253), 'base': (252, 248, 242), 'mid': (238, 232, 243), 'low': (219, 212, 234)}
MARBLE = {'hi': (247, 242, 233), 'base': (233, 226, 214), 'mid': (205, 196, 181), 'low': (176, 166, 150)}
GRANITE = {'hi': (211, 205, 197), 'base': (191, 185, 177), 'mid': (167, 160, 152), 'low': (140, 133, 126)}
WATER = {'hi': (196, 232, 246), 'base': (127, 198, 232), 'mid': (95, 174, 214), 'low': (70, 146, 190)}
PINK = (243, 176, 186); APRICOT = (247, 202, 166); BUTTER = (250, 231, 176)
MINT = (190, 227, 198); POWDER = (176, 210, 238)

TILE_TARGET = {
    'grave': (56, 66), 'booth': (56, 86), 'mailbox': (30, 42), 'board': (54, 58),
    'house': (64, 58), 'tent': (74, 58), 'cushion': (56, 28), 'bench': (44, 28),
    'post': (152, 156),
}


# ── 이음새 없는 타일 ─────────────────────────────────────────
def _wrap(draw_fn, size=T, seed=0):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), random.Random(seed), size)
    return im


def grass_texture(size=512, seed=3):
    """큰 잔디 텍스처 — 512px 주기라 반복 티가 거의 없다."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (size, size), G['base'] + (255,))
    d = ImageDraw.Draw(im, 'RGBA')
    # 큰 결 — 은은한 밝고 어두운 얼룩
    for _ in range(70):
        cx = rnd.uniform(0, size); cy = rnd.uniform(0, size)
        rx = rnd.uniform(24, 70); ry = rx*rnd.uniform(0.5, 0.8)
        col = G['hi'] if rnd.random() < 0.55 else G['mid']
        lay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((cx-rx, cy-ry, cx+rx, cy+ry), fill=col + (46,))
        im.alpha_composite(lay)
    d = ImageDraw.Draw(im, 'RGBA')
    # 잔디 알갱이 — 촘촘한 짧은 세로획
    for _ in range(26000):
        x = rnd.randrange(size); y = rnd.randrange(size)
        l = rnd.choice([1, 2, 2, 3])
        col = rnd.choices([G['hi'], G['mid'], G['low'], G['deep']], [5, 6, 3, 1])[0]
        d.line([(x, y), (x, y+l)], fill=col + (255,))
    # 들꽃 포기 — 작은 흰·분홍 꽃
    for _ in range(90):
        x = rnd.randrange(8, size-8); y = rnd.randrange(8, size-8)
        petal = rnd.choice([(255, 255, 255), (250, 226, 234), (250, 238, 196)])
        d.point((x, y-2), fill=petal + (235,)); d.point((x-2, y), fill=petal + (235,))
        d.point((x+2, y), fill=petal + (235,)); d.point((x, y+1), fill=petal + (235,))
        d.point((x, y), fill=(246, 216, 128, 240))
    # 풀 포기 — 진한 잎 다발
    for _ in range(140):
        x = rnd.randrange(4, size-4); y = rnd.randrange(4, size-4)
        for k in range(3):
            d.line([(x+k-1, y), (x+k-1+rnd.choice([-1, 0, 1]), y-3)], fill=G['low'] + (200,))
    return im


def dirt_texture(size=256, seed=5):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (size, size), DIRT['base'] + (255,))
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(9000):
        x = rnd.randrange(size); y = rnd.randrange(size)
        col = rnd.choices([DIRT['hi'], DIRT['mid'], DIRT['low']], [5, 4, 2])[0]
        d.point((x, y), fill=col + (255,))
    for _ in range(120):                          # 자갈
        x = rnd.randrange(size); y = rnd.randrange(size); rr = rnd.choice([1, 2, 2, 3])
        col = rnd.choice([(206, 200, 189), (188, 179, 166), (223, 214, 200)])
        d.ellipse((x, y, x+rr, y+rr*0.8), fill=col + (255,))
    for _ in range(40):                           # 마른 풀
        x = rnd.randrange(size); y = rnd.randrange(size)
        d.line([(x, y), (x+rnd.choice([-2, 2]), y-3)], fill=(176, 160, 108, 220))
    return im


def cloud_texture(size=320, seed=7):
    """구름 바닥 — 아주 큰 뭉게가 이어진 이불. 대비를 낮게."""
    rnd = random.Random(seed)
    im = Image.new('RGBA', (size, size), (253, 250, 245, 255))
    lay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(9):
        cx = rnd.uniform(0, size); cy = rnd.uniform(0, size)
        rx = rnd.uniform(70, 110); ry = rx*rnd.uniform(0.55, 0.72)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d.ellipse((cx+ox-rx, cy+oy-ry+10, cx+ox+rx, cy+oy+ry+10), fill=(226, 219, 240, 70))
                d.ellipse((cx+ox-rx*0.97, cy+oy-ry, cx+ox+rx*0.97, cy+oy+ry), fill=(255, 255, 253, 255))
    im.alpha_composite(lay)
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(320):
        d.point((rnd.randrange(size), rnd.randrange(size)), fill=rnd.choice([(255, 255, 255, 80), (243, 238, 250, 70)]))
    return im


def marble_tile(seed, S=256):
    """대리석 보도블록 — 32px 블록, 1px 베벨과 옅은 결."""
    rnd = random.Random(seed)
    B = 32
    def fn(d, r, S):
        d.rectangle((0, 0, S, S), fill=MARBLE['mid'])
        for by in range(0, S, B):
            for bx in range(0, S, B):
                d.rectangle((bx+1, by+1, bx+B-2, by+B-2), fill=MARBLE['base'])
                d.line([(bx+1, by+1), (bx+B-2, by+1)], fill=MARBLE['hi'])
                d.line([(bx+1, by+1), (bx+1, by+B-2)], fill=MARBLE['hi'])
                d.line([(bx+1, by+B-2), (bx+B-2, by+B-2)], fill=MARBLE['low'])
                d.line([(bx+B-2, by+1), (bx+B-2, by+B-2)], fill=MARBLE['low'])
        for _ in range(16):                     # 대리석 결
            x = r.randrange(S); y = r.randrange(S)
            pts = [(x, y)]
            for _i in range(r.choice([2, 3, 4])):
                x += r.choice([-3, -1, 2, 4]); y += r.choice([-2, 1, 2])
                pts.append((x, y))
            d.line(pts, fill=MARBLE['mid'])
    return _wrap(fn, S, seed)


def granite_tile(seed, S=256):
    """화강암 보도 — 64px 큰 판 + 반점."""
    rnd = random.Random(seed)
    B = 64
    def fn(d, r, S):
        d.rectangle((0, 0, S, S), fill=GRANITE['mid'])
        for by in range(0, S, B):
            for bx in range(0, S, B):
                d.rectangle((bx+1, by+1, bx+B-2, by+B-2), fill=GRANITE['base'])
                d.line([(bx+1, by+1), (bx+B-2, by+1)], fill=GRANITE['hi'])
                d.line([(bx+1, by+1), (bx+1, by+B-2)], fill=GRANITE['hi'])
                d.line([(bx+1, by+B-2), (bx+B-2, by+B-2)], fill=GRANITE['low'])
                d.line([(bx+B-2, by+1), (bx+B-2, by+B-2)], fill=GRANITE['low'])
        for _ in range(900):
            d.point((r.randrange(S), r.randrange(S)), fill=r.choice([GRANITE['hi'], GRANITE['low']]))
    return _wrap(fn, S, seed)


def water_tile(seed, S=256):
    rnd = random.Random(seed)
    def fn(d, r, S):
        d.rectangle((0, 0, S, S), fill=WATER['base'])
        for _ in range(40):
            x = r.randrange(S); y = r.randrange(S); w = r.choice([6, 10, 14])
            for ox in (0, S, -S):
                d.line([(x+ox, y), (x+ox+w, y)], fill=WATER['hi'])
        for _ in range(26):
            x = r.randrange(S); y = r.randrange(S); w = r.choice([4, 8])
            d.line([(x, y), (x+w, y)], fill=WATER['mid'])
    return _wrap(fn, S, seed)


def make_tiles():
    tiles = {}
    tiles['grass0'] = grass_texture(512, 3)
    tiles['grass1'] = grass_texture(512, 11)
    tiles['dirt0'] = dirt_texture(256, 5)
    tiles['dirt1'] = dirt_texture(256, 19)
    tiles['cloud0'] = cloud_texture(256, 7)
    tiles['cloud1'] = cloud_texture(256, 29)
    tiles['marble'] = marble_tile(13, 256)
    tiles['granite'] = granite_tile(17, 256)
    tiles['water'] = water_tile(31, 256)
    return tiles



def make_puff(w, h, seed=0):
    """구름 뭉치 — 아래가 둥근 원 여러 개 + 가운데 큰 봉우리."""
    rnd = random.Random(seed)
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    n = max(3, int(w / 11))
    for i in range(n):
        t = (i + 0.5) / n
        bump = math.sin(math.pi * t)
        r = h * (0.2 + 0.16 * bump) * rnd.uniform(0.94, 1.06)
        cx = w * t
        cy = h - r - 1
        d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=255)
    # 가운데 봉우리
    r = h * 0.34
    d.ellipse((w*0.5-r, 0, w*0.5+r, r*2), fill=255)
    body = Image.new('RGBA', (w, h), (255, 255, 255, 255))
    body.putalpha(m)
    shade = Image.new('RGBA', (w, h), (226, 219, 241, 255))
    sm = ImageChops.subtract(m, ImageChops.offset(m, 0, -max(1, h//9)))
    shade.putalpha(sm.point(lambda v: int(v*0.55)))
    body.alpha_composite(shade)
    hi = Image.new('RGBA', (w, h), (255, 255, 255, 255))
    hm = ImageChops.subtract(m, ImageChops.offset(m, 0, max(2, h//5)))
    hi.putalpha(hm.point(lambda v: int(v*0.9)))
    body.alpha_composite(hi)
    ring = outline_mask(m, OUTLINE, 1).split()[3]
    out = Image.new('RGBA', (w+2, h+2), (0, 0, 0, 0))
    lay = Image.new('RGBA', (w+2, h+2), OUTLINE)
    zero = Image.new('L', (w+2, h+2), 0)
    zero.paste(ring, (1, 1))
    lay.putalpha(zero)
    out.alpha_composite(lay)
    out.alpha_composite(body, (1, 1))
    return out



def make_bush(w=48, h=34, seed=0):
    """둥근 관목 — 세 덩이 잎 + 하이라이트 + 진한 테."""
    rnd = random.Random(seed)
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((0, h*0.34, w*0.62, h), fill=255)
    d.ellipse((w*0.36, h*0.3, w, h), fill=255)
    d.ellipse((w*0.18, 0, w*0.84, h*0.82), fill=255)
    body = Image.new('RGBA', (w, h), (120, 166, 88, 255))
    body.putalpha(m)
    d2 = ImageDraw.Draw(body, 'RGBA')
    for _ in range(260):
        x = rnd.randrange(w); y = rnd.randrange(h)
        if m.getpixel((x, y)) == 0:
            continue
        d2.point((x, y), fill=rnd.choice([(146, 190, 108, 255), (100, 144, 76, 255), (168, 204, 126, 255)]))
    # 아래쪽 그늘
    sh = ImageChops.subtract(m, ImageChops.offset(m, 0, -max(2, h//4)))
    shl = Image.new('RGBA', (w, h), (74, 112, 62, 255))
    shl.putalpha(sh.point(lambda v: int(v*0.75)))
    body.alpha_composite(shl)
    ring = outline_mask(m, (58, 84, 50, 255), 1).split()[3]
    out = Image.new('RGBA', (w+2, h+2), (0, 0, 0, 0))
    lay = Image.new('RGBA', (w+2, h+2), (58, 84, 50, 255))
    zero = Image.new('L', (w+2, h+2), 0)
    zero.paste(ring, (1, 1))
    lay.putalpha(zero)
    out.alpha_composite(lay)
    out.alpha_composite(body, (1, 1))
    return out


def make_star(size=22):
    """네 갈래 반짝임 — 가운데 흰빛."""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size // 2
    d.polygon([(c, 0), (c+2, c-2), (size-1, c), (c+2, c+2), (c, size-1), (c-2, c+2), (0, c), (c-2, c-2)],
              fill=(255, 252, 238, 255))
    d.polygon([(c, 3), (c+1, c-1), (size-4, c), (c+1, c+1), (c, size-4), (c-1, c+1), (3, c), (c-1, c-1)],
              fill=(255, 255, 255, 255))
    return im


def load_decor():
    """장식 원화를 1아트픽셀=1맵픽셀 밀도(2.75배)로 뽑는다."""
    objs = {}
    for k, (f, box) in K.OBJ_DEF.items():
        src = Image.open(os.path.join(K.SRC, f))
        if k in TILE_TARGET:
            tw, th = TILE_TARGET[k]
            im = src.crop(box).convert('RGB').resize((tw, th), Image.BOX)
            im = im.quantize(colors=64, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGBA')
            im = K.trim(K.key_bg(im, tol=30))
            objs[k] = im
        else:
            im = K.snap(src, box, pix=PIX, colors=72)
            im = K.trim(K.key_bg(im, tol=40))
            objs[k] = im
    objs['bush'] = make_bush(46, 32, 4)
    objs['bush2'] = make_bush(60, 38, 9)
    objs['puff'] = make_puff(40, 22, 3)
    objs['puff2'] = make_puff(62, 30, 8)
    objs['puff3'] = make_puff(92, 40, 12)
    objs['spark'] = make_star(22)
    return objs


# ── 공용 그리기 ──────────────────────────────────────────────
def tile_fill(canvas, tiles, names, rect, seed=0, scale=1, flip=True):
    x0, y0, x1, y1 = rect
    rnd = random.Random(seed)
    base = tiles[names[0]]
    ts = int(base.width*scale)
    for y in range(y0, y1, ts):
        for x in range(x0, x1, ts):
            t = tiles[names[rnd.randrange(len(names))]]
            if scale != 1:
                t = t.resize((ts, ts), Image.NEAREST)
            if flip and rnd.random() < 0.5:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if flip and rnd.random() < 0.5:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            canvas.alpha_composite(t, (x, y))


def bottom(canvas, im, cx, by, scale=1.0, flip=False):
    if scale != 1:
        im = im.resize((max(1, round(im.width*scale)), max(1, round(im.height*scale))), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    canvas.alpha_composite(im, (int(cx - im.width//2), int(by - im.height)))
    return (cx - im.width/2, by - im.height, cx + im.width/2, by)


def place(canvas, deco, key, cx, by, sc=1.0, flip=False, zone=None, name=None):
    """장식을 깔고, 빈자리 슬롯과의 겹침 검사를 위해 실제 사각형을 기록한다."""
    box = bottom(canvas, deco[key], cx, by, sc, flip)
    if zone:
        ox, oy = Z[zone][0], Z[zone][1]
        DECOR.append({'name': name or key, 'zone': zone,
                      'x0': box[0] + ox, 'y0': box[1] + oy,
                      'x1': box[2] + ox, 'y1': box[3] + oy})
    return box


def center(canvas, im, cx, cy, scale=1.0):
    if scale != 1:
        im = im.resize((max(1, round(im.width*scale)), max(1, round(im.height*scale))), Image.NEAREST)
    canvas.alpha_composite(im, (int(cx - im.width//2), int(cy - im.height//2)))


def outline_mask(mask, col=OUTLINE, w=2):
    grown = mask.filter(ImageFilter.MaxFilter(w*2+1))
    ring = ImageChops.subtract(grown, mask)
    lay = Image.new('RGBA', mask.size, col)
    lay.putalpha(ring)
    return lay


def rim(mask, col, w, alpha=255):
    inner = mask.filter(ImageFilter.MinFilter(w*2+1))
    ring = ImageChops.subtract(mask, inner)
    lay = Image.new('RGBA', mask.size, col)
    lay.putalpha(ring.point(lambda v: alpha if v else 0))
    return lay


def rounded_mask(size, rect, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle(rect, radius=r, fill=255)
    return m


def flower(canvas, x, y, pal):
    d = ImageDraw.Draw(canvas, 'RGBA')
    petal, core = pal
    d.point((x, y-2), fill=petal); d.point((x-2, y), fill=petal)
    d.point((x+2, y), fill=petal); d.point((x, y+2), fill=petal)
    d.point((x, y), fill=core)


def color_layer(size, mask, col):
    lay = Image.new('RGBA', size, col)
    lay.putalpha(mask)
    return lay


# ── 구름나라 ─────────────────────────────────────────────────
def build_cloud(tiles, deco):
    x0, y0, x1, y1 = Z['cloud']
    w, h = x1-x0, y1-y0
    size = (w, h)
    # 뭉게 실루엣 마스크 — 둥근 사각형 + 테두리 원
    mask = rounded_mask(size, (0, 0, w-1, h-1), 66)
    md = ImageDraw.Draw(mask)
    for i in range(38):
        px = 22 + i*(w-44)/37.0
        py = 8 + math.sin(i*1.7)*4
        r = 20 + (i % 3)*7
        md.ellipse((px-r, py-r*0.72, px+r, py+r*0.72), fill=255)
    for i in range(26):
        px = 26 + i*(w-52)/25.0
        py = h-8 - math.cos(i*1.3)*4
        r = 18 + (i % 4)*6
        md.ellipse((px-r, py-r*0.68, px+r, py+r*0.68), fill=255)
    for i in range(10):
        py = 80 + i*(h-160)/9.0
        for px in (6, w-6):
            r = 14 + (i % 3)*5
            md.ellipse((px-r, py-r, px+r, py+r), fill=255)

    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    # 하늘
    sky = Image.new('RGBA', size)
    sd = ImageDraw.Draw(sky)
    for y in range(h):
        t = y / h
        sd.line([(0, y), (w, y)], fill=(int(170-14*t), int(212-8*t), int(240-4*t), 255))
    lay.alpha_composite(sky)
    # 구름 바닥
    floor = Image.new('RGBA', size, (0, 0, 0, 0))
    tile_fill(floor, tiles, ['cloud0'], (0, 0, w, h), seed=3, flip=False)
    floor.putalpha(ImageChops.multiply(floor.split()[3], mask))
    lay.alpha_composite(floor)
    # 하늘 구멍
    holes = Image.new('RGBA', size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(holes)
    for (hx, hy, rx, ry) in [(158, 118, 42, 26), (742, 150, 36, 22), (300, 430, 34, 20),
                             (858, 520, 34, 20), (520, 76, 26, 16)]:
        hd.ellipse((hx-rx-2, hy-ry-2, hx+rx+2, hy+ry+2), fill=OUTLINE + (255,))
        hd.ellipse((hx-rx, hy-ry, hx+rx, hy+ry), fill=(150, 202, 236, 255))
        hd.ellipse((hx-rx+6, hy-ry+5, hx+rx-8, hy+ry-6), fill=(178, 220, 245, 255))
    lay.alpha_composite(holes)
    # 별가루
    rnd = random.Random(9)
    dd = ImageDraw.Draw(lay, 'RGBA')
    for _ in range(900):
        px = rnd.randrange(w); py = rnd.randrange(h)
        if mask.getpixel((px, py)) == 0:
            continue
        dd.point((px, py), fill=rnd.choice([(255, 255, 255), (255, 250, 232)]) + (rnd.choice([40, 70, 110]),))
    # 테두리
    lay.alpha_composite(color_layer(size, mask.point(lambda v: 0), (0, 0, 0, 0)))
    lay.alpha_composite(rim(mask, (255, 255, 253), 6, 235))
    lay.alpha_composite(rim(mask, (226, 220, 238), 2, 200))
    lay.alpha_composite(outline_mask(mask, OUTLINE, 2))
    # 안쪽 뭉게 장식 — 구름 이불 위로 솟은 뭉치들

    for (px, py, sc) in [(260, 150, 1.6), (600, 250, 1.3), (820, 470, 1.4), (420, 360, 1.1), (150, 470, 1.2)]:
        center(lay, deco['spark'], px, py, sc)
    # 중앙 진입 계단 — 다리로 내려가는 구름 디딤돌
    for i, sy in enumerate(range(h-46, h-4, 12)):
        dd.rounded_rectangle((w//2-30+i*2, sy, w//2+30-i*2, sy+10), radius=4, fill=CLOUD['hi'])
        dd.rounded_rectangle((w//2-30+i*2, sy+6, w//2+30-i*2, sy+10), radius=4, fill=CLOUD['mid'])
    return lay


# ── 무지개다리 ───────────────────────────────────────────────
# 2026-12-13: "구름다리를 그냥 한 레이어로 두고 바닥에 무지개를 까는게" —
# 아치·벽·좁은 틈을 버리고, 구름나라와 비석존 사이 허공을 가로지르는
# 한 장의 무지개 바닥(밴드)으로 바꿨다. 어느 x에서나 건널 수 있다.

def build_bridge(tiles, deco):
    x0, y0, x1, y1 = Z['bridge']
    w, h = x1-x0, y1-y0
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay, 'RGBA')
    bands = [PINK, APRICOT, BUTTER, MINT, POWDER]
    bh = h / float(len(bands))
    # 띠별로 물결 경계 — 곧은 막대가 아니라 바닥에 흐르는 무지개로 보이게
    for i, col in enumerate(bands):
        top = i * bh
        pts_top = [(x, top + math.sin(x / 46.0 + i * 0.7) * 5.0) for x in range(0, w + 1, 4)]
        pts_bot = [(x, top + bh + math.sin(x / 46.0 + (i + 1) * 0.7) * 5.0) for x in range(0, w + 1, 4)]
        d.polygon(pts_top + pts_bot[::-1], fill=col + (255,))
    # 위·아래 경계는 구름·화강암에 스며들게 부드럽게
    topfade = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    tf = ImageDraw.Draw(topfade)
    for y in range(0, 18):
        tf.line([(0, y), (w, y)], fill=(255, 255, 253, int(255 * (1 - y / 18.0) ** 1.4)))
    lay.alpha_composite(topfade)
    # 아래쪽 그림자 — 바닥에 놓인 느낌
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((0, h - 16, w, h), fill=(60, 40, 30, 80))
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    # 양 끝은 둥글게 다듬어 종이 위에서 칼로 자른 단면처럼 보이지 않게
    endmask = rounded_mask((w, h), (2, 0, w - 3, h - 1), 26)
    lay.putalpha(ImageChops.multiply(lay.split()[3], endmask))
    lay.alpha_composite(rim(endmask, (255, 253, 246), 2, 120))
    # 반짝이
    for (sx, sy, sc) in [(120, 40, 0.9), (300, 96, 0.8), (470, 34, 0.9), (560, 110, 0.8),
                         (680, 48, 0.85), (840, 92, 0.9), (250, 116, 0.7), (760, 118, 0.7)]:
        center(lay, deco['spark'], sx, sy, sc)
    return lay


# ── 추모 공원 ────────────────────────────────────────────────
def build_grave(tiles, deco):
    x0, y0, x1, y1 = Z['grave']
    w, h = x1-x0, y1-y0
    size = (w, h)
    mask = rounded_mask(size, (0, 0, w-1, h-1), 30)
    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    # 화강암 광장
    tile_fill(lay, tiles, ['granite'], (0, 0, w, h), seed=13, flip=False)
    # 잔디 두 벌
    lawns = [(78, 74, 412, 1092), (548, 74, 882, 1092)]
    for i, rect in enumerate(lawns):
        grass = Image.new('RGBA', size, (0, 0, 0, 0))
        tile_fill(grass, tiles, ['grass0', 'grass1'], rect, seed=31+i*7, flip=False)
        gm = Image.new('L', size, 0)
        ImageDraw.Draw(gm).rounded_rectangle(rect, radius=10, fill=255)
        grass.putalpha(ImageChops.multiply(grass.split()[3], gm))
        lay.alpha_composite(grass)
        # 잔디 결 — 64px 잔디깎기 줄무늬 (아주 옅게)
        mow = Image.new('RGBA', size, (0, 0, 0, 0))
        md2 = ImageDraw.Draw(mow)
        for sx in range(rect[0], rect[2], 64):
            if ((sx - rect[0]) // 64) % 2 == 0:
                md2.rectangle((sx, rect[1], sx + 63, rect[3]), fill=(255, 255, 255, 30))
            else:
                md2.rectangle((sx, rect[1], sx + 63, rect[3]), fill=(60, 90, 50, 22))
        mow.putalpha(ImageChops.multiply(mow.split()[3], gm))
        lay.alpha_composite(mow)
        # 잔디 테 — 진한 초록 + 아래 그림자
        lay.alpha_composite(outline_mask(gm, (70, 104, 60, 255), 1))
        sh = Image.new('L', size, 0)
        ImageDraw.Draw(sh).rounded_rectangle((rect[0]+3, rect[1]+6, rect[2]-3, rect[3]+2), radius=9, fill=70)
        lay.alpha_composite(color_layer(size, sh, (40, 60, 30, 90)))
    # 가운데 대리석 길
    path = Image.new('RGBA', size, (0, 0, 0, 0))
    pr = (412, 0, 548, h)
    tile_fill(path, tiles, ['marble'], pr, seed=5, flip=False)
    pm = Image.new('L', size, 0)
    ImageDraw.Draw(pm).rectangle(pr, fill=255)
    path.putalpha(ImageChops.multiply(path.split()[3], pm))
    lay.alpha_composite(path)
    d = ImageDraw.Draw(lay)
    d.line([(412, 0), (412, h)], fill=OUTLINE, width=2)
    d.line([(548, 0), (548, h)], fill=OUTLINE, width=2)
    d.line([(414, 0), (414, h)], fill=MARBLE['hi'], width=1)
    d.line([(546, 0), (546, h)], fill=MARBLE['mid'], width=1)
    # 위·아래 가로 길
    for (yy0, yy1) in [(52, 92), (1046, 1086)]:
        band = Image.new('RGBA', size, (0, 0, 0, 0))
        tile_fill(band, tiles, ['marble'], (0, yy0, w, yy1), seed=9+yy0, flip=False)
        bm = Image.new('L', size, 0)
        ImageDraw.Draw(bm).rectangle((0, yy0, w, yy1), fill=255)
        band.putalpha(ImageChops.multiply(band.split()[3], bm))
        lay.alpha_composite(band)
        d.line([(0, yy0), (w, yy0)], fill=OUTLINE, width=2)
        d.line([(0, yy1), (w, yy1)], fill=OUTLINE, width=2)
        d.line([(0, yy0+2), (w, yy0+2)], fill=MARBLE['hi'], width=1)
    # 석등 — 길 양옆, 빈자리 슬롯 열 사이 여백(로컬 313 / 646)에만 놓는다
    for gy in (200, 440, 680, 920):
        place(lay, deco, 'lantern', 313, gy + 62, 1.0, True, 'grave', '석등')
        place(lay, deco, 'lantern', 646, gy + 62, 1.0, False, 'grave', '석등')
    # 소나무 — 바깥 테두리
    for py in range(120, 1080, 150):
        place(lay, deco, 'pine', 29, py, 0.76, False, 'grave', '소나무')
        place(lay, deco, 'pine2', w - 32, py + 62, 0.82, True, 'grave', '소나무')
    for px in (150, 330, 720, 900):
        place(lay, deco, 'pine', px, 46, 0.8, False, 'grave', '소나무')
    # 화분·관목·돌 — 모두 슬롯 열 사이 여백
    for (px, py, key, sc, nm) in [(104, 116, 'pot2', 1.6, '화분'), (920, 116, 'pot2', 1.6, '화분'),
                                  (313, 1086, 'bush', 1.25, '덤불'), (646, 1086, 'bush2', 1.15, '덤불'),
                                  (176, 470, 'rock', 1.3, '바위'), (900, 700, 'rock2', 1.6, '바위')]:
        place(lay, deco, key, px, py, sc, False, 'grave', nm)
    # 잔디 들꽃 — 작은 꽃 포기
    rnd = random.Random(42)
    pals = [((255, 255, 255, 230), (246, 216, 128, 240)),
            ((250, 214, 222, 235), (246, 216, 128, 240)),
            ((250, 238, 190, 235), (240, 190, 120, 240)),
            ((218, 206, 242, 235), (246, 216, 128, 240))]
    for _ in range(260):
        px = rnd.choice([rnd.randrange(92, 400), rnd.randrange(560, 870)])
        py = rnd.randrange(92, 1080)
        flower(lay, px, py, rnd.choice(pals))
    for _ in range(300):                          # 잔풀
        px = rnd.choice([rnd.randrange(92, 400), rnd.randrange(560, 870)])
        py = rnd.randrange(92, 1080)
        d.point((px, py), fill=G['low'] + (170,))
    lay.alpha_composite(rim(mask, (255, 253, 246), 3, 120))
    lay.alpha_composite(outline_mask(mask, OUTLINE, 2))
    return lay


# ── 꽃잔디 쉼터 ──────────────────────────────────────────────
def build_meadow(tiles, deco):
    x0, y0, x1, y1 = Z['meadow']
    w, h = x1-x0, y1-y0
    size = (w, h)
    mask = rounded_mask(size, (0, 0, w-1, h-1), 40)
    lay = Image.new('RGBA', size, (0, 0, 0, 0))
    tile_fill(lay, tiles, ['grass0', 'grass1'], (0, 0, w, h), seed=51, flip=False)
    # 흙길 — 세로 길 + 둥근 산책로
    road_mask = Image.new('L', size, 0)
    rm = ImageDraw.Draw(road_mask)
    rm.rounded_rectangle((444, 0, 516, 470), radius=16, fill=255)
    rm.ellipse((174, 386, 786, 646), fill=255)
    rm.ellipse((252, 442, 708, 590), fill=0)
    rm.rounded_rectangle((462, 380, 498, 560), radius=6, fill=255)
    road = Image.new('RGBA', size, (0, 0, 0, 0))
    tile_fill(road, tiles, ['dirt0', 'dirt1'], (0, 0, w, h), seed=61, flip=False)
    road.putalpha(ImageChops.multiply(road.split()[3], road_mask))
    lay.alpha_composite(road)
    # 길 테 — 부드러운 가장자리 + 그림자
    lay.alpha_composite(outline_mask(road_mask, (150, 116, 74, 120), 1))
    # 연못 (왼쪽 아래)
    pond_mask = Image.new('L', size, 0)
    ImageDraw.Draw(pond_mask).ellipse((52, 584, 254, 722), fill=255)
    pond = Image.new('RGBA', size, (0, 0, 0, 0))
    tile_fill(pond, tiles, ['water'], (40, 558, 280, 748), seed=71, flip=False)
    pond.putalpha(ImageChops.multiply(pond.split()[3], pond_mask))
    lay.alpha_composite(pond)
    d = ImageDraw.Draw(lay, 'RGBA')
    d.ellipse((52, 584, 254, 722), outline=(139, 152, 116, 255), width=5)
    d.ellipse((48, 580, 258, 726), outline=OUTLINE, width=2)
    d.arc((58, 590, 248, 716), 200, 340, fill=WATER['hi'], width=1)
    # 수련잎
    for (lx, ly, lr) in [(96, 626, 9), (150, 676, 7), (198, 648, 6), (124, 698, 5)]:
        d.ellipse((lx-lr, ly-lr*0.5, lx+lr, ly+lr*0.5), fill=(126, 180, 100, 255), outline=(78, 112, 66, 255))
        d.line([(lx, ly), (lx+lr*0.7, ly)], fill=(78, 112, 66, 255))
    for (sx, sy) in [(112, 658), (172, 634), (212, 690), (88, 684)]:
        d.point((sx, sy), fill=(240, 252, 255, 230))
    # 나무·덤불·돌·화분 — 빈자리 슬롯 열(로컬 140·360·600·820) 사이 여백에만
    for (px, py, key, sc, fl) in [(40, 150, 'tree', 1.1, False), (900, 140, 'tree2', 1.4, True),
                                  (300, 700, 'tree2', 1.3, True), (884, 716, 'tree', 1.4, False),
                                  (70, 60, 'bush2', 1.45, False), (250, 60, 'bush', 2.0, False),
                                  (410, 62, 'bush', 1.1, False), (545, 62, 'bush2', 0.95, False), (710, 60, 'bush', 1.8, False),
                                  (890, 56, 'bush2', 1.2, False), (250, 214, 'bush', 1.2, False),
                                  (700, 210, 'bush2', 1.1, True),
                                  (296, 780, 'bush', 1.6, False), (770, 766, 'bush2', 1.7, True)]:
        place(lay, deco, key, px, py, sc, fl, 'meadow', '나무·덤불')
    for (px, py, key, sc) in [(190, 138, 'pot', 1.6), (650, 150, 'pot', 1.6),
                              (46, 420, 'rock', 1.2), (930, 500, 'rock2', 1.4),
                              (400, 780, 'rock2', 1.0), (700, 150, 'barrel', 1.4)]:
        place(lay, deco, key, px, py, sc, False, 'meadow', '화분·바위·나무통')
    # 들꽃·풀 포기
    rnd = random.Random(77)
    pals = [((255, 255, 255, 235), (246, 216, 128, 245)),
            ((250, 226, 170, 235), (238, 196, 120, 245)),
            ((244, 190, 202, 235), (246, 216, 128, 245)),
            ((216, 200, 240, 235), (246, 216, 128, 245))]
    placed = 0
    while placed < 340:
        px = rnd.randrange(14, w-14); py = rnd.randrange(24, h-16)
        if road_mask.getpixel((px, py)) or pond_mask.getpixel((px, py)):
            continue
        flower(lay, px, py, rnd.choice(pals)); placed += 1
    for _ in range(500):
        px = rnd.randrange(14, w-14); py = rnd.randrange(24, h-16)
        if road_mask.getpixel((px, py)) or pond_mask.getpixel((px, py)):
            continue
        d.line([(px, py), (px+rnd.choice([-1, 1]), py-2)], fill=G['low'] + (150,))
    for (px, py, sc) in [(90, 250, 2.2), (330, 320, 1.8), (620, 340, 2.0), (900, 380, 1.6),
                         (700, 560, 1.6), (940, 760, 1.8), (86, 500, 1.4)]:
        center(lay, deco['clover'] if 'clover' in deco else deco['bush'], px, py, sc*0.5)
    # 울타리 — 아래·양옆
    for fx in range(30, w-20, 58):
        place(lay, deco, 'fence', fx, h-6, 1.0, False, 'meadow', '울타리')
    lay.alpha_composite(rim(mask, (255, 253, 246), 3, 150))
    lay.alpha_composite(outline_mask(mask, OUTLINE, 2))
    return lay


# ── 조립 ─────────────────────────────────────────────────────
def compose(tiles, deco):
    day = Image.new('RGBA', (MAPW, MAPH), CREAM + (255,))
    dd = ImageDraw.Draw(day, 'RGBA')
    rnd = random.Random(1)
    for _ in range(12000):                       # 종이 질감
        dd.point((rnd.randrange(MAPW), rnd.randrange(MAPH)), fill=(235, 224, 202, 70))
    # 구역 그림자
    for k in ('cloud', 'grave', 'meadow'):
        sh = Image.new('RGBA', (MAPW, MAPH), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((Z[k][0]+2, Z[k][1]+12, Z[k][2]+2, Z[k][3]+14),
                                             radius=60, fill=(70, 45, 30, 26))
        day.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    # 게이트 흙길
    gate = Image.new('RGBA', (MAPW, MAPH), (0, 0, 0, 0))
    tile_fill(gate, tiles, ['dirt0', 'dirt1'], GATE, seed=81, flip=False)
    gm = Image.new('L', (MAPW, MAPH), 0)
    ImageDraw.Draw(gm).rectangle(GATE, fill=255)
    gate.putalpha(ImageChops.multiply(gate.split()[3], gm))
    day.alpha_composite(gate)
    dd.line([(GATE[0], GATE[1]), (GATE[0], GATE[3])], fill=(150, 116, 74, 170), width=2)
    dd.line([(GATE[2], GATE[1]), (GATE[2], GATE[3])], fill=(150, 116, 74, 170), width=2)
    # 구역 (구름나라·추모공원·쉼터) → 그 위에 무지개 바닥 통로를 깔아 한 레이어로 잇는다
    for key, fn in (('cloud', build_cloud), ('grave', build_grave), ('meadow', build_meadow)):
        lay = fn(tiles, deco)
        day.alpha_composite(lay, (Z[key][0], Z[key][1]))
    # 무지개다리 — 바닥에 깔린 한 장의 무지개 길
    day.alpha_composite(build_bridge(tiles, deco), (Z['bridge'][0], Z['bridge'][1]))
    return day


def night_grade(day):
    rgb = day.convert('RGB')
    px = rgb.load()
    w, h = rgb.size
    out = Image.new('RGB', (w, h))
    op = out.load()
    br_y0, br_y1 = Z['bridge'][1], Z['bridge'][3]
    br_x0, br_x1 = Z['bridge'][0], Z['bridge'][2]
    for y in range(h):
        road = (br_y0 <= y <= br_y1)
        for x in range(w):
            r, g, b = px[x, y]
            if road and br_x0 <= x <= br_x1:
                # 무지개 바닥은 밤에도 색이 살아 있게 (달빛 정도만 올린다)
                op[x, y] = (min(255, int(r*0.70 + 6)), min(255, int(g*0.68 + 12)), min(255, int(b*0.76 + 26)))
            else:
                op[x, y] = (min(255, int(r*0.46 + 12)), min(255, int(g*0.5 + 18)), min(255, int(b*0.66 + 44)))
    glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)

    def lamp(cx, cy, rad, a=130):
        for i in range(rad, 0, -1):
            t = 1 - i/rad
            gd.ellipse((cx-i, cy-i*0.85, cx+i, cy+i*0.85), fill=(255, 206, 118, int(a*t*t)))

    for gy in (200, 440, 680, 920):                       # 석등 (새 x 좌표)
        lamp(Z['grave'][0] + 372, Z['grave'][1] + gy - 8, 40, 120)
        lamp(Z['grave'][0] + 615, Z['grave'][1] + gy - 8, 40, 120)
    for (cx, cy, rad) in [(240, 600, 46), (840, 600, 46), (190, 2620, 38), (890, 2620, 38),
                          (150, 2200, 34), (930, 2200, 34), (800, 300, 66), (196, 1090, 40), (884, 1090, 40)]:
        lamp(cx, cy, rad, 100)
    glow = glow.filter(ImageFilter.GaussianBlur(2))
    out = out.convert('RGBA')
    out.alpha_composite(glow)
    d = ImageDraw.Draw(out, 'RGBA')
    rnd = random.Random(5)
    for _ in range(700):
        x = rnd.randrange(20, MAPW-20); y = rnd.randrange(8, MAPH-8)
        d.point((x, y), fill=(255, 250, 228, rnd.choice([70, 110, 160, 210])))
    for (x, y) in [(200, 220), (330, 300), (700, 240), (860, 380), (540, 180), (250, 520), (930, 640),
                   (120, 60), (960, 700)]:
        d.line([(x-4, y), (x+4, y)], fill=(255, 248, 220, 210))
        d.line([(x, y-4), (x, y+4)], fill=(255, 248, 220, 210))
        d.point((x, y), fill=(255, 255, 240, 255))
    return out.convert('RGB')


def slot_rects():
    """인게임 '빈자리' 점선 슬롯의 화면 차지 범위 (아트 px) — 장식과 겹치면 안 된다."""
    out = []
    for x in GRAVE_SLOT_X:
        for y in GRAVE_SLOT_Y:
            out.append(('grave', x, y))
    for x in SHELTER_SLOT_X:
        for y in SHELTER_SLOT_Y:
            out.append(('meadow', x, y))
    return [{'zone': z, 'x0': x - SLOT_PAD_X, 'x1': x + SLOT_PAD_X,
             'y0': y - SLOT_UP, 'y1': y + SLOT_DOWN} for (z, x, y) in out]


def check_slots():
    bad = []
    for s in slot_rects():
        for d in DECOR:
            if d['zone'] != s['zone']:
                continue
            if d['x0'] < s['x1'] and d['x1'] > s['x0'] and d['y0'] < s['y1'] and d['y1'] > s['y0']:
                bad.append((d['name'], round(d['x0']), round(d['y0']), round(d['x1']), round(d['y1']),
                            s['zone'], round(s['x0']), round(s['y0'])))
    return bad


def main():
    tiles = make_tiles()
    deco = load_decor()
    DECOR.clear()
    day = compose(tiles, deco)
    bad = check_slots()
    print('빈자리 슬롯 겹침:', len(bad), bad[:12])
    day.convert('RGB').save(os.path.join(BASE, 'map-assets', 'bg_day.png'), optimize=True)
    night = night_grade(day)
    night.save(os.path.join(BASE, 'map-assets', 'bg_night.png'), optimize=True)
    day.convert('RGB').resize((432, 1160), Image.NEAREST).save(os.path.join(BASE, '_study', 'new_bg_small.png'))
    night.resize((432, 1160), Image.NEAREST).save(os.path.join(BASE, '_study', 'new_bg_night_small.png'))
    for k in TILE_TARGET:
        if k == 'post':
            continue
        dst = {'booth': 'obj_booth.png'}.get(k, 'obj_%s.png' % k)
        deco[k].save(os.path.join(BASE, 'map-assets', dst), optimize=True)
    deco['post'].save(os.path.join(BASE, 'map-assets', 'obj_post.png'), optimize=True)
    print('saved maps + objects', {k: v.size for k, v in deco.items() if k in TILE_TARGET})
    if bad:
        raise SystemExit('빈자리 슬롯과 겹치는 장식이 있어 배경 생성을 중단했습니다.')


if __name__ == '__main__':
    main()
