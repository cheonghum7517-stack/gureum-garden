"""최종 기능 검증 — 구역 이동 경로 · 공 물리/던지기 · 강아지 쟁탈 · 경계 대기."""
import asyncio
import functools
import http.server
import os
import socketserver
import threading

from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8775


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox"], executable_path="/workspace/work/chrome-dl/chrome-linux64/chrome", env=env)
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        page = await ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        await page.add_init_script("localStorage.clear();localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'morning'}));")
        await page.goto("http://127.0.0.1:%d/index.html" % PORT, wait_until="load")
        await page.wait_for_timeout(1200)

        path = await page.evaluate("""(() => {
          const out = [];
          for (let art = 2380; art >= 200; art -= 10) {
            const ok = walkable(A(540), A(art));
            out.push([art, ok]);
          }
          const gaps = out.filter(p => !p[1]).map(p => p[0]);
          return { blocked: gaps, total: out.length };
        })()""")
        print('center path blocked at art y:', path['blocked'])

        zones = await page.evaluate("""(() => {
          const at = y => { player.y = A(y); return playerZone(); };
          return [at(300), at(800), at(1000), at(1400), at(2000)].map((z,i)=>[ [300,800,1000,1400,2000][i], z ]);
        })()""")
        print('zones:', zones)

        # 공 던지기 → 강아지 쟁탈 (성공/실패 토스트)
        res = await page.evaluate("""(() => {
          player.x = A(540); player.y = A(1800); player.tx = player.x; player.ty = player.y;
          const b = balls[0];
          b.x = A(560); b.y = A(1820); b.zone = 'meadow'; b.z = 0;
          pickUpBall(b);
          const ui = document.getElementById('throw-ui');
          const btn = ui.querySelector('[data-throw="2"]');
          btn.click();
          return { uiShown: ui.style.display, vx: +b.vx.toFixed(2), vz: +b.vz.toFixed(2), chase: b.chase };
        })()""")
        print('throw:', res)
        await page.wait_for_timeout(2600)
        chase = await page.evaluate("""(() => {
          const b = balls[0];
          return { carrier: b.carrier ? (b.carrier.id || b.carrier.name) : null,
                   toast: document.getElementById('toast').textContent,
                   holding: !!ballState.holding,
                   aggro: shelterPets.filter(p=>p.aggro).length };
        })()""")
        print('chase:', chase)

        # 경계 — 살아있는 아이 / 떠난 아이
        await page.evaluate("player.x=A(540); player.y=A(760); player.tx=player.x; player.ty=player.y;")
        await page.wait_for_timeout(2200)
        edge = await page.evaluate("""(() => {
          const mine = cloudPets.find(p=>p.mine);
          return { playerZone: playerZone(),
                   ownDogY: Math.round(ownDog.y), graveEdge: Math.round(BRIDGE_EDGE.grave.y),
                   ownDogPose: ownDog.pose,
                   cloudPet: mine ? {y: Math.round(mine.y), edge: Math.round(BRIDGE_EDGE.cloud.y), pose: mine.pose} : null };
        })()""")
        print('bridge edges:', edge)

        await page.screenshot(path=os.path.join(ROOT, '_shots', 'final-bridge.png'))
        print('ERRORS', errs[:5])
        await b.close()

asyncio.run(main())
