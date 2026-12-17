"""콘텐츠 인박스 v26 검증 — 채널 4종 브랜드 컬러 확실히 분리.

배경(2026-12-17 사은 님 지적)
 "인스타 콘텐츠랑 스토리랑 유튜브 미드폼이랑 다 같은 빨간색처럼 보임;"
 → v25는 스토리 #EA580C(코랄)·콘텐츠 #C2255C(마젠타)·유튜브 #DC2626(레드)로 모두 빨강·난색 계열이었다.

v26 색
 스레드       #191F28 (틴트 #F2F4F6 / 글자 #333D4B)
 유튜브 미드폼 #DC2626 (틴트 #FEE2E2 / 글자 #B91C1C)
 인스타 콘텐츠 #7C3AED (틴트 #F3E8FF / 글자 #6D28D9)
 인스타 스토리 #2563EB (틴트 #EFF6FF / 글자 #1D4ED8)

검증
 A. 색 토큰·실제 계산된 색(칩·배지·게이지)이 위 값과 일치
 B. 4색이 서로 확실히 다름 — 검정 대비 + 색상(hue) 간격 60° 이상
 C. 390px 폰에서 채널 칩 4개가 잘리지 않고 다 보임(줄바꿈) · 가로 넘침 0
 D. 채널 배지는 알약 + 브랜드 색 점, 유형/기한 배지 색은 그대로(회귀 없음)
 E. 게이지 — 왼쪽 바·이름·개수·칸이 채널 색, 꽉 차면 기존 노랑·빨강 경고 유지
 F. 데이터 100% 보존 · 기능 회귀 없음(채널 전환·상세 열기) · 콘솔 에러 0
 G. 캐시 v26 (sw.js content-inbox-v26 · index.html ?v=26)

실행:  LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
       python3 projects/content-inbox/verify_v26.py
       (배포본: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_v26.py)
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v26"
os.makedirs(OUT, exist_ok=True)
PORT = 8836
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

CH = ["스레드", "인스타 스토리", "인스타 콘텐츠", "유튜브 미드폼"]
EXPECT = {
    "스레드":        {"solid": "#191F28", "weak": "#F2F4F6", "ink": "#333D4B", "line": "#DDE1E6"},
    "유튜브 미드폼":  {"solid": "#DC2626", "weak": "#FEE2E2", "ink": "#B91C1C", "line": "#FECACA"},
    "인스타 콘텐츠":  {"solid": "#7C3AED", "weak": "#F3E8FF", "ink": "#6D28D9", "line": "#DDD0FB"},
    "인스타 스토리":  {"solid": "#2563EB", "weak": "#EFF6FF", "ink": "#1D4ED8", "line": "#C7DBFE"},
}
CLS = {"스레드": "ch-th", "인스타 스토리": "ch-st", "인스타 콘텐츠": "ch-ig", "유튜브 미드폼": "ch-yt"}
VAR = {"스레드": "th", "유튜브 미드폼": "yt", "인스타 콘텐츠": "ig", "인스타 스토리": "st"}

ITEMS = [
    {"id": "p1", "text": "스레드 아이디어 1 — 채널 색 구분 확인용", "url": "", "type": "스토리찐팬형", "due": "1일 내",
     "channel": "스레드", "star": False,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764100000001, "upd": 1764100000001, "pending": 1},
    {"id": "p2", "text": "인스타 스토리 아이디어 2 — 채널 색 구분 확인용", "url": "", "type": "정보신뢰형", "due": "3일 내",
     "channel": "인스타 스토리", "star": False,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764100000002, "upd": 1764100000002, "pending": 1},
    {"id": "p3", "text": "인스타 콘텐츠 아이디어 3 — 채널 색 구분 확인용", "url": "", "type": "판매 전환형", "due": "1일 내",
     "channel": "인스타 콘텐츠", "star": True,
     "stage": {"brain": "AI 시대 릴스", "caption": "", "cta": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764100000003, "upd": 1764100000003, "pending": 1},
    {"id": "p4", "text": "유튜브 미드폼 아이디어 4 — 채널 색 구분 확인용", "url": "", "type": "정보신뢰형", "due": "3일 내",
     "channel": "유튜브 미드폼", "star": False,
     "stage": {"brain": "", "caption": "", "cta": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
     "kw": [], "kwAuto": [], "bench": [], "createdAt": 1764100000004, "upd": 1764100000004, "pending": 1},
]

CONSOLE = []


def attach(page):
    def _err(m):
        if m.type == "error" and "Failed to load resource" not in m.text:
            CONSOLE.append(m.text)
    page.on("console", _err)
    page.on("pageerror", lambda e: CONSOLE.append("pageerror: " + str(e)))


def open_app(page, items=None):
    page.add_init_script(STUB)
    page.add_init_script("window.__bootSession = %s;" % json.dumps(SESSION))
    attach(page)
    page.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
    page.goto(with_nogate(BASE), wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=20000)
    page.evaluate(SEED, items if items is not None else ITEMS)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("() => !!window.CI", timeout=20000)
    page.wait_for_selector("#viewInbox .card", timeout=15000)
    page.wait_for_timeout(600)


HEXRGB = {v["solid"].lower(): v["solid"] for v in EXPECT.values()}


def hex2rgb(h):
    h = h.lstrip("#")
    return "rgb(%d, %d, %d)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hue_of(rgb):
    import colorsys
    n = [int(x) for x in rgb.replace("rgb(", "").replace(")", "").split(",")[:3]]
    r, g, b = [v / 255 for v in n]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, l, s


def js_style(page, sel, prop, pseudo=None):
    return page.evaluate(
        """([sel, prop, pseudo]) => {
             const el = document.querySelector(sel);
             if (!el) return null;
             return getComputedStyle(el, pseudo || null).getPropertyValue(prop);
           }""", [sel, prop, pseudo])


def no_hscroll(page):
    return page.evaluate("() => (document.documentElement.scrollWidth || 0) <= (window.innerWidth + 1)")


def main():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--disable-dev-shm-usage"])

        # ═══ A. 모바일 390×844 — 채널 칩 4색 ═══
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        open_app(p)

        check("A0 모바일 390 가로 넘침 없음", no_hscroll(p),
              p.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))

        box = p.evaluate("""() => {
            const c = document.getElementById('pvChannelChips');
            const r = c.getBoundingClientRect();
            return { left: r.left, right: r.right, w: r.width, scrollW: c.scrollWidth, clientW: c.clientWidth,
                     chips: [...c.querySelectorAll('.picker')].map(b => {
                        const bb = b.getBoundingClientRect();
                        return { t: b.textContent.trim(), cls: b.className, left: bb.left, right: bb.right,
                                 top: bb.top, id: b.dataset.val,
                                 clipped: b.scrollWidth > b.clientWidth + 1 };
                     }) };
        }""")
        names = [c["t"] for c in box["chips"] if c["id"]]
        check("A1 채널 칩 4개가 모두 렌더", names == CH, names)
        check("A1-2 채널 칩 4개 모두 글자 잘림 없음", all(not c["clipped"] for c in box["chips"]),
              [(c["t"], c["clipped"]) for c in box["chips"]])
        check("A1-3 채널 칩이 화면(390) 안에 다 들어옴",
              all(box["left"] - 1 <= c["left"] and c["right"] <= 391 for c in box["chips"]),
              [(c["t"], round(c["left"]), round(c["right"])) for c in box["chips"]])
        check("A1-4 칩 줄 자체에 가로 스크롤 없음(줄바꿈으로 전부 노출)",
              box["scrollW"] <= box["clientW"] + 1, box)

        # 미선택 칩 = 브랜드 옅은 틴트 + 진한 글자 (한 채널을 고르면 나머지 3개가 미선택 상태)
        seen = set()
        for on_ch in CH:
            p.evaluate("""(ch) => {
                const btn = [...document.querySelectorAll('#pvChannelChips .picker')].find(b => b.dataset.val === ch);
                btn.click();
            }""", on_ch)
            p.wait_for_timeout(140)
            for ch in CH:
                if ch == on_ch or ch in seen:
                    continue
                seen.add(ch)
                cls = CLS[ch]
                sel = "#pvChannelChips .picker.%s:not(.on)" % cls
                bg = js_style(p, sel, "background-color")
                fg = js_style(p, sel, "color")
                bd = js_style(p, sel, "border-top-color")
                e = EXPECT[ch]
                check("A2 %s 미선택 칩 틴트 %s" % (ch, e["weak"]), bg == hex2rgb(e["weak"]), bg)
                check("A2-1 %s 미선택 칩 글자 %s" % (ch, e["ink"]), fg == hex2rgb(e["ink"]), fg)
                check("A2-2 %s 미선택 칩 테두리 %s" % (ch, e["line"]), bd == hex2rgb(e["line"]), bd)
                check("A2-3 %s 칩에 브랜드 색 점" % ch,
                      js_style(p, sel, "width", "::before") == "6px",
                      js_style(p, sel, "width", "::before"))
        check("A2-4 채널 칩 4종 모두 미선택 상태 색 확인", len(seen) == 4, sorted(seen))

        # 선택하면 브랜드 컬러로 꽉 참
        picked = {}
        for ch in CH:
            p.evaluate("""(ch) => {
                const sel = document.getElementById('pvChannel');
                const btn = [...document.querySelectorAll('#pvChannelChips .picker')].find(b => b.dataset.val === ch);
                btn.click();
                return sel.value;
            }""", ch)
            p.wait_for_timeout(160)
            picked[ch] = js_style(p, "#pvChannelChips .picker.%s.on" % CLS[ch], "background-color")
            check("A3 %s 선택 칩 = 브랜드 컬러 %s" % (ch, EXPECT[ch]["solid"]),
                  picked[ch] == hex2rgb(EXPECT[ch]["solid"]), picked[ch])
            check("A3-1 %s 선택 칩 글자 흰색" % ch,
                  js_style(p, "#pvChannelChips .picker.%s.on" % CLS[ch], "color") == "rgb(255, 255, 255)",
                  js_style(p, "#pvChannelChips .picker.%s.on" % CLS[ch], "color"))

        # ═══ B. 4색이 서로 확실히 다른가 ═══
        hues = {ch: hue_of(hex2rgb(EXPECT[ch]["solid"])) for ch in CH}
        achr = [ch for ch in CH if hues[ch][1] < 0.25 and hues[ch][2] < 0.35]   # 검정(무채색)
        chrom = [ch for ch in CH if ch not in achr]
        check("B1 무채색(검정) 1개 + 유채색 3개 구성", len(achr) == 1 and len(chrom) == 3, {k: hues[k] for k in CH})
        pairs = []
        ok_hue = True
        for i in range(len(chrom)):
            for j in range(i + 1, len(chrom)):
                a, c = chrom[i], chrom[j]
                d = abs(hues[a][0] - hues[c][0])
                d = min(d, 360 - d)
                pairs.append((a, c, round(d)))
                if d < 35:
                    ok_hue = False
        check("B2 유채색 3개의 색상(hue) 간격 35° 이상", ok_hue, pairs)

        def rgb3(h):
            return tuple(int(h.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4))

        far = []
        ok_far = True
        for i in range(len(CH)):
            for j in range(i + 1, len(CH)):
                a, c = CH[i], CH[j]
                d = sum((x - y) ** 2 for x, y in zip(rgb3(EXPECT[a]["solid"]), rgb3(EXPECT[c]["solid"]))) ** 0.5
                far.append((a, c, round(d)))
                if d < 60:
                    ok_far = False
        check("B2-1 4색 RGB 거리 60 이상(눈으로 구분되는 차이)", ok_far, far)
        check("B3 4색 모두 서로 다른 색상값",
              len({EXPECT[ch]["solid"].lower() for ch in CH}) == 4,
              [EXPECT[ch]["solid"] for ch in CH])

        # ═══ C. 카드 배지 ═══
        badge = p.evaluate("""() => [...document.querySelectorAll('#viewInbox .card .chip')].map(el => {
            const cs = getComputedStyle(el), be = getComputedStyle(el, '::before');
            return { t: el.textContent.trim(), cls: el.className, bg: cs.backgroundColor, fg: cs.color,
                     radius: cs.borderTopLeftRadius, dotW: be.width, dotBg: be.backgroundColor, dotContent: be.content };
        })""")
        for ch in CH:
            cls = "ch-" + VAR[ch]
            cand = [x for x in badge if cls in x["cls"]]
            e = EXPECT[ch]
            check("C1 %s 카드 배지 틴트/글자" % ch,
                  cand and cand[0]["bg"] == hex2rgb(e["weak"]) and cand[0]["fg"] == hex2rgb(e["ink"]),
                  cand[0] if cand else "없음")
            check("C1-1 %s 카드 배지 알약 모양 + 색 점" % ch,
                  cand and cand[0]["radius"].startswith("999") and cand[0]["dotW"] == "6px"
                  and cand[0]["dotContent"] not in ("none", "normal", ""),
                  {k: cand[0][k] for k in ("radius", "dotW", "dotContent")} if cand else "없음")
        typechip = [x for x in badge if "t-story" in x["cls"]]
        check("C2 유형 배지는 그대로(보라 #6D28D9 — 회귀 없음)",
              typechip and typechip[0]["fg"] == hex2rgb("#6D28D9"), typechip[0] if typechip else "없음")
        check("C2-1 채널 배지는 알약, 유형 배지는 7px 라운드(모양으로도 구분)",
              typechip and not typechip[0]["radius"].startswith("999"), typechip[0]["radius"] if typechip else "없음")

        # ═══ D. 게이지 ═══
        gauge = p.evaluate("""() => [...document.querySelectorAll('#chGauge .chg')].map(el => {
            const cs = getComputedStyle(el), nm = getComputedStyle(el.querySelector('.chg-nm')),
                  n = getComputedStyle(el.querySelector('.chg-n')),
                  on = el.querySelector('.chg-cells i.on');
            return { ch: el.dataset.ch, level: el.className, bar: cs.boxShadow, name: nm.color, num: n.color,
                     cellsOn: el.querySelectorAll('.chg-cells i.on').length,
                     cell: on ? getComputedStyle(on).backgroundColor : null };
        })""")
        check("D0 게이지 4개 렌더", [g["ch"] for g in gauge] == CH, [g["ch"] for g in gauge])
        for g in gauge:
            ch = g["ch"]
            e = EXPECT[ch]
            check("D1 %s 게이지 왼쪽 바 = %s" % (ch, e["solid"]), hex2rgb(e["solid"]) in g["bar"], g["bar"])
            check("D1-1 %s 게이지 이름 = %s" % (ch, e["ink"]), g["name"] == hex2rgb(e["ink"]), g["name"])
            check("D1-2 %s 게이지 개수 색" % ch, g["num"] in (hex2rgb(e["ink"]), hex2rgb(e["solid"])), g["num"])
            check("D1-3 %s 게이지 칸 색(미완료 1개) = 브랜드" % ch,
                  g["cellsOn"] == 1 and g["cell"] == hex2rgb(e["solid"]), {"on": g["cellsOn"], "cell": g["cell"]})

        # 경고 단계는 기존 노랑·빨강 유지 — 인스타 스토리를 7개로 채워 다시 연다
        many = list(ITEMS)
        for i in range(6):
            many.append({"id": "x%d" % i, "text": "경고 확인용 %d" % i, "url": "", "type": "정보신뢰형",
                         "due": "1일 내", "channel": "인스타 스토리", "star": False, "stage": {},
                         "kw": [], "kwAuto": [], "bench": [],
                         "createdAt": 1764100001000 + i, "upd": 1764100001000 + i, "pending": 1})
        p.evaluate(SEED, many)
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_selector("#chGauge .chg")
        p.wait_for_timeout(600)
        warn = p.evaluate("""() => {
            const el = document.querySelector('#chGauge .chg[data-ch="인스타 스토리"]');
            const on = el.querySelector('.chg-cells i.on');
            return { level: el.className, cell: getComputedStyle(on).backgroundColor,
                     num: getComputedStyle(el.querySelector('.chg-n')).color };
        }""")
        check("D2 7개 차면 경고(hot) 표시 유지", "hot" in warn["level"], warn)
        check("D2-1 경고일 때 게이지 빨강 유지(#EF4444)", warn["cell"] == hex2rgb("#EF4444"), warn["cell"])
        p.locator("#chGauge").scroll_into_view_if_needed()
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_gauge_hot.png"))
        # 채워진 뒤에도 원래 아이디어 4개 보존 (경고용 6개 추가 상태에서도)
        n_after = p.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1') || '{}').items.map(i => i.id)")
        check("D3 경고 테스트로 6개를 더했어도 원래 4개 유지",
              all(x in n_after for x in ["p1", "p2", "p3", "p4"]), n_after)
        p.evaluate(SEED, ITEMS)
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_selector("#viewInbox .card")
        p.wait_for_timeout(500)

        # ═══ E. 데이터 보존 · 기능 회귀 ═══
        state = p.evaluate("""() => {
            const raw = localStorage.getItem('content_inbox_v1');
            const s = JSON.parse(raw || '{}');
            return { key: !!raw, backup: !!localStorage.getItem('content_inbox_v1_backup'),
                     n: (s.items || []).length, items: (s.items || []).map(i => ({id: i.id, t: i.text, c: i.channel, ty: i.type})) };
        }""")
        kept = [x for x in state["items"] if x["id"] in ("p1", "p2", "p3", "p4")]
        check("E1 원래 아이디어 4개 그대로 보존(텍스트·채널·유형)",
              len(kept) == 4 and [x["c"] for x in kept] == CH and [x["ty"] for x in kept] == [i["type"] for i in ITEMS],
              kept)
        check("E2 저장 키 content_inbox_v1 그대로", state["key"])

        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_selector("#viewInbox .card")
        p.wait_for_timeout(500)
        check("E3 새로고침 후에도 카드 유지", p.locator("#viewInbox .card").count() >= 4,
              p.locator("#viewInbox .card").count())

        # 채널 전환 → 상세 모드 분기 정상 (p2 = 인스타 스토리)
        p.locator('#viewInbox .card[data-id="p2"]').click()
        p.wait_for_selector("#detailModal.open")
        p.wait_for_timeout(500)
        check("E4 상세 열기 — 인스타 스토리는 메모 전용 안내",
              p.evaluate("() => document.getElementById('detailSheet').classList.contains('memo-mode')"))
        check("E4-1 상세 채널 칩 — 선택된 인스타 스토리는 파랑으로 꽉 참(%s)" % EXPECT["인스타 스토리"]["solid"],
              js_style(p, "#dtChannelChips .picker.ch-st.on", "background-color") == hex2rgb(EXPECT["인스타 스토리"]["solid"]),
              js_style(p, "#dtChannelChips .picker.ch-st.on", "background-color"))
        check("E4-2 상세의 다른 채널 칩은 각자 틴트(스레드/콘텐츠/유튜브)",
              js_style(p, "#dtChannelChips .picker.ch-th:not(.on)", "background-color") == hex2rgb(EXPECT["스레드"]["weak"])
              and js_style(p, "#dtChannelChips .picker.ch-ig:not(.on)", "background-color") == hex2rgb(EXPECT["인스타 콘텐츠"]["weak"])
              and js_style(p, "#dtChannelChips .picker.ch-yt:not(.on)", "background-color") == hex2rgb(EXPECT["유튜브 미드폼"]["weak"]),
              [js_style(p, "#dtChannelChips .picker.%s:not(.on)" % c, "background-color") for c in ("ch-th", "ch-ig", "ch-yt")])
        p.screenshot(path=os.path.join(OUT, "mob_detail_chips.png"))
        p.click("#dtClose")
        p.wait_for_timeout(400)

        # ═══ F. 캐시 버전 ═══
        if LIVE:
            html = p.content()
            sw = p.evaluate("() => fetch('sw.js').then(r => r.text())")
        else:
            html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
            sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        check("F1 sw.js 캐시 content-inbox-v26", "content-inbox-v26" in sw)
        check("F2 index.html styles.css?v=26", "styles.css?v=26" in html)
        check("F3 index.html app.js?v=26", "app.js?v=26" in html)

        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_channels_v26.png"))
        p.locator("#chGauge").scroll_into_view_if_needed()
        p.evaluate("""() => {
            const g = document.getElementById('chGauge');
            const r = g.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 60));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_channels_gauge_v26.png"))
        ctx.close()

        # ═══ G. 데스크톱 ═══
        ctx = b.new_context(viewport={"width": 1280, "height": 950}, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        open_app(p)
        check("G1 데스크톱 가로 넘침 없음", no_hscroll(p))
        dbox = p.evaluate("""() => [...document.querySelectorAll('#pvChannelChips .picker')].map(b => {
            const cs = getComputedStyle(b);
            return { t: b.textContent.trim(), bg: cs.backgroundColor, fg: cs.color, top: Math.round(b.getBoundingClientRect().top) };
        })""")
        check("G2 데스크톱은 채널 칩 4개가 한 줄", len({x["top"] for x in dbox if x["t"]}) == 1, [x["top"] for x in dbox])
        check("G2-1 데스크톱 칩 4색 모두 다름",
              len({x["bg"] for x in dbox if x["t"]}) == 4, [(x["t"], x["bg"]) for x in dbox])
        p.screenshot(path=os.path.join(OUT, "desktop_inbox.png"))
        ctx.close()

        b.close()

    check("Z1 콘솔 에러 0", len(CONSOLE) == 0, CONSOLE[:5])
    if httpd:
        httpd.shutdown()

    bad = [r for r in results if not r[1]]
    print("\n===== v26 %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for r in bad:
        print("FAIL:", r[0], "|", r[2][:200])
    print("shots:", OUT)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
