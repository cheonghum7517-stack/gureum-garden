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


# ── 엔티티 목록 ────────────────────────────────────────────
rep('''  shelterPets.forEach(function (p) { ents.push({ y: p.y + 0.3, kind: 'spet', d: p }); });
  ents.push({ y: OBJ.booth.y, kind: 'booth', d: null });
  ents.push({ y: OBJ.restDog.y, kind: 'rest', d: null });
  ents.push({ y: OBJ.mailbox.y, kind: 'mail', d: null });
  ents.push({ y: OBJ.board.y, kind: 'board', d: null });''',
'''  shelterPets.forEach(function (p) { ents.push({ y: p.y + 0.3, kind: 'spet', d: p }); });
  cloudPets.forEach(function (p) { ents.push({ y: p.y + 0.3, kind: 'cpet', d: p }); });
  ents.push({ y: OBJ.booth.y, kind: 'booth', d: null });
  ents.push({ y: OBJ.archive.y, kind: 'archive', d: null });
  ents.push({ y: OBJ.board.y, kind: 'board', d: null });
  OBJ.mailboxes.forEach(function (mb) { ents.push({ y: mb.y, kind: 'mail', d: mb }); });
  OBJ.benches.forEach(function (b) { ents.push({ y: b.y, kind: 'bench', d: b }); });
  balls.forEach(function (b) { ents.push({ y: b.y + 0.5, kind: 'ball', d: b }); });''')

rep('''    else if (e.kind === 'booth') drawBooth();
    else if (e.kind === 'rest') drawRestDog();
    else if (e.kind === 'mail') drawMailbox();
    else if (e.kind === 'board') drawBoardObj();''',
'''    else if (e.kind === 'booth') drawBooth();
    else if (e.kind === 'archive') drawArchive();
    else if (e.kind === 'mail') drawMailbox(e.d);
    else if (e.kind === 'board') drawBoardObj();
    else if (e.kind === 'bench') drawBenchAt(e.d);
    else if (e.kind === 'ball') drawBall(e.d);
    else if (e.kind === 'cpet') { drawDog(e.d); drawCloudPetFX(e.d); }''')

rep('''function draw() {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  drawSky();''', '''function draw() {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  drawSky();''')

# drawBench() 호출 제거
rep('''  drawGround();
  drawBench();
''', '''  drawGround();
''')

# ── 선물: 묘비 앞 바닥에 차곡차곡 (많이 쌓이면 묘비를 덮어도 OK) ──
rep('''  /* 24시간 선물 */
  const gifts = activeGifts(m);
  if (gifts.length) {
    const show = gifts.slice(-5);
    show.forEach(function (g, i) {
      const gx = (i - (show.length - 1) / 2) * 12;
      const gy = (carved ? -68 : -93) - (i % 2) * 3 + Math.sin(tick * 0.07 + i) * 1.2;
      drawGiftArt(g.type, gx, gy, 11);
    });
  }
''', '''  /* 24시간 선물 — 묘비 앞 바닥에 차곡차곡 쌓인다 */
  drawGiftPile(m);
''')

# 쉼터 선물 블록도 같은 방식으로
old_shelter_gift = None
idx = s.index('function drawShelter(m) {')
seg = s[idx:idx + 3000]
start = seg.index('  const gifts = activeGifts(m);')
end = seg.index('  }\n', seg.index('      drawGiftArt(g.type, gx, gy, 11);')) + 4
old_block = seg[start:end]
new_block = '''  /* 선물 — 쉼터 앞 바닥에 차곡차곡 */
  drawGiftPile(m);
'''
s = s[:idx] + seg.replace(old_block, new_block) + s[idx + 3000:]

# ── 선물 쌓기 함수 + 유령 얼굴 추가 (drawMiniDog 자리를 대체) ──
rep('''function drawMiniDog(x, y, color) {''', '''/* ── 선물 더미 — 묘비·쉼터 앞 바닥에 줄 맞춰 쌓기 ── */
function drawGiftPile(m) {
  const gifts = activeGifts(m);
  if (!gifts.length) return;
  const show = gifts.slice(-45);
  const cols = 6, stepX = 9, stepY = 7;
  show.forEach(function (g, i) {
    const row = Math.floor(i / cols), col = i % cols;
    const gx = (col - (cols - 1) / 2) * stepX + (row % 2) * (stepX / 2);
    const gy = -1 - row * stepY;
    ctx.fillStyle = 'rgba(0,0,0,0.20)';
    ctx.beginPath(); ctx.ellipse(gx, gy + 1.2, 4.4, 1.5, 0, 0, 6.2832); ctx.fill();
    drawGiftArt(g.type, gx, gy, 10);
  });
}

/* ── 묘비 옆 천사링 유령 — 품종 색 얼굴 + 뾰족한 꼬리 + 둥둥 ── */
function drawGraveGhost(m, side) {
  const sp = SPECIES[speciesOf(m.breed) || 'mix'] || SPECIES.mix;
  const bob = Math.sin(tick * 0.055 + (m.slotId || '').length * 1.7) * 3.2;
  const wave = Math.sin(tick * 0.09 + (m.slotId || '').charCodeAt(1)) * 1.2;
  ctx.save();
  ctx.translate(side * 36, -22 + bob);
  ctx.scale(PX, PX);
  ctx.globalAlpha = 0.94;
  const u = 2;                                    /* 픽셀 한 칸 = 2 아트px (미니 강아지보다 큼) */
  const g = function (dx, dy, w, h, c) { ctx.fillStyle = c; ctx.fillRect(dx * u, dy * u, w * u, h * u); };
  /* 천사링 */
  g(-5, -12, 10, 1, '#f6c25b');
  g(-4, -13, 8, 1, '#ffe965');
  g(-4, -11, 8, 1, '#c98a2e');
  /* 유령 몸통 (아래로 갈수록 물결) */
  g(-6, 2, 12, 7, '#f7f2ea');
  g(-5, 9, 10, 2, '#f7f2ea');
  g(-6 - wave, 11, 4, 2, '#efe6da');
  g(0 + wave, 11, 4, 2, '#efe6da');
  g(-3 + wave, 13, 3, 2, '#e6dccd');
  g(2 - wave, 13, 3, 1, '#e6dccd');
  /* 머리 (품종 색) */
  g(-6, -8, 12, 10, sp.c);
  g(-6, -8, 12, 2, sp.c);
  g(-5, -9, 10, 1, sp.c);
  /* 볼·이마 하이라이트 */
  g(-4, -6, 4, 2, '#fffaf2');
  /* 귀 (품종 포인트 색) */
  g(-8, -7, 2, 4, sp.a);
  g(6, -7, 2, 4, sp.a);
  g(-8, -8, 2, 1, sp.a);
  g(6, -8, 2, 1, sp.a);
  /* 눈·코·입 */
  g(-4, -3, 1, 2, '#2a1b22');
  g(3, -3, 1, 2, '#2a1b22');
  g(-1, -1, 2, 1, '#c99b80');
  g(-2, 1, 1, 1, '#c99b80');
  g(1, 1, 1, 1, '#c99b80');
  /* 볼터치 */
  ctx.globalAlpha = 0.5;
  g(-5, -1, 2, 1, '#f48fb1');
  g(3, -1, 2, 1, '#f48fb1');
  ctx.globalAlpha = 0.94;
  /* 발그레한 꼬리 끝 */
  g(-2, 14, 2, 1, '#f7f2ea');
  ctx.restore();
}

function drawMiniDog(x, y, color) {''')

open(p, 'w', encoding='utf-8').write(s)
print('patch4 ok')
