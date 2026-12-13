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


# ── 지면: 표지판 · 가로등 ───────────────────────────────────
rep('''function drawGround() {
  drawMapArt();
  drawSign(330, 726, '구름 정원', '별빛 묘비 · 15자리');
  drawSign(596, 932, '꽃잔디 쉼터', '이웃 아이들 · 6자리');
  [180, 320, 600, 720].forEach(function (x) { drawLamp(x, 1452); });
}''', '''function drawGround() {
  drawMapArt();
  /* 네 구역 표지판 */
  drawSign(A(700), A(690), '구름나라', '떠난 아이들의 구름 놀이터');
  drawSign(A(742), A(1058), '추모 비석', '별빛 묘비 · ' + GRAVE_SLOT_COUNT + '자리');
  drawSign(A(452), A(1692), '꽃잔디 쉼터', '곁에 있는 아이 · ' + SHELTER_SLOT_COUNT + '자리');
  /* 가로등 — 구름나라 · 비석 정원 · 산책존 */
  [A(240), A(840)].forEach(function (x) { drawLamp(x, A(600)); });
  [A(268), A(812)].forEach(function (x) { drawLamp(x, A(2110)); });
  [A(150), A(930)].forEach(function (x) { drawLamp(x, A(1760)); });
}''')

# ── 공중전화 · (삭제)엎드린 아이 · 우체통 여러 개 · 게시판 크게 · 벤치 여러 개 ──
old_objs = s[s.index('/* ── 엎드려 쉬는 아이 ── */'):s.index('/* ── 손으로 깎은 비석 —')]
new_objs = '''/* ── 우체통 — 구역마다 하나씩 ── */
function drawMailbox(mb) {
  ctx.save(); ctx.translate(mb.x, mb.y); ctx.scale(PX, PX);
  drawArtObj('mailbox');
  ctx.restore();
  labelChip(mb.x, mb.y - 54, '📮 우체통');
}

/* ── 게시판 — 한눈에 보이게 크게 ── */
function drawBoardObj() {
  const x = OBJ.board.x, y = OBJ.board.y, k = 1.6;
  ctx.save(); ctx.translate(x, y); ctx.scale(PX * k, PX * k);
  drawArtObj('board');
  ctx.restore();
  labelChip(x, y - 54 * k - 8, '🐾 꼬순내 자랑');
}

/* ── 벤치 ── */
function drawBenchAt(b) {
  ctx.save(); ctx.translate(b.x, b.y); ctx.scale(PX, PX);
  drawArtObj('bench');
  ctx.restore();
}

/* ── ☁️ 구름별 추억 도착함 — 녹음·편지가 쌓이는 곳 ── */
function archiveCounts() {
  let voices = [];
  try { const raw = load('gureum.garden.v1.voices', []); voices = Array.isArray(raw) ? raw : []; } catch (e) { voices = []; }
  const letters = memorials.filter(function (m) { return m.kind === 'grave' && m.letter; });
  return { voices: voices.length, letters: letters.length };
}
function drawArchive() {
  const x = OBJ.archive.x, y = OBJ.archive.y;
  const cnt = archiveCounts();
  const n = Math.min(18, cnt.voices + Math.min(6, cnt.letters));
  const fl = 0.8 + 0.2 * Math.sin(tick * 0.06);
  const glow = ctx.createRadialGradient(x, y - 52, 2, x, y - 52, 54);
  glow.addColorStop(0, 'rgba(246,194,91,' + (0.16 * fl).toFixed(3) + ')');
  glow.addColorStop(1, 'rgba(246,194,91,0)');
  ctx.fillStyle = glow;
  ctx.beginPath(); ctx.arc(x, y - 52, 54, 0, 6.2832); ctx.fill();

  ctx.save(); ctx.translate(x, y); ctx.scale(PX, PX);
  const px = 1;
  const g = function (dx, dy, w, h, c) { ctx.fillStyle = c; ctx.fillRect(dx, dy, w, h); };
  /* 받침 구름 */
  g(-34, -12, 68, 12, '#f3dfc0');
  g(-30, -16, 60, 6, '#fdeed5');
  g(-34, -2, 68, 2, '#dfc09e');
  /* 우체국 상자 */
  g(-26, -54, 52, 40, '#fdeed5');
  g(-26, -54, 52, 3, '#fffaef');
  g(-26, -18, 52, 4, '#ebcbae');
  g(-30, -58, 60, 6, '#f6c25b');           /* 지붕 */
  g(-30, -58, 60, 2, '#ffeaa8');
  g(-24, -52, 48, 2, '#dfc09e');
  /* 투입구 */
  g(-12, -44, 24, 5, '#2a1b22');
  g(-11, -43, 22, 3, '#4a3550');
  /* 별 표시 */
  g(-2, -34, 4, 4, '#f6c25b');
  g(-1, -35, 2, 6, '#ffeaa8');
  /* 유리창 불빛 */
  g(-20, -28, 10, 8, '#ffeaa8');
  g(10, -28, 10, 8, '#ffeaa8');
  /* 쌓여 있는 편지·음성 캡슐 */
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / 6), col = i % 6;
    const bx = -22 + col * 8 + (row % 2) * 3;
    const by = -14 - row * 5;
    if (i % 3 === 2) {                       /* 음성 캡슐 */
      g(bx, by - 4, 4, 5, '#b8abdc');
      g(bx, by - 5, 4, 1, '#e4e0ea');
    } else {                                 /* 편지 봉투 */
      g(bx, by - 3, 6, 4, '#fff6e8');
      g(bx, by - 3, 6, 1, '#ff9cac');
      g(bx + 2, by - 2, 2, 1, '#c99b80');
    }
  }
  ctx.restore();
  labelChip(x, y - 72, '☁️ 추억 도착함');
}
function openArchive() {
  const c = archiveCounts();
  let voices = [];
  try { const raw = load('gureum.garden.v1.voices', []); voices = Array.isArray(raw) ? raw : []; } catch (e) { voices = []; }
  const list = voices.slice(-4).reverse().map(function (v) {
    return '<div style="border:1px solid var(--line);border-radius:9px;padding:9px;margin-bottom:7px;background:#0f1622;font-size:11.5px;color:#dbe6f3;">' +
      '🎙️ <b style="color:#f6c25b;">' + esc(v.name || '이름 없는 목소리') + '</b> · ' + (v.dur ? Math.round(v.dur) + '초' : '녹음') +
      '<div style="font-size:10.5px;color:#93a3b8;margin-top:3px;">' + esc(v.at ? new Date(v.at).toLocaleString('ko-KR') : '') + '</div></div>';
  }).join('');
  openInfo('☁️ 구름나라에 도착한 마음',
    '편지 ' + c.letters + '통 · 목소리 ' + c.voices + '건이 모여 있어요',
    (c.voices || c.letters ?
      '<p style="line-height:1.7;">구름나라 우체국 앞에 도착한 마음들이 차곡차곡 쌓여 있어요.</p>' + list
      : '<p style="line-height:1.75;">아직 도착한 마음이 없어요. ☎️ 공중전화로 목소리를 남기거나 📮 우체통에 편지를 부치면, 구름나라 이곳에 하나씩 쌓여요.</p>'),
    '공중전화로 가기', function () {
      closeModal('info-modal');
      player.tx = OBJ.booth.x + 40; player.ty = OBJ.booth.y + 8;
    });
}

'''
s = s.replace(old_objs, new_objs)

# drawBooth 안내문의 우체통 좌표 참조 수정
rep("""      player.tx = OBJ.mailbox.x + 26; player.ty = OBJ.mailbox.y + 8;""",
    """      const mb = OBJ.mailboxes[2]; player.tx = mb.x + 26; player.ty = mb.y + 8;""")

open(p, 'w', encoding='utf-8').write(s)
print('patch3 ok')
