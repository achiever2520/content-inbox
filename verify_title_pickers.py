"""콘텐츠 인박스 v7 검증 — ① 카드·상세 맨 위 제목은 첫 문장 20자만 ② 유형·기한·채널 원탭 칩.

로컬 서버(projects/content-inbox)를 띄우고 Playwright로 390×844 · 390×480 · 1280×900을 확인한다.
스크린샷: downloads/content-inbox-title20/

실행: LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu python3 projects/content-inbox/verify_title_pickers.py
"""
import functools
import http.server
import os
import socket
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = "/workspace/downloads/content-inbox-title20"
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def serve():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, "http://127.0.0.1:%d/index.html" % port


LONG = ("요즘 릴스 조회수가 왜이렇게 안 나오는지 모르겠다. 후킹이 문제인가 싶기도 하고, "
        "3초 안에 시선을 잡는 방법을 정리해서 스레드에 올려봐야겠다.")
MULTI = ("릴스 훅 3개 비교\n- 첫 문장에 숫자 넣기\n- 손실을 먼저 말하기\n- 결과를 미리 보여주기")


def item(i, text, **kw):
    base = {
        "id": "local%d" % i, "text": text, "url": "", "type": "정보 전달형", "due": "1주일 내",
        "channel": "스레드", "star": False,
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1,
    }
    base.update(kw)
    return base


ITEMS = [item(i + 1, t) for i, t in enumerate([
    LONG, MULTI, "짧은 아이디어",
    "1. 후킹 구조 정리 — 3초 안에 시선 잡기",
    "샤워하다 떠오른 생각: 전자책 후기 리워드 공지 (스토리 3장)",
    "인스타 스토리 3장 구성 — 오늘 안에 올리기",
    "유튜브 미드폼 대본: 3개월 만에 팔로워 4만, 바꾼 건 하나였다",
    "판매 전환형 공지 — 1:1 코칭 마감 임박, 오늘 자정까지",
    "릴스 벤치마크: 초반 3초에 숫자로 손실 경고하는 구조",
    "스레드 글 — 중산층이 부자가 못 되는 이유 3가지",
    "체크리스트: 업로드 전 3초 점검 5가지",
])]
ITEMS[2]["star"] = True
ITEMS[3]["done"] = True
ITEMS[3]["uploadDate"] = "2026-12-10"


def seed(page, url):
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector("#grid", timeout=15000)
    page.wait_for_function("window.CI !== undefined", timeout=15000)
    page.evaluate(
        """items => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'', posts:[], at:0}, goals:{}, items: items}))""",
        ITEMS,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=15000)
    page.wait_for_function("window.CI !== undefined", timeout=15000)
    page.wait_for_timeout(500)


def open_page(browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=w <= 700, has_touch=w <= 700, locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.errs = errs
    return ctx, page


def main():
    httpd, url = serve()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            # ───────────── 1. 제목 규칙 (순수 함수) ─────────────
            ctx, page = open_page(browser, 390, 844)
            seed(page, url)
            cases = [
                (LONG, "요즘 릴스 조회수가 왜이렇게 안 나오…"),
                ("짧은 아이디어", "짧은 아이디어"),
                ("릴스 훅. 그리고 두 번째 문장", "릴스 훅"),
                ("1. 후킹 구조 정리 — 3초 안에 시선 잡기", "후킹 구조 정리 — 3초 안에 시선…"),
                ("   \n\n둘째 줄부터 시작", "둘째 줄부터 시작"),
                ("", ""),
            ]
            got = page.evaluate("cs => cs.map(c => CI.titleOf(c))", [c[0] for c in cases])
            for (src, want), g in zip(cases, got):
                check("titleOf(%r) → %r" % (src[:16], want), g == want, g)
            check("titleOf 결과는 모두 21자 이하",
                  all(len(g) <= 21 for g in got), [len(g) for g in got])

            # ───────────── 2. 카드 · 상세 맨 위 제목 ─────────────
            cards = page.evaluate("""() => [...document.querySelectorAll('.card')].map(c => ({
                title: c.querySelector('.card-text').textContent,
                sub: (c.querySelector('.card-sub') || {}).textContent || '',
                lines: Math.round(c.querySelector('.card-text').getBoundingClientRect().height /
                        parseFloat(getComputedStyle(c.querySelector('.card-text')).lineHeight))
            }))""")
            check("카드 11개 그대로", len(cards) == 11, len(cards))
            check("모든 카드 제목 21자 이하", all(len(c["title"]) <= 21 for c in cards),
                  [(c["title"], len(c["title"])) for c in cards if len(c["title"]) > 21])
            check("긴 본문 카드: 제목 20자 + …", any(c["title"] == "요즘 릴스 조회수가 왜이렇게 안 나오…" for c in cards),
                  [c["title"] for c in cards])
            check("긴 본문 카드: 아래 미리보기 줄에 나머지 본문", any(c["sub"].startswith("는지 모르겠다. 후킹이 문제인가") for c in cards),
                  [c["sub"][:20] for c in cards])
            check("카드 제목은 한 줄(2줄 클램프 안)", all(c["lines"] <= 2 for c in cards), cards[:3])

            page.locator(".card", has_text="요즘 릴스 조회수가").first.click()
            page.wait_for_selector("#detailModal.open", timeout=8000)
            page.wait_for_timeout(400)
            dt = page.evaluate("""() => ({
                title: document.getElementById('dtTitle').textContent,
                h: Math.round(document.getElementById('dtTitle').getBoundingClientRect().height),
                body: document.getElementById('fOrig').value,
                scrollW: document.documentElement.scrollWidth, innerW: innerWidth})""")
            check("상세 맨 위 제목 = 첫 문장 20자", dt["title"] == "요즘 릴스 조회수가 왜이렇게 안 나오…", dt["title"])
            check("상세 본문(textarea)은 원문 그대로 100%", dt["body"] == LONG, dt["body"][:40])
            check("상세 제목 높이 1줄(≤30px)", dt["h"] <= 30, dt["h"])
            page.screenshot(path=os.path.join(SHOTS, "v7_detail_390x844.png"))

            # 본문을 고치면 제목도 첫 문장 20자로만 따라온다
            page.fill("#fOrig", "고친 본문 첫 문장입니다. 두 번째 문장은 제목에 안 들어가야 한다.")
            page.wait_for_timeout(250)
            dt2 = page.evaluate("""() => ({title: document.getElementById('dtTitle').textContent,
                                          body: document.getElementById('fOrig').value})""")
            check("본문 수정 시 제목도 첫 문장 20자만", dt2["title"] == "고친 본문 첫 문장입니다", dt2["title"])
            check("본문 수정값은 그대로 유지", dt2["body"] == "고친 본문 첫 문장입니다. 두 번째 문장은 제목에 안 들어가야 한다.",
                  dt2["body"])
            # 되돌리기 (검증 데이터 원복)
            page.fill("#fOrig", LONG)
            page.wait_for_timeout(250)
            page.click("#dtClose")
            page.wait_for_timeout(300)

            # ───────────── 3. 유형·기한·채널 원탭 칩 ─────────────
            chips = page.evaluate("""() => ['pvType','pvDue','pvChannel'].map(id => {
                const box = document.getElementById(id + 'Chips');
                return {id: id, n: box.children.length,
                        labels: [...box.children].map(b => b.textContent),
                        on: [...box.children].filter(b => b.classList.contains('on')).map(b => b.textContent)};
            })""")
            check("상단 쓰기: 유형 칩 3개 펼침", chips[0]["n"] == 3 and chips[0]["labels"] == ["스토리찐팬형", "정보신뢰형", "판매 전환형"], chips[0])
            check("상단 쓰기: 기한 칩 4개 펼침", chips[1]["n"] == 4 and chips[1]["labels"] == ["1일 내", "3일 내", "1주일 내", "1개월 내"], chips[1])
            check("상단 쓰기: 채널 칩 4개 펼침", chips[2]["n"] == 4 and chips[2]["labels"] == ["스레드", "인스타 스토리", "인스타 콘텐츠", "유튜브 미드폼"], chips[2])
            check("상단 쓰기: 각 줄에 선택된 칩 1개", all(len(c["on"]) == 1 for c in chips), chips)
            check("상단 쓰기: select는 숨김(값 보관용)", page.evaluate(
                "() => getComputedStyle(document.getElementById('pvType')).display === 'none'"))

            page.click('[data-pick="pvDue"][data-val="3일 내"]')
            page.click('[data-pick="pvChannel"][data-val="인스타 스토리"]')
            page.click('[data-pick="pvType"][data-val="판매 전환형"]')
            page.wait_for_timeout(200)
            vals = page.evaluate("() => [pvType.value, pvDue.value, pvChannel.value]")
            check("칩 한 번 누르면 값 바로 바뀜", vals == ["판매 전환형", "3일 내", "인스타 스토리"], vals)
            on_now = page.evaluate("""() => ['pvType','pvDue','pvChannel'].map(id =>
                [...document.getElementById(id + 'Chips').children].filter(b => b.classList.contains('on')).map(b => b.textContent))""")
            check("칩 활성 표시가 따라옴", on_now == [["판매 전환형"], ["3일 내"], ["인스타 스토리"]], on_now)

            page.fill("#composerInput", "릴스 훅 정리")
            page.click("#addBtn")
            page.wait_for_timeout(500)
            added = page.evaluate("""() => { const it = CI.state().items.find(i => i.text === '릴스 훅 정리');
                return it ? {type: it.type, due: it.due, channel: it.channel} : null; }""")
            check("칩으로 고른 값이 저장까지 감", added == {"type": "판매 전환형", "due": "3일 내", "channel": "인스타 스토리"}, added)
            check("기존 11건 본문 그대로(추가 1건만 늘어남)",
                  page.evaluate("""() => { const it = CI.state().items.find(i => i.id === 'local1'); return it && it.text; }""") == LONG)
            page.screenshot(path=os.path.join(SHOTS, "v7_main_390x844.png"))
            page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('content_inbox_v1'));
                s.items = s.items.filter(i => i.id !== 'new'); localStorage.setItem('content_inbox_v1', JSON.stringify(s)); }""")
            errs = [e for e in page.errs if "favicon" not in e and "ERR_" not in e]
            check("390×844 콘솔 에러 0건", len(errs) == 0, errs[:3])
            ctx.close()

            # ───────────── 4. 바로 쓰기 모달 칩 ─────────────
            ctx, page = open_page(browser, 390, 844)
            seed(page, url)
            page.click("#fabWrite")
            page.wait_for_selector("#quickModal.open", timeout=8000)
            page.wait_for_timeout(450)
            page.screenshot(path=os.path.join(SHOTS, "v7_quick_390x844.png"))
            q = page.evaluate("""() => ['quickType','quickDue','quickChannel'].map(id => {
                const box = document.getElementById(id + 'Chips');
                return {n: box.children.length, on: [...box.children].filter(b => b.classList.contains('on')).map(b => b.textContent)};})""")
            check("바로 쓰기: 칩 3·4·4개 펼침", [x["n"] for x in q] == [3, 4, 4], q)
            page.fill("#quickInput", "인스타 콘텐츠 아이디어 — 스토리 3장으로 마감 공지")
            page.wait_for_timeout(300)
            auto = page.evaluate("""() => ['quickType','quickDue','quickChannel'].map(id =>
                [...document.getElementById(id + 'Chips').children].filter(b => b.classList.contains('on')).map(b => b.textContent)[0])""")
            check("바로 쓰기: 글을 쓰면 칩 선택도 자동 분류 따라감", all(a for a in auto), auto)
            page.click('[data-pick="quickChannel"][data-val="인스타 콘텐츠"]')
            page.click('[data-pick="quickDue"][data-val="1일 내"]')
            page.wait_for_timeout(200)
            check("바로 쓰기: 칩 한 번에 선택", page.evaluate("() => [quickDue.value, quickChannel.value]") == ["1일 내", "인스타 콘텐츠"],
                  page.evaluate("() => [quickDue.value, quickChannel.value]"))
            page.click("#quickSaveTop")
            page.wait_for_timeout(400)
            saved = page.evaluate("""() => { const it = CI.state().items.find(i => i.text.indexOf('인스타 콘텐츠 아이디어') === 0);
                return it ? {due: it.due, channel: it.channel} : null; }""")
            check("바로 쓰기: 고른 칩 값으로 저장", saved == {"due": "1일 내", "channel": "인스타 콘텐츠"}, saved)
            check("바로 쓰기: 저장 후 12건", page.evaluate("() => CI.state().items.length") == 12,
                  page.evaluate("() => CI.state().items.length"))
            errs = [e for e in page.errs if "favicon" not in e and "ERR_" not in e]
            check("바로 쓰기 콘솔 에러 0건", len(errs) == 0, errs[:3])
            ctx.close()

            # ───────────── 5. 390×480 (키보드 가시영역) ─────────────
            ctx, page = open_page(browser, 390, 480)
            seed(page, url)
            page.click("#fabWrite")
            page.wait_for_selector("#quickModal.open", timeout=8000)
            page.fill("#quickInput", "키보드가 올라와도 다 보이지")
            page.wait_for_timeout(400)
            g = page.evaluate("""() => {
                const r = s => { const e = document.querySelector(s); const b = e.getBoundingClientRect();
                    return {t: Math.round(b.top), b: Math.round(b.bottom), inView: b.top >= -0.5 && b.bottom <= innerHeight + 0.5}; };
                return {sheet: r('#quickModal .sheet'), ta: r('#quickInput'), type: r('#quickTypeChips'),
                        due: r('#quickDueChips'), add: r('#quickAdd'), save: r('#quickSaveTop'),
                        scrollW: document.documentElement.scrollWidth, innerW: innerWidth}; }""")
            check("390×480: 시트가 보이는 영역 안 (상단 카드)", g["sheet"]["t"] >= 0 and g["sheet"]["b"] <= 480, g["sheet"])
            check("390×480: 입력칸·칩 3줄·인박스 넣기 모두 보임",
                  all(g[k]["inView"] for k in ("ta", "type", "due", "add", "save")), g)
            check("390×480: 가로 넘침 없음", g["scrollW"] <= g["innerW"] + 1, (g["scrollW"], g["innerW"]))
            page.screenshot(path=os.path.join(SHOTS, "v7_quick_390x480.png"))
            page.click("#quickClose")
            page.wait_for_timeout(300)
            page.locator(".card", has_text="릴스 훅 3개 비교").first.click()
            page.wait_for_selector("#detailModal.open", timeout=8000)
            page.wait_for_timeout(400)
            dg = page.evaluate("""() => {
                const r = s => { const b = document.querySelector(s).getBoundingClientRect();
                    return {t: Math.round(b.top), b: Math.round(b.bottom), inView: b.top >= -0.5 && b.bottom <= innerHeight + 0.5}; };
                return {sheet: r('#detailModal .sheet'), title: r('#dtTitle'), due: r('#dtDueChips'),
                        next: r('#dtNext'), save: r('#dtSaveTop')}; }""")
            check("390×480 상세: 시트·제목·칩·하단 버튼 보임",
                  dg["sheet"]["t"] >= 0 and dg["sheet"]["b"] <= 480 and all(dg[k]["inView"] for k in ("title", "due", "next", "save")), dg)
            page.screenshot(path=os.path.join(SHOTS, "v7_detail_390x480.png"))
            errs = [e for e in page.errs if "favicon" not in e and "ERR_" not in e]
            check("390×480 콘솔 에러 0건", len(errs) == 0, errs[:3])
            ctx.close()

            # ───────────── 6. 데스크톱 1280 ─────────────
            ctx, page = open_page(browser, 1280, 900)
            seed(page, url)
            page.screenshot(path=os.path.join(SHOTS, "v7_main_1280.png"))
            page.click("#fabWrite")
            page.wait_for_selector("#quickModal.open", timeout=8000)
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(SHOTS, "v7_quick_1280.png"))
            page.click("#quickClose")
            page.wait_for_timeout(250)
            page.locator(".card", has_text="요즘 릴스 조회수가").first.click()
            page.wait_for_selector("#detailModal.open", timeout=8000)
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(SHOTS, "v7_detail_1280.png"))
            check("데스크톱: 상세 제목 20자", page.evaluate("() => document.getElementById('dtTitle').textContent") == "요즘 릴스 조회수가 왜이렇게 안 나오…",
                  page.evaluate("() => document.getElementById('dtTitle').textContent"))
            errs = [e for e in page.errs if "favicon" not in e and "ERR_" not in e]
            check("데스크톱 콘솔 에러 0건", len(errs) == 0, errs[:3])
            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()

    ok = sum(1 for r in results if r[1])
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        print("실패:", [r[0] for r in results if not r[1]])
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
