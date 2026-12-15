/* ═══════════════════════════════════════════════════════════════
   콘텐츠 인박스 — app.js
   아이디어 던지기 · 자동 분류 · 5단 디벨롭 · 키워드/유튜브 벤치마크
   저장: localStorage(content_inbox_v1) + Supabase 테이블/계정 백업
   ═══════════════════════════════════════════════════════════════ */
(function () {
"use strict";

/* ───────────────────────── 1. 기준값 ───────────────────────── */
var TYPES = ["스토리형", "정보 전달형", "판매 전환형"];
var DUES = ["1일 내", "3일 내", "1주일 내", "1개월 내"];
var CHANNELS = ["스레드", "인스타 스토리", "인스타 콘텐츠", "유튜브 미드폼"];

var TYPE_CLASS = { "스토리형": "t-story", "정보 전달형": "t-info", "판매 전환형": "t-sell" };
var DUE_CLASS = { "1일 내": "due-1", "3일 내": "due-2" };

var LS = "content_inbox_v1";
var YTKEY_LS = "content_inbox_ytkey_v1";
var SB_URL = "https://bdppkxapsetbbjjpqmah.supabase.co";
var SB_KEY = "sb_publishable_LlQofBnccSfardEgnlTrPA_I3TK2415";
var SB_TABLE = "content_inbox_states";
var META_KEY = "content_inbox_state";
var META_BUDGET = 180000;           // 계정 백업 스냅샷 상한(글자)
var VIEW_BASE = "https://achiever2520.github.io/content-inbox/";

/* ───────────────────────── 2. 자동 분류 ───────────────────────── */
var W_STORY = {
  "내가": 3, "나는": 2, "내 ": 1, "했더니": 4, "해봤더니": 4, "경험": 3, "후기": 3,
  "실패": 3, "삽질": 4, "이야기": 2, "사연": 3, "회고": 4, "깨달": 3, "느꼈": 2,
  "솔직히": 3, "고백": 3, "처음": 1, "그날": 2, "바꿨": 2, "바뀐": 2, "일기": 2, "3개월": 2
};
var W_INFO = {
  "방법": 3, "정리": 3, "이유": 3, "원칙": 3, "체크": 2, "가이드": 4, "팁": 3,
  "단계": 2, "3가지": 4, "5가지": 4, "비교": 2, "총정리": 4, "노하우": 4, "꿀팁": 4,
  "정석": 2, "공식": 2, "리스트": 2, "데이터": 2, "분석": 2, "정리법": 4, "공부법": 3, "원리": 2
};
var W_SELL = {
  "신청": 4, "모집": 4, "마감": 4, "할인": 4, "쿠폰": 4, "구매": 4, "판매": 4,
  "가격": 3, "세일": 4, "결제": 2, "dm": 2, "댓글": 2, "프로필": 1, "1:1": 3,
  "코칭": 2, "전자책": 3, "클래스": 2, "수강": 4, "특가": 4, "무료배포": 4, "전환": 2, "리드": 2
};

function scoreDict(text, dict) {
  var s = 0;
  for (var k in dict) { if (text.indexOf(k) !== -1) s += dict[k]; }
  return s;
}

function guessDue(text) {
  var rules = [
    ["1일 내", [["오늘", 5], ["내일", 4], ["지금", 4], ["바로", 2], ["급", 3], ["마감", 3], ["하루", 3], ["당일", 5]]],
    ["3일 내", [["3일", 5], ["사흘", 4], ["모레", 4], ["이틀", 4]]],
    ["1주일 내", [["이번 주", 5], ["주말", 4], ["1주", 4], ["다음 주", 3], ["주간", 3], ["일주일", 4]]],
    ["1개월 내", [["이번 달", 5], ["한 달", 4], ["1개월", 5], ["월말", 4], ["다음 달", 3], ["나중", 1]]]
  ];
  var best = null, bestScore = 0;
  rules.forEach(function (r) {
    var sc = 0;
    r[1].forEach(function (w) { if (text.indexOf(w[0]) !== -1) sc += w[1]; });
    if (sc > bestScore) { bestScore = sc; best = r[0]; }
  });
  return best || "1주일 내";
}

function guessChannel(text, url) {
  var u = (url || "").toLowerCase();
  if (u.indexOf("instagram.com/stories") !== -1) return "인스타 스토리";
  if (u.indexOf("instagram.com/reel") !== -1 || u.indexOf("instagram.com/p/") !== -1) return "인스타 콘텐츠";
  if (u.indexOf("youtube.com") !== -1 || u.indexOf("youtu.be") !== -1) return "유튜브 미드폼";
  if (u.indexOf("threads.") !== -1) return "스레드";

  var rules = [
    ["인스타 스토리", [["스토리", 6], ["스토리지", -6], ["24시간", 2]]],
    ["인스타 콘텐츠", [["릴스", 6], ["캐러셀", 5], ["피드", 3], ["카드뉴스", 4], ["인스타", 3], ["reels", 5]]],
    ["유튜브 미드폼", [["유튜브", 6], ["미드폼", 6], ["롱폼", 5], ["브이로그", 4], ["영상", 2], ["youtube", 5]]],
    ["스레드", [["스레드", 6], ["threads", 5], ["글", 1], ["텍스트", 1]]]
  ];
  var best = null, bestScore = 0;
  rules.forEach(function (r) {
    var sc = 0;
    r[1].forEach(function (w) { if (text.indexOf(w[0]) !== -1) sc += w[1]; });
    if (sc > bestScore) { bestScore = sc; best = r[0]; }
  });
  return best || "스레드";
}

function classify(text, url) {
  var t = String(text || "").toLowerCase() + " " + String(url || "").toLowerCase();
  var story = scoreDict(t, W_STORY), info = scoreDict(t, W_INFO), sell = scoreDict(t, W_SELL);
  var type = "정보 전달형";
  if (sell > 0 && sell >= story && sell >= info) type = "판매 전환형";
  else if (story > 0 && story >= info) type = "스토리형";
  var star = /(터질|대박|바이럴|중요|꼭 |반드시|무조건|🔥|!!)/.test(t);
  return { type: type, due: guessDue(t), channel: guessChannel(t, url), star: star };
}

/* ───────────────────────── 3. 키워드 추출 ───────────────────────── */
var DOMAIN = {
  "시간관리": 6, "시간 관리": 6, "자기계발": 6, "계획법": 5, "습관": 4, "루틴": 4,
  "생산성": 5, "집중력": 4, "동기부여": 4, "목표": 3, "실행력": 4, "마인드셋": 3,
  "브랜딩": 5, "퍼스널브랜딩": 5, "인스타그램": 5, "인스타": 5, "릴스": 5, "스레드": 5,
  "유튜브": 5, "숏폼": 5, "미드폼": 5, "팔로워": 5, "조회수": 5, "저장": 3, "공유": 3,
  "후킹": 6, "카피라이팅": 5, "퍼널": 4, "전환율": 4, "판매": 4, "전자책": 5, "코칭": 4,
  "수익화": 6, "부업": 5, "n잡": 5, "1인기업": 5, "프리랜서": 4, "사업": 3,
  "마케팅": 4, "콘텐츠": 4, "크리에이터": 5, "알고리즘": 5, "노출": 3, "cta": 4,
  "랜딩페이지": 4, "뉴스레터": 4, "이메일": 3, "재테크": 5, "부동산": 4,
  "공부법": 4, "시험": 3, "대학생": 4, "취업": 4, "포트폴리오": 4, "디자인": 3,
  "피그마": 3, "ai": 4, "자동화": 5, "노션": 4, "챌린지": 3, "1등": 2, "돈": 2,
  "매출": 4, "고객": 4, "타겟": 5, "페르소나": 5, "문제": 2, "해결": 3, "차별화": 4
};
var STOP = ("그리고 그래서 하지만 그러나 진짜 정말 너무 이거 저거 그거 이것 저것 그것 것 수 때 더 좀 잘 안 못 나 내 너 우리 저 그 이 한다 했다 하다 하면 해서 있는 없다 위해 대한 통해 정도 경우 부분 내용 생각 아이디어 거의 바로 다들 우리들 자기 자신 등 및 또 그리고 약간 그냥 막 좀 이제 이런 저런 그런 어떤 무슨 하는 되는 있는 없는 같다 같아요 합니다 입니다 해요 하세요 보다 처럼 부터 까지 에서 으로 로써 이란 라고 라는 다고 요게").split(" ");
var STOP_SET = {};
STOP.forEach(function (w) { STOP_SET[w] = 1; });

function cut(s, n) { s = String(s == null ? "" : s); return s.length > n ? s.slice(0, n) : s; }

var BAD_TAIL = /(했|였|됐|하|한|된|될|진|니|면|고|서|며|야|지|게|요|죠|까|든|던|뜬|운|다|데|자|꾼|들|죠)$/;
var GOOD_NOUN = /(관리|정리|계획|루틴|습관|방법|전략|구조|패턴|공식|원칙|비법|노하우|콘텐츠|마케팅|브랜딩|수익화|전환|분석|사례|템플릿|체크리스트|가이드|스토리|사람|직장인|초보|시장|가격|매출|팔로워|조회수)$/;
var PARTICLES = /(은|는|이|가|을|를|의|에|에서|으로|로|와|과|도|만|보다|까지|부터|처럼|께|한테)$/;

function stripParticle(t) {
  var base = String(t).replace(PARTICLES, "");
  return base.length >= 2 ? base : "";
}

function extractKeywords(src, limit) {
  limit = limit || 8;
  var text = String(src || "");
  if (!text.trim()) return [];
  var low = text.toLowerCase();
  var scores = {};
  function add(k, w) {
    k = String(k || "").trim();
    if (!k || k.length < 2 || k.length > 12) return;
    scores[k] = (scores[k] || 0) + w;
  }
  // ① 도메인 사전 — 문맥을 가장 잘 잡아 준다
  for (var d in DOMAIN) { if (low.indexOf(d) !== -1) add(d, DOMAIN[d]); }

  // ② 한글·영문 토큰 → 조사·서술어 꼬리를 떼고 명사만
  var toks = text.replace(/[^0-9A-Za-z가-힣]+/g, " ").trim().split(/\s+/).filter(Boolean);
  var freq = {};
  var nouns = [];
  toks.forEach(function (t) {
    if (t.length < 2 || t.length > 10) return;
    if (STOP_SET[t] || /^[0-9]+$/.test(t)) return;
    freq[t] = (freq[t] || 0) + 1;
    var base = stripParticle(t);
    if (!base) return;
    if (BAD_TAIL.test(base) && !GOOD_NOUN.test(base)) return;
    nouns.push(base);
  });
  nouns.forEach(function (n, idx) {
    add(n, 1 + (freq[n] || 1) * 0.4 + (idx < 8 ? 0.4 : 0));
  });

  // ③ 붙어 있는 두 명사의 복합어 (예: 시간 + 관리법 → 시간 관리법)
  for (var i = 0; i < toks.length - 1; i++) {
    var a = stripParticle(toks[i]), b = stripParticle(toks[i + 1]);
    if (!a || !b) continue;
    if (STOP_SET[a] || STOP_SET[b]) continue;
    if (/(주자|하자|보자|거야|거임|할게|줄게)$/.test(b)) continue;
    if (BAD_TAIL.test(a)) continue;
    if (BAD_TAIL.test(b) && !GOOD_NOUN.test(b)) continue;
    var bi = a + " " + b;
    if (bi.length > 12) continue;
    add(bi, 2 + 0.3 * ((freq[toks[i]] || 1) + (freq[toks[i + 1]] || 1)));
  }

  var arr = [];
  for (var key in scores) arr.push({ k: key, s: scores[key] });
  arr.sort(function (x, y) { return y.s - x.s || y.k.length - x.k.length; });
  var out = [], seen = {};
  arr.forEach(function (o) {
    if (out.length >= limit) return;
    var kk = o.k.toLowerCase();
    if (seen[kk]) return;
    var dup = out.some(function (p) {
      var pk = p.k.toLowerCase();
      return pk.indexOf(kk) !== -1 || kk.indexOf(pk) !== -1;
    });
    if (dup) return;
    seen[kk] = 1;
    out.push({ k: o.k, s: o.s });
  });
  return out.map(function (o) { return o.k; });
}

/* ───────────────────────── 4. 3초 점검 ───────────────────────── */
function hookReport(s) {
  s = String(s || "").trim();
  var len = Array.from(s).length;
  var checks = [];
  function push(ok, label, tip) { checks.push({ ok: !!ok, label: label, tip: tip || "" }); }

  push(len > 0 && len <= 45, "한 문장이 45자 안 — 3초에 읽힌다",
    "45자를 넘으면 3초 안에 안 읽혀요. 숨표(,) 앞까지 한 문장만 남겨 보세요.");
  push(/[0-9]|한\s*가지|두\s*가지|세\s*가지|한\s*달|1년|3개월/.test(s), "숫자·기간·결과가 하나 있다",
    "\"3개월\", \"4만\", \"11배\"처럼 숫자 하나가 시선을 멈춥니다.");
  push(/(당신|너|여러분|사장님|대표님|초보|직장인|학생|크리에이터|프리랜서|1인|부업|n잡|마케터|작가)/i.test(s), "누구 이야기인지 보인다",
    "\"직장인\", \"1인 사업가\"처럼 대상을 한 단어 붙이면 그 사람이 멈춥니다.");
  push(/(하지 마|안 하면|잃|손해|망|실패|반대|틀렸|아닙니다|몰랐|비밀|그런데|근데|지만|했더니|결국|솔직히|주의|경고|금지|날아|포기)/.test(s), "끊기거나 뒤집히는 지점이 있다",
    "\"~하면 망합니다\", \"다들 반대로 하고 있어요\"처럼 통념을 뒤집거나 손실을 먼저 말하세요.");
  push(len > 0 && !/(안녕하세요|오늘은|요즘|제가|저는|알아보겠습니다|알아볼게요|소개해\s?드릴|많은 분들이|다들 아시다시피)/.test(s), "인사·서론 없이 바로 시작한다",
    "\"안녕하세요\", \"오늘은\", \"제가\"로 시작하면 그 3초에 나갑니다. 결론·숫자·질문부터 시작하세요.");
  push(/[?？]\s*$/.test(s) || /(까요|나요|세요|하세요|보세요|해봐|하시겠|맞나요)/.test(s), "질문이거나 바로 시키는 말이다",
    "\"~하셨나요?\", \"지금 ~하세요\" 형태가 스크롤을 멈춥니다.");

  var ok = checks.filter(function (c) { return c.ok; }).length;
  var score = len === 0 ? 0 : Math.round(ok / checks.length * 100);
  if (len > 60) score = Math.max(0, score - 15);
  if (len > 0 && len < 8) score = Math.max(0, score - 10);

  var verdict;
  if (len === 0) verdict = "문장을 쓰면 바로 점검해 드려요.";
  else if (score >= 80) verdict = "지금 바로 올려도 됩니다. 이 문장으로 가세요.";
  else if (score >= 60) verdict = "한 군데만 손보면 터집니다. 아래 빨간 항목부터.";
  else if (score >= 40) verdict = "약합니다. 숫자나 손실 경고를 하나 넣어 보세요.";
  else verdict = "3초에 안 남습니다. 첫 문장을 다시 짜는 게 빨라요.";
  return { len: len, score: score, verdict: verdict, checks: checks };
}

/* ───────────────────────── 5. 상태 · 저장 ───────────────────────── */
var state = { v: 1, updatedAt: 0, items: [], deleted: {} };
var sbClient = null, authUser = null, pushTimer = null, pushBusy = false, tableState = "unknown", tableRetryAt = 0;
var scope = "all", query = "", fType = "", fDue = "", fChannel = "";
var currentId = null, currentStep = "1", kwSel = {}, saveTimer = null;
var pendingCount = 0, authMode = "login", lastPullAt = 0, liteNudged = false;

function $(id) { return document.getElementById(id); }
function uid() { return Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }
function safeParse(s, fb) { try { return JSON.parse(s) || fb; } catch (e) { return fb; } }
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
  });
}
function nowLabel(ms) {
  var d = new Date(ms), now = Date.now(), diff = Math.round((now - ms) / 1000);
  if (diff < 60) return "방금";
  if (diff < 3600) return Math.floor(diff / 60) + "분 전";
  if (diff < 86400) return Math.floor(diff / 3600) + "시간 전";
  if (diff < 86400 * 7) return Math.floor(diff / 86400) + "일 전";
  return (d.getMonth() + 1) + "월 " + d.getDate() + "일";
}
function fmtViews(n) {
  n = Number(n) || 0;
  if (n >= 100000000) return (n / 100000000).toFixed(1).replace(/\.0$/, "") + "억";
  if (n >= 10000) return (n / 10000).toFixed(1).replace(/\.0$/, "") + "만";
  if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, "") + "천";
  return String(n);
}

function blankStage() { return { brain: "", problem: "", solution: "", plan: "", hook: "" }; }
function normItem(it) {
  if (!it || !it.id) return null;
  it.text = typeof it.text === "string" ? it.text : "";
  it.url = typeof it.url === "string" ? it.url : "";
  it.memo = typeof it.memo === "string" ? it.memo : "";
  it.type = TYPES.indexOf(it.type) === -1 ? "정보 전달형" : it.type;
  it.due = DUES.indexOf(it.due) === -1 ? "1주일 내" : it.due;
  it.channel = CHANNELS.indexOf(it.channel) === -1 ? "스레드" : it.channel;
  it.star = !!it.star;
  var st = it.stage && typeof it.stage === "object" ? it.stage : {};
  it.stage = {
    brain: typeof st.brain === "string" ? st.brain : "",
    problem: typeof st.problem === "string" ? st.problem : "",
    solution: typeof st.solution === "string" ? st.solution : "",
    plan: typeof st.plan === "string" ? st.plan : "",
    hook: typeof st.hook === "string" ? st.hook : ""
  };
  it.kw = Array.isArray(it.kw) ? it.kw.filter(function (x) { return typeof x === "string" && x; }) : [];
  it.kwAuto = Array.isArray(it.kwAuto) ? it.kwAuto : [];
  it.kwEdited = !!it.kwEdited;
  it.bench = Array.isArray(it.bench) ? it.bench.filter(function (b) { return b && b.url; }).map(function (b) {
    return { id: b.id || uid(), url: b.url, title: b.title || "", views: Number(b.views) || 0, memo: b.memo || "" };
  }) : [];
  it.createdAt = it.createdAt || it.upd || Date.now();
  it.upd = it.upd || it.createdAt;
  return it;
}

function loadLocal() {
  try {
    var raw = localStorage.getItem(LS);
    if (raw) {
      var s = safeParse(raw, null);
      if (s && Array.isArray(s.items)) {
        state = {
          v: 1,
          updatedAt: s.updatedAt || 0,
          items: s.items.map(normItem).filter(Boolean),
          deleted: s.deleted || {}
        };
      }
    }
  } catch (e) { /* 저장소 막힘 → 메모리로 동작 */ }
}
function saveLocal() {
  try { localStorage.setItem(LS, JSON.stringify(state)); } catch (e) {}
}
function findItem(id) {
  for (var i = 0; i < state.items.length; i++) if (state.items[i].id === id) return state.items[i];
  return null;
}

/* ───────────────────────── 6. 동기화 (Supabase) ───────────────────────── */
function bootSupabase() {
  return new Promise(function (resolve) {
    function go(done) { try { initSupabase(done); } catch (e) { resolve(); } }
    if (window.supabase && typeof window.supabase.createClient === "function") { go(resolve); return; }
    var n = 0, t = setInterval(function () {
      if (window.supabase || ++n > 40) { clearInterval(t); go(resolve); }
    }, 200);
    renderAuth();
  });
}

function initSupabase(done) {
  function finish() { if (typeof done === "function") { done(); done = null; } }
  try {
    if (window.supabase && typeof window.supabase.createClient === "function") {
      sbClient = window.supabase.createClient(SB_URL, SB_KEY, {
        auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true }
      });
      sbClient.auth.getSession().then(function (res) {
        var s = res && res.data && res.data.session;
        if (s && s.user) { authUser = s.user; renderAuth(); setSyncPill("saved"); pullRemote({ autopush: true }); }
        else renderAuth();
        finish();
      }).catch(function () { renderAuth(); finish(); });
      sbClient.auth.onAuthStateChange(function (evt, session) {
        var was = !!authUser;
        authUser = session && session.user ? session.user : null;
        renderAuth();
        if (evt === "SIGNED_IN" && authUser) {
          setSyncPill("saved");
          pullRemote({ autopush: true }).then(function () {
            if (!was && pendingCount > 0) {
              toast("☁️ 로그인했어요 — 공유해 둔 " + pendingCount + "개도 계정에 올렸습니다");
              pendingCount = 0;
            }
          });
        }
      });
    }
  } catch (e) { sbClient = null; finish(); }
  renderAuth();
  setTimeout(finish, 2500);
}

function delPruned(deleted) {
  var out = {}, cutoff = Date.now() - 90 * 24 * 3600 * 1000;
  for (var k in (deleted || {})) { if ((deleted[k] || 0) > cutoff) out[k] = deleted[k]; }
  return out;
}
function snapOf(s) {
  s = s || {};
  return {
    v: 1,
    updatedAt: s.updatedAt || 0,
    items: (s.items || []).slice(),
    deleted: delPruned(s.deleted)
  };
}
function snapshot() { return snapOf(state); }

/* 계정 백업은 크면 요약본으로 — JWT·요청이 무거워지는 것을 막는다.
   요약본은 lite 표시가 붙고, 병합할 때 원문이 있는 쪽이 항상 이긴다. */
function metaSnapOf(snap) {
  var str = JSON.stringify(snap);
  if (str.length <= META_BUDGET) return snap;
  var liteItems = (snap.items || []).map(function (it) {
    var c = JSON.parse(JSON.stringify(it));
    c.lite = 1;
    c.text = cut(c.text, 500);
    c.memo = cut(c.memo, 200);
    if (c.stage) { for (var k in c.stage) c.stage[k] = cut(c.stage[k], 600); }
    c.bench = (c.bench || []).slice(0, 4).map(function (b) { return { id: b.id, url: b.url, title: cut(b.title, 120), views: b.views, memo: cut(b.memo, 240) }; });
    return c;
  });
  return { v: 1, lite: 1, updatedAt: snap.updatedAt, items: liteItems, deleted: snap.deleted };
}

function setSyncPill(kind, detail) {
  var el = $("syncPill");
  if (!el) return;
  if (!authUser) { el.textContent = ""; el.hidden = true; el.removeAttribute("title"); return; }
  var icon = "☁️", label = "동기화됨";
  if (kind === "saving") { icon = "⏳"; label = "저장 중"; }
  else if (kind === "error") { icon = "⚠️"; label = "저장 실패"; }
  else if (kind === "restored") { icon = "☁️"; label = "불러옴"; }
  el.hidden = false;
  el.textContent = window.innerWidth <= 520 ? icon : icon + " " + label;
  el.className = "pill" + (kind === "error" ? " err" : "");
  el.title = kind === "error"
    ? (label + (detail ? " — " + detail : "") + " · 눌러서 다시 시도")
    : (label + " · 눌러서 지금 동기화");
}

function maybeSync() {
  state.updatedAt = Date.now();
  saveLocal();
  if (!sbClient || !authUser) return;
  clearTimeout(pushTimer);
  setSyncPill("saving");
  pushTimer = setTimeout(pushRemote, 900);
}

function markTableMissing(msg) {
  tableState = "missing";
  tableRetryAt = Date.now() + 45000;   // 45초 뒤에는 다시 시도한다(테이블을 새로 만든 경우)
  return msg;
}

function pushRemote() {
  if (!sbClient || !authUser) return Promise.resolve(false);
  if (pushBusy) return Promise.resolve(false);
  if (tableState === "missing" && Date.now() > tableRetryAt) tableState = "unknown";
  pushBusy = true;
  var snap = snapshot();
  var meta = metaSnapOf(snap);
  var userId = authUser.id;
  var tableOk = false, metaOk = false, tableErr = "", metaErr = "";

  var tableStep;
  if (tableState !== "missing") {
    tableStep = sbClient.from(SB_TABLE).upsert(
      { user_id: userId, state: snap, updated_at: new Date().toISOString() },
      { onConflict: "user_id" }
    ).then(function (t) {
      if (t && t.error) { tableErr = markTableMissing(t.error.message || String(t.error.code || "table")); }
      else { tableState = "ok"; tableOk = true; }
    }).catch(function (e) { tableErr = markTableMissing((e && e.message) || String(e)); });
  } else {
    tableErr = "테이블 사용 안 함";
    tableStep = Promise.resolve();
  }

  var payload = {};
  payload[META_KEY] = meta;
  var metaStep = sbClient.auth.updateUser({ data: payload }).then(function (res) {
    if (res && res.error) { metaErr = res.error.message || "updateUser 실패"; return; }
    metaOk = true;
    if (res && res.data && res.data.user) authUser = res.data.user;
  }).catch(function (e) { metaErr = (e && e.message) || String(e); });

  return Promise.all([tableStep, metaStep]).then(function () {
    pushBusy = false;
    if (tableOk || metaOk) {
      if (meta && meta.lite && !tableOk && !liteNudged) {
        liteNudged = true;
        toast("아이디어가 많아져 계정 백업을 요약본으로 저장했어요 — 설정에서 Supabase 테이블을 켜면 전체가 안전하게 저장됩니다", 5200);
      }
      if (state.items.some(function (i) { return i.pending; })) {
        state.items.forEach(function (i) { delete i.pending; });
        pendingCount = 0;
        saveLocal(); render();
      }
      setSyncPill("saved"); syncSettingsState(); return true;
    }
    setSyncPill("error", metaErr || tableErr || "저장 실패");
    syncSettingsState();
    return false;
  });
}

function mergeSnapshots(a, b) {
  a = a || {}; b = b || {};
  var map = {};
  function put(it) {
    if (!it || !it.id) return;
    var prev = map[it.id];
    if (!prev) { map[it.id] = normItem(it); return; }
    var nu = it.upd || 0, pu = prev.upd || 0;
    if (nu > pu) { map[it.id] = normItem(it); return; }
    // 같은 시각이면 원문이 살아 있는 쪽(요약본이 아닌 쪽)을 남긴다
    if (nu === pu && prev.lite && !it.lite) map[it.id] = normItem(it);
  }
  (a.items || []).forEach(put); (b.items || []).forEach(put);
  var del = {};
  [b.deleted || {}, a.deleted || {}].forEach(function (m) {
    for (var k in m) del[k] = Math.max(del[k] || 0, m[k] || 0);
  });
  var items = [];
  for (var id in map) {
    var it = map[id];
    if (del[id] && del[id] >= (it.upd || 0)) continue;
    items.push(it);
  }
  return { v: 1, updatedAt: Math.max(a.updatedAt || 0, b.updatedAt || 0), items: items, deleted: del };
}

function snapDiffers(a, b) {
  a = a || {}; b = b || {};
  var ai = {}, bi = {}, id, k;
  (a.items || []).forEach(function (it) { if (it && it.id) ai[it.id] = it.upd || 0; });
  (b.items || []).forEach(function (it) { if (it && it.id) bi[it.id] = it.upd || 0; });
  for (id in ai) { if (!(id in bi) || ai[id] > bi[id]) return true; }
  for (id in bi) { if (!(id in ai)) return true; }
  var ad = a.deleted || {}, bd = b.deleted || {};
  for (k in ad) { if ((ad[k] || 0) > (bd[k] || 0)) return true; }
  for (k in bd) { if ((bd[k] || 0) > (ad[k] || 0)) return true; }
  return false;
}
function countNewer(a, b) {
  a = a || {}; b = b || {};
  var bi = {}, n = 0;
  (b.items || []).forEach(function (it) { if (it && it.id) bi[it.id] = it.upd || 0; });
  (a.items || []).forEach(function (it) {
    if (it && it.id && (!(it.id in bi) || (it.upd || 0) > bi[it.id])) n++;
  });
  return n;
}

function pullRemote(opts) {
  opts = opts || {};
  if (!sbClient || !authUser) return Promise.resolve({ gained: 0, pushed: false, error: "" });
  if (tableState === "missing" && Date.now() > tableRetryAt) tableState = "unknown";
  lastPullAt = Date.now();
  var tableSnap = null, metaSnap = null, err = "";

  var tableStep;
  if (tableState !== "missing") {
    tableStep = sbClient.from(SB_TABLE).select("state").eq("user_id", authUser.id).maybeSingle().then(function (r) {
      if (r && r.error) { var em = markTableMissing(r.error.message || String(r.error.code || "table")); if (!err) err = em; }
      else { tableState = "ok"; if (r && r.data && r.data.state) tableSnap = r.data.state; }
    }).catch(function (e) { var em2 = markTableMissing((e && e.message) || String(e)); if (!err) err = em2; });
  } else tableStep = Promise.resolve();

  var userStep = sbClient.auth.getUser().then(function (res) {
    if (res && res.error) { if (!err) err = res.error.message || "getUser 실패"; return; }
    var u = res && res.data && res.data.user;
    if (!u) return;
    authUser = u;
    var md = u.user_metadata;
    if (md && md[META_KEY]) metaSnap = md[META_KEY];
  }).catch(function (e) { if (!err) err = (e && e.message) || String(e); });

  return Promise.all([tableStep, userStep]).then(function () {
    if (!metaSnap && authUser && authUser.user_metadata && authUser.user_metadata[META_KEY]) {
      metaSnap = authUser.user_metadata[META_KEY];
    }
    var remote = mergeSnapshots(tableSnap, metaSnap);
    var hasRemote = !!(tableSnap || metaSnap);
    var local = snapshot();
    var merged = mergeSnapshots(local, remote);
    var mergedSnap = snapOf(merged);
    var gained = hasRemote ? countNewer(mergedSnap, local) : 0;
    var removed = hasRemote ? countNewer(local, mergedSnap) : 0;
    var changed = hasRemote && (snapDiffers(mergedSnap, local) || snapDiffers(local, mergedSnap));
    var localAhead = hasRemote ? snapDiffers(mergedSnap, remote) : (local.items.length > 0);

    if (changed) {
      applyState(merged);
      setSyncPill("restored");
      if (!opts.manual) {
        if (gained > 0) toast("☁️ 다른 기기에서 쓴 아이디어 " + gained + "개를 불러왔어요");
        else if (removed > 0) toast("☁️ 다른 기기에서 바꾼 내용을 반영했어요");
      }
    }
    var needPush = localAhead && opts.autopush !== false;
    var pushStep = needPush ? pushRemote() : Promise.resolve(false);
    return pushStep.then(function (ok) {
      if (!needPush) {
        if (!hasRemote && err) setSyncPill("error", err);
        else setSyncPill("saved");
      }
      syncSettingsState();
      return { gained: gained, pushed: !!ok, localAhead: localAhead, error: (!hasRemote && err) ? err : (needPush && !ok ? err : "") };
    });
  });
}

function manualSync() {
  if (!sbClient || !authUser) { toast("로그인하면 폰·노트북이 이어져요"); return; }
  if (tableState === "missing") tableState = "unknown";   // SQL을 방금 실행했다면 다시 시도
  setSyncPill("saving");
  pullRemote({ manual: true, autopush: false }).then(function (info) {
    return pushRemote().then(function (ok) {
      if (ok) {
        setSyncPill("saved");
        toast(info.gained > 0 ? "☁️ 새 아이디어 " + info.gained + "개 불러왔어요" : "☁️ 최신 상태예요");
      } else {
        setSyncPill("error", info.error || "저장 실패");
        toast("⚠️ 동기화가 안 됐어요 — 잠시 뒤 다시 눌러 주세요");
      }
    });
  }).catch(function () {
    setSyncPill("error", "동기화 실패");
    toast("⚠️ 동기화가 안 됐어요 — 잠시 뒤 다시 눌러 주세요");
  });
}

function applyState(next) {
  state = {
    v: 1,
    updatedAt: next.updatedAt || 0,
    items: (next.items || []).map(normItem).filter(Boolean),
    deleted: next.deleted || {}
  };
  saveLocal();
  render();
  if (currentId && !findItem(currentId)) closeDetail();
}

/* ───────────────────────── 7. 렌더링 ───────────────────────── */
function fillSelect(sel, list, current, allLabel) {
  var html = allLabel ? '<option value="">' + esc(allLabel) + "</option>" : "";
  list.forEach(function (v) { html += '<option value="' + esc(v) + '">' + esc(v) + "</option>"; });
  sel.innerHTML = html;
  sel.value = current || "";
}

function devCount(it) {
  var n = 0;
  if ((it.text || it.memo || "").trim()) n++;
  ["problem", "solution", "plan", "hook"].forEach(function (k) { if ((it.stage[k] || "").trim()) n++; });
  return n;
}

function itemHaystack(it) {
  return [it.text, it.memo, it.url, it.stage.brain, it.stage.problem, it.stage.solution, it.stage.plan, it.stage.hook, (it.kw || []).join(" ")].join(" ").toLowerCase();
}

function visibleItems() {
  var q = query.trim().toLowerCase();
  var out = state.items.filter(function (it) {
    if (scope === "star" && !it.star) return false;
    if (scope === "dev" && devCount(it) <= 1) return false;
    if (fType && it.type !== fType) return false;
    if (fDue && it.due !== fDue) return false;
    if (fChannel && it.channel !== fChannel) return false;
    if (q && itemHaystack(it).indexOf(q) === -1) return false;
    return true;
  });
  out.sort(function (a, b) {
    if (!!b.star !== !!a.star) return b.star ? 1 : -1;
    return (b.upd || 0) - (a.upd || 0);
  });
  return out;
}

function cardHtml(it) {
  var d = devCount(it);
  var pct = Math.round(d / 5 * 100);
  var kw = (it.kw && it.kw.length ? it.kw : it.kwAuto) || [];
  var firstLine = (it.text || "").split("\n")[0];
  var host = "";
  if (it.url) {
    try { host = new URL(it.url).hostname.replace(/^www\./, ""); } catch (e) { host = it.url.slice(0, 30); }
  }
  return '<article class="card' + (it.star ? " is-star" : "") + (it.pending ? " is-pending" : "") + '" data-id="' + esc(it.id) + '">'
    + '<div class="card-top">'
    + '<div class="chips">'
    + '<span class="chip ' + (TYPE_CLASS[it.type] || "") + '">' + esc(it.type) + "</span>"
    + '<span class="chip ' + (DUE_CLASS[it.due] || "") + '">' + esc(it.due) + "</span>"
    + '<span class="chip">' + esc(it.channel) + "</span>"
    + "</div>"
    + '<button class="star' + (it.star ? " on" : "") + '" type="button" data-star="' + esc(it.id) + '" aria-label="중요 표시" aria-pressed="' + (it.star ? "true" : "false") + '">'
    + '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.4L12 17.4l-5.8 3 1.1-6.4L2.6 9.4l6.5-.9z"/></svg>'
    + "</button></div>"
    + '<p class="card-text">' + esc(firstLine || it.text || "(빈 아이디어)") + "</p>"
    + (it.url ? '<div class="card-link"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1"/></svg>' + esc(host || "링크") + "</div>" : "")
    + (kw.length ? '<div class="kw-peek"><b>' + esc(kw.slice(0, 3).join(" · ")) + "</b></div>" : "")
    + '<div class="card-foot"><span class="prog' + (d >= 5 ? " done" : "") + '">디벨롭 ' + d + "/5</span>"
    + '<div class="bar"><i style="width:' + pct + '%"></i></div>'
    + '<span class="when">' + esc(nowLabel(it.upd || it.createdAt)) + "</span></div>"
    + "</article>";
}

function render() { renderList(); renderSummary(); renderHead(); if (currentId) renderDetailMeta(); }

function renderHead() {
  var c = state.items.length;
  $("headCount").textContent = c ? c + "개" : "비어 있음";
}

function renderSummary() {
  var list = visibleItems();
  var star = state.items.filter(function (i) { return i.star; }).length;
  var soon = state.items.filter(function (i) { return i.due === "1일 내" || i.due === "3일 내"; }).length;
  var done = state.items.filter(function (i) { return devCount(i) >= 5; }).length;
  var bits = list.length ? ["<b>" + list.length + "</b>개 보는 중"] : ["아직 <b>0</b>개"];
  if (star) bits.push("⭐ " + star);
  if (soon) bits.push("급한 기한 " + soon);
  if (done) bits.push("기획 완료 " + done);
  $("summary").innerHTML = bits.join('<span class="dot"></span>');
}

function renderList() {
  var list = visibleItems();
  var grid = $("grid"), empty = $("emptyState");
  if (!list.length) {
    grid.innerHTML = "";
    empty.hidden = false;
    var noData = state.items.length === 0;
    $("emptyTitle").textContent = noData ? "아직 아이디어가 없어요" : "조건에 맞는 아이디어가 없어요";
    $("emptyDesc").innerHTML = noData
      ? "샤워하다 떠오른 생각, 인스타에서 본 레퍼런스, 그냥 한 줄 던져 두세요.<br>유형·기한·채널은 알아서 붙습니다."
      : "필터를 풀거나 검색어를 지워 보세요.";
    $("emptyEx").hidden = !noData;
    return;
  }
  empty.hidden = true;
  grid.innerHTML = list.map(cardHtml).join("");
}

/* ───────────────────────── 8. 상세 모달 ───────────────────────── */
var STEP_ORDER = ["1", "2", "3", "4", "5", "kw"];

function openDetail(id) {
  var it = findItem(id);
  if (!it) return;
  currentId = id;
  currentStep = "1";
  kwSel = {};
  fillDetail(it);
  $("detailModal").classList.add("open");
  lockScroll(true);
  showStep("1");
  var b = $("dtBody"); if (b) b.scrollTop = 0;
}

function closeDetail() {
  $("detailModal").classList.remove("open");
  currentId = null;
  lockScroll(false);
}

function fillDetail(it) {
  $("dtTitle").textContent = (it.text || "").split("\n")[0] || "아이디어";
  $("fOrig").value = it.text || "";
  $("fUrl").value = it.url || "";
  $("fBrain").value = it.stage.brain || "";
  $("fProblem").value = it.stage.problem || "";
  $("fSolution").value = it.stage.solution || "";
  $("fPlan").value = it.stage.plan || "";
  $("fHook").value = it.stage.hook || "";
  fillSelect($("dtType"), TYPES, it.type);
  fillSelect($("dtDue"), DUES, it.due);
  fillSelect($("dtChannel"), CHANNELS, it.channel);
  $("dtStar").classList.toggle("on", !!it.star);
  $("dtStar").style.color = it.star ? "var(--star)" : "var(--sub)";
  $("dtStar").setAttribute("aria-pressed", it.star ? "true" : "false");
  updateCounts();
  renderHook();
  renderKw();
  renderBench();
  renderDetailMeta();
}

function renderDetailMeta() {
  var it = findItem(currentId);
  if (!it) return;
  var d = devCount(it);
  $("dtMeta").textContent = nowLabel(it.upd || it.createdAt) + " · 디벨롭 " + d + "/5" + (it.url ? " · 링크 있음" : "");
  $("dtStar").classList.toggle("on", !!it.star);
  $("dtStar").style.color = it.star ? "var(--star)" : "var(--sub)";
  $("dtStar").setAttribute("aria-pressed", it.star ? "true" : "false");
  document.querySelectorAll("#dtSteps button").forEach(function (b) {
    var k = b.dataset.step;
    var filled = k === "1" ? !!((it.text || it.memo || "").trim())
      : k === "kw" ? !!(it.kw.length || it.bench.length)
        : !!(it.stage[({ "2": "problem", "3": "solution", "4": "plan", "5": "hook" })[k]] || "").trim();
    b.classList.toggle("filled", filled);
  });
}

function updateCounts() {
  var map = { cOrig: "fOrig", cBrain: "fBrain", cProblem: "fProblem", cSolution: "fSolution", cPlan: "fPlan", cHook: "fHook" };
  for (var k in map) {
    var el = $(k), src = $(map[k]);
    if (el && src) el.textContent = Array.from(src.value).length + "자";
  }
}

function showStep(step) {
  currentStep = step;
  document.querySelectorAll("#dtBody section[data-panel]").forEach(function (s) {
    s.hidden = s.dataset.panel !== step;
  });
  document.querySelectorAll("#dtSteps button").forEach(function (b) {
    b.classList.toggle("on", b.dataset.step === step);
  });
  var i = STEP_ORDER.indexOf(step);
  var labels = { "1": "브레인스토밍", "2": "타겟 문제 인식", "3": "해결책", "4": "최종 기획본", "5": "초반 3초 점검", "kw": "키워드·벤치마크" };
  $("dtStepInfo").textContent = (i + 1) + "/" + STEP_ORDER.length + " · " + labels[step];
  $("dtPrev").disabled = i === 0;
  $("dtPrev").style.opacity = i === 0 ? ".4" : "1";
  $("dtNext").textContent = i === STEP_ORDER.length - 1 ? "완료" : "다음 →";
  if (step === "kw") { renderKw(); renderBench(); renderYtState(); }
  if (step === "5") renderHook();
  $("dtBody").scrollTop = 0;
}

var FIELD_MAP = { fOrig: "text", fUrl: "url", fBrain: "stage.brain", fProblem: "stage.problem", fSolution: "stage.solution", fPlan: "stage.plan", fHook: "stage.hook" };

function applyField(id, val) {
  var it = findItem(currentId);
  if (!it) return;
  var path = FIELD_MAP[id];
  if (path === "stage.brain") it.stage.brain = val;
  else if (path.indexOf("stage.") === 0) it.stage[path.slice(6)] = val;
  else it[path] = val;
  it.upd = Date.now();
  if (id === "fOrig") $("dtTitle").textContent = (val || "").split("\n")[0] || "아이디어";
  if (!it.kwEdited) {
    it.kwAuto = extractKeywords([it.text, it.stage.brain, it.stage.problem, it.stage.solution, it.stage.plan, it.stage.hook].join("\n"));
    it.kw = it.kwAuto.slice();
    if (currentStep === "kw") renderKw();
  }
  updateCounts();
  renderHook();
  renderDetailMeta();
  renderList(); renderSummary(); renderHead();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 320);
}

function flashSaved() {
  var el = $("dtSaved");
  if (!el) return;
  el.hidden = false;
  setTimeout(function () { el.hidden = true; }, 1200);
}

function renderHook() {
  var it = findItem(currentId);
  if (!it) return;
  var r = hookReport(it.stage.hook);
  var sc = $("hookScore");
  sc.className = "hook-score" + (r.score >= 80 ? " good" : r.score >= 50 ? " mid" : (r.len ? " bad" : ""));
  $("hookNum").textContent = r.score;
  var meter = $("hookMeter");
  meter.style.width = r.score + "%";
  meter.style.background = r.score >= 80 ? "var(--ok)" : r.score >= 50 ? "var(--star)" : "var(--warn)";
  $("hookVerdict").textContent = r.verdict;
  var html = "";
  r.checks.forEach(function (c) {
    html += '<div class="check ' + (c.ok ? "ok" : "no") + '"><span class="mk">' + (c.ok ? "✓" : "!") + "</span>"
      + '<span class="txt"><b>' + esc(c.label) + "</b><span>" + esc(c.tip) + "</span></span></div>";
  });
  $("hookChecks").innerHTML = html;
  $("cHook").textContent = r.len + "자";
}

/* ── 키워드 ── */
function renderKw() {
  var it = findItem(currentId);
  if (!it) return;
  var list = it.kw.length ? it.kw : it.kwAuto;
  var box = $("kwChips");
  if (!list.length) {
    box.innerHTML = '<div class="kw-empty">아직 키워드가 없어요 — 위 단계에 글을 쓰거나 아래에서 직접 추가하세요. (예: 시간 관리법)</div>';
    return;
  }
  box.innerHTML = list.map(function (k) {
    var on = !!kwSel[k];
    return '<span class="kw-chip' + (on ? " pick" : "") + '" data-kw="' + esc(k) + '">'
      + esc(k)
      + '<button type="button" data-kwdel="' + esc(k) + '" aria-label="' + esc(k) + ' 삭제">✕</button></span>';
  }).join("");
}

function selectedKeywords() {
  var it = findItem(currentId);
  if (!it) return [];
  var picked = Object.keys(kwSel).filter(function (k) { return kwSel[k]; });
  if (picked.length) return picked;
  var list = it.kw.length ? it.kw : it.kwAuto;
  return list.slice(0, 2);
}

/* ── 벤치마크 ── */
function renderBench() {
  var it = findItem(currentId);
  if (!it) return;
  var box = $("benchList");
  if (!it.bench.length) {
    box.innerHTML = '<div class="kw-empty">담아둔 벤치마크가 없어요. 위에서 유튜브 영상을 담거나 URL을 붙여넣어 보세요.</div>';
    return;
  }
  box.innerHTML = it.bench.map(function (b) {
    return '<div class="bench" data-bench="' + esc(b.id) + '">'
      + '<div class="row"><span class="nm">' + esc(b.title || b.url) + "</span>"
      + '<a class="btn-line" style="height:24px; display:inline-flex; align-items:center; padding:0 8px; font-size:11.5px; text-decoration:none" href="' + esc(b.url) + '" target="_blank" rel="noopener">열기</a>'
      + '<button class="del" type="button" data-benchdel="' + esc(b.id) + '" aria-label="삭제">✕</button></div>'
      + '<a class="url" href="' + esc(b.url) + '" target="_blank" rel="noopener">' + esc(b.url) + "</a>"
      + (b.views ? '<div class="yt-note" style="margin-top:2px">조회수 ' + esc(fmtViews(b.views)) + "</div>" : "")
      + '<textarea data-benchmemo="' + esc(b.id) + '" placeholder="초반 3초 구조 메모 — 어떤 말로 시작하나, 화면은, 자막은">' + esc(b.memo) + "</textarea>"
      + "</div>";
  }).join("");
}

function renderYtState() {
  var key = getYtKey();
  $("ytKeyState").textContent = key
    ? "키 저장됨 (이 기기) — '⬇ 이 페이지에서 TOP 10 불러오기'를 쓸 수 있어요."
    : "키 없이도 조회수순 검색 링크는 열립니다. 키를 넣으면 페이지 안에서 TOP 10을 봅니다.";
  $("ytKeyInput").value = key ? "••••••••••••" : "";
  $("ytKeyInput").dataset.saved = key ? "1" : "";
}

function getYtKey() {
  try { return localStorage.getItem(YTKEY_LS) || ""; } catch (e) { return ""; }
}
function setYtKey(v) {
  try { if (v) localStorage.setItem(YTKEY_LS, v); else localStorage.removeItem(YTKEY_LS); } catch (e) {}
  renderYtState();
}

/* ── 유튜브 ── */
function ytSearchUrl(q, kind) {
  var base = "https://www.youtube.com/results?search_query=" + encodeURIComponent(q);
  return base + (kind === "shorts" ? "&sp=EgIQCQ%3D%3D" : "&sp=CAMSAhAB");
}
function currentKeywordQuery() {
  return selectedKeywords().join(" ").trim();
}
function openYt(kind) {
  var q = currentKeywordQuery();
  if (!q) { toast("키워드를 먼저 골라 주세요"); return; }
  window.open(ytSearchUrl(q, kind), "_blank", "noopener");
}

function ytApiSearch(q) {
  var key = getYtKey();
  if (!key) { toast("설정에서 유튜브 API 키를 먼저 넣어 주세요"); return; }
  var box = $("ytResults");
  box.innerHTML = '<div class="kw-empty">불러오는 중…</div>';
  var sUrl = "https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&order=viewCount&maxResults=10&regionCode=KR&q="
    + encodeURIComponent(q) + "&key=" + encodeURIComponent(key);
  fetch(sUrl).then(function (r) {
    return r.json().then(function (j) { return { ok: r.ok, j: j }; });
  }).then(function (res) {
    if (!res.ok) {
      var m = (res.j && res.j.error && res.j.error.message) || "유튜브 응답 오류";
      box.innerHTML = '<div class="kw-empty">불러오지 못했어요 — ' + esc(m) + "</div>";
      return;
    }
    var ids = (res.j.items || []).map(function (i) { return i.id && i.id.videoId; }).filter(Boolean);
    if (!ids.length) { box.innerHTML = '<div class="kw-empty">결과가 없어요. 키워드를 바꿔 보세요.</div>'; return; }
    var vUrl = "https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id=" + ids.join(",") + "&key=" + encodeURIComponent(key);
    return fetch(vUrl).then(function (r2) { return r2.json(); }).then(function (v) {
      var items = (v.items || []).slice().sort(function (a, b) {
        return Number(b.statistics.viewCount || 0) - Number(a.statistics.viewCount || 0);
      });
      if (!items.length) { box.innerHTML = '<div class="kw-empty">결과가 없어요.</div>'; return; }
      box.innerHTML = items.map(function (v2) {
        var th = (v2.snippet.thumbnails && (v2.snippet.thumbnails.medium || v2.snippet.thumbnails.default) || {}).url || "";
        var views = Number(v2.statistics.viewCount || 0);
        return '<div class="yt-item" data-vid="' + esc(v2.id) + '">'
          + (th ? '<img src="' + esc(th) + '" alt="" loading="lazy">' : "")
          + '<div class="m"><div class="t">' + esc(v2.snippet.title) + "</div>"
          + '<div class="s"><b>조회 ' + esc(fmtViews(views)) + "</b> · " + esc(v2.snippet.channelTitle) + " · " + esc(String(v2.snippet.publishedAt || "").slice(0, 10)) + "</div>"
          + '<div class="s">https://www.youtube.com/watch?v=' + esc(v2.id) + "</div></div>"
          + '<button class="add" type="button" data-addvid="' + esc(v2.id) + '" data-vtitle="' + esc(v2.snippet.title) + '" data-vviews="' + views + '">담기</button>'
          + "</div>";
      }).join("");
    });
  }).catch(function (e) {
    box.innerHTML = '<div class="kw-empty">불러오지 못했어요 — ' + esc((e && e.message) || "네트워크") + "</div>";
  });
}

function addBench(url, title, views) {
  var it = findItem(currentId);
  if (!it || !url) return;
  it.bench.push({ id: uid(), url: url, title: title || url, views: views || 0, memo: "" });
  it.upd = Date.now();
  renderBench(); renderDetailMeta();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 200);
  toast("벤치마크에 담았어요");
}

/* ───────────────────────── 9. 설정 ───────────────────────── */
function openSettings() {
  renderYtState();
  syncSettingsState();
  $("settingsModal").classList.add("open");
  lockScroll(true);
}
function closeSettings() { $("settingsModal").classList.remove("open"); lockScroll(false); }

function syncSettingsState() {
  var el = $("setSyncWho");
  if (!el) return;
  if (authUser) {
    el.textContent = (authUser.email || "로그인됨") + " · " + (tableState === "ok" ? "테이블+계정 저장" : "계정 백업 저장");
  } else {
    el.textContent = "로그인 전 — 이 기기에만 저장";
  }
  var a = $("setAuthBtn");
  if (a) a.textContent = authUser ? "계정 보기" : "로그인 / 계정";
}

function lockScroll(on) {
  var any = document.querySelector(".modal.open");
  document.documentElement.style.overflow = (on || any) ? "hidden" : "";
  document.body.style.overflow = (on || any) ? "hidden" : "";
}

/* ───────────────────────── 10. 로그인 ───────────────────────── */
function humanizeAuthError(m) {
  m = String(m || "");
  if (/invalid login credentials/i.test(m)) return "이메일 또는 비밀번호가 맞지 않아요. 처음이라면 '회원가입'을 눌러 주세요.";
  if (/email not confirmed/i.test(m)) return "인증 메일을 먼저 확인해 주세요. 메일함(스팸함 포함)을 보고 다시 로그인해 주세요.";
  if (/already registered|already been registered|user already/i.test(m)) return "이미 가입된 이메일이에요. '로그인'으로 들어와 주세요.";
  if (/password/i.test(m) && /(6|least|short)/i.test(m)) return "비밀번호는 6자 이상으로 정해 주세요.";
  if (/provider is not enabled|unsupported provider/i.test(m)) return "이 로그인 방식은 서버에서 아직 켜지지 않았어요. 이메일로 로그인하거나, 잠시 뒤 다시 시도해 주세요.";
  if (/rate limit|too many/i.test(m)) return "요청이 너무 많았어요. 1~2분 뒤에 다시 시도해 주세요.";
  if (/failed to fetch|network/i.test(m)) return "네트워크 연결을 확인하고 다시 시도해 주세요.";
  return m || "잠시 후 다시 시도해 주세요.";
}
function setAuthMode(m) {
  authMode = m;
  document.querySelectorAll(".authtabs button").forEach(function (b) {
    b.classList.toggle("on", b.dataset.auth === m);
  });
  $("authSubmit").textContent = m === "signup" ? "회원가입하기" : "로그인";
  msg("");
}
function msg(t, ok) {
  var el = $("authMsg");
  el.textContent = t || "";
  el.className = "auth-msg" + (ok ? " ok" : "");
}
function renderAuth() {
  var forms = $("authForms"), acc = $("authAccount"), btn = $("authBtn");
  if (authUser) {
    forms.style.display = "none";
    acc.style.display = "block";
    $("accountEmail").textContent = authUser.email || authUser.id;
    $("accountState").textContent = tableState === "ok" ? "☁️ 테이블+계정에 저장 중" : "☁️ 계정에 저장 중";
    btn.textContent = "☁️ 내 계정";
    btn.className = "btn-ghost";
  } else {
    forms.style.display = "block";
    acc.style.display = "none";
    btn.textContent = "로그인";
  }
  renderHead();
  syncSettingsState();
}
function openAuth(mode) {
  setAuthMode(mode || "login");
  $("authModal").classList.add("open");
  lockScroll(true);
  setTimeout(function () { var e = $("authEmail"); if (e) e.focus(); }, 200);
}
function closeAuth() { $("authModal").classList.remove("open"); lockScroll(false); }

function signInKakao() { signInOAuth("kakao", $("kakaoBtn"), "카카오로 1초 시작"); }
function signInGoogle() { signInOAuth("google", $("googleBtn"), "구글로 시작"); }

/* 로그인 화면으로 넘어갔다가 돌아올 주소 — 지금 열린 origin+pathname
   (배포 도메인이면 https://achiever2520.github.io/content-inbox/) */
function oauthRedirect() {
  var path = location.pathname.replace(/index\.html$/, "");
  if (!/\/$/.test(path)) path += "/";
  var host = location.hostname;
  if (host === "achiever2520.github.io") return location.origin + path;
  if (location.protocol === "https:") return location.origin + path;
  return VIEW_BASE;
}

function signInOAuth(provider, btn, labelText) {
  var label = btn.querySelector("span:last-child");
  var busy = provider === "kakao" ? "카카오로 이동 중…" : "구글로 이동 중…";
  if (!sbClient) {
    msg("지금은 로그인 서버에 연결할 수 없어요. 이 기기에는 그대로 저장됩니다."); return;
  }
  msg("");
  btn.disabled = true;
  label.textContent = busy;
  function restore() { btn.disabled = false; label.textContent = labelText; }
  try {
    sbClient.auth.signInWithOAuth({
      provider: provider,
      options: { redirectTo: oauthRedirect(), queryParams: provider === "google" ? { prompt: "select_account" } : {} }
    }).then(function (res) {
      if (res && res.error) { restore(); msg(humanizeAuthError(res.error.message)); }
    }).catch(function (err) { restore(); msg(humanizeAuthError(err && err.message)); });
  } catch (e) { restore(); msg(humanizeAuthError(e && e.message)); }
}
function handleOAuthReturn() {
  var h = location.hash || "";
  if (!h || h.indexOf("error") === -1) return;
  var p;
  try { p = new URLSearchParams(h.replace(/^#/, "")); } catch (e) { return; }
  var desc = p.get("error_description") || p.get("error") || "";
  if (!desc) return;
  try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
  setTimeout(function () {
    openAuth("login");
    msg(/access_denied|cancel|denied/i.test(desc)
      ? "카카오 로그인을 취소했어요. 다시 눌러도 되고, 이메일로 로그인해도 돼요."
      : humanizeAuthError(desc));
  }, 250);
}

/* ───────────────────────── 11. 토스트 ───────────────────────── */
var toastTimer = null;
function toast(t) {
  var el = $("toast");
  el.classList.remove("act");
  el.textContent = t;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { el.classList.remove("show"); }, 2000);
}
function toastAction(t, label, fn, ms) {
  var el = $("toast");
  el.className = "toast show act";
  el.innerHTML = "<span>" + esc(t) + "</span>";
  var b = document.createElement("button");
  b.type = "button"; b.textContent = label;
  b.addEventListener("click", function () {
    clearTimeout(toastTimer);
    el.classList.remove("show", "act");
    fn();
  });
  el.appendChild(b);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { el.classList.remove("show", "act"); }, ms || 6000);
}

/* ───────────────────────── 12. 아이디어 추가/삭제 ───────────────────────── */
function addIdea(text, url, opts) {
  opts = opts || {};
  text = String(text || "").trim();
  url = String(url || "").trim();
  if (!text && !url) return null;
  var cls = classify(text, url);
  var it = normItem({
    id: uid(),
    text: text || url,
    url: url,
    type: opts.type || cls.type,
    due: opts.due || cls.due,
    channel: opts.channel || cls.channel,
    star: opts.star != null ? !!opts.star : cls.star,
    stage: blankStage(),
    kw: [],
    kwAuto: [],
    bench: [],
    createdAt: Date.now(),
    upd: Date.now()
  });
  it.kwAuto = extractKeywords([it.text].join("\n"));
  it.kw = it.kwAuto.slice();
  if (!authUser) { it.pending = 1; pendingCount++; }
  state.items.unshift(it);
  maybeSync();
  render();
  return it;
}

function deleteIdea(id) {
  var it = findItem(id);
  if (!it) return;
  var backup = JSON.parse(JSON.stringify(it));
  state.items = state.items.filter(function (i) { return i.id !== id; });
  state.deleted[id] = Date.now();
  if (currentId === id) closeDetail();
  maybeSync();
  render();
  toastAction("삭제했어요", "되돌리기", function () {
    delete state.deleted[id];
    var restored = normItem(backup);
    restored.upd = Date.now();
    state.items.unshift(restored);
    maybeSync();
    render();
    toast("되살렸어요");
  });
}

function toggleStar(id) {
  var it = findItem(id);
  if (!it) return;
  it.star = !it.star;
  it.upd = Date.now();
  maybeSync();
  render();
  if (currentId === id) renderDetailMeta();
  toast(it.star ? "⭐ 중요로 표시했어요" : "중요 표시를 풀었어요");
}

/* ───────────────────────── 13. quick_add ───────────────────────── */
function handleQuickAdd() {
  var p = new URLSearchParams(location.search);
  if (p.get("write") === "1") {
    setTimeout(function () { $("composerInput").focus(); }, 300);
  }
  if (p.get("quick_add") !== "1") return;
  var url = p.get("url") || p.get("u") || "";
  var memo = p.get("memo") || p.get("text") || p.get("m") || "";
  var title = p.get("title") || "";
  var text = (memo || title || "").trim();
  if (!url && !text) {
    setTimeout(function () {
      toast("붙여넣고 Enter를 누르면 1초에 담깁니다");
      $("composerInput").focus();
    }, 300);
    stripQuery();
    return;
  }
  if (!text) {
    var host = "";
    try { host = new URL(url).hostname.replace(/^www\./, ""); } catch (e) {}
    text = (host ? host + " 레퍼런스" : "레퍼런스") + (url.indexOf("instagram") !== -1 ? " (인스타)" : "");
  }
  var it = addIdea(text, url);
  stripQuery();
  if (!it) return;
  if (authUser) toast("📲 인박스에 담았어요 — " + it.channel + " · " + it.type);
  else {
    toast("📲 이 기기에 담았어요 — 로그인하면 폰·노트북에 이어집니다");
    setTimeout(function () { openAuth("login"); msg("로그인하면 방금 담은 링크도 계정에 올라가요.", true); }, 600);
  }
}
function stripQuery() {
  try { history.replaceState(null, "", location.pathname); } catch (e) {}
  var h = location.hash || "";
  if (h && h.indexOf("access_token") === -1 && h.indexOf("error") === -1) {
    try { history.replaceState(null, "", location.pathname); } catch (e) {}
  }
}

/* ───────────────────────── 14. 백업 ───────────────────────── */
function exportJson() {
  var snap = snapshot();
  snap.exportedAt = new Date().toISOString();
  var blob = new Blob([JSON.stringify(snap, null, 2)], { type: "application/json" });
  var a = document.createElement("a");
  var d = new Date();
  a.href = URL.createObjectURL(blob);
  a.download = "content-inbox-" + d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0") + ".json";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  toast("백업 파일을 내려받았어요");
}

function importJson(file) {
  var reader = new FileReader();
  reader.onload = function () {
    var data = safeParse(reader.result, null);
    if (!data || !Array.isArray(data.items)) { toast("이 파일은 콘텐츠 인박스 백업이 아니에요"); return; }
    var merged = mergeSnapshots(snapshot(), data);
    applyState(merged);
    maybeSync();
    toast("불러왔어요 — 아이디어 " + state.items.length + "개");
  };
  reader.readAsText(file);
}

function wipeAll() {
  if (!window.confirm("이 기기와 계정의 아이디어를 모두 지웁니다. 되돌릴 수 없어요. 계속할까요?")) return;
  var now = Date.now();
  state.items.forEach(function (it) { state.deleted[it.id] = now; });
  state.items = [];
  closeDetail();
  maybeSync();
  render();
  toast("모두 지웠어요");
}

/* ───────────────────────── 15. 이벤트 연결 ───────────────────────── */
function initComposer() {
  fillSelect($("pvType"), TYPES, "정보 전달형");
  fillSelect($("pvDue"), DUES, "1주일 내");
  fillSelect($("pvChannel"), CHANNELS, "스레드");
  $("pvType").classList.add("type");
  var touched = { type: false, due: false, channel: false, star: false };

  function refresh() {
    var cls = classify($("composerInput").value, "");
    if (!touched.type) $("pvType").value = cls.type;
    if (!touched.due) $("pvDue").value = cls.due;
    if (!touched.channel) $("pvChannel").value = cls.channel;
    if (!touched.star && cls.star) { $("pvStar").classList.add("on"); $("pvStar").setAttribute("aria-pressed", "true"); }
    else if (!touched.star && !cls.star) { $("pvStar").classList.remove("on"); $("pvStar").setAttribute("aria-pressed", "false"); }
  }
  var ta = $("composerInput");
  ta.addEventListener("input", function () {
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, window.innerHeight * 0.42) + "px";
    refresh();
  });
  ["pvType", "pvDue", "pvChannel"].forEach(function (id) {
    $(id).addEventListener("change", function () {
      touched[id === "pvType" ? "type" : id === "pvDue" ? "due" : "channel"] = true;
    });
  });
  $("pvStar").addEventListener("click", function () {
    touched.star = true;
    var on = !this.classList.contains("on");
    this.classList.toggle("on", on);
    this.setAttribute("aria-pressed", on ? "true" : "false");
  });
  ta.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); submitComposer(); }
  });
  $("addBtn").addEventListener("click", submitComposer);

  function submitComposer() {
    var v = ta.value.trim();
    if (!v) { ta.focus(); return; }
    // 본문에 URL만 있으면 링크로 분리
    var url = "";
    var m = v.match(/https?:\/\/[^\s]+/);
    if (m && m[0].length > 12) url = m[0];
    var it = addIdea(v, url, {
      type: $("pvType").value, due: $("pvDue").value, channel: $("pvChannel").value,
      star: $("pvStar").classList.contains("on")
    });
    ta.value = ""; ta.style.height = "auto";
    touched = { type: false, due: false, channel: false, star: false };
    refresh();
    if (it) {
      toast("인박스에 담았어요 · " + it.type + " · " + it.due + " · " + it.channel);
      if (!authUser && pendingCount === 1) setTimeout(function () { toast("로그인하면 폰·노트북이 이어져요"); }, 2100);
    }
    ta.focus();
  }

  document.querySelectorAll("#emptyEx button").forEach(function (b) {
    b.addEventListener("click", function () {
      ta.value = b.dataset.ex;
      ta.focus();
      refresh();
    });
  });
}

function initFilters() {
  fillSelect($("fType"), TYPES, "", "유형 전체");
  fillSelect($("fDue"), DUES, "", "기한 전체");
  fillSelect($("fChannel"), CHANNELS, "", "채널 전체");
  $("fType").addEventListener("change", function () { fType = this.value; renderList(); renderSummary(); });
  $("fDue").addEventListener("change", function () { fDue = this.value; renderList(); renderSummary(); });
  $("fChannel").addEventListener("change", function () { fChannel = this.value; renderList(); renderSummary(); });
  $("fSearch").addEventListener("input", function () { query = this.value; renderList(); renderSummary(); });
  document.querySelectorAll("#scopeSeg button").forEach(function (b) {
    b.addEventListener("click", function () {
      scope = b.dataset.scope;
      document.querySelectorAll("#scopeSeg button").forEach(function (x) {
        x.classList.toggle("on", x === b);
        x.setAttribute("aria-selected", x === b ? "true" : "false");
      });
      renderList(); renderSummary();
    });
  });
}

function initGrid() {
  $("grid").addEventListener("click", function (e) {
    var star = e.target.closest("[data-star]");
    if (star) { e.stopPropagation(); toggleStar(star.dataset.star); return; }
    var card = e.target.closest(".card");
    if (card) openDetail(card.dataset.id);
  });
}

function initDetail() {
  $("dtClose").addEventListener("click", closeDetail);
  $("dtPrev").addEventListener("click", function () {
    var i = STEP_ORDER.indexOf(currentStep);
    if (i > 0) showStep(STEP_ORDER[i - 1]);
  });
  $("dtNext").addEventListener("click", function () {
    var i = STEP_ORDER.indexOf(currentStep);
    if (i < STEP_ORDER.length - 1) showStep(STEP_ORDER[i + 1]);
    else { maybeSync(); closeDetail(); toast("저장했어요 — 다음에 이어서 하면 됩니다"); }
  });
  document.querySelectorAll("#dtSteps button").forEach(function (b) {
    b.addEventListener("click", function () { showStep(b.dataset.step); });
  });
  Object.keys(FIELD_MAP).forEach(function (id) {
    var el = $(id);
    if (!el) return;
    el.addEventListener("input", function () { applyField(id, el.value); });
  });
  ["dtType", "dtDue", "dtChannel"].forEach(function (id) {
    $(id).addEventListener("change", function () {
      var it = findItem(currentId);
      if (!it) return;
      if (id === "dtType") it.type = this.value;
      if (id === "dtDue") it.due = this.value;
      if (id === "dtChannel") it.channel = this.value;
      it.upd = Date.now();
      maybeSync();
      render();
    });
  });
  $("dtStar").addEventListener("click", function () { toggleStar(currentId); });
  $("dtCopy").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    var txt = [it.stage.plan || it.stage.brain || it.text, it.stage.hook ? "\n\n[3초 훅] " + it.stage.hook : ""].join("");
    copyText(txt.trim());
    toast("기획본을 복사했어요");
  });
  $("dtDelete").addEventListener("click", function () { deleteIdea(currentId); });

  // 키워드
  $("kwChips").addEventListener("click", function (e) {
    var del = e.target.closest("[data-kwdel]");
    var it = findItem(currentId);
    if (!it) return;
    if (del) {
      var k = del.dataset.kwdel;
      it.kw = (it.kw.length ? it.kw : it.kwAuto).filter(function (x) { return x !== k; });
      it.kwAuto = it.kwAuto.filter(function (x) { return x !== k; });
      it.kwEdited = true;
      delete kwSel[k];
      it.upd = Date.now();
      renderKw(); renderDetailMeta(); maybeSync();
      return;
    }
    var chip = e.target.closest("[data-kw]");
    if (chip) {
      var key = chip.dataset.kw;
      kwSel[key] = !kwSel[key];
      renderKw();
      updateYtNote();
    }
  });
  function addKeyword() {
    var it = findItem(currentId);
    if (!it) return;
    var v = $("kwInput").value.trim().replace(/^#/, "");
    if (!v) return;
    var list = it.kw.length ? it.kw : it.kwAuto.slice();
    if (list.indexOf(v) === -1) list.push(v);
    it.kw = list; it.kwEdited = true; it.upd = Date.now();
    $("kwInput").value = "";
    renderKw(); renderDetailMeta(); maybeSync();
  }
  $("kwAdd").addEventListener("click", addKeyword);
  $("kwInput").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); addKeyword(); }
  });
  $("kwReextract").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    it.kwEdited = false;
    it.kwAuto = extractKeywords([it.text, it.stage.brain, it.stage.problem, it.stage.solution, it.stage.plan, it.stage.hook].join("\n"));
    it.kw = it.kwAuto.slice();
    it.upd = Date.now();
    kwSel = {};
    renderKw(); renderDetailMeta(); maybeSync();
    toast("키워드를 다시 뽑았어요 — " + (it.kw.length ? it.kw.slice(0, 4).join(", ") : "키워드가 없어요"));
  });

  // 유튜브
  $("ytSearchBtn").addEventListener("click", function () { openYt("views"); });
  $("ytShortsBtn").addEventListener("click", function () { openYt("shorts"); });
  $("ytApiBtn").addEventListener("click", function () {
    var q = currentKeywordQuery();
    if (!q) { toast("키워드를 먼저 골라 주세요"); return; }
    ytApiSearch(q);
  });
  $("ytResults").addEventListener("click", function (e) {
    var b = e.target.closest("[data-addvid]");
    if (!b) return;
    addBench("https://www.youtube.com/watch?v=" + b.dataset.addvid, b.dataset.vtitle, Number(b.dataset.vviews));
  });

  // 벤치마크
  $("benchAdd").addEventListener("click", function () {
    var v = $("benchUrl").value.trim();
    if (!/^https?:\/\//.test(v)) { toast("http로 시작하는 URL을 넣어 주세요"); return; }
    addBench(v, v, 0);
    $("benchUrl").value = "";
  });
  $("benchList").addEventListener("click", function (e) {
    var del = e.target.closest("[data-benchdel]");
    if (!del) return;
    var it = findItem(currentId);
    if (!it) return;
    it.bench = it.bench.filter(function (b) { return b.id !== del.dataset.benchdel; });
    it.upd = Date.now();
    renderBench(); renderDetailMeta(); maybeSync();
  });
  $("benchList").addEventListener("input", function (e) {
    var ta = e.target.closest("[data-benchmemo]");
    if (!ta) return;
    var it = findItem(currentId);
    if (!it) return;
    var b = it.bench.filter(function (x) { return x.id === ta.dataset.benchmemo; })[0];
    if (!b) return;
    b.memo = ta.value;
    it.upd = Date.now();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 350);
  });

  function updateYtNote() {
    var q = currentKeywordQuery();
    $("ytNote").textContent = q
      ? "선택: " + q + " — 조회수순 / Shorts 조회수순으로 바로 열립니다."
      : "키워드를 누르면 그 키워드로 바로 검색할 수 있어요. 여러 개를 누르면 조합 검색이 됩니다.";
  }
  window.__ciUpdateYtNote = updateYtNote;
}

function copyText(t) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(t).catch(function () {});
  } else {
    var ta = document.createElement("textarea");
    ta.value = t; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    ta.remove();
  }
}

function initSettings() {
  $("settingsBtn").addEventListener("click", openSettings);
  $("setClose").addEventListener("click", closeSettings);
  $("setSyncNow").addEventListener("click", manualSync);
  $("setAuthBtn").addEventListener("click", function () {
    closeSettings();
    if (authUser) { $("authModal").classList.add("open"); lockScroll(true); }
    else openAuth("login");
  });
  $("sqlCopy").addEventListener("click", function () {
    copyText($("sqlBox").textContent);
    toast("SQL을 복사했어요 — Supabase SQL Editor에 붙여넣고 실행하세요");
  });
  $("copyShortcut").addEventListener("click", function () {
    copyText("https://achiever2520.github.io/content-inbox/?quick_add=1&url=[공유된 URL]&memo=[공유된 텍스트]");
    toast("주소를 복사했어요");
  });
  $("ytKeySave").addEventListener("click", function () {
    var v = $("ytKeyInput").value.trim();
    if (!v || v.indexOf("•") === 0) { toast("키를 입력해 주세요"); return; }
    setYtKey(v);
    toast("이 기기에만 저장했어요");
  });
  $("ytKeyClear").addEventListener("click", function () { setYtKey(""); toast("키를 지웠어요"); });
  $("exportBtn").addEventListener("click", exportJson);
  $("importBtn").addEventListener("click", function () { $("importInput").click(); });
  $("importInput").addEventListener("change", function () {
    if (this.files && this.files[0]) importJson(this.files[0]);
    this.value = "";
  });
  $("wipeBtn").addEventListener("click", wipeAll);
}

function initAuth() {
  $("authBtn").addEventListener("click", function () {
    if (authUser) { $("authModal").classList.add("open"); lockScroll(true); }
    else openAuth("login");
  });
  $("authClose").addEventListener("click", closeAuth);
  $("kakaoBtn").addEventListener("click", signInKakao);
  $("googleBtn").addEventListener("click", signInGoogle);
  document.querySelectorAll(".authtabs button").forEach(function (b) {
    b.addEventListener("click", function () { setAuthMode(b.dataset.auth); });
  });
  $("authForm").addEventListener("submit", function (e) {
    e.preventDefault();
    if (!sbClient) { msg("지금은 로그인 서버에 연결할 수 없어요. 이 기기에는 그대로 저장됩니다."); return; }
    var email = $("authEmail").value.trim();
    var pw = $("authPw").value;
    var btn = $("authSubmit");
    btn.disabled = true; btn.textContent = "잠시만요…"; msg("");
    var p = authMode === "signup"
      ? sbClient.auth.signUp({ email: email, password: pw })
      : sbClient.auth.signInWithPassword({ email: email, password: pw });
    p.then(function (res) {
      if (res.error) { msg(humanizeAuthError(res.error.message)); return; }
      if (authMode === "signup" && !res.data.session) {
        msg("가입됐어요! 인증 메일을 확인한 뒤 로그인해 주세요.", true);
        setAuthMode("login");
        return;
      }
      closeAuth();
      toast("☁️ 로그인했어요");
    }).catch(function (err) { msg(humanizeAuthError(err && err.message)); })
      .then(function () {
        btn.disabled = false;
        btn.textContent = authMode === "signup" ? "회원가입하기" : "로그인";
      });
  });
  $("logoutBtn").addEventListener("click", function () {
    if (!sbClient) return;
    sbClient.auth.signOut().then(function () { closeAuth(); toast("로그아웃했어요"); renderAuth(); });
  });
}

function initModals() {
  document.querySelectorAll("[data-close]").forEach(function (el) {
    el.addEventListener("click", function () {
      var k = el.dataset.close;
      if (k === "detail") closeDetail();
      else if (k === "settings") closeSettings();
      else if (k === "auth") closeAuth();
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      if ($("detailModal").classList.contains("open")) closeDetail();
      else if ($("settingsModal").classList.contains("open")) closeSettings();
      else if ($("authModal").classList.contains("open")) closeAuth();
    }
    // ⌘/Ctrl+Enter로 저장 · N으로 새 아이디어
    if ((e.metaKey || e.ctrlKey) && e.key === "Enter" && $("detailModal").classList.contains("open")) {
      maybeSync();
      toast("저장했어요");
    }
  });
}

function initSyncTriggers() {
  $("syncPill").addEventListener("click", manualSync);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible" && authUser && sbClient && Date.now() - lastPullAt > 15000) {
      pullRemote({ autopush: true });
    }
  });
  window.addEventListener("focus", function () {
    if (authUser && sbClient && Date.now() - lastPullAt > 30000) pullRemote({ autopush: true });
  });
  window.addEventListener("online", function () { if (authUser) manualSync(); });
}

/* ───────────────────────── 16. 시작 ───────────────────────── */
function registerSw() {
  if (!("serviceWorker" in navigator)) return;
  if (location.protocol === "file:") return;
  navigator.serviceWorker.register("sw.js").catch(function () {});
}

function init() {
  loadLocal();
  initComposer();
  initFilters();
  initGrid();
  initDetail();
  initSettings();
  initAuth();
  initModals();
  initSyncTriggers();
  renderAuth();
  render();
  handleOAuthReturn();
  registerSw();
  bootSupabase().then(function () { handleQuickAdd(); });

  // 테스트·디버그용 (읽기 전용 도우미)
  window.CI = {
    classify: classify,
    extractKeywords: extractKeywords,
    hookReport: hookReport,
    snapshot: function () { return snapshot(); },
    state: function () { return state; },
    mergeSnapshots: mergeSnapshots,
    ytSearchUrl: ytSearchUrl,
    metaSnapOf: metaSnapOf,
    oauthRedirect: oauthRedirect,
    debug: function () { return { auth: !!authUser, tableState: tableState, pushBusy: pushBusy, timer: !!pushTimer, items: state.items.length, del: Object.keys(state.deleted).length }; },
    version: "content-inbox-v1"
  };
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
else init();

})();
