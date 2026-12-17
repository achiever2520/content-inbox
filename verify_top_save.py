"""콘텐츠 인박스 v4 검증 — 헤더 우측 상단 ✓ 저장 · 모바일 상단 카드 · iOS visualViewport · 데이터 보존.

- 390×844 / 390×480(키보드 가시영역) / visualViewport 480·offsetTop 시뮬레이션에서
  바로 쓰기·상세·업로드 모달의 헤더·입력칸·분류 칩·저장 버튼이 모두 보이고 가려지지 않는지
- 바로 쓰기 / 상세 / 업로드 모달 헤더 우측 상단 ✓ 저장 버튼(aria-label="저장")을 누르면
  스크롤 없이 즉시 저장·닫힘 (하단 버튼도 그대로)
- 기존 로컬 데이터(content_inbox_v1) 100% 보존

실행:  python3 projects/content-inbox/verify_top_save.py
"""
import os

from playwright.sync_api import sync_playwright

import verify as H

PORT = H.PORT
BASE = H.BASE
OUT = "/workspace/downloads/content-inbox-fab"
SHOTS = OUT
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def item(i, text, upd=None, stype="정보 전달형"):
    upd = upd or (1700000000000 + i)
    return {
        "id": "local%d" % i, "text": text, "url": "", "type": stype, "due": "1주일 내",
        "channel": "스레드", "star": False,
        "stage": {"brain": "", "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
        "kw": [], "kwAuto": [], "kwManual": [], "bench": [],
        "createdAt": upd, "upd": upd, "pending": 1,
    }


LOCAL = [
    item(1, "로컬에서 적어 둔 첫 아이디어 — 릴스 훅 3개 비교"),
    item(2, "로컬 두 번째 아이디어 — 전자책 후기 리워드 공지"),
    item(3, "로컬 세 번째 — 인스타 스토리 3장 구성"),
]


def seed(page, items, upd=1700000000000):
    page.evaluate(
        """([items, upd]) => localStorage.setItem('content_inbox_v1', JSON.stringify({
            v: 2, updatedAt: upd, deleted: {}, ig: {handle:'', posts:[], at:0}, goals: {}, items: items
        }))""",
        [items, upd],
    )


def texts(page):
    return page.evaluate("() => CI.state().items.map(i => i.text).sort()")


def raw_items(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items")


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


def box_eval(page, js):
    return page.evaluate(js)


def geom_modal(page, modal_id, ids, top_off=0, vh=None):
    """모달·시트·지정 요소가 보이는 영역(top_off ~ top_off+vh) 안에 있고 가려지지 않는지 잰다."""
    return page.evaluate(
        """([modalId, ids, topOff, vhArg]) => {
            const modal = document.getElementById(modalId);
            const sheet = modal.querySelector('.sheet');
            const mr = modal.getBoundingClientRect(), sr = sheet.getBoundingClientRect();
            const vh = vhArg || window.innerHeight, vw = window.innerWidth;
            const items = {};
            for (const id of ids) {
              const el = document.getElementById(id);
              if (!el) { items[id] = {missing: true}; continue; }
              const r = el.getBoundingClientRect();
              const cx = Math.min(Math.max(r.left + r.width / 2, 1), vw - 1);
              const cy = Math.min(Math.max(r.top + r.height / 2, 1), vh - 1);
              const hit = document.elementFromPoint(cx, cy);
              items[id] = {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
                w: Math.round(r.width), h: Math.round(r.height),
                inView: r.top >= topOff - 0.5 && r.bottom <= topOff + vh + 0.5 && r.left >= -0.5 && r.right <= vw + 0.5,
                hitSelf: !!hit && (hit === el || el.contains(hit))};
            }
            return {modal: {top: Math.round(mr.top), bottom: Math.round(mr.bottom), h: Math.round(mr.height)},
                    sheet: {top: Math.round(sr.top), bottom: Math.round(sr.bottom), left: Math.round(sr.left), right: Math.round(sr.right),
                            w: Math.round(sr.width), h: Math.round(sr.height)},
                    items: items, vh: vh, topOff: topOff,
                    scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
        }""",
        [modal_id, ids, top_off, vh],
    )


def btn_geom(page, modal_id, btn_id):
    return page.evaluate(
        """([modalId, btnId]) => {
            const el = document.getElementById(btnId);
            if (!el) return {missing: true};
            const sh = document.querySelector('#' + modalId + ' .sheet').getBoundingClientRect();
            const r = el.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return {tag: el.tagName, label: el.getAttribute('aria-label'), w: Math.round(r.width), h: Math.round(r.height),
                    top: Math.round(r.top), right: Math.round(r.right),
                    hitSelf: !!hit && (hit === el || el.contains(hit)),
                    inHeaderRight: r.top >= sh.top - 1 && r.bottom <= sh.top + 130 && r.left > sh.left + sh.width / 2,
                    inView: r.top >= 0 && r.bottom <= window.innerHeight && r.left >= 0 && r.right <= window.innerWidth};
        }""",
        [modal_id, btn_id],
    )


def open_page(browser, width, height, vv_mock=False, logged_out=True):
    ctx, page = H.open_ctx(browser, logged_out=logged_out, width=width, height=height, mobile=width <= 700)
    if vv_mock:
        ctx.add_init_script(VV_SCRIPT)
    page.goto(BASE, wait_until="domcontentloaded")
    page.wait_for_selector("#grid")
    page.wait_for_function("window.CI !== undefined", timeout=15000)
    page.wait_for_timeout(400)
    seed(page, LOCAL)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".card", timeout=8000)
    page.wait_for_timeout(400)
    return ctx, page


def run():
    httpd = H.serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ═════════ 1. 모바일 390×844 — 헤더 우측 상단 ✓ 저장 ═════════
        ctx, page = open_page(browser, 390, 844)
        check("모바일: 기존 아이디어 3개 그대로", page.locator(".card").count() == 3, page.locator(".card").count())
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=5000)
        page.wait_for_timeout(300)
        qb = btn_geom(page, "quickModal", "quickSaveTop")
        check("모바일: 바로 쓰기 우측 상단 ✓ 저장 버튼(aria-label=저장·36px+·헤더 오른쪽·가려지지 않음)",
              not qb.get("missing") and qb.get("tag") == "BUTTON" and qb.get("label") == "저장"
              and qb["w"] >= 36 and qb["h"] >= 36 and qb["hitSelf"] and qb["inHeaderRight"] and qb["inView"], qb)
        page.screenshot(path=os.path.join(SHOTS, "top_save_quick_mobile.png"))
        page.fill("#quickInput", "상단 ✓ 버튼으로 바로 담는 콘텐츠 아이디어")
        page.wait_for_timeout(150)
        page.click("#quickSaveTop")
        page.wait_for_timeout(400)
        check("모바일: 바로 쓰기 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')"), True)
        check("모바일: 아이디어 4개 · 기존 3개 보존", len(texts(page)) == 4
              and "로컬에서 적어 둔 첫 아이디어 — 릴스 훅 3개 비교" in texts(page), texts(page))
        check("모바일: content_inbox_v1에 4개 저장",
              len(raw_items(page)) == 4, len(raw_items(page)))

        # 상세(수정) 모달 — 헤더 우측 상단 ✓ 로 즉시 저장(디바운스 대기 없이) · 닫힘
        page.locator(".card", has_text="로컬에서 적어 둔 첫 아이디어").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        page.wait_for_timeout(350)
        db = btn_geom(page, "detailModal", "dtSaveTop")
        check("모바일: 상세 모달 우측 상단 ✓ 저장 버튼(aria-label=저장·36px+·헤더 오른쪽·가려지지 않음)",
              not db.get("missing") and db.get("tag") == "BUTTON" and db.get("label") == "저장"
              and db["w"] >= 36 and db["h"] >= 36 and db["hitSelf"] and db["inHeaderRight"] and db["inView"], db)
        page.screenshot(path=os.path.join(SHOTS, "top_save_detail_mobile.png"))
        NEW_ORIG = "상세 모달에서 고친 원문 — 상단 ✓로 바로 저장"
        page.fill("#fOrig", NEW_ORIG)
        page.click("#dtSaveTop")   # 320ms 자동 저장 타이머를 기다리지 않고 바로
        page.wait_for_timeout(200)
        check("모바일: 상세 모달 상단 ✓ → 즉시 저장·닫힘",
              page.evaluate("() => !document.getElementById('detailModal').classList.contains('open')"), True)
        saved = next((i for i in raw_items(page) if i["id"] == "local1"), {})
        check("모바일: 상단 ✓로 고친 원문이 content_inbox_v1에 즉시 저장",
              saved.get("text") == NEW_ORIG, saved.get("text"))
        check("모바일: 저장 후 토스트 '저장했어요'", "저장했어요" in page.inner_text("#toast"), page.inner_text("#toast"))
        check("모바일: 나머지 아이디어·개수 그대로",
              len(raw_items(page)) == 4 and any(i["id"] == "local2" and i["text"].startswith("로컬 두 번째") for i in raw_items(page)),
              [i["id"] for i in raw_items(page)])
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=8000)
        page.wait_for_timeout(400)
        check("모바일: 새로고침 뒤에도 고친 내용 유지",
              any(i["text"] == NEW_ORIG for i in raw_items(page)) and len(raw_items(page)) == 4,
              [i["text"][:20] for i in raw_items(page)])
        errs = H.real_errors(page)
        check("모바일: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ═════════ 2. 390×480 — 키보드가 아래를 덮은 가시영역 ═════════
        ctx, page = open_page(browser, 390, 480)
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=5000)
        page.wait_for_timeout(350)
        page.fill("#quickInput", "키보드가 올라와도 다 보이지")
        page.wait_for_timeout(200)
        g = geom_modal(page, "quickModal", ["quickTitle", "quickInput", "quickTypeChips", "quickDueChips", "quickChannelChips",
                                             "quickAdd", "quickSaveTop", "quickClose"])
        check("키보드 390×480: 바로 쓰기 시트가 보이는 영역 안 상단 카드",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 30 and g["sheet"]["bottom"] <= 480, g["sheet"])
        check("키보드 390×480: 헤더·입력칸·분류 칩·인박스 넣기·상단 ✓ 모두 가시영역 안",
              all(v.get("inView") for v in g["items"].values()),
              {k: v for k, v in g["items"].items() if not v.get("inView")})
        check("키보드 390×480: 모든 요소가 가려지지 않음(elementFromPoint)",
              all(v.get("hitSelf") for v in g["items"].values()),
              {k: v for k, v in g["items"].items() if not v.get("hitSelf")})
        ta_h = page.evaluate("() => document.getElementById('quickInput').offsetHeight")
        check("키보드 390×480: 입력칸 높이 110~120px", 110 <= ta_h <= 120, ta_h)
        check("키보드 390×480: 가로 넘침 없음", g["scrollW"] <= g["innerW"] + 1, "%s/%s" % (g["scrollW"], g["innerW"]))
        page.screenshot(path=os.path.join(SHOTS, "top_save_quick_keyboard_390x480.png"))
        page.click("#quickSaveTop")
        page.wait_for_timeout(400)
        check("키보드 390×480: 상단 ✓로 저장·닫힘",
              page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')")
              and len(texts(page)) == 4, len(texts(page)))

        # 상세 모달: 390×480에서 헤더 상단 ✓와 하단 저장 버튼이 모두 보임
        page.locator(".card", has_text="로컬 두 번째 아이디어").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        page.wait_for_timeout(400)
        gd = geom_modal(page, "detailModal", ["dtTitle", "dtSaveTop", "dtClose", "fOrig", "dtNext"])
        check("키보드 390×480: 상세 모달이 보이는 영역(0~480) 안",
              gd["sheet"]["top"] >= 0 and gd["sheet"]["bottom"] <= 480, gd["sheet"])
        check("키보드 390×480: 상세 헤더·상단 ✓·하단 다음 버튼 모두 보이고 가림 없음",
              all(gd["items"][k].get("inView") and gd["items"][k].get("hitSelf") for k in ("dtTitle", "dtSaveTop", "dtClose", "dtNext")),
              gd["items"])
        page.screenshot(path=os.path.join(SHOTS, "top_save_detail_keyboard_390x480.png"))
        NEW2 = "390×480 상세 모달에서 상단 ✓로 저장"
        page.fill("#fOrig", NEW2)
        page.click("#dtSaveTop")
        page.wait_for_timeout(250)
        saved2 = next((i for i in raw_items(page) if i["id"] == "local2"), {})
        check("키보드 390×480: 상세 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('detailModal').classList.contains('open')")
              and saved2.get("text") == NEW2, saved2.get("text"))
        errs = H.real_errors(page)
        check("키보드 390×480: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ═════════ 3. visualViewport 시뮬레이션 — 390×844 레이아웃, 보이는 영역만 480 + offsetTop ═════════
        ctx, page = open_page(browser, 390, 844, vv_mock=True)
        check("visualViewport 시뮬레이터 준비", page.evaluate("() => window.visualViewport === window.__fakeVV"),
              page.evaluate("() => window.__vvErr || 'mismatch'"))
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=5000)
        page.wait_for_timeout(300)
        page.evaluate("() => window.__setVV(480, 0)")
        page.wait_for_timeout(350)
        g = geom_modal(page, "quickModal", ["quickTitle", "quickInput", "quickTypeChips", "quickDueChips", "quickChannelChips",
                                             "quickAdd", "quickSaveTop", "quickClose"], 0, 480)
        check("visualViewport 480: 바로 쓰기 시트가 보이는 영역(0~480) 안 상단 카드",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 30 and g["sheet"]["bottom"] <= 480, g["sheet"])
        check("visualViewport 480: 모든 요소가 보이고 가려지지 않음",
              all(v.get("inView") and v.get("hitSelf") for v in g["items"].values()),
              {k: v for k, v in g["items"].items() if not (v.get("inView") and v.get("hitSelf"))})
        vv_h = page.evaluate("() => getComputedStyle(document.getElementById('quickModal')).getPropertyValue('--vv-h').trim()")
        check("visualViewport 480: --vv-h가 visualViewport.height(480px)로 반영", vv_h == "480px", vv_h)
        page.screenshot(path=os.path.join(SHOTS, "top_save_vv_quick_mock.png"))
        page.evaluate("() => window.__setVV(480, 24)")
        page.wait_for_timeout(350)
        g2 = geom_modal(page, "quickModal", ["quickTitle", "quickInput", "quickAdd", "quickSaveTop"], 24, 480)
        check("visualViewport offsetTop 24: 모달이 보이는 영역(24~504) 안으로 따라 이동",
              g2["modal"]["top"] >= 24 and g2["sheet"]["top"] >= 24 and g2["sheet"]["bottom"] <= 504
              and all(v.get("inView") for v in g2["items"].values()), g2["sheet"])
        page.evaluate("() => window.__setVV(844, 0)")
        page.wait_for_timeout(350)
        page.click("#quickClose")
        page.wait_for_timeout(350)

        # visualViewport 480에서 상세 모달 — 헤더·상단 ✓·하단 버튼이 모두 키보드 위
        page.evaluate("() => window.__setVV(480, 0)")
        page.wait_for_timeout(250)
        page.locator(".card", has_text="로컬 세 번째").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        page.wait_for_timeout(400)
        gd = geom_modal(page, "detailModal", ["dtTitle", "dtSaveTop", "dtClose", "fOrig", "dtNext"], 0, 480)
        check("visualViewport 480: 상세 모달이 보이는 영역(0~480)만 차지",
              gd["sheet"]["top"] >= 0 and gd["sheet"]["bottom"] <= 480, gd["sheet"])
        check("visualViewport 480: 상세 헤더·상단 ✓·하단 다음 버튼 모두 보이고 가림 없음",
              all(gd["items"][k].get("inView") and gd["items"][k].get("hitSelf") for k in ("dtTitle", "dtSaveTop", "dtClose", "dtNext")),
              gd["items"])
        page.screenshot(path=os.path.join(SHOTS, "top_save_vv_detail_mock.png"))
        NEW3 = "visualViewport 상태에서 상세 상단 ✓로 저장"
        page.fill("#fOrig", NEW3)
        page.click("#dtSaveTop")
        page.wait_for_timeout(250)
        saved3 = next((i for i in raw_items(page) if i["id"] == "local3"), {})
        check("visualViewport 480: 상세 상단 ✓ → 즉시 저장·닫힘",
              page.evaluate("() => !document.getElementById('detailModal').classList.contains('open')")
              and saved3.get("text") == NEW3, saved3.get("text"))

        # 업로드 기록 모달 — 헤더 우측 상단 ✓
        page.locator(".card", has_text="로컬에서 적어 둔").first.locator("[data-done]").click()
        page.wait_for_timeout(300)
        page.locator(".card", has_text="로컬에서 적어 둔").first.locator("[data-rec]").click()
        page.wait_for_selector("#uploadModal.open", timeout=5000)
        page.wait_for_timeout(350)
        gu = geom_modal(page, "uploadModal", ["upTitle", "upSaveTop", "upClose", "upSave"], 0, 480)
        check("visualViewport 480: 업로드 모달 우측 상단 ✓ 버튼 보임·가림 없음",
              gu["sheet"]["bottom"] <= 480 and all(gu["items"][k].get("inView") and gu["items"][k].get("hitSelf") for k in ("upTitle", "upSaveTop", "upClose")),
              gu["items"])
        page.click("#upSaveTop")
        page.wait_for_timeout(300)
        check("visualViewport 480: 업로드 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('uploadModal').classList.contains('open')"), True)
        check("visualViewport: 기존 데이터 3개 모두 보존(내용 유지)",
              len(raw_items(page)) == 3
              and any(i["id"] == "local1" and i["text"].startswith("로컬에서 적어 둔") for i in raw_items(page)),
              [i["id"] for i in raw_items(page)])
        errs = H.real_errors(page)
        check("visualViewport: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ═════════ 4. 데스크톱 1280×800 ═════════
        ctx, page = open_page(browser, 1280, 800)
        page.click("#fabWrite")
        page.wait_for_selector("#quickModal.open", timeout=5000)
        page.wait_for_timeout(300)
        qb = btn_geom(page, "quickModal", "quickSaveTop")
        check("데스크톱: 바로 쓰기 우측 상단 ✓ 저장 버튼",
              not qb.get("missing") and qb.get("label") == "저장" and qb["w"] >= 36 and qb["h"] >= 36
              and qb["hitSelf"] and qb["inHeaderRight"] and qb["inView"], qb)
        page.fill("#quickInput", "데스크톱에서 상단 ✓로 담는 아이디어")
        page.click("#quickSaveTop")
        page.wait_for_timeout(350)
        check("데스크톱: 바로 쓰기 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')")
              and len(texts(page)) == 4, len(texts(page)))
        page.locator(".card", has_text="데스크톱에서 상단").first.click()
        page.wait_for_selector("#detailModal.open", timeout=5000)
        page.wait_for_timeout(350)
        db = btn_geom(page, "detailModal", "dtSaveTop")
        check("데스크톱: 상세 모달 우측 상단 ✓ 저장 버튼",
              not db.get("missing") and db.get("label") == "저장" and db["w"] >= 36 and db["h"] >= 36
              and db["hitSelf"] and db["inHeaderRight"] and db["inView"], db)
        NEWD = "데스크톱 상세에서 상단 ✓로 저장"
        page.fill("#fOrig", NEWD)
        page.click("#dtSaveTop")
        page.wait_for_timeout(300)
        check("데스크톱: 상세 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('detailModal').classList.contains('open')")
              and any(i["text"] == NEWD for i in raw_items(page)), "not saved")
        errs = H.real_errors(page)
        check("데스크톱: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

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
