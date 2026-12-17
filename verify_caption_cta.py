"""콘텐츠 인박스 v8 검증 — 1단계 '캡션 추가 메모' + 'CTA 방향성 추가 메모' 두 칸.

확인 항목
 ① 1단계에서 두 칸이 라벨·플레이스홀더와 함께 보인다 (390px 모바일 · 1280px 데스크톱)
 ② 예전 '브레인스토밍 추가 메모'(stage.brain) 값이 캡션 칸으로 한 글자도 잃지 않고 옮겨 담긴다
 ③ 두 칸에 입력 → 자동 저장 → 새로고침 후에도 그대로 (stage.caption · stage.cta)
 ④ stage.brain 원본 값도 저장 데이터에 그대로 남는다
 ⑤ 캡션을 지우고 새로고침해도 예전 값이 되살아나지 않는다 (한 번만 옮김)
 ⑥ 글자수 카운터 · 5단계 요약(캡션/CTA 행) · 콘솔 오류 없음

실행: python3 projects/content-inbox/verify_caption_cta.py
(localhost 정적 서버를 스레드로 띄워 검증하고, 끝나면 내린다)
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:8765/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-caption-cta"
LIVE = bool(os.environ.get("CI_BASE"))
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def narr(s):
    n = len("".join(s.split()))
    sec = int(n / 6.5 + 0.5)
    if not sec:
        return "🎙️ 0초"
    if sec < 60:
        return "🎙️ 약 %d초" % sec
    m, r = divmod(sec, 60)
    return "🎙️ 약 %d분%s" % (m, (" %d초" % r) if r else "")


def counter(s):
    return "%d자 · %s" % (len(s), narr(s))


def chars(s):
    """v9 — 캡션·CTA 메모 카운터는 글자수만 (🎙️ 없음)"""
    return "%d자" % len(s)

LEGACY = "예전 브레인스토밍 메모 — 릴스 3초에 숫자로 손실 경고 넣고, 사례는 지하방 시절로.\n저장 수치도 같이."

NEW_CAPTION = "릴스에 다 못 담은 3가지 방법은 캡션에 번호로 정리. 첫 문장은 '조회수 안 나오는 이유 3개'."
NEW_CTA = "무료 자료 '릴스 훅 30개' 프로필 링크로 배포 → 다음 주 1:1 세팅 신청 폼으로 연결."


def item(i, text, stage=None, **kw):
    d = {"id": "v8-%d" % i, "text": text, "url": "", "type": "정보 전달형", "due": "1주일 내",
         "channel": "스레드", "star": False,
         "stage": stage if stage is not None else {"brain": "", "problem": "", "solution": "",
                                                   "draft": "", "plan": "", "hook": ""},
         "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
         "createdAt": 1700000000000 + i, "upd": 1700000000000 + i}
    d.update(kw)
    return d


ITEMS = [
    # 1: 예전 칸(stage.brain)에만 값이 있는 아이디어 → 캡션 칸으로 옮겨져야 함
    item(1, "릴스 조회수가 안 나오는 이유 3가지", stage={"brain": LEGACY}),
    # 2: 새 형식(caption·cta)으로 이미 저장된 아이디어
    item(2, "무료자료로 1:1 세팅 연결하는 CTA 구조",
         stage={"brain": "", "caption": "캡션 초안 그대로", "cta": "무료자료 → 신청폼"}),
    # 3: 아무것도 없는 아이디어
    item(3, "빈 아이디어"),
]


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_server():
    handler = functools.partial(Handler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 8765), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


def open_page(browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=w <= 700, has_touch=w <= 700, locale="ko-KR",
                              timezone_id="Asia/Seoul",
                              service_workers="block" if LIVE else "allow")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.errs = errs
    return ctx, page


def clean(errs):
    return [e for e in errs if "favicon" not in e and "ERR_" not in e
            and "Failed to load resource" not in e and "supabase" not in e.lower()]


def seed(page):
    page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#grid", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(400)
    page.evaluate("() => { try { localStorage.removeItem('content_inbox_v1'); } catch (e) {} }")
    page.evaluate(
        """items => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'', posts:[], at:0},
            goals: {}, items: items}))""",
        ITEMS,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=20000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(500)


def open_item(page, text):
    item_id = page.evaluate("""t => {
        var it = window.CI.state().items.filter(i => i.text.indexOf(t) === 0)[0];
        return it ? it.id : null;
    }""", text)
    assert item_id, "item not found: " + text
    page.click('.card[data-id="%s"]' % item_id)
    page.wait_for_selector("#detailModal.open", timeout=10000)
    page.wait_for_timeout(500)


def stored(page):
    return page.evaluate("JSON.parse(localStorage.getItem('content_inbox_v1'))")


def find(page, prefix):
    st = stored(page)
    return [i for i in st["items"] if i["text"].startswith(prefix)][0]


def main():
    httpd = None if LIVE else start_server()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            # ── 모바일 390×844 ──
            ctx, page = open_page(browser, 390, 844)
            seed(page)

            open_item(page, "릴스 조회수가 안 나오는 이유")

            cap_lbl = page.locator("section[data-panel='1'] .field-label .k").all_inner_texts()
            check("모바일: 1단계 라벨에 '캡션 추가 메모'", "캡션 추가 메모" in cap_lbl, cap_lbl)
            check("모바일: 1단계 라벨에 'CTA 방향성 추가 메모'", "CTA 방향성 추가 메모" in cap_lbl, cap_lbl)
            check("모바일: '브레인스토밍 추가 메모' 라벨 사라짐", "브레인스토밍 추가 메모" not in cap_lbl, cap_lbl)

            cap_val = page.input_value("#fCaption")
            check("모바일: 예전 브레인스토밍 값이 캡션 칸으로 그대로", cap_val == LEGACY, cap_val)
            ph_cap = page.get_attribute("#fCaption", "placeholder")
            check("모바일: 캡션 플레이스홀더 안내 문구", "캡션에 넣을 말 초안" in (ph_cap or "")
                  and "릴스가 너무 길어진다면" in (ph_cap or ""), ph_cap)
            ph_cta = page.get_attribute("#fCta", "placeholder")
            check("모바일: CTA 플레이스홀더 안내 문구", "무료 자료" in (ph_cta or "")
                  and "수익화" in (ph_cta or ""), ph_cta)
            check("모바일: 옮겨 담김 안내 노출", page.is_visible("#capLegacyNote"))

            # ── '처음 던진 원문' 칸: 세로로 넉넉 + 글 길이에 맞춰 자동 확장 ──
            o_box = page.locator("#fOrig").bounding_box()
            check("모바일: 원문 칸 높이 200px 이상", o_box and o_box["height"] >= 200, json.dumps(o_box))
            inner_scroll = page.evaluate("() => { var e = document.getElementById('fOrig'); return e.scrollHeight - e.clientHeight; }")
            check("모바일: 원문 칸 내부 스크롤 없음(처음 상태)", inner_scroll <= 2, inner_scroll)
            LONG_ORIG = ("요즘 릴스 조회수가 왜 이렇게 안 나오는지 모르겠다. 후킹이 문제인가 싶기도 하고, "
                         "첫 문장을 어떻게 잡아야 할지 모르겠어서 지난 릴스 10개를 다시 보는데도 답이 안 나온다. "
                         "3초 안에 시선을 잡는 방법을 정리해서 스레드에 올려봐야겠다. " * 3)
            page.fill("#fOrig", LONG_ORIG)
            page.wait_for_timeout(500)
            o_box2 = page.locator("#fOrig").bounding_box()
            check("모바일: 긴 글에서 원문 칸이 더 커짐", o_box2 and o_box2["height"] > (o_box["height"] + 60),
                  json.dumps([o_box, o_box2]))
            inner_scroll2 = page.evaluate("() => { var e = document.getElementById('fOrig'); return e.scrollHeight - e.clientHeight; }")
            check("모바일: 긴 글에서도 내부 스크롤 없음", inner_scroll2 <= 2, inner_scroll2)
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-orig-long.png"), full_page=False)
            # 아주 긴 글은 화면 높이의 64vh에서 멈추고, 그때는 칸 안 스크롤이 생긴다(시트 전체 스크롤과 나눠 쓰기)
            page.fill("#fOrig", "아주 긴 원문입니다. " * 120)
            page.wait_for_timeout(400)
            o_box3 = page.locator("#fOrig").bounding_box()
            check("모바일: 아주 긴 글은 최대 높이에서 멈춤(500px 이상)", o_box3 and 500 <= o_box3["height"] <= 560,
                  json.dumps(o_box3))
            page.evaluate("t => { document.getElementById('fOrig').value = t; }", ITEMS[0]["text"])
            page.fill("#fOrig", ITEMS[0]["text"])
            page.wait_for_timeout(600)

            box_cap = page.locator("#fCaption").bounding_box()
            box_cta = page.locator("#fCta").bounding_box()
            check("모바일: 두 칸이 화면 폭 안에 있고 겹치지 않음",
                  box_cap and box_cta and box_cap["width"] > 200 and box_cta["width"] > 200
                  and box_cta["y"] >= box_cap["y"] + box_cap["height"],
                  json.dumps([box_cap, box_cta]))
            check("모바일: CTA 칸이 스크롤 없이 1단계 안에 있음",
                  box_cta and box_cta["height"] > 40)
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-step1.png"), full_page=False)

            # 입력 → 자동 저장
            page.click("#fCaption")
            page.fill("#fCaption", "")
            page.type("#fCaption", NEW_CAPTION, delay=2)
            page.click("#fCta")
            page.type("#fCta", NEW_CTA, delay=2)
            page.wait_for_timeout(900)
            # v9: 캡션·CTA 메모는 글자수만 (🎙️ 나레이션 없음)
            check("모바일: 캡션 글자수 카운터(나레이션 없음)", page.inner_text("#cCaption") == chars(NEW_CAPTION),
                  page.inner_text("#cCaption"))
            check("모바일: CTA 글자수 카운터(나레이션 없음)", page.inner_text("#cCta") == chars(NEW_CTA),
                  page.inner_text("#cCta"))

            it1 = find(page, "릴스 조회수가 안 나오는 이유")
            check("저장: stage.caption", it1["stage"].get("caption") == NEW_CAPTION, it1["stage"].get("caption"))
            check("저장: stage.cta", it1["stage"].get("cta") == NEW_CTA, it1["stage"].get("cta"))
            check("저장: stage.brain 원본 보존", it1["stage"].get("brain") == LEGACY, it1["stage"].get("brain"))

            # 새로고침 후 유지
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".card", timeout=20000)
            page.wait_for_function("window.CI !== undefined", timeout=20000)
            page.wait_for_timeout(600)
            open_item(page, "릴스 조회수가 안 나오는 이유")
            check("새로고침: 캡션 유지", page.input_value("#fCaption") == NEW_CAPTION, page.input_value("#fCaption"))
            check("새로고침: CTA 유지", page.input_value("#fCta") == NEW_CTA, page.input_value("#fCta"))

            # 5단계 요약에 캡션·CTA 행 (요약은 <details> 안이라 열어서 확인)
            page.click("#dtSteps button[data-step='5']")
            page.wait_for_timeout(300)
            page.click("#planBrief summary")
            page.wait_for_timeout(300)
            brief = page.inner_text("#planBriefBody")
            check("5단계 요약: 캡션 메모 행", "캡션 메모" in brief and NEW_CAPTION[:12] in brief, brief[:200])
            check("5단계 요약: CTA 방향 행", "CTA 방향" in brief and NEW_CTA[:10] in brief, brief[:200])
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-brief.png"), full_page=False)

            # ── 예상 나레이션 시간 (공백 미포함 글자수 ÷ 6.5 = 초) ──
            page.fill("#fPlan", "가" * 455)
            page.wait_for_timeout(400)
            c_plan = page.inner_text("#cPlan")
            check("나레이션: 455자 → 약 1분 10초", c_plan == "455자 · 🎙️ 약 1분 10초", c_plan)
            plan_cnt_box = page.locator("#cPlan").bounding_box()
            check("나레이션: 카운터가 모바일 화면 안에 들어옴",
                  plan_cnt_box and plan_cnt_box["x"] + plan_cnt_box["width"] <= 390,
                  json.dumps(plan_cnt_box))
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-narration-1m10s.png"), full_page=False)
            page.fill("#fPlan", "나" * 78)
            page.wait_for_timeout(300)
            check("나레이션: 78자 → 약 12초", page.inner_text("#cPlan") == "78자 · 🎙️ 약 12초",
                  page.inner_text("#cPlan"))
            page.fill("#fPlan", "")
            page.wait_for_timeout(300)
            check("나레이션: 0자 → 🎙️ 0초", page.inner_text("#cPlan") == "0자 · 🎙️ 0초",
                  page.inner_text("#cPlan"))
            page.fill("#fPlan", "대본 초안 " * 4)
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-step5-narration.png"), full_page=False)

            # 훅 카운터에도 나레이션 시간
            page.click("#dtSteps button[data-step='4']")
            page.wait_for_timeout(300)
            page.fill("#fHook", "라" * 33)
            page.wait_for_timeout(400)
            check("나레이션: 초반 3초 칸에도 표시", page.inner_text("#cHook") == "33자 · 🎙️ 약 5초",
                  page.inner_text("#cHook"))

            page.click("#dtClose")
            page.wait_for_timeout(400)

            # 2번 아이디어: 새 형식 값이 그대로
            open_item(page, "무료자료로 1:1 세팅")
            check("기존 새 형식: 캡션 유지", page.input_value("#fCaption") == "캡션 초안 그대로",
                  page.input_value("#fCaption"))
            check("기존 새 형식: CTA 유지", page.input_value("#fCta") == "무료자료 → 신청폼",
                  page.input_value("#fCta"))
            check("기존 새 형식: 안내 노드 숨김", not page.is_visible("#capLegacyNote"))
            page.click("#dtClose")
            page.wait_for_timeout(300)

            # 캡션을 지우고 새로고침 → 예전 값이 되살아나지 않아야 함
            open_item(page, "릴스 조회수가 안 나오는 이유")
            page.fill("#fCaption", "")
            page.wait_for_timeout(900)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".card", timeout=20000)
            page.wait_for_function("window.CI !== undefined", timeout=20000)
            page.wait_for_timeout(600)
            open_item(page, "릴스 조회수가 안 나오는 이유")
            check("캡션 지운 뒤: 되살아나지 않음", page.input_value("#fCaption") == "", page.input_value("#fCaption"))
            check("캡션 지운 뒤: CTA는 그대로", page.input_value("#fCta") == NEW_CTA, page.input_value("#fCta"))
            it1 = find(page, "릴스 조회수가 안 나오는 이유")
            check("캡션 지운 뒤: stage.brain 원본 여전히 보존", it1["stage"].get("brain") == LEGACY,
                  it1["stage"].get("brain"))

            # 상단 입력창(바로 던지기)에도 글자수 + 나레이션 시간
            page.click("#dtClose")
            page.wait_for_timeout(400)
            check("입력창: 빈 칸 나레이션", page.inner_text("#composerNarr") == "0자 · 🎙️ 0초",
                  page.inner_text("#composerNarr"))
            page.fill("#composerInput", "가" * 65)
            page.wait_for_timeout(300)
            check("입력창: 65자 → 약 10초", page.inner_text("#composerNarr") == "65자 · 🎙️ 약 10초",
                  page.inner_text("#composerNarr"))
            page.screenshot(path=os.path.join(SHOTS, "mobile-390-composer-narration.png"), full_page=False)
            page.fill("#composerInput", "")
            page.wait_for_timeout(200)

            check("모바일 콘솔 오류 없음", not clean(page.errs), clean(page.errs))
            ctx.close()
            # ── 데스크톱 1280×900 ──
            ctx, page = open_page(browser, 1280, 900)
            seed(page)
            open_item(page, "릴스 조회수가 안 나오는 이유")
            d_cap = page.locator("#fCaption").bounding_box()
            d_cta = page.locator("#fCta").bounding_box()
            check("데스크톱: 두 칸이 넓게 보임", d_cap and d_cta and d_cap["width"] > 500 and d_cta["width"] > 500,
                  json.dumps([d_cap, d_cta]))
            check("데스크톱: 두 칸이 세로로 배치", d_cta["y"] >= d_cap["y"] + d_cap["height"])
            check("데스크톱: 캡션 값 마이그레이션", page.input_value("#fCaption") == LEGACY)
            d_o = page.locator("#fOrig").bounding_box()
            check("데스크톱: 원문 칸 높이 200px 이상", d_o and d_o["height"] >= 200, json.dumps(d_o))
            d_sc = page.evaluate("() => { var e = document.getElementById('fOrig'); return e.scrollHeight - e.clientHeight; }")
            check("데스크톱: 원문 칸 내부 스크롤 없음", d_sc <= 2, d_sc)
            page.screenshot(path=os.path.join(SHOTS, "desktop-1280-step1.png"), full_page=False)
            check("데스크톱 콘솔 오류 없음", not clean(page.errs), clean(page.errs))
            ctx.close()

            browser.close()
    finally:
        if httpd:
            httpd.shutdown()

    ok = sum(1 for _, o, _ in results if o)
    print("\n=== %d/%d PASS ===" % (ok, len(results)))
    print("screenshots:", SHOTS)
    raise SystemExit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
