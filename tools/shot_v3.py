"""비석존 확장(v3) 검증 — 강아지 천사 유령 근접 · 비석존 전경 · 콘솔/404 확인."""
import asyncio
import functools
import http.server
import json
import os
import socketserver
import threading
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8771
SHOTS = os.path.join(ROOT, '_shots')
os.makedirs(SHOTS, exist_ok=True)


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()

CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"


async def shot(b, name, vw, vh, mobile, phase, px, py, zoom, wait=1500):
    ctx = await b.new_context(viewport={"width": vw, "height": vh},
                              device_scale_factor=2 if mobile else 1,
                              is_mobile=mobile, has_touch=mobile)
    page = await ctx.new_page()
    errs, net404, allnet = [], [], []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("response", lambda r: (net404.append(r.url) if r.status >= 400 else None))
    await page.add_init_script(
        "localStorage.clear();"
        "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'%s',bgm:false}));" % phase)
    await page.goto("http://127.0.0.1:%d/index.html" % PORT, wait_until="load")
    await page.wait_for_timeout(wait)
    if px is not None:
        await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f; zoom=zoomTo=%f;"
                            % (px, py, px, py, zoom))
        await page.wait_for_timeout(1200)
    await page.screenshot(path=os.path.join(SHOTS, name + ".png"))
    info = await page.evaluate("""() => ({
        world: [WORLD.w, WORLD.h], art: [MAPART.w, MAPART.h],
        graves: GRAVE_SLOT_COUNT, shelters: SHELTER_SLOT_COUNT,
        slots: SLOTS.length, memorials: memorials.map(m => m.id + '@' + m.slotId),
        zone: playerZone(), year: 'v' + ASSET_VER,
        bgSrc: document.querySelector('#gameCanvas') ? 'canvas' : '',
        bgDayUrl: MAP_ART_SRC.bgDay,
        ghostHeads: Object.keys(GHOST_HEAD).slice(0, 4).map(k => k + ':' + GHOST_HEAD[k].x + ',' + GHOST_HEAD[k].y),
        ghostCache: Object.keys(GHOST_CACHE).length,
        drawCalls: typeof drawGraveGhost
    })""")
    print(name, 'ERR=', errs[:6], '404=', net404[:6])
    print('   ', json.dumps(info, ensure_ascii=False))
    await ctx.close()
    return errs + net404


async def main():
    # 실제 캐시 버스팅이 붙은 URL 로 200 확인
    for path in ['map-assets/bg_day.png?v=20261213-3', 'map-assets/bg_night.png?v=20261213-3',
                 'sprites/pome.png?v=20261213-3', 'map-assets/obj_grave.png?v=20261213-3']:
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/%s' % (PORT, path)) as r:
                print('HTTP', r.status, path, len(r.read()), 'bytes')
        except Exception as e:
            print('HTTP FAIL', path, e)

    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)
        bad = []
        # 1) 강아지 천사 유령 근접 (모바일 390×844) — 시드 묘비 g0 (하늘)
        bad += await shot(b, 'v3-ghost-check', 390, 844, True, 'morning', 278, 1500, 1.6)
        # 2) 비석존 전체 전경 (PC 1440×900)
        bad += await shot(b, 'v3-grave-wide', 1440, 900, False, 'morning', 675, 1960, 0.52)
        # 3) 보조 확인 — 모바일 비석존 전경 / 밤 / 정원 전체
        bad += await shot(b, 'v3-grave-wide-mobile', 390, 844, True, 'morning', 675, 1960, 0.46)
        bad += await shot(b, 'v3-grave-night', 1440, 900, False, 'night', 675, 1960, 0.52)
        bad += await shot(b, 'v3-whole-map', 390, 844, True, 'morning', 675, 1900, 0.26)
        bad += await shot(b, 'v3-meadow', 390, 844, True, 'morning', 675, 2600, 0.9)
        bad += await shot(b, 'v3-cloud', 390, 844, True, 'morning', 675, 400, 0.9)
        await b.close()
        print('TOTAL PROBLEMS', len(bad))

from playwright.async_api import async_playwright

asyncio.run(main())
