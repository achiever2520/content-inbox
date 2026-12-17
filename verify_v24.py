"""콘텐츠 인박스 v24 검증 — 5단계 '최종 기획본'이 3단계 수정본을 그대로 받아 오는가.

배경(2026-12-17 사은 님 요청)
 "최종 기획본 부분에도 해결책에서 내가 수정했던 부분도 그대로 가져와줘 알지?
  바로 내가 거기서 수정할 수 있도록"

v24 동작
 - 5단계를 열면 3단계 해결책·기획본 디벨롭(+훅·CTA)을 [훅]/[본문]/[3단계 메모]/[CTA] 모양으로 합쳐
   '최종 기획본' 칸에 채운다. 단, 사용자가 5단계를 직접 고친 뒤에는 절대 덮어쓰지 않는다(planAuto=false).
 - '↺ 3단계 수정본으로 다시 채우기' 버튼 — 직접 쓴 글이 있으면 확인을 받고 바꾼다.
 - 5단계 '최종 캡션' 칸은 1·3단계 캡션과 같은 값(한쪽을 고치면 셋이 함께 바뀐다).

검증 항목
 A. 빈 기획본 → 3단계 내용으로 자동 채움(문구·저장값·안내문)
 B. 3단계를 고치면 (아직 손대지 않은) 5단계도 따라 갱신
 C. 5단계에 직접 쓴 글은 3단계를 고쳐도 보존 + '다시 채우기'는 확인 후에만 바꾼다
 D. 캡션 3중 동기화(1·3·5단계) + 새로고침 후 유지
 E. 3단계가 비어 있으면 아무것도 채우지 않음
 F. 데이터 보존(기존 아이템·스키마) · 콘솔 에러 0 · 가로 넘침 0 · 캐시 v24

실행:  LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
       python3 projects/content-inbox/verify_v24.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v24"
os.makedirs(OUT, exist_ok=True)
PORT = 8831
LIVE = bool(os.environ.get("CI_BASE"))
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/index.html" % PORT

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else (" | " + str(detail)[:400])))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def item(i, text, **kw):
    it = {
        "id": "local%d" % i, "text": text, "url": "", "type": "판매 전환형", "due": "1일 내",
        "channel": "인스타 콘텐츠", "star": False,
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": "", "caption": "", "cta": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1,
    }
    it.update(kw)
    return it


SOL = "퇴근길 편의점에서 바로 살 수 있는 100kcal 이하 야식 3가지와 조합표를 알려준다."
DRAFT = "도입만 '야식 끊기 실패하는 이유'로 공감을 더 세게 잡기"
HOOK = "퇴근하고 야식 못 참는 분들, 의지 탓하지 말고 편의점 딱 3가지만 외우세요."
CAP = "100kcal 야식 3가지 + 편의점 조합표까지 아래에 정리해 뒀어요."
CTA = "전체 리스트 저장해 두고 오늘 밤부터 써먹어 보세요!"

ITEMS = [item(1, "지금 AI가 너무 발전하고있다"), item(2, "아직 아무것도 안 쓴 아이디어")]
ITEMS[0]["bench"] = [{"id": "bench1", "title": "참고 영상 A", "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa",
                      "views": 1234567, "memo": "퇴근하고 야식 못 참는 분들, 딱 3가지만 외우세요"}]
ITEMS[0]["stage"].update({"brain": "AI 시대 릴스 기획.", "problem": "퇴근 후 야식 참기 힘든 직장인",
                          "solution": SOL, "draft": DRAFT, "hook": HOOK, "caption": CAP, "cta": CTA})

SEED = """([items, upd]) => localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: upd, deleted: {}, ig: {handle:'',posts:[],at:0}, goals: {}, items: items,
    marketingConsent: true, marketingConsentAt: '2026-12-01T00:00:00.000Z'
}))"""


def prepare(page):
    page.route("**://cdn.jsdelivr.net/**", lambda route: route.abort())
    page.route("**supabase**", lambda route: route.abort())
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector("#fabWrite")
    page.wait_for_timeout(250)
    if LIVE:
        page.evaluate("""async () => {
            try { const rs = await navigator.serviceWorker.getRegistrations(); for (const r of rs) await r.unregister(); } catch (e) {}
            try { const ks = await caches.keys(); for (const k of ks) await caches.delete(k); } catch (e) {}
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#fabWrite")
        page.wait_for_timeout(400)
    page.evaluate(SEED, [ITEMS, 1700000000000])
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#viewInbox .card")
    page.wait_for_timeout(400)


def open_card(page, text="지금 AI"):
    page.locator("#viewInbox .card", has_text=text).first.click()
    page.wait_for_selector("#detailModal.open")
    page.wait_for_timeout(450)


DIALOGS = []
DIALOG_MODE = {"accept": True}


def install_dialog_handler(page):
    def _h(d):
        DIALOGS.append(d.message)
        d.accept() if DIALOG_MODE["accept"] else d.dismiss()
    page.on("dialog", _h)


def to_step(page, n):
    page.evaluate("(n) => document.querySelector('#dtSteps button[data-step=\"' + n + '\"]').click()", n)
    page.wait_for_timeout(400)


def stage_of(page, starts="지금 AI"):
    return page.evaluate("""(starts) => {
        const raw = JSON.parse(localStorage.getItem('content_inbox_v1'));
        const it = raw.items.find(x => x.text.indexOf(starts) === 0);
        return it ? {stage: it.stage, planAuto: !!it.planAuto, n: raw.items.length, v: raw.v} : null;
    }""", starts)


def values(page):
    return page.evaluate("""() => ({
        plan: document.getElementById('fPlan').value,
        cap5: document.getElementById('fCaption5').value,
        cap1: document.getElementById('fCaption').value,
        cap3: document.getElementById('fCaption3').value,
        sol: document.getElementById('fSolution').value,
        draft: document.getElementById('fDraftNote').value,
        note: document.getElementById('planSrcNote').textContent,
        btnHidden: document.getElementById('planReloadBtn').hidden,
    })""")


def run():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── A·D(일부). 데스크톱 ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        install_dialog_handler(page)
        prepare(page)
        open_card(page)
        to_step(page, 5)
        v = values(page)
        st = stage_of(page)

        check("A1 5단계 최종 기획본이 비어 있지 않고 3단계 내용으로 채워짐", "100kcal" in v["plan"], v["plan"][:160])
        check("A2 [본문]에 해결책, [3단계 메모]에 기획본 디벨롭이 그대로", "[본문] " + SOL in v["plan"] and "[3단계 메모] " + DRAFT in v["plan"],
              v["plan"][:220])
        check("A3 [훅]·[CTA]도 함께 (1·3단계에 적힌 값)", ("[훅] " + HOOK) in v["plan"] and ("[CTA] " + CTA) in v["plan"], v["plan"][:220])
        check("A4 자동 채움값이 저장됨(stage.plan) + planAuto 표시", (st["stage"]["plan"] or "").startswith("[훅] ") and st["planAuto"] is True, st)
        check("A5 안내문이 '3단계에서 다듬은 내용을 그대로 가져왔어요'", "가져왔어요" in v["note"], v["note"])
        check("A6 '다시 채우기' 버튼이 보임", v["btnHidden"] is False, v["btnHidden"])
        check("A7 5단계 '최종 캡션'이 1단계 캡션과 같은 값", v["cap5"] == CAP and v["cap5"] == v["cap1"], v)
        c5 = page.evaluate("() => Math.round(document.getElementById('fCaption5').getBoundingClientRect().height)")
        check("A8 최종 캡션 칸 높이 %dpx (120↑)" % c5, c5 >= 120, c5)
        page.screenshot(path=os.path.join(OUT, "desktop_step5_autofill.png"))

        # ── I. 5단계 '내가 완성한 초반 3초' (4단계 훅 연동) ──
        ih = page.evaluate("""() => ({
            badge: (document.querySelector('.plan-hook-badge') || {}).textContent,
            hook5: (document.getElementById('fHook5') || {}).value,
            src: (document.getElementById('planHookSrc') || {}).textContent,
            btnHidden: document.getElementById('planHookToPlan').hidden,
            cardTop: (function(){ const c = document.getElementById('planHookCard');
                const sec = document.querySelector('#dtBody section[data-panel="5"]');
                return sec ? (c.compareDocumentPosition(sec.querySelector('#fPlan')) & Node.DOCUMENT_POSITION_FOLLOWING) > 0 : false; })()
        })""")
        check("I1 5단계 맨 위에 '내가 완성한 초반 3초' 카드", (ih["badge"] or "").strip() == "내가 완성한 초반 3초", ih["badge"])
        check("I2 4단계에서 쓴 훅이 그대로 보이고 '최종 기획본' 칸보다 위에 있음", ih["hook5"] == HOOK and ih["cardTop"] is True, ih)
        check("I3 카드에 글자수·출처 표시", "4단계에서 쓴" in (ih["src"] or ""), ih["src"])

        # I4: 5단계에서 훅을 고치면 4단계·기획본 [훅] 줄도 함께 바뀐다
        NEWHOOK = "야식 끊고 싶은데 매일 실패한다면, 편의점에서 딱 3가지만 외우세요."
        page.evaluate("""(t) => { const el = document.getElementById('fHook5'); el.focus(); el.value = t;
            el.dispatchEvent(new Event('input', {bubbles:true})); }""", NEWHOOK)
        page.wait_for_timeout(700)
        i4 = page.evaluate("""() => ({ hook4: document.getElementById('fHook').value,
                                       plan: document.getElementById('fPlan').value })""")
        check("I4 5단계에서 고치면 4단계 훅도 함께 바뀜", i4["hook4"] == NEWHOOK, i4["hook4"])
        check("I5 자동 채움 상태의 기획본 [훅] 줄도 같이 바뀜", ("[훅] " + NEWHOOK) in i4["plan"], i4["plan"][:90])

        # I6: 직접 쓴 기획본에 [훅] 줄 넣기
        page.evaluate("""() => { const el = document.getElementById('fPlan'); el.focus();
            el.value = '내가 쓴 본문만 있는 기획본입니다.'; el.dispatchEvent(new Event('input', {bubbles:true})); }""")
        page.wait_for_timeout(600)
        page.evaluate("() => document.getElementById('planHookToPlan').click()")
        page.wait_for_timeout(500)
        i6 = page.evaluate("() => document.getElementById('fPlan').value")
        check("I6 '기획본 [훅] 줄에 넣기'가 훅 문장을 맨 앞에 넣고 본문은 보존",
              i6.startswith("[훅] " + NEWHOOK) and "내가 쓴 본문만 있는 기획본입니다." in i6, i6[:120])

        # ── B. 3단계 수정 → 5단계 자동 갱신 ──
        # (I6에서 직접 쓴 글이 된 상태 → '다시 채우기'로 자동 채움 상태로 되돌린 뒤 확인)
        DIALOG_MODE["accept"] = True
        page.evaluate("() => document.getElementById('planReloadBtn').click()")
        page.wait_for_timeout(600)
        to_step(page, 3)
        page.evaluate("() => document.getElementById('fDraftNote').focus()")
        page.wait_for_timeout(200)
        page.keyboard.type(" · 마지막에 편의점 조합표 장면 한 컷 추가", delay=20)
        page.wait_for_timeout(900)
        to_step(page, 5)
        v2 = values(page)
        check("B1 3단계를 고치면 (자동 채움 상태의) 5단계도 따라 갱신", "조합표 장면 한 컷" in v2["plan"], v2["plan"][-120:])

        # ── C. 직접 쓴 글은 보존 ──
        MY = "내가 5단계에서 직접 다시 쓴 최종 대본입니다."
        page.evaluate("""(t) => { const el = document.getElementById('fPlan'); el.focus(); el.value = t;
            el.dispatchEvent(new Event('input', {bubbles:true})); }""", MY)
        page.wait_for_timeout(700)
        to_step(page, 3)
        page.evaluate("() => document.getElementById('fDraftNote').focus()")
        page.keyboard.type(" (추가)", delay=20)
        page.wait_for_timeout(700)
        to_step(page, 5)
        v3 = values(page)
        check("C1 5단계에 직접 쓴 글은 3단계를 고쳐도 덮어쓰지 않음", v3["plan"] == MY, v3["plan"][:80])
        check("C2 안내문이 '직접 글'로 바뀜", "직접 쓴 글" in v3["note"], v3["note"])

        # C3. '다시 채우기' → 확인창에서 취소하면 그대로
        before_n = len(DIALOGS)
        DIALOG_MODE["accept"] = False
        page.evaluate("() => document.getElementById('planReloadBtn').click()")
        page.wait_for_timeout(500)
        v4 = values(page)
        check("C3 확인창이 뜸", len(DIALOGS) == before_n + 1, DIALOGS[before_n:])
        check("C4 확인창에서 취소하면 기존 글 그대로", v4["plan"] == MY, v4["plan"][:80])
        # C5. 승인하면 3단계 수정본으로 교체
        DIALOG_MODE["accept"] = True
        page.evaluate("() => document.getElementById('planReloadBtn').click()")
        page.wait_for_timeout(600)
        v5 = values(page)
        check("C5 확인 후에는 3단계 수정본으로 다시 채워짐", "[본문] " + SOL in v5["plan"] and "조합표 장면 한 컷" in v5["plan"], v5["plan"][:160])
        st5 = stage_of(page)
        check("C6 다시 채운 값이 저장되고 planAuto=true", (st5["stage"]["plan"] or "").startswith("[훅] ") and st5["planAuto"] is True, st5["planAuto"])

        # ── D. 캡션 3중 동기화 ──
        page.evaluate("""() => { const el = document.getElementById('fCaption5'); el.focus(); el.value = '5단계에서 고친 캡션입니다.';
            el.dispatchEvent(new Event('input', {bubbles:true})); }""")
        page.wait_for_timeout(700)
        d1 = values(page)
        check("D1 5단계 캡션을 고치면 1·3단계도 함께 바뀜",
              d1["cap1"] == "5단계에서 고친 캡션입니다." and d1["cap3"] == d1["cap1"], d1)
        to_step(page, 3)
        page.evaluate("""() => { const el = document.getElementById('fCaption3'); el.focus(); el.value = '3단계에서 다시 고친 캡션.';
            el.dispatchEvent(new Event('input', {bubbles:true})); }""")
        page.wait_for_timeout(700)
        to_step(page, 5)
        d2 = values(page)
        check("D2 3단계 캡션을 고치면 5단계도 따라 바뀜", d2["cap5"] == "3단계에서 다시 고친 캡션.", d2["cap5"])

        # ── 새로고침 후 유지 ──
        page.click("#dtSaveTop")
        page.wait_for_timeout(700)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#viewInbox .card")
        page.wait_for_timeout(400)
        open_card(page)
        to_step(page, 5)
        d3 = values(page)
        st6 = stage_of(page)
        check("D3 새로고침 후에도 최종 기획본·캡션 유지", "[본문]" in d3["plan"] and d3["cap5"] == "3단계에서 다시 고친 캡션.", d3)
        check("D4 새로고침 후에도 직접 쓴 글로 덮어쓰지 않음(planAuto 유지)", st6["planAuto"] is True, st6["planAuto"])

        # ── E. 3단계가 비어 있으면 아무것도 채우지 않음 ──
        page.evaluate("() => document.getElementById('dtClose').click()")
        page.wait_for_timeout(350)
        open_card(page, "아직 아무것도")
        to_step(page, 5)
        e1 = values(page)
        check("E1 3단계가 비어 있으면 최종 기획본도 비어 있음", e1["plan"] == "", e1["plan"][:80])
        check("E2 그때 안내문은 '3단계 먼저' 뉘앙스 + 버튼 숨김", ("쓰면" in e1["note"] or "먼저" in e1["note"]) and e1["btnHidden"] is True, e1)
        page.screenshot(path=os.path.join(OUT, "desktop_step5_empty.png"))

        # ── H. 4단계 문구 구분 + 훅 심리 12 색 ──
        page.evaluate("() => document.getElementById('dtClose').click()")
        page.wait_for_timeout(300)
        open_card(page)
        to_step(page, 4)
        h = page.evaluate("""() => {
            const lab = document.querySelector('#dtBody section[data-panel="4"] .field .field-label');
            const hookLab = lab ? lab.querySelector('.k').textContent.trim() : null;
            const hookSub = lab ? lab.querySelector('.d').textContent.trim() : null;
            const benchLabel = (document.querySelector('#dtBody section[data-panel="4"] .bench-label') || {}).textContent;
            const grid = document.getElementById('psyGrid');
            const gcs = grid ? getComputedStyle(grid) : null;
            const card = grid ? grid.querySelector('.psy') : null;
            const ccs = card ? getComputedStyle(card) : null;
            const gridBg = gcs ? gcs.backgroundColor : null;
            const cardBg = ccs ? ccs.backgroundColor : null;
            const secTitle = (document.querySelector('#dtBody section[data-panel="4"] .section-title') || {}).textContent;
            const hasOld = document.querySelector('#dtBody section[data-panel="4"]').innerHTML.indexOf('초반 3초 후킹') !== -1;
            const psyTitle = [...document.querySelectorAll('#dtBody section[data-panel="4"] .section-title')].map(e => e.textContent.trim());
            return { hookLab, hookSub, benchLabel: (benchLabel || '').trim(), gridBg, cardBg, secTitle: (secTitle || '').trim(), hasOld, psyTitle };
        }""")
        check("H1 내 첫 문장 칸 제목이 '내 초반 3초 첫 문장을 적어주세요'", h["hookLab"] == "내 초반 3초 첫 문장을 적어주세요", h["hookLab"])
        check("H2 부제가 '첫 1문장'", h["hookSub"] == "첫 1문장", h["hookSub"])
        check("H3 참고 영상 칸은 '참고 영상의 초반 3초 문장'으로 구분", h["benchLabel"] == "참고 영상의 초반 3초 문장", h["benchLabel"])
        check("H4 헷갈리던 '초반 3초 후킹' 문구 0건", h["hasOld"] is False, h["hasOld"])
        check("H5 훅 심리 12 영역이 새하얀색이 아님(틴트 배경)", h["gridBg"] not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), h["gridBg"])
        check("H6 훅 심리 카드 자체도 주변과 구분(틴트 패널 위 흰 카드 + 실선)", h["cardBg"] == "rgb(255, 255, 255)" and h["gridBg"] != h["cardBg"], h)
        page.screenshot(path=os.path.join(OUT, "desktop_step4_psy.png"))
        page.evaluate("() => document.getElementById('dtBody').scrollTo(0, 700)")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(OUT, "desktop_step4_psy_grid.png"))

        # ── F. 데이터 보존·에러·넘침 ──
        d = stage_of(page)
        check("F1 데이터 보존: 아이템 2개·스키마 v2 그대로", d["n"] == 2 and d["v"] == 2, d)
        ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("F2 가로 넘침 없음", ov <= 0, ov)
        errs = [e for e in errs if all(x not in e for x in ("favicon", "ERR_", "Failed to load resource"))]
        check("F3 데스크톱 콘솔 에러 0건", len(errs) == 0, errs[:3])
        ctx.close()

        # ── 모바일 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs2 = []
        page.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs2.append("pageerror: " + str(e)))
        prepare(page)
        open_card(page)
        to_step(page, 5)
        m = values(page)
        check("M1 모바일: 5단계도 3단계 내용으로 자동 채움", "[본문] " + SOL in m["plan"], m["plan"][:120])
        mo = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("M2 모바일: 가로 넘침 없음", mo <= 0, mo)
        page.evaluate("() => document.getElementById('dtBody').scrollTo(0, 260)")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, "mobile_step5_autofill.png"))
        errs2 = [e for e in errs2 if all(x not in e for x in ("favicon", "ERR_", "Failed to load resource"))]
        check("M3 모바일: 콘솔 에러 0건", len(errs2) == 0, errs2[:3])
        ctx.close()

        # ── G. 캐시·버전 ──
        idx = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        appjs = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
        check("G1 styles.css?v=24 / app.js?v=24 / sw.js?v=24",
              "styles.css?v=24" in idx and "app.js?v=24" in idx and "sw.js?v=24" in appjs, "")
        check("G2 캐시 이름 content-inbox-v24", "content-inbox-v24" in sw, "")
        check("G3 CI.version content-inbox-v24", 'version: "content-inbox-v24"' in appjs, "")
        check("G4 v23 기능 유지: 3단계 배지 '기획본 디벨롭' + 쓰기칸 세로 길이",
              "기획본 디벨롭" in idx and "min-height:212px" in open(os.path.join(HERE, "styles.css"), encoding="utf-8").read(), "")

        browser.close()
    if httpd:
        httpd.shutdown()

    ok = sum(1 for _, o, _ in results if o)
    print("\n=== %d/%d PASS ===" % (ok, len(results)))
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump([{"name": n, "ok": o, "detail": d} for n, o, d in results], f, ensure_ascii=False, indent=1)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(run())
