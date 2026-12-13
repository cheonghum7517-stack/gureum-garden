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


# ── drawBall ────────────────────────────────────────────────
rep('''/* ── 손으로 깎은 비석 —''', '''/* ── ⚽ 공 그리기 (그림자 + 회전) ── */
function drawBall(b) {
  const sy = b.y - b.z;
  ctx.fillStyle = 'rgba(0,0,0,0.22)';
  ctx.beginPath(); ctx.ellipse(b.x, b.y + 1, Math.max(2.6, 6.6 - b.z * 0.14), 2.2, 0, 0, 6.2832); ctx.fill();
  ctx.save(); ctx.translate(b.x, sy); ctx.rotate(b.spin);
  const r = b.r;
  ctx.fillStyle = b.kind === 'tennis' ? '#ffe965' : '#ff9cac';
  ctx.beginPath(); ctx.arc(0, 0, r, 0, 6.2832); ctx.fill();
  ctx.strokeStyle = 'rgba(42,27,34,0.85)'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, 6.2832); ctx.stroke();
  ctx.strokeStyle = 'rgba(255,252,240,0.95)'; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.arc(0, 0, r * 0.66, -0.85, 0.85); ctx.stroke();
  ctx.beginPath(); ctx.arc(0, 0, r * 0.66, Math.PI - 0.85, Math.PI + 0.85); ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,0.55)';
  ctx.beginPath(); ctx.arc(-r * 0.3, -r * 0.32, r * 0.3, 0, 6.2832); ctx.fill();
  ctx.restore();
}

/* ── 손으로 깎은 비석 —''')

# ── buildShelterPets 와 함께 구름나라 아이들도 재구성 ──
rep('''      greetCool: 0, greetStart: 0, greetX: hx, greetY: hy
    });
  });
}''', '''      greetCool: 0, greetStart: 0, greetX: hx, greetY: hy
    });
  });
  buildCloudPets();
}''')

# ── 광고 CSS: 단위가 없으면 자리 자체를 감춘다 ──
rep('''@media (min-width: 960px) {
  .ad-wrap { display: none; }
  .ad-side-wrap { display: flex; }
  .hud-top { top: calc(14px + var(--safe-top)); }
}''', '''/* 광고 단위(ADFIT_UNIT)가 비어 있으면 광고 자리·여백을 아예 감춘다.
   단위를 채우면 initAds() 가 .on 을 붙여 다시 보인다. */
.ad-wrap, .ad-side-wrap { display: none; }
.ad-wrap.on { display: flex; }
body.ads-top .hud-top { top: calc(62px + var(--safe-top)); }
@media (min-width: 960px) {
  .ad-wrap.on { display: none; }
  .ad-side-wrap.on { display: flex; }
  .hud-top { top: calc(14px + var(--safe-top)); }
}''')
rep('''  position: fixed; top: calc(62px + var(--safe-top)); left: 50%; transform: translateX(-50%);''',
    '''  position: fixed; top: calc(10px + var(--safe-top)); left: 50%; transform: translateX(-50%);''')

# ── initAds: 실제 단위가 있을 때만 켜기 ──
rep('''function initAds() {
  const isPc = window.innerWidth >= 960;
  const unit = String(isPc ? (APP_CONFIG.ADFIT_PC_UNIT || '') : (APP_CONFIG.ADFIT_UNIT || '')).trim();
  const ins = $(isPc ? 'adfit-pc-ins' : 'adfit-ins');
  const ph = $(isPc ? 'ad-side-ph' : 'ad-ph');
  if (!unit || !ins) return;''',
'''function initAds() {
  const isPc = window.innerWidth >= 960;
  const unit = String(isPc ? (APP_CONFIG.ADFIT_PC_UNIT || '') : (APP_CONFIG.ADFIT_UNIT || '')).trim();
  const ins = $(isPc ? 'adfit-pc-ins' : 'adfit-ins');
  const ph = $(isPc ? 'ad-side-ph' : 'ad-ph');
  const wrap = isPc ? $('ad-side-left') : document.querySelector('.ad-wrap');
  /* 광고 미승인 상태 — 자리도 여백도 만들지 않는다 */
  if (!unit || !ins) {
    if (wrap) wrap.classList.remove('on');
    document.body.classList.remove('ads-top');
    return;
  }
  if (wrap) wrap.classList.add('on');
  if (!isPc) document.body.classList.add('ads-top');
  else document.body.classList.remove('ads-top');''')

# ── PC 화면에 맞춘 초기 배율 ──
rep('''let zoom = 1, zoomTo = 1;''', '''let zoom = 1, zoomTo = 1;
/* PC 넓은 화면에서는 정원이 화면을 시원하게 채우도록 조금 당겨 본다 */
function idealZoom() {
  if (window.innerWidth >= 960) return clamp(Math.max(window.innerWidth / 1240, window.innerHeight / 1080), 0.95, 1.45);
  return 1;
}''')
rep('''/* ───────── 13. 시작 ───────── */
cam.x = clamp(player.x - W / zoom / 2, 0, Math.max(0, WORLD.w - W / zoom));''',
'''/* ───────── 13. 시작 ───────── */
zoom = zoomTo = idealZoom();
cam.x = clamp(player.x - W / zoom / 2, 0, Math.max(0, WORLD.w - W / zoom));''')

# ── ⚽ 공 배치 (쉼터 4 · 구름나라 3) ──
rep('''paintMe();
buildShelterPets();''', '''paintMe();
buildShelterPets();
/* ⚽ 쉼터·구름나라에 공을 몇 개 놓아 둔다 */
[[A(300), A(2150)], [A(560), A(2262)], [A(770), A(2140)], [A(430), A(2318)]]
  .forEach(function (pt) { balls.push(makeBall(pt[0], pt[1], 'meadow')); });
[[A(290), A(400)], [A(560), A(470)], [A(780), A(370)]]
  .forEach(function (pt) { balls.push(makeBall(pt[0], pt[1], 'cloudland')); });''')

open(p, 'w', encoding='utf-8').write(s)
print('patch7 ok')
