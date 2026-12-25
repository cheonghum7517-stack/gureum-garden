# 강아지 효과음 원본 (전부 Freesound, CC0 1.0 퍼블릭 도메인)

2026-12-25 각 소리 페이지에서 라이선스 'Creative Commons 0'(creativecommons.org/publicdomain/zero/1.0) 직접 확인.

| 쓰임 | Freesound 번호 | 올린 사람 | 페이지 |
|---|---|---|---|
| eat | 860329 | artemditkovsky | https://freesound.org/people/artemditkovsky/sounds/860329/ |
| eat2 | 725619 | aisselles | https://freesound.org/people/aisselles/sounds/725619/ |
| drink | 483696 | Joao_Janz | https://freesound.org/people/Joao_Janz/sounds/483696/ |
| drink2 | 580880 | SergioJbs | https://freesound.org/people/SergioJbs/sounds/580880/ |
| sniff | 528939 | fthgurdy | https://freesound.org/people/fthgurdy/sounds/528939/ |
| sniff2 | 427169 | Caap | https://freesound.org/people/Caap/sounds/427169/ |
| sleep | 560058 | Isaroru | https://freesound.org/people/Isaroru/sounds/560058/ |
| sleep2 | 516872 | Filmscore | https://freesound.org/people/Filmscore/sounds/516872/ |
| bone | 260880 | YOH | https://freesound.org/people/YOH/sounds/260880/ |
| whine | 427127 | Caap | https://freesound.org/people/Caap/sounds/427127/ |
| pant | 724909 | PanFlutist | https://freesound.org/people/PanFlutist/sounds/724909/ |
| barksm | 608732 | yunjish | https://freesound.org/people/yunjish/sounds/608732/ |
| barkchi | 208030 | Mewsel | https://freesound.org/people/Mewsel/sounds/208030/ |
| barkbig | 420449 | Mrthenoronha | https://freesound.org/people/Mrthenoronha/sounds/420449/ |
| barkbig2 | 420452 | Mrthenoronha | https://freesound.org/people/Mrthenoronha/sounds/420452/ |
| happy | 690183 | 5deMayo | https://freesound.org/people/5deMayo/sounds/690183/ |

잘라 쓴 구간과 처리(높은음 깎기·크기 맞추기)는 `tools/make_dog_sfx.py`, 효과음 묶음(assets/shared/sfx.mp3)은 `tools/make_sfx.py`가 만든다.
다시 만들기: `python3 tools/make_dog_sfx.py /tmp/dl /tmp/dog && python3 tools/make_sfx.py /tmp/sfx /tmp/dog` → sfx.mp3·sfx.json (sfx.json 내용을 assets/shared/sound.js의 SFX 표에 옮길 것).
