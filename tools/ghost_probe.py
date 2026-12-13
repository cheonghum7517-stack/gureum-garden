#!/usr/bin/env python3
"""유령 강아지 날개·천사링 위치 확인용 와이드 클로즈업."""
import asyncio, functools, http.server, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8798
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
        ctx = await b.new_context(viewport={"width": 460, "height": 460}, device_scale_factor=3)
        p = await ctx.new_page()
        await p.add_init_script("localStorage.clear();localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'day',bgm:false,dogAlive:true,dogScarf:'red',dogBreed:'pome'}));")
        await p.goto("http://127.0.0.1:%d/index.html?v=20261213-5" % PORT, wait_until="load")
        await p.wait_for_timeout(2200)
        # 구름나라 — 떠난 아이(유령)가 곁에 오도록
        await p.evaluate("player.x=540;player.y=420;player.tx=540;player.ty=420;player.route=null;zoom=zoomTo=3.2;"
                         "cam.x=player.x-viewW()/zoom/2;cam.y=player.y+TOP-viewH()/zoom/2;")
        await p.wait_for_timeout(2600)
        d = await p.evaluate("()=>({x:ownDog.x,y:ownDog.y,g:ownDog.ghost,pose:ownDog.pose,dir:ownDog.dir})")
        sx = await p.evaluate("()=>(ownDog.x-cam.x)*zoom+stageShift()")
        sy = await p.evaluate("()=>(ownDog.y-cam.y)*zoom+TOP*zoom")
        print('ghost dog', d, 'screen', round(sx), round(sy))
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-ghost-wide.png'),
                           clip={"x": max(0, sx - 110), "y": max(0, sy - 150), "width": 220, "height": 220})
        # 앉은 유령
        await p.evaluate("ownDog.x=524; ownDog.y=724; sitOnBench(OBJ.benches[2]);")
        await p.wait_for_timeout(2000)
        await p.screenshot(path=os.path.join(ROOT, '_shots', 'v5-ghost-sit-wide.png'),
                           clip={"x": 60, "y": 80, "width": 340, "height": 300})
        await b.close()


asyncio.run(main())
