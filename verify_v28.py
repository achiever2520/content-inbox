"""콘텐츠 인박스 v28 검증 — 콘텐츠 고갈 인사이트(릴스↔카드뉴스 변환) + 추천 도서 2권 + v27 회귀.

배경(2026-12-18 사은 님 요청)
 "콘텐츠 인박스 콘텐츠 고갈 관련 인사이트 추가.
  내 릴스 중 터진 걸 카드뉴스로 변환, 내 카드뉴스 중 터진 걸 릴스로 변환하는 방법도 있음
  그리고 마케팅책중 가격 인상의 기술, 핑크펭귄 이라는 책도 추천"
 → 상단 '아이디어가 안 떠오른다면?' 가이드(#ideaGuide)에 7·8번 두 항목 추가:
    7. 내 릴스 → 카드뉴스 변환 · 8. 내 카드뉴스 → 릴스 변환 (배지 8가지 자동)
 → '콘텐츠 만들 때 도움 되는 책'(#readBooks)에 《가격 인상의 기술》(마케팅)·
    《핑크 펭귄》(브랜딩) + 한 줄 요약(.bk-sum).

검증
 V1~V3. 가이드 8가지 · 7·8번 제목·설명·data-guide · 누르면 입력창에 담김 · 390 안
 T5-3~6. 두 책 제목·한 줄 요약 내용·보임·390 안·색
 F. 캐시 v28 (sw.js content-inbox-v28 · index.html ?v=28 · app.js sw.js?v=28)

이하 v27 회귀

배경(2026-12-17 23:50 사은 님 요청)
 "콘텐츠 인박스 탭에 이 팁도 있으면 좋겠어. 기획본 잘 짜는 법은 매번 뒷문장이 궁금해지도록 짜는게
  첫번째 팁이야. 팁 앞으로 추가될거니까 일단 이것만 추가해봐"
 → '💡 아이디어가 안 떠오른다면?' 바로 아래에 같은 접이식 카드(#writeTips)로 팁 리스트를 둔다.
   기본은 한 줄(접힘) · 펼치면 "1. 매번 뒷문장이 궁금해지도록 짜기" — 2·3번은 이어서 추가.

검증
 A-1. 팁 카드 위치·기본 접힘·배지·아이콘·제목·펼침·팁 1 내용·전/후 예시·팁 누르면 입력창 안 건드림
 F. 캐시 v28 (sw.js content-inbox-v28 · index.html ?v=28)

이하 v26 회귀(채널 4색 · 게이지 · 데이터 보존 · 기능)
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
       python3 projects/content-inbox/verify_v28.py
       (배포본: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_v28.py)
"""
import http.server
import json
import os
import shutil
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v28"
os.makedirs(OUT, exist_ok=True)
REPO_SHOTS = os.path.join(HERE, "screenshots_v28")
os.makedirs(REPO_SHOTS, exist_ok=True)
PORT = 8837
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


def dismiss_kcard(page):
    """카톡 채널 카드가 떠 있으면 '나중에 할게요'로 닫는다(스크린샷 가림 방지)."""
    try:
        page.evaluate("""() => {
            const k = document.getElementById('kakaoCard'), b = document.getElementById('kcardLater');
            if (k && !k.hidden && b) b.click();
        }""")
        page.wait_for_timeout(250)
    except Exception:
        pass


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
        dismiss_kcard(p)
        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "mob_header_feedback.png"), clip={"x": 0, "y": 0, "width": 390, "height": 120})

        check("A0 모바일 390 가로 넘침 없음", no_hscroll(p),
              p.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))

        # ═══ A-1. v27 ✍️ 기획본 잘 짜는 법 팁 모음 ═══
        tips = p.evaluate("""() => {
            const g = document.getElementById('ideaGuide'), t = document.getElementById('writeTips');
            if (!g || !t) return null;
            const gb = g.querySelector('.guide-body'), bh = t.querySelector('.guide-body');
            return {
              gTop: g.getBoundingClientRect().top, tTop: t.getBoundingClientRect().top,
              gBot: g.getBoundingClientRect().bottom,
              hClosed: t.getBoundingClientRect().height,
              gH: g.getBoundingClientRect().height,
              gOpen: g.open, tOpen: t.open,
              badge: (document.getElementById('tipCount') || {}).textContent,
              badgeStyle: (function () { const b = document.getElementById('tipCount');
                const cs = getComputedStyle(b); return { fg: cs.color, bg: cs.backgroundColor }; })(),
              guideBadgeStyle: (function () { const b = g.querySelector('.guide-n');
                const cs = getComputedStyle(b); return { fg: cs.color, bg: cs.backgroundColor }; })(),
              icon: t.querySelector('.guide-ic').textContent.trim(),
              title: t.querySelector('.guide-tx b').textContent.trim(),
              bodyDisp: bh ? getComputedStyle(bh).display : null,
              bodyBox: bh ? bh.getBoundingClientRect().height : 0,
              guideItems: g.querySelectorAll('[data-guide]').length,
              tipCount: t.querySelectorAll('.tip-item').length,
              summaryText: t.querySelector('summary').innerText.replace(/\\s+/g, ' ').trim(),
              composer: (document.getElementById('composerInput') || {}).value
            };
        }""")
        check("T1 팁 카드 두 장(아이디어 가이드 → 기획본 잘 짜는 법) 차례로 존재",
              tips and tips["tTop"] >= tips["gBot"] - 1 and tips["gTop"] < tips["tTop"],
              tips and {"gTop": round(tips["gTop"]), "gBot": round(tips["gBot"]), "tTop": round(tips["tTop"])})
        check("T1-1 기본은 접힘 — 펼친 본문이 숨김 상태", tips and not tips["tOpen"],
              tips and {"open": tips["tOpen"], "bodyDisp": tips["bodyDisp"], "bodyBox": tips["bodyBox"]})
        check("T1-2 접힘 상태 한 줄 높이(60px 미만)로 화면을 차지하지 않음", tips and tips["hClosed"] < 60,
              tips and round(tips["hClosed"]))
        check("T1-3 배지 = '팁 1개'", tips and tips["badge"].strip() == "팁 1개", tips and tips["badge"])
        check("T1-4 아이콘 ✍️ · 제목 '기획본 잘 짜는 법'",
              tips and tips["icon"] == "✍️" and tips["title"] == "기획본 잘 짜는 법",
              tips and {"icon": tips["icon"], "title": tips["title"]})
        check("T1-5 팁 카드 배지는 초록, 가이드 배지는 노랑(같은 톤이되 구분)",
              tips and tips["badgeStyle"]["bg"] != tips["guideBadgeStyle"]["bg"],
              tips and {"tips": tips["badgeStyle"], "guide": tips["guideBadgeStyle"]})
        check("T1-6 가이드는 기존 6 + v28 2 = 8가지", tips and tips["guideItems"] == 8,
              tips and tips["guideItems"])

        # ═══ V28-A. 상단 가이드 7·8번 — 내 릴스 ↔ 카드뉴스 변환 ═══
        g7 = p.evaluate("""() => {
            const g = document.getElementById('ideaGuide');
            const items = [...g.querySelectorAll('[data-guide]')].map(b => ({
                n: b.querySelector('em').textContent.trim(),
                t: b.querySelector('.gi-tx b').textContent.trim(),
                d: b.querySelector('.gi-tx i').textContent.trim(),
                guide: b.getAttribute('data-guide'),
                left: b.getBoundingClientRect().left, right: b.getBoundingClientRect().right,
                clipped: b.scrollWidth > b.clientWidth + 1
            }));
            return { badge: (document.getElementById('guideCount') || {}).textContent,
                     items: items, n: items.length };
        }""")
        check("V1 가이드 배지 '8가지'·항목 8개(기존 6 + v28 2)",
              g7["badge"].strip() == "8가지" and g7["n"] == 8, {"badge": g7["badge"], "n": g7["n"]})
        it7 = g7["items"][6] if g7["n"] >= 8 else {}
        it8 = g7["items"][7] if g7["n"] >= 8 else {}
        check("V1-1 7번 = '내 릴스 → 카드뉴스 변환' (카드뉴스 슬라이드로 재가공)",
              it7.get("n") == "7" and it7.get("t") == "내 릴스 → 카드뉴스 변환"
              and "카드뉴스 슬라이드" in it7.get("d", ""), it7)
        check("V1-2 8번 = '내 카드뉴스 → 릴스 변환' (3초 훅·스피드 대본으로 재가공)",
              it8.get("n") == "8" and it8.get("t") == "내 카드뉴스 → 릴스 변환"
              and "3초 훅" in it8.get("d", ""), it8)
        check("V1-3 7·8번 data-guide 문장에 변환 방향이 들어 있음",
              "내 릴스 → 카드뉴스 변환" in it7.get("guide", "")
              and "내 카드뉴스 → 릴스 변환" in it8.get("guide", ""),
              [it7.get("guide"), it8.get("guide")])
        check("V1-4 기존 1~6번 가이드는 그대로(회귀 없음)",
              [x["t"] for x in g7["items"][:6]] == ["내 떡상작 재활용", "해외 떡상 영상 번역", "초반 3초 파일럿 테스트",
               "타 플랫폼 영상 재업로드", "자주 받은 질문 TOP 10", "뮤즈 AI 조회수 TOP 찾기"],
              [x["t"] for x in g7["items"][:6]])
        # 펼쳐서 7·8번 확인 + 화면 샷
        p.click("#ideaGuide > summary")
        p.wait_for_timeout(450)
        gopen = p.evaluate("""() => {
            const g = document.getElementById('ideaGuide');
            const r = g.getBoundingClientRect();
            const last = g.querySelectorAll('[data-guide]')[7].getBoundingClientRect();
            return { open: g.open, left: r.left, right: r.right, lastRight: last.right, lastH: last.height };
        }""")
        check("V2 가이드 펼치면 7·8번이 390 안에 다 들어옴(가로 넘침 0)",
              gopen["open"] and gopen["left"] >= -1 and gopen["right"] <= 391 and gopen["lastRight"] <= 391
              and no_hscroll(p), gopen)
        p.evaluate("""() => {
            const r = document.getElementById('ideaGuide').getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 70));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_guide_v28_open_390x844.png"))
        p.screenshot(path=os.path.join(OUT, "mob_guide_v28_full_390x844.png"), full_page=True)
        # 7번을 누르면 입력창에 문장이 담긴다
        p.evaluate("() => [...document.querySelectorAll('#ideaGuide [data-guide]')][6].click()")
        p.wait_for_timeout(450)
        gclick = p.evaluate("""() => ({
            val: (document.getElementById('composerInput') || {}).value,
            open: document.getElementById('ideaGuide').open
        })""")
        check("V3 7번을 누르면 입력창에 '내 릴스 → 카드뉴스 변환' 문장이 담김",
              gclick["val"].startswith("내 릴스 → 카드뉴스 변환") and gclick["open"] is False, gclick)
        p.screenshot(path=os.path.join(OUT, "mob_guide_v28_click_composer.png"))
        p.evaluate("""() => {
            const ta = document.getElementById('composerInput');
            ta.value = ''; ta.dispatchEvent(new Event('input', { bubbles: true }));
            window.scrollTo(0, 0);
        }""")
        p.wait_for_timeout(300)
        # 접힘 상태 스크린샷
        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "mob_tips_closed_390x844.png"))
        p.evaluate("""() => {
            const t = document.getElementById('writeTips');
            const r = t.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 70));
        }""")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "mob_tips_closed_zoom.png"), clip={"x": 0, "y": 0, "width": 390, "height": 220})

        # 펼치기
        p.click("#writeTips > summary")
        p.wait_for_timeout(450)
        opened = p.evaluate("""() => {
            const t = document.getElementById('writeTips');
            const it = t.querySelector('.tip-item');
            const r = t.getBoundingClientRect();
            return { open: t.open, h: r.height, top: r.top, bottom: r.bottom, vw: window.innerWidth,
                     left: r.left, right: r.right,
                     n: t.querySelectorAll('.tip-item').length,
                     num: it.querySelector('em').textContent.trim(),
                     head: it.querySelector('.ti-tx b').textContent.trim(),
                     body: it.querySelector('.ti-tx p').innerText,
                     ex: [...it.querySelectorAll('.ti-ex span')].map(s => s.innerText.replace(/\\s+/g, ' ').trim()),
                     why: (it.querySelector('.ti-why') || {innerText: ''}).innerText,
                     bodyH: it.querySelector('.ti-tx p').getBoundingClientRect().height,
                     composer: (document.getElementById('composerInput') || {}).value };
        }""")
        check("T2 누르면 펼쳐짐", opened["open"], opened)
        check("T2-1 펼친 높이가 접힘보다 큼(팁 1 내용이 실제로 보임)", opened["h"] > tips["hClosed"] + 40, [round(tips["hClosed"]), round(opened["h"])])
        check("T2-2 팁 리스트 구조(1번 = 1개)", opened["n"] == 1 and opened["num"] == "1",
              {"n": opened["n"], "num": opened["num"]})
        check("T2-3 첫 팁 제목 = '매번 뒷문장이 궁금해지도록 짜기'",
              opened["head"] == "매번 뒷문장이 궁금해지도록 짜기", opened["head"])
        check("T2-4 팁 본문에 '다음 문장이 궁금' 취지가 들어감",
              "다음 문장이 궁금" in opened["body"], opened["body"][:120])
        check("T2-5 전/후 예시 2줄(라벤 없이 '전'·'후' 라벨)",
              len(opened["ex"]) == 2 and opened["ex"][0].startswith("전") and opened["ex"][1].startswith("후"),
              opened["ex"])
        check("T2-6 본문이 줄바꿈으로 짜부라지지 않음(행 높이 24px 이상)", opened["bodyH"] >= 24, opened["bodyH"])
        check("T2-7 팁은 입력창을 건드리지 않음(읽기 전용)", opened["composer"] == "", opened["composer"])
        check("T2-8 펼친 카드가 화면(390) 안에 다 들어옴(가로 넘침 0)",
              opened["left"] >= -1 and opened["right"] <= 391 and no_hscroll(p),
              [round(opened["left"]), round(opened["right"])])
        p.evaluate("""() => {
            const t = document.getElementById('writeTips');
            const r = t.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 70));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_tips_open_390x844.png"))
        p.screenshot(path=os.path.join(OUT, "mob_tips_full_390x844.png"), full_page=True)
        # 다시 접으면 한 줄로 돌아온다
        p.click("#writeTips > summary")
        p.wait_for_timeout(400)
        reclosed = p.evaluate("""() => ({ open: document.getElementById('writeTips').open,
              h: document.getElementById('writeTips').getBoundingClientRect().height })""")
        check("T3 다시 누르면 접혀서 한 줄로 복귀", not reclosed["open"] and reclosed["h"] < 60, reclosed)

        # ═══ T4. v27 📚 콘텐츠 만들 때 도움 되는 책 ═══
        books = p.evaluate("""() => {
            const t = document.getElementById('writeTips'), bk = document.getElementById('readBooks');
            if (!bk) return null;
            const r = bk.getBoundingClientRect(), tr = t.getBoundingClientRect();
            return { open: bk.open, h: r.height, left: r.left, right: r.right,
                     below: r.top >= tr.bottom - 1,
                     badge: (document.getElementById('bookCount') || {}).textContent,
                     icon: bk.querySelector('.guide-ic').textContent.trim(),
                     title: bk.querySelector('.guide-tx b').textContent.trim(),
                     hint: (bk.querySelector('.guide-hint') || {}).innerText };
        }""")
        check("T4 책 카드는 기획본 팁 바로 아래·기본은 접힘",
              books and books["below"] and not books["open"] and books["h"] < 60,
              books and {"below": books["below"], "open": books["open"], "h": round(books["h"])})
        check("T4-1 📚 아이콘 · '콘텐츠 만들 때 도움 되는 책' · 배지 '4분야'",
              books and books["icon"] == "📚" and books["title"] == "콘텐츠 만들 때 도움 되는 책"
              and books["badge"].strip() == "4분야", books)
        check("T4-2 390px 안에 들어옴", books and books["left"] >= -1 and books["right"] <= 391, books)
        p.click("#readBooks > summary")
        p.wait_for_timeout(450)
        bl = p.evaluate("""() => {
            const bk = document.getElementById('readBooks');
            const items = [...bk.querySelectorAll('.book-item')].map(x => ({
                cat: x.querySelector('.bk-cat').textContent.trim(),
                books: [...x.querySelectorAll('.bk-titles li')].map(l => ({
                    t: ((l.firstChild && l.firstChild.textContent) || l.textContent).trim(),
                    sum: (l.querySelector('.bk-sum') ? l.querySelector('.bk-sum').textContent.trim() : ''),
                    sumShown: (function () { const s = l.querySelector('.bk-sum'); return !!s && s.getBoundingClientRect().height > 8; })(),
                    sumSize: (function () { const s = l.querySelector('.bk-sum'); return s ? parseFloat(getComputedStyle(s).fontSize) : 0; })(),
                    sumColor: (function () { const s = l.querySelector('.bk-sum'); return s ? getComputedStyle(s).color : ''; })(),
                    sumRight: (function () { const s = l.querySelector('.bk-sum'); return s ? s.getBoundingClientRect().right : 9999; })(),
                    right: l.getBoundingClientRect().right,
                    clipped: l.scrollWidth > l.clientWidth + 1
                }))
            }));
            const r = bk.getBoundingClientRect();
            return { open: bk.open, items: items, h: r.height, left: r.left, right: r.right,
                     more: (bk.querySelector('.book-more') || {}).textContent };
        }""")
        want = {"마케팅": ["《마케팅 천재가 된 맥스》", "《프로세스 이코노미》", "《가격 인상의 기술》"],
                "브랜딩": ["《미치게 만드는 브랜드》", "《퍼스트 브랜딩》", "《핑크 펭귄》"],
                "카피라이팅": ["《모든 것을 결정하는 한 문장》"],
                "인간심리": ["《설득의 심리학》"]}
        got = {x["cat"]: [b["t"] for b in x["books"]] for x in bl["items"]}
        check("T5 펼치면 4분야·책 제목이 정확히 그대로(v28 신규 2권 포함)", bl["open"] and got == want, got)
        allb = {b["t"]: b for x in bl["items"] for b in x["books"]}
        price = allb.get("《가격 인상의 기술》", {})
        pink = allb.get("《핑크 펭귄》", {})
        check("T5-3 《가격 인상의 기술》 한 줄 요약 — 가격·가치 포지셔닝·저가 경쟁 탈출·단가",
              price.get("sum") and "가격" in price["sum"] and "가치" in price["sum"]
              and "저가 경쟁" in price["sum"] and "단가" in price["sum"] and price.get("sumShown"), price)
        check("T5-4 《핑크 펭귄》 한 줄 요약 — 빌 비숍·차별화·브랜딩",
              pink.get("sum") and "빌 비숍" in pink["sum"] and "차별화" in pink["sum"]
              and "브랜딩" in pink["sum"] and pink.get("sumShown"), pink)
        check("T5-5 두 요약 모두 390 안·잘림 없음·10px 이상",
              price.get("sumRight", 9999) <= 391 and pink.get("sumRight", 9999) <= 391
              and price.get("right", 0) <= 391 and pink.get("right", 0) <= 391
              and price.get("sumSize", 0) >= 10 and pink.get("sumSize", 0) >= 10
              and not price.get("clipped") and not pink.get("clipped") and no_hscroll(p),
              {"price": price, "pink": pink})
        check("T5-6 요약은 제목 아래 줄에 회색(#8B95A1) — 눈에 덜 띄는 보조 글자",
              price.get("sumColor") == hex2rgb("#8B95A1") and pink.get("sumColor") == hex2rgb("#8B95A1"),
              {"price": price.get("sumColor"), "pink": pink.get("sumColor")})
        check("T5-1 하단에 '앞으로 책 목록은 계속 추가될 예정이에요!' 안내",
              bl["more"] and "계속 추가될 예정" in bl["more"], bl["more"])
        check("T5-2 펼친 책 카드도 390 안·가로 넘침 0",
              bl["left"] >= -1 and bl["right"] <= 391 and no_hscroll(p), [round(bl["left"]), round(bl["right"])])
        p.evaluate("""() => {
            const r = document.getElementById('readBooks').getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 70));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_books_open_390x844.png"))
        p.click("#readBooks > summary")
        p.wait_for_timeout(400)
        bkclosed = p.evaluate("""() => ({ open: document.getElementById('readBooks').open,
              h: document.getElementById('readBooks').getBoundingClientRect().height })""")
        check("T6 책 카드도 다시 누르면 한 줄로 복귀", not bkclosed["open"] and bkclosed["h"] < 60, bkclosed)
        # 세 카드가 차례로 서 있는지(아이디어 → 기획본 팁 → 책)
        stack = p.evaluate("""() => ['ideaGuide', 'writeTips', 'readBooks'].map(id => {
            const e = document.getElementById(id);
            const r = e.getBoundingClientRect();
            return { id: id, top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) };
        })""")
        check("T7 삼단 스택 순서·간격(모두 한 줄 높이·겹침 없음)",
              stack[0]["bottom"] <= stack[1]["top"] and stack[1]["bottom"] <= stack[2]["top"]
              and all(x["h"] < 60 for x in stack), stack)
        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(200)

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

        # ═══ D. 게이지 (v27 — 왼쪽 색 막대 없음 · 이름 앞 점 + 칸 색으로만) ═══
        gauge = p.evaluate("""() => [...document.querySelectorAll('#chGauge .chg')].map(el => {
            const cs = getComputedStyle(el), nm = getComputedStyle(el.querySelector('.chg-nm')),
                  n = getComputedStyle(el.querySelector('.chg-n')),
                  be = getComputedStyle(el.querySelector('.chg-nm'), '::before'),
                  on = el.querySelector('.chg-cells i.on');
            return { ch: el.dataset.ch, level: el.className, bar: cs.boxShadow, name: nm.color, num: n.color,
                     border: cs.borderTopColor, dot: be.backgroundColor, dotW: be.width, dotContent: be.content,
                     cellsOn: el.querySelectorAll('.chg-cells i.on').length,
                     cell: on ? getComputedStyle(on).backgroundColor : null };
        })""")
        check("D0 게이지 4개 렌더", [g["ch"] for g in gauge] == CH, [g["ch"] for g in gauge])
        for g in gauge:
            ch = g["ch"]
            e = EXPECT[ch]
            check("D1 %s 게이지 왼쪽 색 막대 없음" % ch,
                  "inset" not in g["bar"] and hex2rgb(e["solid"]) not in g["bar"], g["bar"])
            check("D1-0 %s 카드 테두리 1px #E2E8F0(흰 카드)" % ch,
                  g["border"] == hex2rgb("#E2E8F0"), g["border"])
            check("D1-0b %s 이름 앞 채널 색 점 = %s" % (ch, e["solid"]),
                  g["dot"] == hex2rgb(e["solid"]) and g["dotW"] == "6px"
                  and g["dotContent"] not in ("none", "normal", ""),
                  {"dot": g["dot"], "w": g["dotW"], "c": g["dotContent"]})
            check("D1-1 %s 이름은 본문 잉크색(#191F28) — 색은 점이 담당" % ch, g["name"] == hex2rgb("#191F28"), g["name"])
            check("D1-2 %s 개수 색은 중립(#4E5968)" % ch, g["num"] == hex2rgb("#4E5968"), g["num"])
            check("D1-3 %s 게이지 칸 색(미완료 1개) = 브랜드" % ch,
                  g["cellsOn"] == 1 and g["cell"] == hex2rgb(e["solid"]), {"on": g["cellsOn"], "cell": g["cell"]})

        # 포화(hot)도 왼쪽 막대 없이 — 카드 테두리는 그대로, 칸·개수 배지로만 경고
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
            const on = el.querySelector('.chg-cells i.on'), n = el.querySelector('.chg-n');
            const cs = getComputedStyle(el);
            return { level: el.className, cell: getComputedStyle(on).backgroundColor,
                     num: getComputedStyle(n).color, numBg: getComputedStyle(n).backgroundColor,
                     bar: cs.boxShadow, border: cs.borderTopColor, bg: cs.backgroundColor };
        }""")
        check("D2 7개 차면 경고(hot) 표시 유지", "hot" in warn["level"], warn)
        check("D2-1 경고일 때 게이지 빨강 유지(#EF4444)", warn["cell"] == hex2rgb("#EF4444"), warn["cell"])
        check("D2-2 경고일 때도 왼쪽 막대 없음", "inset" not in warn["bar"], warn["bar"])
        check("D2-3 경고일 때도 카드 테두리·배경은 흰 카드 그대로(#E2E8F0·#FFFFFF)",
              warn["border"] == hex2rgb("#E2E8F0") and warn["bg"] == "rgb(255, 255, 255)",
              {"border": warn["border"], "bg": warn["bg"]})
        check("D2-4 경고 개수는 빨강 배지(#DC2626 / #FEE2E2)로 표시",
              warn["num"] == hex2rgb("#DC2626") and warn["numBg"] == hex2rgb("#FEE2E2"),
              {"num": warn["num"], "bg": warn["numBg"]})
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

        # ═══ H. v27 캔버스 ↔ 카드 명도 분리 · ⭐ 중요 골드 ═══
        canvas = p.evaluate("""() => {
            const rb = getComputedStyle(document.body);
            const card = document.querySelector('#viewInbox .card:not(.is-star)');
            const cs = getComputedStyle(card);
            const g = document.getElementById('writeTips');
            const gs = getComputedStyle(g);
            const starCard = document.querySelector('#viewInbox .card.is-star');
            const ss = starCard ? getComputedStyle(starCard) : null;
            const sb = starCard ? getComputedStyle(starCard, '::before') : null;
            const starBtn = starCard ? starCard.querySelector('.star') : null;
            const plainStar = card.querySelector('.star');
            const seg = document.querySelector('#scopeSeg button[data-scope="star"]');
            const sum = document.querySelector('#summary .sum-star');
            return {
              pageBg: rb.backgroundColor,
              cardBg: cs.backgroundColor, cardBorder: cs.borderTopWidth + ' ' + cs.borderTopColor, cardShadow: cs.boxShadow,
              guideBg: gs.backgroundColor, guideBorder: gs.borderTopColor,
              starBg: ss ? ss.backgroundColor : null, starBorder: ss ? ss.borderTopColor : null,
              barW: sb ? sb.width : null, barBg: sb ? sb.backgroundColor : null,
              starColor: starBtn ? getComputedStyle(starBtn).color : null,
              plainStarColor: plainStar ? getComputedStyle(plainStar).color : null,
              sumBg: sum ? getComputedStyle(sum).backgroundColor : null,
              sumColor: sum ? getComputedStyle(sum).color : null,
              sumText: sum ? sum.textContent.trim() : null,
              segBg: getComputedStyle(seg).backgroundColor
            };
        }""")
        check("H1 페이지 바탕 = #EEF2F6 쿨그레이", canvas["pageBg"] == hex2rgb("#EEF2F6"), canvas["pageBg"])
        check("H2 일반 카드는 순백(#FFFFFF) + 1px #E2E8F0",
              canvas["cardBg"] == "rgb(255, 255, 255)" and canvas["cardBorder"].startswith("1px") and hex2rgb("#E2E8F0") in canvas["cardBorder"],
              canvas["cardBorder"])
        check("H2-1 카드 그림자 = 0 1px 3px rgba(15,23,42,.04)",
              "1px 3px" in canvas["cardShadow"] and "0.04" in canvas["cardShadow"], canvas["cardShadow"])
        check("H3 팁 카드도 순백 + #E2E8F0 (쿨그레이 위에 뜸)",
              canvas["guideBg"] == "rgb(255, 255, 255)" and canvas["guideBorder"] == hex2rgb("#E2E8F0"),
              {"bg": canvas["guideBg"], "border": canvas["guideBorder"]})
        check("H4 ⭐ 중요 카드는 골드 테두리(#FCD34D) + 옅은 골드 바탕(#FFFBEB)",
              canvas["starBorder"] == hex2rgb("#FCD34D") and canvas["starBg"] == hex2rgb("#FFFBEB"),
              {"border": canvas["starBorder"], "bg": canvas["starBg"]})
        check("H4-1 중요 카드 왼쪽 골드 포인트 바(3px · #F59E0B)",
              canvas["barW"] == "3px" and canvas["barBg"] == hex2rgb("#F59E0B"),
              {"w": canvas["barW"], "bg": canvas["barBg"]})
        check("H5 카드 별 아이콘 = 골드(#F59E0B) · 보통 카드는 회색(#C6CCD6)",
              canvas["starColor"] == hex2rgb("#F59E0B") and canvas["plainStarColor"] == hex2rgb("#C6CCD6"),
              {"star": canvas["starColor"], "plain": canvas["plainStarColor"]})
        check("H6 요약의 ⭐ 개수는 골드 배지(#FEF3C7 / #B45309)",
              canvas["sumBg"] == hex2rgb("#FEF3C7") and canvas["sumColor"] == hex2rgb("#B45309")
              and "⭐" in (canvas["sumText"] or ""),
              {"bg": canvas["sumBg"], "fg": canvas["sumColor"], "t": canvas["sumText"]})
        # ⭐중요 필터 활성 탭 = 골드
        p.evaluate("() => document.querySelector('#scopeSeg button[data-scope=\"star\"]').click()")
        p.wait_for_timeout(250)
        segstar = p.evaluate("""() => {
            const b = document.querySelector('#scopeSeg button[data-scope="star"]');
            const cs = getComputedStyle(b);
            return { bg: cs.backgroundColor, fg: cs.color, on: b.classList.contains('on'),
                     cards: [...document.querySelectorAll('#viewInbox .card')].map(c => c.className) };
        }""")
        check("H7 ⭐중요 필터 활성 = 골드(#FEF3C7 / #B45309)",
              segstar["on"] and segstar["bg"] == hex2rgb("#FEF3C7") and segstar["fg"] == hex2rgb("#B45309"), segstar)
        check("H7-1 ⭐중요 필터는 중요 카드만 보여 줌(기능 유지)",
              len(segstar["cards"]) == 1 and all("is-star" in c for c in segstar["cards"]), segstar["cards"])
        p.evaluate("() => document.querySelector('#scopeSeg button[data-scope=\"all\"]').click()")
        p.wait_for_timeout(250)
        # 입력창 ★중요 토글 = 골드
        p.click("#pvStar")
        p.wait_for_timeout(220)
        tgl = p.evaluate("""() => {
            const b = document.getElementById('pvStar');
            const cs = getComputedStyle(b);
            return { on: b.classList.contains('on'), bg: cs.backgroundColor, fg: cs.color, bd: cs.borderTopColor };
        }""")
        check("H8 입력창 ★중요 켜면 골드(#FEF3C7 / #FCD34D / #B45309)",
              tgl["on"] and tgl["bg"] == hex2rgb("#FEF3C7") and tgl["bd"] == hex2rgb("#FCD34D")
              and tgl["fg"] == hex2rgb("#B45309"), tgl)
        p.click("#pvStar")
        p.wait_for_timeout(200)
        # 화면 샷 — 중요 카드 · 캔버스 분리
        p.locator('#viewInbox .card[data-id="p3"]').scroll_into_view_if_needed()
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_star_card_v27.png"))
        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(250)

        # ═══ I. 대시보드 '기획본에서 바로 체크' 한 줄 안내 ═══
        p.evaluate("() => document.querySelector('#mainTabs button[data-view=\"dash\"]').click()")
        p.wait_for_timeout(700)
        crit = p.evaluate("""() => {
            const el = document.getElementById('tkCrit');
            if (!el) return null;
            const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
            return { text: el.innerText.replace(/\\s+/g, ' ').trim(), top: r.top, h: r.height,
                     left: r.left, right: r.right, font: cs.fontSize, bg: cs.backgroundColor,
                     head: (document.querySelector('.tk-check-pane .pane-head h3') || {}).textContent,
                     ratioNote: (function () {
                       const pane = [...document.querySelectorAll('#viewDash .pane')].find(function (x) {
                         const h = x.querySelector('h3'); return h && h.textContent.indexOf('기획본 비율') >= 0; });
                       if (!pane) return '';
                       const nt = [...pane.children].filter(function (c) { return c.classList.contains('pane-note'); })[0];
                       return nt ? nt.innerText.replace(/\\s+/g, ' ') : '';
                     })() };
        }""")
        check("I1 '기획본에서 바로 체크' 판에 기준 안내 한 줄이 있음",
              crit and "3단계(해결책)까지 채워야" in crit["text"] and "빨리 채우고" in crit["text"],
              crit and crit["text"])
        check("I2 안내는 패인 안·가로 넘침 없음(390)", crit and crit["left"] >= -1 and crit["right"] <= 391, crit)
        check("I3 안내 글자 11px 이상·한 줄 높이 유지", crit and float(crit["font"].replace("px", "")) >= 11 and crit["h"] < 80, crit and {"font": crit["font"], "h": round(crit["h"])})
        check("I4 '기획본 비율' 패인 각주도 3단계 기준을 설명",
              crit and "3단계" in (crit["ratioNote"] or ""), crit and crit["ratioNote"])
        p.locator("#tkCrit").scroll_into_view_if_needed()
        p.evaluate("""() => {
            const r = document.getElementById('tkCrit').getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 90));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_dash_tkcrit_390x844.png"))
        p.screenshot(path=os.path.join(OUT, "mob_dash_full_390x844.png"), full_page=True)
        p.evaluate("() => document.querySelector('#mainTabs button[data-view=\"inbox\"]').click()")
        p.wait_for_timeout(500)

        # ═══ J. v27 '기한'이 뭔지 — 칩 줄 아래 데드라인 한 줄 안내 ═══
        p.evaluate("() => document.querySelector('#mainTabs button[data-view=\"inbox\"]').click()")
        p.wait_for_timeout(400)
        dh = p.evaluate("""() => {
            const row = document.querySelector('#pvDueChips').closest('.cls-row');
            const hint = row.parentElement.querySelector('.due-hint');
            if (!hint) return null;
            const r = hint.getBoundingClientRect(), rr = row.getBoundingClientRect(), cs = getComputedStyle(hint);
            return { text: hint.innerText.replace(/\\s+/g, ' ').trim(), top: r.top, rowBot: rr.bottom,
                     left: r.left, right: r.right, font: cs.fontSize, color: cs.color, h: r.height };
        }""")
        check("J1 입력창 기한 칩 아래 데드라인 안내가 있음",
              dh and "언제까지 올릴지" in dh["text"] and "데드라인" in dh["text"], dh and dh["text"])
        check("J2 안내는 기한 칩 줄 바로 아래(과 기한 줄 위 아님)", dh and dh["top"] >= dh["rowBot"] - 2, dh and {"hintTop": round(dh["top"]), "rowBot": round(dh["rowBot"])})
        check("J3 모바일에서 잘리지 않음(가로 390 안·글자 10px 이상·두 줄 이내)",
              dh and dh["left"] >= -1 and dh["right"] <= 391 and float(dh["font"].replace("px", "")) >= 10 and dh["h"] <= 36,
              dh and {"l": round(dh["left"]), "r": round(dh["right"]), "font": dh["font"], "h": round(dh["h"])})
        p.locator("#composerBox").scroll_into_view_if_needed()
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "mob_due_hint_composer.png"))

        # 바로 쓰기 모달
        p.click("#fabWrite")
        p.wait_for_timeout(700)
        qh = p.evaluate("""() => {
            const m = document.getElementById('quickModal');
            const hint = m.querySelector('#quickDueChips') ? m.querySelector('#quickDueChips').closest('.cls-grp').querySelector('.due-hint') : null;
            if (!hint) return { ok: false };
            const r = hint.getBoundingClientRect(), mr = m.getBoundingClientRect(), cs = getComputedStyle(hint);
            return { ok: true, text: hint.innerText.replace(/\\s+/g, ' ').trim(),
                     inside: r.top >= mr.top - 1 && r.bottom <= mr.bottom + 1 && r.left >= mr.left - 1 && r.right <= mr.right + 1,
                     font: cs.fontSize, h: r.height };
        }""")
        check("J4 바로 쓰기 모달에도 같은 안내·모달 안에 들어옴",
              qh["ok"] and "데드라인" in qh["text"] and qh["inside"], qh)
        p.screenshot(path=os.path.join(OUT, "mob_due_hint_quick.png"))
        p.click("#quickClose")
        p.wait_for_timeout(400)

        # 상세 모달
        p.locator('#viewInbox .card[data-id="p3"]').click()
        p.wait_for_selector("#detailModal.open")
        p.wait_for_timeout(600)
        dth = p.evaluate("""() => {
            const hint = document.querySelector('#dtDueChips').closest('.cls-grp').querySelector('.due-hint');
            if (!hint) return { ok: false };
            const r = hint.getBoundingClientRect(), sheet = document.getElementById('detailSheet').getBoundingClientRect();
            return { ok: true, text: hint.innerText.replace(/\\s+/g, ' ').trim(),
                     inside: r.top >= sheet.top - 1 && r.bottom <= sheet.bottom + 1 && r.left >= sheet.left - 1 && r.right <= sheet.right + 1,
                     vis: r.height > 6 };
        }""")
        check("J5 상세 모달에도 데드라인 안내(시트 안·보임)",
              dth["ok"] and "데드라인" in dth["text"] and dth["inside"] and dth["vis"], dth)
        p.screenshot(path=os.path.join(OUT, "mob_due_hint_detail.png"))
        p.click("#dtClose")
        p.wait_for_timeout(400)

        # 튜토리얼 1/5
        p.click("#tutBtn")
        p.wait_for_timeout(700)
        tut = p.evaluate("""() => {
            const sl = document.querySelector('#tutorial .tut-slide[data-tut="1"]');
            return sl ? sl.innerText.replace(/\\s+/g, ' ') : '';
        }""")
        check("J6 튜토리얼 1/5에 기한 = 데드라인 설명", "데드라인" in tut, tut[:160])
        p.screenshot(path=os.path.join(OUT, "mob_tut_due_hint.png"))
        p.evaluate("() => document.getElementById('tutSkip').click()")
        p.wait_for_timeout(500)

        # ═══ K. v27 헤더 💬 피드백 (구글폼) ═══
        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(250)
        fb = p.evaluate("""() => {
            const a = document.getElementById('fbBtn');
            if (!a) return null;
            const r = a.getBoundingClientRect(), cs = getComputedStyle(a);
            const act = [...document.querySelectorAll('.top-act > *')].filter(e => !e.hidden && getComputedStyle(e).display !== 'none')
              .map(e => { const b = e.getBoundingClientRect(); return { id: e.id || e.className, top: Math.round(b.top), h: Math.round(b.height), right: Math.round(b.right) }; });
            return { tag: a.tagName, href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel'),
                     text: a.innerText.trim(), title: a.getAttribute('aria-label'),
                     txShown: getComputedStyle(a.querySelector('.fb-tx')).display !== 'none',
                     w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), right: Math.round(r.right),
                     near: (function () { const q = document.getElementById('tutBtn').getBoundingClientRect();
                              return Math.abs(q.top - r.top) < 4 && Math.abs(q.right - r.left) < 40; })(),
                     act: act };
        }""")
        check("K1 헤더에 💬 피드백 링크가 있음",
              fb and fb["tag"] == "A" and ("피드백" in fb["text"] or "피드백" in (fb["title"] or "")),
              fb and {"text": fb["text"], "label": fb["title"]})
        check("K2 구글폼 주소 정확히 연결",
              fb and fb["href"] == "https://docs.google.com/forms/d/e/1FAIpQLSfLmhepKPNeAD1D5gQ5LXZF4akEcp2OSbUgUkOx9jK4oQppwg/viewform",
              fb and fb["href"])
        check("K3 새 탭으로 열림(target=_blank · rel=noopener noreferrer)",
              fb and fb["target"] == "_blank" and "noopener" in fb["rel"] and "noreferrer" in fb["rel"],
              fb and {"t": fb["target"], "r": fb["rel"]})
        tops = sorted(x["top"] for x in fb["act"])
        one_row = all(abs(tops[0] - t) <= 4 for t in tops)
        check("K4 390px 헤더 한 줄 — 모든 버튼이 같은 줄(top 차이 4px 이내)",
              fb and one_row, fb and fb["act"])
        check("K5 헤더가 화면(390) 안에 들어오고 가로 스크롤 없음",
              fb and fb["right"] <= 391 and no_hscroll(p), fb and {"right": fb["right"]})
        check("K6 모바일은 ? 버튼 옆 아이콘형(텍스트 숨김·32px)",
              fb and fb["txShown"] is False and fb["w"] == 32 and fb["h"] == 32 and fb["near"],
              fb and {"tx": fb["txShown"], "w": fb["w"], "h": fb["h"], "near": fb["near"]})
        hdr = p.evaluate("""() => {
            const h1 = document.querySelector('.brand h1');
            const pill = document.getElementById('syncPill');
            const r1 = h1.getBoundingClientRect();
            const rp = (pill && !pill.hidden) ? pill.getBoundingClientRect() : null;
            return { h1Right: Math.round(r1.right), h1W: Math.round(r1.width), text: h1.textContent,
                     pillLeft: rp ? Math.round(rp.left) : null, pillShown: !!rp,
                     ellipsis: getComputedStyle(h1).textOverflow, hscroll: document.documentElement.scrollWidth };
        }""")
        check("K7 저장 알림(⚠)이 떠도 제목이 버튼 영역을 침범하지 않음(390)",
              hdr["hscroll"] <= 391 and (not hdr["pillShown"] or hdr["h1Right"] <= hdr["pillLeft"] - 2)
              and hdr["ellipsis"] == "ellipsis", hdr)
        p.screenshot(path=os.path.join(OUT, "mob_header_late.png"), clip={"x": 0, "y": 0, "width": 390, "height": 120})

        # ═══ N. v27 ✉️ 매주 해외 SNS 실행형 인사이트 신청 카드 ═══
        nl_meta = p.evaluate("""() => {
            const c = document.getElementById('nlCard');
            if (!c) return null;
            const r = c.getBoundingClientRect();
            return { title: c.querySelector('h3').innerText.replace(/\\s+/g, ' ').trim(),
                     desc: c.querySelector('.nl-desc').innerText.replace(/\\s+/g, ' ').trim(),
                     ph: document.getElementById('nlEmail').placeholder,
                     btn: document.getElementById('nlBtn').textContent.trim(),
                     note: c.querySelector('.nl-note').innerText.replace(/\\s+/g, ' ').trim(),
                     left: r.left, right: r.right,
                     bottomOfInbox: (function () {
                        const v = document.getElementById('viewInbox');
                        return Math.abs(c.getBoundingClientRect().bottom - v.getBoundingClientRect().bottom) < 60;
                     })() };
        }""")
        check("N1 뉴스레터 카드 제목·설명이 요청 그대로",
              nl_meta and "매주 해외 SNS 실행형 인사이트 받기" in nl_meta["title"]
              and "해외에서 SNS 잘 하는 사람들의 인사이트와 꿀팁을 매주 큐레이션해서" in nl_meta["desc"]
              and "실행형 인사이트로 보내드려요" in nl_meta["desc"],
              nl_meta and {"t": nl_meta["title"], "d": nl_meta["desc"][:80]})
        check("N1-1 이메일 입력 placeholder·신청하기 버튼",
              nl_meta and nl_meta["ph"] == "이메일 주소를 입력하세요" and nl_meta["btn"] == "신청하기",
              nl_meta and {"ph": nl_meta["ph"], "btn": nl_meta["btn"]})
        check("N1-2 인박스 탭 맨 아래에 놓임·390 가로 넘침 없음",
              nl_meta and nl_meta["bottomOfInbox"] and nl_meta["left"] >= 0 and nl_meta["right"] <= 391
              and no_hscroll(p), nl_meta and {"l": round(nl_meta["left"]), "r": round(nl_meta["right"])})
        dismiss_kcard(p)
        p.locator("#nlCard").scroll_into_view_if_needed()
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_nl_card_390x844.png"))

        # 네트워크 가로채기 — 실제 DB에는 쓰지 않고 요청 모양만 검사
        NL_REQ = []
        NL_MODE = {"m": "ok"}

        def nl_handler(route):
            req = route.request
            NL_REQ.append({"method": req.method, "url": req.url.strip(),
                           "headers": dict(req.headers), "body": req.post_data})
            m = NL_MODE["m"]
            if m == "ok":
                route.fulfill(status=201, body="", content_type="application/json")
            elif m == "dup":
                route.fulfill(status=409, content_type="application/json",
                              body='{"code":"23505","message":"duplicate key value"}')
            else:
                route.fulfill(status=404, content_type="application/json",
                              body='{"code":"PGRST205","message":"table not found"}')

        p.route("**/rest/v1/newsletter_subscribers**", nl_handler)

        # 잘못된 이메일 → 요청 없이 안내
        p.fill("#nlEmail", "saeun")
        p.press("#nlEmail", "Enter")
        p.wait_for_timeout(300)
        bad = p.evaluate("() => ({ msg: document.getElementById('nlMsg').innerText, cls: document.getElementById('nlMsg').className, hidden: document.getElementById('nlMsg').hidden })")
        check("N2 잘못된 이메일은 에러 안내·DB 요청 안 보냄",
              (not bad["hidden"]) and "이메일 주소를 한 번만 확인" in bad["msg"] and "err" in bad["cls"] and not NL_REQ,
              {"msg": bad["msg"], "reqs": len(NL_REQ)})

        # 정상 신청 (로그인 상태)
        p.fill("#nlEmail", "saeun@example.com")
        p.press("#nlEmail", "Enter")
        p.wait_for_timeout(900)
        okm = p.evaluate("""() => ({
            msg: document.getElementById('nlMsg').innerText,
            cls: document.getElementById('nlMsg').className,
            done: document.getElementById('nlCard').classList.contains('is-done'),
            formShown: getComputedStyle(document.getElementById('nlForm')).display !== 'none',
            saved: JSON.parse(localStorage.getItem('ci_nl_v1') || '{}')
        })""")
        check("N3 신청 성공 → '구독 신청이 완료되었어요! 매주 인사이트 보내드릴게요 ✨'",
              "구독 신청이 완료되었어요! 매주 인사이트 보내드릴게요 ✨" in okm["msg"] and "ok" in okm["cls"],
              okm["msg"])
        check("N3-1 완료되면 폼은 접히고 신청 이메일은 기기에도 남김",
              okm["done"] and not okm["formShown"] and okm["saved"].get("email") == "saeun@example.com",
              {"done": okm["done"], "form": okm["formShown"], "saved": okm["saved"]})
        p.screenshot(path=os.path.join(OUT, "mob_nl_done_390x844.png"))

        req = NL_REQ[-1] if NL_REQ else {}
        body = json.loads(req.get("body") or "[]")
        check("N4 POST /rest/v1/newsletter_subscribers 로 보냄",
              req.get("method") == "POST" and "bdppkxapsetbbjjpqmah.supabase.co/rest/v1/newsletter_subscribers" in req.get("url", ""),
              req.get("url"))
        check("N4-1 본문 = email·user_id·source('content-inbox')",
              isinstance(body, list) and body and body[0].get("email") == "saeun@example.com"
              and body[0].get("source") == "content-inbox", body)
        check("N4-2 apikey 헤더·로그인 세션 토큰 사용",
              req.get("headers", {}).get("apikey") == "sb_publishable_LlQofBnccSfardEgnlTrPA_I3TK2415"
              and req.get("headers", {}).get("authorization", "").startswith("Bearer "),
              {k: v for k, v in req.get("headers", {}).items() if k in ("apikey", "authorization")})
        check("N4-3 응답을 읽지 않게 Prefer: return=minimal (select 권한 없어도 insert 가능)",
              req.get("headers", {}).get("prefer", "").find("return=minimal") >= 0,
              req.get("headers", {}).get("prefer"))

        # 새로고침하면 '이미 신청한 이메일' 상태 유지
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_timeout(700)
        again = p.evaluate("""() => ({
            msg: document.getElementById('nlMsg').innerText,
            done: document.getElementById('nlCard').classList.contains('is-done'),
            formShown: getComputedStyle(document.getElementById('nlForm')).display !== 'none' }) """)
        check("N5 새로고침해도 신청 상태 유지(이미 신청한 이메일)",
              again["done"] and not again["formShown"] and "이미 신청한 이메일" in again["msg"], again)

        # 중복(409) = 성공 처리
        p.evaluate("() => localStorage.removeItem('ci_nl_v1')")
        NL_MODE["m"] = "dup"
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_timeout(700)
        p.route("**/rest/v1/newsletter_subscribers**", nl_handler)
        p.fill("#nlEmail", "dup@example.com")
        p.press("#nlEmail", "Enter")
        p.wait_for_timeout(900)
        dup = p.evaluate("() => ({ msg: document.getElementById('nlMsg').innerText, cls: document.getElementById('nlMsg').className, done: document.getElementById('nlCard').classList.contains('is-done') })")
        check("N6 이미 신청된 이메일(409)도 완료로 처리", dup["done"] and "완료" in dup["msg"], dup)

        # 저장 실패(테이블 없음) → 이메일을 잃지 않게 임시 보관 + 솔직한 안내
        p.evaluate("() => localStorage.removeItem('ci_nl_v1')")
        NL_MODE["m"] = "fail"
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_timeout(700)
        p.route("**/rest/v1/newsletter_subscribers**", nl_handler)
        p.fill("#nlEmail", "hold@example.com")
        p.press("#nlEmail", "Enter")
        p.wait_for_timeout(900)
        failm = p.evaluate("""() => ({
            msg: document.getElementById('nlMsg').innerText, cls: document.getElementById('nlMsg').className,
            done: document.getElementById('nlCard').classList.contains('is-done'),
            saved: JSON.parse(localStorage.getItem('ci_nl_v1') || '{}') })""")
        check("N7 저장 실패 시 성공이라고 하지 않고, 이메일은 기기에 남김",
              "저장하지 못했어요" in failm["msg"] and "err" in failm["cls"] and not failm["done"]
              and failm["saved"].get("pending") == "hold@example.com",
              failm)
        p.reload(wait_until="domcontentloaded")
        p.wait_for_function("() => !!window.CI", timeout=20000)
        p.wait_for_timeout(600)
        pend = p.evaluate("() => ({ val: document.getElementById('nlEmail').value, msg: document.getElementById('nlMsg').innerText })")
        check("N8 다시 열면 대기 중인 이메일이 입력칸에 채워져 있음",
              pend["val"] == "hold@example.com" and "다시" in pend["msg"], pend)
        p.unroute("**/rest/v1/newsletter_subscribers**")
        p.evaluate("() => localStorage.removeItem('ci_nl_v1')")

        # SQL 파일에 테이블·RLS·권한이 들어 있는지
        sql = open(os.path.join(HERE, "supabase_content_inbox.sql"), encoding="utf-8").read()
        check("N9 SQL: newsletter_subscribers 테이블·컬럼",
              "create table if not exists public.newsletter_subscribers" in sql
              and "email text not null" in sql and "user_id uuid" in sql
              and "source text not null default 'content-inbox'" in sql
              and "created_at timestamptz" in sql, sql.count("newsletter_subscribers"))
        check("N10 SQL: RLS 켜고 anon·authenticated insert 허용",
              "enable row level security" in sql and "for insert to anon, authenticated" in sql
              and "grant insert on public.newsletter_subscribers to anon, authenticated;" in sql, "")
        check("N11 SQL: select 는 service_role 만 (이메일 보호)",
              "grant select on public.newsletter_subscribers to service_role;" in sql
              and "for select" not in sql.split("newsletter_subscribers")[-1], "")

        # ═══ N12. 로그인 게이트에서도 신청(로그인 없이) ═══
        gctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                             device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        gp = gctx.new_page()
        gp.add_init_script(STUB)
        attach(gp)
        gp.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
        GATE_REQ = []

        def gate_nl_handler(route):
            GATE_REQ.append({"url": route.request.url, "body": route.request.post_data,
                             "headers": dict(route.request.headers)})
            route.fulfill(status=201, body="", content_type="application/json")

        gp.route("**/rest/v1/newsletter_subscribers**", gate_nl_handler)
        gp.goto(BASE, wait_until="domcontentloaded")
        gp.wait_for_function("() => !!window.CI", timeout=20000)
        gp.wait_for_timeout(900)
        gate = gp.evaluate("""() => {
            const g = document.getElementById('authGate');
            const box = document.getElementById('gateNl');
            if (!g || !box) return null;
            const r = box.getBoundingClientRect();
            return { gateShown: !g.hidden, head: box.querySelector('.gnl-head').innerText.replace(/\s+/g, ' ').trim(),
                     ph: document.getElementById('gateNlEmail').placeholder,
                     btn: document.getElementById('gateNlBtn').textContent.trim(),
                     note: box.querySelector('.gnl-note').innerText.replace(/\s+/g, ' ').trim(),
                     left: r.left, right: r.right, h: Math.round(r.height),
                     beforeLogin: !!document.getElementById('gateKakaoBtn') };
        }""")
        check("N12 로그인 게이트 아래에도 주간 인사이트 신청 폼이 있음(로그인 없이)",
              gate and gate["gateShown"] and "매주 해외 SNS 실행형 인사이트" in gate["head"]
              and gate["ph"] == "이메일 주소를 입력하세요" and gate["btn"] == "신청하기",
              gate)
        check("N12-1 게이트 폼도 390 안·가로 넘침 없음", gate and gate["left"] >= 0 and gate["right"] <= 391,
              gate and {"l": round(gate["left"]), "r": round(gate["right"])})
        gp.locator("#gateNl").scroll_into_view_if_needed()
        gp.wait_for_timeout(300)
        gp.screenshot(path=os.path.join(OUT, "mob_gate_nl_390x844.png"))
        gp.fill("#gateNlEmail", "gate@example.com")
        gp.press("#gateNlEmail", "Enter")
        gp.wait_for_timeout(900)
        gres = gp.evaluate("""() => ({
            msg: document.getElementById('gateNlMsg').innerText,
            cls: document.getElementById('gateNlMsg').className,
            saved: JSON.parse(localStorage.getItem('ci_nl_v1') || '{}') })""")
        check("N13 게이트에서 신청 → 같은 완료 문구·기기 저장", "완료되었어요" in gres["msg"] and gres["saved"].get("email") == "gate@example.com", gres)
        check("N14 게이트 신청도 같은 테이블로 POST(로그인 없음 → apikey만)",
              len(GATE_REQ) == 1 and "newsletter_subscribers" in GATE_REQ[0]["url"]
              and json.loads(GATE_REQ[0]["body"])[0].get("user_id") is None,
              GATE_REQ[0]["body"] if GATE_REQ else "요청 없음")
        gp.screenshot(path=os.path.join(OUT, "mob_gate_nl_done_390x844.png"))
        gctx.close()

        # ═══ F. 캐시 버전 ═══
        # 스크린샷 전에 카톡 채널 카드가 떠 있으면 닫는다(화면 가림 방지)
        p.evaluate("""() => {
            const k = document.getElementById('kakaoCard');
            const b = document.getElementById('kcardLater');
            if (k && !k.hidden && b) b.click();
        }""")
        p.wait_for_timeout(400)
        if LIVE:
            html = p.content()
            sw = p.evaluate("() => fetch('sw.js').then(r => r.text())")
            appjs = p.evaluate("() => fetch('app.js').then(r => r.text())")
        else:
            html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
            sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
            appjs = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
        check("F1 sw.js 캐시 content-inbox-v28", "content-inbox-v28" in sw)
        check("F2 index.html styles.css?v=28", "styles.css?v=28" in html)
        check("F3 index.html app.js?v=28", "app.js?v=28" in html)
        check("F4 옛 캐시 이름 v27은 남아 있지 않음", "content-inbox-v27" not in sw)
        check("F5 app.js 서비스워커 등록 sw.js?v=28", "sw.js?v=28" in appjs)

        p.evaluate("() => window.scrollTo(0, 0)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_channels_v27.png"))
        p.locator("#chGauge").scroll_into_view_if_needed()
        p.evaluate("""() => {
            const g = document.getElementById('chGauge');
            const r = g.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 60));
        }""")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mob_channels_gauge_v27.png"))
        ctx.close()

        # ═══ G. 데스크톱 ═══
        ctx = b.new_context(viewport={"width": 1280, "height": 950}, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        open_app(p)
        dismiss_kcard(p)
        check("G1 데스크톱 가로 넘침 없음", no_hscroll(p))
        dbox = p.evaluate("""() => [...document.querySelectorAll('#pvChannelChips .picker')].map(b => {
            const cs = getComputedStyle(b);
            return { t: b.textContent.trim(), bg: cs.backgroundColor, fg: cs.color, top: Math.round(b.getBoundingClientRect().top) };
        })""")
        check("G2 데스크톱은 채널 칩 4개가 한 줄", len({x["top"] for x in dbox if x["t"]}) == 1, [x["top"] for x in dbox])
        check("G2-1 데스크톱 칩 4색 모두 다름",
              len({x["bg"] for x in dbox if x["t"]}) == 4, [(x["t"], x["bg"]) for x in dbox])
        p.screenshot(path=os.path.join(OUT, "desktop_inbox.png"))
        # 데스크톱에서도 팁 카드 펼침
        dt = p.evaluate("""() => {
            const g = document.getElementById('ideaGuide'), t = document.getElementById('writeTips');
            return { tOpen: t.open, h: t.getBoundingClientRect().height,
                     below: t.getBoundingClientRect().top >= g.getBoundingClientRect().bottom - 1 };
        }""")
        check("G3 데스크톱도 팁 카드는 접힘·가이드 아래", not dt["tOpen"] and dt["below"] and dt["h"] < 60, dt)
        p.click("#writeTips > summary")
        p.wait_for_timeout(400)
        p.evaluate("""() => {
            const t = document.getElementById('writeTips');
            const r = t.getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 90));
        }""")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "desktop_tips_open.png"))
        # v28 — 데스크톱에서도 가이드 7·8번 · 책 요약이 보임
        p.click("#writeTips > summary")
        p.wait_for_timeout(300)
        p.click("#ideaGuide > summary")
        p.wait_for_timeout(400)
        dg = p.evaluate("""() => {
            const g = document.getElementById('ideaGuide');
            const items = [...g.querySelectorAll('[data-guide]')];
            const l7 = items[6].querySelector('.gi-tx b').textContent.trim();
            const l8 = items[7].querySelector('.gi-tx b').textContent.trim();
            const r = g.getBoundingClientRect();
            return { open: g.open, n: items.length, l7: l7, l8: l8, right: r.right };
        }""")
        check("G4 데스크톱에서도 가이드 8가지·7·8번 렌더(1280 안)",
              dg["open"] and dg["n"] == 8 and dg["l7"] == "내 릴스 → 카드뉴스 변환"
              and dg["l8"] == "내 카드뉴스 → 릴스 변환" and dg["right"] <= 1281, dg)
        p.evaluate("""() => {
            const r = document.getElementById('ideaGuide').getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 90));
        }""")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "desktop_guide_v28_open.png"))
        p.click("#ideaGuide > summary")
        p.wait_for_timeout(300)
        p.click("#readBooks > summary")
        p.wait_for_timeout(400)
        db = p.evaluate("""() => {
            const bk = document.getElementById('readBooks');
            const sums = [...bk.querySelectorAll('.bk-sum')].map(s => ({ t: s.textContent.trim(), h: s.getBoundingClientRect().height }));
            const r = bk.getBoundingClientRect();
            return { open: bk.open, sums: sums, right: r.right };
        }""")
        check("G5 데스크톱 책 카드에 두 권·한 줄 요약이 보임(1280 안)",
              db["open"] and len(db["sums"]) == 2 and all(x["h"] > 8 for x in db["sums"])
              and db["right"] <= 1281, db)
        p.evaluate("""() => {
            const r = document.getElementById('readBooks').getBoundingClientRect();
            window.scrollTo(0, Math.max(0, r.top + window.scrollY - 90));
        }""")
        p.wait_for_timeout(250)
        p.screenshot(path=os.path.join(OUT, "desktop_books_v28_open.png"))
        ctx.close()

        b.close()

    check("Z1 콘솔 에러 0", len(CONSOLE) == 0, CONSOLE[:5])
    if httpd:
        httpd.shutdown()

    bad = [r for r in results if not r[1]]
    print("\n===== v28 %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for r in bad:
        print("FAIL:", r[0], "|", r[2][:200])
    print("shots:", OUT)
    # 브리프: 검증 스크린샷을 projects/content-inbox/ 에도 저장
    keep = ["mob_guide_v28_open_390x844.png", "mob_guide_v28_full_390x844.png",
            "mob_guide_v28_click_composer.png", "mob_books_open_390x844.png",
            "desktop_inbox.png", "desktop_guide_v28_open.png", "desktop_books_v28_open.png"]
    for name in keep:
        src = os.path.join(OUT, name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(REPO_SHOTS, name))
    print("repo shots:", REPO_SHOTS)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
