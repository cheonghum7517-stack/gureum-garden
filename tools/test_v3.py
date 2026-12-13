"""비석존 확장(v3) 기능 회귀 — 슬롯·통행·생성 모달·넓게 보기."""
import asyncio
import functools
import http.server
import json
import os
import socketserver
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8773
SHOTS = os.path.join(ROOT, '_shots')


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()

CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"

JS = r"""() => {
  const out = { problems: [] };
  const gs = SLOTS.filter(s => s.kind === 'grave');
  out.graveSlots = gs.length;
  out.cols = [...new Set(gs.map(s => s.col))].length;
  out.rows = [...new Set(gs.map(s => s.row))].length;
  const A = v => v * PX;
  // 1) 슬롯이 비석존 안 + 서로 겹치지 않음 (가로 56, 세로 66 아트px)
  const minDx = [], minDy = [];
  gs.forEach(s => {
    if (s.x < A(60) || s.x > A(1020) || s.y < A(900) || s.y > A(2040)) out.problems.push('slot outside zone ' + s.id);
    gs.forEach(o => {
      if (o === s) return;
      if (Math.abs(o.x - s.x) < A(56) && Math.abs(o.y - s.y) < A(66)) out.problems.push('slots overlap ' + s.id + '/' + o.id);
    });
    if (!walkable(s.x, s.y + 10)) out.problems.push('slot unreachable ' + s.id);
  });
  const colX = [...new Set(gs.map(s => Math.round(s.x / PX)))].sort((a, b) => a - b);
  const rowY = [...new Set(gs.map(s => Math.round(s.y / PX)))].sort((a, b) => a - b);
  out.colX = colX; out.rowY = rowY;
  out.spacingX = Math.round(Math.min(colX[1] - colX[0], colX[3] - colX[2])) + ' art px (비석 56px)';
  out.spacingY = Math.round(rowY[1] - rowY[0]) + ' art px (비석 66px)';
  out.zoneHeight = Math.round((A(2040) - A(900)) / PX) + ' art px';
  // 2) 쉼터 ↔ 비석 통행 (중앙 통로 · 문)
  out.route = [[540, 2600], [540, 2400], [540, 2160], [540, 2040], [540, 1980], [540, 1900], [540, 1000], [540, 940]]
    .map(p => p[0] + ',' + p[1] + ':' + walkable(A(p[0]), A(p[1])));
  out.routeBad = out.route.filter(r => r.endsWith('false'));
  // 3) 새 구역 경계 판정
  out.zones = [[675, A(400)], [675, A(800)], [675, A(1200)], [675, A(2039)], [675, A(2100)]].map(p => {
    player.y = p[1]; return playerZone();
  });
  player.y = A(1960);
  // 4) 생성 모달 — 마지막 자리 g47
  const s47 = slot('g47');
  out.g47 = s47 ? [s47.col, s47.row, s47.x / PX, s47.y / PX] : null;
  openCreate('g47');
  out.modalOpen = getComputedStyle(document.getElementById('create-modal')).display !== 'none';
  out.createSlot = createSlot && createSlot.id;
  out.createTitle = document.getElementById('cr-title').textContent;
  closeModal && closeModal('create-modal');
  // 5) 월드/카메라 경계
  out.world = [WORLD.w, WORLD.h];
  out.fitZoom = idealZoom();
  return out;
}"""


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)
        for label, vw, vh, mobile in (("mobile", 390, 844, True), ("pc", 1440, 900, False)):
            ctx = await b.new_context(viewport={"width": vw, "height": vh},
                                      device_scale_factor=2 if mobile else 1,
                                      is_mobile=mobile, has_touch=mobile)
            page = await ctx.new_page()
            errs = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            await page.add_init_script("localStorage.clear();"
                                       "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'morning',bgm:false}));")
            await page.goto("http://127.0.0.1:%d/index.html" % PORT, wait_until="load")
            await page.wait_for_timeout(1500)
            info = await page.evaluate(JS)
            print(label, json.dumps(info, ensure_ascii=False))
            print(label, 'ERRORS', errs)
            # 넓게 보기 토글 — 전체 맵이 한 화면에
            await page.evaluate("zoomTo = 0.28; zoom = 0.28; player.x = A(540); player.y = A(1500); player.tx = player.x; player.ty = player.y;")
            await page.wait_for_timeout(900)
            await page.screenshot(path=os.path.join(SHOTS, 'v3-fit-' + label + '.png'))
            await ctx.close()
        await b.close()

from playwright.async_api import async_playwright
asyncio.run(main())
