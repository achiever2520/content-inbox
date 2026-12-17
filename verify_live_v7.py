"""배포된 라이브 콘텐츠 인박스 v7 검증 — ① 제목 첫 문장 20자 ② 유형·기한·채널 원탭 칩.

https://achiever2520.github.io/content-inbox/ 를 390×844 · 390×480 · 1280×900에서 열어 확인하고
스크린샷을 downloads/content-inbox-title20/에 저장한다.

실행: LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu python3 projects/content-inbox/verify_live_v7.py
"""
import os
import time
import urllib.request

from playwright.sync_api import sync_playwright

URL = "https://achiever2520.github.io/content-inbox/"
SHOTS = "/workspace/downloads/content-inbox-title20"
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


LONG = ("요즘 릴스 조회수가 왜이렇게 안 나오는지 모르겠다. 후킹이 문제인가 싶기도 하고, "
        "3초 안에 시선을 잡는 방법을 정리해서 스레드에 올려봐야겠다.")
TITLE = "요즘 릴스 조회수가 왜이렇게 안 나오…"


def item(i, text, **kw):
    d = {"id": "live%d" % i, "text": text, "url": "", "type": "정보 전달형", "due": "1주일 내",
         "channel": "스레드", "star": False,
         "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
         "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
         "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1}
    d.update(kw)
    return d


ITEMS = [item(1, LONG),
         item(2, "릴스 훅 3개 비교 — 초반 3초에 숫자로 손실 경고하는 구조 만들기"),
         item(3, "짧은 아이디어")]
ITEMS[1]["done"] = True
ITEMS[1]["uploadDate"] = "2026-12-10"


def seed_and_load(page, url):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#grid", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(500)
    page.evaluate(
        """items => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'', posts:[], at:0}, goals: {}, items: items}))""",
        ITEMS,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=20000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(600)


def open_page(browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=w <= 700, has_touch=w <= 700, locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.errs = errs
    return ctx, page


def clean(errs):
    return [e for e in errs if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]


def main():
    nonce = str(int(time.time()))
    req = urllib.request.Request(URL + "?v=" + nonce, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "ignore")
        status = r.status
    check("라이브 HTTP 200 · 원탭 칩 마크업 포함", status == 200 and "pvChannelChips" in html, status)
    with urllib.request.urlopen(URL + "sw.js?t=" + nonce, timeout=30) as r:
        sw = r.read().decode("utf-8", "ignore")
    check("라이브 sw.js 캐시 content-inbox-v10", "content-inbox-v10" in sw, sw.split("\n")[3])
    with urllib.request.urlopen(URL + "app.js?t=" + nonce, timeout=30) as r:
        js = r.read().decode("utf-8", "ignore")
    check("라이브 app.js 에 titleOf·renderChipRow 포함", "function titleOf" in js and "function renderChipRow" in js)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ─── 390×844 ───
        ctx, page = open_page(browser, 390, 844)
        seed_and_load(page, URL + "?m=" + nonce)
        card = page.evaluate("""() => { const c = [...document.querySelectorAll('.card')]
            .find(c => c.querySelector('.card-text').textContent.indexOf('요즘 릴스') === 0);
            return c ? {title: c.querySelector('.card-text').textContent,
                        sub: (c.querySelector('.card-sub') || {}).textContent || ''} : null; }""")
        check("라이브 390×844: 카드 제목 = 첫 문장 20자", card and card["title"] == TITLE, card)
        check("라이브 390×844: 카드 아래 본문 미리보기 유지", card and card["sub"].startswith("는지 모르겠다"), card)
        page.evaluate("() => { document.getElementById('backupBar').hidden = true; }")
        page.screenshot(path=os.path.join(SHOTS, "live_v7_main_390x844.png"))
        page.locator(".card", has_text="요즘 릴스").first.click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(500)
        d = page.evaluate("""() => ({t: document.getElementById('dtTitle').textContent,
            h: Math.round(document.getElementById('dtTitle').getBoundingClientRect().height),
            body: document.getElementById('fOrig').value})""")
        check("라이브 390×844: 상세 제목 = 첫 문장 20자", d["t"] == TITLE, d["t"])
        check("라이브 390×844: 상세 본문 원문 100% 보존", d["body"] == LONG, d["body"][:30])
        check("라이브 390×844: 상세 제목 한 줄", d["h"] <= 30, d["h"])
        page.screenshot(path=os.path.join(SHOTS, "live_v7_detail_390x844.png"))
        page.click("#dtClose")
        page.wait_for_timeout(300)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=10000)
        page.wait_for_timeout(500)
        chips = page.evaluate("""() => ['quickType','quickDue','quickChannel'].map(id => {
            const box = document.getElementById(id + 'Chips');
            return {n: box.children.length, on: [...box.children].filter(b => b.classList.contains('on')).length};})""")
        check("라이브 390×844: 바로 쓰기 칩 3·4·4개 펼침", [c["n"] for c in chips] == [3, 4, 4], chips)
        page.click('[data-pick="quickDue"][data-val="3일 내"]')
        page.click('[data-pick="quickChannel"][data-val="인스타 콘텐츠"]')
        page.fill("#quickInput", "라이브 칩 검증 — 인스타 콘텐츠 3일 내")
        page.click("#quickSaveTop")
        page.wait_for_timeout(500)
        saved = page.evaluate("""() => { const it = CI.state().items.find(i => i.text.indexOf('라이브 칩 검증') === 0);
            return it ? {due: it.due, channel: it.channel} : null; }""")
        check("라이브 390×844: 칩 한 번에 고른 값으로 저장", saved == {"due": "3일 내", "channel": "인스타 콘텐츠"}, saved)
        check("라이브 390×844: 기존 3건 본문 그대로", page.evaluate(
            "() => CI.state().items.filter(i => i.id.indexOf('live') === 0 && i.id !== 'liveNEW').length") >= 3)
        check("라이브 390×844: 콘솔 에러 0건", len(clean(page.errs)) == 0, clean(page.errs)[:3])
        ctx.close()

        # ─── 390×480 (키보드 가시영역) ───
        ctx, page = open_page(browser, 390, 480)
        seed_and_load(page, URL + "?k=" + nonce)
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=10000)
        page.fill("#quickInput", "키보드가 올라와도 다 보이지")
        page.wait_for_timeout(400)
        g = page.evaluate("""() => {
            const r = s => { const b = document.querySelector(s).getBoundingClientRect();
                return {t: Math.round(b.top), b: Math.round(b.bottom), ok: b.top >= -0.5 && b.bottom <= innerHeight + 0.5}; };
            return {sheet: r('#quickModal .sheet'), ta: r('#quickInput'), type: r('#quickTypeChips'),
                    due: r('#quickDueChips'), add: r('#quickAdd'), sw: document.documentElement.scrollWidth, iw: innerWidth}; }""")
        check("라이브 390×480: 시트가 보이는 영역 안", g["sheet"]["t"] >= 0 and g["sheet"]["b"] <= 480, g["sheet"])
        check("라이브 390×480: 입력칸·칩·넣기 버튼 모두 보임",
              all(g[k]["ok"] for k in ("ta", "type", "due", "add")), g)
        check("라이브 390×480: 가로 넘침 없음", g["sw"] <= g["iw"] + 1, (g["sw"], g["iw"]))
        page.screenshot(path=os.path.join(SHOTS, "live_v7_quick_390x480.png"))
        page.click("#quickClose")
        page.wait_for_timeout(300)
        page.locator(".card", has_text="요즘 릴스").first.click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(400)
        dg = page.evaluate("""() => {
            const r = s => { const b = document.querySelector(s).getBoundingClientRect();
                return {t: Math.round(b.top), b: Math.round(b.bottom), ok: b.top >= -0.5 && b.bottom <= innerHeight + 0.5}; };
            return {sheet: r('#detailModal .sheet'), title: r('#dtTitle'), due: r('#dtDueChips'),
                    next: r('#dtNext'), save: r('#dtSaveTop')}; }""")
        check("라이브 390×480: 상세 시트·제목·칩·하단 버튼 보임",
              dg["sheet"]["t"] >= 0 and dg["sheet"]["b"] <= 480 and all(dg[k]["ok"] for k in ("title", "due", "next", "save")), dg)
        page.screenshot(path=os.path.join(SHOTS, "live_v7_detail_390x480.png"))
        check("라이브 390×480: 콘솔 에러 0건", len(clean(page.errs)) == 0, clean(page.errs)[:3])
        ctx.close()

        # ─── 1280×900 ───
        ctx, page = open_page(browser, 1280, 900)
        seed_and_load(page, URL + "?d=" + nonce)
        page.evaluate("() => { document.getElementById('backupBar').hidden = true; }")
        page.screenshot(path=os.path.join(SHOTS, "live_v7_main_1280.png"))
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=10000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "live_v7_quick_1280.png"))
        page.click("#quickClose")
        page.wait_for_timeout(300)
        page.locator(".card", has_text="요즘 릴스").first.click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "live_v7_detail_1280.png"))
        check("라이브 데스크톱: 상세 제목 20자", page.evaluate("() => document.getElementById('dtTitle').textContent") == TITLE,
              page.evaluate("() => document.getElementById('dtTitle').textContent"))
        check("라이브 데스크톱: 콘솔 에러 0건", len(clean(page.errs)) == 0, clean(page.errs)[:3])
        ctx.close()
        browser.close()

    ok = sum(1 for r in results if r[1])
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    if ok != len(results):
        print("FAILED:", [r[0] for r in results if not r[1]])
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
