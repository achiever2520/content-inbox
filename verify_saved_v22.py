"""콘텐츠 인박스 v22 검증 — 자동 저장 '저장됨' 배지가 떠도 화면이 1px도 흔들리지 않는가.

배경(2026-12-17 사은 님 제보):
"자꾸 스크립트 쓰는데 '저장됨' 이게 왔다갔다 하니까 계속 줄칸이 왔다갔다해
 저장됨이 상단 완료부분 옆에 뜨거나 그냥 뜨지 말거나 이렇게 해줘"

원인: #dtSaved 가 유형 칩 줄(.dt-tags) 안에 있어서, 자동 저장 때마다 나타났다 사라지며
      칩 줄 높이를 32px 밀었다 → 기획 타이머·제작 단계·본문이 통째로 들썩임.

v22 수정
 1) #dtSaved 를 헤더(.sheet-head .head-top)의 고정 자리로 이동 — ✓ 완료 왼쪽
    (모바일: 제목 줄 오른쪽 / 키보드 컴팩트 모드: 제목과 ✓ 사이)
 2) hidden 토글 → visibility/opacity 토글. 자리(폭·높이)는 상시 잡아 두어 레이아웃 시프트 0
 3) 캐시 버스팅 v22 (sw.js content-inbox-v22, styles/app.js?v=22)

검증 항목
 A. 데스크톱 1280×900 — 실제 타이핑 3~4초 동안 rAF 프레임마다 좌표를 재서
    유형 칩·칩 줄·기획 타이머·제작 단계·본문 카드·헤더 버튼의 이동량이 0px
 B. 모바일 390×844 — 같은 조건, '저장됨'이 뜨는 순간에도 배지 자리 고정
 C. 모바일 kb-open(가시영역 420) — 글 쓰는 중에도 배지가 제목 줄에 뜨고 0px
 D. 모바일 360×640 — 좁은 화면에서도 헤더가 깨지지 않고 가로 스크롤 없음, 0px
 E. 데이터 100% 보존(content_inbox_v1) + v21 기능(칩 줄이 본문 스크롤 안, kb-open 접힘) 유지
 F. 캐시 버전 v22, 콘솔 에러 0

실행:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       python3 projects/content-inbox/verify_saved_v22.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/content-inbox-v22-saved"
os.makedirs(OUT, exist_ok=True)
PORT = 8821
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


ITEMS = [
    item(1, "지금 AI가 너무 발전하고있다"),
    item(2, "로컬에서 적어 둔 두 번째 아이디어 — 전자책 후기 리워드 공지"),
    item(3, "세 번째 — 인스타 스토리 3장 구성"),
    # 긴 제목: 모바일에서 2줄이 되는 제목에서도 배지 자리가 흔들리지 않는지
    item(4, "퇴근길 편의점에서 바로 살 수 있는 100kcal 이하 야식 세 가지를 알려주는 릴스 기획 아이디어"),
]
ITEMS[0]["stage"]["brain"] = "야식 릴스 기획. 100kcal 이하 3가지."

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

PROBE_START = """() => {
  const lay = (el) => {
    let x = 0, y = 0, n = el;
    while (n && n !== document.body) { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }
    return { t: y, l: x, w: el.offsetWidth, h: el.offsetHeight };
  };
  const pick = () => ({
    head:       document.querySelector('#detailSheet .sheet-head'),
    headTop:    document.querySelector('#detailSheet .head-top'),
    title:      document.getElementById('dtTitle'),
    meta:       document.getElementById('dtMeta'),
    done:       document.getElementById('dtDoneBtn'),
    star:       document.getElementById('dtStar'),
    saveTop:    document.getElementById('dtSaveTop'),
    close:      document.getElementById('dtClose'),
    steps:      document.getElementById('dtSteps'),
    body:       document.getElementById('dtBody'),
    tags:       document.querySelector('#detailSheet .dt-tags'),
    typeChips:  document.getElementById('dtTypeChips'),
    firstChip:  document.querySelector('#dtTypeChips .chip'),
    plan:       document.getElementById('dtPlanBar'),
    track:      document.getElementById('dtTrack'),
    topblock:   document.getElementById('dtTopBlock'),
    firstPanel: document.querySelector('#dtBody section[data-panel]'),
    fieldLabel: document.querySelector('#dtBody section[data-panel] .field-label'),
  });
  const base = {};
  const now = pick();
  for (const k in now) {
    if (!now[k]) continue;
    base[k] = lay(now[k]);
  }
  window.__probe = { base: base, max: {}, samples: 0, states: [], pillRectDelta: 0 };
  const saved = document.getElementById('dtSaved');
  window.__probe.pillBase = lay(saved);
  const tick = () => {
    const cur = pick();
    for (const k in base) {
      if (!cur[k]) continue;
      const c = lay(cur[k]);
      // 패널 '높이'는 내용(키워드 칩 등)에 따라 정당하게 변한다 → 위치(t·l·w)만 본다
      const posOnly = (k === 'firstPanel' || k === 'fieldLabel' || k === 'body');
      const d = Math.max(Math.abs(c.t - base[k].t), Math.abs(c.l - base[k].l), Math.abs(c.w - base[k].w),
                         posOnly ? 0 : Math.abs(c.h - base[k].h));
      window.__probe.max[k] = Math.max(window.__probe.max[k] || 0, Math.round(d * 100) / 100);
    }
    const s = getComputedStyle(saved);
    const st = (s.visibility === 'visible' && +s.opacity > 0.5) ? 'shown' : 'hidden';
    if (window.__probe.states[window.__probe.states.length - 1] !== st) window.__probe.states.push(st);
    const pl = lay(saved);
    const pb = window.__probe.pillBase;
    const pd = Math.max(Math.abs(pl.l - pb.l), Math.abs(pl.t - pb.t), Math.abs(pl.w - pb.w), Math.abs(pl.h - pb.h));
    window.__probe.pillRectDelta = Math.max(window.__probe.pillRectDelta, Math.round(pd * 100) / 100);
    window.__probe.samples++;
    window.__probeRaf = requestAnimationFrame(tick);
  };
  window.__probeRaf = requestAnimationFrame(tick);
}"""

PROBE_STOP = """() => {
  cancelAnimationFrame(window.__probeRaf);
  const p = window.__probe;
  return { max: p.max, samples: p.samples, states: p.states, pillRectDelta: p.pillRectDelta,
           base: p.base, pillBase: p.pillBase };
}"""

# 배지·제목·버튼이 서로 겹치지 않는지 (배지 자리가 '고정 자리'로 실제 비어 있는지)
OVERLAP = """() => {
  const r = (el) => { const b = el.getBoundingClientRect(); return { l: b.left, t: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height }; };
  const hit = (a, b) => !(a.r <= b.l + 0.5 || b.r <= a.l + 0.5 || a.b <= b.t + 0.5 || b.b <= a.t + 0.5);
  const saved = document.getElementById('dtSaved');
  const cs = getComputedStyle(saved);
  const S = r(saved);
  const out = { pillW: Math.round(S.w), pillH: Math.round(S.h), visibility: cs.visibility, opacity: cs.opacity, hits: [] };
  for (const [name, el] of [['title', document.getElementById('dtTitle')],
                            ['meta', document.getElementById('dtMeta')],
                            ['done', document.getElementById('dtDoneBtn')],
                            ['star', document.getElementById('dtStar')],
                            ['saveTop', document.getElementById('dtSaveTop')],
                            ['close', document.getElementById('dtClose')]]) {
    if (!el) continue;
    const c = getComputedStyle(el);
    if (c.display === 'none' || el.getClientRects().length === 0) continue;
    if (hit(S, r(el))) out.hits.push(name);
  }
  out.docOverflowX = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  return out;
}"""


def prepare(page):
    page.route("**://cdn.jsdelivr.net/**", lambda route: route.abort())
    page.route("**supabase**", lambda route: route.abort())
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector("#fabWrite")
    page.wait_for_timeout(250)
    if LIVE:   # 배포본 검증: 옛 서비스워커·캐시를 지우고 새 코드로 다시 연다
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


def open_card(page, text):
    page.locator("#viewInbox .card", has_text=text).first.click()
    page.wait_for_selector("#detailModal.open")
    page.wait_for_timeout(500)


def type_and_probe(page, text="추가로 떠오른 장면을 적어 봅니다. ", field="#fOrig"):
    """실제 타이핑 → 자동 저장 → '저장됨' 표시/숨김을 rAF로 프레임마다 계측.
    포커스로 인한 컴팩트 모드(kb-open) 전환·스크롤 보정이 끝난 뒤에 기준을 잡는다."""
    page.locator(field).click()
    page.wait_for_timeout(700)
    page.evaluate(PROBE_START)
    page.wait_for_timeout(120)
    page.keyboard.type(text, delay=70)
    page.wait_for_timeout(2600)          # 저장 1.2초 표시가 최소 두 번은 지나가게
    return page.evaluate(PROBE_STOP)


def zero_shift(probe, allow_keys=("__scrollH",)):
    bad = {k: v for k, v in probe["max"].items() if v > 0.5 and k not in allow_keys}
    return bad


def run():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── A. 데스크톱 ──
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        prepare(page)
        open_card(page, "지금 AI")
        base = page.evaluate(PROBE_STOP if False else """() => {
            const s = document.getElementById('dtSaved'); const cs = getComputedStyle(s);
            const tags = document.querySelector('#detailSheet .dt-tags');
            return { inTags: !!tags && tags.contains(s), inHead: !!document.querySelector('#detailSheet .sheet-head').contains(s),
                     visibility: cs.visibility, opacity: cs.opacity, display: cs.display, hidden: s.hidden,
                     w: Math.round(s.getBoundingClientRect().width), h: Math.round(s.getBoundingClientRect().height) };
        }""")
        check("A1 데스크톱: '저장됨'이 유형 칩 줄이 아니라 헤더에 있음",
              base["inHead"] and not base["inTags"], base)
        check("A2 데스크톱: 평소엔 보이지 않지만 자리(폭·높이)는 잡혀 있음",
              base["visibility"] == "hidden" and base["opacity"] == "0" and base["w"] > 30, base)
        p = type_and_probe(page)
        bad = zero_shift(p)
        check("A3 데스크톱: 타이핑 중 '저장됨' 표시/숨김에도 좌표 이동 0px", not bad, bad)
        check("A4 데스크톱: '저장됨'이 실제로 떴다가 사라짐", "shown" in p["states"] and "hidden" in p["states"], p["states"])
        check("A5 데스크톱: 배지 자체 좌표도 고정", p["pillRectDelta"] < 0.5, p["pillRectDelta"])
        ov = page.evaluate(OVERLAP)
        page.evaluate("() => document.getElementById('dtSaved').classList.add('on')")
        page.wait_for_timeout(80)
        ov_on = page.evaluate(OVERLAP)
        check("A6 데스크톱: 배지가 제목·완료·저장·닫기 버튼과 겹치지 않음", not ov_on["hits"], ov_on)
        page.screenshot(path=os.path.join(OUT, "desktop_shown.png"))
        print("   (데스크톱 표본 %d프레임)" % p["samples"])
        ctx.close()

        # ── B/C/D. 모바일 ──
        for (w, h, kb, tag) in [(390, 844, False, "B 390×844"), (390, 844, True, "C 390×844 kb-open"), (360, 640, False, "D 360×640")]:
            ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True,
                                      device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
            ctx.add_init_script(VV)
            page = ctx.new_page()
            errs2 = []
            page.on("console", lambda m: errs2.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs2.append("pageerror: " + str(e)))
            prepare(page)
            open_card(page, "지금 AI")
            if kb:
                page.locator("#fOrig").click()
                page.wait_for_timeout(600)
                kbo = page.evaluate("() => ({ kb: document.body.classList.contains('kb-open'), stepsHidden: document.getElementById('dtSteps').getClientRects().length === 0 })")
                check(tag + ": 입력칸 포커스 → 컴팩트 모드(단계 탭 접힘)", kbo["kb"] and kbo["stepsHidden"], kbo)
                page.evaluate("() => document.activeElement.blur()")
                page.wait_for_timeout(400)
            pre = page.evaluate("""() => {
                const s = document.getElementById('dtSaved'); const cs = getComputedStyle(s);
                return { inHead: !!document.querySelector('#detailSheet .sheet-head').contains(s),
                         visibility: cs.visibility, opacity: cs.opacity, w: Math.round(s.getBoundingClientRect().width),
                         overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            check(tag + ": 배지가 헤더 고정 자리에 있고 평소엔 숨김", pre["inHead"] and pre["visibility"] == "hidden", pre)
            check(tag + ": 가로 스크롤 없음", pre["overflowX"] <= 0, pre["overflowX"])
            p2 = type_and_probe(page, "키보드로 문장을 이어서 적어 봅니다. ")
            bad2 = zero_shift(p2)
            check(tag + ": 타이핑 중 좌표 이동 0px", not bad2, bad2)
            check(tag + ": '저장됨' 표시/숨김 확인", "shown" in p2["states"] and "hidden" in p2["states"], p2["states"])
            check(tag + ": 배지 좌표 고정", p2["pillRectDelta"] < 0.5, p2["pillRectDelta"])
            ov2 = page.evaluate(OVERLAP)
            check(tag + ": 배지가 제목·버튼과 겹치지 않음", not ov2["hits"], ov2)
            page.evaluate("() => document.getElementById('dtSaved').classList.add('on')")
            page.wait_for_timeout(90)
            page.screenshot(path=os.path.join(OUT, "mobile_%s_shown.png" % ("kb" if kb else "%dx%d" % (w, h))))
            page.evaluate("() => document.getElementById('dtSaved').classList.remove('on')")
            page.wait_for_timeout(60)
            page.screenshot(path=os.path.join(OUT, "mobile_%s_hidden.png" % ("kb" if kb else "%dx%d" % (w, h))))
            # 긴 제목(2줄) 카드에서도 배지 자리 고정
            page.evaluate("() => document.getElementById('dtClose').click()")
            page.wait_for_timeout(300)
            page.locator("#viewInbox .card", has_text="퇴근길 편의점").first.click()
            page.wait_for_selector("#detailModal.open")
            page.wait_for_timeout(450)
            p3 = type_and_probe(page, "긴 제목 카드에서도 흔들리지 않는지 확인합니다. ")
            check(tag + " 긴 제목 카드: 좌표 이동 0px", not zero_shift(p3), zero_shift(p3))
            ov3 = page.evaluate(OVERLAP)
            check(tag + " 긴 제목 카드: 배지 겹침 없음", not ov3["hits"], ov3)
            page.evaluate("() => document.getElementById('dtSaved').classList.add('on')")
            page.wait_for_timeout(90)
            page.screenshot(path=os.path.join(OUT, "mobile_%s_longtitle_shown.png" % ("kb" if kb else "%dx%d" % (w, h))))
            check(tag + ": 콘솔 에러 0", len([e for e in errs2 if "favicon" not in e and "ERR_" not in e]) == 0, errs2[:3])
            ctx.close()

        # ── E. 데이터 보존 + v21 기능 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(VV)
        page = ctx.new_page()
        prepare(page)
        open_card(page, "지금 AI")
        page.evaluate("() => { const el = document.getElementById('fCaption'); el.scrollIntoView({block:'center'}); el.focus(); }")
        page.wait_for_timeout(500)
        page.keyboard.type("보존 확인 문장", delay=30)
        page.wait_for_timeout(1400)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#viewInbox .card")
        page.wait_for_timeout(400)
        data = page.evaluate("""() => {
            const raw = JSON.parse(localStorage.getItem('content_inbox_v1'));
            const it = raw.items.find(x => x.text.indexOf('지금 AI') === 0);
            return { n: raw.items.length, caption: it ? it.stage.caption : null, v: raw.v, deleted: !!raw.deleted,
                     ig: !!raw.ig, goals: !!raw.goals, marketingConsent: raw.marketingConsent };
        }""")
        check("E1 데이터 100% 보존: 4개 아이템·입력 내용·기존 스키마 그대로",
              data["n"] == 4 and "보존 확인 문장" in (data["caption"] or "") and data["v"] == 2 and data["ig"] and data["goals"],
              data)
        v21 = page.evaluate("""() => {
            const tb = document.getElementById('dtTopBlock');
            const body = document.getElementById('dtBody');
            const tags = document.querySelector('#detailSheet .dt-tags');
            return { topblockInBody: !!tb && tb.parentElement === body && body.contains(tags),
                     noTagsInFixed: !document.querySelector('#detailSheet .sheet-fixed .dt-tags'),
                     inTagsSaved: !!tags && tags.contains(document.getElementById('dtSaved')) };
        }""")
        check("E2 v21 기능 유지: 칩·타이머·제작 단계는 본문 스크롤 안", v21["topblockInBody"] and v21["noTagsInFixed"], v21)
        check("E3 '저장됨'은 더 이상 칩 줄에 없음", v21["inTagsSaved"] is False, v21)
        fb = page.evaluate("""() => {
            const el = document.getElementById('fOrig');
            el.focus(); el.dispatchEvent(new Event('focusin', {bubbles:true}));
            return document.body.classList.contains('kb-open');
        }""")
        check("E4 v21 기능 유지: 입력칸 포커스 시 컴팩트 모드(kb-open)", fb is True, fb)
        ctx.close()

        # ── F. 캐시·버전 ──
        idx = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        appjs = open(os.path.join(HERE, "app.js"), encoding="utf-8").read()
        css = open(os.path.join(HERE, "styles.css"), encoding="utf-8").read()
        if not LIVE:
            check("F1 캐시 버전 content-inbox-v22", 'content-inbox-v22' in sw, "")
        check("F2 styles.css?v=22 / app.js?v=22 / sw.js?v=22",
              "styles.css?v=22" in idx and "app.js?v=22" in idx and "sw.js?v=22" in appjs, "")
        check("F3 앱 버전 문자열 v22", 'version: "content-inbox-v22"' in appjs, "")
        check("F4 옛 칩 줄 배치 규칙이 남아 있지 않음",
              ".dt-tags .chip#dtSaved" not in css and "#dtSaved[hidden]" not in css, "")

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
