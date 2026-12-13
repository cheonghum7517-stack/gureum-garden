"""구름별 정원 4단 맵 브라우저 검증 — 스크린샷 + 콘솔 오류 + 좌표 정합성."""
import asyncio
import functools
import http.server
import os
import socketserver
import sys
import threading

from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8765
SHOTS = os.path.join(ROOT, '_shots')
os.makedirs(SHOTS, exist_ok=True)


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()

CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"

VIEWS = [
    # name, width, height, mobile, phase, player x/y (None = 기본)
    ("m-meadow", 390, 844, True, 'morning', None),
    ("m-grave", 390, 844, True, 'morning', (675, 1500)),
    ("m-cloud", 390, 844, True, 'morning', (675, 400)),
    ("m-night", 390, 844, True, 'night', (675, 1400)),
    ("m-bridge", 390, 844, True, 'evening', (675, 1000)),
]
PC_VIEWS = [
    ("pc-meadow", 1280, 800, False, 'morning', None),
    ("pc-night", 1280, 800, False, 'night', (675, 1450)),
    ("pc-cloud", 1600, 900, False, 'morning', (675, 420)),
]


async def shoot(b, name, vw, vh, mobile, phase, pos):
    ctx = await b.new_context(viewport={"width": vw, "height": vh},
                              device_scale_factor=2 if mobile else 1,
                              is_mobile=mobile, has_touch=mobile)
    page = await ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    await page.add_init_script(
        "localStorage.clear();"
        "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'%s',bgm:false}));" % phase)
    await page.goto("http://127.0.0.1:%d/index.html" % PORT, wait_until="load")
    await page.wait_for_timeout(1400)
    if pos:
        await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f;" % (pos[0], pos[1], pos[0], pos[1]))
        await page.wait_for_timeout(900)
    await page.screenshot(path=os.path.join(SHOTS, name + ".png"))
    info = await page.evaluate("""() => ({
        slots: SLOTS.length,
        graves: SLOTS.filter(s=>s.kind==='grave').length,
        shelters: SLOTS.filter(s=>s.kind==='shelter').length,
        memorials: memorials.map(m => ({id:m.id, slot:m.slotId, name:m.name})),
        balls: balls.map(b => ({x:Math.round(b.x), y:Math.round(b.y), zone:b.zone})),
        cloudPets: cloudPets.length,
        world: [WORLD.w, WORLD.h],
        bg: [document.querySelector('#gameCanvas').width, document.querySelector('#gameCanvas').height],
        zone: playerZone(),
        ads: [...document.querySelectorAll('.ad-wrap,.ad-side-wrap')].map(e=>getComputedStyle(e).display),
        hud: document.getElementById('hud-region').textContent,
        throwUI: !!document.getElementById('throw-ui')
    })""")
    print(name, 'errors=', errs[:8])
    print('   ', info)
    await ctx.close()
    return errs


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)
        allerr = []
        for v in VIEWS + PC_VIEWS:
            allerr += await shoot(b, *v)
        await b.close()
        print('TOTAL ERRORS', len(allerr))

asyncio.run(main())
