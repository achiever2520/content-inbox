/* 콘텐츠 인박스 서비스 워커 — 앱 껍데기 캐시 + 코드/화면은 네트워크 우선
   v28: 인박스 상단 '아이디어가 안 떠오른다면?' 가이드에 7·8번 '내 릴스 → 카드뉴스 변환'·
        '내 카드뉴스 → 릴스 변환'을 추가하고, '콘텐츠 만들 때 도움 되는 책'에
        《가격 인상의 기술》(마케팅)·《핑크 펭귄》(브랜딩)을 한 줄 요약과 함께 추가.
        화면·스타일·코드만 바꿨고 데이터·동기화는 손대지 않는다.
   v27: 인박스 상단 '아이디어가 안 떠오른다면?' 바로 아래에 '✍️ 기획본 잘 짜는 법' 팁 모음을
        같은 접이식 카드로 추가 — 기본은 한 줄, 펼치면 팁 리스트(팁 2·3번은 이어서 추가).
        화면·스타일·코드만 바꿨고 데이터·동기화는 손대지 않는다.
   v26: 채널 4종 브랜드 컬러를 서로 다른 계열로 확실히 분리 —
        스레드=블랙 · 유튜브 미드폼=레드 · 인스타 콘텐츠=퍼플 · 인스타 스토리=블루.
        (예전엔 스토리 코랄·콘텐츠 마젠타·유튜브 레드가 모두 빨강·난색이라 같은 색으로 보임)
        선택 칩·미선택 틴트·카드 배지(색 점)·대시보드 채널 게이지(바·이름·칸)에 적용.
   v25: 로그인 전에는 인박스 대신 '첫 화면 로그인 게이트'(카카오/구글/이메일 + 카톡 채널)를 먼저 보여 주고,
        로그인 직후 1/5→5/5 게임 튜토리얼(건너뛰기·? 사용법 다시 보기)을 띄운다. 카톡 채널은 게이트·5/5·1회 카드에서 안내.
   v24: 5단계 '최종 기획본'이 3단계 해결책·기획본 디벨롭을 그대로 받아서 열린다(비었거나 자동 채움값일 때만
        다시 채우고, 직접 쓴 글은 보존) + '3단계 수정본으로 다시 채우기' 버튼 + 5단계 '최종 캡션'(1·3단계와 동기화).
   v23: 3단계 '2·3단계 다시 보기' → '기획본 디벨롭' 이름 변경, 쓰기칸 세로 확장
        (해결책 210 / 기획본 디벨롭 212 / 캡션 디벨롭 152px), 노랑·보라 틴트·점선을 걷어낸
        뉴트럴 카드 톤, 키워드 → 유튜브 Shorts 조회수순 링크(검색어는 키워드만 + sp=CAMSAhAJ).
   v22: 자동 저장 '저장됨' 배지를 유형 칩 줄에서 헤더의 고정 자리로 옮김 —
        뜰 때마다 칩 줄·타이머·본문이 32px씩 들썩이던 레이아웃 시프트 제거.
   v21: 모바일 키보드가 올라올 때 상세 모달의 유형·기한·채널 칩 / 기획 타이머 / 제작 단계를
        본문 스크롤 안으로 옮기고, 입력 중에는 제목 + ✓/✕만 남기는 컴팩트 모드.
   v18: 4단계 검색 카드를 1단계와 통일(+키워드 더 뽑기)·초반 3초 참고 콘텐츠 심리 해설·후킹 강도 제거.
   v17: 5단계 완료 축하(폭죽·도파민 카드)·3단계 초안 자동 채움·4단계 오렌지 강조 등
        화면·코드 변경을 캐시 버전과 함께 올린다.
   v16: 2·3·4단계 '처음 던진 원문' 박스의 4줄 제한·내부 스크롤 제거(원문 전체 노출),
   2·3단계 카운터에서 🎙️ 나레이션 시간 제거. 캐시만 올려 새 CSS·JS가 확실히 반영되게 한다.
   v15: HTML·CSS·JS는 항상 네트워크에서 먼저 받는다(오프라인일 때만 캐시).
   예전에는 자산을 캐시 먼저 보여 줘서, 새 index.html에 옛 styles.css가 섞여
   화면(오늘의 제작 현황 카드)이 깨지는 일이 있었다 → 코드는 네트워크 우선으로 바꾼다.
   이미지·PDF 같은 정적 파일만 캐시 먼저(뒤에서 새 버전 갱신).
   PDF 같은 파일은 navigate로 열려도 index.html 자리에 캐시하지 않는다. */
const CACHE = "content-inbox-v28";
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

/* 화면·코드·스타일 — 버전이 어긋나면 화면이 깨지므로 네트워크 우선 */
const NET_FIRST = /\.(?:html|css|js)$/i;

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => Promise.allSettled(SHELL.map((u) => c.add(new Request(u, { cache: "reload" })))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
      .then(() => self.clients.matchAll({ type: "window" }))
      .then((wins) => wins.forEach((w) => w.postMessage({ type: "CI_SW_READY", cache: CACHE })))
      .catch(() => {})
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

  /* 코드·스타일(?v=20 포함)은 네트워크 우선 — 실패하면 캐시로 */
  if (NET_FIRST.test(url.pathname) || url.searchParams.has("v")) {
    e.respondWith(
      fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => caches.match(req, { ignoreSearch: true }))
    );
    return;
  }

  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then((hit) => {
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
