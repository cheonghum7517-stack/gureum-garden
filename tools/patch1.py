import re, sys

p = 'index.html'
s = open(p, encoding='utf-8').read()
orig = s


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('!! match count %d (expected %d): %r' % (n, count, old[:90]))
        sys.exit(1)
    s = s.replace(old, new)


# ─────────────────────────────────────────────────────────────
# 1. 상수 · 구역 · 슬롯 · 오브젝트
# ─────────────────────────────────────────────────────────────
OLD_CONST = '''const PX = 1.25;                     // ★ 원본 도트 픽셀을 1.25배로 키운 배율
const TOP = 120;                     // 상단 광고·HUD 아래로 정원이 시작되도록 두는 하늘 여백
const WORLD = { w: 900, h: 1720 + TOP };

const R = {
  cloud:  { x: 70,  y: 70,  w: 760, h: 670 },   // 위 : 구름 정원    (70,70) ~ (830,740)
  bridge: { x: 400, y: 740, w: 100, h: 160 },   // 중 : 무지개다리  (400,740) ~ (500,900)
  meadow: { x: 70,  y: 900, w: 760, h: 750 }    // 아래 : 꽃잔디 쉼터 (70,900) ~ (830,1650)
};
const WALK = {
  cloud:  { x: 88,  y: 90,  w: 724, h: 640 },
  bridge: { x: 407, y: 700, w: 86,  h: 240 },
  meadow: { x: 88,  y: 902, w: 724, h: 730 }
};
const POND = { x: 112, y: 1496, w: 176, h: 112 };

/* 격자 슬롯 — 겹침이 생기지 않게 고정 좌표로만 배치합니다 */
const GRAVE_COLS = [180, 315, 450, 585, 720];
const GRAVE_ROWS = [232, 356, 480];
const SHELTER_COLS = [238, 450, 662];
const SHELTER_ROWS = [1130, 1352];

const SLOTS = [];
GRAVE_ROWS.forEach(function (y, r) {
  GRAVE_COLS.forEach(function (x, c) {
    SLOTS.push({ id: 'g' + (r * 5 + c), zone: 'cloud', kind: 'grave', x: x, y: y, col: c, row: r });
  });
});
SHELTER_ROWS.forEach(function (y, r) {
  SHELTER_COLS.forEach(function (x, c) {
    SLOTS.push({ id: 's' + (r * 3 + c), zone: 'meadow', kind: 'shelter', x: x, y: y, col: c, row: r });
  });
});
function slot(id) { for (var i = 0; i < SLOTS.length; i++) if (SLOTS[i].id === id) return SLOTS[i]; return null; }

/* 고정 오브젝트 좌표 */
const OBJ = {
  booth:    { x: 150, y: 678 },          // 구름택배 공중전화 부스 (왼쪽 길 끝)
  restDog:  { x: 246, y: 690 },          // 부스 앞에서 엎드려 쉬는 아이
  mailbox:  { x: 568, y: 724 },          // 무지개다리 어귀 구름택배 우체통
  board:    { x: 748, y: 986 },          // 꽃잔디 쉼터 게시판
  bench:    { x: 620, y: 1560 }
};'''

NEW_CONST = '''const PX = 1.25;                     // ★ 원본 도트 픽셀을 1.25배로 키운 배율
const TOP = 120;                     // 상단 HUD 아래로 정원이 시작되도록 두는 하늘 여백
const ART = { w: 1080, h: 2460 };    // 배경 도트 원본 크기 (map-assets/bg_day.png)
function A(v) { return v * PX; }     // 아트 px → 월드 px
const WORLD = { w: ART.w * PX, h: ART.h * PX };   // 1350 × 3075

/* 4단 구역 — 위에서부터 ☁️ 구름나라 · 🌈 무지개다리 · 🪦 추모 비석 · 🌿 꽃잔디 쉼터 */
const R = {
  cloudland: { x: A(58),  y: A(100),  w: A(964), h: A(658) },
  bridge:    { x: A(452), y: A(758),  w: A(176), h: A(142) },
  grave:     { x: A(60),  y: A(900),  w: A(960), h: A(700) },
  meadow:    { x: A(60),  y: A(1640), w: A(960), h: A(760) }
};
const WALK = {
  cloudland: { x: A(114), y: A(154),  w: A(852), h: A(552) },
  bridge:    { x: A(514), y: A(700),  w: A(52),  h: A(250) },
  grave:     { x: A(96),  y: A(936),  w: A(888), h: A(628) },
  meadow:    { x: A(96),  y: A(1676), w: A(888), h: A(700) }
};
const POND = { x: A(124), y: A(2298), w: A(162), h: A(94) };

/* 무지개다리 어귀 — 떠난 아이와 살아있는 아이가 서로 넘지 못하는 경계 */
const BRIDGE_EDGE = {
  cloud: { x: A(540), y: A(700) },    // 구름나라 쪽 어귀
  grave: { x: A(540), y: A(944) }     // 비석 쪽 어귀
};

/* 격자 슬롯 — 겹침이 생기지 않게 고정 좌표로만 배치합니다 (현충원형 6열 × 5행) */
const GRAVE_COLS = [160, 290, 420, 660, 790, 920].map(A);
const GRAVE_ROWS = [1100, 1200, 1300, 1400, 1500].map(A);
const SHELTER_COLS = [200, 420, 660, 880].map(A);
const SHELTER_ROWS = [1740, 1860, 1980].map(A);

const SLOTS = [];
GRAVE_ROWS.forEach(function (y, r) {
  GRAVE_COLS.forEach(function (x, c) {
    SLOTS.push({ id: 'g' + (r * 6 + c), zone: 'cloud', kind: 'grave', x: x, y: y, col: c, row: r });
  });
});
SHELTER_ROWS.forEach(function (y, r) {
  SHELTER_COLS.forEach(function (x, c) {
    SLOTS.push({ id: 's' + (r * 4 + c), zone: 'meadow', kind: 'shelter', x: x, y: y, col: c, row: r });
  });
});
function slot(id) { for (var i = 0; i < SLOTS.length; i++) if (SLOTS[i].id === id) return SLOTS[i]; return null; }

/* 고정 오브젝트 좌표 — 구역마다 하나씩 */
const OBJ = {
  booth:   { x: A(196), y: A(992) },     // ☎️ 구름택배 공중전화 (비석 정원 입구 왼쪽)
  board:   { x: A(902), y: A(1002) },    // 🐾 꼬순내 게시판 (입구 오른쪽 · 크게)
  archive: { x: A(800), y: A(318) },     // ☁️ 구름별 추억 도착함 (구름나라)
  benches: [
    { x: A(300), y: A(2122) },           // 꽃잔디 산책존
    { x: A(816), y: A(2122) },
    { x: A(392), y: A(566) }             // 구름나라 쉼터
  ],
  mailboxes: [
    { id: 'mb-cloud', zone: 'cloudland', x: A(736), y: A(668), label: '☁️ 구름나라 우체통' },
    { id: 'mb-bridge', zone: 'bridge',   x: A(622), y: A(946), label: '🌈 무지개다리 우체통' },
    { id: 'mb-grave', zone: 'grave',     x: A(300), y: A(1006), label: '🪦 추모 비석 우체통' },
    { id: 'mb-meadow', zone: 'meadow',   x: A(646), y: A(1702), label: '🌿 꽃잔디 우체통' }
  ]
};

/* 8방향 공 던지기 — 보호자가 공을 들었을 때 캐릭터 둘레에 뜨는 화살표 */
const THROW_DIRS = [
  { dx: 0, dy: -1, ico: '↑' }, { dx: 0.707, dy: -0.707, ico: '↗' }, { dx: 1, dy: 0, ico: '→' },
  { dx: 0.707, dy: 0.707, ico: '↘' }, { dx: 0, dy: 1, ico: '↓' }, { dx: -0.707, dy: 0.707, ico: '↙' },
  { dx: -1, dy: 0, ico: '←' }, { dx: -0.707, dy: -0.707, ico: '↖' }
];'''
rep(OLD_CONST, NEW_CONST)

# walkable — 네 구역 + 연못 제외
rep('''function walkable(x, y) {
  if (inRect(x, y, POND)) return false;
  return inRect(x, y, WALK.cloud) || inRect(x, y, WALK.bridge) || inRect(x, y, WALK.meadow);
}''', '''function walkable(x, y) {
  if (inRect(x, y, POND)) return false;
  return inRect(x, y, WALK.cloudland) || inRect(x, y, WALK.bridge) ||
         inRect(x, y, WALK.grave) || inRect(x, y, WALK.meadow);
}
/* 지금 보호자가 어느 구역에 있는지 */
function playerZone() {
  if (player.y < A(712)) return 'cloudland';
  if (player.y < A(936)) return 'bridge';
  if (player.y < A(1640)) return 'grave';
  return 'meadow';
}''')

open(p, 'w', encoding='utf-8').write(s)
print('patch1 ok', len(orig), '->', len(s))
