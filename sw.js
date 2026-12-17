/* 콘텐츠 인박스 서비스 워커 — 앱 껍데기 캐시 + 네트워크 우선 화면 로드
   화면(navigate)은 네트워크 우선, 자산은 캐시 먼저 보여 주고 뒤에서 새 버전을 받아 둔다
   (stale-while-revalidate) → 다음 실행 때 최신 코드가 뜬다.
   PDF 같은 파일은 navigate로 열려도 index.html 자리에 캐시하지 않는다. */
const CACHE = "content-inbox-v10";
const SHELL = [
  "./",
  "index.html",
  "styles.css",
  "app.js",
  "manifest.json",
  "icon.svg",
  "icon-192.png",
  "icon-512.png",
  "favicon-32.png",
  "apple-touch-icon-180.png",
  "instagram-token-guide.pdf"
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => Promise.allSettled(SHELL.map((u) => c.add(u))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return; // Supabase·CDN 요청은 손대지 않음

  const isDoc = url.pathname.endsWith("/") || url.pathname.endsWith("/index.html");

  if (req.mode === "navigate" && isDoc) {
    e.respondWith(
      fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put("index.html", copy)).catch(() => {});
        return res;
      }).catch(() => caches.match("index.html").then((r) => r || caches.match("./")))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit);
      return hit || net;
    })
  );
});
