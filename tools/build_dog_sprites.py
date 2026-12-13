#!/usr/bin/env python3
"""48×48 고밀도 강아지·고양이 스프라이트 빌더.

AI 원화 시트(초록 크로마 배경, 5포즈 가로 배열)를 받아
  · 초록 배경 제거 → 1px 픽셀 그리드로 스냅
  · #4A3733 1px 아웃라인 생성
  · 48×48 셀 5장(서기·걷기A·걷기B·앉기·엎드림)으로 정규화
  · 240×48 스트립 PNG 저장
사용: python3 build_dog_sprites.py <breed> <sheet.png>
"""
import sys, os, math
from PIL import Image, ImageFilter

OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'sprites')
CELL = 48
FRAMES = 5
OUTLINE = (74, 55, 51, 255)      # #4A3733
DOG_H = 33                       # 48셀 안에서 강아지 몸높이(px) — 보호자(56)보다 작게
BASELINE = 46                    # 발이 놓이는 y (셀 바닥에서 1px 위)


def key_green(im):
    """초록 크로마 배경 → 알파. 초록 기운이 남은 가장자리는 알파를 깎는다."""
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            # 초록 판정: G가 R·B보다 확실히 높고 채도가 높은 경우
            if g > 90 and g - max(r, b) > 30 and g > min(r, b) * 1.5:
                px[x, y] = (0, 0, 0, 0)
            else:
                # 초록 스필 제거 — 초록이 살짝 섞인 픽셀은 G를 R·B 평균 쪽으로 당긴다
                if g > r and g > b and g - ((r + b) // 2) > 6:
                    g2 = min(g, (r + b) // 2 + 6)
                    px[x, y] = (r, g2, b, a)
    return im


def bbox(im):
    return im.getbbox()


def keep_largest(im, min_px=40):
    """이웃 프레임에서 딸려온 자투리를 지우고 본체(가장 큰 연결 덩어리)만 남긴다."""
    w, h = im.size
    px = im.load()
    seen = [[False] * w for _ in range(h)]
    comps = []
    for sy in range(h):
        for sx in range(w):
            if seen[sy][sx] or px[sx, sy][3] == 0:
                continue
            stack = [(sx, sy)]
            seen[sy][sx] = True
            pts = []
            while stack:
                x, y = stack.pop()
                pts.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and px[nx, ny][3] > 0:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            comps.append(pts)
    if not comps:
        return im
    comps.sort(key=len, reverse=True)
    keep = set(comps[0])   # 본체(가장 큰 덩어리) 하나만
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    op = out.load()
    for (x, y) in keep:
        op[x, y] = px[x, y]
    return out


def art_snap(frame, scale):
    """프레임을 픽셀 그리드로: BOX 다운샘플 → 팔레트 양자화 → RGBA."""
    w = max(1, round(frame.width * scale))
    h = max(1, round(frame.height * scale))
    small = frame.convert('RGBA').resize((w, h), Image.BOX)
    # 알파는 살리되, 반투명 가장자리를 정리 (α<96 → 0, α>=96 → 255)
    a = small.split()[3].point(lambda v: 0 if v < 96 else 255)
    rgb = small.convert('RGB').quantize(colors=44, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    out = rgb.convert('RGBA')
    out.putalpha(a)
    return out


def add_outline(im):
    """실루엣 1px 바깥에 #4A3733 아웃라인 — 같은 좌표계에서 링만 깔고 원본을 위에 얹는다."""
    w, h = im.size
    a = im.split()[3]
    grown = a.filter(ImageFilter.MaxFilter(3))
    ring = Image.new('L', (w, h), 0)
    rp, gp, ap = ring.load(), grown.load(), a.load()
    for y in range(h):
        for x in range(w):
            if gp[x, y] > 0 and ap[x, y] == 0:
                rp[x, y] = 255
    layer = Image.new('RGBA', (w, h), OUTLINE)
    layer.putalpha(ring)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.alpha_composite(layer)
    out.alpha_composite(im)
    return out


def place_cell(art, dx_center=None):
    """아트를 가장자리 포함 48×48 셀에 앉힌다 — 발끝을 BASELINE 에 맞춘다."""
    cell = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    bb = art.getbbox()
    if not bb:
        return cell
    art = art.crop(bb)
    x = int(round((CELL - art.width) / 2))
    y = BASELINE - art.height + 1
    cell.alpha_composite(art, (x, y))
    return cell


def main():
    breed = sys.argv[1]
    src = sys.argv[2]
    im = Image.open(src)
    im = key_green(im)
    w, h = im.size
    # 가로 투영으로 다섯 마리를 정확히 분리 (균등 분할은 다리를 자를 수 있다)
    alpha = im.split()[3]
    occ = [sum(1 for y in range(h) if alpha.getpixel((x, y)) > 0) for x in range(w)]
    runs, start = [], None
    for x, n in enumerate(occ):
        if n > 0 and start is None:
            start = x
        elif n == 0 and start is not None:
            if x - start > 8:
                runs.append((start, x - 1))
            start = None
    if start is not None:
        runs.append((start, w - 1))
    if len(runs) != FRAMES:
        # 자투리 덩어리가 섞였을 때: 폭이 가장 큰 다섯 개를 쓴다
        runs = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:FRAMES])
    frames = []
    for (x0, x1) in runs:
        f = im.crop((x0, 0, x1 + 1, h))
        bb = f.getbbox()
        frames.append(f.crop(bb) if bb else f)
    stand = frames[0]
    # 공통 배율: 서기 자세의 몸높이가 DOG_H 가 되게
    scale = DOG_H / max(1, stand.height)
    arts = [art_snap(f, scale) for f in frames]
    # 아웃라인 두른 뒤 48셀에 배치
    cells = [add_outline(place_cell(a)).transpose(Image.FLIP_LEFT_RIGHT) for a in arts]
    strip = Image.new('RGBA', (CELL * FRAMES, CELL), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        strip.alpha_composite(c, (i * CELL, 0))
    os.makedirs(OUT_DIR, exist_ok=True)
    dst = os.path.join(OUT_DIR, breed + '.png')
    strip.save(dst, optimize=True)
    print('saved', dst, strip.size, 'scale=%.3f' % scale)
    # 확인용 4배 미리보기
    prev = os.path.join(os.path.dirname(src), 'preview-' + breed + '.png')
    big = Image.new('RGBA', (CELL * FRAMES * 4, CELL * 4), (232, 240, 226, 255))
    big.alpha_composite(strip.resize((CELL * FRAMES * 4, CELL * 4), Image.NEAREST))
    big.save(prev)
    print('preview', prev)


if __name__ == '__main__':
    main()
