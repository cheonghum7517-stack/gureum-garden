import sys

p = 'index.html'
s = open(p, encoding='utf-8').read()

start = s.index('const SEED_MEMORIALS = [')
end = s.index('const SEED_POSTS = [')
new_seeds = '''/* ───────── 2. 예시 사연 — 구름택배 릴스에서 온 테스트 묘비 3기 + 쉼터 아이 3마리 ─────────
   나머지 자리는 모두 '빈자리'로 비워 둡니다. (명당 자리 = 가운데·앞줄은 전부 비움) */
const SEED_MEMORIALS = [
  {
    id: 'seed-haneul', slotId: 'g0', zone: 'cloud', kind: 'grave', tier: 'stone',
    name: '하늘', breed: '크림 포메', guardian: '하늘엄마', dates: '2024년 11월', birthday: '12-02',
    letter: '하늘아, 오늘 약 봉투를 정리하다가 손이 멈췄어.\\n매일 저녁 약을 먹이던 손을 네가 자꾸 뿌리쳤잖아. 그때마다 엄마가 조금 미안했어.\\n그런데 마지막 날, 네가 스스로 엄마 손에 코를 대 줬어. 그거면 된 거야.\\n이제 아프지 않은 데서는 약도 필요 없지. 마음껏 뛰어.',
    candles: 214, flowers: 96, cakes: 18, bones: 52, cheers: 0,
    messages: [
      { n: '지나가던 보호자', t: '약 먹이던 손 기억나요. 하늘이는 이제 아프지 않아요.', at: '2026-12-11T21:12:00+09:00' },
      { n: '초롱맘', t: '하늘아, 구름 위에서 신나게 뛰어.', at: '2026-12-12T09:40:00+09:00' }
    ]
  },
  {
    id: 'seed-kongi', slotId: 'g5', zone: 'cloud', kind: 'grave', tier: 'puppy',
    name: '콩이', breed: '웰시코기', guardian: '콩이아빠', dates: '2024년 10월', birthday: '09-21',
    letter: '콩이야, 아빠가 지난밤 꿈에서 물었지. 다음 생엔 어디로 갈 거냐고.\\n너는 망설임 없이 우리 집 현관이라고 했어. 짧은 다리로 계단은 못 올라와도 된다고.\\n그래, 다음 생에도 아빠가 현관문 열어 줄게.\\n그때도 그 콩콩 뛰는 소리로 와.',
    candles: 192, flowers: 88, cakes: 24, bones: 61, cheers: 0,
    messages: [
      { n: '윗집 아저씨', t: '콩콩 뛰는 소리 아직도 기억나요.', at: '2026-12-08T22:41:00+09:00' },
      { n: '', t: '다음 생에도 같은 집으로 갈 수 있게 해 주세요.', at: '2026-12-12T08:15:00+09:00' }
    ]
  },
  {
    id: 'seed-chorong', slotId: 'g24', zone: 'cloud', kind: 'grave', tier: 'stone',
    name: '초롱이', breed: '시츄', guardian: '초롱맘', dates: '2023년 12월', birthday: '12-24',
    letter: '초롱아, 오늘 정원 공중전화 부스에 들어가 봤어.\\n수화기를 들고 네 이름을 불렀는데, 대답 대신 바람 소리만 들렸어.\\n그래도 괜찮아. 하고 싶던 말은 다 했으니까.\\n사랑해, 미안해, 잘 자. 이 세 마디는 꼭 전해졌을 거야.',
    candles: 143, flowers: 74, cakes: 9, bones: 22, cheers: 0,
    messages: [
      { n: '어떤 보호자', t: '저도 오늘 부스에서 전화했어요. 목소리가 떨렸네요.', at: '2026-12-10T20:22:00+09:00' }
    ]
  },
  /* 🌿 꽃잔디 쉼터 — 곁에 있는 아이 (테스트 3마리) */
  {
    id: 'seed-bamtol', slotId: 's0', zone: 'meadow', kind: 'shelter', tier: 'house',
    name: '밤톨', breed: '골든리트리버', guardian: '밤톨누나', dates: '함께한 지 8년', birthday: '04-09',
    letter: '밤톨아, 오늘도 밥 잘 먹고 낮잠 두 번 잤다.\\n네가 제일 좋아하는 공놀이, 쉬는 날엔 꼭 해 주기로 약속했지.\\n나이가 들수록 걸음은 느려져도, 문 쪽을 바라보는 그 눈은 아직 그대로구나.\\n오래오래 이렇게 같이 있자.',
    candles: 0, flowers: 58, cakes: 7, bones: 44, cheers: 132,
    messages: [{ n: '옆집 보호자', t: '밤톨이 오늘도 예쁘게 웃네요.', at: '2026-12-10T18:02:00+09:00' }]
  },
  {
    id: 'seed-latte', slotId: 's3', zone: 'meadow', kind: 'shelter', tier: 'cushion',
    name: '라떼', breed: '회색냥이', guardian: '라떼집사', dates: '함께한 지 4년', birthday: '07-19',
    letter: '라떼야, 너는 아무한테도 애교를 안 부리더니 나한테만 골골송을 불러 줬잖아.\\n오늘은 창가 자리에 햇살만 앉아 있었어. 네가 없으니까 그 자리가 더 커 보여.\\n이불 속에서 기다릴게. 오늘 밤에도 그 소리 들려줄래?',
    candles: 0, flowers: 31, cakes: 4, bones: 13, cheers: 74,
    messages: []
  },
  {
    id: 'seed-mungchi', slotId: 's8', zone: 'meadow', kind: 'shelter', tier: 'tent',
    name: '뭉치', breed: '비글', guardian: '뭉치아빠', dates: '함께한 2년', birthday: '01-23',
    letter: '뭉치야, 텐트 안에서 자는 걸 제일 좋아했지.\\n오늘은 간식 찾는다고 이불을 다 파헤쳐 놨어. 네가 하던 짓 그대로 해 봤어.\\n그러다 문득 웃음이 났어. 이 집엔 아직 네 냄새가 남아 있더라.',
    candles: 0, flowers: 22, cakes: 2, bones: 17, cheers: 61,
    messages: []
  }
];

'''
s = s[:start] + new_seeds + s[end:]

# 시드 세대 관리 — 예전 저장값(테스트 묘비 10기)을 새 시드로 한 번만 갈아 끼운다
old_norm = '''memorials = memorials.filter(function (m) {
  return m && typeof m === 'object' && m.id != null && m.slotId != null;
}).map(function (m) {'''
new_norm = '''memorials = memorials.filter(function (m) {
  return m && typeof m === 'object' && m.id != null && m.slotId != null;
});
/* 예전 3단 맵 시절의 테스트 묘비만 있던 저장값은 새 4단 시드로 갈아 끼운다.
   내가 만든 자리(mine)가 하나라도 있으면 손대지 않는다. */
const SEED_VER = 3;
const onlySeeds = memorials.length > 0 && memorials.every(function (m) { return !m.mine && String(m.id).indexOf('seed-') === 0; });
if (onlySeeds && settings.seedVer !== SEED_VER) {
  memorials = SEED_MEMORIALS.map(function (m) {
    return Object.assign({ gifts: [], photo: null, frame: 'cream', stickers: [], mine: false, at: 0 }, m);
  });
  settings.seedVer = SEED_VER;
  save(KEY.mem, memorials);
  save(KEY.set, settings);
}
memorials = memorials.map(function (m) {'''
if s.count(old_norm) != 1:
    print('!! norm block missing'); sys.exit(1)
s = s.replace(old_norm, new_norm)

open(p, 'w', encoding='utf-8').write(s)
print('patch2 ok')
