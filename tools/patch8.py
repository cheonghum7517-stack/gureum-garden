import sys

p = 'index.html'
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('!! match %d (expected %d): %r' % (n, count, old[:100]))
        sys.exit(1)
    s = s.replace(old, new)


rep('''<meta property="og:image:alt" content="구름별 정원 — 별빛 묘비와 무지개다리, 구름 정원">''',
    '''<meta property="og:image:alt" content="구름별 정원 — 꽃잔디 쉼터와 별빛 묘비, 무지개다리, 구름나라">''')
rep('''    <div class="hud-pill region" id="hud-region">☁️ 구름 정원</div>''',
    '''    <div class="hud-pill region" id="hud-region">🌿 꽃잔디 쉼터</div>''')
rep('''      <button type="button" data-zone="cloud" class="on">☁️ 구름 정원 (떠난 아이)</button>
      <button type="button" data-zone="meadow">🌿 꽃잔디 쉼터 (곁에 있는 아이)</button>''',
    '''      <button type="button" data-zone="cloud" class="on">🪦 추모 비석 (떠난 아이)</button>
      <button type="button" data-zone="meadow">🌿 꽃잔디 쉼터 (곁에 있는 아이)</button>''')
rep('''   ( ☁️ 구름 정원  위  /  🌈 무지개다리  가운데  /  🌿 꽃잔디 쉼터  아래 )''',
    '''   ( ☁️ 구름나라  맨 위  /  🌈 무지개다리  /  🪦 추모 비석  /  🌿 꽃잔디 쉼터  맨 아래 )''')
rep('''  /* 벚꽃잎 (구름 정원) */''', '''  /* 벚꽃잎 (추모 비석) */''')
rep('''<div class="hint-chip" id="hint-chip">화면을 누르면 그쪽으로 걸어가요 · 묘비와 아이들을 눌러 보세요</div>''',
    '''<div class="hint-chip" id="hint-chip">화면을 누르면 그쪽으로 걸어가요 · 다리 위 구름나라는 떠난 아이들의 놀이터</div>''')
rep('''    <p class="booth-note">부스 앞에는 오늘도 아이가 엎드려 잠깐 쉬고 있어요. 깨우지 말고, 마음속으로 인사만 건네 주세요. 편지 부치기는 다리 어귀의 📮 구름택배 우체통에서 하실 수 있어요.</p>''',
    '''    <p class="booth-note">말하고 싶었던 건 천천히 꺼내도 괜찮아요. 남긴 목소리는 ☁️ 구름나라의 '추억 도착함'에 차곡차곡 쌓여요. 편지 부치기는 가까운 📮 구름택배 우체통 어디서든 하실 수 있어요.</p>''')
rep('''    '<p style="line-height:1.75;margin-top:8px;">부스 앞에는 오늘도 아이가 엎드려 잠깐 쉬고 있어요. 깨우지 말고, 마음속으로 인사만 건네 주세요.</p>' +
    '<p style="margin-top:12px;font-size:11px;color:#93a3b8;">* 편지 부치기는 다리 어귀의 📮 구름택배 우체통에서 하실 수 있습니다.</p>',''',
'''    '<p style="line-height:1.75;margin-top:8px;">남긴 목소리는 ☁️ 구름나라 우체국 앞 '추억 도착함'에 하나씩 쌓여요.</p>' +
    '<p style="margin-top:12px;font-size:11px;color:#93a3b8;">* 편지 부치기는 가까운 📮 구름택배 우체통에서 하실 수 있습니다.</p>',''')
rep('''  $('cr-title').textContent = zone === 'cloud' ? '🪦 구름 정원에 자리 만들기' : '🌿 꽃잔디 쉼터에 자리 만들기';''',
    '''  $('cr-title').textContent = zone === 'cloud' ? '🪦 추모 비석 자리에 묘비 세우기' : '🌿 꽃잔디 쉼터 자리 꾸미기';''')
rep('''    if (!s) { toast(zone === 'cloud' ? '구름 정원에 빈자리가 없어요' : '꽃잔디 쉼터에 빈자리가 없어요'); return; }''',
    '''    if (!s) { toast(zone === 'cloud' ? '추모 비석에 빈자리가 없어요' : '꽃잔디 쉼터에 빈자리가 없어요'); return; }''')
rep('''    { z: 'cloud', name: '☁️ 구름 정원 · 별빛 묘비', ico: '🪦' },''',
    '''    { z: 'cloud', name: '🪦 추모 비석 · 별빛 묘비', ico: '🪦' },''')
rep('''        '<ul><li>사연·한마디 삭제 요청: 아이 이름과 자리 위치(구름 정원/꽃잔디 쉼터), 로그인에 쓴 카카오·Google 계정</li>' +''',
    '''        '<ul><li>사연·한마디 삭제 요청: 아이 이름과 자리 위치(추모 비석/꽃잔디 쉼터), 로그인에 쓴 카카오·Google 계정</li>' +''')
rep('''/* 비석 — 기본 / 새로 깎기 (구름 정원 묘비만) */''', '''/* 비석 — 기본 / 새로 깎기 (추모 비석 묘비만) */''')

# 목록 모달 자리 수
rep('''    const cap = zz.z === 'cloud' ? 15 : 6;''',
    '''    const cap = zz.z === 'cloud' ? GRAVE_SLOT_COUNT : SHELTER_SLOT_COUNT;''')

# 눌러서 안내하는 '부스 앞 방석' 문구(엎드린 아이 삭제)
rep('''    '부스 앞 방석에서 낮잠을 자고 있어요',''', '''    '구름 위에서 낮잠을 자고 있어요',''')

open(p, 'w', encoding='utf-8').write(s)
print('patch8 ok')
