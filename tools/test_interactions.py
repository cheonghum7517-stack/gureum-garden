"""상호작용 검증 — 공 줍기/8방향 던지기/물어오기/다리 경계/구름나라 아이."""
import asyncio
import functools
import http.server
import os
import socketserver
import threading

from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8771
SHOTS = os.path.join(ROOT, '_shots')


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

        # ── 1. 묘비 곁 유령 클로즈업 (하늘 묘비 = g0)
        await page.evaluate("player.x=A(160)+60; player.y=A(1100); player.tx=player.x; player.ty=player.y;")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SHOTS, 'close-ghost.png'))

        # ── 2. 공 줍기 → 8방향 UI
        await page.evaluate("pickUpBall(balls[0]);")
        await page.wait_for_timeout(400)
        ui = await page.evaluate("(() => { const u=document.getElementById('throw-ui'); return u ? {shown: u.style.display, n: u.querySelectorAll('[data-throw]').length} : null })()")
        print('throw ui:', ui)
        await page.screenshot(path=os.path.join(SHOTS, 'throw-ui.png'))
        await page.evaluate("document.querySelector('#throw-ui [data-throw=\"2\"]').click()")
        await page.wait_for_timeout(500)
        st = await page.evaluate("(() => { const b=balls[0]; return {vx:+b.vx.toFixed(2), vy:+b.vy.toFixed(2), chase:b.chase, z:+b.z.toFixed(1), carrier:b.carrier?b.carrier.id:null, err: loop._err||0} })()")
        print('after throw:', st)
        await page.screenshot(path=os.path.join(SHOTS, 'after-throw.png'))

        # ── 3. 다리 경계 — 보호자를 다리 위로
        await page.evaluate("""
          player.x=BRIDGE_EDGE.cloud.x; player.y=A(790); player.tx=player.x; player.ty=player.y;
          ownDog.x=player.x-10; ownDog.y=A(960);
        """)
        await page.wait_for_timeout(1600)
        og = await page.evaluate("({y:Math.round(ownDog.y), edge:Math.round(BRIDGE_EDGE.grave.y), pose:ownDog.pose, zone:playerZone()})")
        print('ownDog on bridge:', og)

        # ── 4. 구름나라 아이 따라오기
        await page.evaluate("player.x=A(540); player.y=A(430); player.tx=player.x; player.ty=player.y;")
        await page.wait_for_timeout(2200)
        cp = await page.evaluate("""(() => { const p=cloudPets.find(p=>p.mine); return p ? {d: Math.round(Math.hypot(p.x-player.x,p.y-player.y)), pose:p.pose, state:p.state} : null })()""")
        print('cloud pet follow:', cp)
        await page.screenshot(path=os.path.join(SHOTS, 'cloud-follow.png'))

        # ── 5. 내려오면 구름나라 아이가 다리 어귀에서 기다리는지
        await page.evaluate("player.x=A(540); player.y=A(1200); player.tx=player.x; player.ty=player.y;")
        await page.wait_for_timeout(3000)
        wait = await page.evaluate("""(() => { const p=cloudPets.find(p=>p.mine); return p ? {x:Math.round(p.x), y:Math.round(p.y), pose:p.pose, edge:Math.round(BRIDGE_EDGE.cloud.y)} : null })()""")
        print('cloud pet waiting:', wait)
        await page.screenshot(path=os.path.join(SHOTS, 'cloud-waiting.png'))

        # ── 6. 물어오기 시뮬레이션 — 내 아이가 공을 물게 만들기
        await page.evaluate("""
          player.x=A(540); player.y=A(1760); player.tx=player.x; player.ty=player.y;
          const b=balls[0]; b.x=ownDog.x+6; b.y=ownDog.y-6; b.chase=true; b.thrownAt=Date.now(); b.zone='meadow';
          ownDog.x=b.x-6; ownDog.y=b.y+6;
        """)
        await page.wait_for_timeout(2500)
        hold = await page.evaluate("(() => ({holding: !!ballState.holding, carrier: balls[0].carrier? balls[0].carrier.id:null, toast: document.getElementById('toast').textContent}))()")
        print('fetch result:', hold)
        await page.screenshot(path=os.path.join(SHOTS, 'fetch.png'))

        print('ERRORS', errs[:6])
        await b.close()

asyncio.run(main())
