#!/usr/bin/env python3
"""최종 보고용 스크린샷 — 낮 모드 모바일 비석존·쉼터·무지개다리."""
import asyncio, functools, http.server, os, socketserver, threading
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8799
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"
def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), h) as s: s.serve_forever()
threading.Thread(target=serve, daemon=True).start()
async def main():
    async with async_playwright() as pw:
        env = dict(os.environ); env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox"], executable_path=CHROME, env=env)
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        p = await ctx.new_page()
        await p.add_init_script("localStorage.clear();localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'morning',bgm:false,dogAlive:true}));")
        await p.goto("http://127.0.0.1:%d/index.html?v=20261213-5" % PORT, wait_until="load")
        await p.wait_for_timeout(2400)
        async def mv(x, y, z):
            await p.evaluate("player.x=%f;player.y=%f;player.tx=%f;player.ty=%f;player.route=null;zoom=zoomTo=%f;" % (x, y, x, y, z))
            await p.wait_for_timeout(1300)
        await mv(675, 1400, 0.8)
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-day-grave-mobile.png'))
        await mv(675, 1260, 1.0)
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-day-grave-top-mobile.png'))
        await mv(675, 2900, 0.85)
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-day-meadow-mobile.png'))
        await mv(675, 1000, 0.9)
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-day-bridge-mobile.png'))
        await b.close()
asyncio.run(main())
