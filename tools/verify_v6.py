#!/usr/bin/env python3
"""구름별 정원 v6 검증 — 배경 전면 재작성 · 이음새 · 유령 날개 · 목 스카프.

390×844 모바일 / 1440×900 PC 로 실제 페이지를 열어 확인하고 _shots/ 에 저장한다.
"""
import asyncio, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8794
SHOTS = os.path.join(ROOT, '_shots')
os.makedirs(SHOTS, exist_ok=True)
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"

PROBLEMS = []

SEED_JS = """
() => {
  const mk = (id, slotId, name, breed, kind) => {
    const s = slot(slotId);
    return {id, slotId, zone: s.zone, kind, tier: kind === 'shelter' ? 'house' : undefined,
            name, breed, guardian: '보호자', dates: '', birthday: '', letter: '보고 싶어요',
            candles: 0, flowers: 0, cakes: 0, bones: 0, cheers: 0, messages: [], gifts: [],
            photo: null, frame: 'cream', stickers: [], graveArt: null, decoArt: null, mine: false, at: Date.now()};
  };
  if (!memorials.length) {
    memorials.push(mk('m1','g0','준표','포메라니안','grave'));
    memorials.push(mk('m2','g7','초롱이','코기','grave'));
    memorials.push(mk('m3','g16','콩이','말티즈','grave'));
    memorials.push(mk('m4','g25','하늘','골든','grave'));
    memorials.push(mk('m5','s0','보리','포메라니안','shelter'));
    memorials.push(mk('m6','s1','두부','말티즈','shelter'));
    buildShelterPets && buildShelterPets();
  }
  return memorials.length;
}
"""



def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", PORT), handler) as httpd:
        httpd.serve_forever()


threading.Thread(target=serve, daemon=True).start()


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
    await page.goto("http://127.0.0.1:%d/index.html?v=20261213-6" % PORT, wait_until="load")
    await page.wait_for_timeout(2400)
    return ctx, page, errs, net404


async def move(page, x, y, zoom=1.0):
    await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f; player.route=null; zoom=zoomTo=%f;"
                        % (x, y, x, y, zoom))
    await page.wait_for_timeout(1100)


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)

        # ══ 모바일 ══
        ctx, page, errs, n404 = await open_page(b, 390, 844, True)
        print('SEED', await page.evaluate(SEED_JS))
        await page.evaluate("settings.phase='morning'; saveSet(); resolvePhase(true);")
        await move(page, 675, 2350, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-meadow.png'))
        await move(page, 675, 1400, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-grave.png'))
        await move(page, 675, 2030, 1.35)                  # 이음새
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-seam.png'))
        await move(page, 675, 830, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-bridge.png'))
        await move(page, 540, 420, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-cloud.png'))

        # 밤
        await page.evaluate("settings.phase='night'; saveSet(); resolvePhase(true);")
        await page.wait_for_timeout(1000)
        await move(page, 675, 2350, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-meadow-night.png'))
        await move(page, 675, 1400, 1.0)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-grave-night.png'))
        await move(page, 675, 2030, 1.35)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-m-seam-night.png'))

        # 유령 강아지 접사 (구름나라)
        await page.evaluate("settings.phase='morning'; saveSet(); resolvePhase(true); settings.dogAlive=true; saveSet();")
        await page.wait_for_timeout(900)
        await move(page, 540, 430, 1.7)
        await page.wait_for_timeout(900)
        await page.screenshot(path=os.path.join(SHOTS, 'v6-ghost-zoom.png'),
                              clip={"x": 40, "y": 240, "width": 310, "height": 300})

        # 살아있는 강아지 스카프 접사
        for br, fur in [('pome', 'base'), ('corgi', 'golden'), ('maltese', 'cream')]:
            await page.evaluate("ownDog.sp='%s'; ownDog.fur='%s'; settings.dogScarf='mint'; settings.dogBreed='%s'; saveSet();" % (br, fur, br))
            await move(page, 675, 2300, 1.7)
            await page.evaluate("ownDog.x=player.x-30; ownDog.y=player.y+10; ownDog.pose='idle'; ownDog.dir=-1;")
            await page.wait_for_timeout(700)
            pos = await page.evaluate("""() => {
                const sx = (ownDog.x - cam.x) * zoom + stageShift();
                const sy = (ownDog.y + TOP - cam.y) * zoom;
                return {x: sx, y: sy, dir: ownDog.dir, pose: ownDog.pose,
                        dogx: ownDog.x, dogy: ownDog.y, camx: cam.x, camy: cam.y,
                        zoom: zoom, shift: stageShift(), W: W, H: H, TOP: TOP};
            }""")
            print('DOG', br, pos)
            await page.screenshot(path=os.path.join(SHOTS, 'v6-scarf-%s.png' % br),
                                  clip={"x": max(0, pos['x'] - 95), "y": max(0, pos['y'] - 105),
                                        "width": 190, "height": 150})
        print('MOBILE ERR', errs[:8], '404', n404[:8])
        PROBLEMS.extend(errs[:8] + n404[:8])
        await ctx.close()

        # ══ PC ══
        ctx2, page2, errs2, n4042 = await open_page(b, 1440, 900, False)
        await page2.evaluate(SEED_JS)
        await move(page2, 675, 1500, 0.62)
        await page2.screenshot(path=os.path.join(SHOTS, 'v6-pc-grave.png'))
        await move(page2, 675, 2400, 0.62)
        await page2.screenshot(path=os.path.join(SHOTS, 'v6-pc-meadow.png'))
        await move(page2, 675, 830, 0.7)
        await page2.screenshot(path=os.path.join(SHOTS, 'v6-pc-bridge.png'))
        await move(page2, 540, 420, 0.7)
        await page2.screenshot(path=os.path.join(SHOTS, 'v6-pc-cloud.png'))
        await page2.evaluate("settings.phase='night'; saveSet(); resolvePhase(true);")
        await page2.wait_for_timeout(1000)
        await move(page2, 675, 2100, 0.95)
        await page2.screenshot(path=os.path.join(SHOTS, 'v6-pc-seam-night.png'))
        print('PC ERR', errs2[:8], '404', n4042[:8])
        PROBLEMS.extend(errs2[:8] + n4042[:8])
        await ctx2.close()
        await b.close()

    print('PROBLEMS', len(PROBLEMS), PROBLEMS[:8])


asyncio.run(main())
