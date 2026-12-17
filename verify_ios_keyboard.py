"""콘텐츠 인박스 v6 검증 — FAB 클릭 시 iOS 가상 키보드가 '즉시' 열리는지(동기 콜스택) + 데이터 100% 보존.

배경: .modal이 display:none이라 열자마자 focus()를 해도 iOS WebKit이 레이아웃 전 포커스를 거부하고,
      setTimeout(120ms)은 사용자 제스처 밖이라 키보드가 뜨지 않았다. 그래서
      · 화면 안에 늘 있는 2px 프록시(#iosFocusProxy)로 사용자 제스처 안에서 키보드 세션을 열고
      · 모달을 열어 애니메이션 없이(.instant) 화면 안에 놓고 강제 리플로우한 뒤
      · 같은 동기 콜스택에서 실제 입력칸(#quickInput)으로 포커스를 넘긴다.

검증 항목
 1) #fabWrite 클릭 핸들러의 **동기 콜스택 마지막**(setTimeout·rAF 이전)에 이미
    document.activeElement.id === 'quickInput' 이고 모달·카드가 뷰포트 안, visibility:visible
 2) page.click() 직후(대기 0ms)에도 같음 — 타이머에 기대지 않는다
 3) 닫기·저장 뒤 포커스가 프록시·입력칸에 남지 않고, 프록시에 글자가 새지 않음
 4) iOS visualViewport 시뮬레이션(높이 480·offsetTop 30)에서도 동기 오픈 + 가시영역 안
 5) 대시보드 탭에서도 동기 오픈, 데스크톱 1280×800 중앙 모달에서도 동기 오픈
 6) 기존 아이디어(content_inbox_v1) 100% 보존, 콘솔 에러 0

실행:  python3 projects/content-inbox/verify_ios_keyboard.py
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads"
SHOTS = os.path.join(OUT, "content-inbox-ios-keyboard")
os.makedirs(SHOTS, exist_ok=True)
PORT = 8796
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


def item(i, text, upd=None, stype="정보 전달형"):
    upd = upd or (1700000000000 + i)
    return {
        "id": "local%d" % i, "text": text, "url": "", "type": stype, "due": "1주일 내",
        "channel": "스레드", "star": False,
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": upd, "upd": upd, "pending": 1,
    }


LOCAL = [
    item(1, "로컬에서 적어 둔 첫 아이디어 — 릴스 훅 3개 비교"),
    item(2, "로컬 두 번째 아이디어 — 전자책 후기 리워드 공지"),
    item(3, "로컬 세 번째 — 인스타 스토리 3장 구성"),
]

SEED_JS = """([items, upd]) => localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: upd, deleted: {}, ig: {handle:'', posts:[], at:0}, goals: {}, items: items
}))"""

VV_SCRIPT = """
(() => {
  try {
    const fake = new EventTarget();
    fake.height = 480; fake.width = 390;
    fake.offsetTop = 30; fake.offsetLeft = 0; fake.scale = 1;
    Object.defineProperty(window, 'visualViewport', { configurable: true, get() { return fake; } });
    window.__fakeVV = fake;
  } catch (e) { window.__vvErr = String(e); }
})();
"""

SYNC_HOOK = """
() => {
  window.__sync = null;
  const fab = document.getElementById('fabWrite');
  if (!fab || fab.__hooked) return;
  fab.__hooked = true;
  fab.addEventListener('click', function () {
    const m = document.getElementById('quickModal');
    const card = m.querySelector('.quick-sheet');
    const ta = document.getElementById('quickInput');
    const proxy = document.getElementById('iosFocusProxy');
    const rm = m.getBoundingClientRect(), rc = card.getBoundingClientRect();
    const cs = getComputedStyle(m);
    const vv = window.visualViewport;
    window.__sync = {
      active: document.activeElement ? document.activeElement.id : null,
      taFocused: document.activeElement === ta,
      proxyFocused: document.activeElement === proxy,
      modalTop: Math.round(rm.top), modalBottom: Math.round(rm.bottom),
      cardTop: Math.round(rc.top), cardBottom: Math.round(rc.bottom),
      cardLeft: Math.round(rc.left), cardRight: Math.round(rc.right),
      vh: window.innerHeight, vw: window.innerWidth,
      vvTop: vv ? Math.round(vv.offsetTop) : null,
      vvH: vv ? Math.round(vv.height) : null,
      vis: cs.visibility, display: cs.display, opacity: cs.opacity,
      instant: m.classList.contains('instant'),
      anim: getComputedStyle(card).animationName,
      proxyText: proxy ? proxy.value : 'MISSING'
    };
  }, false);
}
"""

LIVE_STATE = """
() => {
  const m = document.getElementById('quickModal');
  const card = m.querySelector('.quick-sheet');
  const ta = document.getElementById('quickInput');
  const proxy = document.getElementById('iosFocusProxy');
  const rc = card.getBoundingClientRect();
  const cs = getComputedStyle(m);
  return {
    active: document.activeElement ? document.activeElement.id : null,
    taFocused: document.activeElement === ta,
    proxyFocused: document.activeElement === proxy,
    cardTop: Math.round(rc.top), cardBottom: Math.round(rc.bottom),
    cardLeft: Math.round(rc.left), cardRight: Math.round(rc.right),
    vh: window.innerHeight, vw: window.innerWidth,
    vis: cs.visibility, display: cs.display,
    instant: m.classList.contains('instant'),
    open: m.classList.contains('open'),
    proxyText: proxy ? proxy.value : 'MISSING'
  };
}
"""

PROXY_STYLE = """
() => {
  const p = document.getElementById('iosFocusProxy');
  if (!p) return null;
  const cs = getComputedStyle(p);
  const r = p.getBoundingClientRect();
  return {
    tag: p.tagName, pos: cs.position, op: cs.opacity, w: Math.round(r.width), h: Math.round(r.height),
    fs: cs.fontSize, pe: cs.pointerEvents, vis: cs.visibility, display: cs.display,
    tabindex: p.getAttribute('tabindex'), aria: p.getAttribute('aria-hidden'),
    inView: r.top >= 0 && r.left >= 0 && r.bottom <= window.innerHeight && r.right <= window.innerWidth,
    hitIsSelf: (function () { return document.elementFromPoint(1, 1) === p; })()
  };
}
"""


def sync_ok(s, label, extra=""):
    ok = bool(s) and s["active"] == "quickInput" and not s["proxyFocused"] \
        and s["cardTop"] >= 0 and s["cardBottom"] <= s["vh"] \
        and s["cardLeft"] >= 0 and s["cardRight"] <= s["vw"] \
        and s["vis"] == "visible" and s["display"] != "none"
    if "vv" in extra:
        ok = ok and s["vvH"] is not None and s["cardBottom"] <= s["vvTop"] + s["vvH"]
    check(label + ": 클릭 동기 콜스택 안에서 이미 quickInput 포커스 · 모달 카드가 뷰포트 안(visibility:visible)", ok, s)
    check(label + ": 동기 오픈은 애니메이션 없이(.instant · pop 애니메이션 끔)",
          bool(s) and s["instant"] and s["anim"] == "none", s and {k: s[k] for k in ("instant", "anim")})
    return ok


def live_clean(page):
    """배포본 검증: 예전 서비스워커·캐시가 새 코드를 가리지 않게 지운다."""
    if not LIVE:
        return
    page.evaluate("""async () => {
        try { const rs = await navigator.serviceWorker.getRegistrations(); for (const r of rs) await r.unregister(); } catch (e) {}
        try { const ks = await caches.keys(); for (const k of ks) await caches.delete(k); } catch (e) {}
    }""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#fabWrite")
    page.wait_for_timeout(400)


def prepare(page, seed=LOCAL):
    page.route("**://cdn.jsdelivr.net/**", lambda route: route.abort())
    page.route("**supabase**", lambda route: route.abort())
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector("#fabWrite")
    page.wait_for_timeout(300)
    live_clean(page)
    page.evaluate(SEED_JS, [seed, 1700000000000])
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#fabWrite")
    page.wait_for_timeout(400)


def run():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        engines = []
        for engine_name in ("chromium", "webkit"):
            try:
                engines.append((engine_name, getattr(pw, engine_name).launch()))
            except Exception as e:
                print("SKIP %s — 이 환경에서 실행 불가(%s)" % (engine_name, str(e).splitlines()[0][:80]))
        for engine_name, browser in engines:
            # ───────── ① 모바일 390×844 · 인박스 탭 ─────────
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                      is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
            page = ctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            tag = engine_name + " 모바일390"

            cards = page.locator("#viewInbox .card").count()
            check(tag + ": 기존 아이디어 3개 그대로 열림", cards >= 3, cards)

            ps = page.evaluate(PROXY_STYLE)
            check(tag + ": #iosFocusProxy 존재 — 화면 안 2px · opacity .001 · 16px · display:none 아님",
                  ps and ps["tag"] == "TEXTAREA" and ps["pos"] == "fixed" and ps["w"] == 2 and ps["h"] == 2
                  and abs(float(ps["op"]) - 0.001) < 0.01 and ps["fs"] == "16px" and ps["vis"] == "visible"
                  and ps["display"] != "none" and ps["inView"] and ps["pe"] == "none"
                  and ps["tabindex"] == "-1" and ps["aria"] == "true", ps)
            check(tag + ": 프록시는 탭·클릭을 가로채지 않음(elementFromPoint)", ps and ps["hitIsSelf"] is False, ps)

            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag)
            check(tag + ": 프록시에 글자가 새지 않음", bool(s) and s["proxyText"] == "", s and s["proxyText"])

            live = page.evaluate(LIVE_STATE)
            check(tag + ": 클릭 직후(대기 0ms)에도 quickInput 포커스 · 카드 뷰포트 안",
                  live["active"] == "quickInput" and not live["proxyFocused"] and live["open"]
                  and live["cardTop"] >= 0 and live["cardBottom"] <= live["vh"] and live["vis"] == "visible", live)

            page.wait_for_timeout(350)
            after = page.evaluate(LIVE_STATE)
            check(tag + ": 다음 프레임 뒤 .instant 해제", after["instant"] is False, after)
            check(tag + ": 350ms 뒤에도 quickInput 포커스 유지", after["active"] == "quickInput", after)

            page.keyboard.type("FAB 누르면 키보드가 바로 떠야 하는 아이디어")
            page.wait_for_timeout(150)
            check(tag + ": 입력한 글이 quickInput에 들어감",
                  page.evaluate("() => document.getElementById('quickInput').value").startswith("FAB 누르면"), None)
            page.keyboard.press("Enter")
            page.wait_for_timeout(500)
            st = page.evaluate(LIVE_STATE)
            check(tag + ": Enter 저장 후 모달 닫힘", not st["open"], st)
            check(tag + ": 저장 후 포커스가 프록시·입력칸에 남지 않음(키보드 내려감)",
                  st["active"] not in ("iosFocusProxy", "quickInput") and not st["proxyFocused"], st)
            n_ids = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items.length")
            check(tag + ": 저장 후 아이디어 4개(기존 3 + 새 1)", n_ids == 4, n_ids)
            check(tag + ": 프록시에 입력이 남지 않음", st["proxyText"] == "", st["proxyText"])

            page.click("#fabWrite")
            page.wait_for_timeout(250)
            page.click("#quickClose")
            page.wait_for_timeout(400)
            st = page.evaluate(LIVE_STATE)
            check(tag + ": 닫기 버튼 뒤에도 포커스가 남지 않음",
                  st["active"] not in ("iosFocusProxy", "quickInput"), st)

            # 새로고침 뒤 데이터 보존
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector("#fabWrite")
            page.wait_for_timeout(400)
            ids = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items.map(i => i.id)")
            check(tag + ": 새로고침 뒤 아이디어 4개 보존(기존 local1~3 포함)",
                  len(ids) == 4 and all(x in ids for x in ("local1", "local2", "local3")), ids)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e and "net::ERR_FAILED" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.screenshot(path=os.path.join(SHOTS, "%s_mobile_sync.png" % engine_name))

            # ───────── ② 대시보드 탭에서도 동기 오픈 ─────────
            page.click("#mainTabs button[data-view='dash']")
            page.wait_for_timeout(350)
            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag + " 대시보드")
            page.wait_for_timeout(300)
            page.close(); ctx.close()

            # ───────── ③ iOS visualViewport 시뮬레이션 ─────────
            vctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                       is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
            vctx.add_init_script(VV_SCRIPT)
            page = vctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            tag = engine_name + " iOS가시영역480"
            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag, extra="vv")
            check(tag + ": 카드가 키보드 위 가시영역(offsetTop 30 + 높이 480) 안에 있음",
                  bool(s) and s["cardTop"] >= 30 and s["cardBottom"] <= 510, s)
            page.wait_for_timeout(400)
            geo = page.evaluate("""() => {
                const ids = ['quickTitle','quickInput','quickAdd','quickSaveTop','quickClose','quickTypeChips'];
                const out = {};
                for (const id of ids) { const r = document.getElementById(id).getBoundingClientRect();
                    out[id] = [Math.round(r.top), Math.round(r.bottom)]; }
                return out;
            }""")
            ok = all(30 <= v[0] and v[1] <= 510 for v in geo.values())
            check(tag + ": 헤더·입력칸·분류·넣기·상단 ✓·닫기 모두 가시영역 안", ok, geo)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e and "net::ERR_FAILED" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.screenshot(path=os.path.join(SHOTS, "%s_ios480_sync.png" % engine_name))
            page.close(); vctx.close()

            # ───────── ④ 데스크톱 1280×800 ─────────
            dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1,
                                       locale="ko-KR", timezone_id="Asia/Seoul")
            page = dctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            prepare(page)
            tag = engine_name + " 데스크톱1280"
            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag)
            check(tag + ": 중앙 모달 — 좌우·위아래 모두 화면 안",
                  bool(s) and s["cardLeft"] >= 0 and s["cardRight"] <= s["vw"], s)
            page.keyboard.type("데스크톱 동기 오픈 확인")
            page.wait_for_timeout(150)
            check(tag + ": 입력이 quickInput으로 들어감",
                  page.evaluate("() => document.getElementById('quickInput').value") == "데스크톱 동기 오픈 확인", None)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e and "net::ERR_FAILED" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.close(); dctx.close()
            browser.close()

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
