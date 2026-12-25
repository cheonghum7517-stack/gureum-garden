#!/usr/bin/env python3
"""강아지 효과음 잘라내기 — Freesound CC0 녹음(출처: tools/dog_src/SOURCES.md)에서 동작에 맞는 구간만.
사용: python3 tools/make_dog_sfx.py <내려받기폴더> <출력폴더>
  내려받기폴더에 <키>.mp3(Freesound 미리듣기 hq mp3)가 없으면 받아 온다. 출력폴더에 d_*.wav 를 쓴다.
  그 다음 python3 tools/make_sfx.py <출력폴더> 가 이 wav들을 효과음 묶음에 같이 넣는다.
"""
import sys, os, subprocess, urllib.request, wave
import numpy as np
SR=44100
SRC={  # 키: Freesound 미리듣기 주소 (전부 CC0 1.0, 2026-12-25 페이지에서 확인)
 'eat2':'https://cdn.freesound.org/previews/725/725619_3200333-hq.mp3',
 'drink':'https://cdn.freesound.org/previews/483/483696_9961300-hq.mp3',
 'whine':'https://cdn.freesound.org/previews/427/427127_8343580-hq.mp3',
 'barksm':'https://cdn.freesound.org/previews/608/608732_8729843-hq.mp3',
 'barkbig':'https://cdn.freesound.org/previews/420/420449_2402876-hq.mp3',
 'pant':'https://cdn.freesound.org/previews/724/724909_12501326-hq.mp3',
 'bone':'https://cdn.freesound.org/previews/260/260880_325907-hq.mp3',
 'happy':'https://cdn.freesound.org/previews/690/690183_630102-hq.mp3',
 'sleep':'https://cdn.freesound.org/previews/560/560058_12494634-hq.mp3',
 'sniff':'https://cdn.freesound.org/previews/528/528939_3302313-hq.mp3',
}
CUTS={  # 효과음 키: (원본, 시작초, 길이, 목표 RMS dB, 'win'=그대로 | 'onset'=그 뒤 첫 소리부터)
 'd_eat':   ('eat2', 5.6, 1.5, -24, 'win'),
 'd_drink': ('drink', 0.5, 2.0, -24, 'win'),
 'd_pet':   ('whine', 0.0, 1.7, -24, 'win'),
 'd_bark':  ('barksm', 6.0, .42, -20, 'onset'),   # 소형견 "왕" (사용자 12-25: 우리 아이들은 전부 소형견 목소리)
 'd_pant':  ('pant', 0.5, 1.5, -27, 'win'),
 'd_bone':  ('bone', 10.6, 1.6, -25, 'win'),
 'd_happy': ('happy', 4.9, 1.5, -21, 'win'),
 'd_sleep': ('sleep', 0.0, 1.7, -28, 'win'),
 'd_sniff': ('sniff', 0.35, 1.05, -27, 'win'),
}
NOISY=('d_eat','d_drink','d_bone','d_pant','d_sniff')   # 낮은 웅웅거림이 큰 녹음은 더 높게 깎는다

def load(path,hp):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(SR),
        '-af',f'highpass=f={hp},highpass=f={hp},lowpass=f=10000','-f','f32le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.float32).astype(np.float64)
def first_onset(x,t0,rel_db=-14):
    h=int(.01*SR); n=len(x)//h; e=np.sqrt((x[:n*h].reshape(n,h)**2).mean(1)); i0=int(t0*SR/h); seg=e[i0:]
    return (i0+int(np.argmax(seg>seg.max()*10**(rel_db/20))))*h/SR
def shape(y,fi=.012,fo=.06):
    a=int(fi*SR);b=int(fo*SR);y=y.copy();y[:a]*=np.linspace(0,1,a);y[-b:]*=np.linspace(1,0,b);return y
def norm(y,rms_db,peak=.8):
    y=y*(10**(rms_db/20)/(np.sqrt(np.mean(y**2))+1e-9)); p=np.max(np.abs(y))
    if p>peak: y=np.tanh(y/peak*1.2)/np.tanh(1.2)*peak if p>peak*1.6 else y*peak/p
    return y
if __name__=='__main__':
    dl,out=sys.argv[1],sys.argv[2]; os.makedirs(dl,exist_ok=True); os.makedirs(out,exist_ok=True)
    for k,u in SRC.items():
        p=f'{dl}/{k}.mp3'
        if not os.path.exists(p): urllib.request.urlretrieve(u,p)
    for k,(src,t,L,r,mode) in CUTS.items():
        x=load(f'{dl}/{src}.mp3',160 if k in NOISY else 90)
        if mode=='onset': t=max(0,first_onset(x,t)-.02)
        y=norm(shape(x[int(t*SR):int((t+L)*SR)]),r)
        with wave.open(f'{out}/{k}.wav','wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes())
        print(k,src,f'{t:.2f}s',f'{len(y)/SR:.2f}s')
