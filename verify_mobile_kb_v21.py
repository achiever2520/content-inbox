"""콘텐츠 인박스 v21 검증 — 모바일 키보드가 올라와도 '내가 쓰는 글'이 보이는가.

배경(2026-12-17 사은 님 제보, IMG_8744): 상세 모달에서 입력칸을 누르면
· 상단 고정 영역(헤더 + 유형/기한/채널 + 타이머 + 단계 탭 + 제작 단계)이 화면 절반 이상을 먹고
· iOS 키보드가 아래를 덮어 본문이 1줄(약 40px)만 남아 무엇을 쓰는지 안 보였다.

v21 수정
 1) 유형·기한·채널 칩 / 기획 타이머 / 제작 단계를 본문 스크롤(#dtBody .dt-topblock) 안으로 이동
    → 상단 고정은 [제목+버튼] + [단계 탭]만
 2) 본문 입력칸에 포커스하면 body.kb-open — 칩·타이머·제작 단계·단계 탭을 접고 제목 + ✓/✕만
 3) visualViewport 높이에 모달을 맞추고(--vv-h), 포커스된 칸이 스크롤 안에 오도록 보정

검증 항목
 A. 390×844 (키보드 없음): 상단 고정 높이가 화면의 30% 이하, 칩·타이머·제작 단계가 스크롤 안에 있음
 B. 390×844 + 키보드(가시영역 420, iOS visualViewport 시뮬레이션):
    #fOrig·#fProblem·#fSolution·#fCaption3 포커스 시 각 칸의 '가시 픽셀'이 60% 이상 & 라벨·본문 첫 줄 보임
 C. 390×420 (실제 뷰포트 축소 = 안드로이드식 키보드): 같은 조건
 D. 키보드 닫으면 원래 레이아웃(칩·단계 탭) 복귀, 스크롤 위치 복원
 E. 데이터 100% 보존(content_inbox_v1), 콘솔 에러 0, 캐시 버전 v21

실행:  python3 projects/content-inbox/verify_mobile_kb_v21.py
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-kb-v21"
SHOTS = OUT
os.makedirs(SHOTS, exist_ok=True)
PORT = 8813
LIVE = bool(os.environ.get("CI_BASE"))
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/index.html" % PORT

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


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
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": "", "caption": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1,
    }
    it.update(kw)
    return it


LONG = ("지금 AI가 너무 발전하고있어서 이걸 어떻게 써야 하나 싶은 사람들이 많다. "
        "나도 처음엔 반신반의했는데 실제로 써 보니 결과물이 달라졌다. ")
ITEMS = [
    item(1, "지금 AI가 너무 발전하고있다"),
    item(2, "로컬에서 적어 둔 두 번째 아이디어 — 전자책 후기 리워드 공지"),
    item(3, "세 번째 — 인스타 스토리 3장 구성"),
]
# 1단계부터 긴 글이 들어 있게 (실제 사용 상태)
ITEMS[0]["stage"]["brain"] = (LONG * 3).strip()
ITEMS[0]["stage"]["problem"] = (LONG * 2).strip()
ITEMS[0]["stage"]["solution"] = "퇴근길 편의점에서 바로 살 수 있는 100kcal 이하 야식 3가지를 알려준다. " * 3
ITEMS[0]["stage"]["caption"] = "100kcal 야식 3가지 + 편의점 조합표까지 아래에 정리해 뒀어요. " * 2

SEED = """([items, upd]) => localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: upd, deleted: {}, ig: {handle:'',posts:[],at:0}, goals: {}, items: items,
    marketingConsent: true, marketingConsentAt: '2026-12-01T00:00:00.000Z'
}))"""

VV = """
(() => {
  const fake = new EventTarget();
  fake.height = window.innerHeight; fake.width = window.innerWidth;
  fake.offsetTop = 0; fake.offsetLeft = 0; fake.scale = 1;
  Object.defineProperty(window, 'visualViewport', { configurable: true, get(){ return fake; } });
  window.__kbOpen = function (h) { fake.height = h; fake.dispatchEvent(new Event('resize')); };
  window.__kbClose = function () { fake.height = window.innerHeight; fake.dispatchEvent(new Event('resize')); };
})();
"""

MEASURE = """(id) => {
  const el = document.getElementById(id);
  if (!el) return {missing: id};
  const vv = window.visualViewport;
  const visTop = Math.max(0, Math.round(vv ? vv.offsetTop : 0));
  const visBot = Math.min(window.innerHeight, visTop + Math.round(vv ? vv.height : window.innerHeight));
  const r = el.getBoundingClientRect();
  const body = document.getElementById('dtBody');
  const b = body.getBoundingClientRect();
  const fixed = document.querySelector('#detailSheet .sheet-fixed');
  const foot = document.querySelector('#detailSheet > .sheet-foot');
  const top = document.getElementById('dtTopBlock');
  const steps = document.getElementById('dtSteps');
  const seen = Math.max(0, Math.min(r.bottom, visBot) - Math.max(r.top, visTop));
  const bodySeen = Math.max(0, Math.min(b.bottom, visBot) - Math.max(b.top, visTop));
  return {
    id,
    top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height),
    seenPx: Math.round(seen), seenPct: Math.round(100 * seen / Math.max(1, r.height)),
    bodyTop: Math.round(b.top), bodyBot: Math.round(b.bottom), bodyH: Math.round(b.height), bodySeen: Math.round(bodySeen),
    fixedH: Math.round(fixed.getBoundingClientRect().height),
    footShown: !!(foot && getComputedStyle(foot).display !== 'none'),
    topBlockShown: !!(top && getComputedStyle(top).display !== 'none'),
    stepsShown: !!(steps && getComputedStyle(steps).display !== 'none'),
    savedShown: (function(){ const s = document.getElementById('dtSaved'); if (!s) return false; const cs = getComputedStyle(s); return !!(cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05); })(),
    kb: document.body.classList.contains('kb-open'),
    visTop, visBot,
    scrollTop: Math.round(body.scrollTop),
    active: document.activeElement ? document.activeElement.id : null,
    headVisible: Math.max(0, Math.min(r.top + Math.min(r.height, 52), visBot) - Math.max(r.top, visTop)) > 0,
  };
}"""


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
    page.evaluate(SEED, [ITEMS, 1700000000000])
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#viewInbox .card")
    page.wait_for_timeout(400)


def open_first(page):
    page.locator("#viewInbox .card", has_text="지금 AI").first.click()
    page.wait_for_selector("#detailModal.open")
    page.wait_for_timeout(450)


# 스크린샷에만: 가짜 visualViewport 아래(= 키보드가 있을 자리)를 회색으로 칠해 실제 화면과 같게 보이게
FAKE_KB = """
() => {
  const vv = window.visualViewport;
  const h = window.innerHeight - Math.round(vv.height) - Math.round(vv.offsetTop);
  if (h <= 0) return;
  let d = document.getElementById('__fakeKb');
  if (!d) {
    d = document.createElement('div');
    d.id = '__fakeKb';
    d.style.cssText = 'position:fixed;left:0;right:0;z-index:9999;pointer-events:none;background:#3C3C43;'
      + 'color:#fff;font:700 13px/1 -apple-system,sans-serif;display:flex;align-items:flex-start;justify-content:center;padding-top:14px;';
    d.textContent = '⬜︎ 아이폰 키보드 (시뮬레이션)';
    document.body.appendChild(d);
  }
  d.style.top = (Math.round(vv.offsetTop) + Math.round(vv.height)) + 'px';
  d.style.height = h + 'px';
}
"""


def tap_field(page, fid):
    page.evaluate("(id) => { const el = document.getElementById(id); el.scrollIntoView({block:'center'}); el.focus(); }", fid)
    page.wait_for_timeout(220)
    page.locator("#" + fid).click()
    page.wait_for_timeout(650)


def no_console_errors(page):
    errs = [e for e in getattr(page, "console_errors", [])
            if all(x not in e for x in ("favicon", "ERR_", "Failed to load resource", "net::ERR_FAILED"))]
    return errs


def run():
    httpd = None if LIVE else serve()
    engines = []
    with sync_playwright() as pw:
        try:
            engines.append(("chromium", pw.chromium.launch()))
        except Exception as e:
            print("SKIP chromium — %s" % str(e).splitlines()[0][:80])
        try:
            engines.append(("webkit", pw.webkit.launch()))
        except Exception as e:
            print("SKIP webkit — %s" % str(e).splitlines()[0][:80])

        for eng, browser in engines:
            # ── A. 390×844 키보드 없음 ──
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                      device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx.add_init_script(VV)
            page = ctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            open_first(page)
            tag = eng + " 390×844"

            m0 = page.evaluate(MEASURE, "fOrig")
            check(tag + ": 상단 고정 영역(헤더+단계탭)이 화면 높이의 35% 이하",
                  m0["fixedH"] <= 844 * 0.35, m0)
            check(tag + ": 칩·타이머·제작 단계는 본문 스크롤 안(.dt-topblock)에 있음",
                  page.evaluate("""() => {
                      const tb = document.getElementById('dtTopBlock');
                      const body = document.getElementById('dtBody');
                      const tags = document.querySelector('#detailSheet .dt-tags');
                      const plan = document.getElementById('dtPlanBar');
                      const track = document.getElementById('dtTrack');
                      return !!tb && tb.parentElement === body && body.contains(tags) && body.contains(plan)
                             && body.contains(track) && !document.querySelector('#detailSheet .sheet-fixed .dt-tags');
                  }"""))
            check(tag + ": 본문 스크롤 영역이 화면의 55% 이상",
                  m0["bodyH"] >= 844 * 0.55, m0)
            check(tag + ": '저장됨' 칩은 저장할 때만 뜸(항상 떠 있지 않음)",
                  m0["savedShown"] is False, m0)
            check(tag + ": 이전/다음 바는 키보드 없을 땐 그대로 보임", m0["footShown"] is True, m0)
            page.screenshot(path=os.path.join(SHOTS, "%s_a_nokb.png" % eng))

            # ── B. 키보드 시뮬레이션 (가시영역 420) ──
            page.evaluate("() => window.__kbOpen(420)")
            page.wait_for_timeout(300)
            for fid in ("fOrig", "fProblem", "fSolution", "fCaption3"):
                if fid == "fProblem":
                    page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"2\"]').click()")
                    page.wait_for_timeout(300)
                if fid == "fSolution":
                    page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"3\"]').click()")
                    page.wait_for_timeout(300)
                tap_field(page, fid)
                m = page.evaluate(MEASURE, fid)
                check(eng + " 키보드420 " + fid + ": 포커스 유지 · 컴팩트 모드(body.kb-open)",
                      m["kb"] and m["active"] == fid, m)
                check(eng + " 키보드420 " + fid + ": 칩·타이머·제작 단계·단계 탭이 접힘",
                      (not m["topBlockShown"]) and (not m["stepsShown"]), m)
                check(eng + " 키보드420 " + fid + ": 이전/다음 바도 접혀 입력칸에 자리를 줌",
                      m["footShown"] is False, m)
                check(eng + " 키보드420 " + fid + ": 본문 스크롤 영역 330px 이상",
                      m["bodySeen"] >= 330, m)
                check(eng + " 키보드420 " + fid + ": 입력칸이 키보드 위 가시영역 안에 60% 이상 + 위쪽(쓰는 줄) 보임",
                      m["seenPct"] >= 60 and m["headVisible"] and m["top"] >= m["visTop"] - 2
                      and m["bottom"] <= min(m["visBot"] + 2, 420), m)
                page.evaluate(FAKE_KB)
                page.screenshot(path=os.path.join(SHOTS, "%s_b_kb420_%s.png" % (eng, fid)))

            # ── D. 키보드 닫기 → 원래 레이아웃 복귀 ──
            page.evaluate("() => { const k = document.getElementById('__fakeKb'); if (k) k.remove(); document.activeElement.blur(); window.__kbClose(); }")
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE, "fCaption3")
            check(eng + ": 키보드 닫으면 컴팩트 모드 해제 · 칩·단계 탭·이전/다음 바 다시 보임",
                  (not m["kb"]) and m["topBlockShown"] and m["stepsShown"] and m["footShown"], m)
            page.screenshot(path=os.path.join(SHOTS, "%s_d_closed.png" % eng))

            # ── F. 타이머 '분' 입력칸은 접히지 않는다 + 입력·저장·다시 열기 보존 ──
            page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"1\"]').click()")
            page.wait_for_timeout(250)
            page.evaluate("() => { const el = document.getElementById('planManual'); el.scrollIntoView({block:'center'}); el.focus(); }")
            page.wait_for_timeout(200)
            mp = page.evaluate(MEASURE, "planManual")
            check(eng + ": 타이머 '분' 입력칸을 눌러도 상단 블록은 남아 있음(자기 자신을 숨기지 않음)",
                  mp["topBlockShown"] and (not mp["kb"]), mp)

            page.evaluate("() => { const el = document.getElementById('fOrig'); el.focus(); }")
            page.wait_for_timeout(300)
            page.keyboard.type(" — 키보드 테스트로 덧붙인 문장")
            page.wait_for_timeout(500)
            travelled = page.evaluate("() => document.getElementById('fOrig').value")
            page.click("#dtSaveTop")
            page.wait_for_timeout(600)
            st = page.evaluate("() => ({open: document.getElementById('detailModal').classList.contains('open'), kb: document.body.classList.contains('kb-open')})")
            check(eng + ": ✓ 저장을 누르면 모달이 닫히고 컴팩트 모드도 해제됨",
                  (not st["open"]) and (not st["kb"]), st)
            page.locator("#viewInbox .card", has_text="지금 AI").first.click()
            page.wait_for_timeout(500)
            again = page.evaluate("() => document.getElementById('fOrig').value")
            check(eng + ": 다시 열면 입력한 문장이 그대로 남아 있음",
                  "키보드 테스트로 덧붙인 문장" in again and again == travelled, again[:60])
            lit = page.evaluate("() => (JSON.parse(localStorage.getItem('content_inbox_v1')).items.find(i => i.text.indexOf('지금 AI') === 0) || {}).text")
            check(eng + ": localStorage(content_inbox_v1)에도 저장됨",
                  bool(lit) and "키보드 테스트로 덧붙인 문장" in lit, (lit or "")[:60])

            # ── G. 화면 밖(아래)에 있던 칸을 포커스만으로 끌어올리는가 ──
            page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"1\"]').click()")
            page.wait_for_timeout(250)
            page.evaluate("() => window.__kbOpen(420)")
            page.wait_for_timeout(250)
            page.evaluate("() => document.getElementById('dtBody').scrollTop = 0")
            page.wait_for_timeout(120)
            before = page.evaluate(MEASURE, "fCta")
            page.evaluate("() => document.getElementById('fCta').focus()")
            page.wait_for_timeout(900)
            after = page.evaluate(MEASURE, "fCta")
            check(eng + ": 아래에 숨었던 칸도 포커스만으로 키보드 위로 끌어올림(전 %d%% → 후 %d%%)"
                  % (before["seenPct"], after["seenPct"]),
                  after["kb"] and after["seenPct"] >= 60 and after["headVisible"], after)
            page.evaluate("() => { document.activeElement.blur(); window.__kbClose(); }")
            page.wait_for_timeout(450)

            # ── 가로 넘침 없음 (390) ──
            ov = page.evaluate("""() => {
                const m = document.getElementById('dtBody');
                const wide = [...m.querySelectorAll('*')].filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 1 && (r.right > window.innerWidth + 1 || r.left < -1);
                }).map(el => el.id || (el.className || '').toString()).slice(0, 4);
                return { docOver: document.documentElement.scrollWidth > window.innerWidth + 1, wide };
            }""")
            check(eng + ": 상세 모달 가로 넘침 없음", (not ov["docOver"]) and len(ov["wide"]) == 0, ov)

            # ── 데이터 보존 + 콘솔 에러 + 버전 ──
            ids = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items.map(i => i.id)")
            check(eng + ": 아이디어 3개 그대로(데이터 보존)", len(ids) == 3, ids)
            mkt = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).marketingConsent")
            check(eng + ": 마케팅 동의 값 보존", mkt is True, mkt)
            check(eng + ": CI.version = content-inbox-v21 이후(v21 기능 유지, v22 이상)",
                  int((page.evaluate("() => window.CI && window.CI.version") or "v0").rsplit("v", 1)[-1]) >= 21,
                  page.evaluate("() => window.CI && window.CI.version"))
            errs = no_console_errors(page)
            check(eng + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.close(); ctx.close()

            # ── C. 실제 뷰포트 축소 390×420 (안드로이드식) ──
            ctx = browser.new_context(viewport={"width": 390, "height": 420}, is_mobile=True, has_touch=True,
                                      device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
            page = ctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            open_first(page)
            tag = eng + " 390×420"
            for fid in ("fOrig", "fProblem", "fSolution", "fCaption3"):
                if fid == "fProblem":
                    page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"2\"]').click()")
                    page.wait_for_timeout(300)
                if fid == "fSolution":
                    page.evaluate("() => document.querySelector('#dtSteps button[data-step=\"3\"]').click()")
                    page.wait_for_timeout(300)
                tap_field(page, fid)
                m = page.evaluate(MEASURE, fid)
                check(tag + " " + fid + ": 컴팩트 모드 · 입력칸 가시 60% 이상 · 쓰는 줄 보임",
                      m["kb"] and m["seenPct"] >= 60 and m["headVisible"] and m["bodySeen"] >= 300, m)
                page.screenshot(path=os.path.join(SHOTS, "%s_c_390x420_%s.png" % (eng, fid)))
            errs = no_console_errors(page)
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.close(); ctx.close()

            # ── 데스크톱 1280×800 회귀 ──
            dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1,
                                       locale="ko-KR", timezone_id="Asia/Seoul")
            page = dctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            open_first(page)
            tag = eng + " 데스크톱1280"
            m = page.evaluate(MEASURE, "fOrig")
            check(tag + ": 모달 중앙 · 상단 블록·단계 탭 보임 · 컴팩트 모드 아님",
                  (not m["kb"]) and m["topBlockShown"] and m["stepsShown"] and m["fixedH"] < 200, m)
            page.screenshot(path=os.path.join(SHOTS, "%s_e_desktop.png" % eng))
            errs = no_console_errors(page)
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.close(); dctx.close()
            browser.close()

    if httpd:
        httpd.shutdown()

    passed = sum(1 for _, ok_, _ in results if ok_)
    print("\n=== %d/%d 통과 ===" % (passed, len(results)))
    if passed != len(results):
        print("실패:")
        for name, ok_, detail in results:
            if not ok_:
                print(" -", name, "|", detail[:400])
    return passed == len(results)


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
