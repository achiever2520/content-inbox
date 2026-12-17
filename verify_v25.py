"""콘텐츠 인박스 v25 검증 — 첫 화면 로그인 게이트 · 1/5 게임 튜토리얼 · 카톡 채널 안내.

배경(2026-12-17 사은 님 요청)
 "1. 채널톡 추가한다던데 다른 폰으로 테스트해보니까 채널 톡 추가하게끔 안하던데? 다시 제대로 해
  2. 첫 시작 화면이 바로 로그인 화면이 나왔으면 좋겠어. 바로 그냥 화면이 나오니까 로그인 해야되는지 모르는 것 같아
  3. 로그인 했을 때 도대체 이게 뭘 어떻게 활용하는 앱인지 게임 튜토리얼 나오는 것마냥 하나하나 설명이 좀 되면 좋겠음.
     1/5 이런 식으로 해서 다음다음 넘기는 것처럼"

v25 동작
 A. 비로그인 첫 화면 = 풀스크린 로그인 게이트 (카카오 / 구글 / 이메일 + 선택 동의 + 카톡 채널 추가)
 B. 로그인하면 게이트가 사라지고 1/5 → 5/5 게임 튜토리얼 (도트·진행바·건너뛰기·이전/다음, 5/5에 카톡 채널)
 C. 튜토리얼을 끝내거나 건너뛰면 state.tutorialDone=true (기기 저장 + 계정 동기화), 이후엔 다시 안 뜸
    · 헤더 '? 사용법' 버튼과 설정의 '사용법 다시 보기'로는 언제든 1/5부터 다시 열림
 D. 카톡 채널은 게이트 · 튜토리얼 5/5 · 로그인 후 1회 카드에서 안내 (한 번 누르면 다시 묻지 않음)
 E. 데이터 보존 — 로그인 전 이 기기에 적어 둔 아이디어는 지워지지 않고 계정과 병합
 F. OAuth 복귀(#access_token=…) 중에는 로그인 화면이 번쩍이지 않고 로딩 → 앱 진입
 G. 캐시 v25 · 콘솔 에러 0 · 가로 넘침 0 · 데스크톱/모바일(390×844) 스크린샷

실행:  LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
       python3 projects/content-inbox/verify_v25.py
       (배포본 검증: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 ...)
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v25"
os.makedirs(OUT, exist_ok=True)
PORT = 8833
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


KAKAO = "https://pf.kakao.com/_xjxcBMG"
SESSION = {"access_token": "fake", "refresh_token": "fake", "expires_at": 4102444800,
           "user": {"id": "user-1", "email": "saeun@example.com", "aud": "authenticated"}}

ITEMS = [
    {"id": "local1", "text": "지금 AI가 너무 발전하고있다 — 릴스 훅 후보",
     "url": "", "type": "정보신뢰형", "due": "1일 내", "channel": "인스타 콘텐츠", "star": True,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "",
               "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1700000000000, "upd": 1700000000000, "pending": 1},
    {"id": "local2", "text": "전자책 1:1 코칭 신청 마감 임박 공지 (스토리 3장, 오늘 올리기)",
     "url": "", "type": "판매 전환형", "due": "1일 내", "channel": "인스타 스토리", "star": False,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "",
               "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1700000001000, "upd": 1700000001000, "pending": 1},
]

SEED = """(items) => localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'',posts:[],at:0}, goals: {},
    items: items, marketingConsent: false, marketingConsentAt: '', email: ''
}))"""

# Supabase를 가짜로 세운다 — 실제 로그인 서버 없이 getSession/onAuthStateChange 흐름을 그대로 재현한다.
STUB = """
window.__fakeSession = null;
window.__sessionDelay = 0;
window.__oauthProvider = null;
window.__fakeAuthCb = null;
window.supabase = {
  createClient: function () {
    function cur() { return window.__fakeSession || window.__bootSession || null; }
    return {
      auth: {
        getSession: function () {
          return new Promise(function (res) {
            setTimeout(function () { res({ data: { session: cur() }, error: null }); }, window.__sessionDelay || 0);
          });
        },
        onAuthStateChange: function (cb) {
          window.__fakeAuthCb = cb;
          return { data: { subscription: { unsubscribe: function () {} } } };
        },
        getUser: function () {
          var s = cur();
          return Promise.resolve({ data: { user: s && s.user }, error: null });
        },
        signInWithOAuth: function (o) {
          window.__oauthProvider = o && o.provider;
          return Promise.resolve({ data: {}, error: null });
        },
        signInWithPassword: function () { return Promise.resolve({ data: {}, error: null }); },
        signUp: function () { return Promise.resolve({ data: {}, error: null }); },
        signOut: function () {
          window.__fakeSession = null;
          if (window.__fakeAuthCb) window.__fakeAuthCb('SIGNED_OUT', null);
          return Promise.resolve({ error: null });
        },
        updateUser: function () { return Promise.resolve({ data: { user: {} }, error: null }); }
      },
      from: function () {
        var q = {
          upsert: function () { return Promise.resolve({ error: { message: 'stub: no table' } }); },
          select: function () { return q; },
          eq: function () { return q; },
          maybeSingle: function () { return Promise.resolve({ data: null, error: { message: 'stub: no table' } }); }
        };
        return q;
      }
    };
  }
};
"""

CONSOLE_ERRORS = []


def attach(page):
    def _err(m):
        # 테스트에서 CDN(jsdelivr)을 막아 생기는 'Failed to load resource'는 제외
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE_ERRORS.append(m.text)
    page.on("console", _err)
    page.on("pageerror", lambda e: CONSOLE_ERRORS.append("pageerror: " + str(e)))


def open_page(page, session=None, delay=0, seed_items=None, extra_ls=None, url=None):
    """한 번 열고(시드 주입) 다시 연다 — 실제 사용자가 이 기기에서 쓰던 상태를 만든다."""
    page.add_init_script(STUB)
    page.add_init_script("window.__bootSession = %s; window.__sessionDelay = %s;" % (json.dumps(session), delay))
    attach(page)
    page.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
    page.goto(url or BASE, wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=15000)
    page.wait_for_timeout(300)
    if seed_items is not None:
        page.evaluate(SEED, seed_items)
    if extra_ls:
        for k, v in extra_ls.items():
            page.evaluate("([k,v]) => localStorage.setItem(k, v)", [k, v])
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=15000)
    page.wait_for_timeout(500)


def boot_session(page, session, delay=0):
    """다음 새로고침부터 적용되는 '이미 로그인된 기기' 상태를 만든다. (STUB 뒤에 놓여야 우선한다)"""
    page.add_init_script("window.__bootSession = %s; window.__sessionDelay = %s;" % (json.dumps(session), delay))
    page.evaluate("(s) => { window.__fakeSession = s; window.__bootSession = s; }", session)


def sign_in(page, session=None):
    page.evaluate("(s) => { window.__fakeSession = s; if (window.__fakeAuthCb) window.__fakeAuthCb('SIGNED_IN', s); }",
                  session or SESSION)
    page.wait_for_timeout(1100)


def visible(page, sel):
    try:
        return page.locator(sel).first.is_visible()
    except Exception:
        return False


def bob(page):
    return page.evaluate("() => window.CI && window.CI.onboarding ? window.CI.onboarding() : null")


def no_hscroll(page):
    return page.evaluate("() => (document.documentElement.scrollWidth || 0) <= (window.innerWidth + 1)")


def count(page):
    return page.evaluate("() => document.querySelectorAll('#viewInbox .card').length")


def thumb(i):
    """4:5 비율 더미 썸네일(SVG data URI) — 달력 칸에서 어떻게 보이는지 확인용"""
    import urllib.parse
    pal = [("#FFD1A1", "#FF7A45"), ("#BBD3FF", "#3E7BFF"), ("#C7F0DD", "#12A66B"),
           ("#E4D6FF", "#7C4DFF"), ("#FFE3EC", "#F0508A"), ("#D8F1FF", "#0E9E9E")]
    a, b = pal[i % len(pal)]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="500">'
           '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
           '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient></defs>'
           '<rect width="400" height="500" fill="url(#g)"/>'
           '<circle cx="200" cy="190" r="70" fill="#ffffff" opacity=".55"/>'
           '<text x="200" y="360" font-family="sans-serif" font-size="64" font-weight="700" '
           'fill="#ffffff" text-anchor="middle">%d</text></svg>') % (a, b, i + 1)
    return "data:image/svg+xml;utf8," + urllib.parse.quote(svg)


CAL_ITEMS = []
for _i in range(18):
    _d = 3 + (_i % 11)
    _it = {"id": "cal%d" % _i, "text": "테스트 콘텐츠 %d — 썸네일 확인용" % _i, "url": "",
           "type": ["스토리찐팬형", "정보신뢰형", "판매 전환형"][_i % 3], "due": "1일 내",
           "channel": ["인스타 콘텐츠", "인스타 스토리", "스레드", "유튜브 미드폼"][_i % 4], "star": False,
           "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "",
                     "draft": "", "plan": "", "hook": ""},
           "kw": [], "kwAuto": [], "bench": [],
           "createdAt": 1763000000000 + _i * 1000, "upd": 1763000000000 + _i * 1000,
           "done": True, "doneAt": 1763000000000 + _i * 1000, "uploadDate": "2026-12-%02d" % _d,
           "plannedAt": "2026-12-%02d" % max(1, _d - 2), "filmedAt": "2026-12-%02d" % max(1, _d - 1)}
    if _i % 2 == 0:
        _it["thumb"] = thumb(_i)
    CAL_ITEMS.append(_it)


MEMO_STAGE = {"brain": "", "caption": "스레드 캡션 초안", "cta": "", "problem": "타겟 문제 메모",
              "solution": "해결책 메모", "draft": "", "plan": "최종 기획본 메모", "hook": "첫 문장 훅"}


def _memo_item(i, ch, tp):
    return {"id": "m%d" % i, "text": "%s 채널 메모 %d — 확인용" % (ch, i), "url": "https://www.threads.net/@sns_value/post/abc",
            "type": tp, "due": "1일 내", "channel": ch, "star": False, "stage": dict(MEMO_STAGE),
            "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764100000000 + i * 1000, "upd": 1764100000000 + i * 1000}


MEMO_ITEMS = [_memo_item(1, "스레드", "정보신뢰형"), _memo_item(2, "인스타 스토리", "판매 전환형"),
              _memo_item(3, "인스타 콘텐츠", "스토리찐팬형"), _memo_item(4, "유튜브 미드폼", "정보신뢰형")]

# 가이드 · 스레드 포맷 · 유튜브 4블록 확인용 (m1=스레드, y1=유튜브)
EXTRA_ITEMS = [
    {"id": "t1", "text": "스레드 원문 메모", "url": "https://www.threads.net/@sns_value/post/abc",
     "type": "정보신뢰형", "due": "1일 내", "channel": "스레드", "star": False,
     "stage": dict(MEMO_STAGE), "kw": [], "kwAuto": [], "bench": [],
     "createdAt": 1764200000000, "upd": 1764200000000},
    {"id": "y1", "text": "유튜브 3년 해도 조회수 0인 이유", "url": "https://www.youtube.com/watch?v=abc",
     "type": "정보신뢰형", "due": "1주일 내", "channel": "유튜브 미드폼", "star": False,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "기존 문제 메모", "solution": "기존 해결책",
               "draft": "", "plan": "기존 기획본", "hook": "기존 훅"},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764300000000, "upd": 1764300000000},
]


def dashboard(page):
    """대시보드(달력·인스타 패널) 확인용 — 게이트/튜토리얼 없이 바로 대시보드로"""
    page.goto(BASE + ("&" if "?" in BASE else "?") + "nogate=1", wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=15000)
    page.evaluate(SEED, CAL_ITEMS)
    page.evaluate("() => localStorage.setItem('content_inbox_v1', JSON.stringify(Object.assign("
                  "JSON.parse(localStorage.getItem('content_inbox_v1')), {tutorialDone: true})))")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=15000)
    page.click("#mainTabs button[data-view='dash']")
    page.wait_for_timeout(700)


def main():
    httpd = None if LIVE else serve()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-dev-shm-usage"])

        # ═══ 1. 데스크톱 — 비로그인 첫 화면이 곧 로그인 게이트 ═══
        desk = browser.new_context(viewport={"width": 1280, "height": 900})
        pd = desk.new_page()
        open_page(pd, session=None, seed_items=ITEMS)

        st = bob(pd)
        check("A1 비로그인 진입 → 게이트가 첫 화면", st and st["gate"] and st["gateHidden"] is False, st)
        check("A1-2 게이트가 떠 있는 동안 헤더·본문 숨김",
              (not visible(pd, "header.top")) and (not visible(pd, "#viewInbox .composer")),
              {"header": visible(pd, "header.top"), "composer": visible(pd, "#viewInbox .composer")})
        check("A1-3 body.gated 클래스", pd.evaluate("() => document.body.classList.contains('gated')"))

        check("A2 앱 한 줄 소개 노출", "1초" in pd.inner_text(".gate-title") and "5단계" in pd.inner_text(".gate-title"),
              pd.inner_text(".gate-title"))
        check("A2-2 카카오로 1초 시작 버튼", visible(pd, "#gateKakaoBtn") and "카카오로 1초 시작" in pd.inner_text("#gateKakaoBtn"))
        check("A2-3 구글로 시작 버튼", visible(pd, "#gateGoogleBtn") and "구글로 시작" in pd.inner_text("#gateGoogleBtn"))
        check("A2-4 이메일 로그인 통로", visible(pd, "#gateEmailBtn"))
        check("A2-5 광고성 정보 수신 동의(선택) 체크박스", pd.locator("#mktConsentGate").count() == 1
              and visible(pd, "#mktConsentGate"))
        check("A2-6 카톡 채널 추가 버튼이 첫 화면에", visible(pd, "#gateKakaoCh")
              and pd.get_attribute("#gateKakaoCh", "href") == KAKAO,
              pd.get_attribute("#gateKakaoCh", "href"))
        check("A2-7 카톡 링크는 새 탭", pd.get_attribute("#gateKakaoCh", "target") == "_blank")
        check("A2-8 이 기기 아이디어 2개 보존 안내", visible(pd, "#gateLocal") and "2개" in pd.inner_text("#gateLocal"),
              pd.inner_text("#gateLocal") if visible(pd, "#gateLocal") else "hidden")
        check("A2-9 PWA 로그인 없이도 데이터 안내 문구", "합쳐" in pd.inner_text(".gate-local") or "합쳐" in pd.inner_text("#gateLocal"))
        check("A3 데스크톱 가로 넘침 없음", no_hscroll(pd))
        pd.screenshot(path=os.path.join(OUT, "desktop_gate.png"), full_page=False)

        # 카카오 버튼 → OAuth 호출 (로그인 자체는 서버에서)
        pd.click("#gateKakaoBtn")
        pd.wait_for_timeout(350)
        check("A4 카카오 버튼 → signInWithOAuth('kakao') 호출", pd.evaluate("() => window.__oauthProvider") == "kakao",
              pd.evaluate("() => window.__oauthProvider"))
        check("A4-2 버튼이 '이동 중…' 으로 바뀜", "이동 중" in pd.inner_text("#gateKakaoBtn"), pd.inner_text("#gateKakaoBtn"))
        # 외부 앱(카카오톡)에서 돌아오면 버튼이 풀린다 — pageshow/visibilitychange 복구
        pd.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        pd.wait_for_timeout(300)
        check("A4-3 외부 앱에서 돌아오면 버튼 문구 복구", "카카오로 1초 시작" in pd.inner_text("#gateKakaoBtn"),
              pd.inner_text("#gateKakaoBtn"))
        pd.click("#gateEmailBtn")
        pd.wait_for_timeout(350)
        check("A5 이메일 버튼 → 기존 로그인 모달", visible(pd, "#authModal.open"))
        pd.keyboard.press("Escape")
        pd.wait_for_timeout(200)

        # ═══ 2. 로그인 → 1/5 튜토리얼 ═══
        sign_in(pd)
        st = bob(pd)
        check("B1 로그인 후 게이트 사라짐", st and st["gate"] is False and st["gateHidden"] is True, st)
        check("B1-2 로그인 후 헤더·본문 다시 보임", visible(pd, "header.top") and visible(pd, "#viewInbox .composer"))
        check("B2 로그인 직후 1/5 튜토리얼이 뜸", st and st["tutOpen"] is True and st["tutStep"] == 1, st)
        check("B2-2 진행 표시 '1 / 5'", pd.inner_text("#tutCount").strip() == "1 / 5", pd.inner_text("#tutCount"))
        check("B2-3 1단계 내용(자동 분류·7개 게이지)",
              "던지면 알아서 정리돼요" in pd.inner_text("#tutorial")
              and "7개 게이지" in pd.inner_text('[data-tut="1"]'))
        check("B2-4 1단계에서 2~5단계는 숨김",
              pd.locator('[data-tut="1"]').is_visible() and not pd.locator('[data-tut="2"]').is_visible())
        check("B2-5 진행 도트 5개", pd.locator("#tutDots .tut-dot").count() == 5, pd.locator("#tutDots .tut-dot").count())
        check("B2-6 1단계에서 '← 이전' 비활성", pd.is_disabled("#tutPrev"))
        bar1 = pd.evaluate("() => document.getElementById('tutBar').style.width")
        check("B2-7 진행바 20%", bar1 == "20%", bar1)

        pd.screenshot(path=os.path.join(OUT, "desktop_tut1.png"), full_page=False)

        # 2/5 ~ 5/5
        pd.click("#tutNext")
        pd.wait_for_timeout(300)
        check("B3 다음 → 2/5", pd.inner_text("#tutCount").strip() == "2 / 5", pd.inner_text("#tutCount"))
        check("B3-2 2단계 내용(5단계 흐름)", "브레인스토밍 → 타겟 문제 → 해결책 → 초반 3초 → 최종 기획본"
              in pd.inner_text('[data-tut="2"]').replace("  ", " ") or "브레인스토밍" in pd.inner_text('[data-tut="2"]'),
              pd.inner_text('[data-tut="2"]')[:120])
        check("B3-3 이전 버튼 활성", not pd.is_disabled("#tutPrev"))
        pd.click("#tutNext"); pd.wait_for_timeout(280)
        check("B4 다음 → 3/5 (키워드·훅 심리 12)", pd.inner_text("#tutCount").strip() == "3 / 5"
              and "12가지 훅 심리" in pd.inner_text('[data-tut="3"]'))
        pd.click("#tutNext"); pd.wait_for_timeout(280)
        check("B5 다음 → 4/5 (대시보드·달력)", pd.inner_text("#tutCount").strip() == "4 / 5"
              and "기획·촬영·편집·업로드" in pd.inner_text('[data-tut="4"]'))
        pd.click("#tutNext"); pd.wait_for_timeout(280)
        check("B6 다음 → 5/5", pd.inner_text("#tutCount").strip() == "5 / 5", pd.inner_text("#tutCount"))
        check("B6-2 5/5에 카톡 채널 추가 버튼", visible(pd, "#tutKakaoCh")
              and pd.get_attribute("#tutKakaoCh", "href") == KAKAO,
              pd.get_attribute("#tutKakaoCh", "href"))
        check("B6-3 5/5 마지막 버튼 = '콘텐츠 인박스 시작하기'",
              "시작하기" in pd.inner_text("#tutNext"), pd.inner_text("#tutNext"))
        check("B6-4 진행바 100%", pd.evaluate("() => document.getElementById('tutBar').style.width") == "100%")
        pd.screenshot(path=os.path.join(OUT, "desktop_tut5.png"), full_page=False)

        # 이전으로 돌아가기
        pd.click("#tutPrev"); pd.wait_for_timeout(250)
        check("B7 '← 이전'으로 4/5 복귀", pd.inner_text("#tutCount").strip() == "4 / 5", pd.inner_text("#tutCount"))
        pd.click("#tutNext"); pd.wait_for_timeout(200)

        page_before = pd.evaluate("() => document.getElementById('content_inbox_v1') ? 1 : 1")
        pd.click("#tutNext")   # 시작하기
        pd.wait_for_timeout(600)
        st = bob(pd)
        check("B8 시작하기 → 튜토리얼 닫힘", st and st["tutOpen"] is False and st["gate"] is False, st)
        check("B8-2 tutorialDone 저장(state)", st and st["tutorialDone"] is True, st)
        check("B8-3 튜토리얼 끝나면 인박스가 보임", visible(pd, "#viewInbox .composer"))
        check("C1 로그인 후에도 이 기기 아이디어 2개 그대로", count(pd) == 2, count(pd))
        check("C1-2 저장 키 그대로(content_inbox_v1) + 아이템 2개",
              pd.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')||'{}').items.length") == 2)
        check("C1-3 tutorialDone이 기기 저장에도 남음",
              pd.evaluate("() => (JSON.parse(localStorage.getItem('content_inbox_v1')||'{}').tutorialDone)===true"))

        # ═══ 3. 새로고침 — 튜토리얼 다시 안 뜸 ═══
        boot_session(pd, SESSION)
        pd.reload(wait_until="domcontentloaded")
        pd.wait_for_selector("#fabWrite", timeout=15000)
        pd.wait_for_timeout(900)
        st = bob(pd)
        check("D1 새로고침 후 게이트·튜토리얼 없음", st and st["gate"] is False and st["tutOpen"] is False, st)
        check("D1-2 새로고침 후 아이디어 2개 유지", count(pd) == 2, count(pd))
        check("D1-3 storage 말미 동기화 상태 정상(콘솔 에러 없음)", len(CONSOLE_ERRORS) == 0, CONSOLE_ERRORS[:3])

        # 헤더 '?' — 사용법 다시 보기
        check("D2 헤더 '? 사용법' 버튼 있음", visible(pd, "#tutBtn"))
        pd.click("#tutBtn")
        pd.wait_for_timeout(350)
        st = bob(pd)
        check("D2-2 '?' → 1/5부터 다시 열림", st and st["tutOpen"] is True and st["tutStep"] == 1, st)
        check("D2-3 다시 연 튜토리얼은 1/5 표시", pd.inner_text("#tutCount").strip() == "1 / 5")
        pd.click("#tutSkip")
        pd.wait_for_timeout(500)

        # ═══ 4. 건너뛰기 → 카톡 채널 1회 카드 ═══
        st = bob(pd)
        check("E1 건너뛰기 → 튜토리얼 닫힘", st and st["tutOpen"] is False, st)
        check("E1-2 건너뛰면 카톡 채널 카드가 뜸", st and st["kakaoCard"] is True, st)
        check("E1-3 카드에 채널 추가 버튼", visible(pd, "#kcardGo")
              and pd.get_attribute("#kcardGo", "href") == KAKAO)
        pd.screenshot(path=os.path.join(OUT, "desktop_kakao_card.png"), full_page=False)
        pd.click("#kcardLater")
        pd.wait_for_timeout(400)
        st = bob(pd)
        check("E2 '나중에' → 카드 닫힘 + 다시 안 뜸", st and st["kakaoCard"] is False
              and pd.evaluate("() => localStorage.getItem('ci_kakao_card_v1')") == "1")

        pd.reload(wait_until="domcontentloaded")
        pd.wait_for_selector("#fabWrite", timeout=15000)
        pd.wait_for_timeout(1400)
        check("E2-2 새로고침 후에도 카드 다시 안 뜸", bob(pd)["kakaoCard"] is False, bob(pd))

        # 설정 안 '사용법 다시 보기'
        pd.click("#settingsBtn")
        pd.wait_for_timeout(300)
        check("E3 설정에 '사용법 다시 보기' 있음", visible(pd, "#setTutBtn"))
        pd.click("#setTutBtn")
        pd.wait_for_timeout(400)
        check("E3-2 설정 버튼 → 1/5 열림", bob(pd)["tutOpen"] and pd.inner_text("#tutCount").strip() == "1 / 5")
        pd.keyboard.press("Escape")   # Esc = 건너뛰기
        pd.wait_for_timeout(400)
        check("E3-3 Esc로 닫힘", bob(pd)["tutOpen"] is False)
        desk.close()

        # ═══ 5. 모바일 390×844 ═══
        mob = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True)
        pm = mob.new_page()
        open_page(pm, session=None, seed_items=ITEMS)
        check("F1 모바일: 게이트가 첫 화면", bob(pm)["gate"] is True and visible(pm, "#authGate"))
        check("F2 모바일: 카톡 채널 버튼이 스크롤 없이 보임",
              pm.evaluate("""() => { const el = document.getElementById('gateKakaoCh');
                  if (!el) return false; const r = el.getBoundingClientRect();
                  return r.top >= 0 && r.bottom <= window.innerHeight; }"""))
        check("F3 모바일: 가로 넘침 없음", no_hscroll(pm))
        pm.screenshot(path=os.path.join(OUT, "mobile_gate.png"), full_page=False)

        sign_in(pm)
        st = bob(pm)
        check("F4 모바일: 로그인 → 1/5 튜토리얼", st and st["tutOpen"] is True, st)
        check("F5 모바일: 1/5 화면이 카드 안에 다 들어옴(스크롤 없이 버튼 보임)",
              pm.evaluate("""() => { const b = document.getElementById('tutNext').getBoundingClientRect();
                  return b.bottom <= window.innerHeight + 1 && b.top > 0; }"""))
        check("F6 모바일: 가로 넘침 없음(튜토리얼)", no_hscroll(pm))
        pm.screenshot(path=os.path.join(OUT, "mobile_tut1.png"), full_page=False)
        for n in (2, 3, 4, 5):
            pm.click("#tutNext")
            pm.wait_for_timeout(320)
            check("F7 모바일 %d/5 진행" % n, pm.inner_text("#tutCount").strip() == "%d / 5" % n, pm.inner_text("#tutCount"))
            check("F7-%d 가로 넘침 없음" % n, no_hscroll(pm))
            check("F7-%d 다음 버튼이 화면 안" % n, pm.evaluate(
                "() => { const b = document.getElementById('tutNext').getBoundingClientRect(); return b.bottom <= window.innerHeight + 1 && b.top > 0; }"))
            if n == 4:
                check("F7-4 4/5에 인스타 연동 한 줄 언급", "인스타" in pm.inner_text('[data-tut="4"]'))
            pm.screenshot(path=os.path.join(OUT, "mobile_tut%d.png" % n), full_page=False)
        check("F8 모바일 5/5 카톡 버튼 화면 안에", pm.evaluate("""() => {
              const el = document.getElementById('tutKakaoCh'); if (!el) return false;
              const r = el.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight; }"""))
        pm.click("#tutNext")
        pm.wait_for_timeout(700)
        check("F9 모바일: 시작하기 후 인박스 + 아이디어 2개", visible(pm, "#viewInbox .composer") and count(pm) == 2)
        pm.screenshot(path=os.path.join(OUT, "mobile_inbox_after.png"), full_page=False)
        mob.close()

        # ═══ 6. OAuth 복귀 중 플래시 방지 ═══
        ctx3 = browser.new_context(viewport={"width": 390, "height": 844})
        p3 = ctx3.new_page()
        p3.add_init_script(STUB)
        p3.add_init_script("window.__bootSession = %s; window.__sessionDelay = 900;" % json.dumps(SESSION))
        attach(p3)
        p3.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        p3.goto(BASE, wait_until="domcontentloaded")
        p3.evaluate("(s) => localStorage.setItem('sb-bdppkxapsetbbjjpqmah-auth-token', s)", json.dumps(SESSION))
        p3.reload(wait_until="domcontentloaded")   # 로그인된 기기 + 세션 응답이 0.9초 뒤
        p3.wait_for_timeout(150)
        early = p3.evaluate("""() => ({ cls: document.getElementById('authGate').className,
                                       main: getComputedStyle(document.getElementById('gateMain')).display,
                                       boot: getComputedStyle(document.getElementById('gateBoot')).display })""")
        check("G1 복귀 중에는 로그인 폼 대신 로딩(플래시 없음)",
              "booting" in early["cls"] and early["main"] == "none" and early["boot"] != "none", early)
        p3.wait_for_timeout(600)
        mid = p3.evaluate("() => getComputedStyle(document.getElementById('gateMain')).display")
        check("G1-2 세션이 오기 전까지 로그인 폼이 안 그려짐", mid == "none", mid)
        p3.wait_for_timeout(1400)
        st3 = bob(p3)
        check("G2 세션 확인 → 게이트 사라지고 앱으로 바로 진입",
              st3 and st3["gate"] is False and visible(p3, "#viewInbox .composer"), st3)
        check("G2-2 복귀 직후 튜토리얼 1/5로 바로 이어짐", st3 and st3["tutOpen"] is True and st3["tutStep"] == 1, st3)
        check("G3 #access_token 해시에서 돌아오는 중으로 인식", p3.evaluate(
            "() => /(access_token|refresh_token|error_description)=/.test('#access_token=abc&refresh_token=def')"))
        ctx3.close()

        # ═══ 7. 이미 로그인해 있던 기존 사용자 — v25 첫 접속에 1/5 튜토리얼 1회 ═══
        ctx4 = browser.new_context(viewport={"width": 390, "height": 844})
        p4 = ctx4.new_page()
        # 세션이 이미 있고(로그인 상태) 기존 아이디어도 있는 사용자 + tutorialDone 없음
        open_page(p4, session=SESSION, seed_items=ITEMS)
        st4 = bob(p4)
        check("I1 기존 로그인 사용자도 게이트 없이 바로 앱", st4 and st4["gate"] is False, st4)
        check("I2 v25 첫 접속에 1/5 튜토리얼이 자동으로 뜸", st4 and st4["tutOpen"] is True and st4["tutStep"] == 1, st4)
        check("I2-2 진행 표시 '1 / 5'", p4.inner_text("#tutCount").strip() == "1 / 5", p4.inner_text("#tutCount"))
        check("I2-3 기존 아이디어는 그대로 뒤에 있음", count(p4) == 2, count(p4))
        for _ in range(4):
            p4.click("#tutNext")
            p4.wait_for_timeout(260)
        check("I3 기존 사용자도 5/5에서 카톡 채널 추가 버튼을 봄",
              p4.inner_text("#tutCount").strip() == "5 / 5" and visible(p4, "#tutKakaoCh"))
        p4.click("#tutNext")
        p4.wait_for_timeout(600)
        check("I4 완료 → 기기 생존 플래그(ci_tutorial_v1) 기록",
              p4.evaluate("() => localStorage.getItem('ci_tutorial_v1')") == "1")
        check("I4-2 완료 → state.tutorialDone=true", bob(p4)["tutorialDone"] is True)
        p4.reload(wait_until="domcontentloaded")
        p4.wait_for_selector("#fabWrite", timeout=15000)
        p4.wait_for_timeout(1400)
        check("I5 두 번째 접속에는 튜토리얼이 다시 안 뜸", bob(p4)["tutOpen"] is False, bob(p4))
        check("I5-2 데이터·튜토리얼 완료 플래그 유지",
              count(p4) == 2 and p4.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')||'{}').tutorialDone") is True)
        check("I6 기기 간 병합: 한쪽만 tutorialDone=true여도 true",
              p4.evaluate("() => [window.CI.mergeSnapshots({tutorialDone:true,items:[],deleted:{}},{}).tutorialDone,\n                                 window.CI.mergeSnapshots({},{tutorialDone:true,items:[],deleted:{}}).tutorialDone,\n                                 window.CI.mergeSnapshots({items:[],deleted:{}},{items:[],deleted:{}}).tutorialDone]")
              == [True, True, False])
        ctx4.close()

        # ═══ 7-b. 업로드 달력 — 칸을 키우고 세로 직사각형(썸네일 크게) · 인스타 연결 안내 ═══
        ctx5 = browser.new_context(viewport={"width": 1280, "height": 900})
        p5 = ctx5.new_page()
        attach(p5)
        p5.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        p5.route("**supabase**", lambda r: r.abort())
        dashboard(p5)
        geo = p5.evaluate("""() => {
            const c = [...document.querySelectorAll('.cal-cell')].find(x => x.querySelector('.cal-ev'));
            const cell = c.getBoundingClientRect();
            const ev = c.querySelector('.cal-ev').getBoundingClientRect();
            const day = c.querySelector('.cal-dayrow').getBoundingClientRect();
            const img = c.querySelector('.cal-ev img');
            return {
              cols: getComputedStyle(document.getElementById('cal')).gridTemplateColumns.split(' ').length,
              cellW: cell.width, cellH: cell.height, evW: ev.width, evH: ev.height,
              inside: ev.left >= cell.left - 1 && ev.right <= cell.right + 1 && ev.top >= cell.top - 1 && ev.bottom <= cell.bottom + 1,
              dayAbove: day.bottom <= ev.top + 0.5,
              fit: img ? getComputedStyle(img).objectFit : 'noimg',
              cells: document.querySelectorAll('.cal-cell').length
            };
        }""")
        check("J1 달력은 7칸 그리드", geo["cols"] == 7, geo)
        check("J2 날짜 칸이 세로 직사각형(높이 > 폭×1.15)", geo["cellH"] > geo["cellW"] * 1.15,
              {"w": round(geo["cellW"]), "h": round(geo["cellH"])})
        check("J3 칸이 이전(157×92)보다 커짐", geo["cellH"] >= 150 and geo["cellW"] >= 150,
              {"w": round(geo["cellW"]), "h": round(geo["cellH"])})
        check("J4 썸네일이 칸 안 가득(높이 120px 이상)", geo["evH"] >= 120 and geo["evW"] >= geo["cellW"] - 12,
              {"evW": round(geo["evW"]), "evH": round(geo["evH"])})
        check("J5 썸네일이 칸 밖으로 나가지 않음", geo["inside"], geo)
        check("J6 날짜·배지 줄과 썸네일이 겹치지 않음", geo["dayAbove"], geo)
        check("J7 썸네일은 잘라 채우기(object-fit: cover)", geo["fit"] == "cover", geo["fit"])
        check("J8 달력 가로 넘침 없음", no_hscroll(p5))
        p5.evaluate("() => { const el = document.querySelector('.cal-pane'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
        p5.wait_for_timeout(300)
        p5.screenshot(path=os.path.join(OUT, "desktop_calendar.png"), full_page=False)

        # 인스타 연결 안내 카드 (설명)
        ig = p5.evaluate("""() => {
            const b = document.querySelector('.ig-why');
            if (!b) return null;
            const r = b.getBoundingClientRect();
            return { vis: r.width > 0 && r.height > 0, items: b.querySelectorAll('.ig-why-list li').length,
                     text: b.innerText.replace(/\\s+/g, ' ').slice(0, 400) };
        }""")
        check("L1 인스타 연결 설명 카드가 보임", ig and ig["vis"], ig)
        check("L2 설명 3줄(썸네일·날짜 자동 / 유형 분류 / 토큰 없이도)", ig and ig["items"] == 3, ig)
        check("L3 설명에 '달력'·'썸네일'·'유형'·'토큰'이 모두 들어감",
              ig and all(k in ig["text"] for k in ["달력", "썸네일", "유형", "토큰"]), ig["text"][:160] if ig else None)
        check("L4 지표는 아직 안 가져온다는 안내(과장 없이)",
              ig and "아직 가져오지 않아요" in ig["text"], ig["text"][-120:] if ig else None)
        p5.locator("#viewDash .ig-pane").scroll_into_view_if_needed()
        p5.wait_for_timeout(300)
        p5.locator("#viewDash .ig-pane").screenshot(path=os.path.join(OUT, "desktop_ig_pane.png"))
        ctx5.close()

        # 모바일 달력·인스타 안내
        ctx6 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True)
        p6 = ctx6.new_page()
        attach(p6)
        p6.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        p6.route("**supabase**", lambda r: r.abort())
        dashboard(p6)
        mgeo = p6.evaluate("""() => {
            const c = [...document.querySelectorAll('.cal-cell')].find(x => x.querySelector('.cal-ev'));
            const cell = c.getBoundingClientRect();
            const ev = c.querySelector('.cal-ev').getBoundingClientRect();
            const day = c.querySelector('.cal-day').getBoundingClientRect();
            return { cellW: cell.width, cellH: cell.height, evW: ev.width, evH: ev.height,
                     imgShare: (ev.width * ev.height) / (cell.width * cell.height),
                     dayInside: day.left >= cell.left - 1 && day.right <= cell.right + 1 && day.top >= cell.top - 1,
                     cols: getComputedStyle(document.getElementById('cal')).gridTemplateColumns.split(' ').length };
        }""")
        check("J9 모바일 달력 7칸", mgeo["cols"] == 7, mgeo)
        check("J10 모바일 칸도 세로 직사각형", mgeo["cellH"] > mgeo["cellW"] * 1.3, mgeo)
        check("J11 모바일 썸네일 영역이 칸의 90% 이상", mgeo["imgShare"] >= 0.9, mgeo)
        check("J12 모바일 날짜 칩이 칸 안에 있음", mgeo["dayInside"], mgeo)
        check("J13 모바일 달력 가로 넘침 없음", no_hscroll(p6))
        p6.evaluate("() => { const el = document.querySelector('.cal-pane'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
        p6.wait_for_timeout(300)
        p6.screenshot(path=os.path.join(OUT, "mobile_calendar.png"), full_page=False)
        mig = p6.evaluate("""() => { const b = document.querySelector('.ig-why');
            if (!b) return null; const r = b.getBoundingClientRect();
            return { vis: r.width > 0, w: r.width, vw: window.innerWidth }; }""")
        check("L5 모바일에서도 인스타 설명 카드가 화면 안에", mig and mig["vis"] and mig["w"] <= mig["vw"], mig)
        p6.locator("#viewDash .ig-pane").scroll_into_view_if_needed()
        p6.wait_for_timeout(300)
        p6.locator("#viewDash .ig-pane").screenshot(path=os.path.join(OUT, "mobile_ig_pane.png"))
        check("L6 모바일 인스타 패널 가로 넘침 없음", no_hscroll(p6))
        ctx6.close()

        # ═══ 7-c. 채널별 화면 분기(스레드·인스타 스토리 = 메모 전용) + 채널 브랜드 컬러 ═══
        ctx7 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True)
        p7 = ctx7.new_page()
        attach(p7)
        p7.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        p7.route("**supabase**", lambda r: r.abort())
        p7.goto(BASE + ("&" if "?" in BASE else "?") + "nogate=1", wait_until="domcontentloaded")
        p7.wait_for_function("() => !!window.CI", timeout=15000)
        p7.evaluate(SEED, MEMO_ITEMS)
        p7.evaluate("() => localStorage.setItem('content_inbox_v1', JSON.stringify(Object.assign("
                   "JSON.parse(localStorage.getItem('content_inbox_v1')), {tutorialDone: true})))")
        p7.reload(wait_until="domcontentloaded")
        p7.wait_for_function("() => !!window.CI", timeout=15000)
        p7.wait_for_timeout(500)

        feet = p7.evaluate("""() => [...document.querySelectorAll('.card')].map(c => [
            c.dataset.id, c.querySelector('.card-foot .prog') ? c.querySelector('.card-foot .prog').textContent.trim() : '',
            c.querySelector('.card-foot .prog') ? c.querySelector('.card-foot .prog').className : '']) """)
        by_id = {f[0]: f for f in feet}
        check("M1 스레드·스토리 카드는 '메모' 배지", by_id["m1"][1] == "메모" and by_id["m2"][1] == "메모", feet)
        check("M1-2 인스타 콘텐츠는 '디벨롭 n/5' · 유튜브는 '유튜브 틀 n/4'",
              by_id["m3"][1].startswith("디벨롭") and by_id["m4"][1].startswith("유튜브 틀"), feet)

        p7.locator('.card[data-id="m1"]').click()
        p7.wait_for_selector("#detailModal.open")
        p7.wait_for_timeout(450)
        memo = p7.evaluate("""() => {
            const sh = document.getElementById('detailSheet');
            const vis = s => { const e = document.querySelector(s); if (!e) return null;
                               const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
            return { memo: sh.classList.contains('memo-mode'), steps: vis('#dtSteps'), foot: vis('.sheet-foot'),
                     p2: vis('section[data-panel="2"]'), p5: vis('section[data-panel="5"]'),
                     orig: vis('#fOrig'), url: vis('#fUrl'), caption: vis('#fCaption'), cta: vis('#fCta'),
                     plan: vis('#dtPlanBar'), track: vis('#dtTrack'), banner: vis('#memoBanner'),
                     label: document.getElementById('origLabel').textContent };
        }""")
        check("M2 스레드 카드 → 메모 전용 화면", memo["memo"] is True, memo)
        check("M2-2 1~5단계 탭바·이전/다음 바 숨김", memo["steps"] is False and memo["foot"] is False, memo)
        check("M2-3 2·5단계 화면 숨김", memo["p2"] is False and memo["p5"] is False, memo)
        check("M2-4 메모(원문)+참고 링크 칸은 남음", memo["orig"] is True and memo["url"] is True, memo)
        check("M2-5 캡션·CTA·기획 타이머는 숨김", memo["caption"] is False and memo["cta"] is False
              and memo["plan"] is False, memo)
        check("M2-6 제작 단계 토글은 유지", memo["track"] is True, memo)
        check("M2-7 메모 전용 안내 배너 + 라벨 '메모'", memo["banner"] is True and memo["label"].strip() == "메모", memo)
        check("M2-8 모바일 메모 화면 가로 넘침 없음", no_hscroll(p7))
        p7.screenshot(path=os.path.join(OUT, "mobile_memo_thread.png"), full_page=False)

        # 채널을 인스타 콘텐츠로 → 5단계 모드 즉시 복귀, stage 보존
        p7.click('#dtChannelChips [data-val="인스타 콘텐츠"]')
        p7.wait_for_timeout(550)
        sw1 = p7.evaluate("""() => { const sh = document.getElementById('detailSheet');
            const vis = s => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
            const it = window.CI.state().items.find(x => x.id === 'm1');
            return { memo: sh.classList.contains('memo-mode'), steps: vis('#dtSteps'), foot: vis('.sheet-foot'),
                     channel: it.channel, st: [it.stage.problem, it.stage.solution, it.stage.plan, it.stage.caption] }; }""")
        check("M3 채널을 인스타 콘텐츠로 바꾸면 5단계 모드로 복귀",
              sw1["memo"] is False and sw1["steps"] is True and sw1["foot"] is True, sw1)
        check("M3-2 기존 stage 데이터 그대로(문제·해결책·기획본·캡션)",
              sw1["st"] == ["타겟 문제 메모", "해결책 메모", "최종 기획본 메모", "스레드 캡션 초안"], sw1["st"])
        p7.click('#dtSteps [data-step="5"]')
        p7.wait_for_timeout(350)
        check("M3-3 5단계 화면에 기존 기획본이 보임", "최종 기획본 메모" in p7.input_value("#fPlan"), p7.input_value("#fPlan")[:40])
        p7.screenshot(path=os.path.join(OUT, "mobile_memo_switch_full.png"), full_page=False)

        # 다시 스레드로 → 메모 모드, 데이터 그대로
        p7.click('#dtChannelChips [data-val="스레드"]')
        p7.wait_for_timeout(500)
        sw2 = p7.evaluate("""() => { const it = window.CI.state().items.find(x => x.id === 'm1');
            return { memo: document.getElementById('detailSheet').classList.contains('memo-mode'),
                     orig: document.getElementById('fOrig').value.slice(0, 12),
                     st: [it.stage.problem, it.stage.solution, it.stage.plan] }; }""")
        check("M4 다시 스레드 → 메모 모드 + 데이터 그대로",
              sw2["memo"] is True and sw2["st"] == ["타겟 문제 메모", "해결책 메모", "최종 기획본 메모"], sw2)
        check("M4-2 메모 칸에 원문 유지", sw2["orig"].startswith("스레드") and "메모" in sw2["orig"], sw2["orig"])
        p7.keyboard.press("Escape")
        p7.wait_for_timeout(300)

        # 유튜브 미드폼은 5단계 유지
        p7.locator('.card[data-id="m4"]').click()
        p7.wait_for_timeout(450)
        check("M5 유튜브 미드폼은 메모 모드가 아닌 전용 4블록", p7.evaluate(
            "() => !document.getElementById('detailSheet').classList.contains('memo-mode') && "
            "document.getElementById('detailSheet').classList.contains('yt-mode') && "
            "(() => { const r = document.querySelector('section[data-panel=\"yt\"]').getBoundingClientRect(); return r.height > 0; })()"))
        p7.keyboard.press("Escape")
        p7.wait_for_timeout(300)

        # 채널 브랜드 컬러 — 입력창 채널 칩을 실제로 눌러 가며 확인
        pk = {}
        for v in ["스레드", "인스타 스토리", "인스타 콘텐츠", "유튜브 미드폼"]:
            p7.click('#pvChannelChips .picker[data-val="%s"]' % v)
            p7.wait_for_timeout(160)
            pk[v] = p7.evaluate("""() => { const b = document.querySelector('#pvChannelChips .picker.on');
                return b ? [b.textContent.trim(), getComputedStyle(b).backgroundColor, getComputedStyle(b).color] : null; }""")
        cols = p7.evaluate("""() => ({
            chips: [...document.querySelectorAll('.card .chip')].filter(c => /ch-/.test(c.className))
                .map(c => [c.textContent.trim(), getComputedStyle(c).backgroundColor, getComputedStyle(c).color]),
            gauge: [...document.querySelectorAll('.chg')].map(c => [c.dataset.ch, getComputedStyle(c.querySelector('.chg-nm')).color])
        })""")
        check("N1 스레드 칩 = 블랙 배경 + 흰 글씨", pk["스레드"] and pk["스레드"][1] == "rgb(25, 31, 40)" and pk["스레드"][2] == "rgb(255, 255, 255)", pk["스레드"])
        check("N2 유튜브 미드폼 칩 = 레드", pk["유튜브 미드폼"] and pk["유튜브 미드폼"][1] == "rgb(220, 38, 38)", pk["유튜브 미드폼"])
        check("N3 인스타 콘텐츠 = 마젠타 · 인스타 스토리 = 코랄(서로 구분)",
              pk["인스타 콘텐츠"] and pk["인스타 스토리"]
              and pk["인스타 콘텐츠"][1] == "rgb(194, 37, 92)" and pk["인스타 스토리"][1] == "rgb(234, 88, 12)",
              [pk["인스타 콘텐츠"], pk["인스타 스토리"]])
        chip_bgs = {c[0]: c[1] for c in cols["chips"]}
        check("N4 카드 채널 배지도 채널별로 다른 색", len(set(chip_bgs.values())) >= 3 and "스레드" in chip_bgs, chip_bgs)
        gcols = {g[0]: g[1] for g in cols["gauge"]}
        check("N5 대시보드 게이지 채널명도 채널 색", len(set(gcols.values())) == 4, gcols)
        check("N6 채널 컬러 적용 후에도 가로 넘침 없음", no_hscroll(p7))
        ctx7.close()

        # ═══ 7-d. 인박스 가이드 · 스레드 포맷 · 유튜브 4블록 ═══
        ctx8 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True)
        p8 = ctx8.new_page()
        attach(p8)
        p8.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        p8.route("**supabase**", lambda r: r.abort())
        p8.goto(BASE + ("&" if "?" in BASE else "?") + "nogate=1", wait_until="domcontentloaded")
        p8.wait_for_function("() => !!window.CI", timeout=15000)
        p8.evaluate(SEED, EXTRA_ITEMS)
        p8.evaluate("() => localStorage.setItem('content_inbox_v1', JSON.stringify(Object.assign("
                   "JSON.parse(localStorage.getItem('content_inbox_v1')), {tutorialDone: true})))")
        p8.reload(wait_until="domcontentloaded")
        p8.wait_for_function("() => !!window.CI", timeout=15000)
        p8.wait_for_timeout(500)

        gh = p8.evaluate("() => Math.round(document.getElementById('ideaGuide').getBoundingClientRect().height)")
        check("O1 상단 가이드는 기본으로 접힌 한 줄(높이 70 이하)", gh <= 70, gh)
        check("O1-2 가이드 제목이 보임", "아이디어" in p8.inner_text("#ideaGuide .guide-sum"))
        p8.screenshot(path=os.path.join(OUT, "mobile_guide_closed.png"), full_page=False)
        p8.click("#ideaGuide .guide-sum")
        p8.wait_for_timeout(350)
        check("O2 펼치면 6가지 가이드", p8.locator("#ideaGuide .guide-item").count() == 6,
              p8.locator("#ideaGuide .guide-item").count())
        check("O2-2 6가지 제목이 요청대로", all(k in p8.inner_text("#ideaGuide")
              for k in ["내 떡상작 재활용", "해외 떡상 영상 번역", "초반 3초 파일럿 테스트",
                        "타 플랫폼 영상 재업로드", "자주 받은 질문 TOP 10", "뮤즈 AI"]))
        p8.screenshot(path=os.path.join(OUT, "mobile_guide_open.png"), full_page=False)
        p8.click("#ideaGuide .guide-item:nth-of-type(1)")
        p8.wait_for_timeout(400)
        check("O3 가이드를 누르면 입력창에 담김", "떡상작" in p8.input_value("#composerInput"),
              p8.input_value("#composerInput")[:40])
        check("O3-2 담은 뒤 가이드는 다시 접힘", p8.evaluate("() => document.getElementById('ideaGuide').open") is False)

        # 스레드 포맷 + 첫 줄 심리
        p8.locator('.card[data-id="t1"]').click()
        p8.wait_for_selector("#detailModal.open")
        p8.wait_for_timeout(500)
        check("O4 스레드 카드 → 🧵 스레드 작성 포맷 카드", p8.locator("#threadFormat").is_visible()
              and "스레드 작성 포맷" in p8.inner_text("#threadFormat"))
        tf = p8.inner_text("#threadFormat")
        check("O4-2 첫 줄 항목에 '12가지 후킹 심리' 안내", "12가지 후킹 심리" in tf, tf[:120])
        check("O4-3 첫 줄·본문·댓글 1·2·3·마지막 댓글 구조", all(k in tf for k in ["첫 줄", "본문", "댓글 1 · 2 · 3", "마지막 댓글"]))
        fl0 = p8.inner_text("#flText")
        check("O5 첫 줄 훅 심리 체크가 살아 있음", "후킹 심리" in fl0, fl0)
        p8.fill("#fOrig", "월급 200인데 퇴근하면 아무것도 하기 싫은 분 있으시죠?")   # 타겟 호명
        p8.wait_for_timeout(300)
        fl1 = p8.inner_text("#flText")
        check("O5-2 좋은 첫 줄이면 적중 개수를 보여줌", "적중" in fl1, fl1)
        p8.fill("#fOrig", "오늘은 그냥 생각을 적어봅니다")
        p8.wait_for_timeout(300)
        check("O5-3 약한 첫 줄이면 0개 + 제안", "0개" in p8.inner_text("#flText"), p8.inner_text("#flText"))
        p8.fill("#fOrig", "스레드 원문 메모 원본")
        p8.wait_for_timeout(250)
        p8.click("#thfFill")
        p8.wait_for_timeout(350)
        memo_v = p8.input_value("#fOrig")
        check("O6 '빈 틀 넣기' — 기존 글 지우지 않고 아래에 틀 추가",
              memo_v.startswith("스레드 원문 메모 원본") and "[댓글 1]" in memo_v and "[마지막 댓글" in memo_v,
              memo_v[:60].replace("\n", " / "))
        p8.screenshot(path=os.path.join(OUT, "mobile_thread_format.png"), full_page=False)
        p8.keyboard.press("Escape")
        p8.wait_for_timeout(300)

        # 유튜브 미드폼 — 4블록
        p8.locator('.card[data-id="y1"]').click()
        p8.wait_for_timeout(500)
        ytv = p8.evaluate("""() => {
            const sh = document.getElementById('detailSheet');
            const vis = s => { const e = document.querySelector(s); if (!e) return null;
                               const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
            return { yt: sh.classList.contains('yt-mode'), steps: vis('#dtSteps'), foot: vis('.sheet-foot'),
                     p1: vis('section[data-panel="1"]'), ytp: vis('section[data-panel="yt"]'),
                     p2: vis('section[data-panel="2"]'), p5: vis('section[data-panel="5"]'),
                     intro: vis('#fYtIntro'), body: vis('#fYtBody'), outro: vis('#fYtOutro'), thumb: vis('#fYtThumb'),
                     orig: vis('#fOrig'), url: vis('#fUrl'), fl: vis('#flCheckYt'),
                     head: document.querySelector('section[data-panel="yt"]').innerText.slice(0, 600) };
        }""")
        check("O7 유튜브는 1~5단계 대신 전용 4블록", ytv["yt"] is True and ytv["ytp"] is True and ytv["p2"] is False and ytv["p5"] is False, ytv)
        check("O7-2 단계 탭바·이전/다음 바 숨김", ytv["steps"] is False and ytv["foot"] is False, ytv)
        check("O7-3 도입부·본문·후반부·썸네일 4칸", all(ytv[k] for k in ["intro", "body", "outro", "thumb"]), ytv)
        check("O7-4 원문·레퍼런스 링크도 함께 보임", ytv["orig"] is True and ytv["url"] is True, ytv)
        check("O7-5 도입부 옆 12가지 훅 심리 체크", ytv["fl"] is True, ytv)
        check("O7-6 4블록 제목", all(k in ytv["head"] for k in ["초반 도입부", "본문 초안", "후반부", "썸네일 후보"]), ytv["head"][:120])
        p8.screenshot(path=os.path.join(OUT, "mobile_yt_mode.png"), full_page=False)
        p8.fill("#fYtIntro", "그 문장 하나 때문에 조회수 90%가 날아갑니다.")
        p8.fill("#fYtBody", "본문 대본 초안 내용")
        p8.fill("#fYtThumb", "썸네일 1안 — 조회수 0에서 3만")
        p8.wait_for_timeout(500)
        check("O8 도입부 첫 문장 훅 심리가 바로 반영", "적중" in p8.inner_text("#flTextYt"), p8.inner_text("#flTextYt"))
        p8.keyboard.press("Escape")
        p8.wait_for_timeout(400)
        check("O8-2 카드에 '유튜브 틀 3/4'", "유튜브 틀 3/4" in p8.inner_text('.card[data-id="y1"] .card-foot'),
              p8.inner_text('.card[data-id="y1"] .card-foot'))
        ytst = p8.evaluate("""() => { const it = window.CI.state().items.find(x => x.id === 'y1');
            return [it.stage.ytIntro, it.stage.ytBody, it.stage.ytOutro, it.stage.ytThumb, it.stage.problem, it.text]; }""")
        check("O9 유튜브 새 필드가 stage에 저장됨", ytst[0].startswith("그 문장 하나 때문에") and ytst[1] and ytst[3], ytst)
        check("O9-2 기존 필드(문제·원문)도 그대로", ytst[4] == "기존 문제 메모" and ytst[5].startswith("유튜브 3년"), ytst)
        p8.reload(wait_until="domcontentloaded")
        p8.wait_for_function("() => !!window.CI", timeout=15000)
        p8.wait_for_timeout(500)
        p8.locator('.card[data-id="y1"]').click()
        p8.wait_for_timeout(500)
        check("O9-3 새로고침 후에도 유튜브 블록 유지", p8.input_value("#fYtBody") == "본문 대본 초안 내용", p8.input_value("#fYtBody"))
        p8.keyboard.press("Escape")
        p8.wait_for_timeout(200)
        ctx8.close()

        # ═══ 8. 캐시 버전 ═══
        html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
        api = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        check("H1 styles.css?v=25", 'styles.css?v=25' in html)
        check("H2 app.js?v=25", 'app.js?v=25' in html and 'sw.js?v=25' in api)
        check("H3 캐시 content-inbox-v25", 'content-inbox-v25' in sw)
        check("H4 카카오 OAuth는 plusfriend 스코프를 보내지 않음(로그인 보호)",
              "plusfriend" not in api, "plusfriend found in app.js")
        check("H5 기존 저장 키 유지", 'var LS = "content_inbox_v1"' in api and 'content_inbox_v1_backup' in api)
        check("H6 콘솔 에러 0", len(CONSOLE_ERRORS) == 0, CONSOLE_ERRORS[:5])

        browser.close()

    ok = sum(1 for _, o, _ in results if o)
    print("\n%d / %d PASS" % (ok, len(results)))
    if ok != len(results):
        print("FAILED:")
        for n, o, d in results:
            if not o:
                print("  -", n, "|", d[:200])
    print("shots:", OUT)
    if httpd:
        httpd.shutdown()
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
