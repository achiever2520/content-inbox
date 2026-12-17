"""콘텐츠 인박스 v9 검증 — 대시보드 '제작 트래킹'(기획 · 촬영 · 편집 · 업로드).

확인 항목
 ① 대시보드 상단 '오늘의 제작 현황' 4단계 — 오늘/이번 주/이번 달 숫자
 ② 이번 주 흐름(월~일 7칸 · 하루 4칸) 막대 · 오늘 강조 · 막대를 누르면 그 날 기록 펼침
 ③ 일별 기록 — 날짜별 기획/촬영/편집/업로드 개수, 오늘 행, 펼치기
 ④ 기획 완료 = 3단계 '해결책'을 처음 쓴 순간에 plannedAt 자동 기록(한 번만) — 원문만 던진 것은 아님
 ⑤ 촬영 · 편집 · 업로드를 원탭으로 기록/해제 (대시보드 · 달력 날짜 시트 · 상세 모달 모두)
 ⑥ 업로드 완료 = 기존 인박스 '완료'(done:true · 빨간 줄 · 업로드 달력)와 같은 값
 ⑦ 기록 날짜 바꾸기(기본 오늘) · '오늘' 버튼 · 달력 날짜 칸의 기획/촬영/편집/업로드 배지
 ⑧ 달력에서 날짜 → 그날 콘텐츠 목록 → 콘텐츠를 누르면 상세 수정 모달
 ⑨ 기존 데이터 100% 보존 — 본문·stage(brain/caption/cta/solution)·done/uploadDate, 옛 유형 이름 호환
 ⑩ 새 필드는 선택 필드(plannedAt·filmedAt·editedAt·uploadedAt) — 없던 항목도 집계, ISO 문자열 수용
 ⑪ 백업 안내 바('#backupBar') — 로그인 상태에서는 뜨지 않는다
 ⑫ 1단계 '레퍼런스 링크' + 내 키워드로 유튜브 조회수순/Shorts순 검색
 ⑬ 캡션·CTA 메모 글자수 카운터에는 🎙️ 나레이션 없음
 ⑭ 유형 이름 — 스토리찐팬형 / 정보신뢰형 / 판매 전환형 (옛 '스토리형'·'정보 전달형' 호환)
 ⑮ 390px 모바일 · 1280px 데스크톱 배치/가로 넘침 · 콘솔 에러 0

실행: python3 projects/content-inbox/verify_track.py
"""
import datetime
import functools
import http.server
import json
import os
import socketserver
import threading
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8793
BASE = "http://127.0.0.1:%d/" % PORT
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-track"
os.makedirs(SHOTS, exist_ok=True)

NOW = datetime.datetime.now()
TODAY = NOW.strftime("%Y-%m-%d")
YM = NOW.strftime("%Y-%m")


def day(offset):
    return (NOW + datetime.timedelta(days=offset)).strftime("%Y-%m-%d")


def ms(offset, hour=10):
    d = (NOW + datetime.timedelta(days=offset)).replace(hour=hour, minute=0, second=0, microsecond=0)
    return int(d.timestamp() * 1000)


def short(k):
    return "%d.%s" % (int(k[5:7]), k[8:10])


results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


# ───────────────────────── 가짜 Supabase (로그인 상태 재현) ─────────────────────────
STORE = {"meta": {}, "table": None, "tableMode": "missing"}
LOCK = threading.Lock()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, directory=None, **kw):
        super().__init__(*a, directory=directory or ROOT, **kw)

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
                STORE.update({"meta": {}, "table": None, "tableMode": "missing"})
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
                STORE["table"] = body.get("state")
                return self._json({"ok": True})
        return self._json({"ok": False}, 404)


MOCK_JS = r"""
(function(){
  var LOGGED_OUT = __LOGGED_OUT__;
  function mkUser(meta){ return { id:"u1", email:"test@content.test", user_metadata: meta || {} }; }
  var session = LOGGED_OUT ? null : { access_token:"t", user: mkUser({}) };
  function read(){ return fetch("/__mock?ts=" + Date.now() + Math.random(), {cache:"no-store"}).then(function(r){ return r.json(); }); }
  function post(p, b){ return fetch(p + "?ts=" + Date.now() + Math.random(), {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(b)}).then(function(r){ return r.json(); }); }
  function tableQ(){
    var q = {};
    q.select = function(){ return q; };
    q.eq = function(){ return q; };
    q.maybeSingle = function(){
      return read().then(function(st){ return { data: st.table ? { state: st.table } : null, error:null }; });
    };
    q.upsert = function(row){ return post("/__mock/table", row).then(function(){ return { error:null }; }); };
    return q;
  }
  var auth = {
    getSession: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    onAuthStateChange: function(cb){ window.__authCb = cb; return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){ return read().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; }); },
    updateUser: function(payload){
      return post("/__mock/meta", (payload && payload.data) || {}).then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; });
    },
    signOut: function(){ session = null; if (window.__authCb) window.__authCb("SIGNED_OUT", null); return Promise.resolve({ error:null }); },
    signInWithPassword: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    signUp: function(){ return Promise.resolve({ data:{ session: session }, error:null }); },
    signInWithOAuth: function(opts){ return Promise.resolve({ data:{ url:"about:blank" }, error:null }); }
  };
  window.supabase = { createClient: function(){ return { auth: auth, from: function(){ return tableQ(); } }; } };
})();
"""


def mock_js(logged_out):
    return MOCK_JS.replace("__LOGGED_OUT__", "true" if logged_out else "false")


# ───────────────────────── 시드 데이터 ─────────────────────────
LEGACY_BRAIN = "예전 브레인스토밍 메모 — 릴스 3초에 숫자로 손실 경고."
CAPTION = "캡션 초안 — 릴스에 다 못 담은 3가지는 캡션에 번호로."
CTA = "무료 자료 '릴스 훅 30개' → 프로필 링크 → 1:1 세팅 신청 폼."
SOLUTION = "첫 문장만 3패턴(숫자·손실·질문)으로 바꿔 쓴다."
PLAN = "훅: 3개월 만에 팔로워 4만 / 본문: 바꾼 건 첫 문장 하나 / CTA: 댓글 '훅'"


def item(i, text, created, **kw):
    d = {
        "id": "v9-%d" % i, "text": text, "url": "", "type": "정보 전달형", "due": "1주일 내",
        "channel": "스레드", "star": False,
        "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "",
                  "draft": "", "plan": "", "hook": ""},
        "kw": [], "kwAuto": [], "bench": [], "createdAt": created, "upd": created,
    }
    d.update(kw)
    return d


def sol(**kw):
    """3단계 해결책까지 쓴 기획본 = 기획 완료"""
    st = {"brain": "", "caption": "", "cta": "", "problem": "방향이 맞는지 확신이 없어 멈춘 사람",
          "solution": SOLUTION, "draft": "", "plan": PLAN, "hook": ""}
    sub = kw.pop("stage", None)
    if sub:
        st.update(sub)
    st.update({k: v for k, v in kw.items() if k in st})
    return st


ITEMS = [
    # 오늘: 해결책까지 쓴 기획본 2개 + 원문만 던진 것 1개
    item(1, "릴스 훅: 3개월 만에 팔로워 4만, 내가 바꾼 건 첫 문장 하나였다", ms(0),
         stage=sol(caption=CAPTION, cta=CTA)),
    item(2, "전자책 1:1 코칭 신청 마감 오늘 자정! 얼리버드 할인 쿠폰", ms(0, 9), stage=sol()),
    item(3, "초보 직장인 3가지 습관 루틴 정리 — 유튜브 미드폼", ms(0, 8)),
    # 어제 · 그제: 기획 완료(+그제 것은 어제 촬영·편집)
    item(4, "내가 작년에 실패했던 경험 이야기 — 스레드에 쓸 글", ms(-1), stage=sol()),
    item(5, "SNS 수익화 3단계 구조 총정리", ms(-2), stage=sol(), filmedAt=day(-1), editedAt=day(-1)),
    # v8 이전에 완료 처리한 항목 — done + uploadDate만 있고 plannedAt 없음(해결책은 있음)
    item(6, "무료자료 배포 공지 — 댓글 CTA", ms(-6, 9), stage=sol(), done=True, doneAt=ms(-5), uploadDate=day(-5), upd=ms(-5)),
    # 예전 '브레인스토밍 메모'만 있는 항목 — 해결책 없음 = 기획 전
    item(7, "지난달 아이디어 — 옛 메모 보존 확인", ms(-40), stage={"brain": LEGACY_BRAIN}),
]


def snapshot(ig_posts=None):
    return {"v": 2, "updatedAt": 1700000000000, "deleted": {}, "items": json.loads(json.dumps(ITEMS)),
            "ig": {"handle": "@sns_value", "posts": ig_posts or [], "at": 0}, "goals": {}}


def start_server():
    handler = functools.partial(Handler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


IG_POSTS = [
    {"id": "ig_1", "caption": "릴스 훅 3개월 만에 팔로워 4만 — 인스타 릴스 후킹", "media_type": "IMAGE",
     "media_url": "https://ig.example.test/1.jpg", "permalink": "https://www.instagram.com/p/IGAAA1/",
     "timestamp": day(-1) + "T09:00:00+0000"},
    {"id": "ig_2", "caption": "전자책 코칭 신청 마감! 얼리버드 쿠폰", "media_type": "VIDEO",
     "thumbnail_url": "https://ig.example.test/2.jpg", "permalink": "https://www.instagram.com/p/IGBBB2/",
     "timestamp": day(-3) + "T12:30:00+0000"},
]
IG_CALLS = []


def open_page(browser, w, h, logged_out=False, with_mock=True):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                              is_mobile=w <= 700, has_touch=w <= 700, locale="ko-KR",
                              timezone_id="Asia/Seoul")
    if with_mock:
        ctx.add_init_script(mock_js(logged_out))
        ctx.route("**cdn.jsdelivr.net/npm/@supabase/**", lambda route: route.abort())
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.errs = errs
    return ctx, page


def clean(errs):
    return [e for e in errs if "favicon" not in e and "ERR_" not in e
            and "Failed to load resource" not in e and "supabase" not in e.lower()]


def boot(page, data=None):
    page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#grid", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    if data is not None:
        page.evaluate("s => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", data)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=30000)
        page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(400)


def go_dash(page):
    page.click('#mainTabs button[data-view="dash"]')
    page.wait_for_selector("#tkSum", state="visible", timeout=10000)
    page.wait_for_timeout(350)


def store(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1') || '{}')")


def find(page, iid):
    return page.evaluate("id => (CI.state().items || []).filter(x => x.id === id)[0] || null", iid)


def track(page):
    return page.evaluate("() => { var t = CI.track(); delete t.byDay; return t; }")


def pill(page, iid, kind, sel="[data-tkset]"):
    return page.locator('%s[data-tkset="%s"][data-id="%s"]' % ("[data-tkset]" if sel == "[data-tkset]" else sel, kind, iid))


def cells(page, k):
    return page.evaluate("""d => Array.prototype.map.call(document.querySelectorAll('.cal-cell[data-day="' + d + '"] .tkb'),
        function(e){ return e.className.replace('tkb ', '') + ':' + e.textContent })""", k)


def run():
    httpd = start_server()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-dev-shm-usage"])

        # ═════════ 모바일 390 — 요약 · 주간 · 원탭 기록 ═════════
        ctx, page = open_page(browser, 390, 844)
        boot(page, snapshot())
        go_dash(page)

        # ① 오늘 요약 (4단계)
        check("요약: 오늘 날짜 표시", (TODAY[5:7] + "월 " + TODAY[8:10] + "일") in page.inner_text("#tkSumDate"),
              page.inner_text("#tkSumDate"))
        check("요약: 4단계 칸", page.locator(".tk-sum-grid .tk-stat").count() == 4,
              page.locator(".tk-sum-grid .tk-stat").count())
        check("요약: 오늘 기획 2 (해결책 쓴 2개 · 원문만 던진 1개 제외)", page.inner_text("#tkTodayPlan") == "2",
              page.inner_text("#tkTodayPlan"))
        check("요약: 오늘 촬영 0", page.inner_text("#tkTodayFilm") == "0", page.inner_text("#tkTodayFilm"))
        check("요약: 오늘 편집 0", page.inner_text("#tkTodayEdit") == "0", page.inner_text("#tkTodayEdit"))
        check("요약: 오늘 업로드 0", page.inner_text("#tkTodayUp") == "0", page.inner_text("#tkTodayUp"))
        t = track(page)
        check("요약: 이번 주 기획 4 · 촬영 1 · 편집 1", (t["weekPlan"], t["weekFilm"], t["weekEdit"]) == (4, 1, 1),
              (t["weekPlan"], t["weekFilm"], t["weekEdit"]))
        check("요약: 이번 달 기획 5 (예전 완료 항목 포함)", t["monthPlan"] == 5, t["monthPlan"])
        check("요약: 이번 달 업로드 1", t["monthUp"] == 1, t["monthUp"])
        check("요약: 주간 전환 요약 줄", "이번 주 기획" in page.inner_text("#tkSumFoot"), page.inner_text("#tkSumFoot"))

        # ② 이번 주 흐름
        cols = page.locator("#tkWeek .tk-col")
        check("주간: 7칸", cols.count() == 7, cols.count())
        labels = [c.strip() for c in cols.all_inner_texts()]
        check("주간: 월~일 라벨", labels[0].startswith("월") and labels[-1].startswith("일"), labels[:2])
        check("주간: 하루 4칸 막대", page.locator("#tkWeek .tk-col").first.locator("i").count() == 4)
        check("주간: 오늘 칸 강조", page.locator("#tkWeek .tk-col.today").count() == 1)
        check("주간: 기획 막대 높이 > 0", page.evaluate(
            "() => parseFloat(document.querySelector('#tkWeek .tk-col.today .b-plan').style.height) > 0"))

        # ③ 일별 기록
        check("일별: 오늘 행", page.locator('#tkDays .tk-dayrow.today').count() == 1)
        page.click('#tkDays .tk-dayrow[data-day="%s"] .tk-dayhead' % TODAY)
        page.wait_for_timeout(300)
        body = page.inner_text('#tkDays .tk-dayrow[data-day="%s"] .tk-daybody' % TODAY)
        check("일별: 오늘 행 펼침", page.locator('#tkDays .tk-dayrow[data-day="%s"] .tk-daybody' % TODAY).count() == 1)
        check("일별: 펼친 목록에 기획 2", "기획 2" in body, body[:80])

        # ⑦ 달력 배지
        check("달력: 오늘 칸에 기획 배지", "plan:기2" in cells(page, TODAY), cells(page, TODAY))
        check("달력: 어제 칸에 촬영·편집 배지", "film:촬1" in cells(page, day(-1)) and "edit:편1" in cells(page, day(-1)),
              cells(page, day(-1)))
        check("달력: 업로드한 날에 업 배지", "up:업1" in cells(page, day(-5)), cells(page, day(-5)))
        page.screenshot(path=os.path.join(SHOTS, "mobile-390-track-top.png"))
        page.locator("#tkSum").screenshot(path=os.path.join(SHOTS, "mobile-390-summary.png"))
        page.locator(".cal-pane").screenshot(path=os.path.join(SHOTS, "mobile-390-calendar.png"))

        # ④ 기획 = 3단계 해결책
        check("체크: 기본 기록 날짜 = 오늘", page.input_value("#tkDateInput") == TODAY, page.input_value("#tkDateInput"))
        check("체크: 미완료 6개", page.inner_text("#tkCheckSub") == "미완료 6개", page.inner_text("#tkCheckSub"))
        check("체크: 원문만 던진 항목은 '기획 전'", pill(page, "v9-3", "plan").inner_text() == "기획 전",
              pill(page, "v9-3", "plan").inner_text())
        check("체크: 해결책 쓴 항목은 날짜 표시", pill(page, "v9-1", "plan").inner_text() == "기획 " + short(TODAY),
              pill(page, "v9-1", "plan").inner_text())
        check("체크: 항목마다 4개 버튼", page.locator('.tk-item[data-id="v9-1"] .tk-pill').count() == 4,
              page.locator('.tk-item[data-id="v9-1"] .tk-pill').count())
        pill(page, "v9-3", "plan").click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(500)
        check("기획 전 누르면 3단계 해결책으로 이동", "3/5" in page.inner_text("#dtStepInfo"), page.inner_text("#dtStepInfo"))
        page.fill("#fSolution", "매일 아침 10분, 첫 문장만 바꿔 쓰는 루틴")
        page.wait_for_timeout(900)
        it3 = find(page, "v9-3")
        check("해결책을 쓰면 plannedAt = 오늘", it3["plannedAt"] == TODAY, it3["plannedAt"])
        page.click("#dtClose")
        page.wait_for_timeout(500)
        check("해결책 기록 후 오늘 기획 3", page.inner_text("#tkTodayPlan") == "3", page.inner_text("#tkTodayPlan"))
        check("해결책 기록 후 pill 날짜 표시", pill(page, "v9-3", "plan").inner_text() == "기획 " + short(TODAY),
              pill(page, "v9-3", "plan").inner_text())

        # ⑤ 원탭 기록 — 촬영 · 편집
        pill(page, "v9-1", "film").click()
        page.wait_for_timeout(400)
        check("촬영 기록: filmedAt = 오늘", find(page, "v9-1")["filmedAt"] == TODAY, find(page, "v9-1")["filmedAt"])
        check("촬영 기록: 오늘 촬영 1", page.inner_text("#tkTodayFilm") == "1", page.inner_text("#tkTodayFilm"))
        check("촬영 기록: pill 켜짐/aria", pill(page, "v9-1", "film").evaluate("e => e.classList.contains('on')")
              and pill(page, "v9-1", "film").get_attribute("aria-pressed") == "true")
        pill(page, "v9-1", "edit").click()
        page.wait_for_timeout(400)
        check("편집 기록: editedAt = 오늘", find(page, "v9-1")["editedAt"] == TODAY, find(page, "v9-1")["editedAt"])
        check("편집 기록: 오늘 편집 1", page.inner_text("#tkTodayEdit") == "1", page.inner_text("#tkTodayEdit"))
        check("편집 기록: 로컬 저장", [x for x in store(page)["items"] if x["id"] == "v9-1"][0]["editedAt"] == TODAY)

        # ⑥ 업로드 = 기존 완료
        pill(page, "v9-2", "up").click()
        page.wait_for_timeout(400)
        it2 = find(page, "v9-2")
        check("업로드: done:true", it2["done"] is True)
        check("업로드: uploadedAt = 오늘", it2["uploadedAt"] == TODAY, it2["uploadedAt"])
        check("업로드: uploadDate도 오늘", it2["uploadDate"] == TODAY, it2["uploadDate"])
        check("업로드: 촬영·편집도 함께 기록", it2["filmedAt"] == TODAY and it2["editedAt"] == TODAY,
              (it2["filmedAt"], it2["editedAt"]))
        check("업로드: 오늘 업로드 1", page.inner_text("#tkTodayUp") == "1", page.inner_text("#tkTodayUp"))
        check("업로드: 인박스 카드 빨간 줄", page.locator('.card[data-id="v9-2"].is-done').count() == 1)
        check("업로드: 업로드 달력 오늘 칸 표시", page.evaluate(
            "() => document.querySelector('.cal-cell[data-day=\"%s\"]').classList.contains('has-ev')" % TODAY))
        check("업로드: 미완료 5개로 감소", page.inner_text("#tkCheckSub") == "미완료 5개", page.inner_text("#tkCheckSub"))
        page.locator(".tk-check-pane").screenshot(path=os.path.join(SHOTS, "mobile-390-check-tapped.png"))

        # 새로고침 유지
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=30000)
        page.wait_for_function("window.CI !== undefined", timeout=20000)
        go_dash(page)
        check("새로고침: 오늘 촬영 2 유지 (v9-1 + 업로드로 기록)", page.inner_text("#tkTodayFilm") == "2",
              page.inner_text("#tkTodayFilm"))
        check("새로고침: 오늘 편집 2 유지", page.inner_text("#tkTodayEdit") == "2", page.inner_text("#tkTodayEdit"))
        check("새로고침: 오늘 업로드 1 유지", page.inner_text("#tkTodayUp") == "1", page.inner_text("#tkTodayUp"))

        # 해제 (완료된 항목은 '전체'에서)
        page.click('#tkScope button[data-tkscope="all"]')
        page.wait_for_timeout(250)
        check("체크: 전체 보기", page.inner_text("#tkCheckSub").startswith("전체"), page.inner_text("#tkCheckSub"))
        pill(page, "v9-2", "up").click()
        page.wait_for_timeout(400)
        it2 = find(page, "v9-2")
        check("업로드 해제: done:false", it2["done"] is False)
        check("업로드 해제: uploadedAt 비움", it2["uploadedAt"] == "", it2["uploadedAt"])
        check("업로드 해제: 오늘 업로드 0", page.inner_text("#tkTodayUp") == "0", page.inner_text("#tkTodayUp"))
        check("업로드 해제: 카드 빨간 줄 사라짐", page.locator('.card[data-id="v9-2"].is-done').count() == 0)
        pill(page, "v9-1", "edit").click()
        page.wait_for_timeout(350)
        check("편집 해제: editedAt 비움", find(page, "v9-1")["editedAt"] == "", find(page, "v9-1")["editedAt"])
        pill(page, "v9-1", "film").click()
        page.wait_for_timeout(350)
        check("촬영 해제: filmedAt 비움", find(page, "v9-1")["filmedAt"] == "", find(page, "v9-1")["filmedAt"])
        check("해제 후 오늘 편집 1 (업로드로 기록된 것만)", page.inner_text("#tkTodayEdit") == "1", page.inner_text("#tkTodayEdit"))
        page.click('#tkScope button[data-tkscope="todo"]')
        page.wait_for_timeout(250)

        # ⑦ 날짜 바꿔 기록
        page.fill("#tkDateInput", day(-1))
        page.wait_for_timeout(300)
        check("날짜: 어제로 바꿈", track(page)["date"] == day(-1), track(page)["date"])
        pill(page, "v9-3", "film").click()
        page.wait_for_timeout(350)
        check("날짜: 어제로 촬영 기록", find(page, "v9-3")["filmedAt"] == day(-1), find(page, "v9-3")["filmedAt"])
        check("날짜: pill에 어제 날짜", pill(page, "v9-3", "film").inner_text() == "촬영 " + short(day(-1)),
              pill(page, "v9-3", "film").inner_text())
        check("날짜: 어제 행 촬영 2", "촬영 2" in page.inner_text('.tk-dayrow[data-day="%s"] .tk-dayhead' % day(-1)),
              page.inner_text('.tk-dayrow[data-day="%s"] .tk-dayhead' % day(-1)))
        page.click("#tkDateToday")
        page.wait_for_timeout(300)
        check("날짜: '오늘' 버튼", page.input_value("#tkDateInput") == TODAY, page.input_value("#tkDateInput"))

        # ⑧ 달력 → 날짜 시트 → 상세
        page.click('.cal-cell[data-day="%s"]' % day(-1))
        page.wait_for_selector("#dayModal.open", timeout=10000)
        page.wait_for_timeout(500)
        dsub = page.inner_text("#daySub")
        check("날짜 시트: 그날 4단계 요약", "기획" in dsub and "촬영" in dsub and "편집" in dsub and "업로드" in dsub, dsub)
        dtxt = page.inner_text("#dayBody")
        check("날짜 시트: 기획/촬영/편집 태그", "기획" in dtxt and "촬영" in dtxt and "편집" in dtxt, dtxt[:80])
        page.screenshot(path=os.path.join(SHOTS, "mobile-390-day-sheet.png"))
        # 시트에서 바로 촬영/편집/업로드 토글
        page.locator('#dayBody [data-tkstg="edit"]').first.click()
        page.wait_for_timeout(500)
        check("날짜 시트: 편집 원탭 기록", any(
            x["editedAt"] == day(-1) for x in page.evaluate("() => CI.state().items")), "edit 기록 없음")
        # 콘텐츠 누르면 상세 모달
        page.locator('#dayBody .day-item .t').first.click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(400)
        check("날짜 시트 → 콘텐츠 누르면 상세 모달", page.is_visible("#detailModal"))
        # ⑤ 상세 모달에서도 단계 토글
        before = page.evaluate("() => CI.track().monthUp")
        page.locator('#dtTrack [data-dtk="up"]').first.click()
        page.wait_for_timeout(500)
        check("상세 모달: 업로드 토글", page.evaluate("() => CI.track().monthUp") == before + 1,
              (before, page.evaluate("() => CI.track().monthUp")))
        page.locator('#dtTrack [data-dtk="up"]').first.click()
        page.wait_for_timeout(400)
        check("상세 모달: 업로드 토글 해제", page.evaluate("() => CI.track().monthUp") == before)
        page.locator(".dt-track").screenshot(path=os.path.join(SHOTS, "mobile-390-detail-track.png"))
        page.click("#dtClose")
        page.wait_for_timeout(300)

        # ⑨ 데이터 보존
        data = store(page)
        by = {x["id"]: x for x in data["items"]}
        check("보존: 항목 7개 그대로", len(data["items"]) == 7, len(data["items"]))
        check("보존: 본문 그대로", by["v9-1"]["text"] == ITEMS[0]["text"])
        check("보존: stage.plan 그대로", by["v9-1"]["stage"]["plan"] == PLAN)
        check("보존: stage.caption 그대로", by["v9-1"]["stage"]["caption"] == CAPTION)
        check("보존: stage.cta 그대로", by["v9-1"]["stage"]["cta"] == CTA)
        check("보존: 옛 stage.brain 그대로", by["v9-7"]["stage"]["brain"] == LEGACY_BRAIN)
        check("보존: 예전 완료 항목 done 유지", by["v9-6"]["done"] is True)
        check("보존: localStorage 키 그대로", page.evaluate("() => !!localStorage.getItem('content_inbox_v1')"))

        # ⑩ 옛 데이터 자동 집계 · 외부 입력
        check("기존 항목(해결책만 있고 plannedAt 없음) → 수정일로 집계", by["v9-6"].get("plannedAt") == day(-5),
              by["v9-6"].get("plannedAt"))
        check("해결책 없는 항목은 기획 집계 제외", page.evaluate("() => CI.trackOf('v9-7').plan") == "")
        snap = page.evaluate("() => CI.snapshot()")
        s1 = [x for x in snap["items"] if x["id"] == "v9-1"][0]
        check("동기화: 스냅샷에 4단계 날짜 필드", all(k in s1 for k in ("plannedAt", "filmedAt", "editedAt", "uploadedAt")),
              list(s1.keys())[:14])
        merged = page.evaluate("""() => {
            var a = {items:[{id:'m1', text:'x', done:false, upd:1, filmedAt:''}], deleted:{}};
            var b = {items:[{id:'m1', text:'x', done:true, upd:2, filmedAt:'2026-12-01', editedAt:'2026-12-02', uploadedAt:'2026-12-03'}], deleted:{}};
            return CI.mergeSnapshots(a, b).items[0];
        }""")
        check("동기화: 다른 기기의 촬영·편집·업로드 병합",
              merged.get("filmedAt") == "2026-12-01" and merged.get("editedAt") == "2026-12-02"
              and merged.get("uploadedAt") == "2026-12-03", merged)

        iso = snapshot()
        iso["items"][4]["filmedAt"] = day(-1) + "T09:30:00+09:00"
        iso["items"][4]["editedAt"] = day(-1) + "T12:00:00+09:00"
        page.evaluate("s => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", iso)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=30000)
        page.wait_for_function("window.CI !== undefined", timeout=20000)
        check("외부 입력: ISO 문자열 → 날짜만", page.evaluate("() => CI.trackOf('v9-5').film") == day(-1)
              and page.evaluate("() => CI.trackOf('v9-5').edit") == day(-1), page.evaluate("() => CI.trackOf('v9-5')"))

        over = page.evaluate("() => document.documentElement.scrollWidth")
        check("모바일: 가로 넘침 없음", over <= 391, over)
        boxes = page.evaluate("""() => Array.prototype.map.call(document.querySelectorAll('.tk-pill'), function(e){
            var r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.height)]; })""")
        check("모바일: 버튼이 화면 안", all(b[0] >= 0 and b[1] <= 391 and b[2] >= 26 for b in boxes), boxes[:4])
        errs = clean(page.errs)
        check("모바일: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ctx.close()

        # ═════════ 데스크톱 1280 ═════════
        with LOCK:
            STORE.update({"meta": {}, "table": None, "tableMode": "missing"})   # 앞선 기기 데이터가 섞이지 않게
        ctx, page = open_page(browser, 1280, 900)
        boot(page, snapshot())
        go_dash(page)
        check("데스크톱: 요약 4칸 한 줄", page.evaluate(
            """() => { var a = document.querySelectorAll('.tk-stat');
                return a.length === 4 && Math.abs(a[0].getBoundingClientRect().top - a[3].getBoundingClientRect().top) < 2 }"""))
        check("데스크톱: 일별 기록 2열", page.evaluate(
            """() => { var a = document.querySelectorAll('.tk-days .tk-dayrow');
                return a.length > 1 && Math.abs(a[0].getBoundingClientRect().top - a[1].getBoundingClientRect().top) < 2 }"""))
        check("데스크톱: 버튼 한 줄(제목과 같은 줄)", page.evaluate(
            """() => { var it = document.querySelector('.tk-item'); var t = it.querySelector('.tk-item-title').getBoundingClientRect();
                var p = it.querySelector('.tk-pills').getBoundingClientRect();
                return Math.abs((t.top + t.height / 2) - (p.top + p.height / 2)) < 14 }"""))
        page.screenshot(path=os.path.join(SHOTS, "desktop-1280-track.png"), full_page=True)
        page.locator(".cal-pane").screenshot(path=os.path.join(SHOTS, "desktop-1280-calendar.png"))
        errs = clean(page.errs)
        check("데스크톱: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ctx.close()

        # ═════════ 백업 안내 바 — 로그인 상태에서는 뜨지 않는다 ═════════
        ctx, page = open_page(browser, 1280, 900, logged_out=False)
        boot(page, snapshot())
        page.wait_for_timeout(1200)
        check("백업 바: 로그인 상태 → 숨김", page.is_visible("#backupBar") is False)
        check("백업 바: hidden 속성", page.evaluate("() => document.getElementById('backupBar').hidden") is True)
        check("백업 바: authUser 인식", page.evaluate("() => CI.debug().auth") is True)
        page.click('#mainTabs button[data-view="dash"]')
        page.wait_for_timeout(300)
        page.click('#mainTabs button[data-view="inbox"]')
        page.wait_for_timeout(300)
        check("백업 바: 탭 오간 뒤에도 숨김", page.is_visible("#backupBar") is False)
        page.screenshot(path=os.path.join(SHOTS, "desktop-1280-logged-in-top.png"))
        ctx.close()

        ctx, page = open_page(browser, 390, 844, logged_out=True)
        boot(page, snapshot())
        page.wait_for_timeout(600)
        check("백업 바: 로그아웃 + 아이디어 있음 → 보임", page.is_visible("#backupBar") is True)
        ctx.close()

        # ═════════ 인스타 액세스 토큰 · 게시물 동기화 ═════════
        def ig_ctx(routes):
            """routes: [(url_part, payload)] — 매칭되는 순서대로 응답하고 호출 URL을 기록"""
            c = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
            calls = []

            def handler(route):
                url = route.request.url
                calls.append(url)
                for part, payload in routes:
                    if part in url:
                        route.fulfill(status=200,
                                      headers={"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                                      body=json.dumps(payload, ensure_ascii=False))
                        return
                route.fulfill(status=404, headers={"Access-Control-Allow-Origin": "*"}, body="{}")

            c.route("https://graph.instagram.com/**", handler)
            c.route("https://graph.facebook.com/**", handler)
            pg = c.new_page()
            errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            pg.errs = errs
            return c, pg, calls

        # ① UI — 토큰 입력(보기 토글) · IG 계정 ID · 저장 · 동기화
        ctx, page, ig_calls = ig_ctx([("graph.instagram.com", {"data": IG_POSTS})])
        boot(page, snapshot())
        go_dash(page)
        check("인스타: 토큰 칸 type=password", page.get_attribute("#igToken", "type") == "password")
        check("인스타: 보기 토글 버튼", page.inner_text("#igTokenEye") == "보기")
        check("인스타: IG 계정 ID 칸", page.locator("#igUserId").count() == 1)
        check("인스타: 토큰 저장 버튼", page.inner_text("#igSaveToken") == "토큰 저장")
        check("인스타: 동기화 버튼", page.inner_text("#igConnect") == "인스타 게시물 동기화")
        check("인스타: 연결 해제 버튼", page.inner_text("#igDisconnect") == "연결 해제")
        check("인스타: 토큰 발급 설명서(PDF) 버튼", page.locator("a.ig-guide[href^='./instagram-token-guide.pdf'][download]").count() == 1)
        check("인스타: 설명서 새 탭 열기 링크", page.locator("a.ig-guide-open[target='_blank']").count() == 1)
        guide_tx = page.inner_text(".ig-guide")
        check("인스타: 설명서 문구 — 4050 없이 '5분 만에 따라하는'",
              "4050" not in guide_tx and "5분 만에 따라하는" in guide_tx, guide_tx[:80])
        page.fill("#igToken", "IGQVJtesttoken123")
        page.click("#igSaveToken")
        page.wait_for_timeout(400)
        check("인스타: 토큰은 이 기기 localStorage에만", page.evaluate("() => localStorage.getItem('content_inbox_igtoken_v1')") == "IGQVJtesttoken123")
        check("인스타: 저장 안내 문구", "이 기기에만" in page.inner_text("#igNote"), page.inner_text("#igNote")[:60])
        check("인스타: 보기 토글 → 실제 토큰", (page.click("#igTokenEye"), page.get_attribute("#igToken", "type"))[1] == "text"
              and page.input_value("#igToken") == "IGQVJtesttoken123", page.get_attribute("#igToken", "type"))
        check("인스타: 다시 누르면 가림", (page.click("#igTokenEye"), page.get_attribute("#igToken", "type"))[1] == "password"
              and page.input_value("#igToken").startswith("••"))

        # ② IG… 토큰 → graph.instagram.com/me/media
        page.click("#igConnect")
        page.wait_for_timeout(1200)
        check("인스타: IG 토큰은 graph.instagram.com/me/media 호출",
              any("graph.instagram.com/v21.0/me/media" in u for u in ig_calls), ig_calls[:2])
        check("인스타: 게시물 2개 반영", page.evaluate("() => (CI.state().ig.posts || []).length") == 2,
              page.evaluate("() => (CI.state().ig.posts || []).length"))
        check("인스타: 상태 표시", "게시물 2개" in page.inner_text("#igState"), page.inner_text("#igState"))
        check("인스타: 안내에 반영 개수", "2개" in page.inner_text("#igNote"), page.inner_text("#igNote")[:80])
        check("인스타: 게시물 날짜 = 업로드로 집계", page.evaluate("() => CI.track().byDay['" + day(-1) + "'].up.length") >= 1
              and page.evaluate("() => CI.track().byDay['" + day(-3) + "'].up.length") >= 1,
              page.evaluate("() => CI.track().byDay['" + day(-1) + "'].up.length"))
        check("인스타: 달력에 업로드 배지", "up:" in " ".join(cells(page, day(-1))), cells(page, day(-1)))
        check("인스타: 기존 아이디어 7건 그대로", page.evaluate("() => CI.state().items.length") == 7)
        page.screenshot(path=os.path.join(SHOTS, "mobile-390-instagram-token.png"))
        ctx.close()

        # ③ EAA… 토큰 → /me/accounts → IG 비즈니스 계정 ID → /{ig_id}/media
        fb_pages = {"data": [{"id": "page1", "instagram_business_account": {"id": "17841456406998320", "username": "achiever2520"}}]}
        ctx, page, ig_calls = ig_ctx([("graph.facebook.com/v21.0/me/accounts", fb_pages),
                                      ("graph.facebook.com/v21.0/17841456406998320/media", {"data": IG_POSTS[:1]})])
        boot(page, snapshot())
        go_dash(page)
        page.fill("#igToken", "EAAGtesttoken456")
        page.click("#igConnect")
        page.wait_for_timeout(1500)
        check("인스타: EAA 토큰 → /me/accounts 먼저 호출", any("/me/accounts" in u for u in ig_calls), ig_calls[:3])
        check("인스타: 연결된 IG 비즈니스 계정으로 /{id}/media 호출",
              any("/17841456406998320/media" in u for u in ig_calls), ig_calls[:3])
        check("인스타: EAA 경로 게시물 반영", page.evaluate("() => (CI.state().ig.posts || []).length") == 1,
              page.evaluate("() => (CI.state().ig.posts || []).length"))
        ctx.close()

        # ④ IG 계정 ID 직접 입력 → 그 ID로 호출 (EAA 토큰)
        ctx, page, ig_calls = ig_ctx([("graph.facebook.com/v21.0/me/accounts", {"data": []}),
                                      ("graph.facebook.com/v21.0/999888/media", {"data": IG_POSTS[:1]})])
        boot(page, snapshot())
        go_dash(page)
        page.fill("#igToken", "EAAGtesttoken789")
        page.fill("#igUserId", "999888")
        page.click("#igConnect")
        page.wait_for_timeout(1500)
        check("인스타: 직접 넣은 계정 ID로 호출", any("999888/media" in u for u in ig_calls), ig_calls[:3])
        check("인스타: 계정 ID도 이 기기에 저장", page.evaluate("() => localStorage.getItem('content_inbox_iguser_v1')") == "999888")
        ctx.close()

        # ⑤ 오류 — Meta 메시지를 한국어로
        ctx, page, ig_calls = ig_ctx([("graph.instagram.com", {"error": {"message": "Invalid OAuth access token - Cannot parse access token", "type": "OAuthException"}})])
        boot(page, snapshot())
        go_dash(page)
        page.fill("#igToken", "IGQbad")
        page.click("#igConnect")
        page.wait_for_timeout(1200)
        note = page.inner_text("#igNote")
        check("인스타: 오류를 한국어로 안내", "토큰이 만료" in note or "권한" in note, note[:100])
        check("인스타: 실패해도 기존 데이터 그대로", page.evaluate("() => CI.state().items.length") == 7)
        check("인스타: 오류 시 콘솔 에러 0", len(clean(page.errs)) == 0, clean(page.errs)[:2])
        ctx.close()

        # ═════════ 유형 이름 변경 (옛 데이터 호환) ═════════
        with LOCK:
            STORE.update({"meta": {}, "table": None, "tableMode": "missing"})
        legacy = snapshot()
        legacy["items"] = [
            item(1, "옛 이름 저장: 스토리형 아이디어", ms(0), id="lg-1", type="스토리형"),
            item(2, "옛 이름 저장: 정보 전달형 아이디어", ms(0), id="lg-2", type="정보 전달형"),
            item(3, "붙여쓴 옛 이름: 정보전달형 아이디어", ms(0), id="lg-3", type="정보전달형"),
            item(4, "그대로 유지: 판매 전환형 아이디어", ms(0), id="lg-4", type="판매 전환형"),
            item(5, "알 수 없는 유형 아이디어", ms(0), id="lg-5", type="기타"),
        ]
        ctx, page = open_page(browser, 390, 844)
        boot(page, legacy)
        types_new = page.evaluate("() => CI.state().items.map(i => i.type)")
        check("유형: '스토리형' → '스토리찐팬형'", types_new[0] == "스토리찐팬형", types_new)
        check("유형: '정보 전달형' → '정보신뢰형'", types_new[1] == "정보신뢰형", types_new)
        check("유형: '정보전달형' → '정보신뢰형'", types_new[2] == "정보신뢰형", types_new)
        check("유형: '판매 전환형' 그대로", types_new[3] == "판매 전환형", types_new)
        check("유형: 모르는 값은 '정보신뢰형'", types_new[4] == "정보신뢰형", types_new)
        check("유형: 본문 보존", page.evaluate("() => CI.state().items[0].text") == "옛 이름 저장: 스토리형 아이디어")
        go_dash(page)
        ratio_txt = page.inner_text("#planRatio")
        check("유형: 대시보드 비율에 새 이름", "스토리찐팬형" in ratio_txt and "정보신뢰형" in ratio_txt, ratio_txt[:90])
        check("유형: 달력 범례도 새 이름", "스토리찐팬형" in page.inner_text(".cal-legend"), page.inner_text(".cal-legend")[:60])
        page.click('#mainTabs button[data-view="inbox"]')
        page.wait_for_timeout(300)
        opts = page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#fType option'), function(o){ return o.value })")
        check("유형: 필터에도 새 이름", "스토리찐팬형" in opts and "정보신뢰형" in opts and "스토리형" not in opts, opts)
        chips_t = page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#pvTypeChips button'), function(b){ return b.textContent })")
        check("유형: 입력창 칩도 새 이름", chips_t == ["스토리찐팬형", "정보신뢰형", "판매 전환형"], chips_t)
        page.locator('.card[data-id="lg-1"]').click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(400)
        dtchips = page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#dtTypeChips button'), function(b){ return b.textContent })")
        check("유형: 상세 모달 칩도 새 이름", dtchips == ["스토리찐팬형", "정보신뢰형", "판매 전환형"], dtchips)
        check("유형: 기존 항목 유형 유지", page.input_value("#dtType") == "스토리찐팬형", page.input_value("#dtType"))
        page.click("#dtClose")
        page.wait_for_timeout(400)
        page.locator('.card[data-id="lg-2"]').click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.fill("#fOrig", "옛 유형 항목 수정")
        page.wait_for_timeout(900)
        page.click("#dtClose")
        page.wait_for_timeout(400)
        saved = [x["type"] for x in store(page)["items"]]
        check("유형: 저장되는 값도 새 이름", "스토리형" not in saved and "정보 전달형" not in saved, saved)
        errs = clean(page.errs)
        check("유형: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ctx.close()

        # ═════════ 1단계 레퍼런스 링크 · 키워드로 유튜브 벤치마크 ═════════
        with LOCK:
            STORE.update({"meta": {}, "table": None, "tableMode": "missing"})
        ctx, page = open_page(browser, 390, 844)
        boot(page, snapshot())
        page.locator('.card[data-id="v9-1"]').click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(500)
        step1 = page.inner_text('[data-panel="1"]')
        check("1단계: 라벨이 '레퍼런스 링크'", "레퍼런스 링크" in step1, step1[:80])
        check("1단계: 설명 '벤치마킹할 링크를 넣어주세요!'", "벤치마킹할 링크를 넣어주세요" in step1)
        ph = page.get_attribute("#fUrl", "placeholder") or ""
        check("1단계: 링크 칸 placeholder 안내", "벤치마킹할 링크를 넣어주세요" in ph, ph)
        check("1단계: '이런 키워드들로 유튜브에서 검색해 보세요'", "이런 키워드들로 유튜브에서 검색해 보세요" in step1)
        chips = page.locator("#refKwChips .refkw-chip")
        kws = page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#refKwChips .refkw-chip'), function(e){ return e.dataset.refkw })")
        check("1단계: 키워드 칩 2개 이상", chips.count() >= 2, kws)
        page.screenshot(path=os.path.join(SHOTS, "mobile-390-refkw.png"))
        with page.context.expect_page(timeout=15000) as pop:
            chips.first.click()
        popup = pop.value
        popup.wait_for_load_state("domcontentloaded")
        check("1단계: 키워드 → 유튜브 새 창", "youtube.com/results" in popup.url, popup.url[:120])
        check("1단계: 조회수순(sp=CAMSAhAB)", "sp=CAMSAhAB" in popup.url, popup.url[:160])
        check("1단계: 검색어 = 그 키워드", ("search_query=" + kws[0]) in popup.url or unquote(kws[0]) in unquote(popup.url),
              popup.url[:160])
        popup.close()
        page.click('#refKwOrder button[data-reforder="shorts"]')
        page.wait_for_timeout(250)
        check("1단계: Shorts순 전환", page.get_attribute('#refKwOrder button[data-reforder="shorts"]', "aria-pressed") == "true")
        with page.context.expect_page(timeout=15000) as pop2:
            page.locator("#refKwChips .refkw-chip").nth(1).click()
        p2 = pop2.value
        p2.wait_for_load_state("domcontentloaded")
        check("1단계: Shorts순(sp=EgIQCQ%3D%3D)", "sp=EgIQCQ%3D%3D" in p2.url, p2.url[:170])
        p2.close()
        page.click('#refKwOrder button[data-reforder="views"]')
        page.wait_for_timeout(200)
        page.fill("#fOrig", "전자책 판매 페이지 전환 올리는 카피 3가지 — 인스타 릴스로 팔로워 늘리기")
        page.wait_for_timeout(800)
        kws2 = page.evaluate("() => Array.prototype.map.call(document.querySelectorAll('#refKwChips .refkw-chip'), function(e){ return e.dataset.refkw })")
        check("1단계: 글을 고치면 키워드 실시간 갱신", len(kws2) >= 2 and kws2 != kws, (kws, kws2))
        errs = clean(page.errs)
        check("1단계: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ctx.close()

        ctx, page = open_page(browser, 1280, 900)
        boot(page, snapshot())
        page.locator('.card[data-id="v9-1"]').click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(500)
        page.locator('[data-panel="1"]').screenshot(path=os.path.join(SHOTS, "desktop-1280-refkw.png"))
        box = page.locator("#refKw").bounding_box()
        check("1단계: 데스크톱에서 키워드 블록이 화면 안", box and box["x"] + box["width"] <= 1280, box)
        ctx.close()

        # ═════════ 카운터 — 캡션·CTA는 글자수만 ═════════
        ctx, page = open_page(browser, 390, 844)
        boot(page, snapshot())
        page.locator('.card[data-id="v9-1"]').click()
        page.wait_for_selector("#detailModal.open", timeout=10000)
        page.wait_for_timeout(500)
        cap_cnt = page.inner_text("#cCaption")
        cta_cnt = page.inner_text("#cCta")
        check("카운터: 캡션은 글자수만(🎙️ 없음)", "🎙️" not in cap_cnt and cap_cnt.endswith("자"), cap_cnt)
        check("카운터: CTA는 글자수만(🎙️ 없음)", "🎙️" not in cta_cnt and cta_cnt.endswith("자"), cta_cnt)
        check("카운터: 원문은 나레이션 유지", "🎙️" in page.inner_text("#cOrig"), page.inner_text("#cOrig"))
        page.screenshot(path=os.path.join(SHOTS, "mobile-390-caption-counter.png"))
        errs = clean(page.errs)
        check("상세: 콘솔 에러 0", len(errs) == 0, errs[:3])
        ctx.close()

        browser.close()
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
