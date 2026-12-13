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


# ── 이웃 아이들: 이제 모두 아래(비석·쉼터)에서만 산책한다 ──
rep('''  { id: 'n5', name: '몽이', breed: '시츄', sp: 'shih', parent: '몽이집사', zone: 'cloud', hx: 300, hy: 640, x: 300, y: 640, color: '#e9dcc4', accent: '#b09a76', line: '묘비 사이를 천천히 걷는 걸 좋아해요.' }''',
    '''  { id: 'n5', name: '몽이', breed: '시츄', sp: 'shih', parent: '몽이집사', zone: 'grave', hx: A(700), hy: A(1460), x: A(700), y: A(1460), color: '#e9dcc4', accent: '#b09a76', line: '묘비 사이를 천천히 걷는 걸 좋아해요.' }''')
rep("""zone: 'meadow', hx: 300, hy: 1560, x: 300, y: 1560""", """zone: 'meadow', hx: A(300), hy: A(2040), x: A(300), y: A(2040)""")
rep("""zone: 'meadow', hx: 640, hy: 1580, x: 640, y: 1580""", """zone: 'meadow', hx: A(820), hy: A(2060), x: A(820), y: A(2060)""")
rep("""zone: 'meadow', hx: 470, hy: 1520, x: 470, y: 1520""", """zone: 'meadow', hx: A(520), hy: A(2020), x: A(520), y: A(2020)""")
rep("""zone: 'meadow', hx: 220, hy: 1490, x: 220, y: 1490""", """zone: 'meadow', hx: A(220), hy: A(2000), x: A(220), y: A(2000)""")

# ── 살아있는 아이의 다리 경계 ──
rep('''  const greeting = !!(ownDog.greetWith && Date.now() < ownDog.greetUntil);
  const sideX = player.x - player.dir * 30;
  const sideY = player.y + 2;                 /* 보호자 발선과 같은 바닥선 — 공중부양 방지 */
  const ddx = sideX - ownDog.x, ddy = sideY - ownDog.y;''',
'''  const greeting = !!(ownDog.greetWith && Date.now() < ownDog.greetUntil);
  let sideX = player.x - player.dir * 30;
  let sideY = player.y + 2;                   /* 보호자 발선과 같은 바닥선 — 공중부양 방지 */
  /* 살아있는 아이는 무지개다리를 넘지 못한다 — 비석 쪽 다리 어귀에서 기다린다 */
  let ogWaiting = false;
  if (player.y < BRIDGE_EDGE.grave.y - 10) {
    sideX = BRIDGE_EDGE.grave.x + (player.x >= BRIDGE_EDGE.grave.x ? 18 : -18);
    sideY = BRIDGE_EDGE.grave.y + 12;
    ogWaiting = true;
    ownDog.greetWith = null; ownDog.greetUntil = 0;
  }
  const ddx = sideX - ownDog.x, ddy = sideY - ownDog.y;''')

rep('''  if (!greeting) {
    if (ownDog.walking) ownDog.pose = 'walk';
    else if (ownDog.pose === 'walk' || ownDog.pose === 'greet') ownDog.pose = 'idle';
  }''', '''  if (!greeting) {
    if (ownDog.walking) ownDog.pose = 'walk';
    else if (ogWaiting) { ownDog.pose = 'sit'; ownDog.dir = (player.x >= ownDog.x ? 1 : -1); }
    else if (ownDog.pose === 'walk' || ownDog.pose === 'greet' || ownDog.pose === 'sit') ownDog.pose = 'idle';
  }''')

# ── updateDogs: 구름나라 아이들도 함께 갱신 ──
rep('''function updateDogs() {
  NEIGHBORS.forEach(function (d) {
    updatePet(d, d.zone === 'cloud' ? WALK.cloud : WALK.meadow, 92, 0.72);
  });
  shelterPets.forEach(function (p) { updatePet(p, WALK.meadow, 30, 0.5); });
}''', '''function updateDogs() {
  NEIGHBORS.forEach(function (d) {
    updatePet(d, d.zone === 'grave' ? WALK.grave : WALK.meadow, 92, 0.72);
  });
  shelterPets.forEach(function (p) { updatePet(p, WALK.meadow, 30, 0.5); });
  updateCloudPets();
}''')

# ── 구름나라 아이들 · 공 물리 · 던지기 UI · 물어오기 AI ──
rep('''/* 인사할 때 머리 위 냄새 맡는 표시 */''', '''/* ───────── 구름나라 — 떠난 아이들 ───────── */
const cloudPets = [];
function buildCloudPets() {
  const keep = {};
  cloudPets.forEach(function (p) { keep[p.id] = p; });
  cloudPets.length = 0;
  const graves = memorials.filter(function (m) { return m.kind === 'grave'; });
  const spots = [[A(250), A(430)], [A(540), A(300)], [A(830), A(430)], [A(360), A(560)],
                 [A(720), A(560)], [A(200), A(300)], [A(880), A(300)], [A(540), A(520)],
                 [A(450), A(250)], [A(640), A(250)], [A(300), A(520)], [A(780), A(520)]];
  graves.forEach(function (m, i) {
    const sp = spots[i % spots.length];
    const hx = sp[0] + ((i % 3) - 1) * 18, hy = sp[1] + ((i % 2) ? 10 : -6);
    const ex = keep['cp-' + m.id];
    const base = {
      id: 'cp-' + m.id, mem: m, sp: speciesOf(m.breed) || 'pome', zone: 'cloudland',
      hx: hx, hy: hy, x: hx, y: hy, tx: hx, ty: hy, dir: 1, pose: 'idle',
      act: 'idle', actUntil: 0, phase: Math.random() * 6.28, mine: !!m.mine,
      fx: 0, fxUntil: 0
    };
    cloudPets.push(ex ? Object.assign(ex, base) : base);
  });
  if (!cloudPets.some(function (p) { return p.mine; }) && cloudPets.length) cloudPets[0].mine = true;
}
/* 머리 위 말풍선 표시 — 전화 받는 중 · 편지 읽는 중 */
function drawCloudPetFX(p) {
  if (p.fx === 'phone') {
    const bob = Math.sin(tick * 0.18) * 1.6;
    ctx.font = '11px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('📞', p.x - 12, p.y - 44 + bob);
    ctx.fillStyle = 'rgba(200,220,255,0.85)';
    ctx.font = '9px sans-serif';
    ctx.fillText('〰', p.x - 2, p.y - 46 + bob);
    ctx.fillText('〰', p.x + 6, p.y - 44 + bob);
  } else if (p.fx === 'letter') {
    const bob = Math.sin(tick * 0.12) * 1.2;
    ctx.font = '11px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('💌', p.x + 12, p.y - 4 + bob);
    if (Math.sin(tick * 0.09) > 0.86) {
      ctx.fillStyle = 'rgba(244,143,177,0.9)';
      ctx.font = '9px sans-serif';
      ctx.fillText('♥', p.x + 16, p.y - 20 + bob);
    }
  }
}
function updateCloudPets() {
  const inCloud = playerZone() === 'cloudland';
  const now = Date.now();
  cloudPets.forEach(function (p) {
    const chasing = balls.some(function (b) { return b.zone === 'cloudland' && b.chase && !b.carrier; });
    if (!inCloud) {
      /* 보호자가 다리를 건너 내려가면 — 구름나라 쪽 어귀에서 기다린다 */
      p.state = 'wait';
      p.fx = 0;
      const tx = BRIDGE_EDGE.cloud.x + (p.mine ? 20 : -20), ty = BRIDGE_EDGE.cloud.y - 10;
      const dx = tx - p.x, dy = ty - p.y, dd = Math.hypot(dx, dy);
      if (dd > 3) {
        p.x += (dx / dd) * Math.min(1.0, dd * 0.16);
        p.y += (dy / dd) * Math.min(1.0, dd * 0.16);
        p.pose = 'walk'; p.dir = dx > 0 ? 1 : -1;
      } else { p.pose = 'sit'; p.dir = 0; }
      return;
    }
    if (chasing || p.carry) return;           /* 공 쟁탈 중에는 따라다니지 않는다 */
    if (p.mine) {
      /* 내 아이 — 보호자 곁에 딱 붙어 다닌다 */
      p.state = 'follow';
      const side = player.dir >= 0 ? -26 : 26;
      const tx = clamp(player.x + side, WALK.cloudland.x + 12, WALK.cloudland.x + WALK.cloudland.w - 12);
      const ty = clamp(player.y + 4, WALK.cloudland.y + 14, WALK.cloudland.y + WALK.cloudland.h - 10);
      const dx = tx - p.x, dy = ty - p.y, dd = Math.hypot(dx, dy);
      if (dd > 3) {
        const spd = Math.min(dd, Math.max(1.6, Math.min(player.speed * 1.3, dd * 0.4)));
        p.x += (dx / dd) * spd; p.y += (dy / dd) * spd;
        p.pose = 'walk'; p.dir = dx > 0 ? 1 : -1;
      } else { p.pose = 'idle'; p.dir = player.dir; }
      p.fx = 0;
      return;
    }
    /* 남의 아이 — 자기 자리 근처에서 전화·편지 놀이를 하며 산책 */
    if (now > p.actUntil) {
      const roll = Math.random();
      p.act = roll < 0.22 ? 'phone' : roll < 0.44 ? 'letter' : roll < 0.72 ? 'walk' : 'idle';
      p.actUntil = now + 2200 + Math.random() * 2600;
      p.fx = p.act === 'phone' ? 'phone' : p.act === 'letter' ? 'letter' : 0;
      if (p.act === 'walk') {
        const a = Math.random() * 6.2832, rad = 40 + Math.random() * 90;
        p.tx = clamp(p.hx + Math.cos(a) * rad, WALK.cloudland.x + 20, WALK.cloudland.x + WALK.cloudland.w - 20);
        p.ty = clamp(p.hy + Math.sin(a) * rad * 0.6, WALK.cloudland.y + 24, WALK.cloudland.y + WALK.cloudland.h - 16);
      } else { p.tx = p.x; p.ty = p.y; }
    }
    if (p.act === 'walk') {
      const dx = p.tx - p.x, dy = p.ty - p.y, dd = Math.hypot(dx, dy);
      if (dd > 1.6) { p.x += (dx / dd) * 0.62; p.y += (dy / dd) * 0.62; p.dir = dx > 0 ? 1 : -1; p.pose = 'walk'; }
      else { p.pose = 'idle'; p.act = 'idle'; p.actUntil = now + 600; }
    } else if (p.act === 'phone') { p.pose = 'sit'; }
    else if (p.act === 'letter') { p.pose = 'sit'; }
    else { p.pose = 'idle'; }
  });
}

/* ───────── ⚽ 공 — 굴러가고, 차이고, 던져지고, 물려온다 ───────── */
const BALL_R = 7;
const balls = [];
const ballState = { holding: null, chaseUntil: 0 };
function makeBall(x, y, zone) {
  return {
    x: x, y: y, z: 0, vx: 0, vy: 0, vz: 0, spin: 0, r: BALL_R, zone: zone,
    carrier: null, chase: false, thrownAt: 0, holdUntil: 0, kind: Math.random() < 0.5 ? 'tennis' : 'candy'
  };
}
function dropBall(b, vx, vy) {
  b.carrier = null; b.chase = false; b.thrownAt = 0;
  b.vx = vx || 0; b.vy = vy || 0; b.vz = 2.2;
}
function updateBalls(dt) {
  const now = Date.now();
  balls.forEach(function (b) {
    if (b === ballState.holding) { return; }
    if (b.carrier) {
      /* 입에 문 동안 — 강아지 얼굴 앞에 붙어서 따라간다 */
      const c = b.carrier;
      b.x = c.x + (c.dir >= 0 ? 9 : -9);
      b.y = c.y - 12;
      b.z = 0; b.spin += 0.16 * dt;
      if (b.holdUntil && now > b.holdUntil) {
        if (c.isOwn) { dropBall(b, 0.6 * (player.x > b.x ? 1 : -1), 0.4); }
        else { dropBall(b, (Math.random() - 0.5) * 1.4, (Math.random() - 0.5) * 1.2); }
        c.carry = null; c.actUntil = now + 1800;
      }
      return;
    }
    /* 물리 — dt 보정으로 120Hz 에서도 같은 속도 */
    b.x += b.vx * dt; b.y += b.vy * dt;
    if (b.z > 0 || b.vz !== 0) {
      b.z += b.vz * dt; b.vz -= 0.62 * dt;
      if (b.z <= 0) {
        b.z = 0;
        if (Math.abs(b.vz) > 0.9) { b.vz = -b.vz * 0.45; b.vx *= 0.82; b.vy *= 0.82; }
        else { b.vz = 0; b.vx *= 0.86; b.vy *= 0.86; }
      }
    }
    const fr = Math.pow(0.94, dt);
    b.vx *= fr; b.vy *= fr;
    b.spin += (b.vx + b.vy) * 0.06 * dt;
    if (Math.abs(b.vx) < 0.02) b.vx = 0;
    if (Math.abs(b.vy) < 0.02) b.vy = 0;

    /* 구역 경계 — 맵 밖으로 사라지지 않게 부드럽게 튕긴다 */
    const rect = b.zone === 'cloudland' ? WALK.cloudland : WALK.meadow;
    const minX = rect.x + b.r + 2, maxX = rect.x + rect.w - b.r - 2;
    const minY = rect.y + b.r + 2, maxY = rect.y + rect.h - b.r - 2;
    if (b.x < minX) { b.x = minX; b.vx = Math.abs(b.vx) * 0.6; }
    if (b.x > maxX) { b.x = maxX; b.vx = -Math.abs(b.vx) * 0.6; }
    if (b.y < minY) { b.y = minY; b.vy = Math.abs(b.vy) * 0.6; }
    if (b.y > maxY) { b.y = maxY; b.vy = -Math.abs(b.vy) * 0.6; }

    /* 보호자가 걸어가며 스치면 그 방향으로 밀린다 */
    const dx = b.x - player.x, dy = b.y - player.y;
    const d = Math.hypot(dx, dy);
    if (d < 17 && d > 0.1) {
      const push = player.moving ? 1.9 : 0.9;
      b.vx += (dx / d) * push * dt;
      b.vy += (dy / d) * push * dt;
      if (!b.thrownAt) b.chase = false;
    }
    /* 공 쟁탈 — 강아지들이 몰려와 물려고 한다 */
    chaseBall(b, dt);
  });
}
function ballPets(b) {
  /* 같은 구역에 있는 강아지들 */
  if (b.zone === 'cloudland') return cloudPets;
  const list = shelterPets.slice();
  return list;
}
function chaseBall(b, dt) {
  if (!b.chase) return;
  const now = Date.now();
  if (now - b.thrownAt > 9000) { b.chase = false; return; }
  const pets = ballPets(b);
  let nearest = null, nd = 1e9;
  pets.forEach(function (p) {
    if (p.carry) return;
    const dx = b.x - p.x, dy = b.y - p.y, d = Math.hypot(dx, dy);
    if (d < nd) { nd = d; nearest = p; }
    if (d > 14) {
      const spd = Math.min(d, (p.isOwn ? 1.9 : 1.5)) * dt;
      p.x += (dx / d) * spd;
      p.y += (dy / d) * spd;
      p.pose = 'walk'; p.dir = dx > 0 ? 1 : -1;
      p.fx = 0;
    }
  });
  /* 살아있는 내 아이도 이 공에 달려든다 */
  if (b.zone === 'meadow' && playerZone() !== 'cloudland') {
    const dx = b.x - ownDog.x, dy = b.y - ownDog.y, d = Math.hypot(dx, dy);
    if (d < 320 && d > 13) {
      const spd = Math.min(d, 2.0) * dt;
      ownDog.x += (dx / d) * spd; ownDog.y += (dy / d) * spd;
      ownDog.walking = true; ownDog.pose = 'walk'; ownDog.dir = dx > 0 ? 1 : -1;
    }
  }
  /* 누군가 먼저 물면 쟁탈전 종료 */
  if (nd < 15) {
    let winner = nearest;
    const mineDog = b.zone === 'meadow'
      ? (Math.hypot(b.x - ownDog.x, b.y - ownDog.y) < 34 ? ownDog : null)
      : cloudPets.filter(function (p) { return p.mine; })[0];
    const mineNear = mineDog && Math.hypot(b.x - mineDog.x, b.y - mineDog.y) < 34;
    if (mineNear && (!nearest || nearest.isOwn || Math.random() < 0.55)) winner = mineDog;
    if (!winner) return;
    b.carrier = winner;
    winner.carry = b;
    b.chase = false;
    b.thrownAt = 0;
    const isMine = winner === ownDog || winner.mine;
    if (isMine) {
      winner.isOwn = true;
      b.holdUntil = 0;
      toast('성공! 🎾');
      addHearts(b.x, b.y - 20, 3);
    } else {
      b.holdUntil = Date.now() + 3000;
      toast('실패ㅠ');
      if (b.zone === 'cloudland') winner.fx = 0;
    }
  }
}
/* 내 아이가 문 공은 보호자에게 물어온다 */
function deliverBalls() {
  balls.forEach(function (b) {
    const c = b.carrier;
    if (!c || !(b === ballState.holding)) {
      if (c && (c === ownDog || c.mine)) {
        const dx = player.x - c.x, dy = player.y - c.y, d = Math.hypot(dx, dy);
        if (d > 22) {
          c.x += (dx / d) * Math.min(d, 2.2) * (dtGlobal || 1);
          c.y += (dy / d) * Math.min(d, 2.2) * (dtGlobal || 1);
          if (c.walking !== undefined) c.walking = true;
          c.pose = 'walk'; c.dir = dx > 0 ? 1 : -1;
          b.holdUntil = 0;
        } else {
          /* 발 앞에 툭 — 이제 보호자가 들고 8방향으로 던질 수 있다 */
          dropBall(b, (Math.random() - 0.5) * 0.6, 0.8);
          c.carry = null;
          if (c === ownDog) { c.pose = 'bark'; c.walking = false; }
          ballState.holding = b;
          showThrowUI(b);
        }
      }
    }
  });
}
/* 보호자가 공을 줍는다 */
function pickUpBall(b) {
  if (!b || b.carrier) return;
  balls.forEach(function (x) { if (x !== b) x.chase = false; });
  ballState.holding = b;
  b.vx = b.vy = b.vz = 0; b.z = 0; b.chase = false; b.thrownAt = 0;
  showThrowUI(b);
  toast('공을 들었어요 — 화살표를 눌러 던져 보세요 🎾');
}
/* 8방향 던지기 */
let throwUI = null;
function ensureThrowUI() {
  if (throwUI) return throwUI;
  throwUI = document.createElement('div');
  throwUI.id = 'throw-ui';
  throwUI.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:26;display:none;';
  THROW_DIRS.forEach(function (d, i) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = d.ico;
    btn.setAttribute('data-throw', String(i));
    btn.style.cssText = 'position:absolute;pointer-events:auto;width:38px;height:38px;border-radius:50%;' +
      'border:1px solid rgba(246,194,91,0.55);background:rgba(16,23,35,0.82);color:#f6c25b;' +
      'font:800 16px Pretendard,sans-serif;transform:translate(-50%,-50%);cursor:pointer;' +
      'box-shadow:0 2px 10px rgba(0,0,0,0.35);';
    btn.addEventListener('click', function (ev) {
      ev.stopPropagation();
      throwBall(THROW_DIRS[i]);
    });
    throwUI.appendChild(btn);
  });
  document.body.appendChild(throwUI);
  return throwUI;
}
function showThrowUI(b) {
  const ui = ensureThrowUI();
  ui.style.display = 'block';
  ui.setAttribute('data-ball', String(balls.indexOf(b)));
}
function hideThrowUI() {
  if (throwUI) throwUI.style.display = 'none';
}
function positionThrowUI() {
  if (!throwUI || throwUI.style.display === 'none') return;
  const sx = (player.x - cam.x) * zoom;
  const sy = (player.y + TOP - cam.y) * zoom;
  const R = Math.min(96, Math.max(72, Math.min(W, H) * 0.16));
  const btns = throwUI.querySelectorAll('[data-throw]');
  for (let i = 0; i < btns.length; i++) {
    const d = THROW_DIRS[i];
    btns[i].style.left = (sx + d.dx * R) + 'px';
    btns[i].style.top = (sy - 26 + d.dy * R) + 'px';
  }
}
function throwBall(dir) {
  const b = ballState.holding;
  if (!b) { hideThrowUI(); return; }
  ballState.holding = null;
  hideThrowUI();
  const power = 4.6;
  b.vx = dir.dx * power;
  b.vy = dir.dy * power * 0.85;
  b.vz = 3.4;
  b.z = 4;
  b.thrownAt = Date.now();
  b.chase = true;
  b.carrier = null;
  addHearts(player.x, player.y - 26, 2);
}

/* 인사할 때 머리 위 냄새 맡는 표시 */''')

open(p, 'w', encoding='utf-8').write(s)
print('patch5 ok')
