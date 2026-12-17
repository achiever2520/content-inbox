"""콘텐츠 인박스 v11 검증 — ① PDF 문구(4050 제거) ② 키워드 칩 안 비기 ③ 오늘의 제작 현황 카드 스타일
                             ④ SW 캐시 v11·네트워크 우선 ⑤ 데이터(localStorage 키) 보존

로컬:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       CI_BASE=http://127.0.0.1:8791/ python3 projects/content-inbox/verify_v11.py
라이브: 같은 명령에 CI_BASE=https://achiever2520.github.io/content-inbox/ CI_SHOTS=/workspace/downloads/content-inbox-v11-live
"""
import os
import time
import urllib.request
from urllib.parse import quote

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CI_BASE", "http://127.0.0.1:8791/").rstrip("/") + "/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v11"
os.makedirs(SHOTS, exist_ok=True)

LEDGER = "인스타 릴스 팔로워 늘리는 방법, 조회수 알고리즘 후킹 콘텐츠 기획"
SHORT = "평범한 주부 어머니를 1년 안에 월"
TINY = "짧은 아이디어"
LABEL = "처음이신가요? 5분 만에 따라하는 토큰 발급 설명서 (PDF)"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def item(i, text, **kw):
    d = {"id": "v11-%d" % i, "text": text, "url": "", "type": "정보신뢰형", "due": "1주일 내",
         "channel": "인스타 콘텐츠", "star": False,
         "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": "",
                   "caption": "", "cta": ""},
         "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
         "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1}
    d.update(kw)
    return d


ITEMS = [item(1, LEDGER), item(2, SHORT), item(3, TINY)]


def open_page(browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=w <= 700, has_touch=w <= 700, locale="ko-KR",
                              timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.errs = errs
    return ctx, page


def clean(errs):
    return [e for e in errs if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]


def seed_and_load(page, url):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#grid", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.evaluate(
        """items => {
            localStorage.setItem('content_inbox_v1', JSON.stringify({
              v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'', posts:[], at:0}, goals: {}, items: items}));
            localStorage.setItem('content_inbox_igtoken_v1', 'IGQVJv11token');
        }""",
        ITEMS,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(700)


def main():
    nonce = str(int(time.time()))
    req = urllib.request.Request(BASE + "?v=" + nonce, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        html = r.read().decode("utf-8", "ignore")
        status = r.status
    check("HTTP 200", status == 200, status)
    check("index.html: styles.css?v=11", 'href="styles.css?v=11"' in html, "styles.css?v=11 없음")
    check("index.html: app.js?v=11", 'src="app.js?v=11"' in html, "app.js?v=11 없음")
    check("index.html: PDF 버튼 문구 '5분 만에 따라하는'", LABEL in html, "버튼 문구 불일치")
    check("index.html: 4050 표현 없음", "4050" not in html, [l for l in html.splitlines() if "4050" in l][:3])
    check("index.html: PDF download 파일명 4050 없음",
          'download="인스타-토큰-발급-설명서.pdf"' in html, "download 속성 불일치")

    with urllib.request.urlopen(BASE + "sw.js?t=" + nonce, timeout=40) as r:
        sw = r.read().decode("utf-8", "ignore")
    check("sw.js: CACHE content-inbox-v11", 'const CACHE = "content-inbox-v11"' in sw, sw.splitlines()[8][:80])
    check("sw.js: skipWaiting + clients.claim", "skipWaiting()" in sw and "clients.claim()" in sw)
    check("sw.js: 코드·스타일 네트워크 우선", "NET_FIRST" in sw and "ignoreSearch" in sw)

    with urllib.request.urlopen(BASE + "app.js?t=" + nonce, timeout=60) as r:
        js = r.read().decode("utf-8", "ignore")
    check("app.js: CI.version v11", 'version: "content-inbox-v11"' in js)
    check("app.js: updateUser 자동 호출 없음(예전 백업 지우기 버튼 1곳만)",
          js.count("sbClient.auth.updateUser(") == 1, js.count("sbClient.auth.updateUser("))

    with urllib.request.urlopen(BASE + "instagram-token-guide.html?t=" + nonce, timeout=40) as r:
        guide = r.read().decode("utf-8", "ignore")
    check("설명서 HTML: 4050 없음 · '5분 만에 그대로 따라하기'",
          "4050" not in guide and "5분 만에 그대로 따라하기" in guide)

    pdf_url = BASE + "instagram-token-guide.pdf?t=" + nonce
    with urllib.request.urlopen(pdf_url, timeout=60) as r:
        pdf = r.read()
    check("PDF 200 · 9쪽 분량(400KB 이상)", pdf[:4] == b"%PDF" and len(pdf) > 400000, len(pdf))
    check("PDF 안에 4050 문자열 없음", b"4050" not in pdf, "바이너리에서 발견")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ─── 1280×900 · 대시보드 '오늘의 제작 현황' 카드 = 4칸 그리드 ───
        ctx, page = open_page(browser, 1280, 900)
        seed_and_load(page, BASE + "?d=" + nonce)
        page.evaluate("() => { const b = document.getElementById('backupBar'); if (b) b.hidden = true; }")
        page.evaluate("() => CI.setView && CI.setView('dash')")
        page.wait_for_timeout(600)
        card = page.evaluate("""() => {
            const sum = document.getElementById('tkSum');
            const grid = document.querySelector('.tk-sum-grid');
            const cs = getComputedStyle(sum), gs = getComputedStyle(grid);
            const r = sum.getBoundingClientRect();
            const cells = [...grid.children].map(c => Math.round(c.getBoundingClientRect().width));
            return {display: gs.display, cols: gs.gridTemplateColumns.split(' ').length,
                    radius: parseFloat(cs.borderRadius), bg: cs.backgroundColor,
                    pad: parseFloat(cs.paddingTop), w: Math.round(r.width), cellW: cells,
                    overflow: document.documentElement.scrollWidth - innerWidth};
        }""")
        check("데스크톱: '오늘의 제작 현황' 그리드 display=grid", card["display"] == "grid", card)
        check("데스크톱: 4칸 그리드", card["cols"] == 4, card)
        check("데스크톱: 카드 스타일(둥근 모서리·배경·여백)", card["radius"] >= 8 and card["bg"] not in ("rgba(0, 0, 0, 0)", "transparent") and card["pad"] >= 10, card)
        check("데스크톱: 4칸이 같은 폭", len(set(card["cellW"])) == 1, card["cellW"])
        check("데스크톱: 가로 넘침 없음", card["overflow"] <= 1, card["overflow"])
        page.locator("#tkSum").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.locator("#tkSum").screenshot(path=os.path.join(SHOTS, "live_v11_tksum_1280x900.png"))
        page.screenshot(path=os.path.join(SHOTS, "live_v11_dash_1280x900.png"))
        st = page.evaluate("""async () => ({keys: await caches.keys(),
            sw: !!(await navigator.serviceWorker.getRegistration())})""")
        check("SW: 캐시 이름 content-inbox-v11", any("content-inbox-v11" in k for k in st["keys"]), st["keys"])
        check("SW: 옛 캐시(v10 이하) 남지 않음", not any(k.startswith("content-inbox-v") and k != "content-inbox-v11" for k in st["keys"]), st["keys"])
        check("데스크톱: 콘솔 에러 0", len(clean(page.errs)) == 0, clean(page.errs)[:3])
        ctx.close()

        # ─── 390×844 · 모바일 2칸 그리드 + 키워드 칩 ───
        ctx, page = open_page(browser, 390, 844)
        seed_and_load(page, BASE + "?m=" + nonce)
        page.evaluate("() => { const b = document.getElementById('backupBar'); if (b) b.hidden = true; }")
        page.evaluate("() => CI.setView && CI.setView('dash')")
        page.wait_for_timeout(500)
        mob = page.evaluate("""() => {
            const grid = document.querySelector('.tk-sum-grid');
            const gs = getComputedStyle(grid);
            return {display: gs.display, cols: gs.gridTemplateColumns.split(' ').length,
                    overflow: document.documentElement.scrollWidth - innerWidth};
        }""")
        check("모바일: 그리드 display=grid · 2칸", mob["display"] == "grid" and mob["cols"] == 2, mob)
        check("모바일: 가로 넘침 없음", mob["overflow"] <= 1, mob["overflow"])
        page.screenshot(path=os.path.join(SHOTS, "live_v11_dash_390x844.png"))
        page.evaluate("() => CI.setView('inbox')")
        page.wait_for_timeout(500)

        for title, want in (("평범한 주부", (SHORT, 2)), ("짧은 아이디어", (TINY, 1))):
            page.locator(".card", has_text=title).first.click()
            page.wait_for_selector("#detailModal.open", timeout=10000)
            page.wait_for_timeout(500)
            kws = page.evaluate("() => [...document.querySelectorAll('#refKwChips .refkw-chip')].map(b => b.dataset.refkw)")
            empty = page.locator("#refKwChips .refkw-empty").count()
            check("키워드 칩 — '%s': 빈 칸 없음" % want[0][:14], empty == 0 and len(kws) >= 1, kws)
            check("키워드 칩 — '%s': %d개 이상" % (want[0][:14], want[1]), len(kws) >= want[1], kws)
            check("키워드 칩 — '%s': 조사·숫자만 남은 칩 없음" % want[0][:14],
                  all(not k.replace(" ", "").isdigit() and k not in ("안에", "월") for k in kws), kws)
            if title == "평범한 주부":
                page.locator("#refKwChips").screenshot(path=os.path.join(SHOTS, "live_v11_refkw_mother.png"))
                page.screenshot(path=os.path.join(SHOTS, "live_v11_detail_390x844.png"))
            page.click("#dtClose")
            page.wait_for_timeout(300)

        # ─── 데이터 보존 ───
        raw = page.evaluate("() => localStorage.getItem('content_inbox_v1')")
        page.locator(".card").first.click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.fill("#fOrig", LEDGER + " (고치기)")
        page.wait_for_timeout(900)
        page.click("#dtClose")
        page.wait_for_timeout(400)
        now = page.evaluate("""() => ({raw: localStorage.getItem('content_inbox_v1'),
            token: localStorage.getItem('content_inbox_igtoken_v1'),
            states: localStorage.getItem('content_inbox_states'),
            n: CI.state().items.length})""")
        check("데이터: 기존 3건 그대로", now["n"] == 3, now["n"])
        check("데이터: 토큰 키 그대로", now["token"] == "IGQVJv11token", now["token"])
        check("데이터: content_inbox_v1 키 그대로(파싱 가능)", '"items"' in (now["raw"] or ""), (now["raw"] or "")[:40])
        check("데이터: content_inbox_states 건드리지 않음", now["states"] is None, now["states"])
        check("데이터: 본문 수정이 반영됨", "고치기" in (now["raw"] or ""), "저장 안 됨")
        check("모바일: 콘솔 에러 0", len(clean(page.errs)) == 0, clean(page.errs)[:3])
        ctx.close()

        browser.close()

    ok = sum(1 for _, o, _ in results if o)
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    print("스크린샷: " + SHOTS)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
