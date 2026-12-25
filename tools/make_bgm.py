#!/usr/bin/env python3
"""구름마을 배경음악(잔잔한 펠트 피아노 + 따뜻한 패드) 생성기.

외부 음원·샘플 없이 numpy로 소리를 직접 합성한다(저작권 걱정 없음).
곡 전체를 '고리(circular)'로 만들어 끝과 처음이 이어지게 한다:
음 꼬리와 잔향이 끝을 넘으면 처음으로 감아 넣는다.

출력: <out>.wav(고리 1바퀴), <out>.mp3(고리 + 앞 2초를 뒤에 덧붙임 → 재생 코드가
loopStart=0.5, loopEnd=0.5+LOOP_SEC 로 돌리면 디코더 앞 공백과 상관없이 이음매가 없다)
사용: python3 tools/make_bgm.py /tmp/bgm/village_bgm
"""
import sys, subprocess, wave
import numpy as np

SR = 44100
BPM = 70
BEAT = 60.0 / BPM
BARS = 24                      # A 8마디(멜로디) · B 8마디(변주) · C 8마디(멜로디 없이 쉼)
LOOP_SEC = BARS * 4 * BEAT
N = int(round(LOOP_SEC * SR))
rng = np.random.default_rng(20261225)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

L = np.zeros(N); R = np.zeros(N)

def add(sig, start_sec, pan=0.0, gain=1.0):
    """sig를 start_sec에 고리로 더한다. pan -1(왼)~1(오)."""
    i0 = int(round(start_sec * SR)) % N
    n = len(sig)
    idx = (np.arange(n) + i0) % N
    gl = np.cos((pan + 1) * np.pi / 4) * gain
    gr = np.sin((pan + 1) * np.pi / 4) * gain
    np.add.at(L, idx, sig * gl)
    np.add.at(R, idx, sig * gr)

def env_ar(n, att, rel_start, rel):
    t = np.arange(n) / SR
    e = np.ones(n)
    a = t < att
    e[a] = 0.5 - 0.5 * np.cos(np.pi * t[a] / att)
    r = t >= rel_start
    e[r] *= np.exp(-(t[r] - rel_start) / rel)
    return e

def felt_piano(m, dur, vel):
    """부드러운 펠트 피아노: 배음 몇 개, 높은 배음일수록 빨리 사라짐, 살짝 늦은 어택."""
    f = hz(m)
    rel = 0.45
    total = dur + rel * 6
    n = int(total * SR)
    t = np.arange(n) / SR
    tau1 = 2.8 * (261.6 / f) ** 0.35        # 낮은 음일수록 길게 울림
    out = np.zeros(n)
    bright = 0.95 - 0.5 * vel
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + 0.00035 * k * k)
        if fk > 9000: break
        ak = (1 / k ** 1.5) * np.exp(-(k - 1) * bright)
        tk = tau1 / (1 + 0.7 * (k - 1))
        ph = rng.uniform(0, 2 * np.pi)
        # 아주 약한 맥놀이(두 줄)로 살아 있는 소리
        out += ak * np.exp(-t / tk) * (np.sin(2 * np.pi * fk * t + ph) +
                                      0.6 * np.sin(2 * np.pi * fk * 1.0009 * t + ph))
    out *= env_ar(n, 0.009, dur, rel)
    return out * vel / 1.6

def bell(m, vel):
    f = hz(m)
    n = int(3.2 * SR); t = np.arange(n) / SR
    out = (np.sin(2*np.pi*f*t) * np.exp(-t/1.6) +
           0.22 * np.sin(2*np.pi*f*2.76*t) * np.exp(-t/0.45) +
           0.08 * np.sin(2*np.pi*f*5.40*t) * np.exp(-t/0.22))
    return out * env_ar(n, 0.004, 3.0, 0.1) * vel

def soft_bass(m, dur, vel):
    f = hz(m)
    n = int((dur + 1.5) * SR); t = np.arange(n) / SR
    out = np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t) * np.exp(-t/0.8)
    return out * env_ar(n, 0.06, dur, 0.5) * np.exp(-t/4.0) * vel

def pad_note(m, start, dur, gain, pan):
    """따뜻한 패드: 살짝 어긋난 톱니파 3겹(배음 제한) — 나중에 전체 저역통과로 더 둥글게."""
    f = hz(m)
    att, rel = 1.6, 2.2
    n = int((dur + rel * 3) * SR); t = np.arange(n) / SR
    for ch_pan, det in ((-0.6, -0.004), (0.6, 0.004), (0.0, 0.0)):
        s = np.zeros(n)
        for k in range(1, 7):
            s += np.sin(2*np.pi*f*(1+det)*k*t + rng.uniform(0, 6.28)) / k * np.exp(-(k-1)*0.55)
        lfo = 1 + 0.08*np.sin(2*np.pi*0.13*t + rng.uniform(0, 6.28))
        e = env_ar(n, att, dur, rel)
        add(s * e * lfo, start, pan=np.clip(pan + ch_pan, -1, 1), gain=gain / 3)

# ── 화성: F장조, 2마디씩  Fmaj9 → Am7 → Dm9 → B♭maj7 ──────────────────────────
CHORDS = [
    dict(bass=41, arp=[53, 60, 67, 69, 72], pad=[53, 57, 60, 64]),   # Fmaj9
    dict(bass=45, arp=[57, 64, 67, 72, 76], pad=[52, 57, 60, 67]),   # Am7
    dict(bass=38, arp=[50, 57, 64, 65, 69], pad=[50, 53, 57, 64]),   # Dm9
    dict(bass=46, arp=[58, 62, 65, 69, 72], pad=[50, 53, 57, 62]),   # B♭maj7
]
PAT = [[0, 2, 3, 4, 3, 2, 1, 2], [0, 2, 4, 3, 2, 1, 2, 3]]

# 멜로디 (박, MIDI, 길이박) — 8마디(32박) 기준
MEL_A = [(0,81,2),(2,79,1),(3,77,1),(4,84,3),(7,81,1),
         (8,79,2),(10,76,1),(11,79,1),(12,81,4),
         (16,77,2),(18,76,1),(19,74,1),(20,81,3),(23,79,1),
         (24,77,2),(26,74,1),(27,72,1),(28,74,4)]
MEL_B = [(0,84,1.5),(1.5,81,0.5),(2,79,2),(4,81,4),
         (8,79,1),(9,81,1),(10,84,2),(12,88,2),(14,86,2),
         (16,84,3),(19,81,1),(20,79,2),(22,77,2),
         (24,81,3),(27,79,1),(28,77,4)]
TWINKLE_C = [(2,84),(6.5,81),(11,88),(14.5,84),(18,86),(21.5,81),(26,84),(29.5,89)]

def hum(): return rng.normal(0, 0.006)   # 사람 손 같은 아주 작은 박자 흔들림

for bar in range(BARS):
    sec = bar // 8                      # 0=A 1=B 2=C
    ch = CHORDS[(bar // 2) % 4]
    t0 = bar * 4 * BEAT
    arp_vel = [0.42, 0.40, 0.30][sec]
    # 왼손 펼침화음(8분음표), C구간은 4분음표만
    for i, idx in enumerate(PAT[bar % 2]):
        if sec == 2 and i % 2: continue
        v = arp_vel * (1.0 if i % 4 == 0 else 0.78) * rng.uniform(0.9, 1.05)
        add(felt_piano(ch['arp'][idx], BEAT * 1.6, v), t0 + i * BEAT / 2 + hum(),
            pan=-0.15 + 0.06 * idx, gain=0.9)
    if bar % 2 == 0:
        add(soft_bass(ch['bass'], 8 * BEAT, 0.55), t0, gain=0.42)
        for j, pm in enumerate(ch['pad']):
            pad_note(pm, t0, 8 * BEAT, [0.10, 0.10, 0.13][sec], pan=-0.3 + 0.2 * j)

for s, mel in ((0, MEL_A), (1, MEL_B)):
    base = s * 8 * 4 * BEAT
    for b, m, d in mel:
        v = rng.uniform(0.55, 0.65)
        add(felt_piano(m, d * BEAT * 0.95, v), base + b * BEAT + hum(), pan=0.12, gain=1.0)
base = 2 * 8 * 4 * BEAT
for b, m in TWINKLE_C:
    add(bell(m, 0.16), base + b * BEAT + hum(), pan=rng.uniform(-0.4, 0.4))

# ── 고리 잔향(FFT 원형 컨볼루션) + 톤 다듬기 ───────────────────────────────────
F = np.fft.rfftfreq(N, 1 / SR)
def ir(seed):
    r = np.random.default_rng(seed)
    n = int(3.2 * SR); t = np.arange(n) / SR
    h = r.normal(0, 1, n) * np.exp(-6.9 * t / 2.6)
    h[: int(0.022 * SR)] = 0           # 앞 지연
    full = np.zeros(N); full[:n] = h
    H = np.fft.rfft(full) * (1 / (1 + (F / 4500) ** 2))   # 잔향은 더 어둡게
    return H / np.sqrt(np.sum(h ** 2))
tone = 1 / np.sqrt(1 + (F / 9000) ** 4) * (1 / np.sqrt(1 + (40 / np.maximum(F, 1)) ** 4))
XL, XR = np.fft.rfft(L), np.fft.rfft(R)
HL, HR = ir(1), ir(2)
wet = 0.30
YL = (XL * (1 - wet) + (0.7 * XL + 0.3 * XR) * HL * wet * 1.6) * tone
YR = (XR * (1 - wet) + (0.7 * XR + 0.3 * XL) * HR * wet * 1.6) * tone
yl, yr = np.fft.irfft(YL, N), np.fft.irfft(YR, N)
st = np.stack([yl, yr], 1)
st *= 0.85 / np.max(np.abs(st))          # 최고점 약 -1.4 dBFS

def write_wav(path, x):
    x16 = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x16.tobytes())

out = sys.argv[1] if len(sys.argv) > 1 else 'village_bgm'
write_wav(out + '.wav', st)
ext = np.concatenate([st, st[: 2 * SR]])
write_wav(out + '_ext.wav', ext)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', out + '_ext.wav',
                '-c:a', 'libmp3lame', '-b:a', '96k', out + '.mp3'], check=True)
print(f'LOOP_SEC={LOOP_SEC:.6f} samples={N}')
