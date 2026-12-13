#!/usr/bin/env python3
"""클로즈업 검수 — 스카프(품종별)·유령 날개·벤치 착석을 크게 찍어 눈으로 확인한다."""
import asyncio, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8794
SHOTS = os.path.join(ROOT, '_shots')
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"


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
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)
        ctx = await b.new_context(viewport={"width": 520, "height": 520}, device_scale_factor=3)
        page = await ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await page.add_init_script(
            "localStorage.clear();"
            "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'day',bgm:false,dogAlive:true,dogScarf:'red'}));")
        await page.goto("http://127.0.0.1:%d/index.html?v=20261213-5" % PORT, wait_until="load")
        await page.wait_for_timeout(2500)

        async def frame(x, z=2.4):
            await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f; player.route=null; zoom=zoomTo=%f;"
                                "cam.x = player.x - viewW()/zoom/2; cam.y = player.y + TOP - viewH()/zoom/2;" % (x[0], x[1], x[0], x[1], z))
            await page.wait_for_timeout(1200)

        async def where(kind):
            return await page.evaluate("""(kind) => {
                const o = kind === 'player' ? player : ownDog;
                const z = zoom;
                return {x: (o.x - cam.x) * z + stageShift(), y: (o.y - cam.y) * z + TOP * z, wx: o.x, wy: o.y};
            }""", kind)

        async def shot_around(name, pos, w=150, h=160, dy=0):
            await page.screenshot(path=os.path.join(SHOTS, name), clip={
                "x": max(0, pos['x'] - w / 2), "y": max(0, pos['y'] - h + 30 + dy), "width": w, "height": h})

        for br, fur in [('pome', 'base'), ('corgi', 'golden'), ('maltese', 'cream'), ('mix', 'choco')]:
            await page.evaluate("settings.dogBreed='%s'; settings.dogFur='%s'; DOG_METRIC={}; FUR_CACHE={}; SRC_CACHE={}; saveSet();" % (br, fur))
            await frame((675, 2320), 3.4)
            await page.wait_for_timeout(1500)
            d = await page.evaluate("() => ({dogx: ownDog.x, dogy: ownDog.y, pose: ownDog.pose, sp: ownDog.sp})")
            p = await where('dog')
            await shot_around('v5-close-%s.png' % br, p)
            print('close', br, json.dumps(d, ensure_ascii=False))

        # 유령 강아지 — 구름나라 (떠난 아이)
        await page.evaluate("settings.dogBreed='pome'; settings.dogFur='base'; saveSet();")
        await frame((540, 420), 3.4)
        await page.wait_for_timeout(2800)
        d = await page.evaluate("() => ({dogx: ownDog.x, dogy: ownDog.y, g: ownDog.ghost, pose: ownDog.pose})")
        p = await where('dog')
        await shot_around('v5-close-ghost.png', p, 170, 180)
        print('ghost', json.dumps(d, ensure_ascii=False))

        # 벤치 착석 — 아이를 곁에 붙여 두고 클로즈업
        for idx, name in [(0, 'meadow'), (2, 'cloud')]:
            bench = await page.evaluate("() => OBJ.benches[%d]" % idx)
            await frame((bench['x'], bench['y'] + 30), 3.0)
            await page.evaluate("ownDog.x = OBJ.benches[%d].x + 34; ownDog.y = OBJ.benches[%d].y + 16; sitOnBench(OBJ.benches[%d]);" % (idx, idx, idx))
            await page.wait_for_timeout(3600)
            d = await page.evaluate("() => ({sit: !!player.sitting, dog: {x: Math.round(ownDog.x), y: Math.round(ownDog.y), pose: ownDog.pose}})")
            pl = await where('player')
            await shot_around('v5-sit-%s.png' % name, pl, 240, 240, dy=-60)
            print('sit', name, json.dumps(d, ensure_ascii=False))
            await page.evaluate("standUp()")
            await page.wait_for_timeout(400)

        print('ERR', errs[:5])
        await b.close()


asyncio.run(main())
