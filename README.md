# 구름별 정원 (gureum-garden)

> **2026-12-21 메인 교체**: 메인(`/`)은 이제 **구름마을**(`index.html`, 예전 `village.html`)이고, 내 아이 방은 `/room3d`입니다.
> 기존 4단 도트 정원(무지개다리·구름나라 맵)의 `index.html`·`map-assets/`·`sprites/`·`bgm.mp3`와 그 맵을 만들던 `tools/` 스크립트는 지웠습니다(git 기록에는 남아 있음).
> 이용약관·개인정보처리방침·문의는 `legal.html`(`/legal`)로 옮겼고, `/village`는 `/`로 301 이동합니다(`_redirects`).
> Supabase 실유저 데이터(memorials·posts·comments 등)는 DB에 그대로 있고, 아래 설명 중 4단 정원 화면에 대한 부분은 옛 기록입니다.

떠난 반려동물과 곁에 있는 아이를 위한 **온라인 추모 정원**의 정적 웹 출시본입니다.
미니앱(`work/gureum-cheondo/`)과는 별도의 폴더이며, 이 폴더만 배포하면 됩니다.

- 화면: **4단 도트 정원** — 맨 아래 🌿 꽃잔디 쉼터(휴식존 + 꽃길 산책존) → 🪦 추모 비석(현충원형 48자리) → 🌈 무지개다리 → 맨 위 ☁️ 구름나라(떠난 아이들의 놀이터) · 배경 1080×2900, 월드 1350×3625
- 비석 옆에는 그 아이의 품종 도트가 반투명 천사가 되어 금빛 천사링을 달고 둥둥 떠 있고, 선물(꽃·개껌·촛불·케이크)은 묘비 앞 바닥에 차곡차곡 쌓입니다
- 무지개다리 경계: 떠난 아이는 구름나라에서만, 살아있는 아이는 비석·쉼터에서만 보호자를 따라옵니다 (서로 다리 어귀에서 기다림)
- ⚽ 공놀이: 쉼터·구름나라에 공이 굴러다니고, 밀기·줍기·8방향 던지기(가운데 **놓기** 로 발 앞에 내려놓기) → 강아지들 쟁탈전(성공!/실패ㅠ) → 물어오기까지
- ☁️ 구름별 추억 도착함: 남긴 목소리·편지가 구름나라 우체국 앞에 쌓이고, 눌러서 모아 봅니다
- 사연: 편지·폴라로이드·촛불/꽃/케이크/개껌 선물·따뜻한 한마디
- 공중전화 부스: **실제 마이크 녹음 → 미리듣기 → 편지함 저장**(브라우저에만 저장)
- 게시판: 꼬순내 자랑 글·좋아요·댓글
- 계정: 카카오 / Google OAuth (Supabase 설정 시) · 미설정 시 체험(로컬) 로그인
- 실시간: 같은 방(최대 10명) 보호자·아이가 정원을 함께 걷습니다
- 수익: 상단 320×50 · PC 왼쪽 160×600 카카오 애드핏 슬롯(단위 ID가 비어 있으면 자리째 숨김) + 이용약관·개인정보처리방침·문의

## 파일 구조

```
index.html            앱 전체(HTML/CSS/JS 단일 파일)
supabase-schema.sql   테이블·RLS·함수·예시 사연 INSERT
manifest.json         PWA 매니페스트
icons/                파비콘·홈 화면 아이콘 (32/180/192/512)
og-cover.png          공유 미리보기 1200×630
bgm.mp3               배경 음악
map-assets/           정원 배경(bg_day/bg_night 1080×2900)·오브젝트 도트 아트 35점
tools/                배경 생성기(build_map_v5.py = 현행, build_map_v4.py = 이전)·검증 스크립트(verify_v6.py)
sprites/              반려동물 12종·보호자 스프라이트 16점
_headers              Cloudflare Pages 보안·캐시 헤더
```

## 1. 로컬에서 보기

마이크 녹음은 `https` 또는 `localhost`에서만 동작합니다(파일 직접 열기 `file://`는 브라우저에 따라 차단).

```bash
cd work/gureum-garden-web
python3 -m http.server 8766
# 브라우저에서 http://localhost:8766 접속
```

## 2. 설정 (index.html 상단 `APP_CONFIG`)

```js
const APP_CONFIG = {
  SUPABASE_URL: '',        // 예: https://abcdwxyz.supabase.co
  SUPABASE_ANON_KEY: '',   // Supabase > Settings > API > anon public
  ADFIT_UNIT: '',          // 모바일 320×50 애드핏 단위 ID (DAN-...)
  ADFIT_PC_UNIT: '',       // PC 왼쪽 160×600 애드핏 단위 ID
  CONTACT_EMAIL: 'https://ig.me/m/gureum.taekbae',
  SITE_URL: 'https://gureum-garden.pages.dev'
};
```

- 값이 **비어 있으면 자동으로 이 기기 저장(localStorage) 모드**로 동작합니다. 화면은 그대로이고, 로그인 버튼은 체험용으로 즉시 로그인됩니다.
- SDK·네트워크가 없거나 Supabase가 응답하지 않아도 앱은 로컬 모드로 계속 동작합니다(오류 토스트 1회).

### Supabase 연결 순서

1. https://supabase.com 에서 무료 프로젝트 생성 (리전: Northeast Asia(Seoul) 권장)
2. **SQL Editor** 에 `supabase-schema.sql` 전체를 붙여 실행
3. **Authentication > Providers** 에서 Kakao / Google 사용 설정
   - Kakao: Developers 앱의 REST API 키·Client Secret, Redirect URI `https://<supabase-ref>.supabase.co/auth/v1/callback`
   - Google: OAuth 클라이언트 ID/Secret, 같은 Redirect URI
4. **Authentication > URL Configuration**
   - Site URL: `https://gureum-garden.pages.dev`
   - Redirect URLs: `https://gureum-garden.pages.dev/**`, 로컬 테스트용 `http://localhost:8766/**`
5. `APP_CONFIG.SUPABASE_URL` / `SUPABASE_ANON_KEY` 입력 후 다시 배포

## 3. Cloudflare Pages 배포

1. Cloudflare Dashboard > Workers & Pages > Create > Pages > **Connect to Git**
2. 저장소 `cheonghum7517-stack/gureum-garden` 선택
3. Build command: **없음(비워 두기)** / Build output directory: **`/`** (저장소 루트가 정적 루트)
4. 배포 후 주소가 `https://gureum-garden.pages.dev` 가 아니면
   - `index.html` 의 `og:image`·`og:url`·`twitter:image`, `APP_CONFIG.SITE_URL` 을 실제 주소로 교체
   - Supabase Authentication 의 Site URL / Redirect URLs 도 같은 주소로 수정

## 4. 광고 (카카오 애드핏)

1. https://adfit.kakao.com 에서 매체 등록(사이트 URL) 후 **320×50 배너 단위** 생성
2. `APP_CONFIG.ADFIT_UNIT` 에 `DAN-...` ID 입력
3. 그러면 `#adfit-ins`(`<ins class="kakao_ad_area">`)가 보이고 `ba.min.js`가 자동 로드됩니다.
   단위 ID가 없으면 초대 문구가 그대로 보입니다(빈 광고 영역 없음).

애드센스로 갈 경우 같은 자리의 `<ins class="kakao_ad_area">` 를
`<ins class="adsbygoogle" style="display:inline-block;width:320px;height:50px" data-ad-client="ca-pub-..." data-ad-slot="...">`
로 바꾸고 `adsbygoogle.js` 를 넣으면 됩니다.

## 5. 예시 사연 바꾸기

- 앱 안의 `SEED_MEMORIALS` / `SEED_POSTS` (index.html) 와 `supabase-schema.sql` 8번 블록이 **같은 내용**입니다.
- 현재 예시는 **비석 3기(하늘·콩이·초롱이) + 쉼터 3마리(밤톨·라떼·뭉치)** 이고, 자리는 모서리만 씁니다 — 비석 `g0`·`g5`·`g42`, 쉼터 `s0`·`s3`·`s8`. 가운데·앞줄 명당은 전부 빈자리입니다.
- 구름택배 릴스의 실제 주제(아픈 약 · 비가 오는 구름 너머 · 다시 태어나도 엄마에게로 · 공중전화 · 첫눈 · 빈 현관 · 임종 못 지킨 한)를 모티브로 쓴 **가상의 사연**이며, 실존 인물·연락처는 들어 있지 않습니다. 게시글은 사연과 겹치지 않게 각기 다른 일상을 씁니다.
- 예시를 없애려면 두 곳을 비우면 됩니다. 클라우드에 없는 예시는 화면에서 자동으로 채워집니다(정원이 비지 않게).
- **내가 만든 자리·글·목소리 지우기**: [내 정보] 맨 아래 **🧹 이 기기에 저장된 테스트 데이터 지우기** 버튼. 확인을 누르면 내 자리·게시글·목소리만 지우고 예시 3+3으로 되돌립니다(보호자·강아지 꾸미기는 유지).
- `SEED_VER`/`PURGE_VER`(현재 4): 2026-12-13 출시 전 정리는 `PURGE_VER`로 **딱 한 번만** 실행됩니다. 앞으로 `SEED_VER`를 올리면 예시 사연만 갈아 끼우고 사용자 기록은 지우지 않습니다.

## 6. 데이터·개인정보 원칙

- **목소리 녹음은 어느 모드에서도 서버로 전송되지 않습니다.** `localStorage`(최대 5통)에만 저장됩니다.
- 클라우드 모드의 사연·사진·한마디·자랑 글은 Supabase에 저장되어 다른 보호자에게 보입니다. 사진은 MVP에서 data URL(≤320KB)로 `photo_url`에 저장합니다.
- RLS: 읽기는 공개, 쓰기는 작성자 본인만. 예시 사연(`user_id = null`)은 수정 불가.
- 선물·좋아요는 `security definer` 함수(`send_gift`, `like_post`)로만 기록해 카운터 조작을 막습니다.
- 이용약관 / 개인정보처리방침 / 문의는 하단 푸터에서 열립니다. 문의 이메일은 `APP_CONFIG.CONTACT_EMAIL` 한 곳에서 바꿀 수 있습니다.

## 7. 알려진 한계 (다음 단계 후보)

- PWA 설치를 브라우저가 적극 권장하려면 서비스 워커(오프라인 캐시)가 필요합니다. 지금은 매니페스트만 있어 “홈 화면에 추가”가 됩니다.
- 사진을 Supabase Storage로 옮기면 DB 용량·전송량을 줄일 수 있습니다.
- 신고·차단, 사연 검색, 방 초대 링크 UI는 아직 없습니다(`?room=2`로 같은 방 입장은 가능).
- OG 이미지 주소는 `https://gureum-garden.pages.dev/og-cover.png` 를 전제로 넣어 두었습니다.
- 실시간 방은 하나의 Presence 채널에서 `room` 값으로 나눕니다. 동시 접속이 수백 명을 넘으면 방별 채널로 분리하는 편이 좋습니다.

## 8. 4단 맵 확장에서 검증한 것 (2026-12-13, Chromium 390×844 · 1280×800 · 1600×900)

- 맵: 배경 1080×2900 도트(원본 720×1472 팔레트·질감·무지개/나무/연못 픽셀 그대로 사용, 밤은 원본 day→night 팔레트 매핑), 월드 1350×3625
- 자리: 구름 정원(추모 비석) **48칸**(6열×8행) · 꽃잔디 쉼터 **12칸**(4열×3행) — 가운데·명당은 전부 빈자리, 테스트 시드는 묘비 3 · 쉼터 3
- 구역 HUD 4종 · 스폰(꽃잔디 쉼터) · 카메라 클램프 · 오브젝트(부스·게시판 1.6배·우체통 4개·벤치 3개·석등) 좌표 정합성
- 공 물리(밀기·마찰·경계 바운스·8방향 던지기 UI) / 강아지 어그로·쟁탈·물어오기 / 무지개다리 경계(양쪽 어귀 대기)
- 낮·밤 × 모바일·PC 스크린샷 8장, 콘솔 오류 0건

## 9. 이전 출시본에서 검증한 것 (2026-12-13, Chromium 390×844)

- 콘솔 오류 0건, `window.__G` QA 훅 제거 확인
- 예시 사연 10개(구름 7 · 꽃잔디 3)와 자랑 글 5개 로드·저장
- 공중전화: 마이크 권한 허용 시 녹음→정지→미리듣기→저장, 권한 거부 시 안내+파일 업로드 폴백
- 이용약관·개인정보처리방침·문의 모달, 하단 푸터 링크
- 사연 상세·로그인 게이트·선물·게시판·자리 만들기·꾸미기
- 캔버스 렌더(픽셀 변화), 광고 슬롯 320×50, manifest·아이콘·OG 응답
- Supabase 설정 시 동작은 모의 클라이언트로 11건 추가 확인: 세션 로그인·닉네임 매핑, 10명 방 자동 배정(`2/10`), `?room=3` 초대 입장, 다른 보호자·아이 렌더, 자리 만들기→`memorials` insert, 선물→`rpc send_gift`, 한마디→`comments` insert, 연결 실패 시 로컬 폴백.
- **합계 52건 통과** (Chromium 159, 뷰포트 320×700·360×780·390×844·430×932 가로 넘침 없음). 실제 Supabase 프로젝트 연결은 위 2번 단계 후 확인이 필요합니다.

## 9. 비석존 확장 · 강아지 천사 유령 · 캐시 버스팅 (2026-12-13 v3)

- 비석존을 700px(y 900~1600) → **1140px**(y 900~2040)로 확장, 배경 1080×**2900**(월드 1350×**3625**). 꽃잔디 쉼터는 y 2080~2840 으로 함께 내려 좌표를 재계산
- 비석 자리 30칸(6×5) → **48칸(6열×8행)**, 열 간격 116 · 행 간격 120 아트px(비석 56×66). 테스트 시드는 g0 · g5 · g42 모서리 3기만, 명당은 전부 빈자리
- 잔디 블록을 좌우로 넓히고(346px) 소나무 6그루·석등 6쌍·화단 띠로 채움
- 묘비 옆 유령: 코드로 그린 네모 얼굴 폐기 → `sprites/{breed}.png` 서기 프레임을 **1.25배**·`globalAlpha 0.72`·하늘빛 틴트로 띄우고 머리 위에 금빛 천사링만. 발밑 안개로 둥둥 뜨는 느낌
- 에셋 캐시 버스팅: `ASSET_VER = '20261213-3'` — map-assets·sprites·아이콘·선물 버튼 이미지 URL 뒤에 `?v=` 부착
- 열 간격 116 → **137 아트px**(이웃 간 81px), 잔디 블록 124~486 / 594~956, 중앙 통로 486~594
- 공 들었을 때 8방향 화살표 가운데 **놓기** 버튼 — 던지지 않고 발 앞 20px 에 내려놓고 UI 닫기
- 검증: `tools/shot_v3.py`(390×844 · 1440×900), `tools/test_v3.py`(슬롯 48칸·겹침 0·통행 경로·생성 모달·놓기 버튼) — 콘솔 오류 0 · 404 0

## 10. 2026-12-13 v7 — 데이터 정리 + 6대 AI 교차 검수

**데이터 정리**
- `SEED_VER = 4`, `PURGE_VER = 4`: 첫 접속 한 번에 이 브라우저의 내가 만든 자리(`mine`)·테스트 게시글·테스트 목소리·`.corrupt` 캐시를 지우고 예시 3+3만 남김. 보호자·강아지 커마와 닉네임은 유지.
- `supabase-schema.sql` 8번 블록을 index.html과 같은 3+3(슬롯 `g0`·`g5`·`g42` / `s0`·`s3`·`s8`)으로 맞춤. 옛 10기 시드 제거. `memorials.id`/`posts.id` 형식 CHECK 추가.
- 예시 게시글 5개를 사연과 겹치지 않는 글로 교체(하늘엄마=골목 카페, 뭉치아빠=혼자 걷는 산책길, 초롱맘=3년 전 영상, 콩이아빠=바닷가).

**AI 교차 검수** — ChatGPT·Claude·Gemini·Grok·Perplexity가 index.html 전체를 첨부받아 검토(원문 `work/gureum-garden-qa/ai-raw-*.md`). Meta AI/Muse·DeepSeek·Kimi·Z.ai는 로그인 벽 또는 파일 첨부 차단으로 6번째 전체 검수를 받지 못함(보고서 참조).

공통 지적을 반영한 수정:
1. 클라우드 로드가 로컬 `mine` 자리·글을 덮어쓰던 문제 → id 기준 병합, `curStone`/`decoTarget` 재연결
2. 클라우드 id를 HTML 속성에 그대로 넣던 저장형 XSS → `esc()` + `safeId()` + DB CHECK
3. 저장 실패(용량 초과)에도 성공 처리 → 자리·글·한마디·선물·목소리·꾸미기 전부 롤백·안내
4. 남의 사연의 base64 사진을 localStorage에 통째 저장 → 클라우드 행은 사진·그림을 빼고 저장(내 것만 보관)
5. 방 정원 10명 초과 시 전원이 같이 이동 → 가장 늦게 들어온 사람만 이동, `?room=`도 정원 검사
6. `clientKey`가 저장 실패 시 매번 새로 생겨 내 캐릭터가 두 명으로 보임 → 메모리 캐시
7. SDK 로딩 중 로그인 → 가짜 체험 로그인 → 조용한 로그아웃 → `Cloud.busy()` 가드
8. 인스타·카카오 인앱에서 Google 로그인 403 → UA 감지 후 다른 브라우저 안내
9. Presence 끊김 시 유령 피어·방 배지 고착 → 채널 오류 시 정리, `online` 이벤트에 재구독
10. 게시판 '더보기'가 로그인 벽이던 UX → 구경꾼도 더 보기 가능
11. iOS 합성 click으로 방금 연 모달이 닫히던 문제 → 오버레이 클릭 0.45초 유예
12. 사진 320KB 상한 미보장, 목소리 저장 실패 시 기존 목소리 삭제, `Booth.start` 이중 실행 → 수정
13. 입력 중 줌 단축키·모달 위 캔버스 탭·모바일 입력 16px·중복 `anyModalOpen` 정리

**검증**: `work/gureum-garden-qa/qa_v7.py` — 390×844·1440×900 실클릭 **35/35 통과**, 콘솔 오류 0·404 0. `mock_cloud_test.py` — 가짜 Supabase로 클라우드 병합 10/10 통과(내 자리 유지·시드 중복 없음·깨진 id 차단·남의 사진 미저장·방 배정). WebKit은 실행 환경 라이브러리 부재로 못 돌림(Chromium으로 대체).

**남은 판단거리**: 클라우드 사진은 아직 data URL 그대로 DB에 들어감(사용자 늘면 Supabase Storage로 이동 권장) · OAuth 왕복 중 작성 중이던 편지 초안은 아직 복원하지 않음 · 밤 모드 캐릭터/흰 꽃 톤은 취향 영역이라 손대지 않음.
