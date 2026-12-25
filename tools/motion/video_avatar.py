"""피클 영상(초록 배경)에서 마을 사람 작업 모션 컷 뽑기(12-25, 밭일).
영상 1번 프레임 = 마을에서 멈췄을 때 컷(avatar_<c>_side<n>)과 같은 그림이라고 보고, 그 컷과 키·발 위치·몸 가운데가
똑같이 겹치게 배율을 정한다. 모든 프레임은 같은 배율·같은 캔버스(발 바닥선 고정)라 컷 사이 크기가 튀지 않는다.
사용: python3 -I video_avatar.py <프레임 폴더(ffmpeg %03d.png)> <f|m> <이름(plant 등)> <출력 폴더> <intro> <loop> <outro>
  각 구간 = '시작-끝:간격' (프레임 번호 1부터, 끝 포함) 또는 '-'(없음). 예: 1-72:2  -  -
출력 = <c>_<이름>01.webp ... + meta.json 의 "<c>_<이름>" 항목
  {n, w, h, q, ax, fps, intro:[a,b], loop:[a,b], outro:[a,b]} (a·b = 컷 번호 0부터, b는 안 포함)
마을(index.html) 쪽: 키 = CHARS[c].h * h/(q*256), 몸 가운데 = 캔버스 ax 비율, 바닥 여백 = 캔버스 높이의 1.2%(standCard footY와 같음)."""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
here = os.path.dirname(os.path.abspath(__file__))
code = open(os.path.join(here, 'video_walk.py')).read(); kd = code[code.index('def key('):code.index('# 1)')]
ns = {'np': np, 'Image': Image, 'ndi': ndi}; exec(kd, ns); key = ns['key']

STOP = {'f': 'avatar_f_side3', 'm': 'avatar_m_side6'}     # index.html STOP_FRAME(side) 와 같은 컷
Q = 1.2                                                   # 멈춤 컷(키 약 250px)보다 1.2배 = 키 약 300px(땅파기·낚시 그림과 비슷한 해상도)
FOOTY = 0.012

src, ch, name, out = sys.argv[1:5]
def rng(s):
    if s == '-': return []
    a, _, st = s.partition(':'); lo, hi = map(int, a.split('-')); return list(range(lo, hi + 1, int(st or 1)))
parts = [rng(s) for s in sys.argv[5:8]]
step = next((int(s.partition(':')[2] or 1) for s in sys.argv[5:8] if s != '-'), 1)

repo = os.path.abspath(os.path.join(here, '..', '..'))
st = np.asarray(Image.open(os.path.join(repo, 'assets/village', STOP[ch] + '.webp')).convert('RGBA'))
ys, xs = np.nonzero(st[..., 3] > 128); Ws = st.shape[1]
s_top, s_bot, s_left = ys.min(), ys.max(), xs.min(); s_h = s_bot - s_top + 1

a0 = key(os.path.join(src, '001.png')); ys, xs = np.nonzero(a0[..., 3] > 128)
v_top, v_bot, v_left = ys.min(), ys.max(), xs.min(); v_h = v_bot - v_top + 1
s = s_h * Q / v_h                                         # 영상 px → 캔버스 px
cx_v = v_left + (Ws / 2 - s_left) * v_h / s_h             # 멈춤 컷 캔버스 가운데를 영상 좌표로

idx = [i for p in parts for i in p]
K = []
for i in idx:
    k = Image.fromarray(key(os.path.join(src, f'{i:03d}.png')), 'RGBA')
    K.append(k.resize((round(k.width * s), round(k.height * s)), Image.LANCZOS))
foot = v_bot * s                                          # 1번 프레임 발바닥(리사이즈 좌표) = 바닥선, 모든 컷 고정
x0 = y0 = 1e9; x1 = y1 = -1e9
for im in K:
    yy, xx = np.nonzero(np.asarray(im)[..., 3] > 8)
    if xx.size: x0 = min(x0, xx.min()); x1 = max(x1, xx.max()); y0 = min(y0, yy.min()); y1 = max(y1, yy.max())
y1 = max(y1, foot)
pad = 3
Hc = int(np.ceil(y1 - y0)) + pad + 1
g = round(FOOTY * Hc); Hc += g                            # 바닥 아래 여백 = 캔버스 높이의 1.2%
ox = pad - x0; oy = (Hc - 1 - g) - foot
Wc = int(np.ceil(x1 - x0)) + 2 * pad + 1
os.makedirs(out, exist_ok=True)
for j, im in enumerate(K):
    c = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0)); c.alpha_composite(im, (round(ox), round(oy)))
    c.save(os.path.join(out, f'{ch}_{name}{j + 1:02d}.webp'), 'WEBP', quality=90, method=6)
cuts, n = [], 0
for p in parts: cuts.append([n, n + len(p)]); n += len(p)
mf = os.path.join(out, 'meta.json'); M = json.load(open(mf)) if os.path.exists(mf) else {}
M[f'{ch}_{name}'] = {'n': n, 'w': Wc, 'h': Hc, 'q': Q, 'ax': round((cx_v * s + ox) / Wc, 4), 'fps': round(24 / step, 2),
                     'intro': cuts[0], 'loop': cuts[1], 'outro': cuts[2]}
json.dump(M, open(mf, 'w'), ensure_ascii=False, indent=1)
print(f'{ch}_{name}', M[f'{ch}_{name}'])
