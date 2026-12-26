"""피클 영상(초록 배경)들 → 마을 사람 모션 컷 묶음(아틀라스 webp 1장/모션) + 메타(12-26).
모든 영상은 같은 시작 그림 규칙(사람 키 548px, 발바닥 y=653, 시작 그림 가운데 x=640)으로 만들었으니
캐릭터마다 배율 하나·바닥선 하나로 뽑는다 → 모션끼리 키·발 위치가 튀지 않는다.
사용: python3 -I video_avatar_atlas.py <spec.json> <프레임 루트(영상이름/%03d.png)> <출력 폴더>
spec: {"<c>_<set>": {"v":"영상이름","seg":[[a,b],...],"step":2,"anchor":[cut_w,anchor_x,bbox_x0,bbox_w,person_h],
                     "parts":[n_intro,n_loop,n_outro] (생략 = 전부 반복), "pp":0|1, "tip":0|1, "noworm":[from_frame]}}
출력 meta.json: key → [n, w, h, q, ax, fps, cols, [intro], [loop], [outro], pp, tips|null]"""
import sys, os, json, math, numpy as np
from PIL import Image
from scipy import ndimage as ndi
here = os.path.dirname(os.path.abspath(__file__))
code = open(os.path.join(here, 'video_walk.py')).read(); kd = code[code.index('def key('):code.index('# 1)')]
ns = {'np': np, 'Image': Image, 'ndi': ndi}; exec(kd, ns); key = ns['key']
Q = 1.2; FOOTY = 0.012; GV = 653; HSTOP = {'f': 250, 'm': 252}; PAD = 4
spec = json.load(open(sys.argv[1])); root = sys.argv[2]; out = sys.argv[3]; os.makedirs(out, exist_ok=True)
mf = os.path.join(out, 'meta.json'); META = json.load(open(mf)) if os.path.exists(mf) else {}
only = sys.argv[4].split(',') if len(sys.argv) > 4 else None

def key_soft(path):
    """초록 소품(당근 잎·물뿌리개)용: 배경색과의 거리로 투명도. 안쪽 초록은 그대로, 가장자리만 안쪽 색으로 채움"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    bg = np.median(np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3), a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)]), 0)
    d = np.sqrt(((a - bg) ** 2).sum(-1)); alpha = np.clip((d - 55) / 65, 0, 1); m = alpha > 0.5
    lb, n = ndi.label(m); sz = ndi.sum(m, lb, range(1, n + 1)); keep = np.isin(lb, 1 + np.nonzero(sz >= sz.max() * 0.015)[0]); keep = ndi.binary_fill_holes(keep)
    alpha = alpha * ndi.binary_dilation(keep, iterations=2)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    core = ndi.binary_erosion(alpha > 0.9, iterations=3)
    leafy = ndi.binary_dilation(core & (g > np.maximum(r, b) + 25), iterations=4)          # 잎·물뿌리개처럼 원래 초록인 곳
    if core.any():
        _, (iy, ix) = ndi.distance_transform_edt(~core, return_indices=True); e = ~core
        r = np.where(e, r[iy, ix], r); g = np.where(e, g[iy, ix], g); b = np.where(e, b[iy, ix], b); alpha = np.where(e, alpha ** 1.3, alpha)
    band = ndi.distance_transform_edt(alpha > 0.5) <= 5                                     # 가장자리 5px: 초록 번짐 빼기
    mx = np.maximum(r, b); g = np.where(band & ~leafy, np.minimum(g, mx), np.where(band, np.minimum(g, mx + 0.5 * np.maximum(0, g - mx)), g))
    return np.dstack([r, g, b, alpha * 255]).clip(0, 255).astype(np.uint8)

def unworm(a):
    """던진 뒤 낚싯대 끝에 매달린 분홍 지렁이·줄 지우기: 분홍색 + 몸에서 떨어진 가는 조각"""
    r, g, b, al = [a[..., i].astype(int) for i in range(4)]
    pink = (r > 150) & (r - g > 45) & (b > g - 10) & (al > 20)
    pink = ndi.binary_dilation(pink, iterations=3)
    a = a.copy(); a[pink, 3] = 0
    m = a[..., 3] > 40
    thick = ndi.binary_opening(m, structure=np.ones((5, 5)))          # 줄(1~3px)은 사라지고 낚싯대·몸은 남음
    keep = ndi.binary_dilation(thick, iterations=3) & m
    lb, n = ndi.label(keep)
    if n > 1:
        sz = ndi.sum(keep, lb, range(1, n + 1)); keep = lb == (1 + int(np.argmax(sz)))
        keep = ndi.binary_dilation(keep, iterations=2) & m
    a[~keep, 3] = 0
    return a

def tip_of(al, ax, foot):
    """낚싯대 끝: 가슴(ax, 발에서 키 55%)에서 가장 먼 픽셀(발 근처 제외)"""
    ys, xs = np.nonzero(al > 100); cy = foot - 0.55 * 300
    sel = ys < foot - 70; ys, xs = ys[sel], xs[sel]
    d = (xs - ax) ** 2 + (ys - cy) ** 2; i = int(np.argmax(d)); return xs[i], ys[i]

for k, S in spec.items():
    if only and k not in only: continue
    ch = k[0]; s = HSTOP[ch] * Q / 548
    cw, axc, bx0, bw, ph = S['anchor']; sr = 548 / ph
    ax_v = 640 - round(bw * sr) // 2 + (axc - bx0) * sr        # make_pack.py ref() 와 같은 배치
    idx = [i for a, b in S['seg'] for i in range(a, b + 1, S.get('step', 2))]
    nw = S.get('noworm')
    K = []
    for i in idx:
        a = (key_soft if S.get('soft') else key)(os.path.join(root, S['v'], f'{i:03d}.png'))
        if nw is not None and i >= nw: a = unworm(a)
        im = Image.fromarray(a, 'RGBA'); K.append(im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS))
    # 캔버스 좌표: 영상 (x,y) → ((x-ax_v)*s + AX, (y-GV)*s + FOOT)
    x0 = y0 = 1e9; x1 = y1 = -1e9
    for im in K:
        yy, xx = np.nonzero(np.asarray(im)[..., 3] > 8)
        if xx.size: x0 = min(x0, xx.min()); x1 = max(x1, xx.max()); y0 = min(y0, yy.min()); y1 = max(y1, yy.max())
    axs, gs = ax_v * s, GV * s
    y1 = max(y1, gs)
    Hc = int(math.ceil(y1 - y0)) + PAD + 1; g = round(FOOTY * Hc); Hc += g
    # 가로: 몸 기준선 양쪽 여유를 같게(뒤집어도 같은 자리)
    half = int(math.ceil(max(axs - x0, x1 - axs))) + PAD; Wc = 2 * half + 1
    ox = half - axs; oy = (Hc - 1 - g) - gs
    n = len(K); cols = max(1, min(n, int(4096 // Wc), int(math.ceil(math.sqrt(n * Hc / Wc)))))
    rows = int(math.ceil(n / cols)); atlas = Image.new('RGBA', (cols * Wc, rows * Hc), (0, 0, 0, 0))
    tips = []
    for j, im in enumerate(K):
        c = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0)); c.alpha_composite(im, (round(ox), round(oy)))
        if S.get('tip'):
            tx, ty = tip_of(np.asarray(c)[..., 3], half, Hc - 1 - g); tips += [round(tx / Wc, 4), round(ty / Hc, 4)]
        atlas.alpha_composite(c, ((j % cols) * Wc, (j // cols) * Hc))
    atlas.save(os.path.join(out, k + '.webp'), 'WEBP', quality=86, method=6)
    p = S.get('parts', [0, n, 0]); cut = [[0, p[0]], [p[0], p[0] + p[1]], [p[0] + p[1], n]]
    META[k] = [n, Wc, Hc, Q, round(half / Wc, 4), round(24 / S.get('step', 2), 2), cols, cut[0], cut[1], cut[2], S.get('pp', 0), tips or None]
    print(k, n, Wc, Hc, cols, 'kb', os.path.getsize(os.path.join(out, k + '.webp')) // 1024, flush=True)
json.dump(META, open(mf, 'w'), separators=(',', ':'))
