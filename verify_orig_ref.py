"""콘텐츠 인박스 v14 — 상세 2·3·4단계 '💡 처음 던진 원문' 참고 박스 검증

로컬:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       CI_BASE=http://127.0.0.1:8791/ python3 projects/content-inbox/verify_orig_ref.py
라이브: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_orig_ref.py --live
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = (os.environ.get("CI_BASE") or "http://127.0.0.1:8791/").rstrip("/") + "/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v14-orig-ref"
LIVE = "--live" in sys.argv
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


LONG = ("요즘 릴스 조회수가 200에서 멈춘 사람들이 왜 멈추는지 이야기하고 싶다. "
        "첫 3초에 문제를 던지지 않고 인사부터 하면 스와이프된다는 걸 내 경험으로 보여주고, "
        "그 다음 저장으로 이어지는 문장 구조를 3가지로 정리해 줄 생각. "
        "마지막에는 다음 릴스에서 바로 써볼 수 있는 체크리스트를 무료자료로 준다.")


def seed(text):
    return {"v": 2, "updatedAt": 1700000000000, "deleted": {}, "goals": {},
            "ig": {"handle": "", "posts": [], "at": 0},
            "items": [{"id": "orig-1", "text": text, "url": "", "type": "정보신뢰형",
                       "due": "1주일 내", "channel": "인스타 콘텐츠", "star": False,
                       "stage": {"brain": "", "caption": "", "cta": "", "capFromBrain": False,
                                 "problem": "타겟은 야망은 큰데 방향을 몰라 멈춰 있다",
                                 "solution": "지난 10개 중 저장 많은 1개의 첫 문장을 3패턴으로 바꾼다",
                                 "draft": "", "plan": "", "hook": ""},
                       "kw": [], "kwAuto": [], "bench": [],
                       "createdAt": 1700000000000, "upd": 1700000000000}]}


def main():
    errs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--renderer-process-limit=2"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(900)
        page.click('.card[data-id="orig-1"]')
        page.wait_for_timeout(600)
        check("상세 모달 열림", page.is_visible("#detailModal.open"))

        # 1단계 원문 확인
        orig_val = page.input_value("#fOrig")
        check("1단계 원문이 시드와 같음", orig_val.strip() == LONG.strip(), orig_val[:40])

        # 2단계
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(350)
        check("2단계에 참고 박스 있음", page.is_visible("#origRef2"))
        gi2 = page.inner_text('section[data-panel="2"] .panel-intro')
        check("2단계 안내 = '왜 봐야 하지?' 이유 + 해결책 연결", "‘사람들이 이걸 왜 봐야 하지?’를 찾는 단계예요." in gi2
              and "시청할 이유" in gi2 and "해결책을 주면 될지도" in gi2, gi2[:100])
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(250)
        gi3 = page.inner_text('section[data-panel="3"] .panel-intro')
        check("3단계 안내 = 무엇을 얻는지 명확히", "‘사람들이 어떤 걸 얻을 수 있을지’를 명확히 하는 단계예요." in gi3
              and "핵심 이득·해답" in gi3, gi3[:80])
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(250)
        t2 = page.inner_text("#origRefText2")
        check("2단계 박스 = 처음 던진 원문", LONG.strip() in t2, t2[:60])
        check("2단계 박스가 패널 맨 위(안내 박스보다 위)", page.evaluate(
            "() => { var r=document.getElementById('origRef2').getBoundingClientRect();"
            "var i=document.querySelector('section[data-panel=\"2\"] .panel-intro').getBoundingClientRect();"
            "return r.top < i.top; }"))
        check("읽기 전용(입력칸 없음)", page.evaluate(
            "() => document.querySelectorAll('#origRef2 input, #origRef2 textarea').length") == 0)
        check("기본은 펼침(내용 보임)", page.evaluate(
            "() => { var b=document.getElementById('origRef2'); return !b.classList.contains('collapsed') && b.querySelector('.orig-ref-body').getBoundingClientRect().height > 10; }"))
        h = page.evaluate("() => { var e=document.getElementById('origRefText2'); return {c:e.clientHeight, s:e.scrollHeight}; }")
        check("긴 원문도 내부 스크롤 없이 전체 표시(v16)", h["s"] <= h["c"] + 1, h)
        page.screenshot(path=os.path.join(SHOTS, "step2_orig_ref_mobile.png"))

        # 3·4단계도 같은 원문
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(300)
        check("3단계 박스 = 원문", LONG.strip() in page.inner_text("#origRefText3"))
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(300)
        check("4단계 박스 = 원문", LONG.strip() in page.inner_text("#origRefText4"))
        page.screenshot(path=os.path.join(SHOTS, "step4_orig_ref_mobile.png"))

        # 접기/펼치기
        page.click('#origRef4 [data-orig-toggle]')
        page.wait_for_timeout(250)
        check("접기 → 본문 숨김", page.evaluate(
            "() => !document.querySelector('#origRef4 .orig-ref-body').getBoundingClientRect().height"))
        check("접기 → 버튼 '펼치기'", page.inner_text("#origRef4 [data-orig-toggle]").strip() == "펼치기")
        page.screenshot(path=os.path.join(SHOTS, "step4_orig_ref_collapsed_mobile.png"))
        page.click('#origRef4 [data-orig-toggle]')
        page.wait_for_timeout(250)
        check("펼치기 → 본문 다시 보임", page.evaluate(
            "() => document.querySelector('#origRef4 .orig-ref-body').getBoundingClientRect().height > 10"))

        # 1단계에서 고치면 2·3·4단계에 바로 반영
        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(250)
        added = " (v14 실시간 반영 확인)"
        page.fill("#fOrig", LONG + added)
        page.wait_for_timeout(500)
        for step, box in (("2", "#origRefText2"), ("3", "#origRefText3"), ("4", "#origRefText4")):
            page.click('#dtSteps button[data-step="%s"]' % step)
            page.wait_for_timeout(250)
            check("%s단계 박스에 수정 내용 즉시 반영" % step, added.strip() in page.inner_text(box))

        # 데이터 보존 — 원문 수정만 저장되고 다른 단계 값·개수는 그대로
        st = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1'))")
        it = (st.get("items") or [{}])[0]
        check("항목 1개 그대로", len(st.get("items") or []) == 1, len(st.get("items") or []))
        check("원문 수정이 저장됨", added.strip() in (it.get("text") or ""))
        check("2단계 문제·3단계 해결책 보존",
              "방향을 몰라" in (it.get("stage") or {}).get("problem", "")
              and "3패턴" in (it.get("stage") or {}).get("solution", ""))

        # 빈 원문 → 안내 문구
        page.click("#dtClose")
        page.wait_for_timeout(300)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(""))
        page.reload(wait_until="load")
        page.wait_for_timeout(800)
        page.click('.card[data-id="orig-1"]')
        page.wait_for_timeout(500)
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(300)
        box_empty = page.evaluate("() => document.getElementById('origRef2').classList.contains('empty')")
        txt_empty = page.inner_text("#origRefText2")
        check("원문 비면 안내 문구", box_empty and "처음 던진 원문" in txt_empty, txt_empty)
        check("원문 비면 접기 버튼 숨김", page.evaluate(
            "() => document.querySelector('#origRef2 [data-orig-toggle]').hidden"))
        page.screenshot(path=os.path.join(SHOTS, "step2_orig_ref_empty_mobile.png"))
        ctx.close()

        # 데스크톱 배치
        ctx = browser.new_context(viewport={"width": 1280, "height": 860}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(900)
        page.click('.card[data-id="orig-1"]')
        page.wait_for_timeout(500)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(350)
        check("데스크톱 3단계 박스", LONG.strip() in page.inner_text("#origRefText3"))
        page.screenshot(path=os.path.join(SHOTS, "step3_orig_ref_desktop.png"))
        ctx.close()

        # 라이브 — 박스 존재·에러 0
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        lerrs = []
        page.on("console", lambda m: lerrs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed(LONG))
        page.reload(wait_until="load")
        page.wait_for_timeout(1200)
        page.click('.card[data-id="orig-1"]')
        page.wait_for_timeout(600)
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(350)
        check("라이브 2단계 박스에 원문", LONG.strip() in page.inner_text("#origRefText2"))
        page.screenshot(path=os.path.join(SHOTS, "live_step2_orig_ref_mobile.png"))
        check("라이브 콘솔 에러 0", len(lerrs) == 0, lerrs[:3])
        ctx.close()

        browser.close()

    check("로컬 콘솔·페이지 에러 0", len(errs) == 0, errs[:3])
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
