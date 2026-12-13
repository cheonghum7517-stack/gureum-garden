#!/usr/bin/env python3
"""구름별 정원 v4 검증 — 새 도트 맵·강아지 커마·죽은개/산개 구분을 실제 브라우저로 확인."""
import asyncio, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8777
SHOTS = os.path.join(ROOT, '_shots')
os.makedirs(SHOTS, exist_ok=True)
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()

PROBLEMS = []


async def open_page(b, vw, vh, mobile, phase='morning'):
    ctx = await b.new_context(viewport={"width": vw, "height": vh},
                              device_scale_factor=2 if mobile else 1,
                              is_mobile=mobile, has_touch=mobile)
    page = await ctx.new_page()
    errs, net404 = [], []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("response", lambda r: (net404.append(r.url) if r.status >= 400 else None))
    await page.add_init_script(
        "localStorage.clear();"
        "localStorage.setItem('gureum.garden.v1.settings', JSON.stringify({phase:'%s',bgm:false}));" % phase)
    await page.goto("http://127.0.0.1:%d/index.html?v=20261213-4" % PORT, wait_until="load")
    await page.wait_for_timeout(2200)
    return ctx, page, errs, net404


async def move(page, x, y, zoom=1.0):
    await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f; zoom=zoomTo=%f;" % (x, y, x, y, zoom))
    await page.wait_for_timeout(1400)


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)
        # ── 모바일: 쉼터 (살아있는 아이 + 목 스카프)
        ctx, page, errs, n404 = await open_page(b, 390, 844, True)
        await move(page, 675, 2400, 1.15)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-mobile-meadow.png'))
        print('meadow ERR', errs[:5], '404', n404[:5])
        PROBLEMS.extend(errs[:5] + n404[:5])

        # 내 정보 모달 — 강아지 커마
        await page.click('#btn-me')
        await page.wait_for_timeout(900)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-me-modal.png'))
        info = await page.evaluate("""() => ({
            alive: settings.dogAlive, breed: settings.dogBreed || ownPetSpecies(),
            fur: settings.dogFur, scarf: settings.dogScarf,
            furSwatches: document.querySelectorAll('#dog-fur .sw').length,
            scarfs: document.querySelectorAll('#dog-scarf .sw').length,
            breeds: document.querySelectorAll('#dog-breed button').length,
            dogCanvas: !!document.querySelector('#me-dog')
        })""")
        print('ME MODAL', json.dumps(info, ensure_ascii=False))

        # 털색 골든 + 스카프 민트 + 품종 코기로 변경 → 반영 확인
        await page.click('#dog-breed button:nth-child(4)')
        await page.click('#dog-fur .sw:nth-child(3)')
        await page.click('#dog-scarf .sw:nth-child(2)')
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-me-modal-changed.png'))
        after = await page.evaluate("() => ({breed: settings.dogBreed, fur: settings.dogFur, scarf: settings.dogScarf, sp: ownPetSpecies()})")
        print('AFTER CHANGE', json.dumps(after, ensure_ascii=False))
        # 저장 유지 확인 (localStorage)
        stored = await page.evaluate("() => JSON.parse(localStorage.getItem('gureum.garden.v1.settings')||'{}')")
        print('STORED', {k: stored.get(k) for k in ('dogBreed', 'dogFur', 'dogScarf', 'dogAlive')})
        await page.click('#me-modal .modal-close')
        await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SHOTS, 'v4-mobile-dog-changed.png'))

        # ── 산개 OFF + 살아있는 아이 있음 → 아래에서 안 따라오는지
        await page.evaluate("settings.dogAlive=false; saveSet();")
        before = await page.evaluate("() => ({x: ownDog.x, y: ownDog.y, vis: ownDogVisible(), zone: playerZone()})")
        await move(page, 700, 1800, 1.0)
        after2 = await page.evaluate("() => ({x: ownDog.x, y: ownDog.y, vis: ownDogVisible(), zone: playerZone(), dx: Math.abs(ownDog.x-player.x), dy: Math.abs(ownDog.y-player.y)})")
        print('ALIVE OFF  before', json.dumps(before), 'after', json.dumps(after2))
        await page.screenshot(path=os.path.join(SHOTS, 'v4-alive-off-grave.png'))

        # ── 구름나라: 떠난 아이 마중 (유령)
        await page.evaluate("settings.dogAlive=true; saveSet();")
        await move(page, 675, 1300, 1.0)
        await page.wait_for_timeout(400)
        await move(page, 675, 500, 1.0)
        await page.wait_for_timeout(1600)
        cloud = await page.evaluate("""() => ({zone: playerZone(), vis: ownDogVisible(), ghost: !!ownDog.ghost,
            dx: Math.abs(ownDog.x-player.x), dy: Math.abs(ownDog.y-player.y), pose: ownDog.pose})""")
        print('CLOUD', json.dumps(cloud))
        await page.screenshot(path=os.path.join(SHOTS, 'v4-mobile-cloud.png'))
        print('cloud ERR', errs[:8], '404', n404[:8])
        await ctx.close()

        # ── PC: 비석존 전경 + 밤
        ctx2, page2, errs2, n4042 = await open_page(b, 1440, 900, False)
        await move(page2, 675, 1700, 0.62)
        await page2.screenshot(path=os.path.join(SHOTS, 'v4-pc-grave.png'))
        await move(page2, 675, 500, 0.75)
        await page2.screenshot(path=os.path.join(SHOTS, 'v4-pc-cloud.png'))
        print('pc ERR', errs2[:8], '404', n4042[:8])
        PROBLEMS.extend(errs2[:8] + n4042[:8])
        await ctx2.close()

        ctx3, page3, errs3, n4043 = await open_page(b, 390, 844, True, 'night')
        await move(page3, 675, 1400, 0.7)
        await page3.screenshot(path=os.path.join(SHOTS, 'v4-night.png'))
        print('night ERR', errs3[:6], '404', n4043[:6])
        await ctx3.close()
        await b.close()
    print('PROBLEMS', len(PROBLEMS))

asyncio.run(main())
