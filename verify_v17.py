"""콘텐츠 인박스 v17 검증
  ① 원문 박스 전체 노출(4줄 제한·내부 스크롤 없음)  ② 2·3단계 🎙️ 제거
  ③ 3단계 해결책+전달방식 그룹 / 초안 카드(앰버) 분리  ④ 3단계 초안 자동 채움 + ↺ 원문 다시 불러오기
  ⑤ 5단계 완료 → 폭죽(Canvas) + 축하·촬영 독려 카드  ⑥ 캡션 첫 문장 가이드  ⑦ 데이터 보존

로컬:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       CI_BASE=http://127.0.0.1:8791/ python3 projects/content-inbox/verify_v17.py
라이브: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_v17.py --live
"""
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = (os.environ.get("CI_BASE") or "http://127.0.0.1:8791/").rstrip("/") + "/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v21"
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
PLAN = ("[훅] 조회수 200에서 멈춘 릴스, 첫 3초만 바꿔도 달라집니다\n"
        "[본문] ① 문제 ② 내가 해본 삽질 ③ 바꾼 것 1가지 ④ 결과 숫자 ⑤ 그대로 따라 할 3단계\n"
        "[CTA] 같은 방법으로 3개만 써보고 싶으면 댓글에 '첫문장'")


def seed(text, draft="", done=False, draft_seeded=False, caption=""):
    it = {"id": "v17-1", "text": text, "url": "", "type": "정보신뢰형",
          "due": "1주일 내", "channel": "인스타 콘텐츠", "star": False,
          "stage": {"brain": "", "caption": caption, "cta": "", "capFromBrain": False,
                    "problem": PROBLEM, "solution": SOLUTION,
                    "draft": draft, "plan": PLAN,
                    "hook": "조회수 200에서 멈춘 릴스, 첫 3초만 바꿔도 달라집니다"},
          "kw": [], "kwAuto": [], "bench": [],
          "createdAt": 1700000000000, "upd": 1700000000000}
    if done:
        it["done"] = True
        it["doneAt"] = 1700000000000
        it["uploadDate"] = "2026-12-10"
        it["uploadedAt"] = "2026-12-10"
    if draft_seeded:
        it["draftSeeded"] = True
    return {"v": 2, "updatedAt": 1700000000000, "deleted": {}, "goals": {},
            "ig": {"handle": "", "posts": [], "at": 0}, "items": [it]}


def load(page, snap):
    page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", snap)
    page.reload(wait_until="load")
    page.wait_for_timeout(900)


def state(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1'))")


def item0(page):
    st = state(page)
    return (st.get("items") or [{}])[0]


def confetti_pixels(page):
    return page.evaluate(
        "() => { var cv=document.getElementById('partyCanvas'); if(!cv) return -1;"
        "var ctx=cv.getContext('2d'); if(!ctx) return -2;"
        "var d=ctx.getImageData(0,0,cv.width,cv.height).data, n=0;"
        "for (var i=3;i<d.length;i+=4*7){ if (d[i]>0) n++; } return n; }")


def main():
    errs = []

    if LIVE:
        nonce = "%08x" % int.from_bytes(os.urandom(4), "big")
        with urllib.request.urlopen(BASE + "index.html?t=" + nonce, timeout=30) as r:
            html = r.read().decode("utf-8", "replace")
        check("라이브 index.html: styles.css?v=21", "styles.css?v=21" in html, "")
        check("라이브 index.html: app.js?v=21", "app.js?v=21" in html, "")
        check("라이브 index.html: 캡션 첫 문장 가이드", "캡션은 첫 문장이 생명!" in html, "")
        check("라이브 index.html: 축하 카드 문구", "기획 1개 완성" in html and "촬영하고 올려보자" in html, "")
        with urllib.request.urlopen(BASE + "sw.js?t=" + nonce, timeout=30) as r:
            sw = r.read().decode("utf-8", "replace")
        check("라이브 sw.js: CACHE content-inbox-v21", 'const CACHE = "content-inbox-v21"' in sw, "")
        with urllib.request.urlopen(BASE + "styles.css?t=" + nonce, timeout=30) as r:
            css = r.read().decode("utf-8", "replace")
        check("라이브 styles.css: orig-ref 4줄 제한 없음",
              "max-height:calc(1.55em * 4)" not in css and "max-height:none" in css, "")
        check("라이브 styles.css: 초안 카드 앰버 틴트(#FFFBEB)", "#FFFBEB" in css and ".draft-card" in css, "")
        with urllib.request.urlopen(BASE + "app.js?t=" + nonce, timeout=30) as r:
            js = r.read().decode("utf-8", "replace")
        check("라이브 app.js: CI.version v21", 'version: "content-inbox-v21"' in js, "")
        check("라이브 app.js: 2·3단계 카운터 글자수만",
              "cProblem: 1" in js and "cSolution: 1" in js and "cDraft: 1" in js, "")
        check("라이브 app.js: 폭죽·축하·초안 자동 채움",
              "startConfetti" in js and "openParty" in js and "seedDraftFromOrig" in js, "")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--renderer-process-limit=2"])

        # ═══ 모바일 390×844 ═══
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(400)
        load(page, seed(LONG))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(600)
        check("상세 모달 열림", page.is_visible("#detailModal.open"))

        # ── ① 원문 전체 노출 ──
        for step, pid in (("2", "origRefText2"), ("3", "origRefText3"), ("4", "origRefText4")):
            page.click('#dtSteps button[data-step="%s"]' % step)
            page.wait_for_timeout(350)
            m = page.evaluate(
                "(pid) => { var e=document.getElementById(pid), cs=getComputedStyle(e);"
                "return {c:e.clientHeight, s:e.scrollHeight, maxH:cs.maxHeight, oy:cs.overflowY,"
                "b:e.closest('.orig-ref-body').getBoundingClientRect().height, lh:parseFloat(cs.lineHeight)}; }",
                pid)
            check("%s단계 원문 전체 표시(클리핑 0)" % step, m["s"] <= m["c"] + 1, m)
            check("%s단계 원문 내부 스크롤 없음" % step, m["oy"] in ("visible", "clip"), m["oy"])
            check("%s단계 4줄 초과 표시" % step, m["b"] > m["lh"] * 4 + 11, m)
        page.screenshot(path=os.path.join(SHOTS, "step2_orig_full_mobile.png"))

        # ── ② 2·3단계 🎙️ 없음 ──
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(320)
        check("2단계 🎙️ 없음", "🎙️" not in page.inner_text('section[data-panel="2"]'))
        i2 = page.inner_text("#introStep2")
        check("2단계 안내 = 🎯 + '왜 봐야 하지?' + 해결책까지 연결",
              "🎯 ‘사람들이 이걸 왜 봐야 하지?’를 찾는 단계예요." in i2
              and "시청할 이유를 잡고" in i2 and "해결책을 주면 될지도" in i2, i2[:120])
        ph_problem = page.get_attribute("#fProblem", "placeholder")
        check("문제 placeholder = 다이어트 한 줄",
              "야식을 시켜 먹고" in ph_problem and "자책하는 직장인" in ph_problem, ph_problem)
        check("2단계 문제 카운터 글자수만", page.inner_text("#cProblem").strip() == "%d자" % len(PROBLEM),
              page.inner_text("#cProblem"))

        # ── ③ 3단계 구분 (해결책+전달방식 / 초안 카드) ──
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(400)
        check("3단계 🎙️ 없음", "🎙️" not in page.inner_text('section[data-panel="3"]'))
        check("3단계 해결책 카운터 글자수만", page.inner_text("#cSolution").strip() == "%d자" % len(SOLUTION))
        g = page.evaluate(
            "() => { var group=document.getElementById('solGroup');"
            "var card=document.getElementById('draftCard');"
            "if(!group||!card) return null;"
            "var rs=group.getBoundingClientRect(), rc=card.getBoundingClientRect();"
            "var cs=getComputedStyle(card);"
            "return {gap: Math.round(rc.top-rs.bottom), bg: cs.backgroundColor, bd: cs.borderTopColor,"
            " inGroup: !!group.querySelector('#fSolution') && !!group.querySelector('#dlvSeg'),"
            " inCard: !!card.querySelector('#fDraftNote') && !!card.querySelector('#cDraft'),"
            " mb: getComputedStyle(group).marginBottom, mt: cs.marginTop}; }")
        check("해결책·전달방식이 한 카드 안", g and g["inGroup"], g)
        check("초안 칸이 별도 카드 안", g and g["inCard"], g)
        check("해결책 카드 ↔ 초안 카드 간격 ≥18px", g and g["gap"] >= 18, g and g["gap"])
        check("초안 카드 앰버 배경(#FFFBEB)", g and g["bg"] == "rgb(255, 251, 235)", g and g["bg"])
        check("초안 카드 앰버 테두리(#FDE68A)", g and g["bd"] == "rgb(253, 230, 138)", g and g["bd"])
        ph_sol = page.get_attribute("#fSolution", "placeholder")
        check("해결책 placeholder = 다이어트 한 줄",
              "100kcal 이하 야식 3가지" in ph_sol and "편의점" in ph_sol, ph_sol)
        ph_draft = page.get_attribute("#fDraftNote", "placeholder")
        check("초안 placeholder = 다이어트 한 줄",
              "야식 끊기 실패하는 이유" in ph_draft, ph_draft)
        page.screenshot(path=os.path.join(SHOTS, "step3_group_vs_draft_mobile.png"))

        # ── ④ 초안 자동 채움 + ↺ 원문 다시 불러오기 ──
        check("3단계 초안 칸 = 1단계 원문(자동)", page.input_value("#fDraftNote").strip() == LONG.strip(),
              page.input_value("#fDraftNote")[:40])
        check("자동 채움 안내 표시", page.is_visible("#draftSeedNote"))
        it = item0(page)
        page.wait_for_timeout(600)
        it = item0(page)
        check("자동 채움이 저장됨(stage.draft)", (it.get("stage") or {}).get("draft", "").strip() == LONG.strip(),
              (it.get("stage") or {}).get("draft", "")[:40])
        check("draftSeeded 플래그 저장", it.get("draftSeeded") is True, it.get("draftSeeded"))
        check("원문·문제·해결책·기획본 보존", (it.get("text") or "").strip() == LONG.strip()
              and (it.get("stage") or {}).get("solution") == SOLUTION
              and (it.get("stage") or {}).get("plan") == PLAN)
        page.screenshot(path=os.path.join(SHOTS, "step3_draft_seeded_mobile.png"))

        # 사용자가 고친 뒤 ↺ 원문 다시 불러오기
        page.fill("#fDraftNote", "내가 고친 초안 메모")
        page.wait_for_timeout(500)
        check("초안 직접 수정 저장", (item0(page).get("stage") or {}).get("draft") == "내가 고친 초안 메모",
              (item0(page).get("stage") or {}).get("draft"))
        check("초안을 고치면 안내 숨김", page.is_hidden("#draftSeedNote"))
        page.click("#draftReloadBtn")
        page.wait_for_timeout(500)
        check("↺ 원문 다시 불러오기", page.input_value("#fDraftNote").strip() == LONG.strip(),
              page.input_value("#fDraftNote")[:30])
        check("↺ 결과가 저장됨", (item0(page).get("stage") or {}).get("draft", "").strip() == LONG.strip())

        # 기존 draft가 있으면 덮어쓰지 않음
        page.click("#dtClose")
        page.wait_for_timeout(300)
        load(page, seed(LONG, draft="이미 적어 둔 초안", draft_seeded=True))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(550)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(400)
        check("기존 초안은 덮어쓰지 않음", page.input_value("#fDraftNote") == "이미 적어 둔 초안",
              page.input_value("#fDraftNote"))

        # 사용자가 지운 뒤 다시 채우지 않음(draftSeeded)
        page.fill("#fDraftNote", "")
        page.wait_for_timeout(400)
        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(250)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(350)
        check("지운 초안은 다시 채우지 않음", page.input_value("#fDraftNote") == "", page.input_value("#fDraftNote"))
        page.click("#dtClose")
        page.wait_for_timeout(300)

        # ── ⑩ 3단계 '💬 캡션 디벨롭' — 1단계 캡션과 같은 값·양방향 ──
        CAP = "퇴근 후 야식 참기 힘든 이유 3가지 — 저장해 두세요"
        load(page, seed(LONG, caption=CAP))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(600)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(450)
        check("3단계 캡션 카드 있음", page.is_visible("#captionCard"))
        check("캡션 카드가 초안 카드 아래", page.evaluate(
            "() => document.getElementById('captionCard').getBoundingClientRect().top"
            " >= document.getElementById('draftCard').getBoundingClientRect().bottom - 1"))
        check("3단계 캡션 = 1단계 캡션 그대로", page.input_value("#fCaption3") == CAP,
              page.input_value("#fCaption3"))
        tip3 = page.inner_text("#capTip3")
        check("캡션 카드 안내 문구", "‘더보기’를 누르고 싶게" in tip3 and "1단계에 적어 둔 캡션을 여기서" in tip3, tip3)
        ph_cap = page.get_attribute("#fCaption3", "placeholder")
        check("캡션 placeholder = 다이어트 예시",
              "100kcal 야식 3가지" in ph_cap and "오늘 밤부터 바로 써먹어 보세요" in ph_cap, ph_cap)
        cnt3 = page.inner_text("#cCaption3")
        check("캡션 카운터는 글자수만", cnt3.endswith("자") and "🎙️" not in cnt3, cnt3)
        page.screenshot(path=os.path.join(SHOTS, "step3_caption_card_mobile.png"))

        NEWCAP = CAP + " (3단계에서 다듬음)"
        page.fill("#fCaption3", NEWCAP)
        page.wait_for_timeout(750)
        check("3단계에서 고친 캡션 저장", (item0(page).get("stage") or {}).get("caption") == NEWCAP,
              (item0(page).get("stage") or {}).get("caption"))
        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(400)
        check("1단계 캡션에 즉시 반영", page.input_value("#fCaption") == NEWCAP, page.input_value("#fCaption"))
        NEWCAP1 = CAP + " (1단계에서 다듬음)"
        page.fill("#fCaption", NEWCAP1)
        page.wait_for_timeout(750)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(450)
        check("3단계 캡션에 즉시 반영", page.input_value("#fCaption3") == NEWCAP1, page.input_value("#fCaption3"))
        check("최종 캡션 값 저장", (item0(page).get("stage") or {}).get("caption") == NEWCAP1)
        check("원문·해결책은 그대로", (item0(page).get("text") or "").strip() == LONG.strip()
              and (item0(page).get("stage") or {}).get("solution") == SOLUTION)
        page.click("#dtClose")
        page.wait_for_timeout(300)

        # ── ⑥ 캡션 첫 문장 가이드 ──
        load(page, seed(LONG))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(550)
        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(350)
        tip = page.inner_text("#capTip")
        check("1단계 캡션 가이드 문구", "캡션은 첫 문장이 생명!" in tip and "더보기" in tip, tip)
        check("캡션 가이드 위치(라벨과 입력칸 사이)", page.evaluate(
            "() => { var t=document.getElementById('capTip').getBoundingClientRect();"
            "var l=document.querySelector('#fCaption').getBoundingClientRect();"
            "return t.bottom <= l.top + 2; }"))
        page.screenshot(path=os.path.join(SHOTS, "step1_caption_tip_mobile.png"))

        # ── ⑧ 4단계 = '초반 3초 점검' + 오렌지 강조 + 동기부여 안내 ──
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(400)
        tab = page.inner_text('#dtSteps button[data-step="4"]')
        check("4번 탭 이름 = '초반 3초 점검'", "초반 3초 점검" in tab and "벤치마크" not in tab, tab)
        check("단계 표시(#dtStepInfo)도 '초반 3초 점검'", "초반 3초 점검" in page.inner_text("#dtStepInfo"),
              page.inner_text("#dtStepInfo"))
        act = page.evaluate(
            "() => { var c=getComputedStyle(document.querySelector('#dtSteps button[data-step=\"4\"]'));"
            "return {img:c.backgroundImage, col:c.color, bd:c.borderTopColor}; }")
        check("4번 탭 활성 = 오렌지 그라데이션", "gradient" in act["img"] and "234, 88, 12" in act["img"], act)
        check("4번 탭 활성 글자 흰색", act["col"] == "rgb(255, 255, 255)", act["col"])
        check("4번 탭 활성 테두리 #EA580C", act["bd"] == "rgb(234, 88, 12)", act["bd"])
        page.screenshot(path=os.path.join(SHOTS, "step4_tab_active_mobile.png"))

        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(350)
        idle = page.evaluate(
            "() => { var t4=document.querySelector('#dtSteps button[data-step=\"4\"]');"
            "var t3=document.querySelector('#dtSteps button[data-step=\"3\"]');"
            "var c4=getComputedStyle(t4), c3=getComputedStyle(t3), n4=getComputedStyle(t4.querySelector('.n'));"
            "return {bg4:c4.backgroundColor, col4:c4.color, bd4:c4.borderTopColor, bw4:c4.borderTopWidth,"
            "bg3:c3.backgroundColor, col3:c3.color, n4:c4.borderRadius, nb:c4.borderTopLeftRadius, nbg:n4.backgroundColor}; }")
        check("4번 탭 기본 배경 #FFF3ED(은은한 오렌지)", idle["bg4"] == "rgb(255, 243, 237)", idle["bg4"])
        check("4번 탭 기본 글자 #EA580C", idle["col4"] == "rgb(234, 88, 12)", idle["col4"])
        check("4번 탭 기본 테두리 #FFD5BE", idle["bd4"] == "rgb(255, 213, 190)" and idle["bw4"] != "0px", idle)
        check("4번 탭이 1·2·3·5번과 색이 다름", idle["bg4"] != idle["bg3"] and idle["col4"] != idle["col3"], idle)
        page.screenshot(path=os.path.join(SHOTS, "step2_tab4_idle_mobile.png"))

        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(400)
        intro = page.inner_text("#introStep4")
        check("4단계 안내 = '이제 다 왔어요! … 벤치마킹해 봅시다! 🔥'",
              "이제 다 왔어요! 우리 딱 초반 3초만 벤치마킹해 봅시다! 🔥" in intro, intro[:100])
        check("4단계 안내 = '조회수를 결정짓는 가장 중요한 구간'",
              "조회수를 결정짓는 가장 중요한 구간이에요" in intro and "첫 3초만 딱 뜯어보고 내 훅에 입혀" in intro,
              intro[:120])
        pib = page.evaluate(
            "() => { var c=getComputedStyle(document.getElementById('introStep4'));"
            "return {img:c.backgroundImage, bd:c.borderTopColor}; }")
        check("4단계 안내 박스 오렌지 틴트", "gradient" in pib["img"] and pib["bd"] == "rgb(255, 213, 190)", pib)
        page.screenshot(path=os.path.join(SHOTS, "step4_intro_mobile.png"))

        # ── ⑨ 1~4단계 안내 제목 이모지(스텝 탭은 깔끔히) ──
        for st, e, at_start in (("1", "🧠", True), ("2", "🎯", True), ("3", "💡", True), ("4", "🔥", False)):
            page.click('#dtSteps button[data-step="%s"]' % st)
            page.wait_for_timeout(320)
            b = page.inner_text('section[data-panel="%s"] .panel-intro b' % st)
            ok = b.strip().startswith(e) if at_start else (e in b)
            check("%s단계 안내 제목에 %s" % (st, e), ok, b[:60])
        tabs = page.evaluate(
            "() => Array.from(document.querySelectorAll('#dtSteps button')).map(b=>b.textContent.trim())")
        check("스텝 탭은 숫자+글자만(이모지 없음)",
              all(not any(c in t for c in "🧠🎯💡🔥") for t in tabs), tabs)
        check("3단계 안내 제목 = 💡 + 얻을 수 있을지",
              "💡 ‘사람들이 어떤 걸 얻을 수 있을지’를 명확히 하는 단계예요."
              in page.evaluate("() => document.querySelector('section[data-panel=\"3\"] .panel-intro b').textContent"))
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(320)
        ph_hook = page.get_attribute("#fHook", "placeholder")
        check("초반 3초 placeholder = 다이어트 한 줄",
              "편의점 딱 3가지만 외우세요" in ph_hook, ph_hook)
        ph_plan = page.get_attribute("#fPlan", "placeholder")
        check("최종 기획본 placeholder = 다이어트 스토리",
              "100kcal 야식 3선" in ph_plan and "오늘 밤부터 써먹어 보세요" in ph_plan, ph_plan[:80])

        # ── ⑪ 4단계 키워드 카드(1단계와 동일)·더 뽑기 / 심리 판정 ──
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(500)
        check("4단계 키워드 카드 = 1단계와 같은 refkw", page.evaluate(
            "() => { var a=document.getElementById('refKw4Card'), b=document.getElementById('refKw');"
            "return !!a && !!b && a.className.indexOf('refkw')===0 && b.className.indexOf('refkw')===0"
            " && !!a.querySelector('.refkw-head') && !!a.querySelector('.refkw-chips'); }"))
        check("4단계 키워드 카드 제목", "🎬 이런 키워드로 유튜브에 검색해 보세요!" in page.inner_text("#refKw4Card"))
        chips = page.eval_on_selector_all("#refKw4Chips .refkw-chip", "els => els.map(e=>e.textContent.trim())")
        check("4단계 키워드 칩이 보임", len(chips) >= 5, chips)
        check("키워드 칩에 유튜브로 가는 링크 아이콘", page.evaluate(
            "() => !!document.querySelector('#refKw4Chips .refkw-chip svg')"))
        check("옛 유튜브 버튼 3종 삭제", page.evaluate(
            "() => !document.getElementById('ytSearchBtn') && !document.getElementById('ytShortsBtn')"
            " && !document.getElementById('ytApiBtn') && !document.getElementById('ytResults')"))
        check("'키워드 더 뽑기' 버튼", page.is_visible("#kwMoreBtn"))
        n_before = len(chips)
        page.click("#kwMoreBtn")
        page.wait_for_timeout(600)
        chips2 = page.eval_on_selector_all("#refKw4Chips .refkw-chip", "els => els.map(e=>e.textContent.trim())")
        check("더 뽑기 → 8~12개로 늘어남", n_before < len(chips2) and len(chips2) >= 8, [n_before, len(chips2)])
        check("더 뽑은 키워드도 저장됨", len(item0(page).get("kwAuto") or []) >= 8, len(item0(page).get("kwAuto") or []))
        page.screenshot(path=os.path.join(SHOTS, "step4_keywords_mobile.png"))

        check("4단계 벤치마크 이름", "🎯 초반 3초 참고하기로 한 콘텐츠 URL" in page.inner_text('section[data-panel="4"]'),
              page.inner_text('section[data-panel="4"] .section-title')[:60])
        check("참고 콘텐츠 URL 안내·placeholder",
              "초반 3초를 참고하기로 정한 영상 URL을 여기 넣어 주세요" in page.inner_text('section[data-panel="4"]')
              and page.get_attribute("#benchUrl", "placeholder") == "초반 3초를 참고하기로 정한 영상 URL을 여기 넣어 주세요")

        check("후킹 강도 점수·!목록 삭제", page.evaluate(
            "() => !document.getElementById('hookScore') && !document.getElementById('hookMeter')"
            " && !document.getElementById('hookChecks') && !document.getElementById('hookVerdict')"))
        check("심리 판정 박스 있음", page.is_visible("#psyVerdict"))
        page.fill("#fHook", "")
        page.wait_for_timeout(400)
        check("심리 판정 초기 안내", "어디에 해당하는지" in page.inner_text("#psyVerdict"), page.inner_text("#psyVerdict"))
        page.fill("#fHook", "퇴근하고 야식 못 참는 분들, 의지 탓하지 말고 편의점 딱 3가지만 외우세요.")
        page.wait_for_timeout(500)
        vhit = page.inner_text("#psyVerdict")
        check("해당 심리 → 번호·이름 피드백", "✅" in vhit and "번" in vhit and "해당해요!" in vhit, vhit)
        check("해당 심리 칩 하이라이트", page.evaluate(
            "() => Array.from(document.querySelectorAll('#psyGrid .psy.hit')).length >= 1"))
        page.screenshot(path=os.path.join(SHOTS, "step4_psy_hit_mobile.png"))
        page.fill("#fHook", "편의점 야식 추천 목록입니다")
        page.wait_for_timeout(500)
        vmiss = page.inner_text("#psyVerdict")
        check("해당 없음 → 삐빅 피드백", "삐빅" in vmiss and "전혀 해당이 안 돼요" in vmiss, vmiss)
        check("해당 없음 → 빨간 박스(.miss)", "miss" in (page.get_attribute("#psyVerdict", "class") or ""))
        page.screenshot(path=os.path.join(SHOTS, "step4_psy_miss_mobile.png"))
        page.fill("#fHook", "")
        page.wait_for_timeout(300)

        # ── ⑫ 참고 콘텐츠: 영상의 3초 문장 → 터진 심리 해설 → 내 문장 만들기 ──
        page.fill("#benchUrl", "https://www.youtube.com/shorts/abc12345")
        page.click("#benchAdd")
        page.wait_for_timeout(700)
        check("참고 콘텐츠 담김", page.eval_on_selector_all("#benchList .bench", "e=>e.length") == 1,
              page.inner_text("#benchList")[:60])
        check("'이 영상의 초반 3초 문장' 라벨", "이 영상의 초반 3초 문장을 적어 주세요" in page.inner_text("#benchList"))
        page.fill("#benchList [data-benchmemo]", "이거 모르고 인스타 하면 1년 날리시는 거예요")
        page.wait_for_timeout(700)
        bpsy = page.inner_text("#benchList .bench-psy")
        check("터진 심리 해설 노출", "🧠 터진 심리 해설" in bpsy and "손실 회피" in bpsy, bpsy)
        check("심리 해설에 한 줄 설명", "—" in bpsy and len(bpsy) > 30, bpsy)
        check("내 문장 만들기 안내", "똑같이 자극해서 내 문장을 써 보세요" in bpsy, bpsy)
        page.screenshot(path=os.path.join(SHOTS, "step4_bench_psy_mobile.png"))
        page.click("[data-benchmine]")
        page.wait_for_timeout(600)
        check("내 문장 만들기 → 훅 칸으로 이동", page.evaluate(
            "() => document.activeElement && document.activeElement.id === 'fHook'"))
        check("참고 심리 칩 ★ 하이라이트", page.evaluate(
            "() => document.querySelectorAll('#psyGrid .psy.sug').length >= 1"))
        check("참고 영상 문장 저장", ((item0(page).get("bench") or [{}])[0] or {}).get("memo", "").startswith("이거 모르고"),
              ((item0(page).get("bench") or [{}])[0] or {}).get("memo", ""))
        page.fill("#benchList [data-benchmemo]", "편의점 야식 추천 목록입니다")
        page.wait_for_timeout(650)
        bpsy2 = page.inner_text("#benchList .bench-psy")
        check("참고 문장 해당 없음 → 삐빅", "뚜렷이 걸리는 포인트가 안 보여요" in bpsy2, bpsy2)
        page.screenshot(path=os.path.join(SHOTS, "step4_bench_miss_mobile.png"))
        page.screenshot(path=os.path.join(SHOTS, "step4_hook_placeholder_mobile.png"))

        # ── ⑤ 5단계 완료 → 폭죽 + 축하 카드 ──
        page.click('#dtSteps button[data-step="5"]')
        page.wait_for_timeout(400)
        check("5단계 완료 버튼 있음", page.is_visible("#planDoneBtn"))
        page.screenshot(path=os.path.join(SHOTS, "step5_party_button_mobile.png"))
        page.click("#planDoneBtn")
        page.wait_for_timeout(600)
        check("축하 오버레이 열림", page.is_visible("#partyModal") and page.evaluate(
            "() => !document.getElementById('partyModal').hidden"))
        pt = page.inner_text("#partyModal")
        check("축하 문구 '기획 1개 완성'", "기획 1개 완성" in pt, pt[:60])
        check("독려 문구 '지금 바로 촬영하고 올려보자'", "지금 바로 촬영하고 올려보자" in pt, pt[:80])
        check("독려 문구 '첫 발이 제일 중요해요'", "첫 발이 제일 중요해요" in pt, pt[:80])
        check("폭죽 캔버스 표시(.on)", page.evaluate(
            "() => document.getElementById('partyCanvas').classList.contains('on')"))
        px = confetti_pixels(page)
        check("폭죽이 실제로 그려짐(색 픽셀 > 300)", px > 300, px)
        check("축하 카드가 상세 모달 위에 보임", page.evaluate(
            "() => { var c=document.getElementById('partyCard').getBoundingClientRect();"
            "var el=document.elementFromPoint(c.left+c.width/2, c.top+c.height/2);"
            "return !!el && !!el.closest('#partyModal'); }"))
        check("완료 상태 저장(done:true)", item0(page).get("done") is True, item0(page).get("done"))
        page.screenshot(path=os.path.join(SHOTS, "step5_party_confetti_mobile.png"))

        page.click("#partyOk")
        page.wait_for_timeout(350)
        check("확인 → 축하 닫힘", page.is_hidden("#partyModal"))
        check("확인 → 폭죽 캔버스 숨김", page.evaluate(
            "() => !document.getElementById('partyCanvas').classList.contains('on')"))

        # 상단 ✓ 완료(5단계)로도 축하
        total = page.inner_text("#dtDoneLabel")
        page.click("#dtDoneBtn")          # 완료 취소
        page.wait_for_timeout(400)
        check("상단 ✓ 완료 취소 동작", item0(page).get("done") is False, total)
        page.click("#dtDoneBtn")          # 다시 완료 (5단계)
        page.wait_for_timeout(600)
        check("5단계 상단 ✓ 완료 → 축하 열림", page.evaluate(
            "() => !document.getElementById('partyModal').hidden"))

        # 🎬 촬영 단계로 표시
        page.click("#partyFilm")
        page.wait_for_timeout(500)
        check("촬영 표시 후 축하 닫힘", page.is_hidden("#partyModal"))
        check("오늘 날짜로 filmedAt 기록", item0(page).get("filmedAt") == "2026-12-17", item0(page).get("filmedAt"))
        check("촬영 토스트", "촬영" in page.inner_text("#toast"), page.inner_text("#toast"))
        page.click("#dtClose")
        page.wait_for_timeout(300)

        # 카드 완료 버튼(기획본 있음)에서도 축하
        load(page, seed(LONG, draft_seeded=True))
        page.click('.card[data-id="v17-1"] [data-done]')
        page.wait_for_timeout(700)
        check("카드 완료 버튼 → 축하 열림", page.evaluate(
            "() => !document.getElementById('partyModal').hidden"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        check("Esc → 축하 닫힘", page.is_hidden("#partyModal"))
        check("카드 완료 저장", item0(page).get("done") is True)

        # 기획본 없는 항목은 축하 대신 기존 토스트
        page.evaluate("() => { var s=JSON.parse(localStorage.getItem('content_inbox_v1'));"
                      "s.items[0].stage.plan=''; s.items[0].done=false;"
                      "localStorage.setItem('content_inbox_v1', JSON.stringify(s)); }")
        page.reload(wait_until="load")
        page.wait_for_timeout(900)
        page.click('.card[data-id="v17-1"] [data-done]')
        page.wait_for_timeout(600)
        check("기획본 없으면 축하 안 열림", page.is_hidden("#partyModal"))
        check("기획본 없으면 완료는 그대로", item0(page).get("done") is True)
        ctx.close()

        # ═══ 데스크톱 1280×900 ═══
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(400)
        load(page, seed(LONG))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(550)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(450)
        dg = page.evaluate(
            "() => Math.round(document.getElementById('draftCard').getBoundingClientRect().top"
            " - document.getElementById('solGroup').getBoundingClientRect().bottom)")
        check("데스크톱 해결책↔초안 간격 ≥18px", dg >= 18, dg)
        page.screenshot(path=os.path.join(SHOTS, "step3_group_vs_draft_desktop.png"))
        page.click('#dtSteps button[data-step="5"]')
        page.wait_for_timeout(400)
        page.click("#planDoneBtn")
        page.wait_for_timeout(700)
        check("데스크톱 축하 카드·폭죽", page.evaluate(
            "() => !document.getElementById('partyModal').hidden"
            " && document.getElementById('partyCanvas').classList.contains('on')"))
        page.screenshot(path=os.path.join(SHOTS, "step5_party_confetti_desktop.png"))
        ctx.close()

        # ═══ 라이브 동작 ═══
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        lerrs = []
        page.on("console", lambda m: lerrs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(500)
        load(page, seed(LONG))
        page.click('.card[data-id="v17-1"]')
        page.wait_for_timeout(700)
        page.click('#dtSteps button[data-step="3"]')
        page.wait_for_timeout(500)
        check("라이브 3단계 초안 자동 채움", page.input_value("#fDraftNote").strip() == LONG.strip())
        check("라이브 3단계 🎙️ 없음", "🎙️" not in page.inner_text('section[data-panel="3"]'))
        check("라이브 3단계 원문 전체 노출", page.evaluate(
            "() => { var e=document.getElementById('origRefText3'); return e.scrollHeight <= e.clientHeight + 1; }"))
        page.evaluate("() => document.getElementById('captionCard').scrollIntoView({block:'center'})")
        page.wait_for_timeout(400)
        check("라이브 3단계 캡션 카드", page.is_visible("#captionCard"))
        check("라이브 캡션 카드 placeholder",
              "100kcal 야식 3가지" in (page.get_attribute("#fCaption3", "placeholder") or ""))
        page.screenshot(path=os.path.join(SHOTS, "live_step3_caption_card_mobile.png"))
        page.screenshot(path=os.path.join(SHOTS, "live_step3_mobile.png"))
        page.click('#dtSteps button[data-step="5"]')
        page.wait_for_timeout(450)
        page.click("#planDoneBtn")
        page.wait_for_timeout(800)
        check("라이브 5단계 완료 → 축하 카드", page.evaluate(
            "() => !document.getElementById('partyModal').hidden"))
        check("라이브 폭죽 캔버스", page.evaluate(
            "() => document.getElementById('partyCanvas').classList.contains('on')"))
        check("라이브 폭죽 픽셀", confetti_pixels(page) > 300, confetti_pixels(page))
        check("라이브 축하 문구", "기획 1개 완성" in page.inner_text("#partyModal"))
        page.screenshot(path=os.path.join(SHOTS, "live_step5_party_mobile.png"))
        page.click("#partyOk")
        page.wait_for_timeout(300)
        page.click('#dtSteps button[data-step="1"]')
        page.wait_for_timeout(350)
        check("라이브 캡션 가이드", "캡션은 첫 문장이 생명!" in page.inner_text("#capTip"))
        check("라이브 콘솔·페이지 에러 0", len(lerrs) == 0, lerrs[:3])
        ctx.close()

        browser.close()

    check("로컬 콘솔·페이지 에러 0", len(errs) == 0, errs[:4])
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
