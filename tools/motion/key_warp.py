"""모션 키 컷(2~4장)을 12~16프레임 루프로 늘린다.
각 키 컷을 여러 장으로 나누고, 루프 전체에 이어지는 숨쉬기·머리 까딱임을 부위별 부드러운 변형으로 넣는다.
(그림을 섞지 않으므로 유령 눈·번짐이 없다. 키 컷이 바뀌는 순간은 원래 그림 그대로.)
사용: python3 -I key_warp.py <assets/room3d 폴더> <출력 폴더> [그룹 ...]   (--debug 로 머리 영역 확인 시트)"""
import sys, os, math, json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, label, center_of_mass

# 그룹: keys=원본 키 컷, slots=재생 순서(키 번호), sub=키 한 칸당 프레임 수,
#        breath/head=흔들림 크기, protect=머리 변형을 막을 아래쪽 y(그릇·뼈 등 소품 보호)
GROUPS = {
  'eat':   dict(keys=['eat1n','eat2n','eat3n'],       slots=[0,1,2,1], sub=4, breath=0.010, nod=1.4, tilt=1.6, protect=196),
  'drink': dict(keys=['water1n','water2n','water3n'], slots=[0,1,2,1], sub=4, breath=0.010, nod=1.4, tilt=1.6, protect=196),
  'chew':  dict(keys=['bone1','bone2','bone3'],       slots=[0,1,2,1], sub=4, breath=0.010, nod=1.0, tilt=1.8, protect=168),
  'play':  dict(keys=['ball1','ball2','ball3'],       slots=[0,1,2,1], sub=4, breath=0.010, nod=1.0, tilt=2.0, protect=160),
  'pet':   dict(keys=['pet1','pet2'],                 slots=[0,1],     sub=7, breath=0.012, nod=1.0, tilt=2.2, protect=999),
  'belly': dict(keys=['belly1','belly2','belly3','belly4'], slots=[0,1,2,3,2,1], sub=2, breath=0.014, nod=0.8, tilt=2.0, protect=999),
  'lie':   dict(keys=['lie1','lie2','lie3','lie4'],   slots=[0,1,2,3,2,1], sub=2, breath=0.014, nod=0.6, tilt=1.2, protect=999),
  'sleep': dict(keys=['lie3','lie4'],                 slots=[0,1],     sub=7, breath=0.020, nod=0.5, tilt=0.6, protect=999),
  'idleq': dict(keys=['idle1','idle2','idle3','idle4','idle5','idle6'], slots=[0,1,2,3,4,5], sub=2, breath=0.010, nod=0.8, tilt=1.6, protect=999),
  'carry': dict(keys=['carry1','carry2','carry3'],    slots=[0,1,2],   sub=4, breath=0.010, nod=1.0, tilt=1.4, protect=999),
}
# 머리(눈 사이 중심) 수동 보정 — 자동 검출이 입·코를 눈으로 잡는 컷
HEAD_FIX = {}

def smooth(d, r0, r1):
    t = np.clip((r1 - d) / (r1 - r0), 0, 1)
    return t * t * (3 - 2 * t)

def load(path):
    im = np.asarray(Image.open(path).convert('RGBA')).astype(np.float64) / 255.0
    a = im[..., 3:4]
    return np.concatenate([im[..., :3] * a, a], axis=2)

def find_head(pre, name):
    if name in HEAD_FIX: return HEAD_FIX[name]
    a = pre[..., 3]; L = pre[..., :3].mean(2) / np.maximum(a, 1e-4)
    dark = (L < 0.22) & (a > 0.8)
    lab, k = label(dark)
    sizes = np.bincount(lab.ravel())[1:]
    idx = np.argsort(-sizes)[:2] + 1
    if len(idx) < 2: idx = np.array([idx[0], idx[0]])   # 고개 숙인 컷은 눈·코가 한 덩어리로만 잡힐 때가 있다
    (y1, x1), (y2, x2) = [center_of_mass(dark, lab, i) for i in idx]
    d = max(30.0, math.hypot(x2 - x1, y2 - y1))
    return ((x1 + x2) / 2, (y1 + y2) / 2 + 0.15 * d, d)

def ground_y(pre):
    ys = np.where(pre[..., 3].max(1) > 0.1)[0]
    return float(ys.max())

def rot_src(px, py, c, th, t=(0.0, 0.0)):
    dx, dy = px - c[0] - t[0], py - c[1] - t[1]
    ct, st = math.cos(-th), math.sin(-th)
    return ct * dx - st * dy + c[0], st * dx + ct * dy + c[1]

def warp(pre, head, gnd, g, ph):
    H, W = pre.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    cx, cy, d = head
    breath = math.sin(ph)
    sy = 1 + g['breath'] * breath
    w_body = np.clip((gnd - 14 - yy) / 22, 0, 1)                  # 발·바닥 닿는 줄은 고정
    by = gnd + (yy - gnd) / sy
    sx_, sy_ = xx.copy(), yy + w_body * (by - yy)
    w_head = smooth(np.hypot(xx - cx, yy - cy), 1.15 * d, 1.6 * d)
    w_head *= np.clip((g['protect'] - yy) / 12, 0, 1)             # 소품 보호
    neck = (cx + 0.35 * d, cy + 1.5 * d)
    th = math.radians(g['tilt']) * math.sin(ph + 0.7)
    hx, hy = rot_src(sx_, sy_, neck, th, (0.0, -g['nod'] * math.sin(2 * ph)))
    sx_ = sx_ + w_head * (hx - sx_); sy_ = sy_ + w_head * (hy - sy_)
    ch = [map_coordinates(pre[..., c], [sy_, sx_], order=3, mode='constant', cval=0.0) for c in range(4)]
    o = np.clip(np.stack(ch, axis=2), 0, 1)
    al = o[..., 3:4]
    rgb = np.where(al > 1e-4, o[..., :3] / np.maximum(al, 1e-4), 0)
    return np.concatenate([np.clip(rgb, 0, 1), al], axis=2)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    debug = '--debug' in sys.argv
    src, out = args[0], args[1]
    groups = args[2:] or list(GROUPS)
    os.makedirs(out, exist_ok=True)
    meta = {}
    for gname in groups:
        g = GROUPS[gname]
        pres = [load(os.path.join(src, f'mot_{k}.webp')) for k in g['keys']]
        heads = [find_head(p, k) for p, k in zip(pres, g['keys'])]
        gnds = [ground_y(p) for p in pres]
        if debug:
            for p, k, h in zip(pres, g['keys'], heads):
                img = Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8), 'RGBA')
                dr = ImageDraw.Draw(img); cx, cy, d = h
                for r in (1.15 * d, 1.6 * d): dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 0, 0, 255))
                dr.line([0, g['protect'], img.width, g['protect']], fill=(0, 0, 255, 255))
                img.save(os.path.join(out, f'dbg_{gname}_{k}.png'))
            continue
        N = len(g['slots']) * g['sub']
        names = []; keyfr = {}
        for si, ki in enumerate(g['slots']):
            for s in range(g['sub']):
                j = si * g['sub'] + s
                res = warp(pres[ki], heads[ki], gnds[ki], g, 2 * math.pi * j / N)
                n = f'{gname}_s{j+1:02d}'
                Image.fromarray((res * 255 + 0.5).astype(np.uint8), 'RGBA').save(
                    os.path.join(out, f'mot_{n}.webp'), 'WEBP', quality=88, method=6)
                names.append(n)
                keyfr.setdefault(ki, list(range(j, j + g['sub'])))
        meta[gname] = dict(names=names, sub=g['sub'], keys=[keyfr[i] for i in range(len(g['keys']))], base=g['keys'][0])
        print(gname, N, 'frames')
    if meta:
        with open(os.path.join(out, 'meta.json'), 'w') as f: json.dump(meta, f)

if __name__ == '__main__':
    main()
