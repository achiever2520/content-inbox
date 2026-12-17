"""콘텐츠 인박스 v16 — 원문 전체 노출(4줄 제한·내부 스크롤 제거) + 2·3단계 🎙️ 제거 검증

로컬:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       CI_BASE=http://127.0.0.1:8791/ python3 projects/content-inbox/verify_v16.py
라이브: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_v16.py --live
"""
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = (os.environ.get("CI_BASE") or "http://127.0.0.1:8791/").rstrip("/") + "/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v16"
LIVE = "--live" in sys.argv
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


LONG = ("요즘 릴스 조회수가 200에서 멈춘 사람들이 왜 멈추는지 이야기하고 싶다. "
        "첫 3초에 문제를 던지지 않고 인사부터 하면 스와이프된다는 걸 내 경험으로 보여주고, "
        "그 다음 저장으로 이어지는 문장 구조를 3가지로 정리해 줄 생각. "
        "마지막에는 다음 릴스에서 바로 써볼 수 있는 체크리스트를 무료자료로 준다. "
        "추가로 조회수 200에서 1만까지 간 계정 3개의 첫 문장 패턴을 비교해 보여주고, "
        "저장이 붙는 마지막 문장은 어떻게 쓰는지도 예시로 남긴다.")
PROBLEM = "야망은 큰데 방향이 없어서 매일 릴스를 올리다 지치는 사람들이 여기서 멈춘다"
SOLUTION = "지난 10개 중 저장이 가장 많았던 1개를 찾아 첫 문장만 3가지 패턴으로 바꿔 쓴다"
DRAFT = "초안은 무의식 이야기로 시작하는데 게으름에서 막히는 지점을 먼저 짚는 게 좋겠음"


def seed(text):
    return {"v": 2, "updatedAt": 1700000000000, "deleted": {}, "goals": {},
            "ig": {"handle": "", "posts": [], "at": 0},
            "items": [{"id": "v16-1", "text": text, "url": "", "type": "정보신뢰형",
                       "due": "1주일 내", "channel": "인스타 콘텐츠", "star": False,
                       "stage": {"brain": "", "caption": "", "cta": "", "capFromBrain": False,
                                 "problem": PROBLEM, "solution": SOLUTION,
                                 "draft": DRAFT, "plan": "훅: 조회수 200에서 멈춘 이유 3가지\n본문: 내 경험 1개 + 패턴 3개\nCTA: 체크리스트 무료자료",
                                 "hook": "조회수 200에서 멈춘 릴스, 첫 3초만 바꿔도 달라집니다"},
                       "kw": [], "kwAuto": [], "bench": [],
                       "createdAt": 1700000000000, "upd": 1700000000000}]}


def orig_metrics(page, pid):
    return page.evaluate(
        "(pid) => { var e=document.getElementById(pid); var cs=getComputedStyle(e);"
        "var b=e.closest('.orig-ref-body');"
        "return {client:e.clientHeight, scroll:e.scrollHeight, maxH:cs.maxHeight,"
        "oy:cs.overflowY, bodyH:b.getBoundingClientRect().height,"
        "lineH:parseFloat(cs.lineHeight)}; }", pid)


def main():
    errs = []

    # ── 정적 파일 버전 확인 (라이브일 때) ──
    if LIVE:
        nonce = str(int(os.urandom(4).hex(), 16))
        with urllib.request.urlopen(BASE + "index.html?t=" + nonce, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
        check("라이브 index.html: styles.css?v=16", "styles.css?v=16" in html, "")
        check("라이브 index.html: app.js?v=16", "app.js?v=16" in html, "")
        with urllib.request.urlopen(BASE + "sw.js?t=" + nonce, timeout=30) as r:
            sw = r.read().decode("utf-8", "replace")
        check("라이브 sw.js: CACHE content-inbox-v16", 'const CACHE = "content-inbox-v16"' in sw, "")
        with urllib.request.urlopen(BASE + "styles.css?t=" + nonce, timeout=30) as r:
            css = r.read().decode("utf-8", "replace")
        check("라이브 styles.css: orig-ref 4줄 제한 없음",
              "max-height:calc(1.55em * 4)" not in css and "max-height:none" in css, "")
        with urllib.request.urlopen(BASE + "app.js?t=" + nonce, timeout=30) as r:
            js = r.read().decode("utf-8", "replace")
        check("라이브 app.js: CI.version v16", 'version: "content-inbox-v16"' in js, "")
        check("라이브 app.js: cProblem·cSolution·cDraft 글자수만",
              "cProblem: 1" in js and "cSolution: 1" in js and "cDraft: 1" in js, "")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--renderer-process-limit=2"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(900)
        page.click('.card[data-id="v16-1"]')
        page.wait_for_timeout(600)
        check("상세 모달 열림", page.is_visible("#detailModal.open"))

        # ── 1) 원문 박스: 스크롤 없이 전체 노출 (2·3·4단계) ──
        for step, pid in (("2", "origRefText2"), ("3", "origRefText3"), ("4", "origRefText4")):
            page.click('#dtSteps button[data-step="%s"]' % step)
            page.wait_for_timeout(350)
            m = orig_metrics(page, pid)
            check("%s단계 원문 박스에 원문 전체" % step, LONG.strip() in page.inner_text("#" + pid))
            check("%s단계 원문 잘림 없음(클리핑 0)" % step, m["scroll"] <= m["client"] + 1, m)
            check("%s단계 원문 내부 스크롤 없음" % step, m["oy"] in ("visible", "clip"), m["oy"])
            check("%s단계 max-height 제한 없음" % step, m["maxH"] in ("none", ""), m["maxH"])
            check("%s단계 4줄 초과 표시(박스 높이 > 4줄)" % step,
                  m["bodyH"] > m["lineH"] * 4 + 11, m)
            page.screenshot(path=os.path.join(SHOTS, "step%s_orig_full_mobile.png" % step))

        check("데스크톱/모바일 공통 — 모달 안 원문 가로 넘침 0", page.evaluate(
            "() => document.getElementById('origRefText4').scrollWidth "
            "<= document.getElementById('origRefText4').clientWidth + 1"))

        # ── 2) 2·3단계 🎙️ 없음 / 1·4·5단계는 유지 ──
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(350)
        p2 = page.inner_text('section[data-panel="2"]')
        cp = page.inner_text("#cProblem")
        check("2단계 🎙️ 없음(패널 전체)", "🎙️" not in p2, p2[:80])
        check("2단계 문제 카운터 = 'N자'만", cp.endswith("자") and "🎙️" not in cp, cp)
        check("2단계 문제 카운터 글자수 맞음", cp.strip() == "%d자" % len(PROBLEM), cp)

        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(350)
        p3 = page.inner_text('section[data-panel="3"]')
        csol = page.inner_text("#cSolution")
        cdr = page.inner_text("#cDraft")
        check("3단계 🎙️ 없음(패널 전체)", "🎙️" not in p3, p3[:80])
        check("3단계 해결책 카운터 = 'N자'만", csol.endswith("자") and "🎙️" not in csol, csol)
        check("3단계 수정방향 카운터 = 'N자'만", cdr.endswith("자") and "🎙️" not in cdr, cdr)
        page.screenshot(path=os.path.join(SHOTS, "step3_no_mic_mobile.png"))

        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(300)
        cOrig = page.inner_text("#cOrig")
        check("1단계 원문 카운터는 🎙️ 유지", "🎙️" in cOrig, cOrig)
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(400)
        cHook = page.inner_text("#cHook")
        check("4단계 초반 3초 카운터는 🎙️ 유지", "🎙️" in cHook, cHook)
        page.click('#dtSteps button[data-step="5"]')
        page.wait_for_timeout(400)
        cPlan = page.inner_text("#cPlan")
        check("5단계 최종 기획본 카운터는 🎙️ 유지", "🎙️" in cPlan, cPlan)
        page.screenshot(path=os.path.join(SHOTS, "step5_mic_kept_mobile.png"))

        # ── 3) 접기/펼치기 토글 유지 ──
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(300)
        page.click('#origRef2 [data-orig-toggle]')
        page.wait_for_timeout(250)
        check("접기 → 본문 숨김", page.evaluate(
            "() => !document.querySelector('#origRef2 .orig-ref-body').getBoundingClientRect().height"))
        check("접기 → 버튼 '펼치기'", page.inner_text("#origRef2 [data-orig-toggle]").strip() == "펼치기")
        page.screenshot(path=os.path.join(SHOTS, "step2_collapsed_mobile.png"))
        page.click('#origRef2 [data-orig-toggle]')
        page.wait_for_timeout(250)
        check("펼치기 → 본문 다시 전체 표시", page.evaluate(
            "() => { var e=document.getElementById('origRefText2');"
            "return e.closest('.orig-ref-body').getBoundingClientRect().height > 90"
            " && e.scrollHeight <= e.clientHeight + 1; }"))

        # ── 4) 1단계 수정 → 2·3·4단계 즉시 반영 ──
        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(250)
        added = " (v16 원문 전체 노출 확인)"
        page.fill("#fOrig", LONG + added)
        page.wait_for_timeout(600)
        for step, box in (("2", "#origRefText2"), ("3", "#origRefText3"), ("4", "#origRefText4")):
            page.click('#dtSteps button[data-step="%s"]' % step)
            page.wait_for_timeout(300)
            check("%s단계에 수정 내용 즉시 반영" % step, added.strip() in page.inner_text(box))

        # ── 5) 데이터 보존 ──
        st = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1'))")
        it = (st.get("items") or [{}])[0]
        stage = it.get("stage") or {}
        check("항목 1개 그대로", len(st.get("items") or []) == 1, len(st.get("items") or []))
        check("원문 수정 저장됨", added.strip() in (it.get("text") or ""))
        check("2단계 문제 값 보존", stage.get("problem") == PROBLEM, stage.get("problem", "")[:30])
        check("3단계 해결책 값 보존", stage.get("solution") == SOLUTION)
        check("3단계 수정방향 값 보존", stage.get("draft") == DRAFT)
        check("5단계 기획본·4단계 훅 보존", "체크리스트" in stage.get("plan", "")
              and "첫 3초" in stage.get("hook", ""))
        ctx.close()

        # ── 6) 데스크톱 ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(900)
        page.click('.card[data-id="v16-1"]')
        page.wait_for_timeout(500)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(400)
        dm = orig_metrics(page, "origRefText3")
        check("데스크톱 3단계 원문 잘림 없음", dm["scroll"] <= dm["client"] + 1, dm)
        check("데스크톱 3단계 🎙️ 없음",
              "🎙️" not in page.inner_text('section[data-panel="3"]'))
        page.screenshot(path=os.path.join(SHOTS, "step3_no_mic_desktop.png"))
        ctx.close()

        # ── 7) 라이브 페이지 동작 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        lerrs = []
        page.on("console", lambda m: lerrs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(1300)
        page.click('.card[data-id="v16-1"]')
        page.wait_for_timeout(700)
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(450)
        lm = orig_metrics(page, "origRefText2")
        check("라이브 2단계 원문 전체 노출(스크롤 0)", lm["scroll"] <= lm["client"] + 1, lm)
        check("라이브 2단계 🎙️ 없음", "🎙️" not in page.inner_text('section[data-panel="2"]'))
        page.screenshot(path=os.path.join(SHOTS, "live_step2_orig_full_mobile.png"))
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(450)
        check("라이브 3단계 🎙️ 없음", "🎙️" not in page.inner_text('section[data-panel="3"]'))
        check("라이브 3단계 원문 전체 노출", orig_metrics(page, "origRefText3")["scroll"]
              <= orig_metrics(page, "origRefText3")["client"] + 1)
        page.screenshot(path=os.path.join(SHOTS, "live_step3_no_mic_mobile.png"))
        check("라이브 콘솔·페이지 에러 0", len(lerrs) == 0, lerrs[:3])
        ctx.close()

        browser.close()

    check("로컬 콘솔·페이지 에러 0", len(errs) == 0, errs[:3])
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
