"""v24 4·5단계 화면 샷 — 검수용.
실행: CI_BASE=<url> python3 projects/content-inbox/shots_v24.py [tag]
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = sys.argv[1] if len(sys.argv) > 1 else "local"
OUT = "/workspace/downloads/content-inbox-v24-shots-" + TAG
os.makedirs(OUT, exist_ok=True)
PORT = 8851
LIVE = bool(os.environ.get("CI_BASE"))
BASE = os.environ.get("CI_BASE") or "http://127.0.0.1:%d/index.html" % PORT

IT = [{
    "id": "local1", "text": "지금 AI가 너무 발전하고있다", "url": "", "type": "판매 전환형", "due": "1일 내",
    "channel": "인스타 콘텐츠", "star": False,
    "stage": {"brain": "AI 시대 릴스", "problem": "퇴근 후 야식 참기 힘든 직장인",
              "solution": "퇴근길 편의점에서 바로 살 수 있는 100kcal 이하 야식 3가지와 조합표를 알려준다.",
              "draft": "도입만 '야식 끊기 실패하는 이유'로 공감을 더 세게 잡기",
              "hook": "퇴근하고 야식 못 참는 분들, 의지 탓하지 말고 편의점 딱 3가지만 외우세요.",
              "caption": "100kcal 야식 3가지 + 편의점 조합표까지 아래에 정리해 뒀어요.",
              "cta": "전체 리스트 저장해 두고 오늘 밤부터 써먹어 보세요!", "plan": ""},
    "kw": ["AI시대", "야식"], "kwAuto": ["AI시대", "야식"], "kwManual": [],
    "bench": [{"id": "bench1", "title": "참고 영상 A", "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa",
               "views": 1234567, "memo": "퇴근하고 야식 못 참는 분들, 딱 3가지만 외우세요"}],
    "createdAt": 1700000000000, "upd": 1700000000000, "pending": 1,
    "deliver": "본문에서 바로",
}]
SEED = """([items, upd]) => localStorage.setItem('content_inbox_v1', JSON.stringify({
    v: 2, updatedAt: upd, deleted: {}, ig: {handle:'',posts:[],at:0}, goals: {}, items: items,
    marketingConsent: true, marketingConsentAt: '2026-12-01T00:00:00.000Z'}))"""


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def prepare(p):
    p.route("**://cdn.jsdelivr.net/**", lambda r: r.abort())
    p.route("**supabase**", lambda r: r.abort())
    p.goto(BASE, wait_until="domcontentloaded")
    p.wait_for_selector("#fabWrite")
    if LIVE:
        p.evaluate("""async () => { try { const rs = await navigator.serviceWorker.getRegistrations(); for (const r of rs) await r.unregister(); } catch(e){}
            try { const ks = await caches.keys(); for (const k of ks) await caches.delete(k); } catch(e){} }""")
        p.reload(wait_until="domcontentloaded")
        p.wait_for_selector("#fabWrite")
    p.evaluate(SEED, [IT, 1700000000000])
    p.reload(wait_until="domcontentloaded")
    p.wait_for_selector("#viewInbox .card")
    p.wait_for_timeout(400)
    p.locator("#viewInbox .card").first.click()
    p.wait_for_selector("#detailModal.open")
    p.wait_for_timeout(400)


def main():
    httpd = None if LIVE else serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 950}, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        prepare(p)
        p.evaluate("() => document.querySelector('#dtSteps button[data-step=\"4\"]').click()")
        p.wait_for_timeout(500)
        p.screenshot(path=os.path.join(OUT, "desktop_step4_top.png"))
        p.evaluate("() => document.getElementById('dtBody').scrollTo(0, 760)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "desktop_step4_psy.png"))
        p.evaluate("() => document.querySelector('#dtSteps button[data-step=\"5\"]').click()")
        p.wait_for_timeout(500)
        p.screenshot(path=os.path.join(OUT, "desktop_step5.png"))
        p.evaluate("() => document.getElementById('dtBody').scrollTo(0, 380)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "desktop_step5_plan.png"))
        ctx.close()

        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
        p = ctx.new_page()
        prepare(p)
        p.evaluate("() => document.querySelector('#dtSteps button[data-step=\"4\"]').click()")
        p.wait_for_timeout(500)
        p.evaluate("() => document.getElementById('dtBody').scrollTo(0, 520)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mobile_step4_hook.png"))
        p.evaluate("() => document.getElementById('dtBody').scrollTo(0, 940)")
        p.wait_for_timeout(300)
        p.screenshot(path=os.path.join(OUT, "mobile_step4_psy.png"))
        p.evaluate("() => document.querySelector('#dtSteps button[data-step=\"5\"]').click()")
        p.wait_for_timeout(500)
        p.screenshot(path=os.path.join(OUT, "mobile_step5.png"))
        ctx.close()
        b.close()
    if httpd:
        httpd.shutdown()
    print(OUT)


if __name__ == "__main__":
    main()
