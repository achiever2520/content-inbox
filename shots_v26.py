"""v26 채널 컬러 분리 — 모바일/데스크톱 화면 샷 (검수용).
실행: LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 projects/content-inbox/shots_v26.py [tag]
      CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/shots_v26.py live
"""
import http.server
import json
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = sys.argv[1] if len(sys.argv) > 1 else "v26"
OUT = "/workspace/downloads/content-inbox-v26" if TAG == "v26" else "/workspace/downloads/content-inbox-v26-shots-" + TAG
os.makedirs(OUT, exist_ok=True)
PORT = 8871
LIVE = bool(os.environ.get("CI_BASE"))
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/index.html" % PORT


def with_nogate(url):
    return url + ("&" if "?" in url else "?") + "nogate=1"


SESSION = {"access_token": "fake", "refresh_token": "fake", "expires_at": 4102444800,
           "user": {"id": "user-1", "email": "saeun@example.com", "aud": "authenticated"}}

STUB = """
window.__fakeSession = null;
window.supabase = {
  createClient: function () {
    function cur() { return window.__fakeSession || window.__bootSession || null; }
    return {
      auth: {
        getSession: function () { return Promise.resolve({ data: { session: cur() }, error: null }); },
        onAuthStateChange: function (cb) { window.__fakeAuthCb = cb; return { data: { subscription: { unsubscribe: function () {} } } }; },
        getUser: function () { var s = cur(); return Promise.resolve({ data: { user: s && s.user }, error: null }); },
        signInWithOAuth: function () { return Promise.resolve({ data: {}, error: null }); },
        signInWithPassword: function () { return Promise.resolve({ data: {}, error: null }); },
        signUp: function () { return Promise.resolve({ data: {}, error: null }); },
        signOut: function () { window.__fakeSession = null; return Promise.resolve({ error: null }); },
        updateUser: function () { return Promise.resolve({ data: { user: {} }, error: null }); }
      },
      from: function () {
        var q = { upsert: function () { return Promise.resolve({ error: { message: 'stub' } }); },
                  select: function () { return q; }, eq: function () { return q; },
                  maybeSingle: function () { return Promise.resolve({ data: null, error: { message: 'stub' } }); } };
        return q;
      }
    };
  }
};
"""

SEED = """(items) => {
  localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'',posts:[],at:0}, goals: {},
    items: items, marketingConsent: true, marketingConsentAt: '2026-12-01T00:00:00.000Z',
    email: 'saeun@example.com', tutorialDone: true
  }));
}"""


def it(i, ch, ty, due):
    return {"id": "p%d" % i, "text": "%s 아이디어 %d — 채널 색 구분 확인용" % (ch, i), "url": "",
            "type": ty, "due": due, "channel": ch, "star": False,
            "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "",
                      "draft": "", "plan": "", "hook": ""},
            "kw": [], "kwAuto": [], "bench": [], "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1}


ITEMS = [it(1, "스레드", "스토리찐팬형", "1일 내"),
         it(2, "인스타 스토리", "정보신뢰형", "3일 내"),
         it(3, "인스타 콘텐츠", "판매 전환형", "1일 내"),
         it(4, "유튜브 미드폼", "정보신뢰형", "3일 내")]


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def open_app(p):
    p.add_init_script(STUB)
    p.add_init_script("window.__bootSession = %s;" % json.dumps(SESSION))
    p.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
    p.goto(with_nogate(BASE), wait_until="domcontentloaded")
    p.wait_for_function("() => !!window.CI", timeout=15000)
    p.evaluate(SEED, ITEMS)
    p.reload(wait_until="domcontentloaded")
    p.wait_for_function("() => !!window.CI", timeout=15000)
    p.wait_for_selector("#viewInbox .card")
    p.wait_for_timeout(700)


def main():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--disable-dev-shm-usage"])
        # ── 모바일 390×844
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        open_app(p)
        p.screenshot(path=os.path.join(OUT, "mob_channels_v26.png"))                 # 채널 칩 4개 (한 화면)
        p.screenshot(path=os.path.join(OUT, "mob_channels_full_v26.png"), full_page=True)
        p.locator("#chGauge").scroll_into_view_if_needed()
        p.evaluate("""() => {
            const g = document.getElementById('chGauge');
            const r = g.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 150));
        }""")
        p.wait_for_timeout(400)
        p.screenshot(path=os.path.join(OUT, "mob_channels_gauge_v26.png"))           # 채널 게이지 4개
        # 상세 — 채널 칩 선택 상태
        p.locator("#viewInbox .card").nth(1).click()
        p.wait_for_selector("#detailModal.open")
        p.wait_for_timeout(600)
        p.screenshot(path=os.path.join(OUT, "mob_detail_chips.png"))
        ctx.close()

        # ── 데스크톱
        ctx = b.new_context(viewport={"width": 1280, "height": 950}, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        open_app(p)
        p.screenshot(path=os.path.join(OUT, "desktop_inbox.png"))
        p.evaluate("() => document.querySelector('#mainTabs button[data-view=\"dash\"]').click()")
        p.wait_for_timeout(700)
        p.screenshot(path=os.path.join(OUT, "desktop_dash.png"))
        ctx.close()
        b.close()
    if httpd:
        httpd.shutdown()
    print(OUT)


if __name__ == "__main__":
    main()
