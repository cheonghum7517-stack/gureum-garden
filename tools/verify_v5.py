#!/usr/bin/env python3
"""구름별 정원 v5 검증 — 무지개다리 통과·네모박스·슬롯 겹침·스카프/날개·벤치 착석.

실제 브라우저(390×844 모바일 / 1440×900 PC)로 확인하고 _shots/ 에 저장한다.
"""
import asyncio, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791
SHOTS = os.path.join(ROOT, '_shots')
os.makedirs(SHOTS, exist_ok=True)
CHROME = "/workspace/work/chrome-dl/chrome-linux64/chrome"

PROBLEMS = []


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
    await page.goto("http://127.0.0.1:%d/index.html?v=20261213-5" % PORT, wait_until="load")
    await page.wait_for_timeout(2200)
    return ctx, page, errs, net404


async def move(page, x, y, zoom=1.0):
    await page.evaluate("player.x=%f; player.y=%f; player.tx=%f; player.ty=%f; player.route=null; zoom=zoomTo=%f;" % (x, y, x, y, zoom))
    await page.wait_for_timeout(1200)


async def main():
    async with async_playwright() as pw:
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = "/workspace/work/chrome-libs:" + env.get("LD_LIBRARY_PATH", "")
        b = await pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"],
                                     executable_path=CHROME, env=env)

        # ══ 1) 모바일 — 무지개다리 통과 + 공중전화 도착 ══
        ctx, page, errs, n404 = await open_page(b, 390, 844, True)
        await move(page, 300, 300, 1.0)          # 구름나라 왼쪽 위
        start = await page.evaluate("() => ({x: player.x, y: player.y, zone: playerZone()})")
        await page.evaluate("openArchive()")
        await page.wait_for_timeout(700)
        await page.screenshot(path=os.path.join(SHOTS, 'v5-archive-modal.png'))
        await page.click('#info-action')          # [공중전화로 가기]
        await page.wait_for_timeout(500)
        trace = []
        for _ in range(60):
            await page.wait_for_timeout(250)
            st = await page.evaluate("() => ({x: Math.round(player.x), y: Math.round(player.y), z: playerZone(), route: (player.route||[]).length, moving: player.moving})")
            trace.append(st)
            if st['route'] == 0 and not st['moving']:
                break
        end = trace[-1]
        booth = await page.evaluate("() => ({x: OBJ.booth.x + 40, y: OBJ.booth.y + 8, near: Math.hypot(player.x-(OBJ.booth.x+40), player.y-(OBJ.booth.y+8))})")
        zones = []
        for t in trace:
            if not zones or zones[-1] != t['z']:
                zones.append(t['z'])
        print('BOOTH TRIP start', start, 'end', end, 'zones', zones, 'dist', round(booth['near'], 1))
        if booth['near'] > 30:
            PROBLEMS.append('공중전화 도착 실패 dist=%.1f' % booth['near'])
        await page.screenshot(path=os.path.join(SHOTS, 'v5-booth-arrive-mobile.png'))

        # ══ 2) 밤 모드 — 비석존/쉼터 전경 (네모 박스 육안) ══
        await page.evaluate("settings.phase='night'; saveSet(); resolvePhase(true);")
        await page.wait_for_timeout(900)
        await move(page, 675, 1200, 0.72)
        await page.screenshot(path=os.path.join(SHOTS, 'v5-night-grave-mobile.png'))
        await move(page, 675, 2350, 0.8)
        await page.screenshot(path=os.path.join(SHOTS, 'v5-night-meadow-mobile.png'))
        await move(page, 675, 800, 0.9)
        await page.screenshot(path=os.path.join(SHOTS, 'v5-night-bridge-mobile.png'))
        print('mobile ERR', errs[:6], '404', n404[:6])
        PROBLEMS.extend(errs[:6] + n404[:6])

        # ══ 3) 스카프·날개 클로즈업 (품종 3종) ══
        await page.evaluate("settings.dogScarf='red'; settings.dogAlive=true; saveSet();")
        for i, (br, fur) in enumerate([('pome', 'base'), ('corgi', 'golden'), ('maltese', 'cream')]):
            await page.evaluate("settings.dogBreed='%s'; settings.dogFur='%s'; saveSet();" % (br, fur))
            await move(page, 675, 2300, 1.6)
            await page.wait_for_timeout(900)
            box = await page.evaluate("() => ({x: ownDog.x, y: ownDog.y})")
            await page.screenshot(path=os.path.join(SHOTS, 'v5-scarf-%s.png' % br),
                                  clip={"x": 90, "y": 300, "width": 220, "height": 220})
        # 유령 강아지 (구름나라) — 날개·천사링
        await page.evaluate("settings.dogAlive=true; saveSet();")
        await move(page, 540, 400, 1.6)
        await page.wait_for_timeout(1800)
        await page.screenshot(path=os.path.join(SHOTS, 'v5-ghost-closeup.png'),
                              clip={"x": 40, "y": 200, "width": 320, "height": 300})

        # ══ 4) 벤치 착석 ══
        bench = await page.evaluate("() => OBJ.benches[0]")
        await move(page, bench['x'], bench['y'] + 40, 1.25)
        await page.wait_for_timeout(400)
        # 실제로 다가가 앉기: 벤치를 탭
        tap = await page.evaluate("""() => {
            const b = OBJ.benches[0];
            const sx = (b.x - cam.x) * zoom + stageShift(), sy = (b.y - cam.y) * zoom + TOP;
            return {sx, sy};
        }""")
        await page.mouse.click(tap['sx'], tap['sy'])
        await page.wait_for_timeout(2500)
        sit = await page.evaluate("() => ({sitting: !!player.sitting, x: Math.round(player.x), y: Math.round(player.y), dogPose: ownDog.pose})")
        print('BENCH SIT', json.dumps(sit, ensure_ascii=False))
        if not sit['sitting']:
            PROBLEMS.append('벤치 착석 실패')
        await page.screenshot(path=os.path.join(SHOTS, 'v5-bench-sit-mobile.png'))
        await page.screenshot(path=os.path.join(SHOTS, 'v5-bench-sit-zoom.png'),
                              clip={"x": 60, "y": 280, "width": 280, "height": 240})
        # 일어나기 — 다른 곳 탭
        await page.mouse.click(200, 200)
        await page.wait_for_timeout(700)
        after = await page.evaluate("() => ({sitting: !!player.sitting, moving: player.moving})")
        print('BENCH STAND', json.dumps(after, ensure_ascii=False))
        if after['sitting']:
            PROBLEMS.append('일어나기 실패')
        await ctx.close()

        # ══ 5) PC — 비석존/쉼터 전경 + 콘솔 ══
        ctx2, page2, errs2, n4042 = await open_page(b, 1440, 900, False)
        await move(page2, 675, 1500, 0.62)
        await page2.screenshot(path=os.path.join(SHOTS, 'v5-pc-grave.png'))
        await move(page2, 675, 2400, 0.62)
        await page2.screenshot(path=os.path.join(SHOTS, 'v5-pc-meadow.png'))
        await move(page2, 675, 820, 0.7)
        await page2.screenshot(path=os.path.join(SHOTS, 'v5-pc-bridge.png'))
        geom = await page2.evaluate("""() => {
            const boxes = [];
            OBJ.mailboxes.forEach(mb => boxes.push({n: 'mailbox:' + mb.id, x: mb.x, y: mb.y, w: 28*PX, h: 39*PX}));
            OBJ.benches.forEach((b, i) => boxes.push({n: 'bench' + i, x: b.x, y: b.y, w: 42*PX, h: 28*PX}));
            boxes.push({n: 'booth', x: OBJ.booth.x, y: OBJ.booth.y, w: 54*PX, h: 86*PX});
            boxes.push({n: 'board', x: OBJ.board.x, y: OBJ.board.y, w: 52*PX*1.6, h: 51*PX*1.6});
            boxes.push({n: 'archive', x: OBJ.archive.x, y: OBJ.archive.y, w: 152*PX, h: 156*PX});
            [[240,600],[840,600],[190,2620],[890,2620],[150,2200],[930,2200]].forEach((l, i) =>
                boxes.push({n: 'lamp' + i, x: l[0]*PX, y: l[1]*PX, w: 22*PX, h: 38*PX}));
            const bad = [];
            boxes.forEach(bx => {
                SLOTS.forEach(s => {
                    const dx = Math.abs(bx.x - s.x), dy = Math.abs(bx.y - s.y);
                    if (dx < (bx.w/2 + 20*PX) && dy < (bx.h/2 + 60*PX)) bad.push(bx.n + '~' + s.id);
                });
            });
            return {boxes: boxes.length,
                    mailboxes: OBJ.mailboxes.map(m => m.id + '@' + Math.round(m.x) + ',' + Math.round(m.y)),
                    benches: OBJ.benches.map(b => Math.round(b.x) + ',' + Math.round(b.y)), slotClash: bad};
        }""")
        print('GEOM', json.dumps(geom, ensure_ascii=False))
        if geom['slotClash']:
            PROBLEMS.append('우체통/벤치-슬롯 겹침: %s' % geom['slotClash'])
        print('pc ERR', errs2[:6], '404', n4042[:6])
        PROBLEMS.extend(errs2[:6] + n4042[:6])
        await ctx2.close()
        await b.close()

    print('PROBLEMS', len(PROBLEMS), PROBLEMS[:10])


asyncio.run(main())
