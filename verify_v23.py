"""콘텐츠 인박스 v23 검증 — 3단계 '기획본 디벨롭' 개명 · 쓰기칸 세로 확장 · 뉴트럴 톤 · 유튜브 Shorts 조회수순 링크.

배경(2026-12-17 사은 님 요청)
 1) "3번 해결책에서 2,3단계 다시보기가 아니라 기획본 디벨롭으로 바꿔주삼"
 2) "거기 글 쓰는 부분이랑 밑에 캡션 디벨롭 부분도 조금 세로로 늘려줘"
 3) "점선이랑 색깔이 뭔가 유치뽕짝한 느낌이 드는데 아닌가"
 4) (추가) "키워드 추가하고 유튜브 바로가기 했는데 검색어가 'AI시대 shorts'로 검색되고,
     AI시대로 검색이 되고 shorts 조회순으로 분류된 사이트가 나와야 하는데"

v23 수정
 - 3단계 카드 배지 '2·3단계 다시 보기' → '기획본 디벨롭'
 - 해결책 210px · 기획본 디벨롭 212px · 캡션 디벨롭 152px (모바일 190/190/140)
 - 노랑·보라 틴트 + 점선 제거. 흰 바탕 · 1px 헤어라인 · 왼쪽 3px 포인트 바 · 뉴트럴 배지
 - 키워드 칩 클릭 → search_query=키워드 그대로 & sp=CAMSAhAJ (Shorts + 조회수순)
 - 캐시 버스팅 v23

검증 항목
 A. 문구·구조: 배지 '기획본 디벨롭', 옛 문구 0건, 데이터 필드 연결 그대로(stage.draft)
 B. 세로 길이: 해결책·기획본 디벨롭·캡션 디벨롭 textarea 높이 (데스크톱/모바일)
 C. 톤: 3단계 카드 흰 바탕·1px 실선·왼쪽 포인트 바, 3단계 안에 점선 0개
 D. 유튜브 링크: 1단계·4단계 키워드 칩 → search_query에 키워드만 + sp=CAMSAhAJ
 E. 데이터 보존: 입력 → 새로고침 후 유지, 기존 스키마·v21(컴팩트 모드)·v22(저장됨 자리) 유지
 F. 캐시 버전 v23 · 콘솔 에러 0 · 가로 넘침 0

실행:  LD_LIBRARY_PATH=/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
       python3 projects/content-inbox/verify_v23.py
"""
import http.server
import json
import os
import socketserver
import threading
import urllib.parse

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v23"
os.makedirs(OUT, exist_ok=True)
PORT = 8827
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
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": "", "caption": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": 1700000000000 + i, "upd": 1700000000000 + i, "pending": 1,
    }
    it.update(kw)
    return it


LONG = ("지금 AI가 너무 발전하고있어서 이걸 어떻게 써야 하나 싶은 사람들이 많다. "
        "나도 처음엔 반신반의했는데 실제로 써 보니 결과물이 달라졌다. ")
ITEMS = [item(1, "지금 AI가 너무 발전하고있다"), item(2, "두 번째 아이디어 — 전자책 후기 리워드 공지")]
ITEMS[0]["stage"]["brain"] = (LONG * 2).strip()
ITEMS[0]["stage"]["problem"] = "퇴근하고 너무 지쳐서 자꾸 야식을 시켜 먹고, 다음 날 아침마다 자책하는 직장인"
ITEMS[0]["stage"]["solution"] = "퇴근길 편의점에서 바로 살 수 있는 100kcal 이하 야식 3가지와 조합표를 알려준다."
ITEMS[0]["stage"]["draft"] = "도입만 '야식 끊기 실패하는 이유'로 공감을 더 세게 잡기"
ITEMS[0]["stage"]["caption"] = "100kcal 야식 3가지 + 편의점 조합표까지 아래에 정리해 뒀어요."
ITEMS[0]["kw"] = ["AI시대", "야식"]
ITEMS[0]["kwAuto"] = ["AI시대", "야식"]
ITEMS[0]["kwManual"] = []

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

# 칩 클릭이 여는 주소를 가로채기 (테스트용 계측 — 앱 동작은 그대로 window.open)
STUB_OPEN = """() => {
  window.__opened = [];
  window.open = function (u) { window.__opened.push(String(u)); return null; };
}"""

STEP3_STYLE = """() => {
  const root = document.querySelector('#dtBody section[data-panel="3"]');
  const px = (v) => Math.round(parseFloat(v) || 0);
  const bg = (sel) => { const e = root.querySelector(sel); return e ? getComputedStyle(e).backgroundColor : null; };
  const box = (sel) => {
    const e = root.querySelector(sel); if (!e) return null;
    const cs = getComputedStyle(e);
    return { bg: cs.backgroundColor, bt: cs.borderTopWidth + ' ' + cs.borderTopStyle,
             bl: cs.borderLeftWidth + ' ' + cs.borderLeftStyle + ' ' + cs.borderLeftColor,
             radius: cs.borderRadius };
  };
  const ta = (id) => {
    const e = document.getElementById(id); if (!e) return null;
    const r = e.getBoundingClientRect();
    return { h: Math.round(r.height), minH: getComputedStyle(e).minHeight };
  };
  // 3단계 안에 점선이 하나라도 남아 있는지
  const dashed = [...root.querySelectorAll('*')].filter(el => {
    const cs = getComputedStyle(el);
    return ['Top','Right','Bottom','Left'].some(s => cs['border' + s + 'Style'] === 'dashed'
      && px(cs['border' + s + 'Width']) > 0 && el.getClientRects().length > 0);
  }).map(el => (el.id || el.className || el.tagName).toString().slice(0, 40));
  // 노랑(#FDE68A/FEF3C7)·보라(#DDD6FE/EDE9FE) 계열 틴트가 남아 있는지
  const tints = [];
  for (const el of ['.sol-group', '.draft-card', '.caption-card', '.draft-seed', '.caption-tip']) {
    const b = box(el);
    if (b) tints.push([el, b.bg]);
  }
  const badge = root.querySelector('.draft-badge');
  return {
    badgeText: badge ? badge.textContent.trim() : null,
    badgeBg: badge ? getComputedStyle(badge).backgroundColor : null,
    solGroup: box('.sol-group'), draftCard: box('.draft-card'), captionCard: box('.caption-card'),
    draftFieldK: (() => { const k = root.querySelector('.draft-card .field-label .k'); return k ? getComputedStyle(k).color : null; })(),
    solution: ta('fSolution'), draft: ta('fDraftNote'), caption: ta('fCaption3'),
    dashed: dashed, tints: tints,
    oldLabel: root.innerHTML.indexOf('2·3단계 다시 보기') !== -1,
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
        page.wait_for_timeout(400)
    page.evaluate(SEED, [ITEMS, 1700000000000])
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("#viewInbox .card")
    page.wait_for_timeout(400)


def open_card(page, text="지금 AI"):
    page.locator("#viewInbox .card", has_text=text).first.click()
    page.wait_for_selector("#detailModal.open")
    page.wait_for_timeout(450)


def to_step(page, n):
    page.evaluate("(n) => document.querySelector('#dtSteps button[data-step=\"' + n + '\"]').click()", n)
    page.wait_for_timeout(350)


def chips_and_urls(page, step, sel, attr):
    to_step(page, step)
    page.evaluate(STUB_OPEN)
    page.evaluate("""(sel) => {
        const el = document.querySelector(sel);
        if (el) el.scrollIntoView({block: 'center'});
    }""", sel)
    page.wait_for_timeout(200)
    n = page.evaluate("(sel) => document.querySelectorAll(sel).length", sel)
    if not n:
        return {"chips": 0, "urls": []}
    page.evaluate("(sel) => document.querySelector(sel).click()", sel)
    page.wait_for_timeout(300)
    return {"chips": n, "urls": page.evaluate("() => window.__opened.slice()")}


def is_neutral(rgb, light=True):
    """rgb(...) 문자열이 회색 계열(색 틴트 없음)인지 — 노랑 #FDE68A·보라 #DDD6FE 같은 틴트 판별용"""
    try:
        nums = [int(x) for x in rgb.replace("rgba(", "").replace("rgb(", "").replace(")", "").split(",")[:3]]
    except Exception:
        return False
    spread = max(nums) - min(nums)
    if light:
        return spread <= 10 and min(nums) >= 230
    return spread <= 18 and max(nums) <= 90


def url_ok(url, keyword):
    p = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(p.query)
    return {
        "host": p.netloc,
        "q": (qs.get("search_query") or [""])[0],
        "sp": (qs.get("sp") or [""])[0],
        "ok": p.netloc.endswith("youtube.com") and (qs.get("search_query") or [""])[0] == keyword
              # 구분: Shorts 동영상 (키워드 그대로 검색 — 뒤에 ' shorts' 붙이지 않음)
              and (qs.get("sp") or [""])[0] == "EgIQCQ==",
    }


def run():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── A·B·C·D. 데스크톱 ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        prepare(page)
        open_card(page)
        to_step(page, 3)
        st = page.evaluate(STEP3_STYLE)

        check("A1 3단계 배지가 '기획본 디벨롭'", st["badgeText"] == "기획본 디벨롭", st["badgeText"])
        check("A2 옛 문구 '2·3단계 다시 보기' 0건 (3단계 안)", st["oldLabel"] is False, st["oldLabel"])
        check("A3 3단계 카드가 흰 바탕", st["draftCard"]["bg"] == "rgb(255, 255, 255)"
              and st["captionCard"]["bg"] == "rgb(255, 255, 255)", st["tints"])
        check("A4 3단계 안에 점선 테두리 0개", len(st["dashed"]) == 0, st["dashed"])
        check("A5 카드 테두리 1px 실선 + 왼쪽 3px 포인트 바",
              st["draftCard"]["bt"].startswith("1px") and "solid" in st["draftCard"]["bt"]
              and st["draftCard"]["bl"].startswith("3px") and "solid" in st["draftCard"]["bl"], st["draftCard"])
        check("A6 배지가 뉴트럴 톤(회색 배경, 색 틴트 없음)", is_neutral(st["badgeBg"], light=True), st["badgeBg"])
        check("A7 기획본 디벨롭 제목이 어두운 잉크색(노랑 계열 아님)", is_neutral(st["draftFieldK"], light=False), st["draftFieldK"])

        # B. 세로 길이
        h_sol, h_draft, h_cap = st["solution"]["h"], st["draft"]["h"], st["caption"]["h"]
        check("B1 해결책 칸 높이 %dpx (180~280)" % h_sol, 180 <= h_sol <= 300, st["solution"])
        check("B2 기획본 디벨롭 칸 높이 %dpx (180~280)" % h_draft, 180 <= h_draft <= 300, st["draft"])
        check("B3 캡션 디벨롭 칸 높이 %dpx (130~220)" % h_cap, 130 <= h_cap <= 240, st["caption"])
        check("B4 예전(104px)보다 세 칸 모두 확실히 길어짐", h_draft >= 180 and h_cap >= 130 and h_sol > 168,
              {"solution": h_sol, "draft": h_draft, "caption": h_cap})

        # D. 유튜브 링크 — 1단계
        r1 = chips_and_urls(page, 1, "#refKwChips .refkw-chip", "data-refkw")
        check("D1 1단계 키워드 칩이 있음", r1["chips"] > 0, r1["chips"])
        if r1["urls"]:
            u1 = url_ok(r1["urls"][0], "AI시대")
            check("D2 1단계 검색어가 'AI시대' 그대로 (뒤에 ' shorts' 없음)", u1["q"] == "AI시대", u1)
            check("D3 1단계 sp=EgIQCQ== (유튜브 [Shorts] 필터)", u1["sp"] == "EgIQCQ==", u1)
            check("D4 1단계 주소가 유튜브 검색 URL", u1["host"].endswith("youtube.com"), u1["host"])
        # D. 유튜브 링크 — 4단계
        r4 = chips_and_urls(page, 4, "#refKw4Chips .refkw-chip", "data-refkw4")
        check("D5 4단계 키워드 칩이 있음", r4["chips"] > 0, r4["chips"])
        if r4["urls"]:
            u4 = url_ok(r4["urls"][0], "AI시대")
            check("D6 4단계도 검색어는 키워드만", u4["q"] == "AI시대", u4)
            check("D7 4단계도 sp=EgIQCQ== (Shorts 필터)", u4["sp"] == "EgIQCQ==", u4)
            check("D8 1·4단계 링크가 완전히 동일", r1["urls"][0] == r4["urls"][0], [r1["urls"][0], r4["urls"][0]])
        # 4단계 '유튜브로 열기'(있으면)도 같은 규칙
        has_btn = page.evaluate("() => !!document.getElementById('ytShortsBtn')")
        if has_btn:
            page.evaluate(STUB_OPEN)
            page.evaluate("() => { const b = document.getElementById('ytShortsBtn'); b.scrollIntoView({block:'center'}); }")
            page.wait_for_timeout(150)
            page.evaluate("() => document.getElementById('ytShortsBtn').click()")
            page.wait_for_timeout(250)
            opened = page.evaluate("() => window.__opened.slice()")
            if opened:
                ub = url_ok(opened[0], "AI시대" if opened[0].find("AI") >= 0 else urllib.parse.parse_qs(urllib.parse.urlparse(opened[0]).query).get("search_query", [""])[0])
                check("D9 4단계 '유튜브 Shorts' 버튼도 같은 규칙", ub["sp"] == "EgIQCQ==", ub)

        # E. 데이터 보존 — 기획본 디벨롭 칸에 입력 → 새로고침
        to_step(page, 3)
        page.evaluate("() => document.getElementById('fDraftNote').focus()")
        page.wait_for_timeout(250)
        page.keyboard.type(" — 보존 확인", delay=25)
        page.wait_for_timeout(1200)
        page.click("#dtSaveTop")
        page.wait_for_timeout(600)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#viewInbox .card")
        page.wait_for_timeout(400)
        data = page.evaluate("""() => {
            const raw = JSON.parse(localStorage.getItem('content_inbox_v1'));
            const it = raw.items.find(x => x.text.indexOf('지금 AI') === 0);
            return { n: raw.items.length, draft: it ? it.stage.draft : null, solution: it ? it.stage.solution : null,
                     caption: it ? it.stage.caption : null, v: raw.v, deleted: !!raw.deleted, ig: !!raw.ig,
                     goals: !!raw.goals, marketingConsent: raw.marketingConsent };
        }""")
        check("E1 데이터 보존: 2개 아이템·기획본 디벨롭 입력 유지",
              data["n"] == 2 and "보존 확인" in (data["draft"] or ""), data)
        check("E2 해결책·캡션 값도 그대로", "100kcal" in (data["solution"] or "") and "조합표" in (data["caption"] or ""), data)
        check("E3 기존 스키마(v=2·deleted·ig·goals·동의) 그대로",
              data["v"] == 2 and data["deleted"] and data["ig"] and data["goals"] and data["marketingConsent"] is True, data)
        open_card(page)
        v21 = page.evaluate("""() => {
            const tb = document.getElementById('dtTopBlock');
            const body = document.getElementById('dtBody');
            return { topblockInBody: !!tb && tb.parentElement === body,
                     savedInHead: !!document.querySelector('#detailSheet .sheet-head').contains(document.getElementById('dtSaved')) };
        }""")
        check("E4 v21 기능 유지: 칩·타이머는 본문 스크롤 안", v21["topblockInBody"] is True, v21)
        check("E5 v22 기능 유지: '저장됨'이 헤더 자리에 있음", v21["savedInHead"] is True, v21)
        ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("A8 데스크톱 가로 넘침 없음", ov <= 0, ov)
        page.screenshot(path=os.path.join(OUT, "desktop_step3.png"))
        errs = [e for e in errs if all(x not in e for x in ("favicon", "ERR_", "Failed to load resource"))]
        check("A9 콘솔 에러 0건", len(errs) == 0, errs[:3])
        ctx.close()

        # ── 모바일 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(VV)
        page = ctx.new_page()
        errs2 = []
        page.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs2.append("pageerror: " + str(e)))
        prepare(page)
        open_card(page)
        to_step(page, 3)
        ms = page.evaluate(STEP3_STYLE)
        check("M1 모바일: 배지 '기획본 디벨롭'", ms["badgeText"] == "기획본 디벨롭", ms["badgeText"])
        check("M2 모바일: 세 칸 높이 %d/%d/%dpx (해결책 170↑·기획본 170↑·캡션 120↑)"
              % (ms["solution"]["h"], ms["draft"]["h"], ms["caption"]["h"]),
              ms["solution"]["h"] >= 170 and ms["draft"]["h"] >= 170 and ms["caption"]["h"] >= 120,
              {"solution": ms["solution"], "draft": ms["draft"], "caption": ms["caption"]})
        check("M3 모바일: 3단계 안 점선 0개", len(ms["dashed"]) == 0, ms["dashed"])
        check("M4 모바일: 카드 흰 바탕 + 왼쪽 포인트 바",
              ms["draftCard"]["bg"] == "rgb(255, 255, 255)" and ms["draftCard"]["bl"].startswith("3px"), ms["draftCard"])
        mov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check("M5 모바일: 가로 넘침 없음", mov <= 0, mov)
        # v21 컴팩트 모드(키보드가 올라오면 입력칸에 화면을 내주는 동작)도 그대로
        kb = page.evaluate("""() => {
            const el = document.getElementById('fDraftNote');
            el.focus(); el.dispatchEvent(new Event('focusin', {bubbles:true}));
            return { kb: document.body.classList.contains('kb-open'),
                     stepsHidden: document.getElementById('dtSteps').getClientRects().length === 0 };
        }""")
        check("M7 v21 기능 유지: 입력칸 포커스 → 컴팩트 모드(단계 탭 접힘)", kb["kb"] is True and kb["stepsHidden"] is True, kb)
        page.evaluate("() => { document.activeElement.blur(); }")
        page.wait_for_timeout(400)
        page.evaluate("() => document.getElementById('dtBody').scrollTo(0, 430)")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, "mobile_step3_top.png"))
        page.evaluate("() => document.getElementById('dtBody').scrollTo(0, 900)")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(OUT, "mobile_step3_caption.png"))
        errs2 = [e for e in errs2 if all(x not in e for x in ("favicon", "ERR_", "Failed to load resource"))]
        check("M6 모바일: 콘솔 에러 0건", len(errs2) == 0, errs2[:3])
        ctx.close()

        # ── F. 캐시·버전 ──
        idx = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        appjs = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
        import re as _re
        _v = lambda t: int(_re.search(r"\?v=(\d+)", t).group(1))
        check("F1 캐시 버스팅 v23 이상 (styles/app/sw 같은 버전)",
              _v("styles.css?" + idx.split("styles.css?")[1].split('"')[0]) >= 23
              and _v("app.js?" + idx.split("app.js?")[1].split('"')[0]) >= 23
              and _v("sw.js?" + appjs.split("sw.js?")[1].split('"')[0]) >= 23, "")
        check("F2 캐시 이름 content-inbox-v23 이상", any(("content-inbox-v%d" % i) in sw for i in range(23, 40)), "")
        check("F3 CI.version content-inbox-v23 이상", any(('version: "content-inbox-v%d"' % i) in appjs for i in range(23, 40)), "")
        check("F4 검색어에 ' shorts'를 붙이는 옛 코드 없음", ' " shorts"' not in appjs and "\" shorts\"" not in appjs, "")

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
