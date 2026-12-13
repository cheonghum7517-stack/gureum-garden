import sys

p = 'index.html'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('!! match %d (expected %d): %r' % (n, count, old[:100]))
        sys.exit(1)
    s = s.replace(old, new)


# ── 슬롯 수 상수 ─────────────────────────────────────────────
rep('''function slot(id) { for (var i = 0; i < SLOTS.length; i++) if (SLOTS[i].id === id) return SLOTS[i]; return null; }''',
    '''function slot(id) { for (var i = 0; i < SLOTS.length; i++) if (SLOTS[i].id === id) return SLOTS[i]; return null; }
const GRAVE_SLOT_COUNT = SLOTS.filter(function (x) { return x.kind === 'grave'; }).length;     /* 30 */
const SHELTER_SLOT_COUNT = SLOTS.filter(function (x) { return x.kind === 'shelter'; }).length; /* 12 */''')

# ── HUD 구역 표시 (4구역) ────────────────────────────────────
rep('''function updateRegion() {
  const z = player.y < R.cloud.y + R.cloud.h ? 'cloud' : (player.y < R.meadow.y ? 'bridge' : 'meadow');
  if (z !== updateRegion._z) {
    updateRegion._z = z;
    const el = $('hud-region');
    const zoneName = z === 'cloud' ? '☁️ 구름 정원' : (z === 'bridge' ? '🌈 무지개다리' : '🌿 꽃잔디 쉼터');
    el.textContent = roomBadge ? ('👥 ' + roomBadge) : zoneName;
    el.style.color = z === 'cloud' ? '#f6c25b' : (z === 'bridge' ? '#9fd3ff' : '#7fd8c0');
  }
}''', '''const ZONE_LABEL = {
  cloudland: '☁️ 구름나라', bridge: '🌈 무지개다리',
  grave: '🪦 추모 비석', meadow: '🌿 꽃잔디 쉼터'
};
const ZONE_COLOR = { cloudland: '#f6c25b', bridge: '#9fd3ff', grave: '#cfd8e8', meadow: '#7fd8c0' };
function updateRegion() {
  const z = playerZone();
  if (z !== updateRegion._z) {
    updateRegion._z = z;
    const el = $('hud-region');
    el.textContent = roomBadge ? ('👥 ' + roomBadge) : ZONE_LABEL[z];
    el.style.color = ZONE_COLOR[z];
  }
}''')

# ── 상호작용 목록: 우체통 4개 · 게시판 · 벤치 · 추억 도착함 · 공 ──
idx = s.index('function interactables() {')
end = s.index('function nearbyAction() {')
new_inter = '''function interactables() {
  const out = [];
  memorials.forEach(function (m) {
    const s = slot(m.slotId); if (!s) return;
    /* 도트 오브젝트가 커진 만큼 터치 판정도 키운다 (묘비 70×82.5 · 집/텐트 72.5 · 방석 35) */
    const big = m.kind === 'shelter' && m.tier === 'cushion' ? 26 : 44;
    out.push({
      kind: m.kind, ref: m, x: s.x, y: s.y - (m.kind === 'shelter' && m.tier === 'cushion' ? 16 : 40),
      stand: { x: s.x, y: s.y + 32 },
      hitR: big, r: 44,
      label: (m.kind === 'shelter' ? '🏠 ' : '🪦 ') + m.name + (m.kind === 'shelter' ? ' 쉼터' : ' 묘비'),
      action: '사연 보기'
    });
  });
  SLOTS.forEach(function (s) {
    if (memorials.some(function (m) { return m.slotId === s.id })) return;
    out.push({
      kind: 'empty', ref: s, x: s.x, y: s.y - 2, stand: { x: s.x, y: s.y + 20 },
      hitR: 22, r: 30, label: '➕ 빈자리 (' + (s.kind === 'grave' ? '추모 비석' : '꽃잔디 쉼터') + ')', action: '자리 만들기'
    });
  });
  NEIGHBORS.forEach(function (d) {
    out.push({
      kind: 'dog', ref: d, x: d.x, y: d.y - 12, stand: { x: d.x, y: d.y + 18 },
      hitR: 24, r: 34, label: '🐶 ' + d.name + ' · ' + d.breed, action: '아이 정보'
    });
  });
  balls.forEach(function (b) {
    if (b.carrier || b === ballState.holding) return;
    out.push({
      kind: 'ball', ref: b, x: b.x, y: b.y - 4, stand: { x: b.x, y: b.y + 14 },
      hitR: 22, r: 28, label: '🎾 공', action: '공 줍기'
    });
  });
  out.push({ kind: 'booth', ref: null, x: OBJ.booth.x, y: OBJ.booth.y - 34, stand: { x: OBJ.booth.x + 42, y: OBJ.booth.y + 8 }, hitR: 30, r: 42, label: '☎️ 구름택배 공중전화', action: '들어가 보기' });
  out.push({ kind: 'archive', ref: null, x: OBJ.archive.x, y: OBJ.archive.y - 44, stand: { x: OBJ.archive.x + 52, y: OBJ.archive.y + 10 }, hitR: 42, r: 52, label: '☁️ 구름별 추억 도착함', action: '열어 보기' });
  out.push({ kind: 'board', ref: null, x: OBJ.board.x, y: OBJ.board.y - 54, stand: { x: OBJ.board.x - 46, y: OBJ.board.y + 8 }, hitR: 40, r: 54, label: '🐾 꼬순내 자랑 게시판', action: '게시판 열기' });
  OBJ.mailboxes.forEach(function (mb) {
    out.push({ kind: 'mailbox', ref: mb, x: mb.x, y: mb.y - 26, stand: { x: mb.x + 26, y: mb.y + 8 }, hitR: 28, r: 34, label: mb.label, action: '편지 보기' });
  });
  OBJ.benches.forEach(function (b) {
    out.push({ kind: 'bench', ref: b, x: b.x, y: b.y - 12, stand: { x: b.x, y: b.y + 14 }, hitR: 24, r: 32, label: '🪑 벤치', action: '앉아 보기' });
  });
  return out;
}

'''
s = s[:idx] + new_inter + s[end:]

rep('''  else if (o.kind === 'mailbox') openMailbox();
  else if (o.kind === 'board') openBoard();''',
'''  else if (o.kind === 'mailbox') openMailbox();
  else if (o.kind === 'board') openBoard();
  else if (o.kind === 'ball') pickUpBall(o.ref);
  else if (o.kind === 'archive') openArchive();
  else if (o.kind === 'bench') {
    addHearts(o.ref.x, o.ref.y - 18, 2);
    toast('벤치에 잠깐 앉아 바람을 맞았어요');
  }''')

# ── 시작 위치·카메라·공 생성 ─────────────────────────────────
rep('''const player = {
  x: 450, y: 520, tx: 450, ty: 520,
  dir: 1, walk: 0, speed: 2.9, moving: false, mode: 'guardian'
};
const ownDog = { x: 430, y: 528, dir: 1, walk: 0, sp: 'pome', pose: 'idle', phase: 0, greetWith: null, greetUntil: 0 };''',
'''const player = {
  x: A(540), y: A(1730), tx: A(540), ty: A(1730),   /* 처음엔 꽃잔디 쉼터 앞에서 시작 */
  dir: 1, walk: 0, speed: 2.9, moving: false, mode: 'guardian'
};
const ownDog = { x: A(500), y: A(1750), dir: 1, walk: 0, sp: 'pome', pose: 'idle', phase: 0, greetWith: null, greetUntil: 0 };''')

# ── loop: dt 보정 + 공/구름나라 아이 갱신 ────────────────────
rep('''    if (!anyModalOpen()) {   /* 모달이 열려 있으면 배경 게임은 쉰다 (발열·배터리) */
      updatePlayer();
      updateCamera();
      updateDogs();''',
'''    dtGlobal = dt;
    if (!anyModalOpen()) {   /* 모달이 열려 있으면 배경 게임은 쉰다 (발열·배터리) */
      updatePlayer();
      updateCamera();
      updateDogs();
      updateBalls(dt);
      deliverBalls();
      positionThrowUI();''')

rep('''let approachTarget = null;

function updatePlayer() {''', '''let approachTarget = null;
let dtGlobal = 1;

function updatePlayer() {''')

open(p, 'w', encoding='utf-8').write(s)
print('patch6 ok')
