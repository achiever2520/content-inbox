"""콘텐츠 인박스 검증 — 로컬 서버 + Playwright (데스크톱 1440 / 모바일 390 / 기기 간 동기화 mock).

실행:  python3 projects/content-inbox/verify.py
옵션:  CI_BASE=https://achiever2520.github.io/content-inbox/  (배포본 확인용, 기능 테스트만)
"""
import http.server
import json
import os
import re
import socketserver
import threading
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8781
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/" % PORT
LIVE = bool(os.environ.get("CI_BASE"))
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-preview"
VIEW = "https://achiever2520.github.io/content-inbox/"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


# ───────────────────────── 기기 간 동기화용 가짜 Supabase 서버 ─────────────────────────
STORE = {"meta": {}, "table": None, "tableMode": "missing", "writes": 0, "metaWrites": 0}
LOCK = threading.Lock()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path if False else self.path.split("?")[0]
        if path == "/__mock":
            with LOCK:
                return self._json({"meta": STORE["meta"], "table": STORE["table"], "tableMode": STORE["tableMode"]})
        if path.startswith("/__mock/reset"):
            with LOCK:
                STORE.update({"meta": {}, "table": None, "tableMode": "missing", "writes": 0, "metaWrites": 0})
            return self._json({"ok": True})
        return super().do_GET()

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            body = json.loads(raw.decode() or "{}")
        except Exception:
            body = {}
        path = self.path.split("?")[0]
        if path == "/__mock/meta":
            with LOCK:
                for k, v in body.items():
                    STORE["meta"][k] = v          # updateUser는 기존 metadata에 병합한다
                STORE["metaWrites"] += 1
                return self._json({"meta": STORE["meta"]})
        if path == "/__mock/table":
            with LOCK:
                if STORE["tableMode"] == "missing":
                    return self._json({"ok": False, "error": "permission denied for table content_inbox_states"}, 403)
                STORE["table"] = body.get("state")
                STORE["writes"] += 1
                return self._json({"ok": True})
        if path == "/__mock/mode":
            with LOCK:
                STORE["tableMode"] = body.get("mode") or "missing"
            return self._json({"ok": True})
        return self._json({"ok": False}, 404)


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


MOCK_JS = r"""
(function(){
  var LOGGED_OUT = __LOGGED_OUT__;
  window.__mockCalls = [];
  function mkUser(meta){ return { id:"u1", email:"test@content.test", user_metadata: meta || {} }; }
  var session = LOGGED_OUT ? null : { access_token:"t", user: mkUser({}) };
  function read(){ return fetch("/__mock?ts=" + Date.now() + Math.random(), {cache:"no-store"}).then(function(r){ return r.json(); }); }
  function post(p, b){ return fetch(p + "?ts=" + Date.now() + Math.random(), {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(b)}).then(function(r){ return r.json(); }); }
  function tableQ(){
    var q = {};
    q.select = function(){ return q; };
    q.eq = function(){ return q; };
    q.maybeSingle = function(){
      return read().then(function(st){
        if (st.tableMode === "missing") return { data:null, error:{ code:"PGRST205", message:"Could not find the table 'public.content_inbox_states'" } };
        return { data: st.table ? { state: st.table } : null, error:null };
      });
    };
    q.upsert = function(row){
      return post("/__mock/table", row).then(function(res){
        if (res && res.ok) return { error:null };
        return { error:{ code:"42501", message:(res && res.error) || "permission denied" } };
      });
    };
    return q;
  }
  var auth = {
    getSession: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    onAuthStateChange: function(cb){ window.__authCb = cb; return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){
      return read().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; });
    },
    updateUser: function(payload){
      return post("/__mock/meta", (payload && payload.data) || {}).then(function(st){
        return { data:{ user: mkUser(st.meta) }, error:null };
      });
    },
    signOut: function(){ session = null; if (window.__authCb) window.__authCb("SIGNED_OUT", null); return Promise.resolve({ error:null }); },
    signInWithPassword: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    signUp: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    signInWithOAuth: function(opts){ window.__oauth = opts; return Promise.resolve({ data:{ url:"about:blank" }, error:null }); }
  };
  window.supabase = { createClient: function(){ return { auth: auth, from: function(){ return tableQ(); } }; } };
})();
"""


def mock_js(logged_out):
    return MOCK_JS.replace("__LOGGED_OUT__", "true" if logged_out else "false")


def open_ctx(browser, logged_out=True, width=1440, height=1000, mobile=False):
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=1,
        is_mobile=mobile,
        has_touch=mobile,
        locale="ko-KR",
    ) if not LIVE else browser.new_context(viewport={"width": width, "height": height}, locale="ko-KR")
    if not LIVE:
        ctx.add_init_script(mock_js(logged_out))
        ctx.route("**cdn.jsdelivr.net/npm/@supabase/**", lambda route: route.abort())
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
    return ctx, page


SEEDS = [
    ("전자책 1:1 코칭 신청 마감 오늘 자정! 얼리버드 할인 쿠폰 코드 — 인스타 스토리 3장", "판매 전환형", "1일 내", "인스타 스토리"),
    ("유튜브 미드폼 기획: 초보 직장인 3가지 습관 루틴 정리", "정보 전달형", "1주일 내", "유튜브 미드폼"),
    ("내가 작년에 실패했던 경험 이야기 — 스레드에 쓸 글, 반응 좋았던 그 구조", "스토리형", "1주일 내", "스레드"),
]


def run():
    os.makedirs(SHOTS, exist_ok=True)
    httpd = None if LIVE else serve()
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ═════════ 1. 단위 로직 (분류 · 키워드 · 3초 점검) ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid", timeout=15000)
        page.wait_for_function("window.CI !== undefined", timeout=15000)

        for text, etype, edue, ech in SEEDS:
            got = page.evaluate("t => CI.classify(t, '')", text)
            check("자동 분류: " + text[:18] + "…",
                  got["type"] == etype and got["due"] == edue and got["channel"] == ech,
                  str(got))
        cls = page.evaluate("() => CI.classify('릴스 훅 대박 아이디어 — 터질 것 같음', 'https://www.instagram.com/reel/xyz/')")
        check("링크로 채널 판별(인스타 릴스 → 인스타 콘텐츠)", cls["channel"] == "인스타 콘텐츠", str(cls))
        check("'터질' → ⭐ 자동 표시", cls["star"] is True, str(cls))

        kws = page.evaluate("() => CI.extractKeywords('시간 관리법에 관한 릴스를 만들 건데 자기계발 계획법 루틴을 3단계로 정리해서 보여주자', 8)")
        check("키워드 5~10개 자동 추출", len(kws) >= 5 and len(kws) <= 10, str(kws))
        check("키워드에 자기계발 포함", any("자기계발" in k for k in kws), str(kws))

        weak = page.evaluate("() => CI.hookReport('안녕하세요 오늘은 제가 시간 관리법에 대해 알아보겠습니다')")
        strong = page.evaluate("() => CI.hookReport('직장인 3개월 만에 팔로워 4만, 했더니 달라진 건 첫 문장 하나였다.')")
        check("약한 훅 → 낮은 점수(50 미만)", weak["score"] < 50, str(weak["score"]))
        check("강한 훅 → 높은 점수(80 이상)", strong["score"] >= 80, str(strong["score"]))
        check("빈 훅 → 0점", page.evaluate("() => CI.hookReport('')")["score"] == 0)
        check("유튜브 조회수순 URL", "sp=CAMSAhAB" in page.evaluate("() => CI.ytSearchUrl('자기계발', 'views')"))
        check("유튜브 Shorts URL", "sp=EgIQCQ%3D%3D" in page.evaluate("() => CI.ytSearchUrl('자기계발', 'shorts')"))
        check("OAuth redirectTo = 배포 주소", page.evaluate("() => CI.oauthRedirect()") == VIEW,
              page.evaluate("() => CI.oauthRedirect()"))

        big = {"v": 1, "updatedAt": 1, "items": [{"id": "x", "text": "가" * 500, "upd": 1,
               "stage": {"brain": "", "problem": "", "solution": "", "plan": "나" * 400000, "hook": ""}}], "deleted": {}}
        meta = page.evaluate("s => CI.metaSnapOf(s)", big)
        check("계정 백업이 커지면 요약본(lite)으로 저장", meta.get("lite") == 1 and len(meta["items"][0]["stage"]["plan"]) <= 600,
              "lite=%s plan=%s" % (meta.get("lite"), len(meta["items"][0]["stage"]["plan"])))
        merged = page.evaluate("() => { var full={id:'x',upd:5,text:'원문 전체',stage:{plan:'원문 전체'},lite:0}; var lite={id:'x',upd:5,text:'요약',stage:{plan:'요약'},lite:1}; var m=CI.mergeSnapshots({items:[full]},{items:[lite]}); return m.items[0]; }")
        check("병합 시 요약본이 원문을 덮어쓰지 않음", merged["text"] == "원문 전체", str(merged.get("text")))

        # ═════════ 2. 입력 · 자동 분류 · 카드 · 필터 ═════════
        check("처음엔 빈 상태 안내", page.is_visible("#emptyState"))
        page.fill("#composerInput", "내일까지 인스타 릴스 훅 3개 뽑기")
        page.wait_for_timeout(200)
        pv = [page.input_value("#pvType"), page.input_value("#pvDue"), page.input_value("#pvChannel")]
        check("입력하며 자동 분류 미리보기", pv == ["정보 전달형", "1일 내", "인스타 콘텐츠"], str(pv))
        page.fill("#composerInput", "")
        page.fill("#composerInput", SEEDS[0][0])
        page.press("#composerInput", "Enter")
        page.wait_for_selector(".card", timeout=5000)
        chips = page.locator(".card .chip").all_inner_texts()
        check("입력 → 카드 생성 + 자동 분류 칩", "판매 전환형" in chips and "1일 내" in chips and "인스타 스토리" in chips, str(chips))

        for text, _, _, _ in SEEDS[1:]:
            page.fill("#composerInput", text)
            page.press("#composerInput", "Enter")
            page.wait_for_timeout(120)
        check("카드 3개", page.locator(".card").count() == 3, page.locator(".card").count())

        # ⭐
        page.locator(".card .star").first.click()
        page.wait_for_timeout(150)
        check("⭐ 토글 → 카드 강조", page.locator(".card.is-star").count() == 1)
        page.click('#scopeSeg button[data-scope="star"]')
        page.wait_for_timeout(120)
        check("⭐ 필터", page.locator(".card").count() == 1)
        page.click('#scopeSeg button[data-scope="all"]')
        page.wait_for_timeout(120)

        page.select_option("#fType", "스토리형")
        page.wait_for_timeout(120)
        check("유형 필터(스토리형 1개)", page.locator(".card").count() == 1, page.locator(".card").count())
        page.select_option("#fType", "")
        page.fill("#fSearch", "미드폼")
        page.wait_for_timeout(150)
        check("검색(미드폼 1개)", page.locator(".card").count() == 1, page.locator(".card").count())
        page.fill("#fSearch", "")
        page.wait_for_timeout(120)
        page.screenshot(path=os.path.join(SHOTS, "02-desktop-inbox.png"), full_page=True)

        # ═════════ 3. 카드 → 5단 디벨롭 ═════════
        page.locator(".card", has_text="유튜브 미드폼 기획").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        steps = page.locator("#dtSteps button").all_inner_texts()
        check("단계 6개(5단 + 키워드)", len(steps) == 6, str(steps))
        check("1단계 브레인스토밍부터 시작", "브레인스토밍" in page.inner_text("#dtSteps button.on"))

        page.click('#dtSteps button[data-step="2"]')
        page.fill("#fProblem", "팔로워 3천에서 1년째 제자리인 직장인. 매일 올리는데 저장이 없어서 방향을 모른 채 업로드만 반복한다.")
        page.click('#dtSteps button[data-step="3"]')
        page.fill("#fSolution", "1) 저장 많은 1개를 찾는다 2) 첫 문장을 3패턴으로 바꾼다 3) 같은 주제 3개를 그 패턴으로 올린다")
        page.click('#dtSteps button[data-step="4"]')
        page.fill("#fPlan", "훅: 첫 문장 하나로 저장이 11배 늘었다.\n본문: 문제 → 삽질 → 바꾼 것 → 결과 → 3단계\nCTA: 댓글에 '첫문장'")
        page.click('#dtSteps button[data-step="5"]')
        page.fill("#fHook", "안녕하세요 오늘은 제가 시간 관리법에 대해 알아보겠습니다")
        page.wait_for_timeout(200)
        weak_ui = int(page.inner_text("#hookNum"))
        check("3초 점검: 약한 문장 → 낮은 점수", weak_ui < 50, weak_ui)
        check("3초 점검: 실패 항목 표시", page.locator(".check.no").count() >= 2, page.locator(".check.no").count())
        page.fill("#fHook", "직장인 3개월 만에 팔로워 4만, 했더니 달라진 건 첫 문장 하나였다.")
        page.wait_for_timeout(200)
        check("3초 점검: 고친 문장 → 80점 이상", int(page.inner_text("#hookNum")) >= 80, page.inner_text("#hookNum"))
        page.screenshot(path=os.path.join(SHOTS, "03-desktop-hook-check.png"))

        # 키워드
        page.click('#dtSteps button[data-step="kw"]')
        page.wait_for_timeout(250)
        chips = page.locator("#kwChips .kw-chip").all_inner_texts()
        check("기획본에서 키워드 자동 추출(칩 표시)", len(chips) >= 3, str(chips))
        page.fill("#kwInput", "루틴")
        page.click("#kwAdd")
        page.wait_for_timeout(150)
        check("키워드 직접 추가", "루틴" in page.inner_text("#kwChips"))
        before = page.locator("#kwChips .kw-chip").count()
        page.locator("#kwChips [data-kwdel]").first.click()
        page.wait_for_timeout(150)
        check("키워드 삭제", page.locator("#kwChips .kw-chip").count() == before - 1)

        # 유튜브 링크
        page.evaluate("() => { window.__opened = []; window.open = function(u){ window.__opened.push(u); return null; }; return true; }")
        page.locator("#kwChips .kw-chip").first.click()
        page.click("#ytSearchBtn")
        page.wait_for_timeout(150)
        opened = [u for u in page.evaluate("() => window.__opened") if u]
        check("키워드 → 유튜브 조회수순 새 탭", opened and "sp=CAMSAhAB" in opened[0] and "search_query=" in opened[0], str(opened))
        page.click("#ytShortsBtn")
        page.wait_for_timeout(150)
        opened = [u for u in page.evaluate("() => window.__opened") if u]
        check("Shorts만 검색", opened and "sp=EgIQCQ%3D%3D" in opened[-1], str(opened))

        # 벤치마크
        page.fill("#benchUrl", "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        page.click("#benchAdd")
        page.wait_for_timeout(200)
        check("벤치마크 URL 담기", page.locator("#benchList .bench").count() == 1)
        page.fill("#benchList textarea", "첫 3초: 숫자 결과 먼저 → 화면 전환 → 자막으로 손실 경고")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOTS, "04-desktop-keywords.png"))

        # 저장 확인
        page.click("#dtClose")
        page.wait_for_timeout(300)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=10000)
        check("새로고침 후 카드 유지(3개)", page.locator(".card").count() == 3, page.locator(".card").count())
        page.locator(".card", has_text="유튜브 미드폼 기획").first.click()
        page.wait_for_selector("#detailModal.open")
        page.click('#dtSteps button[data-step="4"]')
        check("기획본 내용 보존", "첫 문장 하나로 저장이 11배" in page.input_value("#fPlan"), page.input_value("#fPlan")[:40])
        page.click('#dtSteps button[data-step="kw"]')
        check("벤치마크 메모 보존", "숫자 결과 먼저" in page.input_value("#benchList textarea"))
        page.click("#dtClose")
        page.wait_for_timeout(200)

        # ═════════ 4. ?quick_add= 유입 ═════════
        n_before = page.locator(".card").count()
        page.goto(BASE + "?quick_add=1&url=https%3A%2F%2Fwww.instagram.com%2Freel%2FCxyz123%2F&memo=%ED%9B%85%20%EA%B5%AC%EC%A1%B0%20%EB%B2%A4%EC%B9%98%EB%A7%88%ED%81%AC", wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=10000)
        page.wait_for_timeout(500)
        check("quick_add → 카드 자동 생성", page.locator(".card").count() == n_before + 1, page.locator(".card").count())
        check("quick_add 주소창 정리(?quick_add 제거)", "quick_add" not in page.url, page.url)
        page.wait_for_timeout(900)
        check("로그인 전 quick_add → 로그인 안내", page.is_visible("#authModal.open"))
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(700)
        check("quick_add 새로고침해도 중복 생성 없음", page.locator(".card").count() == n_before + 1, page.locator(".card").count())

        page.screenshot(path=os.path.join(SHOTS, "05-desktop-after-quickadd.png"), full_page=True)
        errs = [e for e in page.console_errors if "favicon" not in e and "net::ERR_FAILED" not in e]
        check("콘솔 에러 0건(데스크톱)", len(errs) == 0, errs[:3])
        ctx.close()

        # ═════════ 5. 모바일 390px ═════════
        ctx, page = open_ctx(browser, logged_out=True, width=390, height=844, mobile=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(400)
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 가로 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        page.screenshot(path=os.path.join(SHOTS, "06-mobile-home.png"), full_page=True)
        for text, _, _, _ in SEEDS[:2]:
            page.fill("#composerInput", text)
            page.press("#composerInput", "Enter")
            page.wait_for_timeout(150)
        check("모바일 카드 2개", page.locator(".card").count() == 2)
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 카드 후에도 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        page.screenshot(path=os.path.join(SHOTS, "07-mobile-cards.png"), full_page=True)
        page.locator(".card").first.click()
        page.wait_for_selector("#detailModal.open")
        page.wait_for_timeout(250)
        box = page.locator("#detailSheet").bounding_box()
        check("모바일 상세 = 전체 화면 시트", box and abs(box["width"] - 390) <= 2 and box["height"] >= 780, box)
        page.click('#dtSteps button[data-step="5"]')
        page.fill("#fHook", "직장인 3개월 만에 팔로워 4만, 했더니 달라진 건 첫 문장 하나였다.")
        page.wait_for_timeout(200)
        check("모바일 3초 점검 표시", int(page.inner_text("#hookNum")) >= 80, page.inner_text("#hookNum"))
        page.screenshot(path=os.path.join(SHOTS, "08-mobile-detail.png"))
        page.click('#dtSteps button[data-step="kw"]')
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(SHOTS, "09-mobile-keywords.png"))
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 상세에서도 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        errs = [e for e in page.console_errors if "favicon" not in e and "net::ERR_FAILED" not in e]
        check("콘솔 에러 0건(모바일)", len(errs) == 0, errs[:3])
        ctx.close()

        if LIVE:
            if httpd:
                httpd.shutdown()
            browser.close()
            ok = sum(1 for r in results if r[1])
            print("\n==== %d/%d PASS (live) ====" % (ok, len(results)))
            for name, good, detail in results:
                if not good:
                    print("  FAILED:", name, "|", detail)
            return 0 if ok == len(results) else 1

        # ═════════ 6. 로그인 모달 — 카카오 · 구글 · 이메일 ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.click("#authBtn")
        page.wait_for_selector("#authModal.open")
        page.wait_for_timeout(250)
        txt = page.inner_text("#authForms")
        check("로그인 화면에 카카오 버튼", page.is_visible("#kakaoBtn") and "카카오" in txt)
        check("로그인 화면에 구글 버튼", page.is_visible("#googleBtn") and "구글" in txt)
        check("로그인 화면에 이메일 로그인", page.is_visible("#authForm") and page.is_visible("#authEmail"))
        page.screenshot(path=os.path.join(SHOTS, "10-desktop-login.png"))
        page.click("#googleBtn")
        page.wait_for_timeout(200)
        oauth = page.evaluate("() => window.__oauth")
        check("구글 버튼 → provider 'google' + redirectTo", oauth and oauth["provider"] == "google" and oauth["options"]["redirectTo"] == VIEW, str(oauth))
        page.click("#kakaoBtn")
        page.wait_for_timeout(200)
        oauth = page.evaluate("() => window.__oauth")
        check("카카오 버튼 → provider 'kakao' + redirectTo", oauth and oauth["provider"] == "kakao" and oauth["options"]["redirectTo"] == VIEW, str(oauth))
        page.click("#authClose")

        # 설정 화면
        page.click("#settingsBtn")
        page.wait_for_selector("#settingsModal.open")
        page.wait_for_timeout(250)
        st = page.inner_text("#settingsModal")
        check("설정: 인스타 단축어 안내 포함", "단축어" in st and "quick_add" in st)
        check("설정: 유튜브 API 키 칸", page.is_visible("#ytKeyInput"))
        page.locator("#settingsModal details.acc summary").first.click()
        page.wait_for_timeout(200)
        check("설정: SQL 복사 버튼", page.is_visible("#sqlCopy"))
        page.screenshot(path=os.path.join(SHOTS, "11-desktop-settings.png"))
        page.click("#setClose")
        ctx.close()

        # ═════════ 7. 기기 두 대 동기화 (실서버 mock) ═════════
        urllib.request.urlopen("http://127.0.0.1:%d/__mock/reset" % PORT).read()
        ctxA, pageA = open_ctx(browser, logged_out=False)
        pageA.goto(BASE, wait_until="domcontentloaded")
        pageA.wait_for_selector("#grid")
        pageA.wait_for_function("window.CI !== undefined")
        pageA.fill("#composerInput", "A 기기에서 쓴 아이디어 — 스레드 글감")
        pageA.press("#composerInput", "Enter")
        pageA.wait_for_timeout(1800)
        st = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/__mock" % PORT).read())
        check("로그인 상태 저장 → 계정 백업에 기록", len(st["meta"].get("content_inbox_state", {}).get("items", [])) == 1,
              str(st["meta"].get("content_inbox_state", {}).get("items", [])[:1]))
        check("테이블 없이도 계정 백업으로 동작", st["table"] is None and st["tableMode"] == "missing")

        pageA.goto(BASE + "?quick_add=1&url=https%3A%2F%2Fwww.instagram.com%2Fp%2FAAA111%2F&memo=%EC%9D%B8%EC%8A%A4%ED%83%80%20%EC%A0%80%EC%9E%A5%20%ED%85%8C%EC%8A%A4%ED%8A%B8", wait_until="domcontentloaded")
        pageA.wait_for_selector(".card", timeout=10000)
        pageA.wait_for_timeout(1200)
        check("로그인 상태 quick_add → 로그인 창 없이 바로 담김", pageA.locator(".card").count() == 2 and not pageA.is_visible("#authModal.open"),
              "%s cards, modal=%s" % (pageA.locator(".card").count(), pageA.is_visible("#authModal.open")))
        pageA.locator(".card").first.click()
        pageA.wait_for_selector("#detailModal.open")
        pageA.click("#dtDelete")
        pageA.wait_for_timeout(1600)

        ctxB, pageB = open_ctx(browser, logged_out=False)
        pageB.goto(BASE, wait_until="domcontentloaded")
        pageB.wait_for_selector(".card", timeout=10000)
        pageB.wait_for_timeout(1200)
        check("B 기기에서 A의 아이디어를 불러옴", pageB.locator(".card").count() == 1 and "A 기기에서 쓴" in pageB.inner_text(".card"))

        pageA.fill("#composerInput", "A 기기 두 번째 — 판매 전환 아이디어 신청 마감")
        pageA.press("#composerInput", "Enter")
        pageA.wait_for_timeout(1800)
        pageB.click("#syncPill")
        pageB.wait_for_timeout(1500)
        check("B 기기: ☁️ 눌러 새 아이디어 받기(2개)", pageB.locator(".card").count() == 2, pageB.locator(".card").count())

        # 삭제 전파
        pageA.locator(".card").first.click()
        pageA.wait_for_selector("#detailModal.open")
        pageA.click("#dtDelete")
        pageA.wait_for_timeout(1800)
        pageB.click("#syncPill")
        pageB.wait_for_timeout(1500)
        check("다른 기기에서 삭제 → B에서도 사라짐", pageB.locator(".card").count() == 1, pageB.locator(".card").count())

        # 테이블 켜기
        req = urllib.request.Request("http://127.0.0.1:%d/__mock/mode" % PORT,
                                     data=json.dumps({"mode": "ok"}).encode(),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req).read()
        pageB.click("#syncPill")            # 테이블 재시도(없으면 다시 missing)
        pageB.wait_for_timeout(600)
        pageB.fill("#composerInput", "테이블 저장 확인용 아이디어 — 유튜브 미드폼")
        pageB.press("#composerInput", "Enter")
        pageB.wait_for_timeout(2200)
        st = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/__mock" % PORT).read())
        check("테이블이 생기면 테이블에도 저장", st["table"] is not None and len(st["table"].get("items", [])) == 2,
              "table items=%s" % (len(st["table"].get("items", [])) if st["table"] else None))
        pageA.click("#syncPill")
        pageA.wait_for_timeout(1500)
        check("A 기기: 테이블에서도 최신 반영(2개)", pageA.locator(".card").count() == 2, pageA.locator(".card").count())
        pageA.click("#settingsBtn")
        pageA.wait_for_timeout(300)
        check("A 기기 설정: 테이블+계정 저장 표시", "테이블" in pageA.inner_text("#setSyncState"), pageA.inner_text("#setSyncState"))
        pageA.click("#setClose")

        errsA = [e for e in pageA.console_errors if "favicon" not in e and "net::ERR_FAILED" not in e]
        check("콘솔 에러 0건(동기화 A)", len(errsA) == 0, errsA[:3])
        ctxA.close(); ctxB.close()

        browser.close()

    if httpd:
        httpd.shutdown()

    ok = sum(1 for r in results if r[1])
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    for name, good, detail in results:
        if not good:
            print("  FAILED:", name, "|", detail)
    print("스크린샷:", SHOTS)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(run())
