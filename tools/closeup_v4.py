#!/usr/bin/env python3
"""근접 확인 — 살아있는 아이(스카프)·떠난 아이(유령)·구름나라 마중."""
import asyncio, functools, http.server, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8778
SHOTS = os.path.join(ROOT, '_shots')
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), h) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], executable_path=CHROME, env=env)
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                                  is_mobile=True, has_touch=True)
        page = await ctx.new_page()
        await page.add_init_script("localStorage.clear();"
            "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'morning',bgm:false}));")
        await page.goto("http://127.0.0.1:%d/index.html?v=20261213-4" % PORT, wait_until="load")
        await page.wait_for_timeout(2000)
        # 살아있는 아이 — 쉼터, 스카프 민트, 털색 크림, 포메
        await page.evaluate("settings.dogScarf='mint'; settings.dogFur='cream'; settings.dogBreed='pome'; saveSet();")
        await page.evaluate("player.x=675;player.y=3300;player.tx=675;player.ty=3300;zoom=zoomTo=1.4;")
        await page.wait_for_timeout(600); await page.evaluate("ownDog.x=player.x-34; ownDog.y=player.y+2; ownDog.pose='idle';"); await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-closeup-alive4.png'))
        # 비석 곁 유령 (시드 g0)
        await page.evaluate("player.x=250;player.y=1450;player.tx=250;player.ty=1450;zoom=zoomTo=1.8;")
        await page.wait_for_timeout(2600)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-closeup-ghost4.png'))
        # 구름나라 마중 직후
        await page.evaluate("player.x=675;player.y=1500;player.tx=675;player.ty=1500;zoom=zoomTo=1.2;")
        await page.wait_for_timeout(900)
        await page.evaluate("player.x=675;player.y=640;player.tx=675;player.ty=640;zoom=zoomTo=1.8;")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-closeup-cloudgreet4.png'))
        # 다른 품종/털색 인게임 반영 (코기 골든)
        await page.evaluate("settings.dogBreed='corgi'; settings.dogFur='golden'; settings.dogScarf='red'; saveSet();")
        await page.evaluate("player.x=675;player.y=3200;player.tx=675;player.ty=3200;zoom=zoomTo=1.4;")
        await page.wait_for_timeout(600); await page.evaluate("ownDog.x=player.x-34; ownDog.y=player.y+2;"); await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-closeup-corgi4.png'))
        await b.close()

asyncio.run(main())
