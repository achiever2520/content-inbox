"""콘텐츠 인박스 v13 — 광고성 정보(마케팅) 수신 동의 검증

Supabase는 **스텁**으로 바꿔 끼운다(실제 계정·DB에 쓰지 않는다).
스텁이 기록한 upsert 페이로드로 "로그인 직후 자동 저장"을 확인한다.

로컬:  LD_LIBRARY_PATH=/workspace/tmp/libs/usr/lib/x86_64-linux-gnu \
       CI_BASE=http://127.0.0.1:8791/ python3 projects/content-inbox/verify_mkt_consent.py
라이브: CI_BASE=https://achiever2520.github.io/content-inbox/ python3 projects/content-inbox/verify_mkt_consent.py --live
"""
import json
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = (os.environ.get("CI_BASE") or "http://127.0.0.1:8791/").rstrip("/") + "/"
SHOTS = os.environ.get("CI_SHOTS") or "/workspace/downloads/content-inbox-v13-consent"
LIVE = "--live" in sys.argv
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


STUB = r"""
(function(){
  var U = { id: "11111111-1111-4111-8111-111111111111", email: "test@example.com" };
  var signed = window.__TEST_SIGNED !== false;
  function q(v){ return Promise.resolve(v); }
  function rec(kind, payload){ (window.__SB_LOG = window.__SB_LOG || []).push({kind:kind, payload:payload}); }
  function builder(table){
    var b = {};
    b.upsert = function(row){ rec("upsert:" + table, JSON.parse(JSON.stringify(row))); return q({ error:null, data:null }); };
    b.select = function(){ return b; };
    b.eq = function(){ return b; };
    b.maybeSingle = function(){ return q({ data: (window.__TEST_REMOTE ? { state: window.__TEST_REMOTE } : null), error:null }); };
    b.then = function(fn){ return q({ error:null, data:null }).then(fn); };
    return b;
  }
  var client = {
    from: builder,
    auth: {
      getSession: function(){ return q({ data:{ session: signed ? { user: U } : null }, error:null }); },
      getUser: function(){ return q({ data:{ user: signed ? U : null }, error:null }); },
      onAuthStateChange: function(cb){ window.__AUTH_CB = cb; if (signed) setTimeout(function(){ cb("SIGNED_IN", { user: U }); }, 60); return { data:{ subscription:{ unsubscribe:function(){} } } }; },
      signInWithOAuth: function(){ return q({ error:null }); },
      signInWithPassword: function(){ return q({ error:null, data:{ session:{ user: U } } }); },
      signUp: function(){ return q({ error:null, data:{ session:{ user: U } } }); },
      signOut: function(){ signed = false; return q({ error:null }); },
      updateUser: function(){ rec("updateUser", null); return q({ error:null, data:{ user:U } }); }
    }
  };
  window.supabase = { createClient: function(){ return client; } };
})();
"""


def seed_items(n):
    items = []
    for i in range(n):
        items.append({
            "id": "seed-%02d" % i,
            "text": "기존 아이디어 %d — 절대 사라지면 안 됨" % i,
            "url": "", "type": "정보신뢰형", "due": "1주일 내", "channel": "스레드",
            "star": False, "stage": {"brain": "", "caption": "", "cta": "", "capFromBrain": False,
                                      "problem": "", "solution": "", "draft": "", "plan": "", "hook": ""},
            "kw": [], "kwAuto": [], "bench": [],
            "createdAt": 1700000000000 + i, "upd": 1700000000000 + i,
        })
    return {"v": 2, "updatedAt": 1700000000000, "items": items, "deleted": {},
            "ig": {"handle": "", "posts": [], "at": 0}, "goals": {}}


def new_ctx(browser, signed=True, remote=None, narrow=True):
    ctx = browser.new_context(viewport={"width": 390, "height": 844} if narrow else {"width": 1280, "height": 860},
                              locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.route("**/supabase-js@2/**", lambda route: route.fulfill(status=200, content_type="application/javascript", body=STUB))
    ctx.add_init_script("window.__TEST_SIGNED = %s;" % ("true" if signed else "false"))
    if remote is not None:
        ctx.add_init_script("window.__TEST_REMOTE = %s;" % json.dumps(remote))
    return ctx


def latest_upsert(page):
    log = page.evaluate("() => { var l = window.__SB_LOG || []; for (var i=l.length-1;i>=0;i--) if ((l[i].kind||'').indexOf('upsert')===0) return l[i].payload; return null; }")
    return log


def main():
    errs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--renderer-process-limit=2"])

        # ── 1) 로그인 모달 렌더링 · 기본 미선택 · '내용 보기' ──
        ctx = new_ctx(browser, signed=False)
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(1200)
        page.click("#authBtn")
        page.wait_for_timeout(400)
        check("로그인 모달 열림", page.is_visible("#authModal .sheet"))
        txt = page.inner_text("#mktBox")
        check("체크박스 문구 [선택]·광고성 정보 수신 동의", "[선택]" in txt and "광고성 정보 수신 동의" in txt, txt[:80])
        check("기본은 미선택(강제 아님)", page.is_checked("#mktConsent") is False)
        check("'내용 보기' 접힌 상태", page.evaluate("() => !document.querySelector('#mktBox details').open"))
        page.click("#mktBox details summary")
        page.wait_for_timeout(200)
        det = page.inner_text("#mktBox details")
        check("'내용 보기' 펼침 — 수집항목·목적·철회·정보통신망법",
              all(k in det for k in ["수집·이용 항목", "이용 목적", "철회", "정보통신망법"]), det[:120])
        # 💬 카톡 채널 추가 버튼 — 체크박스 아래
        check("카톡 채널 버튼 노출", page.is_visible("#mktKakaoBtn"))
        check("카톡 채널 href", page.get_attribute("#mktKakaoBtn", "href") == "https://pf.kakao.com/_xjxcBMG",
              page.get_attribute("#mktKakaoBtn", "href"))
        check("카톡 채널 새 창·noopener", page.get_attribute("#mktKakaoBtn", "target") == "_blank"
              and "noopener" in (page.get_attribute("#mktKakaoBtn", "rel") or ""))
        check("카톡 채널 버튼 문구", "성취자들 카톡 채널" in page.inner_text("#mktKakaoBtn"), page.inner_text("#mktKakaoBtn"))
        check("카톡 버튼은 체크박스 아래에", page.evaluate(
            "() => { var c=document.getElementById('mktConsent').getBoundingClientRect(), k=document.getElementById('mktKakaoBtn').getBoundingClientRect(); return k.top >= c.bottom; }"))
        page.screenshot(path=os.path.join(SHOTS, "login_modal_consent_mobile.png"))

        # ── 2) 로그인 전 체크 → 임시 플래그 ──
        page.click("#mktConsent")
        page.wait_for_timeout(200)
        flag = page.evaluate("() => localStorage.getItem('ci_mkt_consent_pending')")
        check("로그인 전 체크 → ci_mkt_consent_pending=1", flag == "1", flag)
        page.click("#mktConsent")
        page.wait_for_timeout(200)
        flag2 = page.evaluate("() => localStorage.getItem('ci_mkt_consent_pending')")
        check("체크 해제 → 임시 플래그 삭제", flag2 is None, flag2)
        page.click("#mktConsent")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "login_modal_checked_mobile.png"))
        ctx.close()

        # ── 3) 로그인 직후 자동 저장 (기존 12건 보존) ──
        ctx = new_ctx(browser, signed=True)
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed_items(12))
        page.evaluate("() => localStorage.setItem('ci_mkt_consent_pending', '1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(2200)
        up = latest_upsert(page)
        st = (up or {}).get("state") or {}
        check("로그인 직후 upsert 발생", bool(up), up is not None)
        check("marketingConsent: true 저장", st.get("marketingConsent") is True, st.get("marketingConsent"))
        at = st.get("marketingConsentAt") or ""
        check("marketingConsentAt ISO", isinstance(at, str) and at.endswith("Z") and len(at) >= 20, at)
        check("email = authUser.email", st.get("email") == "test@example.com", st.get("email"))
        check("기존 12건 그대로 업로드", len(st.get("items") or []) == 12, len(st.get("items") or []))
        check("첫 항목 id 보존", ((st.get("items") or [{}])[0]).get("id") == "seed-00")
        check("임시 플래그 정리됨", page.evaluate("() => localStorage.getItem('ci_mkt_consent_pending')") is None)
        check("계정 패널 체크박스 ON", page.is_checked("#mktConsentAcct") is True)
        state_txt = page.inner_text("#mktConsentState")
        check("계정 패널 '받는 중' 표시", "받는 중" in state_txt and "test@example.com" in state_txt, state_txt)
        page.click("#authBtn")
        page.wait_for_timeout(500)
        check("계정 패널 카톡 채널 버튼", page.is_visible("#mktKakaoAcct")
              and page.get_attribute("#mktKakaoAcct", "href") == "https://pf.kakao.com/_xjxcBMG")
        loc = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1'))")
        check("이 기기 저장(content_inbox_v1)에도 동의 기록", loc.get("marketingConsent") is True and len(loc.get("items") or []) == 12)
        page.screenshot(path=os.path.join(SHOTS, "account_consent_mobile.png"))

        # ── 4) 로그인 상태에서 토글 OFF → false + email 비움 ──
        page.click("#mktConsentAcct")
        page.wait_for_timeout(1600)
        up2 = latest_upsert(page)
        st2 = (up2 or {}).get("state") or {}
        check("토글 OFF → marketingConsent false 업로드", st2.get("marketingConsent") is False, st2.get("marketingConsent"))
        check("토글 OFF → email 비움", st2.get("email") == "", st2.get("email"))
        check("토글 OFF 뒤에도 12건 유지", len(st2.get("items") or []) == 12)
        page.click("#mktConsentAcct")
        page.wait_for_timeout(1600)
        st3 = (latest_upsert(page) or {}).get("state") or {}
        check("다시 ON → true 재저장", st3.get("marketingConsent") is True, st3.get("marketingConsent"))
        ctx.close()

        # ── 3b) 로그인 직후 미동의 안내 — 한 번만, '받기' 누르면 저장 ──
        ctx = new_ctx(browser, signed=True)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(3400)
        ttoast = page.inner_text("#toast")
        check("로그인 직후 미동의 안내 표시", "광고성 정보 수신 동의" in ttoast and "받기" in ttoast, ttoast)
        page.click("#toast button")
        page.wait_for_timeout(1600)
        check("안내의 '받기' → 동의 켜짐", page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).marketingConsent") is True)
        check("안내의 '받기' → 서버 업로드", ((latest_upsert(page) or {}).get("state") or {}).get("marketingConsent") is True)
        page.reload(wait_until="load")
        page.wait_for_timeout(3400)
        check("안내는 한 번만(새로고침 뒤 반복 없음)", "광고성 정보 수신 동의" not in page.inner_text("#toast"))
        ctx.close()

        # ── 5) 다른 기기에서 더 늦게 '끔' → 병합 뒤 꺼짐 ──
        ctx = new_ctx(browser, signed=True)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        seed = seed_items(12)
        seed["marketingConsent"] = True
        seed["marketingConsentAt"] = "2026-12-01T00:00:00.000Z"
        seed["email"] = "test@example.com"
        page.evaluate("(s) => localStorage.setItem('content_inbox_v1', JSON.stringify(s))", seed)
        remote = {"v": 2, "updatedAt": 1700000000000, "items": seed["items"], "deleted": {}, "goals": {},
                  "marketingConsent": False, "marketingConsentAt": "2026-12-10T00:00:00.000Z", "email": ""}
        ctx.add_init_script("window.__TEST_REMOTE = %s;" % json.dumps(remote))   # 리로드해도 살아 있게
        page.reload(wait_until="load")
        page.wait_for_timeout(2200)
        cur = page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1'))")
        check("늦게 끈 다른 기기 값이 이김(꺼짐)", cur.get("marketingConsent") is False, cur.get("marketingConsent"))
        check("병합 뒤에도 12건", len(cur.get("items") or []) == 12)
        ctx.close()

        # ── 6) 로그인 없이 쓰기 — 동의와 무관하게 아이디어 저장 ──
        ctx = new_ctx(browser, signed=False)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(1000)
        text = "v13 동의 검증 아이디어 " + str(os.getpid())
        page.fill("#composerInput", text)
        page.press("#composerInput", "Enter")
        page.wait_for_timeout(900)
        n1 = page.evaluate("() => (JSON.parse(localStorage.getItem('content_inbox_v1')).items || []).length")
        page.reload(wait_until="load")
        page.wait_for_timeout(1000)
        n2 = page.evaluate("() => (JSON.parse(localStorage.getItem('content_inbox_v1')).items || []).length")
        check("로그인 없이 아이디어 추가·유지", n1 == n2 == 1, (n1, n2))
        check("로그인 전에는 동의가 꺼진 채(자동 동의 없음)",
              page.evaluate("() => JSON.parse(localStorage.getItem('content_inbox_v1')).marketingConsent") in (False, None))
        ctx.close()

        # ── 7) 라이브 — 렌더링·에러 0 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        lerrs = []
        page.on("console", lambda m: lerrs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: lerrs.append("pageerror: " + str(e)))
        url = BASE
        resp = page.goto(url, wait_until="load")
        page.wait_for_timeout(1800)
        check("라이브 HTTP 200", resp.status == 200, resp.status)
        check("라이브 제목", "콘텐츠 인박스" in page.title(), page.title())
        page.click("#authBtn")
        page.wait_for_timeout(500)
        check("라이브 로그인 모달 체크박스", page.is_visible("#mktConsent"))
        check("라이브 카톡 채널 버튼", page.is_visible("#mktKakaoBtn")
              and page.get_attribute("#mktKakaoBtn", "href") == "https://pf.kakao.com/_xjxcBMG")
        page.click("#mktConsent")
        page.wait_for_timeout(200)
        check("라이브에서 체크 → 임시 플래그", page.evaluate("() => localStorage.getItem('ci_mkt_consent_pending')") == "1")
        page.screenshot(path=os.path.join(SHOTS, "live_login_consent_mobile.png"))
        page.click("#mktBox details summary")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "live_login_consent_detail_mobile.png"))
        ctx.close()
        check("라이브 콘솔 에러 0", len(lerrs) == 0, lerrs[:3])

        browser.close()

    check("로컬 콘솔·페이지 에러 0", len(errs) == 0, errs[:3])
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
