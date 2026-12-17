"""콘텐츠 인박스 v3 검증 — 우측 하단 글쓰기(FAB) · 퀵 글쓰기 모달 · 로컬 데이터 보존.

- FAB가 모바일 390×844 / 데스크톱 1280×800, 인박스·대시보드 어느 화면에서나 56px 원형으로 떠 있고
  다른 요소에 가려지지 않는지 (elementFromPoint)
- 누르면 어느 스크롤 위치에서든 퀵 모달이 열리고 입력창에 바로 커서가 가는지, Enter로 저장되는지
- 기존 상단 입력창이 그대로 동작하는지
- 미리 심어 둔 비로그인 아이디어(content_inbox_v1)가 새 코드 로드·리로드·글쓰기·탭 전환·
  서비스워커 업데이트 후에도 100% 그대로인지
- 보조 안전 사본(content_inbox_v1_backup)이 생기고, 주 키가 깨졌을 때만 사본에서 되살아나는지
- mergeSnapshots가 로컬 비로그인 + 원격 아이디어를 모두 보존하는지 (단위)
- mock Supabase로: 비로그인 로컬 아이디어가 로그인 순간 계정으로 병합·업로드되는지 (통합)
- JSON 백업이 1탭으로 내려받아지는지, 백업 안내 바가 조건에 맞게 뜨고 닫히는지

실행:  python3 projects/content-inbox/verify_fab_backup.py
"""
import json
import os
import urllib.request

from playwright.sync_api import sync_playwright

import verify as H          # 로컬 서버 + mock Supabase 하네스 재사용

PORT = H.PORT
BASE = H.BASE
OUT = "/workspace/downloads"
SHOTS = os.path.join(OUT, "content-inbox-fab")
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

results = []


def set_table_ok():
    """content_inbox_states 테이블이 있는 상태로 (v10: 계정 메타데이터 저장 제거 → 테이블만 사용)"""
    req = urllib.request.Request("http://127.0.0.1:%d/__mock/mode" % PORT,
                                 data=json.dumps({"mode": "ok"}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req).read()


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


def local_ids(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).items.map(i => i.id).sort()")


def state_texts(page):
    return page.evaluate("() => CI.state().items.map(i => i.text).sort()")


def fab_geom(page):
    return page.evaluate("""() => {
        const el = document.getElementById('fabWrite');
        if (!el) return null;
        const b = el.getBoundingClientRect();
        const cs = getComputedStyle(el);
        const hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        return {
            w: Math.round(b.width), h: Math.round(b.height),
            right: Math.round(window.innerWidth - b.right),
            bottom: Math.round(window.innerHeight - b.bottom),
            pos: cs.position, vis: cs.visibility, op: cs.opacity, disp: cs.display,
            hitSelf: !!hit && (hit === el || el.contains(hit)),
            hitTag: hit ? (hit.id || hit.className || hit.tagName) : null,
            scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth
        };
    }""")


def fab_ok(g, tag):
    if not g:
        check(tag + ": FAB 존재", False, "없음")
        return False
    ok = (g["w"] == 56 and g["h"] == 56 and g["pos"] == "fixed" and g["vis"] == "visible"
          and g["op"] in ("1", "") and g["hitSelf"] and 8 <= g["right"] <= 32 and 8 <= g["bottom"] <= 32)
    check(tag + ": FAB 56px 원형 · 우측 하단 고정 · 가려지지 않음", ok, g)
    return ok


def open_modal(page):
    page.click("#fabWrite")
    page.wait_for_selector("#quickModal.open", timeout=5000)
    page.wait_for_timeout(180)


def run():
    httpd = H.serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ═════════ 1. 모바일 390×844 ═════════
        ctx, page = H.open_ctx(browser, logged_out=True, width=390, height=844, mobile=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_function("window.CI !== undefined")
        page.wait_for_timeout(500)

        g = fab_geom(page)
        fab_ok(g, "모바일")
        check("모바일: FAB가 화면 가로를 밀지 않음", g and g["scrollW"] <= g["innerW"] + 1,
              g and "%s/%s" % (g["scrollW"], g["innerW"]))
        page.screenshot(path=os.path.join(SHOTS, "fab_mobile_390.png"))

        # 스크롤을 아래로 내려도 그 자리에
        seed(page, LOCAL)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=8000)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(400)
        g2 = fab_geom(page)
        check("모바일: 맨 아래로 스크롤해도 FAB 그 자리(가려지지 않음)", g2 and g2["hitSelf"], g2)

        # FAB → 퀵 모달 · 자동 포커스
        open_modal(page)
        check("모바일: FAB 누르면 퀵 모달이 열림", page.is_visible("#quickModal .sheet"), True)
        check("모바일: 입력창 자동 포커스", page.evaluate("() => document.activeElement && document.activeElement.id") == "quickInput",
              page.evaluate("() => document.activeElement && document.activeElement.id"))
        check("모바일: 모달 열리면 뒤 페이지 스크롤 잠김",
              page.evaluate("() => document.body.style.overflow === 'hidden' || document.documentElement.style.overflow === 'hidden'"),
              page.evaluate("() => document.body.style.overflow + '/' + document.documentElement.style.overflow"))
        page.screenshot(path=os.path.join(SHOTS, "fab_mobile_modal.png"))

        # 자동 분류 미리보기 + Enter 저장
        page.fill("#quickInput", "릴스 초반 3초에 손실 경고 넣는 구조 — 스토리형으로 써보기")
        page.wait_for_timeout(150)
        pv = page.evaluate("() => ({t: document.getElementById('quickType').value, d: document.getElementById('quickDue').value, c: document.getElementById('quickChannel').value})")
        check("모바일: 퀵 모달에서도 자동 분류 미리보기", pv["t"] in ("스토리찐팬형", "정보신뢰형", "판매 전환형"), pv)
        page.press("#quickInput", "Enter")
        page.wait_for_timeout(400)
        check("모바일: Enter로 저장되어 모달 닫힘", page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')"), True)
        texts = state_texts(page)
        check("모바일: 퀵 모달에서 쓴 아이디어가 저장됨",
              any("손실 경고" in t for t in texts) and len(texts) == 4, texts)
        saved = page.evaluate("() => { var i = CI.state().items.find(x => x.text.indexOf('손실 경고') !== -1); return {type: i.type, due: i.due, channel: i.channel, stage: !!i.stage, kw: i.kw.length}; }")
        check("모바일: 저장 형식이 상단 입력창과 동일(유형·기한·채널·단계·키워드)", all([saved["type"], saved["due"], saved["channel"], saved["stage"]]), saved)

        # 기존 데이터가 100% 그대로
        ids_before = local_ids(page)
        check("모바일: 기존 아이디어 3개 + 새 1개 = 4개",
              ids_before[:3] == ["local1", "local2", "local3"] and len(ids_before) == 4 and len(texts) == 4, ids_before)

        # 기존 상단 입력창 유지
        page.fill("#composerInput", "상단 입력창도 그대로 동작")
        page.press("#composerInput", "Enter")
        page.wait_for_timeout(300)
        check("모바일: 기존 상단 입력창 그대로 동작", len(state_texts(page)) == 5, len(state_texts(page)))

        # Shift+Enter는 저장하지 않고 줄바꿈
        open_modal(page)
        page.fill("#quickInput", "첫 줄")
        page.press("#quickInput", "Shift+Enter")
        page.wait_for_timeout(120)
        check("모바일: Shift+Enter는 저장하지 않음",
              page.evaluate("() => document.getElementById('quickModal').classList.contains('open')") and len(state_texts(page)) == 5,
              len(state_texts(page)))
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        check("모바일: Esc로 모달 닫힘", page.evaluate("() => !document.getElementById('quickModal').classList.contains('open')"), True)

        # 대시보드 탭에서도 열린다
        page.click('#mainTabs button[data-view="dash"]')
        page.wait_for_timeout(300)
        g3 = fab_geom(page)
        check("모바일: 대시보드 탭에서도 FAB 가려지지 않음", g3 and g3["hitSelf"], g3)
        open_modal(page)
        check("모바일: 대시보드 탭에서도 퀵 모달이 열리고 포커스",
              page.evaluate("() => document.activeElement.id") == "quickInput", True)
        page.screenshot(path=os.path.join(SHOTS, "fab_mobile_dash_modal.png"))
        page.fill("#quickInput", "대시보드에서 바로 쓴 아이디어")
        page.click("#quickAdd")
        page.wait_for_timeout(400)
        check("모바일: 대시보드에서도 저장됨(인박스 N개 증가)", len(state_texts(page)) == 6, len(state_texts(page)))
        page.click('#mainTabs button[data-view="inbox"]')
        page.wait_for_timeout(300)

        # ═════════ 2. 데이터 보존 — 리로드 · SW 업데이트 ═════════
        ids1 = sorted(page.evaluate("() => CI.state().items.map(i => i.id)"))
        raw1 = page.evaluate("() => localStorage.getItem('content_inbox_v1')")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(600)
        check("리로드: 아이디어 개수 그대로", sorted(page.evaluate("() => CI.state().items.map(i => i.id)")) == ids1, ids1)
        check("리로드: localStorage 원문 바이트 그대로", page.evaluate("() => localStorage.getItem('content_inbox_v1')") == raw1, "변경됨")

        sw = page.evaluate("""async () => {
            const r = await navigator.serviceWorker.getRegistration();
            const keys = await caches.keys();
            return { has: !!r, keys: keys };
        }""")
        check("서비스워커 등록됨", sw["has"], sw)
        check("SW 캐시 버전 v10", any("content-inbox-v10" in k for k in sw["keys"]), sw["keys"])
        page.evaluate("""async () => {
            const r = await navigator.serviceWorker.getRegistration();
            if (r) { try { await r.update(); } catch (e) {} }
            const keys = await caches.keys();
            for (const k of keys) { if (k !== 'content-inbox-v10') { await caches.delete(k); } }
        }""")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(700)
        check("SW 업데이트·캐시 교체 후에도 아이디어 그대로",
              sorted(page.evaluate("() => CI.state().items.map(i => i.id)")) == ids1, ids1)
        check("SW 교체가 localStorage를 건드리지 않음", page.evaluate("() => localStorage.getItem('content_inbox_v1')") == raw1, "변경됨")

        # ═════════ 3. 보조 사본 · 복구 ═════════
        bk = page.evaluate("() => localStorage.getItem('content_inbox_v1_backup')")
        check("보조 안전 키(content_inbox_v1_backup)에 사본 존재", bool(bk), bool(bk))
        check("보조 사본 = 주 키와 같은 내용", bk == raw1, "다름")
        same = page.evaluate("""() => {
            const a = JSON.parse(localStorage.getItem('content_inbox_v1'));
            const b = JSON.parse(localStorage.getItem('content_inbox_v1_backup'));
            return a.items.length === b.items.length && a.items.every((it, i) => it.id === b.items[i].id && it.text === b.items[i].text);
        }""")
        check("보조 사본에 모든 아이디어가 같은 순서로 들어 있음", same, same)

        page.evaluate("() => localStorage.setItem('content_inbox_v1', '{깨진 JSON')")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(600)
        check("주 키가 깨졌을 때만 보조 사본에서 되살아남",
              sorted(page.evaluate("() => CI.state().items.map(i => i.id)")) == ids1,
              page.evaluate("() => CI.state().items.length"))
        check("되살린 뒤 주 키도 정상으로 복구",
              page.evaluate("() => { try { return JSON.parse(localStorage.getItem('content_inbox_v1')).items.length; } catch(e) { return -1; } }") == len(ids1),
              page.evaluate("() => { try { return JSON.parse(localStorage.getItem('content_inbox_v1')).items.length; } catch(e) { return -1; } }"))

        # 사본이 없는 상태에서 앱을 열면, 주 키는 그대로 두고 사본만 한 번 만든다
        page.evaluate("() => { localStorage.removeItem('content_inbox_v1_backup'); }")
        raw_before = page.evaluate("() => localStorage.getItem('content_inbox_v1')")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(500)
        check("주 키는 그대로, 사본이 없으면 열 때 한 번 만들어 둠",
              page.evaluate("() => localStorage.getItem('content_inbox_v1')") == raw_before
              and page.evaluate("() => localStorage.getItem('content_inbox_v1_backup')") == raw_before,
              "primary changed or backup missing")

        # 주 키를 지워도(빈 상태) 보조 사본이 옛 데이터를 되살리지 않는다 → 사용자가 지운 것을 지킨다
        page.evaluate("() => { localStorage.setItem('content_inbox_v1', JSON.stringify({v:2, updatedAt: Date.now(), deleted:{}, items: [], goals:{}, ig:{handle:'',posts:[],at:0}})); }")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_timeout(500)
        check("사용자가 비운 상태는 보조 사본이 덮어쓰지 않음", page.evaluate("() => CI.state().items.length") == 0,
              page.evaluate("() => CI.state().items.length"))
        page.close()
        ctx.close()

        # ═════════ 4. mergeSnapshots 단위 검증 ═════════
        ctx, page = H.open_ctx(browser, logged_out=True, width=1280, height=800)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        page.wait_for_function("window.CI !== undefined")

        m = page.evaluate("""() => {
            const mk = (id, upd, text) => ({id, text, upd, createdAt: upd,
                stage:{brain:'',problem:'',solution:'',draft:'',plan:'',hook:''}, kw:[], bench:[]});
            const local  = {v:2, updatedAt:10, items:[mk('L1',10,'로컬1'), mk('L2',11,'로컬2')], deleted:{}};
            const remote = {v:2, updatedAt:20, items:[mk('R1',20,'원격1'), mk('L2',11,'로컬2')], deleted:{}};
            const a = CI.mergeSnapshots(local, remote);
            const b = CI.mergeSnapshots(remote, local);
            const del = CI.mergeSnapshots(local, {v:2, updatedAt:30, items:[], deleted:{L1:30}});
            const newer = CI.mergeSnapshots({v:2,updatedAt:1,items:[mk('X',1,'옛 내용')],deleted:{}},
                                            {v:2,updatedAt:2,items:[mk('X',9,'새 내용')],deleted:{}});
            return {
                ids: a.items.map(i => i.id).sort(), idsB: b.items.map(i => i.id).sort(),
                texts: a.items.map(i => i.text).sort(),
                delIds: del.items.map(i => i.id),
                newerText: newer.items[0].text,
                noDup: a.items.length === new Set(a.items.map(i => i.id)).size
            };
        }""")
        check("병합: 로컬 비로그인 + 원격 아이디어 모두 보존", m["ids"] == ["L1", "L2", "R1"], m["ids"])
        check("병합: 순서를 바꿔도 결과 같음", m["idsB"] == m["ids"], m["idsB"])
        check("병합: 같은 id는 중복되지 않음", m["noDup"], m["noDup"])
        check("병합: 같은 id는 최신(upd) 내용이 남음", m["newerText"] == "새 내용", m["newerText"])
        check("병합: 원격 삭제 기록이 로컬 항목까지 지움", m["delIds"] == ["L2"], m["delIds"])

        # ═════════ 5. 통합 — 비로그인 로컬 아이디어가 로그인 순간 계정으로 ═════════
        urllib.request.urlopen("http://127.0.0.1:%d/__mock/reset" % PORT).read()
        set_table_ok()
        ctxA, pageA = H.open_ctx(browser, logged_out=False, width=1280, height=800)
        pageA.goto(BASE, wait_until="domcontentloaded")
        pageA.wait_for_selector("#grid")
        pageA.wait_for_function("window.CI !== undefined")
        pageA.fill("#composerInput", "계정에 이미 있던 아이디어 — 유튜브 미드폼 기획")
        pageA.press("#composerInput", "Enter")
        pageA.wait_for_timeout(1800)
        st = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/__mock" % PORT).read())
        remote_items = (st["table"] or {}).get("items", [])
        check("통합 준비: 계정(원격)에 아이디어 1개", len(remote_items) == 1, len(remote_items))
        pageA.close(); ctxA.close()

        ctxB, pageB = H.open_ctx(browser, logged_out=True, width=390, height=844, mobile=True)
        pageB.goto(BASE, wait_until="domcontentloaded")
        pageB.wait_for_selector("#grid")
        seed(pageB, LOCAL)
        pageB.reload(wait_until="domcontentloaded")
        pageB.wait_for_selector(".card", timeout=8000)
        pageB.wait_for_timeout(400)
        check("통합: 로그인 전 로컬 아이디어 3개", pageB.evaluate("() => CI.state().items.length") == 3,
              pageB.evaluate("() => CI.state().items.length"))
        check("백업 안내 바: 로그인 전 + 아이디어 있음 → 보임", pageB.is_visible("#backupBar"), True)

        # 로그인 (mock: SIGNED_IN 이벤트)
        pageB.evaluate("""() => window.__authCb('SIGNED_IN', {access_token:'t', user:{id:'u1', email:'test@content.test', user_metadata:{}}})""")
        pageB.wait_for_timeout(2200)
        merged = pageB.evaluate("() => CI.state().items.map(i => i.text).sort()")
        check("통합: 로그인 순간 로컬 3 + 원격 1 = 4개로 병합", len(merged) == 4, merged)
        check("통합: 로컬 아이디어 텍스트 그대로 남음",
              all(any(l["text"] in t for t in merged) for l in LOCAL), merged)
        check("통합: 원격 아이디어도 함께 있음", any("유튜브 미드폼 기획" in t for t in merged), merged)

        st2 = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/__mock" % PORT).read())
        imported = st2["table"] or {}
        pushed = imported.get("items", [])
        pushed_texts = [i.get("text", "") for i in pushed]
        check("통합: 병합 결과가 계정으로 업로드됨(4개)", len(pushed) == 4, pushed_texts)
        check("통합: 업로드에 로컬 아이디어 포함", all(any(l["text"] in t for t in pushed_texts) for l in LOCAL), pushed_texts)
        check("백업 안내 바: 로그인하면 사라짐", pageB.is_visible("#backupBar") is False, pageB.is_visible("#backupBar"))

        pageB.reload(wait_until="domcontentloaded")
        pageB.wait_for_selector(".card", timeout=8000)
        pageB.wait_for_timeout(1600)
        check("통합: 로그인 후 새로고침해도 4개", pageB.evaluate("() => CI.state().items.length") == 4,
              pageB.evaluate("() => CI.state().items.length"))
        pageB.close(); ctxB.close()

        # ═════════ 6. JSON 백업 1탭 · 데스크톱 FAB ═════════
        urllib.request.urlopen("http://127.0.0.1:%d/__mock/reset" % PORT).read()
        ctx, page = H.open_ctx(browser, logged_out=True, width=1280, height=800)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#grid")
        seed(page, LOCAL)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".card", timeout=8000)
        page.wait_for_timeout(400)

        g = fab_geom(page)
        fab_ok(g, "데스크톱")
        page.screenshot(path=os.path.join(SHOTS, "fab_desktop_1280.png"))
        open_modal(page)
        check("데스크톱: 퀵 모달 · 자동 포커스",
              page.evaluate("() => document.activeElement.id") == "quickInput", True)
        page.screenshot(path=os.path.join(SHOTS, "fab_desktop_modal.png"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        with page.expect_download(timeout=15000) as dl:
            page.click("#backupBarSave")
        d = dl.value
        path = os.path.join(OUT, "content-inbox-backup-test.json")
        d.save_as(path)
        data = json.load(open(path, encoding="utf-8"))
        check("백업 바: 1탭으로 JSON 파일 다운로드", os.path.exists(path) and d.suggested_filename.endswith(".json"),
              d.suggested_filename)
        check("백업 파일에 아이디어 3개", len(data.get("items", [])) == 3, len(data.get("items", [])))
        check("백업 파일에 원문 아이디어 텍스트", all(any(l["text"] == i.get("text") for i in data["items"]) for l in LOCAL), [i.get("text") for i in data["items"]])

        page.click("#backupBarHide")
        page.wait_for_timeout(200)
        check("백업 안내 바: ✕로 닫힘", page.is_visible("#backupBar") is False, page.is_visible("#backupBar"))
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(600)
        check("백업 안내 바: 닫은 뒤 새로고침해도 안 뜸", page.is_visible("#backupBar") is False, page.is_visible("#backupBar"))
        check("백업 안내 바를 닫아도 아이디어 그대로", len(state_texts(page)) == 3, len(state_texts(page)))

        # 설정 안의 백업 블록이 맨 위에 있는가
        page.click("#settingsBtn")
        page.wait_for_selector("#settingsModal.open")
        page.wait_for_timeout(300)
        first_group = page.evaluate("""() => {
            const g = document.querySelectorAll('#settingsModal .sheet-body .set-group');
            return g.length ? (g[0].id || g[0].querySelector('h3').textContent.trim()) : '';
        }""")
        check("설정: 백업 블록이 맨 위(눈에 띔)", first_group == "setBackup", first_group)
        check("설정: 백업 상태 줄에 현재 개수 표시", "3개" in page.inner_text("#backupState"), page.inner_text("#backupState"))
        page.screenshot(path=os.path.join(SHOTS, "settings_backup_top.png"))
        page.click("#setClose")
        page.wait_for_timeout(200)

        errs = H.real_errors(page)
        check("콘솔 에러 0건", len(errs) == 0, errs[:3])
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
