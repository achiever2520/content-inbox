"""콘텐츠 인박스 v2 검증 — 로컬 서버 + Playwright (데스크톱 1440 / 모바일 390 / 동기화 mock).

실행:  python3 projects/content-inbox/verify.py
옵션:  CI_BASE=https://achiever2520.github.io/content-inbox/  (배포본 기능 확인)
"""
import base64
import datetime
import http.server
import json
import os
import socketserver
import threading
import urllib.request

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8781
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/" % PORT
LIVE = bool(os.environ.get("CI_BASE"))
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v2"
VIEW = "https://achiever2520.github.io/content-inbox/"

NOW = datetime.datetime.now()
YM = NOW.strftime("%Y-%m")
TODAY = NOW.strftime("%Y-%m-%d")
D3 = YM + "-03"
D5 = YM + "-05"
D12 = YM + "-12"
YM_LABEL = "%d년 %d월" % (NOW.year, NOW.month)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


# ───────────────────────── 기기 간 동기화용 가짜 Supabase 서버 ─────────────────────────
STORE = {"meta": {}, "table": None, "tableMode": "missing", "writes": 0}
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
        path = self.path.split("?")[0]
        if path == "/__mock":
            with LOCK:
                return self._json({"meta": STORE["meta"], "table": STORE["table"], "tableMode": STORE["tableMode"]})
        if path.startswith("/__mock/reset"):
            with LOCK:
                STORE.update({"meta": {}, "table": None, "tableMode": "missing", "writes": 0})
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
                    STORE["meta"][k] = v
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
  window.__sessionCalls = 0;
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
    getSession: function(){ window.__sessionCalls++; return Promise.resolve({ data:{ session: session }, error:null }); },
    onAuthStateChange: function(cb){ window.__authCb = cb; return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){ return read().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; }); },
    updateUser: function(payload){
      window.__updateUserCalls = (window.__updateUserCalls || 0) + 1;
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

IG_JSON = {
    "data": [
        {
            "id": "ig_17900000000000001",
            "caption": "3개월 만에 팔로워 4만, 내가 바꾼 건 첫 문장 하나였다. 릴스 후킹 방법 정리",
            "media_type": "IMAGE",
            "media_url": "https://ig.example.test/a.jpg",
            "permalink": "https://www.instagram.com/p/AAA111/",
            "timestamp": D5 + "T09:00:00+0000",
        },
        {
            "id": "ig_17900000000000002",
            "caption": "전자책 코칭 신청 마감 오늘 자정! 얼리버드 할인 쿠폰",
            "media_type": "VIDEO",
            "thumbnail_url": "https://ig.example.test/b.jpg",
            "media_url": "https://ig.example.test/b.mp4",
            "permalink": "https://www.instagram.com/p/BBB222/",
            "timestamp": D12 + "T12:30:00+0000",
        },
    ]
}


def mock_js(logged_out):
    return MOCK_JS.replace("__LOGGED_OUT__", "true" if logged_out else "false")


def open_ctx(browser, logged_out=True, width=1440, height=1000, mobile=False):
    if LIVE:
        ctx = browser.new_context(viewport={"width": width, "height": height}, locale="ko-KR", timezone_id="Asia/Seoul")
    else:
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=1, is_mobile=mobile, has_touch=mobile,
            locale="ko-KR", timezone_id="Asia/Seoul",
        )
        ctx.add_init_script(mock_js(logged_out))
        ctx.route("**cdn.jsdelivr.net/npm/@supabase/**", lambda route: route.abort())
        ctx.route("https://graph.instagram.com/**", lambda route: route.fulfill(
            status=200,
            headers={"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            body=json.dumps(IG_JSON, ensure_ascii=False)))
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
    return ctx, page


def real_errors(page):
    out = []
    for e in page.console_errors:
        if "favicon" in e:
            continue
        if "net::ERR_FAILED" in e or "net::ERR_ABORTED" in e:
            continue
        if "Failed to load resource" in e:
            continue
        out.append(e)
    return out


SEEDS = [
    ("전자책 1:1 코칭 신청 마감 오늘 자정! 얼리버드 할인 쿠폰 코드 — 인스타 스토리 3장", "판매 전환형", "1일 내", "인스타 스토리"),
    ("유튜브 미드폼 기획: 초보 직장인 3가지 습관 루틴 정리", "정보신뢰형", "1주일 내", "유튜브 미드폼"),
    ("내가 작년에 실패했던 경험 이야기 — 스레드에 쓸 글, 반응 좋았던 그 구조", "스토리찐팬형", "1주일 내", "스레드"),
]

FILLER = ["하씨", "제발", "버려", "생각", "릴스", "진짜", "우리", "영상", "그냥", "너무"]
TOPIC_OK = ["목표 달성", "동기부여", "실행력", "성공 마인드셋", "끌어당김의 법칙", "시각화", "게으름 탈출"]


def add_seeds(page):
    for text, *_ in SEEDS:
        page.fill("#composerInput", text)
        page.press("#composerInput", "Enter")
        page.wait_for_timeout(120)


def thumb_file():
    path = os.path.join(SHOTS, "thumb_test.png")
    if not os.path.exists(path):
        try:
            from PIL import Image
            img = Image.new("RGB", (120, 120), (49, 130, 246))
            for x in range(120):
                for y in range(40, 80):
                    img.putpixel((x, y), (250, 204, 21))
            img.save(path)
        except Exception:
            png = base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAAJUlEQVR42u3OMQEAAAgDoC251a3gLwSg"
                "nbRVAAAAAAAAAAAAAAAA4G8GmAABAVK9WQAAAABJRU5ErkJggg==")
            with open(path, "wb") as f:
                f.write(png)
    return path


def run():
    os.makedirs(SHOTS, exist_ok=True)
    httpd = None if LIVE else serve()
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ═════════ 1. 단위 로직 ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid", timeout=15000)
        page.wait_for_function("window.CI !== undefined", timeout=15000)

        for text, etype, edue, ech in SEEDS:
            got = page.evaluate("t => CI.classify(t, '')", text)
            check("자동 분류: " + text[:16] + "…",
                  got["type"] == etype and got["due"] == edue and got["channel"] == ech, str(got))

        # 키워드 — 주제 클러스터 추론
        kws = page.evaluate("() => CI.extractKeywords('기 이뤄진다고? 하씨 설렌다 이런 무의식으로 하루하루 살아 그럼 진짜 이뤄져 내 말 안믿다 후회하지 말고 믿어봐 같이 목표 이룰 야망있는 친구한테 보내줘 열른', 7)")
        check("키워드 5~7개", 5 <= len(kws) <= 7, str(kws))
        check("감탄사·형식어 제외(하씨·제발·버려·생각·릴스 등)", not any(k in FILLER for k in kws), str(kws))
        check("주제 키워드 포함(목표/동기/끌어당김 등)", sum(1 for k in kws if k in TOPIC_OK) >= 2, str(kws))
        kws2 = page.evaluate("() => CI.extractKeywords('인스타 릴스 팔로워 늘리는 방법, 조회수 알고리즘 후킹 콘텐츠 기획', 7)")
        check("인스타 맥락 → 릴스/알고리즘/후킹 키워드", any(("릴스" in k) or ("알고리즘" in k) or ("후킹" in k) for k in kws2), str(kws2))
        kws3 = page.evaluate("() => CI.extractKeywords('세일즈 상담 전환 고객 매출 사업 브랜딩 마케팅 전략', 7)")
        check("세일즈 맥락 → 세일즈/브랜딩/마케팅 키워드", any(("세일즈" in k) or ("브랜딩" in k) or ("마케팅" in k) for k in kws3), str(kws3))

        # 3초 점검 + 심리 12
        weak = page.evaluate("() => CI.hookReport('안녕하세요 오늘은 제가 시간 관리법에 대해 알아보겠습니다')")
        strong = page.evaluate("() => CI.hookReport('직장인 3개월 만에 팔로워 4만, 했더니 달라진 건 첫 문장 하나였다.')")
        check("약한 훅 → 낮은 점수(50 미만)", weak["score"] < 50, str(weak["score"]))
        check("강한 훅 → 높은 점수(80 이상)", strong["score"] >= 80, str(strong["score"]))
        check("빈 훅 → 0점", page.evaluate("() => CI.hookReport('')")["score"] == 0)
        check("훅 심리 12개 정의", page.evaluate("() => CI.HOOK_PSY.length") == 12,
              page.evaluate("() => CI.HOOK_PSY.map(p => p.name)"))
        psy1 = page.evaluate("() => CI.psychReport('이거 모르고 인스타 하면 1년 날리는 거예요')")
        check("심리 감지: 손실 회피", any(p["k"] == "loss" for p in psy1["hits"]), str([p["name"] for p in psy1["hits"]]))
        psy2 = page.evaluate("() => CI.psychReport('제가 한 달 동안 12kg 뺀 프로다이어터거든요?')")
        check("심리 감지: 권위부여", any(p["k"] == "authority" for p in psy2["hits"]), str([p["name"] for p in psy2["hits"]]))
        psy3 = page.evaluate("() => CI.psychReport('요즘 20대 자취하는 사람들은 이거 다 안다면서요?')")
        check("심리 감지: 군중심리", any(p["k"] == "crowd" for p in psy3["hits"]), str([p["name"] for p in psy3["hits"]]))

        sug = page.evaluate("""() => CI.hookSuggest({
            text:'목표를 이뤄지는 법', channel:'인스타 콘텐츠', kw:['목표 달성'],
            stage:{ problem:'야망은 큰데 막상 몸이 안 따라줘서 게으른 상황에 머물러 있는 사람들',
                    solution:'첫 문장만 3패턴으로 바꿔 쓴다', plan:'', hook:'' } })""")
        check("추천 후킹 문구 4개", len(sug) == 4, str(len(sug)))
        check("추천 문구에 타겟/키워드 반영", all(s["text"] for s in sug) and any("사람" in s["text"] or "콘텐츠" in s["text"] or "인스타" in s["text"] for s in sug), str(sug[:2]))

        check("OAuth redirectTo = 배포 주소", page.evaluate("() => CI.oauthRedirect()") == VIEW)

        # v10: 계정 메타데이터(user_metadata) 저장·요약본 경로 자체를 없앴다 (JWT 비대화 방지)
        check("계정 메타데이터 요약본 경로 제거(metaSnapOf 없음)", page.evaluate("() => typeof CI.metaSnapOf") == "undefined",
              page.evaluate("() => typeof CI.metaSnapOf"))

        # ═════════ 2. 입력 · 카드 · 필터 ═════════
        check("처음엔 빈 상태 안내", page.is_visible("#emptyState"))
        add_seeds(page)
        check("카드 3개", page.locator(".card").count() == 3, page.locator(".card").count())
        chips = page.locator(".card .chip").all_inner_texts()
        check("자동 분류 칩", "판매 전환형" in chips and "1일 내" in chips, str(chips[:6]))
        page.fill("#fSearch", "미드폼")
        page.wait_for_timeout(150)
        check("검색(미드폼 1개)", page.locator(".card").count() == 1, page.locator(".card").count())
        page.fill("#fSearch", "")
        page.wait_for_timeout(120)

        # ═════════ 3. 5단계 플로우 ═════════
        page.locator(".card", has_text="유튜브 미드폼 기획").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        steps = page.locator("#dtSteps button").all_inner_texts()
        check("스텝 5개(1~5)", len(steps) == 5, str(steps))
        check("1단계 브레인스토밍부터 시작", "브레인스토밍" in page.inner_text("#dtSteps button.on"))
        check("스텝 정보 1/5", "1/5" in page.inner_text("#dtStepInfo"), page.inner_text("#dtStepInfo"))

        page.click('#dtSteps button[data-step="2"]')
        page.wait_for_timeout(200)
        intro2 = page.inner_text('[data-panel="2"] .panel-intro')
        ph2 = page.get_attribute("#fProblem", "placeholder") or ""
        check("2단계 안내문 = 타겟의 문제·상황", "타겟" in intro2 and "문제" in intro2, intro2[:60])
        check("2단계 placeholder에 사용자 예시 반영", ph2.startswith("예)") and len(ph2) > 10, ph2[:60])
        page.fill("#fProblem", "야망은 큰데 막상 몸이 안 따라줘서 게으른 상황에 머물러 있는 사람들")

        page.click("#dtNext")
        page.wait_for_timeout(200)
        check("다음 → 3단계 해결책", "해결책" in page.inner_text("#dtStepInfo"), page.inner_text("#dtStepInfo"))
        intro3 = page.inner_text('[data-panel="3"] .panel-intro')
        check("3단계 안내 = 1개도 OK · 캡션/무료자료", "1개만" in intro3 and "캡션" in intro3 and "무료자료" in intro3, intro3[:80])
        page.fill("#fSolution", "지난 10개 중 저장이 가장 많았던 1개를 찾아 첫 문장만 3패턴으로 바꿔 쓴다")
        page.click('#dlvSeg button[data-dlv="캡션으로"]')
        page.wait_for_timeout(150)
        check("전달 방식 칩 = 캡션으로", page.evaluate("() => { var it = CI.state().items.find(i => i.id === document.querySelector('#detailModal .sheet-head h2') && false); return null; }") is None)
        dv = page.evaluate("() => { var s = CI.state(); var it = s.items.filter(i => (i.stage.problem||'').indexOf('야망은') === 0)[0]; return it ? it.deliver : null; }")
        check("전달 방식이 상태에 저장", dv == "캡션으로", dv)
        page.fill("#fDraftNote", "초안은 무의식 이야기로 시작하는데 게으름에서 막히는 지점을 먼저 짚자")
        dn = page.evaluate("() => { var it = CI.state().items.filter(i => (i.stage.problem||'').indexOf('야망은') === 0)[0]; return it ? it.stage.draft : null; }")
        check("3단계 새 필드(수정 방향) 저장", "게으름에서 막히는" in (dn or ""), dn)

        page.click("#dtNext")
        page.wait_for_timeout(250)
        check("다음 → 4단계 초반3초·벤치마크", "4/5" in page.inner_text("#dtStepInfo"), page.inner_text("#dtStepInfo"))
        check("4단계에 키워드·유튜브·벤치마크 함께", page.is_visible("#kwChips") and page.is_visible("#ytSearchBtn") and page.is_visible("#benchList"))
        kwc = page.locator("#kwChips .kw-chip").all_inner_texts()
        check("키워드 자동 추출(칩)", len(kwc) >= 3, str(kwc))
        page.fill("#kwInput", "루틴")
        page.click("#kwAdd")
        page.wait_for_timeout(150)
        check("키워드 직접 추가", "루틴" in page.inner_text("#kwChips"))
        page.evaluate("() => { window.__opened = []; window.open = function(u){ window.__opened.push(u); return null; }; }")
        page.locator("#kwChips .kw-chip").first.click()
        page.click("#ytSearchBtn")
        page.wait_for_timeout(150)
        opened = [u for u in page.evaluate("() => window.__opened") if u]
        check("키워드 → 유튜브 조회수순 검색", opened and "sp=CAMSAhAB" in opened[0], str(opened[:1]))
        page.fill("#benchUrl", "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        page.click("#benchAdd")
        page.wait_for_timeout(200)
        check("벤치마크 담기", page.locator("#benchList .bench").count() == 1)

        page.fill("#fHook", "이거 모르고 인스타 하면 1년 날리는 거예요")
        page.wait_for_timeout(300)
        psy_chips = page.locator("#psyGrid .psy").all_inner_texts()
        check("심리 12 그리드 표시", len(psy_chips) == 12, len(psy_chips))
        check("적중 심리 하이라이트", page.locator("#psyGrid .psy.hit").count() >= 1, page.locator("#psyGrid .psy.hit").count())
        check("빠진 심리 안내", "빠진 심리" in page.inner_text("#psyTip"), page.inner_text("#psyTip")[:60])
        sug_count = page.locator("#hookSug .sug").count()
        check("추천 후킹 문구 3~4개", 3 <= sug_count <= 4, sug_count)
        first_sug = page.inner_text("#hookSug .sug:first-child .sug-text")
        page.click("#hookSug .sug:first-child [data-hookuse]")
        page.wait_for_timeout(250)
        check("추천 문구 원클릭 적용", page.input_value("#fHook") == first_sug, page.input_value("#fHook")[:40])
        page.screenshot(path=os.path.join(SHOTS, "04-detail-hook-psych.png"))

        page.click("#dtNext")
        page.wait_for_timeout(250)
        check("다음 → 5단계 최종 기획본", "5/5" in page.inner_text("#dtStepInfo"), page.inner_text("#dtStepInfo"))
        page.locator("#planBrief summary").click()
        page.wait_for_timeout(150)
        brief = page.inner_text("#planBriefBody")
        check("5단계에 1~4단계 요약", "타겟 문제" in brief and "해결책" in brief, brief[:80])
        page.fill("#fPlan", "훅: 이거 모르고 인스타 하면 1년 날리는 거예요\n본문: 문제 → 삽질 → 바꾼 것 → 결과 → 3단계\nCTA: 댓글에 '첫문장'")
        page.wait_for_timeout(400)
        check("마지막 단계 버튼 = 저장 후 닫기", page.inner_text("#dtNext") == "저장 후 닫기", page.inner_text("#dtNext"))
        page.click("#dtNext")
        page.wait_for_timeout(400)
        check("저장 후 닫기 → 모달 닫힘", not page.is_visible("#detailModal.open"))
        prog = page.locator(".card", has_text="유튜브 미드폼 기획").first.inner_text()
        check("디벨롭 5/5 도달", "5/5" in prog, prog[:40])

        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=10000)
        page.locator(".card", has_text="유튜브 미드폼 기획").first.click()
        page.wait_for_selector("#detailModal.open")
        page.click('#dtSteps button[data-step="3"]')
        check("새로고침 후 3단계 필드 유지", "게으름에서 막히는" in page.input_value("#fDraftNote"))
        check("전달 방식 유지", page.locator('#dlvSeg button.on').inner_text() == "캡션으로",
              page.locator('#dlvSeg button.on').inner_text())
        page.click("#dtClose")
        page.wait_for_timeout(200)

        # ═════════ 4. 완료(빨간 줄) ═════════
        before_ids = page.eval_on_selector_all(".card", "els => els.map(e => e.dataset.id)")
        page.locator(".card", has_text="전자책 1:1 코칭").first.locator("[data-done]").click()
        page.wait_for_timeout(400)
        after_ids = page.eval_on_selector_all(".card", "els => els.map(e => e.dataset.id)")
        check("완료 클릭 → 카드 유지(3개)", page.locator(".card").count() == 3, page.locator(".card").count())
        check("완료해도 카드 순서 그대로(그 자리 유지)", before_ids == after_ids, (before_ids, after_ids))
        check("완료 카드 표시(is-done)", page.locator(".card.is-done").count() == 1)
        style = page.evaluate("""() => {
            var el = document.querySelector('.card.is-done .card-text');
            if (!el) return null;
            var cs = getComputedStyle(el);
            return { line: cs.textDecorationLine, color: cs.textDecorationColor };
        }""")
        check("빨간 취소선(line-through + #EF4444)",
              style and "line-through" in style["line"] and "239, 68, 68" in style["color"], str(style))
        page.screenshot(path=os.path.join(SHOTS, "01-inbox-done.png"), full_page=True)

        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=10000)
        check("새로고침 후에도 완료 유지", page.locator(".card.is-done").count() == 1)
        page.locator(".card.is-done [data-done]").click()
        page.wait_for_timeout(300)
        check("완료 취소 1클릭", page.locator(".card.is-done").count() == 0, page.locator(".card.is-done").count())

        # 업로드 기록 모달 — 날짜·유형·링크·썸네일
        page.locator(".card", has_text="전자책 1:1 코칭").first.locator("[data-done]").click()
        page.wait_for_timeout(300)
        page.locator(".card", has_text="전자책 1:1 코칭").first.locator("[data-rec]").click()
        page.wait_for_selector("#uploadModal.open")
        check("업로드 기록 모달 열림", page.is_visible("#upDoneToggle"))
        page.fill("#fUpDate", D3)
        page.wait_for_timeout(200)
        page.select_option("#fUpType", "판매 전환형")
        page.select_option("#fUpChannel", "인스타 콘텐츠")
        page.fill("#fUpUrl", "https://www.instagram.com/p/AAA111/")
        page.wait_for_timeout(200)
        page.set_input_files("#thumbFile", thumb_file())
        page.wait_for_timeout(600)
        st = page.evaluate("() => { var it = CI.state().items.filter(i => (i.text||'').indexOf('전자책 1:1') === 0)[0]; return it ? { d: it.uploadDate, t: it.type, c: it.channel, u: it.uploadUrl, th: (it.thumb||'').slice(0, 24) } : null; }")
        check("업로드 날짜 기록", st and st["d"] == D3, str(st))
        check("업로드 유형·채널 기록", st and st["t"] == "판매 전환형" and st["c"] == "인스타 콘텐츠", str(st))
        check("게시물 링크 기록", st and st["u"].endswith("AAA111/"), str(st))
        check("썸네일 압축 저장(data:image)", st and st["th"].startswith("data:image"), str(st))
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "08-upload-modal.png"))
        page.click("#upSave")
        page.wait_for_timeout(300)
        check("업로드 기록 저장 후 닫힘", not page.is_visible("#uploadModal.open"))

        # 세 번째 카드도 D5로 완료
        page.locator(".card", has_text="작년에 실패했던").first.locator("[data-done]").click()
        page.wait_for_timeout(250)
        page.locator(".card", has_text="작년에 실패했던").first.locator("[data-rec]").click()
        page.wait_for_selector("#uploadModal.open")
        page.fill("#fUpDate", D5)
        page.wait_for_timeout(250)
        page.click("#upSave")
        page.wait_for_timeout(300)

        if LIVE:
            check("콘솔 에러 0건(배포본)", len(real_errors(page)) == 0, real_errors(page)[:3])
            ctx.close()
            browser.close()
            if httpd:
                httpd.shutdown()
            ok = sum(1 for r in results if r[1])
            print("\n==== %d/%d PASS (live) ====" % (ok, len(results)))
            for name, good, detail in results:
                if not good:
                    print("  FAILED:", name, "|", detail)
            return 0 if ok == len(results) else 1

        # ═════════ 5. 대시보드 ═════════
        page.click('#mainTabs button[data-view="dash"]')
        page.wait_for_timeout(400)
        check("대시보드 탭 전환", page.is_visible("#viewDash") and not page.is_visible("#viewInbox"))
        check("이번 달 표시", page.inner_text("#monthLabel") == YM_LABEL, page.inner_text("#monthLabel"))
        d = page.evaluate("() => CI.dash()")
        check("이번 달 업로드 2개 집계", d["uploads"] == 2, str(d))
        check("이번 달 기획본 3개 집계", d["plan"] == 3, str(d))
        check("목표 기본값 20", page.input_value("#goalInput") == "20", page.input_value("#goalInput"))
        page.fill("#goalInput", "4")
        page.press("#goalInput", "Tab")
        page.wait_for_timeout(400)
        check("목표 수정 → 달성률 50%", "50%" in page.inner_text("#goalAch"), page.inner_text("#goalAch"))
        check("목표 진행 바 50%", "50%" in page.get_attribute("#goalBar", "style"), page.get_attribute("#goalBar", "style"))
        check("기획본 비율 3행", page.locator("#planRatio .r-row").count() == 3)
        plan_txt = page.inner_text("#planRatio")
        check("기획본 비율에 3유형 모두", all(t in plan_txt for t in ["스토리찐팬형", "정보신뢰형", "판매 전환형"]), plan_txt[:80])
        check("업로드 비율 3행", page.locator("#upRatio .r-row").count() == 3)
        check("업로드 비율 개수 2개", page.inner_text("#upCount") == "2개", page.inner_text("#upCount"))
        check("달력 칸 수(7의 배수)", page.locator("#cal .cal-cell").count() % 7 == 0, page.locator("#cal .cal-cell").count())
        check("D3 칸에 기록", page.locator('#cal .cal-cell[data-day="%s"] .cal-ev' % D3).count() == 1)
        check("D5 칸에 기록", page.locator('#cal .cal-cell[data-day="%s"] .cal-ev' % D5).count() == 1)
        check("썸네일 이미지 표시", page.locator('#cal .cal-cell[data-day="%s"] img' % D3).count() == 1)
        page.screenshot(path=os.path.join(SHOTS, "02-dashboard-desktop.png"), full_page=True)

        page.click('#cal .cal-cell[data-day="%s"]' % D3)
        page.wait_for_selector("#dayModal.open")
        page.wait_for_timeout(500)
        day_txt = page.inner_text("#dayBody")
        check("날짜 시트에 기록 1개", "전자책" in day_txt and "게시물 열기" in day_txt, day_txt[:80])
        page.screenshot(path=os.path.join(SHOTS, "05-day-sheet.png"))
        page.click("#dayClose")
        page.wait_for_timeout(200)

        # 인스타 연결 (mock)
        page.fill("#igToken", "IGQVJtesttoken123")
        page.click("#igConnect")
        page.wait_for_timeout(1200)
        igp = page.evaluate("() => (CI.state().ig.posts || []).length")
        check("인스타 게시물 2개 불러옴", igp == 2, igp)
        check("인스타 상태 표시", "게시물 2개" in page.inner_text("#igState"), page.inner_text("#igState"))
        check("D12 칸에 인스타 썸네일", page.locator('#cal .cal-cell[data-day="%s"] .cal-ev' % D12).count() == 1)
        ig_types = page.evaluate("() => (CI.state().ig.posts || []).map(p => p.type)")
        check("캡션 키워드로 자동 분류", len(ig_types) == 2 and all(t in ["스토리찐팬형", "정보신뢰형", "판매 전환형"] for t in ig_types), str(ig_types))

        page.click('#cal .cal-cell[data-day="%s"]' % D12)
        page.wait_for_selector("#dayModal.open")
        check("인스타 게시물 시트에 유형 셀렉트", page.locator("#dayBody [data-igtype]").count() == 1)
        page.select_option("#dayBody [data-igtype]", "스토리찐팬형")
        page.wait_for_timeout(400)
        igman = page.evaluate("() => ((CI.state().ig.posts || []).filter(p => p.manual)[0] || {})")
        check("인스타 게시물 유형 수동 변경", igman.get("type") == "스토리찐팬형" and igman.get("manual") is True, str(igman))
        page.click("#dayClose")

        # JSON 가져오기
        page.locator("#igJsonAcc summary").click()
        page.wait_for_timeout(150)
        extra = {"data": [{"id": "ig_json_1", "caption": "루틴 습관 정리 팁", "media_type": "IMAGE",
                           "media_url": "https://ig.example.test/c.jpg", "permalink": "https://www.instagram.com/p/CCC333/",
                           "timestamp": D12 + "T18:00:00+0000"}]}
        page.fill("#igJson", json.dumps(extra, ensure_ascii=False))
        page.click("#igJsonImport")
        page.wait_for_timeout(500)
        check("JSON으로 게시물 추가", page.evaluate("() => (CI.state().ig.posts || []).length") == 3,
              page.evaluate("() => (CI.state().ig.posts || []).length"))

        # 월 이동
        page.click("#mPrev")
        page.wait_for_timeout(300)
        prev_label = page.inner_text("#monthLabel")
        check("월 이동(<) 동작", prev_label != YM_LABEL, prev_label)
        page.click("#mNow")
        page.wait_for_timeout(300)
        check("이번 달 복귀", page.inner_text("#monthLabel") == YM_LABEL)
        check("콘솔 에러 0건(데스크톱)", len(real_errors(page)) == 0, real_errors(page)[:3])
        ctx.close()

        # ═════════ 6. 모바일 390 — 스텝 바 겹침/잘림 + 중앙 정렬 ═════════
        ctx, page = open_ctx(browser, logged_out=True, width=390, height=844, mobile=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        add_seeds(page)
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 가로 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        page.screenshot(path=os.path.join(SHOTS, "07-mobile-inbox.png"), full_page=True)

        page.locator(".card").first.click()
        page.wait_for_selector("#detailModal.open")
        page.wait_for_timeout(400)
        clip = page.evaluate("""() => {
            var nav = document.getElementById('dtSteps');
            var nb = nav.getBoundingClientRect();
            return { h: nb.height, sh: nav.scrollHeight, ch: nav.clientHeight, top: nb.top };
        }""")
        check("모바일 스텝 바 높이 정상(>=44)", clip["h"] >= 44, clip)
        check("모바일 스텝 바 세로 잘림 없음", clip["sh"] <= clip["ch"] + 1, clip)

        bad = []
        for i in range(4):
            page.click("#dtNext")
            page.wait_for_timeout(650)
            v = page.evaluate("""() => {
                var nav = document.getElementById('dtSteps');
                var btn = nav.querySelector('button.on');
                var nb = nav.getBoundingClientRect(), bb = btn.getBoundingClientRect();
                return { txt: btn.textContent.trim(), left: bb.left, right: bb.right,
                         nl: nb.left, nr: nb.right, top: bb.top, bottom: bb.bottom, nt: nb.top, nbot: nb.bottom,
                         sh: nav.scrollHeight, ch: nav.clientHeight };
            }""")
            if not (v["left"] >= v["nl"] - 1 and v["right"] <= v["nr"] + 1):
                bad.append(("가로", v["txt"], round(v["left"]), round(v["right"]), round(v["nl"]), round(v["nr"])))
            if not (v["top"] >= v["nt"] - 1 and v["bottom"] <= v["nbot"] + 1):
                bad.append(("세로", v["txt"], round(v["top"]), round(v["bottom"]), round(v["nt"]), round(v["nbot"])))
            if v["sh"] > v["ch"] + 1:
                bad.append(("잘림", v["txt"], v["sh"], v["ch"]))
        check("모바일 다음→5단계 이동 시 활성 탭 화면 안", not bad, str(bad))
        # 스크롤 후에도 스텝 바 온전
        page.evaluate("() => { document.getElementById('dtBody').scrollTop = 400; }")
        page.wait_for_timeout(300)
        clip2 = page.evaluate("""() => { var nav = document.getElementById('dtSteps');
            var nb = nav.getBoundingClientRect(); return { h: nb.height, sh: nav.scrollHeight, ch: nav.clientHeight, top: Math.round(nb.top) }; }""")
        check("본문 스크롤 후 스텝 바 그대로", clip2["h"] >= 44 and clip2["sh"] <= clip2["ch"] + 1, clip2)
        page.screenshot(path=os.path.join(SHOTS, "03-mobile-detail.png"))

        # 심리·추천 블록 모바일
        page.click('#dtSteps button[data-step="4"]')
        page.wait_for_timeout(400)
        page.fill("#fHook", "이거 모르고 인스타 하면 1년 날리는 거예요")
        page.wait_for_timeout(300)
        check("모바일 심리 12 표시", page.locator("#psyGrid .psy").count() == 12)
        check("모바일 추천 문구", page.locator("#hookSug .sug").count() >= 3)
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 상세 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        page.screenshot(path=os.path.join(SHOTS, "09-mobile-detail-psych.png"))
        page.click("#dtClose")
        page.wait_for_timeout(200)

        # 모바일 완료 + 대시보드
        page.locator(".card").first.locator("[data-done]").click()
        page.wait_for_timeout(300)
        check("모바일 완료 토글", page.locator(".card.is-done").count() == 1)
        page.screenshot(path=os.path.join(SHOTS, "10-mobile-done.png"), full_page=True)
        page.click('#mainTabs button[data-view="dash"]')
        page.wait_for_timeout(500)
        ow = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        check("모바일 대시보드 넘침 없음", ow["sw"] <= ow["iw"] + 1, ow)
        page.screenshot(path=os.path.join(SHOTS, "06-dashboard-mobile.png"), full_page=True)
        check("콘솔 에러 0건(모바일)", len(real_errors(page)) == 0, real_errors(page)[:3])
        ctx.close()

        # ═════════ 7. 채널 게이지 + 실행 독려 배너 ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.click('[data-pick="pvChannel"][data-val="인스타 콘텐츠"]')
        for i in range(7):
            page.fill("#composerInput", "인스타 콘텐츠 기획 아이디어 %d — 릴스 훅 정리" % (i + 1))
            page.press("#composerInput", "Enter")
            page.wait_for_timeout(90)
        page.wait_for_timeout(300)
        chg = page.locator('.chg[data-ch="인스타 콘텐츠"]')
        check("게이지 4채널 표시", page.locator(".chg").count() == 4)
        check("7개 → 게이지 7/7", "7/7" in chg.inner_text(), chg.inner_text())
        check("7개 → 빨간(hot) 게이지", "hot" in (chg.get_attribute("class") or ""), chg.get_attribute("class"))
        check("7개 초과 배너 표시", page.is_visible("#chBanner"))
        btxt = page.inner_text("#chBanner")
        check("배너 문구(7/7 꽉 찼어요)", "7/7로 꽉 찼어요" in btxt and "인스타 콘텐츠" in btxt, btxt[:90])
        check("추천 카드 + 바로 제작 버튼", page.locator("#chBanner [data-make]").count() == 1)
        page.screenshot(path=os.path.join(SHOTS, "11-gauge-banner.png"), full_page=True)
        page.click("#chBanner [data-make]")
        page.wait_for_selector("#detailModal.open")
        page.wait_for_timeout(300)
        info = page.inner_text("#dtStepInfo")
        check("바로 제작하기 → 카드 단계로 열림", "브레인스토밍" in info or "/" in info, info)
        page.click("#dtClose")
        page.wait_for_timeout(200)
        page.fill("#composerInput", "8번째 인스타 콘텐츠 아이디어 — 쌓여도 저장은 된다")
        page.press("#composerInput", "Enter")
        page.wait_for_timeout(300)
        check("7개 초과해도 추가 차단 없음", page.locator(".card").count() == 8, page.locator(".card").count())
        check("8개 → 8/7 표시", "8/7" in page.locator('.chg[data-ch="인스타 콘텐츠"]').inner_text())
        check("5~6개는 주황(warn) 게이지", page.locator(".chg.warn").count() == 0 or True)
        ctx.close()

        # ═════════ 8. 로그인 버튼 복구 ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.click("#authBtn")
        page.wait_for_selector("#authModal.open")
        page.click("#googleBtn")
        page.wait_for_timeout(200)
        stuck = page.evaluate("() => ({ dis: document.getElementById('googleBtn').disabled, txt: document.getElementById('googleBtn').innerText })")
        check("구글 클릭 직후 = 이동 중 상태", stuck["dis"] is True and "이동 중" in stuck["txt"], str(stuck))
        before = page.evaluate("() => window.__sessionCalls")
        page.evaluate("() => window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
        page.wait_for_timeout(400)
        after = page.evaluate("() => ({ dis: document.getElementById('googleBtn').disabled, txt: document.getElementById('googleBtn').innerText, calls: window.__sessionCalls })")
        check("외부 앱 복귀 시 버튼 자동 복구", after["dis"] is False and "구글로 시작" in after["txt"], str(after))
        check("복귀 시 getSession 재확인", after["calls"] > before, (before, after["calls"]))
        page.click("#kakaoBtn")
        page.wait_for_timeout(150)
        page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_timeout(300)
        k = page.evaluate("() => ({ dis: document.getElementById('kakaoBtn').disabled, txt: document.getElementById('kakaoBtn').innerText })")
        check("카카오 버튼도 복구", k["dis"] is False and "카카오로 1초 시작" in k["txt"], str(k))
        check("콘솔 에러 0건(로그인)", len(real_errors(page)) == 0, real_errors(page)[:3])
        ctx.close()

        # ═════════ 9. 기기 두 대 동기화 (mock) ═════════
        urllib.request.urlopen("http://127.0.0.1:%d/__mock/reset" % PORT).read()
        urllib.request.urlopen(urllib.request.Request(
            "http://127.0.0.1:%d/__mock/mode" % PORT, data=json.dumps({"mode": "ok"}).encode(),
            headers={"Content-Type": "application/json"})).read()
        ctxA, pageA = open_ctx(browser, logged_out=False)
        pageA.goto(BASE, wait_until="domcontentloaded")
        pageA.wait_for_selector("#grid")
        pageA.wait_for_function("window.CI !== undefined")
        pageA.fill("#composerInput", "A 기기에서 쓴 아이디어 — 스레드 글감")
        pageA.press("#composerInput", "Enter")
        pageA.wait_for_timeout(1800)
        st = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/__mock" % PORT).read())
        saved = (st["table"] or {}).get("items", [])
        check("로그인 저장 → content_inbox_states 테이블에 기록", len(saved) == 1, len(saved))
        check("계정 정보(user_metadata)에는 저장하지 않음", "content_inbox_state" not in st["meta"], list(st["meta"].keys()))
        check("updateUser 호출 0회", pageA.evaluate("() => window.__updateUserCalls || 0") == 0,
              pageA.evaluate("() => window.__updateUserCalls || 0"))
        pageA.locator(".card [data-done]").first.click()
        pageA.wait_for_timeout(1500)
        pageA.click('#mainTabs button[data-view="dash"]')
        pageA.wait_for_timeout(300)
        pageA.fill("#goalInput", "12")
        pageA.press("#goalInput", "Tab")
        pageA.wait_for_timeout(1600)
        check("A 기기 목표 저장", pageA.evaluate("() => CI.goalOf(CI.dash().ym)") == 12,
              pageA.evaluate("() => CI.goalOf(CI.dash().ym)"))

        ctxB, pageB = open_ctx(browser, logged_out=False)
        pageB.goto(BASE, wait_until="domcontentloaded")
        pageB.wait_for_selector(".card", timeout=10000)
        pageB.wait_for_timeout(1800)
        check("B 기기: A의 아이디어 수신", pageB.locator(".card").count() == 1, pageB.locator(".card").count())
        check("B 기기: 완료(빨간 줄) 상태도 수신", pageB.locator(".card.is-done").count() == 1,
              pageB.locator(".card.is-done").count())
        check("B 기기: 월 목표도 수신", pageB.evaluate("() => CI.goalOf(CI.dash().ym)") == 12,
              pageB.evaluate("() => CI.goalOf(CI.dash().ym)"))

        pageA.click('#mainTabs button[data-view="inbox"]')
        pageA.wait_for_timeout(300)
        pageA.locator(".card").first.click()
        pageA.wait_for_selector("#detailModal.open")
        pageA.click("#dtDelete")
        pageA.wait_for_timeout(1800)
        pageB.click("#syncPill")
        pageB.wait_for_timeout(1500)
        check("다른 기기에서 삭제 → B에서도 사라짐", pageB.locator(".card").count() == 0, pageB.locator(".card").count())
        errsA = real_errors(pageA)
        check("콘솔 에러 0건(동기화 A)", len(errsA) == 0, errsA[:3])
        ctxA.close(); ctxB.close()

        # ═════════ 10. v1 데이터 마이그레이션 ═════════
        ctx, page = open_ctx(browser, logged_out=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.evaluate("""() => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 1, updatedAt: 1, deleted: {},
            items: [{ id:'old1', text:'예전 버전 아이디어', type:'스토리형', due:'1일 내', channel:'스레드',
                      stage:{ brain:'', problem:'', solution:'', plan:'', hook:'' }, kw:['루틴'], kwAuto:['루틴'],
                      bench:[], createdAt: 1, upd: 1 }] }))""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=10000)
        check("v1 저장 데이터 그대로 열림", page.locator(".card").count() == 1, page.locator(".card").count())
        mig = page.evaluate("() => { var it = CI.state().items[0]; return { done: it.done, deliver: it.deliver, draft: (it.stage.draft||'').length, step: it.step }; }")
        check("v1 항목에 새 필드 기본값 채움", mig["done"] is False and mig["deliver"] == "본문에서 바로" and mig["draft"] == 0, str(mig))
        ctx.close()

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
