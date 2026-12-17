"""배포된 라이브 콘텐츠 인박스 v4 검증 — 헤더 우측 상단 ✓ 저장 · 모바일 상단 카드 · iOS visualViewport.

https://achiever2520.github.io/content-inbox/ 를 390×844 · 390×480 · visualViewport 480에서 열어 확인하고
스크린샷을 downloads/content-inbox-fab/에 저장한다.

실행:  python3 projects/content-inbox/verify_live_v4.py
"""
import os
import urllib.request

from playwright.sync_api import sync_playwright

URL = "https://achiever2520.github.io/content-inbox/"
SW = URL + "sw.js"
SHOTS = "/workspace/downloads/content-inbox-fab"
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def item(i, text, upd=None, stype="정보 전달형"):
    upd = upd or (1700000000000 + i)
    return {
        "id": "live%d" % i, "text": text, "url": "", "type": stype, "due": "1주일 내",
        "channel": "스레드", "star": False,
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": upd, "upd": upd, "pending": 1,
    }


LOCAL = [
    item(1, "라이브 첫 번째 아이디어 — 릴스 훅 3개 비교"),
    item(2, "라이브 두 번째 아이디어 — 전자책 후기 리워드 공지"),
    item(3, "라이브 세 번째 — 인스타 스토리 3장 구성"),
]

VV_SCRIPT = """
(() => {
  try {
    const fake = new EventTarget();
    fake.height = window.innerHeight; fake.width = window.innerWidth;
    fake.offsetTop = 0; fake.offsetLeft = 0; fake.scale = 1;
    Object.defineProperty(window, 'visualViewport', { configurable: true, get() { return fake; } });
    window.__fakeVV = fake;
    window.__setVV = (h, top) => { fake.height = h; fake.offsetTop = top; fake.dispatchEvent(new Event('resize')); };
  } catch (e) { window.__vvErr = String(e); }
})();
"""


def clean_errs(errs):
    out = []
    for e in errs:
        if "favicon" in e or "ERR_" in e or "Failed to load resource" in e:
            continue
        out.append(e)
    return out


def seed_and_load(page, url):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#grid", timeout=30000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(600)
    page.evaluate(
        """items => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 2, updatedAt: 1700000000000, deleted: {}, ig: {handle:'', posts:[], at:0}, goals: {}, items: items
        }))""",
        LOCAL,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=15000)
    page.wait_for_function("window.CI !== undefined", timeout=20000)
    page.wait_for_timeout(500)


def texts(page):
    return page.evaluate("() => CI.state().items.map(i => i.text).sort()")


def geom(page, modal_id, ids, top_off=0, vh=None):
    return page.evaluate(
        """([modalId, ids, topOff, vhArg]) => {
            const modal = document.getElementById(modalId);
            const sheet = modal.querySelector('.sheet');
            const sr = sheet.getBoundingClientRect();
            const vh = vhArg || window.innerHeight, vw = window.innerWidth, items = {};
            for (const id of ids) {
              const el = document.getElementById(id), r = el.getBoundingClientRect();
              const cx = Math.min(Math.max(r.left + r.width/2, 1), vw - 1);
              const cy = Math.min(Math.max(r.top + r.height/2, 1), vh - 1);
              const hit = document.elementFromPoint(cx, cy);
              items[id] = {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
                inView: r.top >= topOff - 0.5 && r.bottom <= topOff + vh + 0.5 && r.left >= -0.5 && r.right <= vw + 0.5,
                hitSelf: !!hit && (hit === el || el.contains(hit))};
            }
            return {sheet: {top: Math.round(sr.top), bottom: Math.round(sr.bottom), left: Math.round(sr.left), right: Math.round(sr.right)},
                    items: items, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
        }""",
        [modal_id, ids, top_off, vh],
    )


IDS_QUICK = ["quickTitle", "quickInput", "quickTypeChips", "quickDueChips", "quickChannelChips", "quickAdd", "quickSaveTop", "quickClose"]
IDS_DETAIL = ["dtTitle", "dtSaveTop", "dtClose", "fOrig", "dtNext"]


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "ignore")
        status = r.status
    check("라이브 HTTP 200 · quickSaveTop·dtSaveTop 포함",
          status == 200 and "quickSaveTop" in html and "dtSaveTop" in html, status)
    with urllib.request.urlopen(SW + "?t=" + str(os.getpid()), timeout=30) as r:
        sw = r.read().decode("utf-8", "ignore")
    check("라이브 sw.js 캐시 content-inbox-v6", "content-inbox-v6" in sw, sw.split("\n")[-1])

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        seed_and_load(page, URL + "?v=" + str(os.getpid()))
        check("라이브 390×844: 기존 아이디어 3개 그대로", page.locator(".card").count() == 3, page.locator(".card").count())
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=8000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "live_top_save_quick_390x844.png"))
        page.fill("#quickInput", "라이브 상단 ✓로 담는 콘텐츠 아이디어")
        page.click("#quickSaveTop")
        page.wait_for_timeout(400)
        check("라이브 390×844: 바로 쓰기 상단 ✓ → 저장·닫힘 · 4개",
              page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')")
              and len(texts(page)) == 4, len(texts(page)))
        page.locator(".card", has_text="라이브 첫 번째 아이디어").first.click()
        page.wait_for_selector("#detailModal.open", timeout=8000)
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(SHOTS, "live_top_save_detail_390x844.png"))
        LIVE_EDIT = "라이브 상세에서 상단 ✓로 저장"
        page.fill("#fOrig", LIVE_EDIT)
        page.click("#dtSaveTop")
        page.wait_for_timeout(250)
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items.find(i => i.id === 'live1')")
        check("라이브 390×844: 상세 상단 ✓ → 즉시 저장·닫힘",
              page.evaluate("() => !document.getElementById('detailModal').classList.contains('open')")
              and (saved or {}).get("text") == LIVE_EDIT, (saved or {}).get("text"))
        errs = clean_errs(errs)
        check("라이브 390×844: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ── 390×480 (키보드 가시영역) ──
        ctx = browser.new_context(viewport={"width": 390, "height": 480}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        seed_and_load(page, URL + "?k=" + str(os.getpid()))
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=8000)
        page.wait_for_timeout(400)
        page.fill("#quickInput", "라이브 키보드 390×480에서도 다 보임")
        page.wait_for_timeout(250)
        g = geom(page, "quickModal", IDS_QUICK)
        check("라이브 390×480: 바로 쓰기 상단 카드 · 모든 요소 가시영역 안",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 30 and g["sheet"]["bottom"] <= 480
              and all(v["inView"] and v["hitSelf"] for v in g["items"].values()),
              {"sheet": g["sheet"], "bad": {k: v for k, v in g["items"].items() if not (v["inView"] and v["hitSelf"])}})
        page.screenshot(path=os.path.join(SHOTS, "live_quick_keyboard_390x480.png"))
        page.click("#quickClose")
        page.wait_for_timeout(350)
        page.locator(".card", has_text="라이브 두 번째 아이디어").first.click()
        page.wait_for_selector("#detailModal.open", timeout=8000)
        page.wait_for_timeout(400)
        gd = geom(page, "detailModal", IDS_DETAIL)
        check("라이브 390×480: 상세 모달이 보이는 영역(0~480) 안 · 헤더/상단 ✓/하단 다음 버튼 가림 없음",
              gd["sheet"]["top"] >= 0 and gd["sheet"]["bottom"] <= 480
              and all(gd["items"][k]["inView"] and gd["items"][k]["hitSelf"] for k in ("dtTitle", "dtSaveTop", "dtClose", "dtNext")),
              {"sheet": gd["sheet"], "bad": {k: v for k, v in gd["items"].items() if not (v["inView"] and v["hitSelf"])}})
        page.screenshot(path=os.path.join(SHOTS, "live_detail_keyboard_390x480.png"))
        errs = clean_errs(errs)
        check("라이브 390×480: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ── visualViewport 480 mock on 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(VV_SCRIPT)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        seed_and_load(page, URL + "?vv=" + str(os.getpid()))
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=8000)
        page.wait_for_timeout(400)
        page.evaluate("() => window.__setVV(480, 0)")
        page.wait_for_timeout(400)
        g = geom(page, "quickModal", IDS_QUICK, 0, 480)
        check("라이브 visualViewport 480: 바로 쓰기 시트가 보이는 영역(0~480) 안 · 가림 없음",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 30 and g["sheet"]["bottom"] <= 480
              and all(v["inView"] and v["hitSelf"] for v in g["items"].values()),
              {"sheet": g["sheet"], "bad": {k: v for k, v in g["items"].items() if not (v["inView"] and v["hitSelf"])}})
        page.screenshot(path=os.path.join(SHOTS, "live_vv_quick_mock.png"))
        page.click("#quickClose")
        page.wait_for_timeout(300)
        page.evaluate("() => window.__setVV(480, 0)")
        page.wait_for_timeout(250)
        page.locator(".card", has_text="라이브 세 번째").first.click()
        page.wait_for_selector("#detailModal.open", timeout=8000)
        page.wait_for_timeout(400)
        gd = geom(page, "detailModal", IDS_DETAIL, 0, 480)
        check("라이브 visualViewport 480: 상세 모달이 보이는 영역(0~480) 안 · 가림 없음",
              gd["sheet"]["top"] >= 0 and gd["sheet"]["bottom"] <= 480
              and all(gd["items"][k]["inView"] and gd["items"][k]["hitSelf"] for k in ("dtTitle", "dtSaveTop", "dtClose", "dtNext")),
              {"sheet": gd["sheet"], "bad": {k: v for k, v in gd["items"].items() if not (v["inView"] and v["hitSelf"])}})
        errs = clean_errs(errs)
        check("라이브 visualViewport: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        browser.close()

    ok = sum(1 for r in results if r[1])
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    for name, good, detail in results:
        if not good:
            print("  FAILED:", name, "|", detail)
    print("스크린샷:", SHOTS)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
