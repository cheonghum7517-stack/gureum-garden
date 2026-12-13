#!/usr/bin/env python3
"""구역 간 자동 이동 경로 테스트 — 비석↔쉼터(게이트)·구름나라↔쉼터(다리+게이트)."""
import asyncio, functools, http.server, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8796
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), h) as s:
        s.serve_forever()


threading.Thread(target=serve, daemon=True).start()


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox"], executable_path=CHROME, env=env)
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        p = await ctx.new_page()
        errs = []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        await p.add_init_script("localStorage.clear();localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'day',bgm:false}));")
        await p.goto("http://127.0.0.1:%d/index.html?v=20261213-5" % PORT, wait_until="load")
        await p.wait_for_timeout(2000)

        async def trip(fx, fy, tx, ty, label):
            await p.evaluate("player.x=%f;player.y=%f;player.tx=%f;player.ty=%f;player.route=null;" % (fx, fy, fx, fy))
            await p.wait_for_timeout(300)
            await p.evaluate("setDestination(%f,%f)" % (tx, ty))
            seq = []
            for i in range(90):
                await p.wait_for_timeout(200)
                st = await p.evaluate("()=>({x:Math.round(player.x),y:Math.round(player.y),z:playerZone(),r:(player.route||[]).length,mv:player.moving})")
                if not seq or seq[-1]['z'] != st['z']:
                    seq.append(st)
                if st['r'] == 0 and not st['mv']:
                    break
            end = await p.evaluate("()=>({x:Math.round(player.x),y:Math.round(player.y)})")
            d = ((end['x'] - tx) ** 2 + (end['y'] - ty) ** 2) ** 0.5
            print(label, 'zones', [s['z'] for s in seq], 'end', end, 'dist', round(d, 1))
            return d

        res = []
        res.append(await trip(300, 1500, 300, 2700, 'grave→meadow  '))
        res.append(await trip(300, 2700, 300, 1500, 'meadow→grave  '))
        res.append(await trip(300, 300, 900, 2700, 'cloud→meadow  '))
        res.append(await trip(900, 2700, 300, 300, 'meadow→cloud  '))
        res.append(await trip(200, 1200, 900, 1900, 'grave cross   '))
        res.append(await trip(300, 2700, 250, 1560, 'meadow→booth  '))
        print('ALL_OK', all(d < 12 for d in res))
        print('ERR', errs[:4])
        await b.close()


asyncio.run(main())
