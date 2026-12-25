#!/usr/bin/env python3
"""구름별 정원 효과음(펠트 톤) 생성기 — 외부 음원 없이 numpy로 합성.

모든 소리를 한 파일(스프라이트)에 0.25초 무음 간격으로 이어 붙이고,
각 소리의 시작·길이를 JSON으로 적는다. 재생 코드는 그 구간만 잘라 튼다.
강아지 목소리(밥·물·쓰담·짖기 등)는 합성하지 않고 Freesound CC0 실제 녹음을 쓴다:
  python3 tools/make_dog_sfx.py <내려받기폴더> <강아지폴더>  →  d_*.wav
사용: python3 tools/make_sfx.py <출력폴더> <강아지폴더>   (출력: sfx.mp3 + sfx.json)
      python3 tools/make_sfx.py <출력폴더> demo <키,키,...>
"""
import sys, json, wave, subprocess
import numpy as np

SR = 44100
rng = np.random.default_rng(7)

def t_(sec): return np.arange(int(sec * SR)) / SR
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def env(n, att=0.004, dec=0.2, hold=0.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(att, 1e-4))
    e *= np.where(t < att + hold, 1, np.exp(-(t - att - hold) / dec))
    return e

def band_noise(sec, lo, hi, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    n = int(sec * SR)
    X = np.fft.rfft(r.normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    w = np.exp(-0.5 * (np.log(np.maximum(f, 1) / np.sqrt(lo * hi)) / (np.log(hi / lo) / 2.5)) ** 2)
    y = np.fft.irfft(X * w, n)
    return y / (np.max(np.abs(y)) + 1e-9)

def pluck(m, sec=0.5, dec=0.18, bright=0.35, att=0.003):
    """부드러운 칼림바/펠트 플럭."""
    t = t_(sec); f = hz(m); y = np.zeros_like(t)
    for k, a in ((1, 1), (2, bright), (3, bright * 0.35), (4.2, bright * 0.15)):
        y += a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (dec / (1 + 0.8 * (k - 1))))
    return y * env(len(t), att, 10)

def tok(freq=520, sec=0.09):
    """나무 톡(펠트 덮인 나무 블록)."""
    t = t_(sec)
    y = np.sin(2 * np.pi * freq * t * (1 + 0.15 * np.exp(-t / 0.01))) * np.exp(-t / 0.022)
    y += 0.25 * band_noise(sec, 800, 3000) * np.exp(-t / 0.006)
    return y

def thud(freq=110, sec=0.25, dec=0.06):
    t = t_(sec)
    return (np.sin(2 * np.pi * freq * t * (1 + 0.6 * np.exp(-t / 0.02))) * np.exp(-t / dec)
            + 0.3 * band_noise(sec, 150, 600) * np.exp(-t / 0.02))

def seq(*parts):
    """(시작초, 신호, 게인) 묶음을 섞는다."""
    parts = [(max(0.0, s), x, g) for s, x, g in parts]
    end = max(s + len(x) / SR for s, x, g in parts)
    out = np.zeros(int(end * SR) + 2)
    for s, x, g in parts:
        i = int(s * SR); out[i:i + len(x)] += x * g
    return out

def chew(n=3, gap=0.16, lo=900, hi=4000):
    parts = []
    for i in range(n):
        d = 0.07
        y = band_noise(d, lo, hi) * env(int(d * SR), 0.003, 0.018) * rng.uniform(0.7, 1)
        parts.append((i * gap + rng.uniform(-0.01, 0.01), y, 1))
    return seq(*parts)

def lap(n=4, gap=0.17):
    parts = []
    for i in range(n):
        d = 0.09; t = t_(d)
        f0 = rng.uniform(650, 800)
        y = np.sin(2 * np.pi * (f0 + 900 * t / d) * t) * np.exp(-((t - 0.035) / 0.018) ** 2)
        y += 0.4 * band_noise(d, 1500, 5000) * np.exp(-((t - 0.04) / 0.015) ** 2)
        parts.append((i * gap, y, 0.8))
    return seq(*parts)

def rustle(sec=0.5, lo=1500, hi=6000, strokes=2):
    t = t_(sec)
    e = np.zeros_like(t)
    for k in range(strokes):
        c = (k + 0.5) * sec / strokes
        e += np.exp(-((t - c) / (sec / strokes / 3.2)) ** 2)
    return band_noise(sec, lo, hi) * e * 0.6

def whoosh(sec=0.35, lo=400, hi=2500):
    t = t_(sec)
    return band_noise(sec, lo, hi) * np.sin(np.pi * t / sec) ** 2

def plop(freq=420, sec=0.18):
    t = t_(sec)
    f = freq * (1 + 1.2 * np.exp(-t / 0.015))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045) * env(len(t), 0.002, 10)

def splash(sec=0.45):
    t = t_(sec)
    return band_noise(sec, 900, 7000) * np.exp(-t / 0.09) * env(len(t), 0.006, 10)

def chime(notes, gap=0.09, dec=0.35, gain=1.0):
    return seq(*[(i * gap, pluck(m, dec * 3, dec, 0.5), gain) for i, m in enumerate(notes)])

def step(seed):
    d = 0.08; t = t_(d)
    return band_noise(d, 250, 1400, seed) * np.exp(-t / 0.018) * env(len(t), 0.004, 10)

def snore():
    d = 1.4; t = t_(d)
    return band_noise(d, 200, 900) * np.sin(np.pi * t / d) ** 2 * 0.5

SFX = {
    # ── 터치·화면 ──
    'tap':      lambda: tok(560),
    'open':     lambda: seq((0, pluck(76, .4, .12, .3), .8), (.06, pluck(83, .4, .14, .3), .7)),
    'close':    lambda: seq((0, pluck(83, .4, .1, .3), .6), (.06, pluck(76, .4, .12, .3), .6)),
    'toggle':   lambda: seq((0, tok(700), .7), (.05, tok(900), .5)),
    'nope':     lambda: seq((0, pluck(57, .35, .08, .15), .9), (.11, pluck(56, .35, .1, .15), .9)),
    # ── 보상 ──
    'coin':     lambda: chime([88, 95], .07, .25, .7),
    'buy':      lambda: seq((0, rustle(.18, 2500, 7000, 1), .5), (.1, chime([84, 91, 96], .06, .22, .6), 1)),
    'levelup':  lambda: chime([72, 76, 79, 84, 88], .09, .4, .65),
    'firstfind':lambda: seq((0, chime([91, 96, 100], .05, .3, .45), 1), (.18, chime([96, 103], .06, .3, .35), 1)),
    'like':     lambda: seq((0, plop(600, .12), .6), (.05, pluck(88, .4, .15, .3), .5)),
    # ── 사람 ──
    'step1':    lambda: step(11),
    'step2':    lambda: step(12),
    'dig':      lambda: seq((0, band_noise(.22, 200, 1200) * env(int(.22 * SR), .02, .07), 1), (.05, thud(90, .2), .6)),
    'plant':    lambda: seq((0, band_noise(.12, 300, 1500) * env(int(.12 * SR), .005, .03), .6), (.08, plop(520, .14), .7)),
    'water':    lambda: seq(*[(i * .07 + rng.uniform(0, .03), plop(rng.uniform(700, 1100), .1), .35) for i in range(9)],
                            (0, band_noise(.8, 1200, 5000) * np.sin(np.pi * t_(.8) / .8) ** 2, .25)),
    'harvest':  lambda: seq((0, rustle(.25, 1200, 5000, 1), .7), (.15, plop(380, .16), .9), (.22, pluck(84, .4, .15, .3), .4)),
    'cast':     lambda: seq((0, whoosh(.32, 600, 3500), .8), (.42, plop(300, .2), .9), (.42, splash(.25), .25)),
    'bite':     lambda: seq((0, plop(700, .1), .7), (.13, plop(760, .1), .6)),
    'catch':    lambda: seq((0, splash(.5), .7), (.12, chime([79, 84, 88], .07, .3, .6), 1)),
    'miss':     lambda: seq((0, splash(.3), .4), (.1, pluck(67, .5, .15, .2), .6), (.25, pluck(62, .6, .2, .2), .6)),
    'worm':     lambda: seq((0, rustle(.2, 600, 2500, 1), .6), (.12, pluck(81, .4, .12, .3), .5)),
    'warp':     lambda: seq((0, whoosh(.6, 500, 4000), .7), (.35, chime([84, 88, 91], .06, .3, .45), 1)),
    # ── 강아지 ──
    'ball':     lambda: seq((0, thud(220, .2, .05), .8), (.28, thud(240, .18, .045), .5), (.48, thud(250, .15, .04), .3)),
    'sit':      lambda: seq((0, rustle(.18, 800, 3000, 1), .5), (.08, thud(140, .2, .05), .5)),
    'lie':      lambda: seq((0, rustle(.3, 700, 2500, 1), .5), (.15, thud(110, .25, .07), .5)),
    # ── 방 ──
    'place':    lambda: seq((0, thud(160, .25, .06), .7), (.03, tok(420), .3)),
    'memorial': lambda: seq((0, pluck(72, 2.0, .8, .25), .5), (0, pluck(79, 2.0, .9, .2), .35), (.12, pluck(88, 1.6, .6, .2), .25)),
    'letter':   lambda: seq((0, rustle(.35, 2000, 7000, 2), .7), (.25, tok(480), .4)),
    'diary':    lambda: seq(*[(i * .09 + rng.uniform(0, .02), band_noise(.06, 2500, 8000) * env(int(.06 * SR), .01, .015), .35) for i in range(6)]),
}

LABEL = {'tap': '버튼·칩 누르기', 'open': '창 열기', 'close': '창 닫기', 'toggle': '켜고 끄기(낮밤 등)', 'nope': '안 돼요 알림',
         'coin': '발도장 받기', 'buy': '상점 구매', 'levelup': '레벨업', 'firstfind': '도감 첫 등록', 'like': '좋아요',
         'step1': '발소리 1', 'step2': '발소리 2', 'dig': '땅파기', 'plant': '씨앗 심기', 'water': '물 주기', 'harvest': '수확',
         'cast': '낚싯대 던지기', 'bite': '입질', 'catch': '낚음', 'miss': '놓침', 'worm': '지렁이 찾음', 'warp': '바로 이동',
         'eat': '밥 먹기', 'drink': '물 마시기', 'ball': '공 튀기기', 'fetch': '물고 오기', 'bone': '뼈다귀 씹기', 'pet': '쓰담',
         'snack': '간식', 'sit': '앉기', 'lie': '엎드리기', 'sleep': '잠', 'belly': '배 보이기', 'sniff': '킁킁',
         'place': '물건 놓기', 'memorial': '추모함 칸 채우기', 'letter': '편지·우편함', 'diary': '일기 쓰기'}

def norm(y, peak):
    y = y - np.mean(y)
    fade = min(len(y), int(0.01 * SR)); y[-fade:] *= np.linspace(1, 0, fade)
    return y / (np.max(np.abs(y)) + 1e-9) * peak

PEAK = {'step1': .35, 'step2': .35, 'tap': .45, 'toggle': .45, 'open': .5, 'close': .45, 'sniff': .45}

def write(path, y):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())

DOG = {}
def load_dogs(d):
    import glob, os
    for p in sorted(glob.glob(d + '/d_*.wav')):
        with wave.open(p) as w:
            DOG[os.path.basename(p)[:-4]] = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32767 * 0.9

def build(names, gap):
    out = [np.zeros(int(gap * SR))]; pos = gap; table = {}
    for k in names:
        y = DOG[k] if k in DOG else norm(SFX[k](), PEAK.get(k, .7))
        table[k] = [round(pos, 4), round(len(y) / SR, 4)]
        out += [y, np.zeros(int(gap * SR))]; pos += len(y) / SR + gap
    return np.concatenate(out), table

if __name__ == '__main__':
    outdir = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'demo':
        names = sys.argv[3].split(',')
        y, table = build(names, 0.9)
        write(f'{outdir}/sfx_demo.wav', y)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{outdir}/sfx_demo.wav', '-ac', '1', '-b:a', '96k', f'{outdir}/sfx_demo.mp3'], check=True)
        for i, k in enumerate(names, 1): print(i, LABEL[k], f'{table[k][0]:.1f}s')
    else:
        load_dogs(sys.argv[2])
        y, table = build(list(SFX) + list(DOG), 0.25)
        write(f'{outdir}/sfx.wav', y)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{outdir}/sfx.wav', '-ac', '1', '-b:a', '64k', f'{outdir}/sfx.mp3'], check=True)
        json.dump(table, open(f'{outdir}/sfx.json', 'w'), ensure_ascii=False)
        print(len(table), 'sounds', f'{len(y)/SR:.1f}s')
