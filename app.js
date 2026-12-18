/* ═══════════════════════════════════════════════════════════════
   콘텐츠 인박스 — app.js
   아이디어 던지기 · 자동 분류 · 5단 디벨롭 · 키워드/유튜브 벤치마크
   저장: localStorage(content_inbox_v1) + Supabase 테이블/계정 백업
   ═══════════════════════════════════════════════════════════════ */
(function () {
"use strict";

/* ───────────────────────── 1. 기준값 ───────────────────────── */
/* v9: 유형 이름 변경 — 스토리형 → 스토리찐팬형, 정보 전달형 → 정보신뢰형
   (이미 저장된 "스토리형" · "정보 전달형" · "정보전달형" 값은 읽을 때 normType()이 새 이름으로 맞춰 준다.
    판매 전환형은 그대로.) */
var TYPES = ["스토리찐팬형", "정보신뢰형", "판매 전환형"];
var TYPE_ALIASES = {
  "스토리찐팬형": "스토리찐팬형", "스토리형": "스토리찐팬형", "스토리": "스토리찐팬형",
  "정보신뢰형": "정보신뢰형", "정보 전달형": "정보신뢰형", "정보전달형": "정보신뢰형", "정보": "정보신뢰형",
  "판매 전환형": "판매 전환형", "판매전환형": "판매 전환형", "판매": "판매 전환형"
};
function normType(t) {
  var s = String(t == null ? "" : t).trim();
  if (!s) return "정보신뢰형";
  if (TYPE_ALIASES[s]) return TYPE_ALIASES[s];
  var c = s.replace(/\s+/g, "");
  if (c.indexOf("스토리") === 0) return "스토리찐팬형";
  if (c.indexOf("정보") === 0) return "정보신뢰형";
  if (c.indexOf("판매") === 0) return "판매 전환형";
  return "정보신뢰형";
}
var DUES = ["1일 내", "3일 내", "1주일 내", "1개월 내"];
var CHANNELS = ["스레드", "인스타 스토리", "인스타 콘텐츠", "유튜브 미드폼"];
/* v25: 채널별 화면 분기 — 스레드·인스타 스토리는 5단계 기획 대상이 아니라 '메모 전용' */
var MEMO_CHANNELS = ["스레드", "인스타 스토리"];
function isMemoChannel(ch) { return MEMO_CHANNELS.indexOf(String(ch || "")) !== -1; }
/* v25: 유튜브 미드폼 — 1~5단계 대신 '도입부·본문·후반부·썸네일' 4블록 */
function isYtChannel(ch) { return String(ch || "") === "유튜브 미드폼"; }
function ytFilled(it) {
  var st = (it && it.stage) || {}, n = 0;
  ["ytIntro", "ytBody", "ytOutro", "ytThumb"].forEach(function (k) { if (String(st[k] || "").trim()) n++; });
  return n;
}
var DELIVERS = ["본문에서 바로", "캡션으로", "무료자료로"];

var TYPE_CLASS = { "스토리찐팬형": "t-story", "정보신뢰형": "t-info", "판매 전환형": "t-sell" };
var DUE_CLASS = { "1일 내": "due-1", "3일 내": "due-2" };
/* v25·v26: 채널별 브랜드 컬러 — 스레드=블랙 · 유튜브 미드폼=레드 · 인스타 콘텐츠=퍼플 · 인스타 스토리=블루 */
var CH_CLASS = { "스레드": "ch-th", "인스타 스토리": "ch-st", "인스타 콘텐츠": "ch-ig", "유튜브 미드폼": "ch-yt" };

var LS = "content_inbox_v1";
var LS_BACKUP = "content_inbox_v1_backup";   // 보조 안전 사본 — 주 키(LS)는 절대 지우거나 바꾸지 않는다
var BACKUP_BAR_LS = "content_inbox_backupbar_hidden_v1";
var YTKEY_LS = "content_inbox_ytkey_v1";
var IGKEY_LS = "content_inbox_igtoken_v1";   // 인스타 토큰은 이 기기에만 (코드·공개 파일에 절대 넣지 않음)
var IGUID_LS = "content_inbox_iguser_v1";    // IG 계정 ID도 이 기기에만
var SB_URL = "https://bdppkxapsetbbjjpqmah.supabase.co";
var SB_KEY = "sb_publishable_LlQofBnccSfardEgnlTrPA_I3TK2415";
var SB_TABLE = "content_inbox_states";
var META_KEY = "content_inbox_state"; // v10: 읽지도 쓰지도 않는다. 예전 계정 백업 키(정리 버튼에서만 이름 사용)
var META_BUDGET = 180000;            // (옛 요약본 기준 · 지금은 쓰지 않음)
var VIEW_BASE = "https://achiever2520.github.io/content-inbox/";
/* v13: 광고성 정보(마케팅) 수신 동의 — 로그인 전 체크는 임시 플래그에 두었다가
   로그인(카카오·구글 OAuth 리다이렉트 포함) 직후 state에 옮겨 담는다. */
var MKT_LS = "ci_mkt_consent_pending";      // "1" = 로그인 직후 동의 저장 대기
var MKT_PROMPT_LS = "ci_mkt_prompt_v1";     // 로그인 직후 미동의자 안내를 한 번만
/* v25: 카카오톡 채널(성취자들) · 첫 화면 로그인 게이트 · 1/5 튜토리얼 */
var KAKAO_URL = "https://pf.kakao.com/_xjxcBMG";
var KAKAO_CARD_LS = "ci_kakao_card_v1";      // 로그인 후 카톡 채널 1회 카드를 이미 보여 줬는지
var TUT_LS = "ci_tutorial_v1";              // 이 기기에서 1/5 튜토리얼을 한 번 봤는지(state 동기화의 보조)
var GATE_OFF = /[?&]nogate=1(?:&|$)/.test(location.search);  // 개발·검증용 — 게이트/튜토리얼 없이 열기
var TUT_TOTAL = 5;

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
  var type = "정보신뢰형";
  if (sell > 0 && sell >= story && sell >= info) type = "판매 전환형";
  else if (story > 0 && story >= info) type = "스토리찐팬형";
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

/* ── 제목 규칙 — 카드·상세 맨 위 굵은 글씨는 본문 전체가 아니라 '첫 문장 20자'만
   본문(text)은 절대 건드리지 않는다. 화면에 그릴 때만 잘라 쓴다. ── */
var TITLE_MAX = 20;
function firstSentenceOf(s) {
  s = String(s == null ? "" : s).replace(/\r/g, "");
  var lines = s.split("\n"), line = "";
  for (var i = 0; i < lines.length; i++) { if (lines[i].trim()) { line = lines[i].trim(); break; } }
  if (!line) return "";
  // 목록 기호(- · • * > #, 1. 2))는 제목에서 뺀다
  line = line.replace(/^[\s>*•·\-–—]+/, "").replace(/^\d{1,2}[.)]\s*/, "").trim();
  if (!line) return "";
  // 첫 문장: 문장부호(. ! ? 。 ！ ？ …) 뒤에 공백이나 줄 끝이 올 때까지
  var m = line.match(/^[\s\S]*?[.!?。！？…](?=\s|$)/);
  return (m ? m[0] : line).trim();
}
function titleOf(s) {
  var sent = firstSentenceOf(s).replace(/[.!?。！？…\s]+$/, "");
  var chars = Array.from(sent);
  if (!chars.length) return "";
  if (chars.length > TITLE_MAX) return chars.slice(0, TITLE_MAX).join("").replace(/\s+$/, "") + "…";
  return sent;
}
/* 카드 아래 한 줄 미리보기 — 제목으로 잘라 낸 나머지 본문(없으면 빈 문자열) */
function bodyRestOf(s) {
  s = String(s == null ? "" : s).replace(/\r/g, "").trim();
  if (!s) return "";
  var t = titleOf(s).replace(/…$/, "");
  if (!t) return "";
  var i = s.indexOf(t);
  if (i < 0 || i > 2) return "";
  return s.slice(i + t.length).replace(/^[\s.!?。！？…]+/, "").trim();
}

/* ── 날짜·유형 도우미 (완료·달력) ── */
function pad2(n) { return (n < 10 ? "0" : "") + n; }
function dateKey(d) { return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()); }
function todayKey() { return dateKey(new Date()); }
function ymKey(y, m) { return y + "-" + pad2(m + 1); }
function isDateKey(s) { return /^\d{4}-\d{2}-\d{2}$/.test(String(s || "")); }
function shortDate(k) {
  if (!isDateKey(k)) return "";
  return Number(k.slice(5, 7)) + "." + k.slice(8, 10);
}
function typeKey(t) {
  var n = normType(t);
  return n === "스토리찐팬형" ? "story" : n === "판매 전환형" ? "sell" : "info";
}
function shortType(t) {
  var n = normType(t);
  return n === "스토리찐팬형" ? "스토리" : n === "판매 전환형" ? "판매" : "정보";
}
function normLink(u) {
  return String(u || "").split("?")[0].replace(/\/+$/, "").toLowerCase();
}

var BAD_TAIL = /(했|였|됐|하|한|된|될|진|니|면|고|서|며|야|지|게|요|죠|까|든|던|뜬|운|다|데|자|꾼|들|죠)$/;
var GOOD_NOUN = /(관리|정리|계획|루틴|습관|방법|전략|구조|패턴|공식|원칙|비법|노하우|콘텐츠|마케팅|브랜딩|수익화|전환|분석|사례|템플릿|체크리스트|가이드|스토리|사람|직장인|초보|시장|가격|매출|팔로워|조회수)$/;
var PARTICLES = /(은|는|이|가|을|를|의|에|에서|으로|로|와|과|도|만|보다|까지|부터|처럼|께|한테)$/;

function stripParticle(t) {
  var base = String(t).replace(PARTICLES, "");
  return base.length >= 2 ? base : "";
}

/* v11 — 제목·원문에서 '검색이 되는 구절'(2낱말)을 뽑는다.
   예) "평범한 주부 어머니를 1년 안에 월 3천" → "평범한 주부" · "주부 어머니"
   클러스터(주제 사전)에 안 걸리는 짧은 원문도 칩이 비지 않게 하는 보험. */
function kwTokens(s) {
  return String(s || "").replace(/[^0-9A-Za-z가-힣]+/g, " ").trim().split(/\s+/).filter(Boolean);
}
var ADNOMINAL = /(한|운|든|던|뜬|는|은)$/;   // 관형형(평범한·짧은)은 구절 앞에 올 수 있다
function kwPhrases(src, limit) {
  limit = limit || 3;
  var toks = kwTokens(src), out = [], seen = {};
  function ok(t) { return !!t && !STOP_SET[t] && !/^[0-9]+$/.test(t); }
  for (var i = 0; i + 1 < toks.length && out.length < limit; i++) {
    var a = stripParticle(toks[i]), b = stripParticle(toks[i + 1]);
    if (!a || !b || !ok(a) || !ok(b)) continue;
    if (/^[0-9]/.test(b)) continue;                                // 숫자로 끝나는 구절은 검색어로 약하다
    if (FILLER_RE.test(a) && FILLER_RE.test(b)) continue;
    if (BAD_TAIL.test(b) && !GOOD_NOUN.test(b)) continue;         // 서술어로 끝나는 구절은 뺀다
    if (BAD_TAIL.test(a) && !ADNOMINAL.test(a) && !GOOD_NOUN.test(a)) continue;
    var p = a + " " + b;
    if (Array.from(p.replace(/\s+/g, "")).length < 4) continue;    // 한 글자짜리 조각 제외
    if (seen[p]) continue;
    seen[p] = 1; out.push(p);
  }
  return out;
}

/* 주제·영감 클러스터 — 브레인스토밍 글에서 '무슨 주제인지'를 추론해
   실제 유튜브·릴스 검색에 쓸 수 있는 키워드만 뽑는다. */
var TOPIC_CLUSTERS = [
  { id: "goal", re: /(목표|야망|꿈|이루|이뤄|이루어|원하|바라|비전|성공|마인드|의지|동기|열정)/, kws: ["목표 달성", "동기부여", "실행력", "성공 마인드셋"] },
  { id: "attract", re: /(끌어당|무의식|시각화|우주|에너지|믿음|확언|긍정|생각을 바꾸|생각이 바꾸|설렘)/, kws: ["끌어당김의 법칙", "시각화", "무의식 정리", "긍정 확언"] },
  { id: "lazy", re: /(게으|미루|귀찮|나태|하기 싫|몸이 안|작심삼일|의욕|무기력)/, kws: ["게으름 탈출", "미루기 극복", "작심삼일 탈출", "무기력 탈출"] },
  { id: "routine", re: /(루틴|습관|아침|시간 ?관리|하루|계획|스케줄|데일리|생산성|집중)/, kws: ["루틴 만들기", "시간 관리", "아침 루틴", "생산성 높이기"] },
  { id: "insta", re: /(인스타|릴스|스토리|피드|캐 ?러셀|게시물|업로드|계정|스레드)/, kws: ["인스타 릴스 전략", "릴스 기획", "인스타 스토리 활용", "피드 캐러셀"] },
  { id: "growth", re: /(팔로워|조회수|알고리즘|노출|바이럴|떡상|도달|저장|공유)/, kws: ["팔로워 늘리기", "인스타 릴스 알고리즘", "조회수 올리기", "콘텐츠 노출 전략"] },
  { id: "money", re: /(수익화|부업|n잡|매출|월급|수입|전환|판매|전자책|코칭|구매|신청)/, kws: ["SNS 수익화", "부업 시작하기", "1인 사업가", "전환율 높이기"] },
  { id: "content", re: /(콘텐츠|기획|후킹|카피|스크립트|대본|촬영|편집|3초|훅|본문)/, kws: ["콘텐츠 기획", "숏폼 후킹", "카피라이팅", "릴스 대본"] },
  { id: "brand", re: /(브랜딩|퍼스널|정체성|톤|디자인|로고|프로필|채널)/, kws: ["퍼스널 브랜딩", "브랜드 톤 만들기", "프로필 최적화"] },
  { id: "sales", re: /(세일즈|고객|타겟|상담|클로징|제안|리드|문의)/, kws: ["세일즈 심리", "타겟 고객 분석", "상담 전환"] },
  { id: "marketing", re: /(마케팅|광고|퍼포먼스|유입|그로스|roas|cac)/, kws: ["마케팅 전략", "퍼포먼스 광고", "그로스 해킹"] },
  { id: "business", re: /(사업|창업|법인|대표|회사|b2b|b2c|프리랜서)/, kws: ["1인 사업가", "창업 아이디어", "B2B 영업"] },
  { id: "diet", re: /(다이어트|감량|체중|식단|헬스|몸매|운동)/, kws: ["다이어트 루틴", "식단 관리", "홈트레이닝"] },
  { id: "home", re: /(자취|살림|집밥|청소|수납|인테리어|정리)/, kws: ["자취 살림법", "집밥 레시피", "정리 수납"] },
  { id: "love", re: /(연애|썸|이별|남자|여자|결혼|커플|이상형|실망)/, kws: ["연애 심리", "이상형 분석", "관계 회복"] },
  { id: "study", re: /(공부|시험|자격증|전공|과제|논문|독서|학점)/, kws: ["공부법", "시험 대비 전략", "독서 습관"] },
  { id: "invest", re: /(재테크|주식|부동산|청약|적금|연금|절약|가계부)/, kws: ["재테크 전략", "부동산 공부", "절약 습관"] },
  { id: "ai", re: /(ai|인공지능|자동화|챗gpt|노션|툴|프로그램|서비스)/, kws: ["AI 활용법", "업무 자동화", "생산성 툴"] },
  { id: "career", re: /(취업|이직|면접|인턴|포트폴리오|커리어|회사생활)/, kws: ["취업 준비", "이직 전략", "포트폴리오"] },
  { id: "mind", re: /(자존감|불안|우울|번아웃|감정|마음|힐링|위로)/, kws: ["자존감 회복", "번아웃 극복", "감정 다루기"] }
];

/* 감탄사·부사·형식어 — 키워드로 절대 쓰지 않는다 */
var FILLER_RE = /^(하씨|하아|아이고|제발|버려|버리|버리자|생각|릴스|스레드|영상|유튜브|우리|저희|진짜|정말|너무|그냥|좀|막|완전|약간|이거|저거|그거|이것|저것|그것|아이디어|콘텐츠|느낌|분위기|부분|때문|정도|경우|사람|분들|친구|여러분|하루하루|열른|얼른|그럼|그니까|존나|개|거의|다들|이런|저런|그런|어떤|무슨|한다|했다|하는|되는|있는|없는|같다|같아|입니다|합니다|해요|하세요|보다|부터|까지|에서|으로|라고|라는|다고|요게)$/;

function uniqList(arr, max) {
  var out = [], seen = {};
  (arr || []).forEach(function (x) {
    x = String(x || "").trim();
    if (!x || seen[x]) return;
    seen[x] = 1;
    out.push(x);
  });
  return max ? out.slice(0, max) : out;
}

function extractKeywords(src, limit) {
  limit = Math.max(3, Math.min(12, limit || 6));
  var text = String(src || "").trim();
  if (!text) return [];
  var t = text.toLowerCase();
  // ① 어떤 주제 클러스터인가 — 매칭 횟수로 점수
  var scored = [];
  TOPIC_CLUSTERS.forEach(function (c) {
    var m = t.match(new RegExp(c.re.source, "g"));
    var s = m ? m.length : 0;
    if (!s) return;
    c.kws.forEach(function (k) { if (t.indexOf(k.replace(/\s+/g, " ")) !== -1) s += 0.5; });
    scored.push({ c: c, s: s });
  });
  scored.sort(function (a, b) { return b.s - a.s; });

  var out = [];
  function add(k) {
    k = String(k || "").trim();
    if (!k || out.length >= limit) return false;
    if (STOP_SET[k] || FILLER_RE.test(k)) return false;
    for (var i = 0; i < out.length; i++) if (out[i] === k) return false;
    out.push(k);
    return true;
  }
  // ② 상위 클러스터에서 2·2·1·1개
  var want = [2, 2, 1, 1];
  for (var ci = 0; ci < scored.length && ci < want.length; ci++) {
    var got = 0;
    var kws = scored[ci].c.kws;
    for (var ki = 0; ki < kws.length && got < want[ci]; ki++) if (add(kws[ki])) got++;
  }
  // ③ limit 만큼 안 차면 나머지 클러스터에서 채운다
  if (out.length < limit) {
    for (var i2 = 0; i2 < scored.length && out.length < limit; i2++) {
      for (var j2 = 0; j2 < scored[i2].c.kws.length && out.length < limit; j2++) add(scored[i2].c.kws[j2]);
    }
  }
  // ④ 클러스터를 못 잡았을 때만: 명사 빈도 (불용어·감탄사 제거)
  if (!out.length) {
    var toks = text.replace(/[^0-9A-Za-z가-힣]+/g, " ").trim().split(/\s+/).filter(Boolean);
    var freq = {};
    toks.forEach(function (tok) {
      if (tok.length < 2 || tok.length > 10) return;
      if (STOP_SET[tok] || FILLER_RE.test(tok) || /^[0-9]+$/.test(tok)) return;
      var base = stripParticle(tok);
      if (!base || BAD_TAIL.test(base)) return;
      if (FILLER_RE.test(base)) return;
      freq[base] = (freq[base] || 0) + 1;
    });
    var arr = Object.keys(freq).sort(function (a, b) { return freq[b] - freq[a] || b.length - a.length; });
    arr.slice(0, limit).forEach(function (k) { add(k); });
  }
  // ⑤ v11 — 5개가 안 차면 제목·원문의 구절(2낱말)로 채운다 ("평범한 주부" 같은 검색어)
  if (out.length < 5) {
    kwPhrases(titleOf(text) + "\n" + text, 4).forEach(function (p) { if (out.length < 5) add(p); });
  }
  // ⑥ 그래도 비면 제목(첫 문장) 통째로 한 칩
  if (!out.length) {
    var tt = titleOf(text).replace(/…$/, "").trim();
    if (tt) out.push(Array.from(tt).length > 20 ? Array.from(tt).slice(0, 20).join("") : tt);
  }
  // ⑦ 2개가 안 되면 — 조사·숫자가 섞인 짧은 원문도 낱말을 그대로 써서 채운다
  if (out.length < 2) {
    var raw2 = kwTokens(text);
    function addRaw(allowFiller) {
      for (var i3 = 0; i3 < raw2.length && out.length < 4; i3++) {
        var w = stripParticle(raw2[i3]);
        if (!w || w.length < 2 || /^[0-9]/.test(w)) continue;
        if (BAD_TAIL.test(w)) continue;
        if (!allowFiller && (STOP_SET[w] || FILLER_RE.test(w))) continue;
        if (out.indexOf(w) !== -1) continue;
        out.push(w);
      }
    }
    addRaw(false);
    if (out.length < 2) addRaw(true);
  }
  return out.slice(0, limit);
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
  var psy = psychReport(s);
  return { len: len, score: score, verdict: verdict, checks: checks, psych: psy };
}

/* ───────────────────────── 4-1. 훅 심리 12 ─────────────────────────
   사용자가 정리한 '초반 좋은 후킹 문구' 심리 12가지.
   문장에 어떤 심리가 들어갔는지/빠졌는지 보고, 빠진 심리로 문장을 새로 뽑는다. */
var HOOK_PSY = [
  { k: "crowd", name: "군중심리", tag: "다들 한다", tip: "요즘 타겟이 다 아는·다 하는 걸 짚어 '나만 모르나?'를 만든다", ex: "요즘 20대 자취하는 사람들은 이거 다 안다면서요?",
    re: /(다들|모두가|모두들|요즘.{0,14}(사람|사람들|들)|유행|난리|핫한|다 아는|다 한다|대세|인기)/ },
  { k: "surprise", name: "의외성", tag: "통념 깨기", tip: "다들 하라는 걸 하지 말라고 뒤집는다", ex: "다이어트할 때 식단이랑 운동은 절대 하지 마세요",
    re: /(절대|하지\s?마|반대|틀렸|아닙니다|아니에요|말고|그런데|근데|의외로|사실은|몰랐|안 됩니다)/ },
  { k: "reaction", name: "반응", tag: "놀람·감탄", tip: "내가 먼저 놀란 톤으로 감정을 크게 만든다", ex: "야 이거 미친 거 아니야?",
    re: /(미친|대박|헐|소름|충격|말도 안|와\s|어떻게 이|진짜 이거|미쳤)/ },
  { k: "authority", name: "권위부여", tag: "경험·숫자", tip: "기간·결과·자격을 근거로 '들어야겠다'를 만든다", ex: "제가 한 달 동안 12kg 뺀 프로다이어터거든요?",
    re: /((제가|내가|저는).{0,16}(했|한\s|해본|겪|살아|뺐|늘|벌|바꿨|만들))|((개월|년|주일|주차|달).{0,10}(뺐|늘|벌|바꿨|했|만들|모았))/ },
  { k: "curiosity", name: "호기심 공백", tag: "답 숨기기", tip: "결과만 먼저 말하고 방법은 끝까지 숨긴다", ex: "이거 하나 바꿨더니 조회수가 10배 뛰었습니다",
    re: /(바꿨더니|했더니|하나만|딱 하나|이거 하나|비결|이유는|방법은|왜일까|그런데 왜|끝까지|알려드릴게요|보여드릴게요)/ },
  { k: "loss", name: "손실 회피", tag: "손해 경고", tip: "모르면 무엇을 잃는지 먼저 말한다", ex: "이거 모르고 인스타 하면 1년 날리시는 거예요",
    re: /(모르고|모르면|손해|날리|날아|날렸|망|잃|후회|놓치|안 하면|안하면|포기)/ },
  { k: "target", name: "타겟 호명·공감", tag: "타겟 부르기", tip: "넓은 모수(직장인·자취생·부업러)를 정확히 부른다", ex: "월급 200인데 퇴근하면 아무것도 하기 싫은 분 있으시죠?",
    re: /(분 있으|사람들 있|있으시죠|하시죠|하시는 분|여러분|당신|직장인|자취|대학생|학생|주부|사장님|대표님|초보|부업|n잡|프리랜서|크리에이터|1인|엄마|아빠|퇴근)/ },
  { k: "secret", name: "비밀·희소성", tag: "남들만 빼고", tip: "아무도 안 알려주는 정보라는 프레임을 만든다", ex: "이건 업계 강사들이 절대 안 알려주는 거거든요?",
    re: /(비밀|아무도|안 알려|업계|숨겨|공개 안|특급|소수만|남들만|몰래|아무한테도)/ },
  { k: "result", name: "결과 선공개", tag: "비포·애프터", tip: "결과를 먼저 보여주고 방법을 궁금하게 만든다", ex: "3평 지하방에서 강남 이사까지, 딱 2년 걸렸습니다",
    re: /((에서|부터).{0,20}(까지|됐|됐다|왔))|((만에|끝에).{0,12}(만|배|위|억|kg|명|개))|(결과|달성|완성했|바뀐|해냈)/ },
  { k: "compare", name: "비교", tag: "A vs B", tip: "두 상황을 대조해 '그럼 저건?'을 만든다", ex: "여자가 언제 남자한테 실망하는지 알아? 그럼 남자는?",
    re: /(vs|대신|반면|비교|달리|그럼.{0,12}(은|는)\?|이건.{0,12}저건|이렇게 하는데)/ },
  { k: "negative", name: "부정단어", tag: "부정어로 고정", tip: "'가장 불행해 보이는'처럼 부정 단어를 앞세운다", ex: "가장 불행해 보이는 사람을 골라보세요",
    re: /(불행|우울|최악|실패|싫|힘들|지옥|거지|가난|못한|못\s|없이|망한|게으른|멈춰)/ },
  { k: "process", name: "과정 보여주기", tag: "과정 예고", tip: "시간 흐름·과정을 예고해 완주를 기대하게 만든다", ex: "그림 그리는 과정, 완성까지 다 보여드릴게요",
    re: /(과정|완성까지|만드는|그리는|시작부터|1일차|기록|브이로그|챌린지|해가며|하며|거쳐)/ }
];

function psychReport(s) {
  s = String(s || "").trim();
  var hits = [], miss = [];
  HOOK_PSY.forEach(function (p) {
    if (s && p.re.test(s)) hits.push(p); else miss.push(p);
  });
  return { hits: hits, missing: miss, count: hits.length, score: Math.round(hits.length / HOOK_PSY.length * 100) };
}

/* 훅 문장을 만들 때 쓰는 맥락 (원문·기획본·타겟·숫자) */
function hookContext(it) {
  it = it || {};
  var stage = it.stage || {};
  var txt = [it.text, stage.caption, stage.cta, stage.brain, stage.problem, stage.solution, stage.plan].filter(Boolean).join("\n");
  var kws = (it.kw && it.kw.length ? it.kw : it.kwAuto) || [];
  var kw = kws[0] || "콘텐츠";
  var topic = it.channel === "유튜브 미드폼" ? "유튜브" : it.channel === "스레드" ? "스레드" : it.channel ? "인스타" : "콘텐츠";
  var periodM = txt.match(/(\d+)\s*(개월|년|주일|주|일|달)/);
  var period = periodM ? periodM[1] + periodM[2] : "3개월";
  var multM = txt.match(/(\d+(?:\.\d+)?)\s*배/);
  var mult = multM ? multM[1] : "10";
  var metric = /저장/.test(txt) ? "저장" : /팔로워/.test(txt) ? "팔로워" : /매출/.test(txt) ? "매출" : /조회수/.test(txt) ? "조회수" : "조회수";
  var before = "0", after = "1만";
  var pair = txt.match(/([0-9][0-9.,]*\s*(?:만|천|억|명|개|kg)?)[^\n]{0,12}?(?:에서|→|->)[^\n]{0,12}?([0-9][0-9.,]*\s*(?:만|천|억|명|개|kg))/);
  if (pair) { before = pair[1].trim(); after = pair[2].trim(); }
  else if (/지하방|지하/.test(txt)) { before = "지하방"; after = "강남"; }
  var problem = String(stage.problem || "").replace(/[.\n]+/g, " ").replace(/\s+/g, " ").trim();
  var target = pickTarget(problem, kw);
  return { kw: kw, topic: topic, period: period, mult: mult, metric: metric, before: before, after: after, target: target, problem: problem };
}

function pickTarget(problem, kw) {
  var p = String(problem || "").replace(/\s+/g, " ").trim();
  if (!p) return (kw && kw !== "콘텐츠" ? kw + " 하는" : "부업 시작한") + " 사람들";
  var toks = p.split(" ");
  var tail = toks.slice(Math.max(0, toks.length - 4)).join("");
  if (tail.length > 24) tail = tail.slice(-24);
  return /(사람들|사람|분|직장인|대학생|초보|부업러|크리에이터)$/.test(tail) ? tail : tail + " 사람들";
}

var PSY_PRIORITY = ["loss", "curiosity", "result", "target", "surprise", "secret", "authority", "reaction", "negative", "process", "compare", "crowd"];

function psyLine(k, c) {
  switch (k) {
    case "loss": return "이거 모르고 " + c.topic + " 하면 " + c.period + " 날리는 거예요";
    case "curiosity": return c.kw + " 하나만 바꿨더니 " + c.metric + "가 " + c.mult + "배 뛰었습니다";
    case "result": return c.before + "에서 " + c.after + "까지, 딱 " + c.period + " 걸렸습니다";
    case "target": return c.target + ", 아무것도 안 하고 싶은 분 있으시죠?";
    case "surprise": return c.topic + " 할 때 " + c.kw + "는 절대 하지 마세요";
    case "secret": return "이건 " + c.topic + "에서 아무도 안 알려주는 " + c.kw + " 이야기거든요";
    case "authority": return "제가 " + c.period + " 동안 " + c.kw + "만 파본 사람이거든요";
    case "reaction": return "이거 진짜 미친 거 아니에요? " + c.kw + " 바꾼 것만으로 " + c.metric + "가 " + c.mult + "배";
    case "negative": return "가장 불행해 보이는 " + c.target + "를 떠올려 보세요";
    case "process": return c.after + "까지 " + c.period + " 과정, 다 보여드릴게요";
    case "compare": return c.target + "은 이렇게 하는데, 잘 되는 사람은 뭐가 다를까요?";
    case "crowd": return "요즘 " + c.target + "들은 " + c.kw + " 이거 다 안다면서요?";
    default: return "";
  }
}

/* 빠진 심리를 우선으로 4안 — 누르면 초반 3초 칸에 바로 들어간다 */
function hookSuggest(it) {
  it = it || {};
  var c = hookContext(it);
  var cur = (it.stage && it.stage.hook) || "";
  var rep = psychReport(cur || [it.stage && it.stage.plan, it.text].filter(Boolean).join(" "));
  var pool = (rep.missing.length ? rep.missing : HOOK_PSY).slice();
  pool.sort(function (a, b) { return PSY_PRIORITY.indexOf(a.k) - PSY_PRIORITY.indexOf(b.k); });
  var out = [], seen = {};
  pool.forEach(function (p) {
    if (out.length >= 4) return;
    var t = psyLine(p.k, c);
    if (!t || seen[t]) return;
    seen[t] = 1;
    out.push({ k: p.k, name: p.name, tag: p.tag, text: t });
  });
  if (out.length < 3) {
    HOOK_PSY.forEach(function (p) {
      if (out.length >= 4) return;
      var t = psyLine(p.k, c);
      if (!t || seen[t]) return;
      seen[t] = 1;
      out.push({ k: p.k, name: p.name, tag: p.tag, text: t });
    });
  }
  return out;
}

/* ───────────────────────── 5. 상태 · 저장 ───────────────────────── */
var state = { v: 2, updatedAt: 0, items: [], deleted: {}, ig: { handle: "", posts: [], at: 0 }, goals: {}, marketingConsent: false, marketingConsentAt: "", email: "", tutorialDone: false };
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
/* ── 예상 나레이션 시간 ──
   사은 님 실측 기준: 공백 미포함 455자 = 70초 → 초당 6.5자 */
var NARR_CPS = 6.5;
function narrChars(s) { return Array.from(String(s || "").replace(/\s/g, "")).length; }
function narrSeconds(s) { return Math.round(narrChars(s) / NARR_CPS); }
function narrLabel(s) {
  var sec = narrSeconds(s);
  if (!sec) return "🎙️ 0초";
  if (sec < 60) return "🎙️ 약 " + sec + "초";
  var m = Math.floor(sec / 60), r = sec % 60;
  return "🎙️ 약 " + m + "분" + (r ? " " + r + "초" : "");
}
function narrCounter(s) { return Array.from(String(s || "")).length + "자 · " + narrLabel(s); }
/* 글자수만 — 캡션·CTA 메모는 읽는 글이 아니라서 나레이션 시간을 붙이지 않는다 */
function charCounter(s) { return Array.from(String(s || "")).length + "자"; }

function fmtViews(n) {
  n = Number(n) || 0;
  if (n >= 100000000) return (n / 100000000).toFixed(1).replace(/\.0$/, "") + "억";
  if (n >= 10000) return (n / 10000).toFixed(1).replace(/\.0$/, "") + "만";
  if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, "") + "천";
  return String(n);
}

function blankStage() { return { brain: "", caption: "", cta: "", capFromBrain: false, problem: "", solution: "", draft: "", plan: "", hook: "", ytIntro: "", ytBody: "", ytOutro: "", ytThumb: "" }; }
function normItem(it) {
  if (!it || !it.id) return null;
  it.text = typeof it.text === "string" ? it.text : "";
  it.url = typeof it.url === "string" ? it.url : "";
  it.memo = typeof it.memo === "string" ? it.memo : "";
  /* v9: 옛 이름(스토리형 · 정보 전달형)은 새 이름으로 맞춰 읽는다 — 내용·나머지 필드는 그대로 */
  it.type = normType(it.type);
  it.due = DUES.indexOf(it.due) === -1 ? "1주일 내" : it.due;
  it.channel = CHANNELS.indexOf(it.channel) === -1 ? "스레드" : it.channel;
  it.star = !!it.star;
  var st = it.stage && typeof it.stage === "object" ? it.stage : {};
  /* v8: '브레인스토밍 추가 메모' 칸이 '캡션 추가 메모'·'CTA 방향성 추가 메모' 두 칸으로 바뀌었다.
     예전 칸에 적어 둔 값은 한 글자도 잃지 않도록 캡션 칸으로 한 번만 옮겨 담고,
     원래 값(st.brain)은 저장 데이터·내보내기·검색에 그대로 남긴다. */
  var _brain = typeof st.brain === "string" ? st.brain : "";
  var _caption = typeof st.caption === "string" ? st.caption : "";
  var _capFromBrain = !!st.capFromBrain;
  if (!_caption && _brain && !_capFromBrain) { _caption = _brain; _capFromBrain = true; }
  it.stage = {
    brain: _brain,
    caption: _caption,
    cta: typeof st.cta === "string" ? st.cta : "",
    capFromBrain: _capFromBrain,
    problem: typeof st.problem === "string" ? st.problem : "",
    solution: typeof st.solution === "string" ? st.solution : "",
    draft: typeof st.draft === "string" ? st.draft : (typeof st.draftNote === "string" ? st.draftNote : ""),
    plan: typeof st.plan === "string" ? st.plan : "",
    hook: typeof st.hook === "string" ? st.hook : "",
    /* v25: 유튜브 미드폼 전용 4블록 — 없던 예전 데이터는 빈 칸으로 읽는다(content는 그대로) */
    ytIntro: typeof st.ytIntro === "string" ? st.ytIntro : "",
    ytBody: typeof st.ytBody === "string" ? st.ytBody : "",
    ytOutro: typeof st.ytOutro === "string" ? st.ytOutro : "",
    ytThumb: typeof st.ytThumb === "string" ? st.ytThumb : ""
  };
  /* 단계 수 변경(6→5) 대비 — 남아 있는 단계 값이 있으면 1~5로 보정 */  if (it.step != null || it.developStep != null) {
    var stp = Number(it.step != null ? it.step : it.developStep);
    if (isFinite(stp)) it.step = Math.max(1, Math.min(5, Math.round(stp)));
    delete it.developStep;
  }
  it.kw = Array.isArray(it.kw) ? it.kw.filter(function (x) { return typeof x === "string" && x; }) : [];
  it.kwAuto = Array.isArray(it.kwAuto) ? it.kwAuto : [];
  it.kwEdited = !!it.kwEdited;
  it.bench = Array.isArray(it.bench) ? it.bench.filter(function (b) { return b && b.url; }).map(function (b) {
    return { id: b.id || uid(), url: b.url, title: b.title || "", views: Number(b.views) || 0, memo: b.memo || "" };
  }) : [];
  /* ── v2: 완료 · 업로드 기록 ── */
  it.done = !!it.done;
  it.doneAt = Number(it.doneAt) || 0;
  it.uploadDate = isDateKey(it.uploadDate) ? it.uploadDate : "";
  it.uploadUrl = typeof it.uploadUrl === "string" ? it.uploadUrl : "";
  it.thumb = typeof it.thumb === "string" ? it.thumb : "";
  /* ── v9: 제작 트래킹 — 기획 · 촬영 · 업로드 날짜 (모두 선택, "YYYY-MM-DD") ──
     에이전트·아이폰 단축어가 ISO 문자열("2026-12-17T09:00:00+09:00")로 넣어도 앞 10자만 쓴다.
     기존 done · uploadDate · doneAt은 손대지 않고, 없을 때만 아래 계산에서 대신 쓴다. */
  it.plannedAt = isoDay(it.plannedAt);
  it.filmedAt = isoDay(it.filmedAt);
  it.editedAt = isoDay(it.editedAt);
  it.uploadedAt = isoDay(it.uploadedAt);
  /* ── v12: 기획 소요 시간(초) — 선택 필드. 없던 항목은 0으로만 읽고 내용은 그대로 ── */
  it.planningSec = Math.max(0, Math.round(Number(it.planningSec) || 0));
  /* v17: 3단계 초안 자동 채움을 한 번 했는지 (사용자가 지우면 다시 채우지 않음) */
  it.draftSeeded = !!it.draftSeeded;
  if (it.thumb.length > 120000) it.thumb = "";
  it.deliver = DELIVERS.indexOf(it.deliver) === -1 ? "본문에서 바로" : it.deliver;
  if (it.done) {
    if (!it.doneAt) it.doneAt = it.upd || it.createdAt || Date.now();
    if (!it.uploadDate) it.uploadDate = dateKey(new Date(it.doneAt));
  }
  it.createdAt = it.createdAt || it.upd || Date.now();
  it.upd = it.upd || it.createdAt;
  /* 기획 완료 = 3단계 해결책을 처음 쓴 순간. 이미 해결책이 차 있는 예전 항목은
     한 번만 그 날짜(수정일 → 담은 날)로 박아 두어 집계 날짜가 흔들리지 않게 한다. */
  if (!it.plannedAt && hasPlan(it)) it.plannedAt = planFallbackDate(it);
  return it;
}

function loadLocal() {
  try {
    var raw = localStorage.getItem(LS);
    var s = raw ? safeParse(raw, null) : null;
    if (s && Array.isArray(s.items)) {
      state = normStateObj(s);
      // 주 키는 그대로 두고, 사본이 아직 없으면 있는 데이터로 한 번만 만들어 둔다
      try {
        if (!localStorage.getItem(LS_BACKUP)) localStorage.setItem(LS_BACKUP, raw);
      } catch (e0) { }
      return;
    }
    // 주 키가 비었거나 깨졌을 때만 보조 사본에서 되살린다 (주 키를 덮어쓰지 않고 확인용)
    var bk = safeParse(localStorage.getItem(LS_BACKUP) || "", null);
    if (bk && Array.isArray(bk.items)) {
      state = normStateObj(bk);
      saveLocal();
    }
  } catch (e) { /* 저장소 막힘 → 메모리로 동작 */ }
}
function saveLocal() {
  try {
    var json = JSON.stringify(state);
    localStorage.setItem(LS, json);          // ── 기존 키 · 스키마 그대로
    try {
      if (json.length < 3000000) localStorage.setItem(LS_BACKUP, json);  // 이중 보호 사본
    } catch (e2) { /* 사본 실패해도 주 저장은 살아 있다 */ }
  } catch (e) { }
}
function findItem(id) {
  for (var i = 0; i < state.items.length; i++) if (state.items[i].id === id) return state.items[i];
  return null;
}

/* ───────────────── v13. 광고성 정보(마케팅) 수신 동의 ─────────────────
   · 선택 동의 — 로그인 모달·계정·설정 어디서든 켜고 끌 수 있다.
   · 로그인 전에 체크하면 localStorage 임시 플래그(ci_mkt_consent_pending)에 두었다가,
     로그인(카카오·구글 OAuth 리다이렉트 포함) 직후 자동으로 state에 옮긴다.
   · 저장 위치는 지금까지와 같은 content_inbox_states.state(JSONB) 한 곳이다.
     → updateUser(계정 메타데이터)는 쓰지 않는다. */
var MKT_BOX_IDS = ["mktConsent", "mktConsentAcct", "mktConsentSet", "mktConsentGate"];
var MKT_STATE_IDS = ["mktConsentState", "mktConsentStateSet"];

function mktDateLabel(iso) {
  var t = Date.parse(iso || "") || 0;
  if (!t) return "";
  var d = new Date(t);
  return d.getFullYear() + ". " + (d.getMonth() + 1) + ". " + d.getDate() + ".";
}

function renderMarketingConsent() {
  var on = state.marketingConsent === true;
  MKT_BOX_IDS.forEach(function (id) {
    var el = $(id);
    if (!el) return;
    el.checked = on;
    el.setAttribute("aria-checked", on ? "true" : "false");
  });
  var label = on
    ? "받는 중" + (mktDateLabel(state.marketingConsentAt) ? " · " + mktDateLabel(state.marketingConsentAt) + " 동의" : "") + (state.email ? " (" + state.email + ")" : "")
    : (authUser ? "받지 않음 · 동의는 선택이에요" : "받지 않음 · 로그인하면 계정에 저장돼요");
  MKT_STATE_IDS.forEach(function (id) {
    var el = $(id);
    if (el) el.textContent = label;
  });
}

/* 켜기/끄기 — 로그인 전이면 임시 플래그에만, 로그인 뒤에는 계정(state)에 바로 저장 */
function setMarketingConsent(on, opts) {
  opts = opts || {};
  state.marketingConsent = !!on;
  state.marketingConsentAt = new Date().toISOString();
  if (on) {
    if (authUser && authUser.email) state.email = authUser.email;
  } else {
    state.email = "";                 // 꺼졌으면 보내지 않는다 — 주소도 함께 지운다
  }
  try {
    if (!authUser && on) localStorage.setItem(MKT_LS, "1");
    else localStorage.removeItem(MKT_LS);
  } catch (e) { }
  saveLocal();
  renderMarketingConsent();
  if (authUser) {
    maybeSync();
    /* 미동의자 안내를 이미 받은 사람이 스스로 켠 경우 다시 묻지 않는다 */
    try { localStorage.setItem(MKT_PROMPT_LS, "1"); } catch (e) { }
  }
  if (!opts.silent) toast(on ? "📣 소식 받기로 했어요 — 언제든 끌 수 있어요" : "마케팅 정보 수신을 껐어요");
}

/* 로그인 직후 호출 — 로그인 전에 체크해 둔 임시 플래그를 state로 옮긴다 */
function applyMarketingConsentPending() {
  var pend = "";
  try { pend = localStorage.getItem(MKT_LS) || ""; } catch (e) { }
  var changed = false;
  if (pend === "1" || pend === "true") {
    if (state.marketingConsent !== true) changed = true;
    state.marketingConsent = true;
    if (!state.marketingConsentAt) state.marketingConsentAt = new Date().toISOString();
    if (authUser && authUser.email) { state.email = authUser.email; changed = true; }
  }
  try { localStorage.removeItem(MKT_LS); } catch (e) { }
  if (changed) saveLocal();
  renderMarketingConsent();
  return changed;
}

/* 로그인 직후 아직 동의하지 않은 사람에게 한 번만 — 토스트로 선택 동의를 권한다 */
function maybeAskMarketingConsent() {
  if (!authUser || state.marketingConsent === true) return;
  var seen = "";
  try { seen = localStorage.getItem(MKT_PROMPT_LS) || ""; } catch (e) { }
  if (seen) return;
  try { localStorage.setItem(MKT_PROMPT_LS, "1"); } catch (e) { }
  setTimeout(function () {
    if (!authUser || state.marketingConsent === true) return;
    if (gateOpen || tutOpen) return;              // v25: 게이트·튜토리얼 중에는 가로막지 않는다
    var am = $("authModal");
    if (am && am.classList.contains("open")) return;
    toastAction("📣 무료자료·강의 소식 받을래요? (광고성 정보 수신 동의 · 선택)", "받기", function () {
      setMarketingConsent(true);
    }, 8000);
  }, 2400);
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
        if (s && s.user) {
          authUser = s.user; renderAuth(); setSyncPill("saved");
          applyMarketingConsentPending();          // v13: 로그인 전 체크 → 로그인 직후 저장
          pullRemote({ autopush: true }).then(function () { maybeAskMarketingConsent(); maybeOnboard(); });
        }
        else renderAuth();
        finish();
      }).catch(function () { renderAuth(); finish(); });
      sbClient.auth.onAuthStateChange(function (evt, session) {
        var was = !!authUser;
        authUser = session && session.user ? session.user : null;
        renderAuth();
        if (evt === "SIGNED_OUT") { onboardTried = false; return; }
        if (evt === "SIGNED_IN" && authUser) {
          setSyncPill("saved");
          applyMarketingConsentPending();          // v13: 카카오·구글·이메일 공통
          pullRemote({ autopush: true }).then(function () {
            if (!was && pendingCount > 0) {
              toast("☁️ 로그인했어요 — 공유해 둔 " + pendingCount + "개도 계정에 올렸습니다");
              pendingCount = 0;
            }
            maybeAskMarketingConsent();
            maybeOnboard();                        // v25: 1/5 튜토리얼(또는 카톡 채널 카드)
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
  var ig = s.ig || {};
  return {
    v: 2,
    updatedAt: s.updatedAt || 0,
    items: (s.items || []).slice(),
    deleted: delPruned(s.deleted),
    ig: { handle: ig.handle || "", posts: (ig.posts || []).slice(0, 400), at: ig.at || 0 },
    goals: mergeGoals({}, s.goals || {}),
    marketingConsent: s.marketingConsent === true,
    marketingConsentAt: s.marketingConsentAt || "",
    email: s.email || "",
    tutorialDone: s.tutorialDone === true
  };
}
function snapshot() { return snapOf(state); }

/* ── 저장 상태 정규화 (v1 → v2도 그대로 읽는다) ── */
function normStateObj(s) {
  s = s || {};
  var ig = { handle: "", posts: [], at: 0 };
  if (s.ig && typeof s.ig === "object") {
    ig.handle = typeof s.ig.handle === "string" ? s.ig.handle.slice(0, 60) : "";
    ig.posts = Array.isArray(s.ig.posts) ? s.ig.posts.map(normIgPost).filter(Boolean).slice(0, 400) : [];
    ig.at = Number(s.ig.at) || 0;
  }
  var goals = {};
  if (s.goals && typeof s.goals === "object") {
    for (var k in s.goals) {
      var g = s.goals[k];
      var n = Number(g && g.n != null ? g.n : g);
      if (isFinite(n) && n > 0) goals[k] = { n: Math.round(n), at: Number(g && g.at) || 0 };
    }
  }
  return {
    v: 2,
    updatedAt: s.updatedAt || 0,
    items: Array.isArray(s.items) ? s.items.map(normItem).filter(Boolean) : [],
    deleted: s.deleted || {},
    ig: ig,
    goals: goals,
    /* v13: 광고성 정보 수신 동의 — 없던 예전 데이터는 '동의 안 함'으로 읽는다 */
    marketingConsent: s.marketingConsent === true,
    marketingConsentAt: typeof s.marketingConsentAt === "string" ? s.marketingConsentAt.slice(0, 40) : (s.marketingConsent === true ? new Date(s.updatedAt || Date.now()).toISOString() : ""),
    email: typeof s.email === "string" ? s.email.slice(0, 200) : "",
    /* v25: 1/5 튜토리얼을 끝냈는지 — 없던 예전 데이터는 '아직 안 봄' */
    tutorialDone: s.tutorialDone === true
  };
}

/* ── 인스타 게시물 ── */
function normIgPost(p) {
  if (!p || typeof p !== "object") return null;
  var id = String(p.id || p.permalink || "").trim();
  if (!id) return null;
  var ts = Number(p.ts) || Date.parse(p.timestamp || p.date || "") || 0;
  var cap = String(p.caption || p.text || "");
  var mt = String(p.mediaType || p.media_type || "").toUpperCase();
  var media = String(p.mediaUrl || p.media_url || "");
  var thumb = String(p.thumb || p.thumbnail_url || (mt === "VIDEO" ? "" : media) || media || "");
  var type = normType(p.type);
  return {
    id: id.slice(0, 80),
    caption: cut(cap, 600),
    mediaType: mt.slice(0, 20),
    mediaUrl: cut(media, 900),
    thumb: cut(thumb, 1200),
    permalink: cut(String(p.permalink || p.link || ""), 400),
    ts: ts || Date.now(),
    type: type,
    manual: !!p.manual,
    at: Number(p.at) || 0
  };
}
function igPostFromRaw(r, now) {
  if (!r || typeof r !== "object") return null;
  var permalink = String(r.permalink || r.link || "").trim();
  var id = String(r.id || permalink || "").trim();
  if (!id) return null;
  var ts = Date.parse(r.timestamp || r.date || "") || Number(r.ts) || (now || Date.now());
  var cap = String(r.caption || r.text || "").trim();
  var cls = classify(cap, permalink);
  var o = normIgPost({
    id: id, caption: cap, mediaType: r.media_type || r.mediaType, mediaUrl: r.media_url || r.mediaUrl,
    thumb: r.thumbnail_url || r.thumb || r.media_url || r.mediaUrl, permalink: permalink, ts: ts,
    type: cls.type, manual: false, at: now || Date.now()
  });
  return o;
}
function mergeGoals(a, b) {
  a = a || {}; b = b || {};
  var out = {}, k;
  for (k in b) if (b[k] && b[k].n) out[k] = b[k];
  for (k in a) {
    if (!a[k] || !a[k].n) continue;
    if (!out[k] || (a[k].at || 0) >= (out[k].at || 0)) out[k] = a[k];
  }
  return out;
}
function mergeIg(x, y) {
  x = x || {}; y = y || {};
  var map = {}, order = [], i;
  function put(p) {
    if (!p || !p.id) return;
    var prev = map[p.id];
    if (!prev) { map[p.id] = p; order.push(p.id); return; }
    var pick = (p.at || 0) > (prev.at || 0) ? p : prev;
    var merged = {
      id: pick.id, caption: pick.caption || prev.caption || "", mediaType: pick.mediaType || prev.mediaType || "",
      mediaUrl: pick.mediaUrl || prev.mediaUrl || "", thumb: pick.thumb || prev.thumb || "",
      permalink: pick.permalink || prev.permalink || "", ts: pick.ts || prev.ts || 0,
      type: normType(pick.type || prev.type), manual: !!(prev.manual || p.manual),
      at: Math.max(prev.at || 0, p.at || 0)
    };
    if (prev.manual && p.manual) merged.type = (p.at || 0) >= (prev.at || 0) ? p.type : prev.type;
    else if (prev.manual) merged.type = prev.type;
    else if (p.manual) merged.type = p.type;
    map[p.id] = merged;
  }
  (x.posts || []).forEach(put);
  (y.posts || []).forEach(put);
  var posts = [];
  for (i = 0; i < order.length; i++) posts.push(map[order[i]]);
  posts.sort(function (a, b) { return (b.ts || 0) - (a.ts || 0); });
  var handle = (x.at || 0) >= (y.at || 0) ? (x.handle || y.handle || "") : (y.handle || x.handle || "");
  return { handle: handle, posts: posts.slice(0, 400), at: Math.max(x.at || 0, y.at || 0) };
}

/* v10: 계정 메타데이터(user_metadata)에 스냅샷을 저장하지 않는다.
   updateUser({data:{content_inbox_state}})는 세션 JWT를 수백 KB로 불려 다른 앱(my-finance 등)의
   요청까지 실패시켰다. 저장은 오직 Supabase 테이블(content_inbox_states) upsert/select만 쓴다. */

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
  var userId = authUser.id;
  var tableOk = false, tableErr = "";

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
    tableErr = "content_inbox_states 테이블이 아직 없어요";
    tableStep = Promise.resolve();
  }

  return tableStep.then(function () {
    pushBusy = false;
    if (tableOk) {
      if (state.items.some(function (i) { return i.pending; })) {
        state.items.forEach(function (i) { delete i.pending; });
        pendingCount = 0;
        saveLocal(); render();
      }
      setSyncPill("saved"); syncSettingsState(); return true;
    }
    setSyncPill("error", tableErr || "저장 실패");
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
  var mkt = pickMarketingConsent(a, b);
  return { v: 2, updatedAt: Math.max(a.updatedAt || 0, b.updatedAt || 0), items: items, deleted: del, ig: mergeIg(a.ig, b.ig), goals: mergeGoals(a.goals, b.goals), marketingConsent: mkt.on, marketingConsentAt: mkt.at, email: mkt.email, tutorialDone: !!(a.tutorialDone || b.tutorialDone) };
}

/* ── 광고성 정보 수신 동의 — 마지막으로 바꾼 쪽(켬/끔 모두)을 따른다 ── */
function mktTime(s) { return Date.parse((s && s.marketingConsentAt) || "") || 0; }
function pickMarketingConsent(a, b) {
  a = a || {}; b = b || {};
  var ta = mktTime(a), tb = mktTime(b);
  var src = tb > ta ? b : a;                 // 같으면 a(이 기기) 우선 — 같은 순간이면 경합이 없다
  var on = src.marketingConsent === true;
  var at = src.marketingConsentAt || "";
  var email = src.email || (on ? (a.email || b.email || "") : "");
  return { on: on, at: at, email: email };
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
  if (((a.ig || {}).at || 0) > ((b.ig || {}).at || 0)) return true;
  /* v13: 마케팅 수신 동의 — 켜고 끈 시각이 다르면 올릴 내용이 있다 */
  if (mktTime(a) !== mktTime(b)) return true;
  if ((a.marketingConsent === true) !== (b.marketingConsent === true)) return true;
  /* v25: 튜토리얼을 끝낸 기기·계정이면 다른 기기에도 알려 준다 */
  if ((a.tutorialDone === true) !== (b.tutorialDone === true)) return true;
  var ag = a.goals || {}, bg = b.goals || {};
  for (k in ag) {
    if (!ag[k] || !ag[k].n) continue;
    if (!bg[k]) return true;
    if ((ag[k].at || 0) > (bg[k].at || 0)) return true;
    if ((ag[k].n || 0) !== (bg[k].n || 0) && (ag[k].at || 0) >= (bg[k].at || 0)) return true;
  }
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
  var tableSnap = null, err = "";

  var tableStep;
  if (tableState !== "missing") {
    tableStep = sbClient.from(SB_TABLE).select("state").eq("user_id", authUser.id).maybeSingle().then(function (r) {
      if (r && r.error) { var em = markTableMissing(r.error.message || String(r.error.code || "table")); if (!err) err = em; }
      else { tableState = "ok"; if (r && r.data && r.data.state) tableSnap = r.data.state; }
    }).catch(function (e) { var em2 = markTableMissing((e && e.message) || String(e)); if (!err) err = em2; });
  } else {
    err = "content_inbox_states 테이블이 아직 없어요";
    tableStep = Promise.resolve();
  }

  return tableStep.then(function () {
    var remote = tableSnap ? mergeSnapshots(tableSnap, null) : null;
    var hasRemote = !!tableSnap;
    var local = snapshot();
    var merged = hasRemote ? mergeSnapshots(local, remote) : local;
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
  state = normStateObj(next);
  saveLocal();
  render();
  renderMarketingConsent();   // v13: 다른 기기에서 바꾼 동의 상태도 화면에 반영
  if (currentId && !findItem(currentId)) closeDetail();
}

/* ───────────────────────── 7. 렌더링 ───────────────────────── */
function fillSelect(sel, list, current, allLabel) {
  var html = allLabel ? '<option value="">' + esc(allLabel) + "</option>" : "";
  list.forEach(function (v) { html += '<option value="' + esc(v) + '">' + esc(v) + "</option>"; });
  sel.innerHTML = html;
  sel.value = current || "";
}

/* ── 원탭 선택 칩 — 유형·기한·채널을 드롭다운 대신 한 줄씩 쫙 펼쳐 둔다.
   <select>는 값 보관용으로 남기고(숨김), 칩을 누르면 select 값이 바뀌며 change 이벤트가 난다.
   기존 저장·자동 분류·동기화 코드는 select 값을 그대로 읽으므로 데이터 형식은 그대로다. ── */
var PICK_SEL_IDS = ["pvType", "pvDue", "pvChannel", "quickType", "quickDue", "quickChannel", "dtType", "dtDue", "dtChannel"];

function pickClass(sel, val) {
  var kind = sel.getAttribute("data-kind") || "";
  if (kind === "t") return TYPE_CLASS[val] || "";
  if (kind === "due") return DUE_CLASS[val] || "";
  if (kind === "ch") return CH_CLASS[val] || "";
  return "";
}

function renderChipRow(selId) {
  var sel = $(selId), box = $(selId + "Chips");
  if (!sel || !box) return;
  box.innerHTML = Array.prototype.map.call(sel.options, function (o) {
    var on = o.value === sel.value;
    var k = pickClass(sel, o.value);
    return '<button type="button" class="picker' + (k ? " " + k : "") + (on ? " on" : "") + '"'
      + ' data-pick="' + esc(selId) + '" data-val="' + esc(o.value) + '"'
      + ' aria-pressed="' + (on ? "true" : "false") + '">' + esc(o.textContent) + "</button>";
  }).join("");
}

function syncChipRow(selId) {
  var sel = $(selId), box = $(selId + "Chips");
  if (!sel || !box) return;
  if (!box.children.length) { renderChipRow(selId); return; }
  Array.prototype.forEach.call(box.children, function (b) {
    var on = b.getAttribute("data-val") === sel.value;
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", on ? "true" : "false");
  });
}

function syncChipRows(ids) { (ids || PICK_SEL_IDS).forEach(syncChipRow); }

function initPickers() {
  document.addEventListener("click", function (e) {
    var t = e.target;
    var b = t && t.closest ? t.closest("[data-pick]") : null;
    if (!b) return;
    var sel = $(b.getAttribute("data-pick"));
    if (!sel) return;
    var v = b.getAttribute("data-val") || "";
    if (sel.value !== v) {
      sel.value = v;
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }
    syncChipRow(sel.id);
  });
}

function devCount(it) {
  var n = 0;
  if ((it.text || it.memo || "").trim()) n++;
  if (isYtChannel(it.channel)) return n + ytFilled(it);   // v25: 유튜브는 4블록 채운 개수
  ["problem", "solution", "plan", "hook"].forEach(function (k) { if ((it.stage[k] || "").trim()) n++; });
  return n;
}

function itemHaystack(it) {
  return [it.text, it.memo, it.url, it.stage.caption, it.stage.cta, it.stage.brain, it.stage.problem, it.stage.solution, it.stage.plan, it.stage.hook, (it.kw || []).join(" ")].join(" ").toLowerCase();
}

function visibleItems() {
  var q = query.trim().toLowerCase();
  var out = state.items.filter(function (it) {
    if (scope === "star" && !it.star) return false;
    if (scope === "dev" && devCount(it) <= 1) return false;
    if (scope === "done" && !it.done) return false;
    if (fType && it.type !== fType) return false;
    if (fDue && it.due !== fDue) return false;
    if (fChannel && it.channel !== fChannel) return false;
    if (q && itemHaystack(it).indexOf(q) === -1) return false;
    return true;
  });
  out.sort(function (a, b) {
    if (!!b.star !== !!a.star) return b.star ? 1 : -1;
    return (b.sortAt || b.upd || 0) - (a.sortAt || a.upd || 0);
  });
  return out;
}

function cardHtml(it) {
  var d = devCount(it);
  var pct = Math.round(d / 5 * 100);
  var kw = (it.kw && it.kw.length ? it.kw : it.kwAuto) || [];
  var title = titleOf(it.text) || "(빈 아이디어)";
  var fullFirst = firstSentenceOf(it.text);
  var rest = bodyRestOf(it.text);
  var host = "";
  if (it.url) {
    try { host = new URL(it.url).hostname.replace(/^www\./, ""); } catch (e) { host = it.url.slice(0, 30); }
  }
  var thumb = (it.done && it.thumb)
    ? '<div class="card-thumb"><img src="' + esc(it.thumb) + '" alt="" loading="lazy" onerror="this.parentNode.style.display=\'none\'"></div>'
    : "";
  return '<article class="card' + (it.star ? " is-star" : "") + (it.pending ? " is-pending" : "") + (it.done ? " is-done" : "") + '" data-id="' + esc(it.id) + '">'
    + '<div class="card-top">'
    + '<div class="chips">'
    + '<span class="chip ' + (TYPE_CLASS[it.type] || "") + '">' + esc(it.type) + "</span>"
    + '<span class="chip ' + (DUE_CLASS[it.due] || "") + '">' + esc(it.due) + "</span>"
    + '<span class="chip ' + (CH_CLASS[it.channel] || "") + '">' + esc(it.channel) + "</span>"
    + (it.done ? '<span class="chip chip-done">✓ 완료</span><span class="chip chip-up">' + esc(shortDate(it.uploadDate)) + " 업로드</span>" : "")
    + "</div>"
    + '<button class="star' + (it.star ? " on" : "") + '" type="button" data-star="' + esc(it.id) + '" aria-label="중요 표시" aria-pressed="' + (it.star ? "true" : "false") + '">'
    + '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.4L12 17.4l-5.8 3 1.1-6.4L2.6 9.4l6.5-.9z"/></svg>'
    + "</button></div>"
    + '<div class="card-body"><div class="card-txt">'
    + '<p class="card-text"' + (fullFirst && fullFirst !== title ? ' title="' + esc(cut(fullFirst, 140)) + '"' : "") + ">" + esc(title) + "</p>"
    + (rest ? '<p class="card-sub">' + esc(cut(rest, 96)) + "</p>" : "")
    + "</div>" + thumb + "</div>"
    + (it.url ? '<div class="card-link"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1"/></svg>' + esc(host || "링크") + "</div>" : "")
    + (kw.length ? '<div class="kw-peek"><b>' + esc(kw.slice(0, 3).join(" · ")) + "</b></div>" : "")
    + '<div class="card-foot">'
    + (isMemoChannel(it.channel)
      ? '<span class="prog memo">메모</span>'
      : isYtChannel(it.channel)
        ? '<span class="prog' + (ytFilled(it) >= 4 ? " done" : "") + '">유튜브 틀 ' + ytFilled(it) + "/4</span>"
          + '<div class="bar"><i style="width:' + Math.round(ytFilled(it) / 4 * 100) + '%"></i></div>'
        : '<span class="prog' + (d >= 5 ? " done" : "") + '">디벨롭 ' + d + "/5</span>"
          + '<div class="bar"><i style="width:' + pct + '%"></i></div>')
    + (planSecOf(it) ? '<span class="card-plan" title="기획에 쓴 시간 — 카드를 열어 타이머로 기록">⏱️ ' + esc(planHuman(planSecOf(it))) + "</span>" : "")
    + '<span class="when">' + esc(nowLabel(it.upd || it.createdAt)) + "</span></div>"
    + '<div class="card-acts">'
    + '<button class="done-toggle' + (it.done ? " on" : "") + '" type="button" data-done="' + esc(it.id) + '" aria-pressed="' + (it.done ? "true" : "false") + '" title="촬영·편집 완료(빨간 줄)">'
    + '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12.5l5 5 10-11"/></svg>'
    + "<span>" + (it.done ? "완료 취소" : "완료") + "</span></button>"
    + (it.done ? '<button class="rec-btn" type="button" data-rec="' + esc(it.id) + '">업로드 기록</button>' : "")
    + "</div>"
    + "</article>";
}

function render() {
  renderList(); renderSummary(); renderHead(); renderGauge();
  renderBackupBar();
  if (gateOpen) renderGateLocal();   // v25: 로그인 전에 공유시트로 담아도 게이트에 개수가 바로 보이게
  if (currentId) renderDetailMeta();
  if (view === "dash") { renderDash(); renderIgPanel(); }
}

function renderHead() {
  var c = state.items.length;
  $("headCount").textContent = c ? c + "개" : "비어 있음";
}

function renderSummary() {
  var list = visibleItems();
  var star = state.items.filter(function (i) { return i.star; }).length;
  var soon = state.items.filter(function (i) { return i.due === "1일 내" || i.due === "3일 내"; }).length;
  var done = state.items.filter(function (i) { return devCount(i) >= 5; }).length;
  var finished = state.items.filter(function (i) { return i.done; }).length;
  var bits = list.length ? ["<b>" + list.length + "</b>개 보는 중"] : ["아직 <b>0</b>개"];
  if (star) bits.push('<span class="sum-star" title="중요 표시한 아이디어">⭐ ' + star + "</span>");
  if (soon) bits.push("급한 기한 " + soon);
  if (done) bits.push("기획 완료 " + done);
  if (finished) bits.push("✓ 업로드 완료 " + finished);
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
var STEP_ORDER = ["1", "2", "3", "4", "5"];
var STEP_LABELS = { "1": "브레인스토밍", "2": "타겟 문제 인식", "3": "해결책", "4": "초반 3초 점검", "5": "최종 기획본" };

/* ── v12: 기획 소요 시간 타이머 ──
   상세 모달 위에서 ▶ 시작을 누르면 1초마다 세고, 일시정지·닫기 때 it.planningSec(초)에 저장한다.
   직접 입력은 분 단위 — "내가 기록 따로 하기". 새 필드는 선택이라 없는 항목도 그대로 뜬다. */
var planTimer = { id: null, tick: null, startedAt: 0 };

function planSecOf(it) {
  var v = Number(it && it.planningSec);
  return isFinite(v) && v > 0 ? Math.round(v) : 0;
}
function fmtPlan(sec) {
  sec = Math.max(0, Math.round(sec || 0));
  var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return h ? h + ":" + pad2(m) + ":" + pad2(s) : pad2(m) + ":" + pad2(s);
}
/* 카드·대시보드용 — "12분" · "1시간 5분" */
function planHuman(sec) {
  sec = Math.max(0, Math.round(sec || 0));
  if (sec < 60) return sec ? "1분 미만" : "0분";
  var m = Math.round(sec / 60);
  if (m < 60) return m + "분";
  var h = Math.floor(m / 60), mm = m % 60;
  return h + "시간" + (mm ? " " + mm + "분" : "");
}
function planRunning(it) { return !!it && planTimer.id === it.id && planTimer.startedAt > 0; }
function planLiveSec(it) {
  if (!it) return 0;
  return planSecOf(it) + (planRunning(it) ? Math.round((Date.now() - planTimer.startedAt) / 1000) : 0);
}
function renderPlanTimer() {
  var el = $("planTime");
  if (!el) return;
  var it = findItem(currentId);
  if (!it) return;
  el.textContent = fmtPlan(planLiveSec(it));
  var run = planRunning(it);
  var b = $("planToggle");
  if (b) {
    b.textContent = run ? "⏸ 일시정지" : (planSecOf(it) ? "▶ 이어서" : "▶ 시작");
    b.classList.toggle("on", run);
    b.setAttribute("aria-pressed", run ? "true" : "false");
  }
  var mi = $("planManual");
  if (mi && document.activeElement !== mi) {
    mi.value = planSecOf(it) ? String(Math.max(1, Math.round(planSecOf(it) / 60))) : "";
  }
}
function startPlanTimer() {
  var it = findItem(currentId);
  if (!it) return;
  if (planRunning(it)) return;
  planTimer.id = it.id;
  planTimer.startedAt = Date.now();
  clearInterval(planTimer.tick);
  planTimer.tick = setInterval(function () {
    var cur = findItem(planTimer.id);
    if (!cur || currentId !== planTimer.id) { savePlanTimer(true); return; }
    renderPlanTimer();
  }, 1000);
  renderPlanTimer();
}
/* 경과분을 it.planningSec에 더하고 저장. 반환값 = 이번에 더한 초 */
function savePlanTimer(silent) {
  var it = findItem(planTimer.id || currentId);
  var add = planTimer.startedAt ? Math.round((Date.now() - planTimer.startedAt) / 1000) : 0;
  clearInterval(planTimer.tick);
  planTimer.tick = null;
  planTimer.startedAt = 0;
  if (!it) return 0;
  if (add > 0) {
    it.planningSec = planSecOf(it) + add;
    it.upd = Date.now();
    saveLocal();
    maybeSync();
    render();
  }
  renderPlanTimer();
  return add;
}
function togglePlanTimer() {
  var it = findItem(currentId);
  if (!it) return;
  if (planRunning(it)) {
    var add = savePlanTimer();
    if (add > 0) toast("기획 시간 " + planHuman(planSecOf(findItem(currentId))) + " 기록했어요");
  } else {
    startPlanTimer();
    toast("기획 타이머 시작 — 다 하면 일시정지나 닫기만 누르면 기록돼요");
  }
}
function applyPlanManual() {
  var it = findItem(currentId);
  if (!it) return;
  var mi = $("planManual");
  var raw = String(mi ? mi.value : "").trim();
  var min = Number(raw);
  if (!raw || !isFinite(min) || min < 0) { toast("분 단위 숫자를 넣어 주세요 — 예: 15"); return; }
  min = Math.max(0, Math.min(600, Math.round(min)));
  var running = planRunning(it);
  it.planningSec = min * 60;
  it.upd = Date.now();
  if (running) planTimer.startedAt = Date.now();   // 직접 입력한 시간부터 다시 센다
  saveLocal();
  maybeSync();
  render();
  renderPlanTimer();
  toast("기획 시간 " + planHuman(it.planningSec) + "으로 기록했어요");
}
function initPlanTimer() {
  if ($("planToggle")) $("planToggle").addEventListener("click", togglePlanTimer);
  if ($("planManualSave")) $("planManualSave").addEventListener("click", applyPlanManual);
  if ($("planManual")) $("planManual").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); applyPlanManual(); }
  });
  /* 탭을 벗어나거나 앱을 닫아도 시간을 읽지 않게 */
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") savePlanTimer(true);
  });
  window.addEventListener("pagehide", function () { savePlanTimer(true); });
}

function openDetail(id) {
  var it = findItem(id);
  if (!it) return;
  hideSaved();                         // v22: 이전 카드의 '저장됨'이 남아 있지 않게
  savePlanTimer(true);                 // 다른 카드에 쓰던 타이머가 있으면 먼저 기록
  currentId = id;
  kwSel = {};
  fillDetail(it);
  planTimer.id = id; planTimer.startedAt = 0;
  $("detailModal").classList.add("open");
  lockScroll(true);
  syncModalViewport();
  showStep("1");
  applyDetailMode(it);                 // v25: 스레드·인스타 스토리 = 메모 전용
  var b = $("dtBody"); if (b) b.scrollTop = 0;
  renderPlanTimer();
  renderDetailTrack(it);
}

/* 카드의 '바로 제작하기' → 그 카드가 지금 해야 할 단계로 바로 열기
   v25: 메모 전용 채널(스레드·인스타 스토리)은 단계가 없으니 그냥 연다 */
function openAtStep(id, step) {
  var it0 = findItem(id);
  openDetail(id);
  if (it0 && isMemoChannel(it0.channel)) return;
  showStep(String(Math.max(1, Math.min(5, Number(step) || 1))));
  applyDetailMode(findItem(id));
}

function closeDetail() {
  hideSaved();                         // v22: '저장됨' 표시도 함께 정리
  savePlanTimer(true);                 // 닫을 때 누적 시간을 저장
  setKbOpen(false);                    // v21: 키보드 컴팩트 모드도 함께 정리
  $("detailModal").classList.remove("open");
  currentId = null;
  lockScroll(false);
}

/* 헤더 우측 상단 ✓ 저장 — 대기 중인 자동 저장을 바로 비우고 저장한 뒤 닫는다 */
function saveDetailNow() {
  clearTimeout(saveTimer);
  maybeSync();
  closeDetail();
  toast("저장했어요 — 다음에 이어서 하면 됩니다");
}

function fillDetail(it) {
  $("dtTitle").textContent = titleOf(it.text) || "아이디어";
  $("dtTitle").title = firstSentenceOf(it.text) || "";
  $("fOrig").value = it.text || "";
  $("fUrl").value = it.url || "";
  $("fCaption").value = it.stage.caption || "";
  $("fCta").value = it.stage.cta || "";
  var _lg = $("capLegacyNote");
  if (_lg) _lg.hidden = !(it.stage.capFromBrain && it.stage.brain && it.stage.caption === it.stage.brain);
  $("fProblem").value = it.stage.problem || "";
  $("fSolution").value = it.stage.solution || "";
  $("fDraftNote").value = it.stage.draft || "";
  $("fPlan").value = it.stage.plan || "";
  if ($("fCaption5")) $("fCaption5").value = it.stage.caption || "";
  if ($("fHook5")) $("fHook5").value = it.stage.hook || "";
  $("fHook").value = it.stage.hook || "";
  ["fYtIntro", "fYtBody", "fYtOutro", "fYtThumb"].forEach(function (id) {
    var el = $(id);
    if (!el) return;
    var key = id.slice(1);
    key = key.charAt(0).toLowerCase() + key.slice(1);   // fYtIntro → ytIntro
    el.value = it.stage[key] || "";
  });
  fillSelect($("dtType"), TYPES, it.type);
  fillSelect($("dtDue"), DUES, it.due);
  fillSelect($("dtChannel"), CHANNELS, it.channel);
  renderChipRow("dtType"); renderChipRow("dtDue"); renderChipRow("dtChannel");
  $("dtStar").classList.toggle("on", !!it.star);
  $("dtStar").style.color = it.star ? "var(--star)" : "var(--sub)";
  $("dtStar").setAttribute("aria-pressed", it.star ? "true" : "false");
  renderDlv(it);
  renderDoneHead(it);
  updateCounts();
  renderHook();
  renderKw();
  renderRefKw();
  renderRefKw4();
  renderBench();
  renderBrief();
  renderDetailMeta();
  autosizeOrig();
  syncOrigRef();
}

function renderDlv(it) {
  document.querySelectorAll("#dlvSeg button").forEach(function (b) {
    b.classList.toggle("on", b.dataset.dlv === (it.deliver || "본문에서 바로"));
  });
}

/* 상세 헤더의 완료 버튼 — '저장 후 닫기'와 헷갈리지 않게 색·문구로 분리 */
function renderDoneHead(it) {
  it = it || findItem(currentId);
  if (!it || !$("dtDoneBtn")) return;
  var on = !!it.done;
  $("dtDoneBtn").classList.toggle("on", on);
  $("dtDoneBtn").setAttribute("aria-pressed", on ? "true" : "false");
  $("dtDoneLabel").textContent = on ? "완료됨" : "완료";
  $("dtDoneBtn").title = on ? "완료 취소 (촬영·편집 완료 표시)" : "촬영·편집 완료로 표시 — 카드에 빨간 줄이 그어집니다";
}

/* 상세 모달 — 제작 단계(기획 · 촬영 · 편집 · 업로드) 원탭 토글 */
function renderDetailTrack(it) {
  var box = $("dtTrack");
  if (!box) return;
  it = it || findItem(currentId);
  if (!it) { box.innerHTML = ""; return; }
  box.innerHTML = '<span class="dt-track-lb">제작 단계</span>' + TK_KINDS.map(function (kind) {
    var d = stageDateOf(it, kind);
    var tip = kind === "plan"
      ? (d ? "3단계 해결책을 처음 쓴 날 " + d : "3단계 해결책을 쓰면 자동으로 기록돼요 (누르면 3단계로)")
      : (d ? TK_LB[kind] + " " + d + " — 누르면 해제" : "누르면 오늘로 기록");
    return '<button class="tk-pill ' + kind + (d ? " on" : " off") + '" type="button" data-dtk="' + kind + '" data-id="' + esc(it.id) + '" aria-pressed="' + (d ? "true" : "false") + '" title="' + esc(tip) + '">'
      + TK_LB[kind] + (d ? " " + esc(shortDate(d)) : "") + "</button>";
  }).join("");
}

function renderDetailMeta() {
  var it = findItem(currentId);
  if (!it) return;
  var d = devCount(it);
  $("dtMeta").textContent = nowLabel(it.upd || it.createdAt)
    + (isMemoChannel(it.channel) ? " · 메모" : isYtChannel(it.channel) ? " · 유튜브 틀 " + ytFilled(it) + "/4" : " · 디벨롭 " + d + "/5")
    + (it.done ? " · ✓ 업로드 완료" + (it.uploadDate ? " " + shortDate(it.uploadDate) : "") : "") + (it.url ? " · 링크 있음" : "");
  $("dtStar").classList.toggle("on", !!it.star);
  $("dtStar").style.color = it.star ? "var(--star)" : "var(--sub)";
  $("dtStar").setAttribute("aria-pressed", it.star ? "true" : "false");
  renderDoneHead(it);
  renderDetailTrack(it);
  renderPlanTimer();
  syncChipRows(["dtType", "dtDue", "dtChannel"]);
  document.querySelectorAll("#dtSteps button").forEach(function (b) {
    var k = b.dataset.step;
    var filled = k === "1" ? !!((it.text || it.memo || "").trim())
      : k === "2" ? !!(it.stage.problem || "").trim()
        : k === "3" ? !!(it.stage.solution || "").trim()
          : k === "4" ? !!(it.stage.hook || "").trim() || !!(it.kw.length || it.bench.length)
            : !!(it.stage.plan || "").trim();
    b.classList.toggle("filled", filled);
  });
  applyDetailMode(it);        // v25: 채널을 바꾸면 메모 전용 ↔ 5단계 모드가 바로 전환
}

/* ── v25: 채널별 상세 화면 분기 ──
   인스타 콘텐츠·유튜브 미드폼 = 1~5단계 기획 흐름 그대로,
   스레드·인스타 스토리      = 단계 없이 '메모 + 참고 링크'만 있는 심플한 화면.
   숨기기만 하고 저장된 stage 데이터는 한 글자도 지우지 않는다 —
   채널을 인스타 콘텐츠로 되돌리면 그대로 다시 나타난다. */
/* ── v25: 스레드 첫 줄 — 12가지 훅 심리 가벼운 체크 ── */
function firstLineOf(txt) {
  var lines = String(txt || "").split(/\r?\n/);
  for (var i = 0; i < lines.length; i++) if (lines[i].trim()) return lines[i].trim();
  return "";
}
function renderFirstLineCheck(it) {
  it = it || findItem(currentId);
  var threadOn = !!it && it.channel === "스레드";
  var ytOn = !!it && isYtChannel(it.channel);
  paintFirstLine($("flCheck"), $("flText"), threadOn, threadOn && $("fOrig") ? firstLineOf($("fOrig").value) : "",
    "첫 줄을 쓰면 <b>12가지 훅 심리</b> 중 몇 개가 걸리는지 바로 보여드려요.");
  paintFirstLine($("flCheckYt"), $("flTextYt"), ytOn, ytOn && $("fYtIntro") ? firstLineOf($("fYtIntro").value) : "",
    "도입부 첫 문장을 쓰면 <b>12가지 훅 심리</b> 중 몇 개가 걸리는지 보여드려요.");
}
function paintFirstLine(box, out, on, line, idleText) {
  if (!box || !out) return;
  box.hidden = !on;
  if (!on) return;
  if (!line) {
    out.className = "fl-tx";
    out.innerHTML = idleText;
    return;
  }
  var rep = psychReport(line);
  if (!rep.count) {
    out.className = "fl-tx warn";
    out.innerHTML = "첫 줄 후킹 심리 <b>0개</b> — 숫자·손실 경고·통념 반박 중 하나를 넣어 보세요.";
    return;
  }
  var names = rep.hits.slice(0, 3).map(function (p) { return p.name; }).join(" · ");
  out.className = "fl-tx ok";
  out.innerHTML = "첫 줄 후킹 심리 <b>" + rep.count + "개</b> 적중 · " + esc(names)
    + (rep.hits.length > 3 ? " 외 " + (rep.hits.length - 3) : "");
}

function applyDetailMode(it) {
  var sheet = $("detailSheet");
  if (!sheet) return false;
  it = it || findItem(currentId);
  var memo = !!it && isMemoChannel(it.channel);
  var yt = !!it && isYtChannel(it.channel);
  var was = sheet.classList.contains("memo-mode");
  var wasYt = sheet.classList.contains("yt-mode");
  sheet.classList.toggle("memo-mode", memo);
  sheet.classList.toggle("yt-mode", yt);
  sheet.classList.toggle("thread-mode", !!it && it.channel === "스레드");   // v25: 스레드 전용 포맷 가이드
  var lbl = $("origLabel");
  if (lbl) lbl.textContent = memo ? "메모" : "처음 던진 원문";
  var ta = $("fOrig");
  if (ta) ta.placeholder = memo
    ? "여기에 메모를 바로 남기세요 — 스레드·스토리 초안, 떠오른 한 줄"
    : yt ? "이 영상으로 풀 소재·아이디어·레퍼런스 한 줄" : "처음 던진 한 줄";
  if (memo && (!was || currentStep !== "1")) showStep("1");
  if (yt && (!wasYt || currentStep !== "1")) showStep("1");
  if (memo) autosizeOrig();
  renderFirstLineCheck(it);
  return memo;
}

/* v8 — '처음 던진 원문' 칸이 내용만큼 세로로 늘어나게 (칸 안 스크롤 없이 한눈에 보이도록) */
function autosizeTa(el) {
  if (!el || el.tagName !== "TEXTAREA" || !el.offsetParent) return;
  var maxH = parseFloat(getComputedStyle(el).maxHeight);
  el.style.height = "auto";
  var want = el.scrollHeight;
  var capped = isFinite(maxH) && maxH > 0 && want > maxH;
  el.style.height = (capped ? maxH : want) + "px";
  el.style.overflowY = capped ? "auto" : "hidden";
}
function autosizeOrig() { autosizeTa($("fOrig")); }

/* ── v14: 2·3·4단계 맨 위 '💡 처음 던진 원문' 참고 박스 ──
   1단계의 #fOrig 값을 읽기 전용으로 그대로 보여 준다. 1단계에서 고치면
   applyField('fOrig') → syncOrigRef()로 2·3·4단계 박스에도 바로 반영된다.
   비었으면 제목(첫 문장) → 그것도 없으면 안내 문구. */
var ORIG_REF_IDS = ["origRef2", "origRef3", "origRef4"];

function origRefSource() {
  var orig = ($("fOrig") && $("fOrig").value || "").trim();
  if (orig) return { text: orig, empty: false };
  var it = findItem(currentId);
  var t = it ? (firstSentenceOf(it.text || "") || "") : "";
  if (t) return { text: t, empty: false };
  return { text: "1단계 ‘브레인스토밍’의 ‘처음 던진 원문’에 적은 내용이 여기에 그대로 보여요.", empty: true };
}

function syncOrigRef() {
  var src = origRefSource();
  ORIG_REF_IDS.forEach(function (id) {
    var box = $(id);
    if (!box) return;
    var p = box.querySelector(".orig-ref-text");
    if (p && p.textContent !== src.text) { p.textContent = src.text; p.scrollTop = 0; }
    box.classList.toggle("empty", !!src.empty);
    var b = box.querySelector("[data-orig-toggle]");
    if (b) b.hidden = !!src.empty;
  });
}

function initOrigRef() {
  document.querySelectorAll("[data-orig-toggle]").forEach(function (b) {
    b.addEventListener("click", function () {
      var box = b.closest(".orig-ref");
      if (!box) return;
      var collapsed = box.classList.toggle("collapsed");
      b.textContent = collapsed ? "펼치기" : "접기";
      b.setAttribute("aria-expanded", collapsed ? "false" : "true");
      b.title = collapsed ? "펼치기" : "접기";
    });
  });
}

function updateCounts() {
  var map = { cOrig: "fOrig", cCaption: "fCaption", cCaption3: "fCaption3", cCaption5: "fCaption5", cCta: "fCta", cProblem: "fProblem", cSolution: "fSolution", cDraft: "fDraftNote", cPlan: "fPlan", cHook: "fHook", cHook5: "fHook5" };
  /* 캡션·CTA 메모는 릴스로 읽는 글이 아니고, 2단계(문제)·3단계(해결책·수정방향·캡션 디벨롭) 칸은
     기획용 메모라서 글자수만 (🎙️ 나레이션 없음 — 사은 님 요청)
     🎙️는 1단계 원문·4단계 훅·5단계 최종 기획본에만 남깁니다. */
  var charsOnly = { cCaption: 1, cCaption3: 1, cCaption5: 1, cCta: 1, cProblem: 1, cSolution: 1, cDraft: 1, cHook5: 1 };
  for (var k in map) {
    var el = $(k), src = $(map[k]);
    if (el && src) el.textContent = charsOnly[k] ? charCounter(src.value) : narrCounter(src.value);
  }
}

function showStep(step) {
  currentStep = step;
  var ytMode = $("detailSheet") && $("detailSheet").classList.contains("yt-mode");
  document.querySelectorAll("#dtBody section[data-panel]").forEach(function (s) {
    /* v25: 유튜브 모드에는 1단계(원문·링크)와 전용 4블록만 보인다 */
    s.hidden = ytMode ? (s.dataset.panel !== "1" && s.dataset.panel !== "yt") : s.dataset.panel !== step;
  });
  document.querySelectorAll("#dtSteps button").forEach(function (b) {
    b.classList.toggle("on", b.dataset.step === step);
  });
  var i = STEP_ORDER.indexOf(step);
  if (i < 0) i = 0;
  $("dtStepInfo").textContent = (i + 1) + "/" + STEP_ORDER.length + " · " + (STEP_LABELS[step] || "");
  $("dtPrev").disabled = i === 0;
  $("dtPrev").style.opacity = i === 0 ? ".4" : "1";
  $("dtNext").textContent = i === STEP_ORDER.length - 1 ? "저장 후 닫기" : "다음 →";
  if (step === "4") { renderRefKw4(); renderBench(); renderYtState(); renderHook(); }
  if (step === "5") { renderBrief(); seedPlanFrom3(findItem(currentId)); syncCaption5(findItem(currentId)); syncHook5(findItem(currentId)); }
  if (step === "3") { var it3 = findItem(currentId); if (it3) { renderDlv(it3); seedDraftFromOrig(it3); syncCaption3(it3); } }
  if (step === "1") autosizeOrig();
  syncOrigRef();                       // v14: 2·3·4단계 맨 위 ‘처음 던진 원문’ 참고 박스
  $("dtBody").scrollTop = 0;
  centerStepTab(document.querySelector("#dtSteps button.on"));
}

/* 활성 단계 탭이 스텝 바 가운데로 오도록 (모바일에서 밖으로 밀리지 않게) */
function centerStepTab(btn) {
  var nav = $("dtSteps");
  if (!nav || !btn) return;
  var nb = nav.getBoundingClientRect(), bb = btn.getBoundingClientRect();
  if (!nb.width) return;
  var delta = (bb.left - nb.left) - (nav.clientWidth - bb.width) / 2;
  var target = Math.max(0, nav.scrollLeft + delta);
  try { nav.scrollTo({ left: target, behavior: "smooth" }); }
  catch (e) { nav.scrollLeft = target; }
  if (typeof btn.scrollIntoView === "function" && Math.abs(nav.scrollLeft - target) < 1) {
    try { btn.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" }); } catch (e2) {}
  }
}

/* 5단계 — 1~4단계 요약 */
function renderBrief() {
  var it = findItem(currentId);
  var box = $("planBriefBody");
  if (!it || !box) return;
  function row(label, val) {
    val = String(val || "").trim();
    return '<div class="brief-row"><b>' + esc(label) + "</b><span>" + (val ? esc(cut(val, 220)) : '<i class="none">아직 없음</i>') + "</span></div>";
  }
  box.innerHTML = row("① 초안", it.text)
    + row("① 캡션 메모", it.stage.caption)
    + row("① CTA 방향", it.stage.cta)
    + row("② 타겟 문제", it.stage.problem)
    + row("③ 해결책 (" + (it.deliver || "본문에서 바로") + ")", it.stage.solution)
    + row("③ 기획본 디벨롭", it.stage.draft)
    + row("④ 내 초반 3초 첫 문장", it.stage.hook)
    + (it.kw && it.kw.length ? row("④ 키워드", it.kw.join(" · ")) : "");
}

var FIELD_MAP = {
  fOrig: "text", fUrl: "url", fCaption: "stage.caption", fCta: "stage.cta",
  fProblem: "stage.problem", fSolution: "stage.solution", fDraftNote: "stage.draft",
  fPlan: "stage.plan", fHook: "stage.hook",
  fCaption3: "stage.caption",           /* v17: 3단계 캡션 디벨롭 — 1단계 캡션과 같은 값 */
  fCaption5: "stage.caption",           /* v24: 5단계 최종 캡션 — 1·3단계와 같은 값 */
  fHook5: "stage.hook",               /* v24: 5단계 '내가 완성한 초반 3초' — 4단계 훅과 같은 값 */
  /* v25: 유튜브 미드폼 전용 4블록 */
  fYtIntro: "stage.ytIntro", fYtBody: "stage.ytBody", fYtOutro: "stage.ytOutro", fYtThumb: "stage.ytThumb"
};

function applyField(id, val) {
  var it = findItem(currentId);
  if (!it) return;
  var path = FIELD_MAP[id];
  if (path === "stage.brain") it.stage.brain = val;
  else if (path.indexOf("stage.") === 0) it.stage[path.slice(6)] = val;
  else it[path] = val;
  it.upd = Date.now();
  /* v9: 3단계 '해결책'을 처음 쓴 순간을 기획 완료로 기록한다 (한 번만) */
  if (id === "fSolution" && !isoDay(it.plannedAt) && String(val || "").trim()) {
    it.plannedAt = todayKey();
    toast("기획 완료로 기록했어요 · " + shortDate(it.plannedAt) + " (3단계 해결책)");
    if (view === "dash") renderTrack();
  }
  if (id === "fOrig") {
    $("dtTitle").textContent = titleOf(val) || "아이디어";
    $("dtTitle").title = firstSentenceOf(val) || "";
    syncOrigRef();                     // v14: 2·3·4단계 참고 박스에도 바로 반영
  }
  /* v17/v24: 캡션은 1단계(#fCaption)·3단계(#fCaption3)·5단계(#fCaption5)가 같은 값 — 하나를 고치면 나머지도 맞춘다 */
  if (id === "fCaption" || id === "fCaption3" || id === "fCaption5") {
    ["fCaption", "fCaption3", "fCaption5"].forEach(function (fid) {
      var el = $(fid);
      if (el && el.value !== val) el.value = val;
    });
  }
  /* v24: 초반 3초 문장은 4단계(#fHook)·5단계(#fHook5)가 같은 값 */
  if (id === "fHook" || id === "fHook5") {
    ["fHook", "fHook5"].forEach(function (fid) {
      var el = $(fid);
      if (el && el.value !== val) el.value = val;
    });
    renderPlanHookNote();
    /* 자동 채움 상태의 기획본이면 [훅] 줄도 따라 바뀌게 */
    var itH = findItem(currentId);
    if (itH && itH.planAuto && currentStep === "5") seedPlanFrom3(itH);
  }
  /* v24: 사용자가 5단계 기획본을 직접 고쳤으면 자동 채움을 멈춤(다시 덮어쓰지 않는다) */
  if (id === "fPlan") it.planAuto = false;
  if (!it.kwEdited) {
    it.kwAuto = extractKeywords(kwSource(it));
    var manual = it.kwManual || [];
    it.kw = uniqList(manual.concat(it.kwAuto), 10);
    if (currentStep === "4") renderRefKw4();
  }
  updateCounts();
  renderHook();
  if (currentStep === "5") renderBrief();
  renderRefKw();
  renderDetailMeta();
  renderList(); renderSummary(); renderHead();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 320);
}

/* v22: '저장됨'은 헤더의 고정 자리에서 visibility만 토글한다 — 레이아웃 시프트 0.
   (예전엔 칩 줄 안에서 hidden 토글 → 칩 줄·타이머·본문이 32px씩 들썩였음) */
var savedTimer = 0;
function flashSaved() {
  var el = $("dtSaved");
  if (!el) return;
  el.classList.add("on");
  clearTimeout(savedTimer);
  savedTimer = setTimeout(function () { el.classList.remove("on"); }, 1200);
}
function hideSaved() {
  var el = $("dtSaved");
  clearTimeout(savedTimer);
  if (el) el.classList.remove("on");
}

var hookSugCache = [];

/* ── v17: 3단계 '초안 그대로 갈지' 칸에 1단계 원문을 초안으로 채운다 ──
   · 이미 적어 둔 값(draft)이 있으면 절대 덮어쓰지 않는다
   · 한 번 채운 항목은 draftSeeded로 표시해, 사용자가 지운 뒤 다시 채워지지 않게 한다
   · '↺ 원문 다시 불러오기'를 누르면 언제든 1단계 원문으로 덮어쓴다 */
function draftEqualsOrig(it) {
  if (!it) return false;
  var d = String(it.stage.draft || "").trim();
  var o = String(it.text || "").trim();
  return !!d && d === o;
}
function renderDraftSeedNote(it) {
  var el = $("draftSeedNote");
  if (!el) return;
  el.hidden = !draftEqualsOrig(it);
}

/* v17: 3단계 '💬 캡션 디벨롭' — 1단계에 적어 둔 캡션(stage.caption)을 그대로 가져와 바로 다듬게 한다 */
function syncCaption3(it) {
  var el = $("fCaption3");
  if (!el) return;
  it = it || findItem(currentId);
  var v = (it && it.stage && it.stage.caption) || "";
  if (el.value !== v) el.value = v;
  updateCounts();
}
/* ── v24: 5단계 '최종 기획본' ← 3단계 해결책·기획본 디벨롭 연결 ──
   · 3단계에서 다듬은 내용을 [훅]/[본문]/[3단계 메모]/[CTA] 모양으로 합쳐 최종 기획본에 "채워 준다".
   · 사용자가 5단계를 직접 고치면 planAuto=false 로 바뀌고 그 뒤로는 절대 건드리지 않는다.
     (일해 둔 글이 사라지는 걸 가장 싫어하기 때문에, 덮어쓰기는 오직 빈 칸이거나 자기가 자동 채움값일 때만)
   · '↺ 3단계 수정본으로 다시 채우기'는 언제든 누를 수 있고, 직접 쓴 글이 있으면 확인을 먼저 받는다. */
function planFrom3(it) {
  if (!it) return "";
  var s = it.stage || {};
  var hook = String(s.hook || "").trim();
  var sol = String(s.solution || "").trim();
  var dev = String(s.draft || "").trim();
  var cta = String(s.cta || "").trim();
  var blocks = [];
  if (hook) blocks.push("[훅] " + hook);
  if (sol) blocks.push("[본문] " + sol);
  if (dev) blocks.push("[3단계 메모] " + dev);
  if (cta) blocks.push("[CTA] " + cta);
  return blocks.join("\n\n");
}

function renderPlanSrcNote(it) {
  var note = $("planSrcNote"), btn = $("planReloadBtn");
  if (!note) return;
  var has3 = !!(it && planFrom3(it));
  if (btn) btn.hidden = !has3;
  if (!has3) {
    note.textContent = "3단계 ‘해결책’이나 ‘기획본 디벨롭’을 쓰면 그대로 여기로 가져와 바로 다듬을 수 있어요.";
    return;
  }
  note.textContent = (it && it.planAuto)
    ? "3단계에서 다듬은 내용을 그대로 가져왔어요 — 여기서 바로 고치면 돼요."
    : "5단계에 직접 쓴 글이에요. 3단계 수정본으로 다시 채우려면 오른쪽 버튼을 눌러 주세요.";
}

/* 5단계를 열 때: 비었거나 자동 채움값이면 3단계 내용으로 (다시) 채운다 */
function seedPlanFrom3(it) {
  it = it || findItem(currentId);
  var ta = $("fPlan");
  renderPlanSrcNote(it);
  if (!it || !ta) return false;
  var composed = planFrom3(it);
  var cur = String(it.stage.plan || "").trim();
  var curSame = ta.value.trim() === composed;
  if (!composed) {
    if (curSame) { ta.value = ""; it.stage.plan = ""; it.planAuto = false; }
    return false;
  }
  /* 사용자가 쓴 글이 살아 있으면 건드리지 않는다 */
  var keep = cur && !it.planAuto;
  if (keep) return false;
  if (ta.value !== composed) ta.value = composed;
  if (it.stage.plan !== composed) {
    it.stage.plan = composed;
    it.planAuto = true;
    it.upd = Date.now();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 250);
  }
  updateCounts();
  renderPlanSrcNote(it);
  return true;
}

/* '↺ 3단계 수정본으로 다시 채우기' — 직접 쓴 글이 있으면 확인을 받고 바꾼다 */
function reloadPlanFrom3() {
  var it = findItem(currentId);
  var ta = $("fPlan");
  if (!it || !ta) return;
  var composed = planFrom3(it);
  if (!composed) { toast("3단계 ‘해결책’에 먼저 내용을 적어 주세요"); return; }
  var cur = String(it.stage.plan || "").trim();
  if (cur && !it.planAuto && !cur.startsWith(composed.slice(0, 12))) {
    var ok = window.confirm("5단계에 직접 쓴 글이 있어요.\n3단계 수정본으로 바꾸면 지금 글은 사라집니다.\n바꿀까요?");
    if (!ok) return;
  }
  ta.value = composed;
  applyField("fPlan", composed);
  it.planAuto = true;
  renderPlanSrcNote(it);
  toast("↺ 3단계 수정본을 최종 기획본에 다시 채웠어요");
}

/* v24: 5단계 '최종 캐션' — 1·3단계와 같은 값 */
function syncCaption5(it) {
  var el = $("fCaption5");
  if (!el) return;
  it = it || findItem(currentId);
  var v = (it && it.stage && it.stage.caption) || "";
  if (el.value !== v) el.value = v;
  updateCounts();
}

/* ── v24: 5단계 맨 위 '내가 완성한 초반 3초' (4단계 훅과 같은 값) ── */
function syncHook5(it) {
  var el = $("fHook5");
  if (!el) return;
  it = it || findItem(currentId);
  var v = (it && it.stage && it.stage.hook) || "";
  if (el.value !== v) el.value = v;
  updateCounts();
  renderPlanHookNote();
}
function renderPlanHookNote() {
  var note = $("planHookSrc"), card = $("planHookCard");
  var btn = $("planHookToPlan"), cbtn = $("planHookCopy");
  var it = findItem(currentId);
  var v = String((it && it.stage && it.stage.hook) || "").trim();
  if (card) card.classList.toggle("empty", !v);
  if (btn) btn.hidden = !v;
  if (cbtn) cbtn.hidden = !v;
  if (!note) return;
  note.textContent = v ? "4단계에서 쓴 첫 문장 · " + charCounter(v) : "4단계에서 아직 안 썼어요";
}
function hookToPlan() {
  var it = findItem(currentId);
  var ta = $("fPlan");
  if (!it || !ta) return;
  var hook = String(it.stage.hook || "").trim();
  if (!hook) { toast("4단계에서 초반 3초 문장을 먼저 적어 주세요"); return; }
  var line = "[훅] " + hook;
  var cur = ta.value;
  var out;
  if (/^\[훅\][^\n]*/m.test(cur)) out = cur.replace(/^\[훅\][^\n]*/m, line);
  else out = cur.trim() ? line + "\n\n" + cur.trim() : line;
  ta.value = out;
  applyField("fPlan", out);
  it.planAuto = false;
  renderPlanSrcNote(it);
  toast("최종 기획본 [훅] 줄에 넣었어요");
}

function seedDraftFromOrig(it) {
  it = it || findItem(currentId);
  var ta = $("fDraftNote");
  if (!it || !ta) return false;
  var orig = String(it.text || "").trim();
  var cur = String(it.stage.draft || "").trim();
  if (!cur && orig && !it.draftSeeded) {
    it.draftSeeded = true;
    ta.value = orig;
    applyField("fDraftNote", orig);
    renderDraftSeedNote(it);
    return true;
  }
  renderDraftSeedNote(it);
  return false;
}
function reloadDraftFromOrig() {
  var it = findItem(currentId);
  var ta = $("fDraftNote");
  if (!it || !ta) return;
  var orig = String(it.text || "").trim();
  if (!orig) { toast("1단계 ‘처음 던진 원문’이 비어 있어요"); return; }
  ta.value = orig;
  applyField("fDraftNote", orig);
  it.draftSeeded = true;
  renderDraftSeedNote(it);
  toast("↺ 1단계 원문을 이 칸에 다시 불러왔어요");
}

function renderHook() {
  var it = findItem(currentId);
  if (!it) return;
  var r = hookReport(it.stage.hook);
  $("cHook").textContent = r.len + "자 · " + narrLabel(it.stage.hook || "");

  /* ── v17: 12가지 훅 심리 중 어디에 해당하는지만 보여준다 (후킹 강도 점수·! 체크 목록은 없앰) ── */
  var psy = r.psych || { hits: [], missing: HOOK_PSY.slice(), count: 0, score: 0 };
  if ($("psyVerdict")) {
    var vb = $("psyVerdict");
    if (!r.len) {
      vb.className = "psy-verdict";
      vb.innerHTML = "문장을 쓰면 12가지 훅 심리 중 <b>어디에 해당하는지</b> 바로 알려드려요.";
    } else if (psy.hits.length) {
      vb.className = "psy-verdict hit";
      vb.innerHTML = "✅ " + psy.hits.map(function (p) {
        return (HOOK_PSY.indexOf(p) + 1) + "번 " + esc(p.name);
      }).join(" · ") + "에 해당해요!"
        + " <span class=\"psy-verdict-sub\">이 심리들이 첫 문장에 살아 있어요.</span>";
    } else {
      vb.className = "psy-verdict miss";
      vb.innerHTML = "🚨 삐빅! 12가지 훅 심리에 <b>전혀 해당이 안 돼요.</b> "
        + "숫자·질문·손실·금기 중 하나를 첫 문장에 넣어 볼까요?";
    }
  }
  if ($("psyScoreTxt")) {
    $("psyScoreTxt").textContent = r.len
      ? ("12가지 중 " + psy.count + "개 해당 · " + (psy.count ? "아래 칩에 표시해 뒀어요" : "해당하는 심리가 없어요"))
      : "문장을 쓰면 12가지 중 몇 개가 걸리는지 보여드려요";
  }
  if ($("psyGrid")) {
    $("psyGrid").innerHTML = HOOK_PSY.map(function (p) {
      var hit = psy.hits.indexOf(p) !== -1;
      var sug = benchFocusPsy.indexOf(p.name) !== -1;
      return '<span class="psy' + (hit ? " hit" : "") + (sug ? " sug" : "") + '" title="' + esc(p.tip) + " · 예: " + esc(p.ex) + '">'
        + "<b>" + (hit ? "✓ " : (sug ? "★ " : "")) + esc(p.name) + "</b><span>" + esc(p.tag) + "</span></span>";
    }).join("");
  }
  if ($("psyTip")) {
    var miss = psy.missing.slice(0, 3);
    $("psyTip").innerHTML = !r.len
      ? "<b>아직 문장이 없어요.</b> 아래 추천 문구에서 하나 골라 넣고, 12가지 심리 중 몇 개가 걸리는지 보세요."
      : (psy.count === 0
        ? "<b>지금은 해당하는 심리가 하나도 없어요.</b> 아래 추천 문구 중 하나를 그대로 쓰면 바로 걸립니다."
        : (miss.length
          ? "<b>더 세게 만들려면?</b> 빠진 심리 중 하나만 더해 보세요 — " + miss.map(function (p) {
            return "<b>" + esc(p.name) + "</b> " + esc(p.ex);
          }).join(" &nbsp;·&nbsp; ")
          : "<b>12가지 심리가 모두 들어갔어요.</b> 이 문장은 거의 모든 심리를 건드립니다. 이대로 가세요."));
  }
  /* ── 추천 후킹 문구 ── */
  hookSugCache = hookSuggest(it);
  if ($("hookSug")) {
    $("hookSug").innerHTML = hookSugCache.map(function (sg, i) {
      return '<div class="sug"><div class="sug-top"><span class="sug-psy">' + esc(sg.name) + '</span><span class="sug-tag">' + esc(sg.tag) + "</span>"
        + '<button class="btn-line sug-use" type="button" data-hookuse="' + i + '">이 문장 쓰기</button></div>'
        + '<div class="sug-text">' + esc(sg.text) + "</div></div>";
    }).join("");
  }
}

/* ── 키워드 ── */
function renderKw() {
  var box = $("kwChips");
  if (!box) return;
  var it = findItem(currentId);
  if (!it) return;
  var list = it.kw.length ? it.kw : it.kwAuto;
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

/* ── 1단계: 레퍼런스 링크 + 내 키워드로 바로 벤치마크 찾기 (v23: 키워드 그대로 + Shorts 필터) ──
   원문·캡션·CTA에서 뽑은 키워드를 칩으로 보여 주고, 누르면 그 키워드의
   유튜브 Shorts 검색을 새 창으로 연다. (v23: 검색어는 키워드만 — ' shorts' 붙이지 않음) */
/* v11 — 키워드 추출에 넣는 글: 제목 + 원문 + 메모 + 단계별 글 + 직접 넣은 태그 */
function kwSource(it) {
  if (!it) return "";
  var st = it.stage || {};
  return [
    titleOf(it.text), it.text, it.memo,
    st.caption, st.cta, st.problem, st.solution, st.draft, st.hook, st.plan, st.brain,
    (it.kwManual || []).join(" ")
  ].join("\n");
}
function refKeywords(it) {
  it = it || findItem(currentId);
  if (!it) return [];
  var list = (it.kw && it.kw.length) ? it.kw.slice() : (it.kwAuto || []).slice();
  if (!list.length) list = extractKeywords(kwSource(it), 7);
  return list.slice(0, 7);
}
function renderRefKw() {
  var box = $("refKwChips");
  if (!box) return;
  var it = findItem(currentId);
  var list = refKeywords(it);
  if (!list.length) {
    box.innerHTML = '<div class="refkw-empty">원문에 한 줄만 써도 키워드가 자동으로 뽑혀요</div>';
    if ($("refKwNote")) $("refKwNote").textContent = "키워드가 생기면 눌러서 그 키워드의 유튜브 Shorts로 바로 찾아볼 수 있어요.";
    return;
  }
  box.innerHTML = list.map(function (k) {
    return '<button class="refkw-chip" type="button" data-refkw="' + esc(k) + '" title="' + esc("'" + k + "' 유튜브 Shorts로 열기") + '">'
      + esc(k)
      + '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg></button>';
  }).join("");
  if ($("refKwNote")) $("refKwNote").textContent = "키워드를 누르면 그 키워드의 유튜브 Shorts로 바로 열려요 · 조회수를 보며 고르세요";
}
/* ── v23: 유튜브 Shorts 링크 (1·4단계 키워드 칩 공통) ──
   예전에는 검색어에 ' shorts'를 붙이고 sp=CAMSAhAB(동영상+조회수)를 썼기 때문에
   검색창에 'AI시대 shorts'가 보이고 결과에는 정식 영상만 나왔다.
   v23부터 검색어는 키워드 그대로 두고, 유튜브 자체 필터를 sp로 넘긴다.
     sp=EgIQCQ%3D%3D → 구분: Shorts 동영상 (키워드 그대로 검색됨)
   ── Shorts '조회수순'은 못 쓴다 (2026-12-17 실제 유튜브로 확인) ──
   유튜브 필터 화면에서 [Shorts 동영상] + [인기도]를 직접 누르면 주소가
   sp=CAMSAhAJ 가 되지만, 그 주소로 열면 '검색결과가 없습니다'만 뜨고 목록이 비어 있다.
   (AI시대·인공지능·마케팅·자기계발·릴스·인스타그램·부업 모두 동일,
     Shorts+업로드날짜(CAESAhAJ)·Shorts만(EgIQCQ==)은 정상으로 나옴
     → 유튜브가 Shorts 결과에는 인기도 정렬을 주지 않는 것으로 보인다.)
   그래서 칩은 '키워드 그대로 + Shorts'로 열고, 조회수는 영상마다 표시된 값을 보고 고르게 한다. */
var YT_SHORTS_SP = "EgIQCQ%3D%3D";
function ytShortsUrl(k) {
  return "https://www.youtube.com/results?search_query="
    + encodeURIComponent(String(k || "").trim()) + "&sp=" + YT_SHORTS_SP;
}
/* 칩 → 유튜브 Shorts (검색어는 키워드만, 필터는 sp로) */
function refKwUrl(k) {
  return ytShortsUrl(k);
}
function openRefKw(k) {
  k = String(k || "").trim();
  if (!k) return;
  window.open(refKwUrl(k), "_blank", "noopener");
  toast("'" + k + "' 유튜브 Shorts로 열었어요 — 조회수를 보며 골라보세요");
}

/* ── v17: 4단계 키워드 카드 (1단계와 같은 모양·같은 동작) ──
   키워드를 누르면 바로 그 키워드의 유튜브 Shorts로 열린다.
   '+ 키워드 더 뽑기'를 누르면 1~3단계 글에서 8~12개까지 더 뽑는다. */
var REFKW4_MAX = 12, REFKW4_BASE = 8;
function refKw4List(it) {
  it = it || findItem(currentId);
  if (!it) return [];
  var list = (it.kw && it.kw.length) ? it.kw.slice() : (it.kwAuto || []).slice();
  if (!list.length) list = extractKeywords(kwSource(it), 7);
  return list.slice(0, it.kwMore ? REFKW4_MAX : REFKW4_BASE);
}
function renderRefKw4() {
  var box = $("refKw4Chips");
  if (!box) return;
  var it = findItem(currentId);
  var list = refKw4List(it);
  if (!list.length) {
    box.innerHTML = '<div class="refkw-empty">원문에 한 줄만 써도 키워드가 자동으로 뽑혀요</div>';
    if ($("refKw4Hint")) $("refKw4Hint").textContent = "1~3단계 글에서 뽑은 키워드";
    return;
  }
  box.innerHTML = list.map(function (k) {
    return '<button class="refkw-chip" type="button" data-refkw4="' + esc(k) + '" title="' + esc(k + " 유튜브 Shorts로 열기") + '">'
      + esc(k)
      + '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg></button>';
  }).join("");
  if ($("refKw4Hint")) $("refKw4Hint").textContent = "지금 " + list.length + "개 · 눌러서 바로 유튜브로";
  if ($("refKw4Note")) $("refKw4Note").textContent = "키워드를 누르면 그 키워드의 유튜브 Shorts로 바로 열려요 · 조회수를 보며 고르세요";
}
function expandKeywords() {
  var it = findItem(currentId);
  if (!it) return;
  var more = extractKeywords(kwSource(it), REFKW4_MAX);
  it.kwAuto = uniqList((it.kwAuto || []).concat(more), 14);
  it.kw = uniqList((it.kwManual || []).concat(it.kwAuto), 14);
  it.kwMore = true;
  it.upd = Date.now();
  renderRefKw4(); renderRefKw(); renderDetailMeta();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 250);
  var n = refKw4List(it).length;
  toast("키워드를 " + n + "개까지 더 뽑았어요 — 아무거나 눌러 유튜브로 넘어가세요");
}

/* ── 벤치마크 (v17: '초반 3초 참고 콘텐츠' — 적은 문장의 터진 심리를 해설) ── */
var benchFocusPsy = [];

function benchPsyHtml(b) {
  var s = String((b && b.memo) || "").trim();
  if (!s) {
    return '<div class="bench-psy">참고 영상의 초반 3초 문장을 적으면 <b>왜 그 문장에 시선이 멈줼는지</b> 바로 해설해 드려요.</div>';
  }
  var rep = psychReport(s);
  if (!rep.hits.length) {
    return '<div class="bench-psy miss">🚨 삐빅! 12가지 훅 심리 중 뚜렷이 걸리는 포인트가 안 보여요. 숫자·질문·손실·반전 중 하나가 들어갔는지 다시 적어 보세요.</div>';
  }
  var names = rep.hits.map(function (p) { return p.name; });
  benchFocusPsy = names;
  var lines = rep.hits.slice(0, 3).map(function (p) {
    return "<li><b>" + esc(p.name) + "</b> — " + esc(p.tip) + "</li>";
  }).join("");
  return '<div class="bench-psy hit"><div class="bench-psy-head">🧠 터진 심리 해설</div><ul>' + lines + "</ul>"
    + '<div class="bench-psy-cta">✍️ 방금 찾은 <b>[' + esc(names.join(" · ")) + "]</b> 심리를 똑같이 자극해서 내 문장을 써 보세요!"
    + '<button class="btn-line bench-mine" type="button" data-benchmine="' + esc(b.id) + '">내 초반 3초 문장 만들기</button></div></div>';
}

function renderBench() {
  var it = findItem(currentId);
  if (!it) return;
  var box = $("benchList");
  if (!box) return;
  if (!it.bench.length) {
    box.innerHTML = '<div class="kw-empty">아직 담아둔 초반 3초 참고 콘텐츠가 없어요. 참고할 영상 URL을 아래에 붙여넣어 보세요.</div>';
    return;
  }
  box.innerHTML = it.bench.map(function (b) {
    return '<div class="bench" data-bench="' + esc(b.id) + '">'
      + '<div class="row"><span class="nm">' + esc(b.title || b.url) + "</span>"
      + '<a class="btn-line" style="height:24px; display:inline-flex; align-items:center; padding:0 8px; font-size:11.5px; text-decoration:none" href="' + esc(b.url) + '" target="_blank" rel="noopener">열기</a>'
      + '<button class="del" type="button" data-benchdel="' + esc(b.id) + '" aria-label="삭제">✕</button></div>'
      + '<a class="url" href="' + esc(b.url) + '" target="_blank" rel="noopener">' + esc(b.url) + "</a>"
      + (b.views ? '<div class="yt-note" style="margin-top:2px">조회수 ' + esc(fmtViews(b.views)) + "</div>" : "")
      + '<div class="bench-label">참고 영상의 초반 3초 문장</div>'
      + '<textarea data-benchmemo="' + esc(b.id) + '" placeholder="예) 퇴근하고 야식 못 참는 분들, 의지 탓하지 말고 편의점 딱 3가지만 외우세요.">' + esc(b.memo) + "</textarea>"
      + '<div id="benchPsy-' + esc(b.id) + '">' + benchPsyHtml(b) + "</div>"
      + "</div>";
  }).join("");
}

/* '내 초반 3초 문장 만들기' — 아래 훅 입력으로 내려가 바로 쓰게 한다 */
function focusHookForMine() {
  var ta = $("fHook");
  if (!ta) return;
  try { ta.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {}
  try { ta.focus({ preventScroll: true }); } catch (e2) {}
  renderHook();
  toast(benchFocusPsy.length
    ? "[ " + benchFocusPsy.join(" · ") + " ] 심리를 똑같이 자극해서 내 문장을 써 보세요!"
    : "내 초반 3초 문장을 써 보세요");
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
  if (kind === "shorts") return ytShortsUrl(q);   /* v23: 키워드 그대로 + Shorts 필터 */
  return "https://www.youtube.com/results?search_query=" + encodeURIComponent(q) + "&sp=CAMSAhAB";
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
  var id = uid();
  it.bench.push({ id: id, url: url, title: title || url, views: views || 0, memo: "" });
  it.upd = Date.now();
  renderBench(); renderDetailMeta();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 200);
  toast("초반 3초 참고 콘텐츠로 담았어요");
  if (!title) oembedTitle(url, id);
}

/* 유튜브 링크면 oEMBED로 영상 제목을 가져와 붙여 준다 (실패해도 그냥 URL 유지) */
function oembedTitle(url, id) {
  if (!/youtu\.?be/.test(url)) return;
  var api = "https://www.youtube.com/oembed?format=json&url=" + encodeURIComponent(url);
  fetch(api).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
    if (!j || !j.title) return;
    var it = findItem(currentId);
    if (!it) return;
    var b = it.bench.filter(function (x) { return x.id === id; })[0];
    if (!b || b.title !== b.url) return;
    b.title = j.title;
    renderBench();
  }).catch(function () {});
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
    el.textContent = (authUser.email || "로그인됨") + " · " + (tableState === "ok" ? "content_inbox_states 테이블에 저장" : (tableState === "missing" ? "테이블 필요(설정에서 SQL 실행)" : "동기화 대기"));
  } else {
    el.textContent = "로그인 전 — 이 기기에만 저장";
  }
  var a = $("setAuthBtn");
  if (a) a.textContent = authUser ? "계정 보기" : "로그인 / 계정";
  var b = $("backupState");
  if (b) {
    var hasBk = false;
    try { hasBk = !!localStorage.getItem(LS_BACKUP); } catch (e) {}
    b.innerHTML = "지금 이 기기에 <b>" + state.items.length + "개</b>" + (hasBk ? " · 저장소 안전 사본 있음" : "") + " · 마지막 변경 " + (state.updatedAt ? nowLabel(state.updatedAt) : "-");
  }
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
    $("accountState").textContent = tableState === "ok" ? "☁️ content_inbox_states 테이블에 저장 중" : (tableState === "missing" ? "⚠️ 테이블을 먼저 만들어 주세요" : "☁️ 동기화 준비 중");
    btn.textContent = "☁️ 내 계정";
    btn.className = "btn-ghost";
  } else {
    forms.style.display = "block";
    acc.style.display = "none";
    btn.textContent = "로그인";
  }
  renderHead();
  syncSettingsState();
  renderMarketingConsent();   // v13: 로그인/로그아웃에 따라 동의 토글·안내 문구 갱신
  renderBackupBar();   // 세션이 늦게 복원돼도 '이 기기에만 있는 아이디어' 안내가 바로 사라지게
  syncGate();          // v25: 로그인 전에는 첫 화면 게이트, 로그인하면 바로 감춤
}
function openAuth(mode) {
  recoverOAuthButtons();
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

/* 카카오·구글 버튼이 "이동 중…"에 갇히지 않도록 —
   외부 앱(카카오톡)에 다녀오면 pageshow/visibilitychange/focus에서 무조건 풀어준다. */
var oauthPending = {};
var lastOAuthClick = 0;

function recoverOAuthButtons() {
  var n = 0;
  for (var k in oauthPending) {
    try { oauthPending[k](); n++; } catch (e) {}
  }
  return n;
}

/* 외부 로그인에서 돌아왔을 때 세션을 다시 확인한다 */
function recheckSession() {
  if (!sbClient || !sbClient.auth) return;
  try {
    sbClient.auth.getSession().then(function (res) {
      var ses = res && res.data && res.data.session;
      if (ses && ses.user) {
        if (!authUser || authUser.id !== ses.user.id) {
          authUser = ses.user;
          renderAuth();
          setSyncPill("saved");
          applyMarketingConsentPending();          // v13: OAuth 리다이렉트에서 돌아온 경우
          pullRemote({ autopush: true }).then(function () { maybeAskMarketingConsent(); maybeOnboard(); });
        }
      } else if (authUser) {
        authUser = null;
        renderAuth();
      }
    }).catch(function () {});
  } catch (e) {}
}

function signInOAuth(provider, btn, labelText) {
  var label = btn.querySelector("span:last-child");
  var busy = provider === "kakao" ? "카카오로 이동 중…" : "구글로 이동 중…";
  if (!sbClient) {
    msg("지금은 로그인 서버에 연결할 수 없어요. 이 기기에는 그대로 저장됩니다."); return;
  }
  msg("");
  lastOAuthClick = Date.now();
  btn.disabled = true;
  label.textContent = busy;
  function restore() {
    try { btn.disabled = false; label.textContent = labelText; } catch (e) {}
    delete oauthPending[provider];
  }
  oauthPending[provider] = restore;
  setTimeout(function () { if (oauthPending[provider] === restore) restore(); }, 9000);
  try {
    sbClient.auth.signInWithOAuth({
      provider: provider,
      options: { redirectTo: oauthRedirect(), queryParams: provider === "google" ? { prompt: "select_account" } : {} }
    }).then(function (res) {
      if (res && res.error) { restore(); msg(humanizeAuthError(res.error.message)); }
    }).catch(function (err) { restore(); msg(humanizeAuthError(err && err.message)); });
  } catch (e) { restore(); msg(humanizeAuthError(e && e.message)); }
}

function initOAuthRecovery() {
  window.addEventListener("pageshow", function (e) {
    recoverOAuthButtons();
    if (e && e.persisted) recheckSession();
    else if (!authUser || Date.now() - lastOAuthClick < 180000) recheckSession();
  });
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState !== "visible") return;
    recoverOAuthButtons();
    if (!authUser || Date.now() - lastOAuthClick < 180000) recheckSession();
  });
  window.addEventListener("focus", function () { recoverOAuthButtons(); });
  window.addEventListener("blur", function () {
    setTimeout(function () { if (document.visibilityState === "visible") recoverOAuthButtons(); }, 1200);
  });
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

/* ───────────────── 10-b. v25 첫 화면 게이트 · 1/5 튜토리얼 · 카톡 채널 안내 ─────────────────
   · 로그인 전에는 인박스 대신 게이트(#authGate)가 첫 화면으로 뜹다. 저장 키(LS)·기존 데이터는 그대로다.
   · 로그인하면 게이트가 사라지고, 아직 튜토리얼을 안 본 계정·기기면 1/5 튜토리얼이 열린다.
   · 카톡 채널(성취자들)은 게이트 · 튜토리얼 5/5 · 로그인 후 1회 카드에서 눈에 띄게 안내한다. */
var gateOpen = false, gateBoot = false, gateTimer = null;
var tutStep = 1, tutOpen = false, onboardTried = false;

/* 저장된 로그인 세션이 이 브라우저에 있는지 — 있으면 게이트를 잠깐 가렸다가(로딩) 세션을 먼저 본다.
   (없는데 가리면 로그인 화면이 늦게 떠서 담답하다) */
function hasStoredSession() {
  try {
    for (var i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i) || "";
      if (/^sb-.*-auth-token/.test(k)) return true;
    }
  } catch (e) { }
  return false;
}
/* 카카오·구글에서 돌아오는 중인가 (#access_token=… 또는 ?code=…) */
function oauthComingBack() {
  var h = location.hash || "", q = location.search || "";
  return /(access_token|refresh_token|error_description|error_code|provider_token)=/.test(h)
    || /[?&](code|error)=/.test(q);
}

function renderGateLocal() {
  var box = $("gateLocal");
  if (!box) return;
  var n = (state.items || []).length;
  if (n > 0) {
    box.hidden = false;
    var nEl = $("gateLocalN");
    if (nEl) nEl.textContent = n + "개";
  } else box.hidden = true;
}
function showGate(boot) {
  var g = $("authGate");
  if (!g) return;
  gateOpen = true;
  if (boot) gateBoot = true;
  g.hidden = false;
  g.classList.toggle("booting", !!gateBoot);
  document.body.classList.add("gated");
  renderGateLocal();
  renderMarketingConsent();
  clearTimeout(gateTimer);
  /* 로그인에서 돌아오는 중이면 화면을 반짝이지 않고 로딩을 보여 준다.
     2.6초 안에 세션이 확인되지 않으면 그때 로그인 화면을 보여 준다. */
  if (gateBoot) {
    gateTimer = setTimeout(function () {
      if (!gateOpen || authUser) return;
      gateBoot = false;
      g.classList.remove("booting");
    }, 2600);
  }
}
function hideGate() {
  var g = $("authGate");
  clearTimeout(gateTimer);
  gateOpen = false; gateBoot = false;
  if (!g) return;
  g.hidden = true;
  g.classList.remove("booting");
  document.body.classList.remove("gated");
}
function gateAllowed() {
  /* 검증용 nogate · 또는 로그인 라이브러리가 없는 상태(오프라인/CDN 오류)에는 게이트를 안 띄운다 */
  return !GATE_OFF && typeof window.supabase !== "undefined";
}
function syncGate() {
  if (!gateAllowed() || authUser) { hideGate(); return; }
  if (!gateOpen) showGate(gateBoot);
}
function initGate() {
  if (!gateAllowed()) { hideGate(); return; }
  gateBoot = !!(hasStoredSession() || oauthComingBack());
  syncGate();
  if (!gateBoot) gateBoot = false;
}

/* ── 1/5 튜토리얼 ── */
function tutRender() {
  var i = tutStep, n = TUT_TOTAL;
  document.querySelectorAll("#tutorial .tut-slide").forEach(function (s) {
    s.hidden = Number(s.getAttribute("data-tut")) !== i;
  });
  var cnt = $("tutCount");
  if (cnt) cnt.textContent = i + " / " + n;
  var dots = $("tutDots");
  if (dots) {
    dots.innerHTML = "";
    for (var k = 1; k <= n; k++) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "tut-dot" + (k === i ? " on" : (k < i ? " done" : ""));
      b.setAttribute("data-tut-dot", String(k));
      b.setAttribute("aria-label", k + "/" + n + " 단계 보기");
      b.setAttribute("aria-current", k === i ? "step" : "false");
      dots.appendChild(b);
    }
  }
  var bar = $("tutBar");
  if (bar) bar.style.width = (i / n * 100) + "%";
  var prev = $("tutPrev");
  if (prev) prev.disabled = i === 1;
  var next = $("tutNext");
  if (next) {
    next.textContent = i === n ? "콘텐츠 인박스 시작하기" : "다음 →";
    next.classList.toggle("tut-start", i === n);
  }
  var sc = $("tutScroll");
  if (sc) sc.scrollTop = 0;
}
function openTutorial(startAt) {
  hideKakaoCard();
  tutStep = Math.min(Math.max(1, Number(startAt) || 1), TUT_TOTAL);
  var el = $("tutorial");
  if (!el) return;
  tutOpen = true;
  el.hidden = false;
  document.body.classList.add("tut-open");
  tutRender();
  setTimeout(function () { var b = $("tutNext"); if (b && b.focus) b.focus({ preventScroll: true }); }, 60);
}
function markTutorialDone() {
  /* 계정(state, 기기 간 동기화) + 이 기기 플래그 둘 다 남긴다 —
     이미 로그인해 있던 사용자도 v25 첫 접속에서 한 번은 보고, 그 뒤로는 다시 안 뜬다. */
  try { localStorage.setItem(TUT_LS, "1"); } catch (e) { }
  if (state.tutorialDone) return;
  state.tutorialDone = true;
  maybeSync();          // 기기 저장 + 계정 동기화(mergeSnapshots가 OR로 합친다)
}
/* tutorialDone(계정) 또는 이 기기 플래그 */
function tutorialSeen() {
  if (state.tutorialDone === true) return true;
  try { return localStorage.getItem(TUT_LS) === "1"; } catch (e) { return false; }
}
function closeTutorial(mode) {
  var el = $("tutorial");
  tutOpen = false;
  if (el) el.hidden = true;
  document.body.classList.remove("tut-open");
  markTutorialDone();
  /* 건너뛰면 마지막 장을 못 봐도 카톡 채널은 한 번 보여 준다 */
  if (mode === "skip") showKakaoCard(false);
}
function tutGo(d) {
  if (d > 0 && tutStep >= TUT_TOTAL) { closeTutorial("done"); return; }
  tutStep = Math.min(Math.max(1, tutStep + d), TUT_TOTAL);
  tutRender();
}

/* ── 카톡 채널 1회 카드 ── */
function kakaoCardSeen() {
  try { return localStorage.getItem(KAKAO_CARD_LS) === "1"; } catch (e) { return true; }
}
function markKakao() { try { localStorage.setItem(KAKAO_CARD_LS, "1"); } catch (e) { } }
function showKakaoCard(force) {
  var el = $("kakaoCard");
  if (!el) return;
  if (!force && kakaoCardSeen()) return;
  if (gateOpen || tutOpen) return;
  el.hidden = false;
  document.body.classList.add("kcard-open");
}
function hideKakaoCard() {
  var el = $("kakaoCard");
  if (el) el.hidden = true;
  document.body.classList.remove("kcard-open");
}
function dismissKakaoCard() { hideKakaoCard(); markKakao(); }

/* 로그인 직후 한 번 — 튜토리얼이 남았으면 1/5, 이미 끝냈으면 카톡 채널 카드를 한 번 */
function maybeOnboard() {
  if (!authUser || onboardTried || GATE_OFF) return;
  onboardTried = true;
  if (!tutorialSeen()) {
    setTimeout(function () { if (authUser && !tutOpen && !gateOpen) openTutorial(1); }, 450);
  } else {
    setTimeout(function () { showKakaoCard(false); }, 1200);
  }
}

function initOnboarding() {
  var gk = $("gateKakaoBtn"), gg = $("gateGoogleBtn"), ge = $("gateEmailBtn");
  if (gk) gk.addEventListener("click", function () { signInOAuth("kakao", gk, "카카오로 1초 시작"); });
  if (gg) gg.addEventListener("click", function () { signInOAuth("google", gg, "구글로 시작"); });
  if (ge) ge.addEventListener("click", function () { openAuth("login"); });

  var prev = $("tutPrev"), next = $("tutNext"), skip = $("tutSkip"), dots = $("tutDots");
  if (prev) prev.addEventListener("click", function () { tutGo(-1); });
  if (next) next.addEventListener("click", function () { tutGo(1); });
  if (skip) skip.addEventListener("click", function () { closeTutorial("skip"); });
  if (dots) dots.addEventListener("click", function (e) {
    var b = e.target && e.target.closest ? e.target.closest("[data-tut-dot]") : null;
    if (!b) return;
    tutStep = Math.min(Math.max(1, Number(b.getAttribute("data-tut-dot")) || 1), TUT_TOTAL);
    tutRender();
  });
  var tb = $("tutBtn");
  if (tb) tb.addEventListener("click", function () { openTutorial(1); });
  var st = $("setTutBtn");
  if (st) st.addEventListener("click", function () { closeSettings(); openTutorial(1); });

  var later = $("kcardLater");
  if (later) later.addEventListener("click", dismissKakaoCard);
  var scrim = $("kcardScrim");
  if (scrim) scrim.addEventListener("click", dismissKakaoCard);
  var go = $("kcardGo");
  if (go) go.addEventListener("click", function () { setTimeout(dismissKakaoCard, 400); });

  /* 카톡 채널 링크를 한 번이라도 누르면 그 기기에서는 다시 묻지 않는다 */
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("[data-kakao]") : null;
    if (a) markKakao();
  });
  /* 튜토리얼 키보드 — → 다음 · ← 이전 · Esc 건너뛰기 */
  document.addEventListener("keydown", function (e) {
    if (!tutOpen) return;
    if (e.key === "ArrowRight") { e.preventDefault(); tutGo(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); tutGo(-1); }
    else if (e.key === "Escape") { e.preventDefault(); closeTutorial("skip"); }
  });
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
  it.kwAuto = extractKeywords(kwSource(it));
  it.kw = it.kwAuto.slice();
  it.kwManual = [];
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

/* ───────────────────────── 12-1. 채널 게이지 · 완료 · 대시보드 · 달력 · 인스타 ───────────────────────── */
var view = "inbox";
var dashYm = { y: new Date().getFullYear(), m: new Date().getMonth() };
var dayOpenKey = "";
var upId = null;
/* 제작 트래킹(v9) — 기록 날짜 · 목록 범위 · 펼친 날짜 */
var tkDate = "", tkScope = "todo", tkOpenDay = "";

function setView(v) {
  view = v === "dash" ? "dash" : "inbox";
  document.querySelectorAll("#mainTabs button").forEach(function (b) {
    var on = b.dataset.view === view;
    b.classList.toggle("on", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
  });
  $("viewInbox").hidden = view !== "inbox";
  $("viewDash").hidden = view !== "dash";
  if (view === "dash") { renderDash(); renderIgPanel(); }
  try { window.scrollTo(0, 0); } catch (e) {}
}

/* ── 채널별 7개 게이지 ── */
function channelPending() {
  var map = {};
  CHANNELS.forEach(function (c) { map[c] = 0; });
  state.items.forEach(function (it) {
    if (it.done) return;
    if (map[it.channel] == null) map[it.channel] = 0;
    map[it.channel]++;
  });
  return map;
}

function renderGauge() {
  var box = $("chGauge");
  if (!box) return;
  var map = channelPending();
  box.innerHTML = CHANNELS.map(function (c) {
    var n = map[c] || 0;
    var level = n >= 7 ? "hot" : n >= 5 ? "warn" : "calm";
    var cells = "";
    for (var i = 0; i < 7; i++) cells += '<i class="' + (i < n ? "on" : "") + '"></i>';
    return '<div class="chg ' + level + '" data-ch="' + esc(c) + '">'
      + '<div class="chg-top"><span class="chg-nm">' + esc(c) + '</span><span class="chg-n">' + n + "/7</span></div>"
      + '<span class="chg-cells">' + cells + "</span></div>";
  }).join("");

  var banner = $("chBanner");
  if (!banner) return;
  var over = CHANNELS.filter(function (c) { return (map[c] || 0) >= 7; });
  if (!over.length) { banner.hidden = true; banner.innerHTML = ""; return; }
  var ch = over[0], n = map[ch];
  var cands = state.items.filter(function (it) { return !it.done && it.channel === ch; });
  cands.sort(function (a, b) {
    var da = devCount(a), db = devCount(b);
    if (db !== da) return db - da;
    return DUES.indexOf(a.due) - DUES.indexOf(b.due);
  });
  var best = cands[0];
  var left = best ? Math.max(1, 5 - devCount(best)) : 0;
  var title = best ? (titleOf(best.text) || "아이디어") : "";
  banner.hidden = false;
  banner.innerHTML = '<div class="chb-in"><b>⚠️ ' + esc(ch) + " 인박스가 " + n + "/7로 꽉 찼어요!</b>"
    + "<span>너무 쌓이면 실행·발행이 안 될 수 있으니 빨리 제작해서 7개 안쪽으로 비워 볼까요?"
    + (over.length > 1 ? " (" + over.slice(1).join(", ") + "도 꽉 찼어요)" : "") + "</span></div>"
    + (best ? '<div class="chb-rec"><span>‘' + esc(cut(title, 44)) + "’ 만들어 보는 거 어떠세요? 지금 " + left + "단계밖에 안 남았어요!</span>"
      + '<button class="btn-primary" type="button" data-make="' + esc(best.id) + '" style="height:36px">바로 제작하기</button></div>' : "");
}

/* ── 완료(빨간 줄) ── */
function igFindByLink(url) {
  var key = normLink(url);
  if (!key) return null;
  var posts = (state.ig && state.ig.posts) || [];
  for (var i = 0; i < posts.length; i++) if (posts[i].permalink && normLink(posts[i].permalink) === key) return posts[i];
  return null;
}
function igFindById(id) {
  var posts = (state.ig && state.ig.posts) || [];
  for (var i = 0; i < posts.length; i++) if (posts[i].id === id) return posts[i];
  return null;
}

function setDone(id, done) {
  var it = findItem(id);
  if (!it) return null;
  if (done) {
    it.done = true;
    it.doneAt = Date.now();
    var post = igFindByLink(it.uploadUrl || it.url);
    if (!isDateKey(it.uploadDate)) {
      it.uploadDate = post && post.ts ? dateKey(new Date(post.ts)) : todayKey();
    }
    if (!isDateKey(it.uploadedAt)) it.uploadedAt = it.uploadDate;   // v9: 대시보드 트래킹과 같은 값
    if (!it.thumb && post && post.thumb) it.thumb = post.thumb;
    if (!it.uploadUrl && post && post.permalink) it.uploadUrl = post.permalink;
  } else {
    it.done = false;
    it.doneAt = 0;
    it.uploadedAt = "";                                            // 완료 취소 = 업로드 기록도 해제
  }
  /* 완료 토글은 '내용 수정'이 아니므로 카드 순서를 바꾸지 않는다 (그 자리에 그대로) */
  it.sortAt = it.sortAt || it.upd || it.createdAt || Date.now();
  it.upd = Date.now();
  maybeSync();
  render();
  return it;
}

function toggleDone(id) {
  var it = findItem(id);
  if (!it) return;
  if (it.done) {
    setDone(id, false);
    toast("완료를 취소했어요 — 카드가 원래대로 돌아왔습니다");
  } else {
    var d = setDone(id, true);
    if (!openParty(d, false)) {
      toastAction("✓ 완료! 빨간 줄 그었어요 · " + shortDate(d.uploadDate) + " 업로드", "업로드 정보", function () { openUpload(id); }, 6000);
    }
  }
}

/* ═══════════ v17: 완료 축하 — 자체 Canvas 폭죽(외부 CDN 없음) + 도파민 카드 ═══════════
   최종 기획본(5단계)까지 쓰고 완료를 누르면 폭죽이 터지고 "지금 촬영해서 올려보자"로
   바로 이어지게 한다. 확인 / 🎬 촬영 단계로 표시 두 가지로만 닫힌다. */
var partyId = null, partyBound = false, partyRaf = 0;

/* 최종 기획본(5단계)까지 썼는지 — 폭죽은 이걸 채운 뒤 완료를 누를 때만 터뜨린다
   (hasPlan은 3단계 해결책 기준이라 따로 본다) */
function hasFinalPlan(it) {
  return !!(it && it.stage && String(it.stage.plan || "").trim());
}

function openParty(it, force) {
  if (!it || !$("partyModal") || !$("partyCanvas")) return false;
  if (!force && !hasFinalPlan(it)) return false;
  bindParty();
  partyId = it.id;

  var chips = [];
  if (it.type) chips.push(it.type);
  if (it.channel) chips.push(it.channel);
  if (isDateKey(it.uploadDate)) chips.push(shortDate(it.uploadDate) + " 업로드 기록");
  $("partyChips").innerHTML = chips.map(function (c) { return "<span>" + esc(c) + "</span>"; }).join("");
  $("partyFoot").innerHTML = it.done
    ? "완료 처리됐어요 — 카드에 빨간 줄이 그어지고 업로드 달력에 기록됩니다."
    : "이 기획본은 아직 완료 전이에요.";
  $("partyModal").hidden = false;
  lockScroll(true);
  startConfetti();
  try { $("partyOk").focus({ preventScroll: true }); } catch (e) {}
  return true;
}

function closeParty() {
  var m = $("partyModal");
  if (!m || m.hidden) return;
  m.hidden = true;
  stopConfetti();
  partyId = null;
  lockScroll(false);
}

function partyFilmTap() {
  var it = findItem(partyId) || findItem(currentId);
  closeParty();
  if (!it) return;
  var d = todayKey();
  if (filmDateOf(it) === d) {
    toast("🎬 이미 오늘 촬영으로 기록돼 있어요 — 이제 올리기만 하면 돼요!");
  } else {
    it.filmedAt = d;
    it.upd = Date.now();
    maybeSync();
    render();
    toast("🎬 촬영 완료 · " + shortDate(d) + " 기록 — 업로드만 남았어요!");
  }
}

function bindParty() {
  if (partyBound) return;
  partyBound = true;
  $("partyOk").addEventListener("click", closeParty);
  $("partyScrim").addEventListener("click", closeParty);
  $("partyFilm").addEventListener("click", partyFilmTap);
}

/* 폭죽 — 무거운 라이브러리 없이 canvas 2D로만. 약 3.6초 뒤 스스로 멈춘다. */
function startConfetti() {
  var cv = $("partyCanvas");
  if (!cv || !cv.getContext) return;
  var ctx = cv.getContext("2d");
  if (!ctx) return;
  stopConfetti();
  var reduce = false;
  try { reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) {}
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = cv.clientWidth || window.innerWidth, H = cv.clientHeight || window.innerHeight;
  cv.width = Math.floor(W * dpr);
  cv.height = Math.floor(H * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  cv.classList.add("on");
  if (reduce || !window.requestAnimationFrame) {
    setTimeout(function () { if (cv) cv.classList.remove("on"); }, 1400);
    return;
  }

  var COLORS = ["#3182F6", "#1B64DA", "#FF5E5B", "#F5A524", "#0FA968", "#6B4EFF", "#FF7AB6", "#0E9E9E"];
  var parts = [];
  function burst(x, y, ang, power, n) {
    for (var i = 0; i < n; i++) {
      var a = ang + (Math.random() - .5) * 0.9;
      var sp = power * (0.55 + Math.random() * 0.75);
      parts.push({
        x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp,
        w: 4 + Math.random() * 5, h: 6 + Math.random() * 7,
        r: Math.random() * Math.PI, vr: (Math.random() - .5) * 0.3,
        c: COLORS[(Math.random() * COLORS.length) | 0], life: 0,
        round: Math.random() < 0.28
      });
    }
  }
  burst(W * 0.5, H * 0.60, -Math.PI / 2, 11, 70);   // 가운데서 위로
  burst(0, H * 0.95, -Math.PI / 3, 15, 55);          // 왼쪽 아래 캐논
  burst(W, H * 0.95, -Math.PI * 2 / 3, 15, 55);      // 오른쪽 아래 캐논

  var start = 0, last = 0;
  function frame(t) {
    if (!start) { start = t; last = t; }
    var dt = Math.min(34, t - last); last = t;
    var k = dt / 16.67;
    ctx.clearRect(0, 0, W, H);
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      p.vy += 0.30 * k;
      p.vx *= Math.pow(0.992, k);
      p.vy *= Math.pow(0.996, k);
      p.x += p.vx * k; p.y += p.vy * k;
      p.r += p.vr * k;
      p.life += dt;
      var fade = Math.max(0, 1 - (p.life - 2100) / 1300);
      if (fade <= 0 || p.y > H + 60) { parts.splice(i, 1); continue; }
      ctx.save();
      ctx.globalAlpha = fade;
      ctx.translate(p.x, p.y);
      ctx.rotate(p.r);
      ctx.fillStyle = p.c;
      if (p.round) { ctx.beginPath(); ctx.arc(0, 0, p.w / 2, 0, Math.PI * 2); ctx.fill(); }
      else ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
      ctx.restore();
    }
    if (t - start < 3700 && parts.length) partyRaf = requestAnimationFrame(frame);
    else { ctx.clearRect(0, 0, W, H); cv.classList.remove("on"); partyRaf = 0; }
  }
  partyRaf = requestAnimationFrame(frame);
}

function stopConfetti() {
  if (partyRaf) { try { cancelAnimationFrame(partyRaf); } catch (e) {} }
  partyRaf = 0;
  var cv = $("partyCanvas");
  if (!cv) return;
  cv.classList.remove("on");
  var ctx = cv.getContext && cv.getContext("2d");
  if (ctx) { try { ctx.clearRect(0, 0, cv.width, cv.height); } catch (e) {} }
}

/* ── 업로드 기록 모달 ── */
function openUpload(id) {
  var it = findItem(id);
  if (!it) return;
  upId = id;
  $("upSub").textContent = cut((it.text || "").split("\n")[0], 44) || "업로드 기록";
  fillSelect($("fUpType"), TYPES, it.type);
  fillSelect($("fUpChannel"), CHANNELS, it.channel);
  $("fUpDate").value = isDateKey(it.uploadDate) ? it.uploadDate : todayKey();
  $("fUpUrl").value = it.uploadUrl || "";
  renderUpDone(it);
  renderThumb(it);
  $("uploadModal").classList.add("open");
  lockScroll(true);
  syncModalViewport();
}
function closeUpload() { $("uploadModal").classList.remove("open"); upId = null; lockScroll(false); }

function renderUpDone(it) {
  it = it || findItem(upId);
  if (!it || !$("upDoneToggle")) return;
  $("upDoneToggle").textContent = it.done ? "완료 취소" : "완료로 표시";
  $("upDoneToggle").classList.toggle("on", !it.done);
  $("upDoneNote").innerHTML = it.done
    ? "완료된 콘텐츠예요. 카드에 <b class=\"red\">빨간 줄</b>이 그어지고 목록에서 사라지지 않습니다."
    : "아직 완료 전이에요. <b>완료로 표시</b>를 누르면 카드에 빨간 줄이 그어집니다.";
  var post = igFindByLink($("fUpUrl").value || it.url);
  $("upLinkNote").innerHTML = post
    ? "연결된 인스타 게시물을 찾았어요 — 썸네일이 자동으로 붙습니다."
    : "인스타 링크를 넣고 <b>연결</b>돼 있으면 썸네일이 자동으로 붙어요.";
}
function renderThumb(it) {
  var box = $("thumbBox");
  if (!box) return;
  it = it || findItem(upId);
  box.innerHTML = it && it.thumb
    ? '<img src="' + esc(it.thumb) + '" alt="썸네일" onerror="this.parentNode.innerHTML=\'<span>없음</span>\'">'
    : "<span>없음</span>";
}

function updateUpload(patch) {
  var it = findItem(upId);
  if (!it) return;
  patch = patch || {};
  if (patch.date !== undefined) {
    it.uploadDate = isDateKey(patch.date) ? patch.date : todayKey();
    it.uploadedAt = it.uploadDate;                                 // v9: 날짜를 바꾸면 트래킹 날짜도 같이
    if (!it.done) { it.done = true; it.doneAt = Date.now(); }
  }
  if (patch.type) it.type = patch.type;
  if (patch.channel) it.channel = patch.channel;
  if (patch.thumb !== undefined) it.thumb = patch.thumb;
  if (patch.url !== undefined) {
    it.uploadUrl = String(patch.url || "").trim();
    var post = igFindByLink(it.uploadUrl);
    if (post) {
      if (!it.thumb && post.thumb) it.thumb = post.thumb;
      if (!patch.date && post.ts) { it.uploadDate = dateKey(new Date(post.ts)); it.uploadedAt = it.uploadDate; }
    }
  }
  it.upd = Date.now();
  maybeSync();
  render();
  renderUpDone(it);
  renderThumb(it);
}

function compressImage(file, cb) {
  try {
    var url = URL.createObjectURL(file);
    var img = new Image();
    img.onload = function () {
      try {
        var max = 360, w = img.width, h = img.height;
        var sc = Math.min(1, max / Math.max(w, h));
        var cw = Math.max(1, Math.round(w * sc)), ch = Math.max(1, Math.round(h * sc));
        var c = document.createElement("canvas");
        c.width = cw; c.height = ch;
        c.getContext("2d").drawImage(img, 0, 0, cw, ch);
        var out = c.toDataURL("image/jpeg", 0.72);
        if (out.length > 45000) out = c.toDataURL("image/jpeg", 0.5);
        if (out.length > 45000) out = c.toDataURL("image/jpeg", 0.4);
        URL.revokeObjectURL(url);
        cb(out);
      } catch (e) { URL.revokeObjectURL(url); cb(null); }
    };
    img.onerror = function () { try { URL.revokeObjectURL(url); } catch (e) {} cb(null); };
    img.src = url;
  } catch (e) { cb(null); }
}

/* ── 대시보드 ── */
function planItemsOf(y, m) {
  var pre = ymKey(y, m);
  return state.items.filter(function (it) { return dateKey(new Date(it.createdAt || 0)).indexOf(pre) === 0; });
}
function uploadItemsOf(y, m) {
  var pre = ymKey(y, m);
  return state.items.filter(function (it) { return it.done && String(it.uploadDate || "").indexOf(pre) === 0; });
}
function igPostsOf(y, m) {
  var pre = ymKey(y, m);
  return ((state.ig && state.ig.posts) || []).filter(function (p) { return dateKey(new Date(p.ts || 0)).indexOf(pre) === 0; });
}
function goalOf(key) {
  var g = state.goals && state.goals[key];
  return g && g.n ? g.n : 20;
}
function setGoal(n) {
  var key = ymKey(dashYm.y, dashYm.m);
  n = Math.round(Number(n) || 0);
  if (n < 1) n = 1;
  if (n > 999) n = 999;
  if (!state.goals) state.goals = {};
  state.goals[key] = { n: n, at: Date.now() };
  maybeSync();
  paintGoal();   /* 달력은 그대로 두고 목표 영역만 갱신 */
}

function paintGoal() {
  var key = ymKey(dashYm.y, dashYm.m);
  var goal = goalOf(key);
  var ups = uploadItemsOf(dashYm.y, dashYm.m).length;
  var pct = goal ? Math.round(ups / goal * 100) : 0;
  $("goalDone").textContent = ups;
  $("goalTotal").textContent = "/ " + goal;
  $("goalBar").style.width = Math.min(100, pct) + "%";
  $("goalBar").parentNode.classList.toggle("full", ups >= goal);
  $("goalAch").textContent = "달성률 " + pct + "%";
  $("goalNote").textContent = ups >= goal
    ? "🎉 목표 달성 — " + ups + "개 업로드"
    : "목표까지 " + Math.max(0, goal - ups) + "개 남음";
  if (document.activeElement !== $("goalInput")) $("goalInput").value = goal;
}
function shiftMonth(delta) {
  var d = new Date(dashYm.y, dashYm.m + delta, 1);
  dashYm = { y: d.getFullYear(), m: d.getMonth() };
  renderDash();
}

function paintRatio(prefix, list) {
  var counts = {};
  TYPES.forEach(function (t) { counts[t] = 0; });
  list.forEach(function (it) { counts[it.type] = (counts[it.type] || 0) + 1; });
  var total = list.length;
  var stack = "";
  if (!total) stack = '<i class="empty-bar"></i>';
  else TYPES.forEach(function (t) {
    var w = counts[t] / total * 100;
    if (w > 0) stack += '<i class="c-' + typeKey(t) + '" style="width:' + w.toFixed(2) + '%" title="' + esc(t) + " " + counts[t] + '"></i>';
  });
  $(prefix + "Stack").innerHTML = stack;
  $(prefix + "Count").textContent = total + "개";
  var rows = TYPES.map(function (t) {
    var p = total ? Math.round(counts[t] / total * 100) : 0;
    return '<div class="r-row" data-type="' + esc(t) + '">'
      + '<span class="nm">' + esc(t) + "</span>"
      + '<span class="track"><i class="c-' + typeKey(t) + '" style="width:' + p + '%"></i></span>'
      + '<span class="n"><b>' + counts[t] + "</b> · " + p + "%</span></div>";
  }).join("");
  $(prefix + "Ratio").innerHTML = rows + (total ? "" : '<div class="pane-note" style="margin-top:2px">아직 기록이 없어요</div>');
}

/* ═══════════ 제작 트래킹 — 기획 · 촬영 · 편집 · 업로드 (v9) ═══════════
   저장 필드(모두 선택, "YYYY-MM-DD", ISO 문자열도 앞 10자만 사용):
     plannedAt  기획 완료한 날 — 3단계 '해결책'을 처음 쓴 순간 자동 기록(한 번만)
     filmedAt   촬영한 날
     editedAt   편집한 날
     uploadedAt 업로드한 날 — 기존 uploadDate → doneAt 순서로 대신 쓴다 (done:true일 때만)
   업로드 완료는 인박스의 '완료'(done:true · 빨간 줄)와 같은 값이다. */
var TK_KINDS = ["plan", "film", "edit", "up"];
var TK_LB = { plan: "기획", film: "촬영", edit: "편집", up: "업로드" };
var TK_SHORT = { plan: "기", film: "촬", edit: "편", up: "업" };

function isoDay(v) {
  var s = String(v == null ? "" : v).trim();
  if (!s) return "";
  var k = s.slice(0, 10);
  return isDateKey(k) ? k : "";
}
/* 기획 완료 판정 — 1단계 원문만 던진 것은 기획 완료가 아니다.
   3단계 '해결책'(stage.solution)이 비어 있지 않으면 기획 완료. */
function hasPlan(it) {
  return !!String((it && it.stage && it.stage.solution) || "").trim();
}
function planFallbackDate(it) {
  var u = Number(it.upd) || Number(it.createdAt) || 0;
  return u > 0 ? dateKey(new Date(u)) : "";
}
function planDateOf(it) {
  if (!hasPlan(it)) return "";
  return isoDay(it.plannedAt) || planFallbackDate(it);
}
function filmDateOf(it) { return isoDay(it.filmedAt); }
function editDateOf(it) { return isoDay(it.editedAt); }
function upDoneDateOf(it) {
  if (!it || !it.done) return "";
  return isoDay(it.uploadedAt) || isoDay(it.uploadDate) || ((Number(it.doneAt) || 0) > 0 ? dateKey(new Date(it.doneAt)) : "");
}
function stageDateOf(it, kind) {
  return kind === "plan" ? planDateOf(it) : kind === "film" ? filmDateOf(it) : kind === "edit" ? editDateOf(it) : upDoneDateOf(it);
}

/* 하루치 기록 — { "2026-12-17": { plan:[…], film:[…], edit:[…], up:[…] } }
   인스타에서 긁어온 게시물도 업로드로 합산한다(카드에 링크가 연결돼 있으면 두 번 세지 않음). */
function trackData() {
  var byDay = {};
  function slot(k) {
    if (!byDay[k]) byDay[k] = { plan: [], film: [], edit: [], up: [] };
    return byDay[k];
  }
  var linked = {};
  state.items.forEach(function (it) {
    TK_KINDS.forEach(function (kind) {
      var d = stageDateOf(it, kind);
      if (d) slot(d)[kind].push({ kind: "item", it: it });
    });
    var u = upDoneDateOf(it);
    if (u && it.uploadUrl) linked[normLink(it.uploadUrl)] = 1;
  });
  ((state.ig && state.ig.posts) || []).forEach(function (p) {
    if (!p || !(Number(p.ts) > 0)) return;
    if (p.permalink && linked[normLink(p.permalink)]) return;
    slot(dateKey(new Date(p.ts))).up.push({ kind: "ig", post: p });
  });
  return byDay;
}
/* 이번 주 월~일 */
function weekKeys(base) {
  var d = base ? new Date(base + "T00:00:00") : new Date();
  d.setHours(0, 0, 0, 0);
  var off = (d.getDay() + 6) % 7;
  var mon = new Date(d.getFullYear(), d.getMonth(), d.getDate() - off);
  var out = [];
  for (var i = 0; i < 7; i++) out.push(dateKey(new Date(mon.getFullYear(), mon.getMonth(), mon.getDate() + i)));
  return out;
}
function monthKeys(y, m) {
  var n = new Date(y, m + 1, 0).getDate(), out = [];
  for (var d = 1; d <= n; d++) out.push(ymKey(y, m) + "-" + pad2(d));
  return out;
}
function sumKeys(byDay, keys, kind) {
  var n = 0;
  keys.forEach(function (k) { var d = byDay[k]; if (d) n += d[kind].length; });
  return n;
}
function dayCount(byDay, k, kind) { var d = byDay[k]; return d ? d[kind].length : 0; }

function tkDayLabel(k) {
  var d = new Date(k + "T00:00:00");
  return (d.getMonth() + 1) + "월 " + d.getDate() + "일 (" + "일월화수목금토".charAt(d.getDay()) + ")";
}

function renderTrack() {
  if (!$("tkSum")) return;
  var byDay = trackData();
  var today = todayKey();
  var wk = weekKeys(today);
  var mk = monthKeys(dashYm.y, dashYm.m);
  var KINDS = [
    { k: "plan", today: "tkTodayPlan", sub: "tkSubPlan" },
    { k: "film", today: "tkTodayFilm", sub: "tkSubFilm" },
    { k: "edit", today: "tkTodayEdit", sub: "tkSubEdit" },
    { k: "up", today: "tkTodayUp", sub: "tkSubUp" }
  ];
  $("tkSumDate").textContent = tkDayLabel(today);
  /* v12: 기획 소요 시간 합계 — 오늘·이번 주·전체 */
  var pToday = 0, pWeek = 0, pAll = 0, pCnt = 0;
  (state.items || []).forEach(function (it) {
    var sec = planSecOf(it);
    if (!sec) return;
    pCnt++; pAll += sec;
    var d = planDateOf(it) || ((Number(it.upd) || Number(it.createdAt)) > 0 ? dateKey(new Date(Number(it.upd) || Number(it.createdAt))) : "");
    if (d === today) pToday += sec;
    if (wk.indexOf(d) !== -1) pWeek += sec;
  });
  if ($("tkPlanSum")) {
    $("tkPlanSum").textContent = pCnt ? "⏱️ 기획 " + planHuman(pAll) + " · 오늘 " + planHuman(pToday) + " · 이번 주 " + planHuman(pWeek) : "";
    $("tkPlanSum").title = pCnt ? "기획 시간이 기록된 " + pCnt + "개 · 전체 " + planHuman(pAll) : "";
  }
  KINDS.forEach(function (o) {
    var t = dayCount(byDay, today, o.k), w = sumKeys(byDay, wk, o.k), mo = sumKeys(byDay, mk, o.k);
    $(o.today).textContent = t;
    $(o.sub).innerHTML = "이번 주 <i>" + w + "</i> · " + (dashYm.m + 1) + "월 <i>" + mo + "</i>";
  });

  /* 이번 주 흐름 — 하루에 4칸 막대 */
  var max = 1;
  wk.forEach(function (k) {
    TK_KINDS.forEach(function (kind) { max = Math.max(max, dayCount(byDay, k, kind)); });
  });
  $("tkWeek").innerHTML = wk.map(function (k) {
    var d = new Date(k + "T00:00:00");
    var cls = (k === today ? " today" : "") + (k > today ? " future" : "");
    var bars = TK_KINDS.map(function (kind) {
      var n = dayCount(byDay, k, kind);
      var h = n ? Math.max(10, Math.round(n / max * 100)) : 4;
      return '<i class="b-' + kind + (n ? "" : " zero") + '" style="height:' + h + '%" title="' + esc(
        "기획 " + dayCount(byDay, k, "plan") + " · 촬영 " + dayCount(byDay, k, "film")
        + " · 편집 " + dayCount(byDay, k, "edit") + " · 업로드 " + dayCount(byDay, k, "up")
      ) + '"></i>';
    }).join("");
    var sum = TK_KINDS.reduce(function (a, kind) { return a + dayCount(byDay, k, kind); }, 0);
    return '<button class="tk-col' + cls + '" type="button" data-tkweek="' + k + '" aria-label="' + esc(tkDayLabel(k) + " · 기록 " + sum + "개") + '">'
      + '<span class="tk-bars">' + bars + "</span>"
      + '<span class="tk-d">' + "일월화수목금토".charAt(d.getDay()) + " <em>" + d.getDate() + "</em></span>"
      + '<span class="tk-n">' + TK_KINDS.map(function (kind) { return dayCount(byDay, k, kind); }).join("·") + "</span>"
      + "</button>";
  }).join("");

  var wp = sumKeys(byDay, wk, "plan"), wf = sumKeys(byDay, wk, "film");
  var we = sumKeys(byDay, wk, "edit"), wu = sumKeys(byDay, wk, "up");
  $("tkSumFoot").innerHTML = (wp || wf || we || wu)
    ? "이번 주 기획 <b>" + wp + "</b> → 촬영 <b>" + wf + "</b> → 편집 <b>" + we + "</b> → 업로드 <b>" + wu
      + "</b> · 업로드 전환 <b>" + (wp ? Math.round(wu / wp * 100) : 0) + "%</b>"
    : "이번 주 기록이 아직 없어요 — 아래 <b>기획본에서 바로 체크</b>에서 한 번 누르면 바로 쌓입니다";

  renderTkCheck();
  renderTkDays(byDay, today);
}

/* ── 기획본에서 바로 체크 ── */
function tkScopeList() {
  var list = state.items.slice();
  if (tkScope !== "all") list = list.filter(function (it) { return !it.done; });
  list.sort(function (a, b) {
    if (!!a.done !== !!b.done) return a.done ? 1 : -1;
    var af = filmDateOf(a) && editDateOf(a) ? 2 : filmDateOf(a) || editDateOf(a) ? 1 : 0;
    var bf = filmDateOf(b) && editDateOf(b) ? 2 : filmDateOf(b) || editDateOf(b) ? 1 : 0;
    if (af !== bf) return af - bf;
    return (b.upd || b.createdAt || 0) - (a.upd || a.createdAt || 0);
  });
  return list;
}
function tkPillHtml(kind, it) {
  var lb = TK_LB[kind];
  var d = stageDateOf(it, kind);
  var on = !!d;
  var tip;
  if (kind === "plan") {
    tip = on ? ("기획 완료 " + d + " — 3단계 해결책을 처음 쓴 날") : "3단계 해결책을 쓰면 자동으로 기획 완료로 기록돼요 (눌러서 이동)";
  } else {
    tip = on ? (lb + " " + d + " — 누르면 해제") : "누르면 " + (tkDate || todayKey()) + "로 기록";
  }
  return '<button class="tk-pill ' + kind + (on ? " on" : " off") + '" type="button" data-tkset="' + kind + '" data-id="' + esc(it.id) + '"'
    + ' aria-pressed="' + (on ? "true" : "false") + '" title="' + esc(tip) + '">'
    + (on ? lb + " " + esc(shortDate(d)) : (kind === "plan" ? "기획 전" : lb)) + "</button>";
}
function renderTkCheck() {
  var box = $("tkList");
  if (!box) return;
  if ($("tkDateInput") && document.activeElement !== $("tkDateInput")) $("tkDateInput").value = tkDate || todayKey();
  if ($("tkDateToday")) {
    var isToday = (tkDate || todayKey()) === todayKey();
    $("tkDateToday").classList.toggle("on", isToday);
    $("tkDateToday").textContent = isToday ? "오늘" : "오늘로";
  }
  document.querySelectorAll("#tkScope button").forEach(function (b) {
    var on = b.dataset.tkscope === tkScope;
    b.classList.toggle("on", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
  });
  var list = tkScopeList();
  var todo = state.items.filter(function (it) { return !it.done; }).length;
  $("tkCheckSub").textContent = tkScope === "all" ? "전체 " + state.items.length + "개" : "미완료 " + todo + "개";
  if (!state.items.length) {
    box.innerHTML = '<div class="tk-empty">아직 담아 둔 기획본이 없어요.<br><button class="btn-line" type="button" data-tkgo="inbox">인박스에서 아이디어 담기</button></div>';
    return;
  }
  if (!list.length) {
    box.innerHTML = '<div class="tk-empty">미완료 기획본이 없어요 🎉 <button class="btn-line" type="button" data-tkscope="all">전체 보기</button></div>';
    return;
  }
  var CAP = 40;
  var shown = list.slice(0, CAP);
  box.innerHTML = shown.map(function (it) {
    var title = titleOf(it.text) || "(빈 아이디어)";
    var sub = [it.type, it.channel, hasPlan(it) ? "해결책 있음" : "3단계 해결책 전", "디벨롭 " + devCount(it) + "/5"].join(" · ");
    return '<div class="tk-item' + (it.done ? " done" : "") + '" data-id="' + esc(it.id) + '">'
      + '<button class="tk-item-main" type="button" data-tkopen="' + esc(it.id) + '" title="카드 열어서 기획하기">'
      + '<span class="tk-item-title">' + esc(title) + "</span>"
      + '<span class="tk-item-sub">' + esc(sub) + "</span></button>"
      + '<div class="tk-pills">' + TK_KINDS.map(function (kind) { return tkPillHtml(kind, it); }).join("") + "</div></div>";
  }).join("") + (list.length > CAP ? '<div class="pane-note">최근 ' + CAP + '개만 보여요 — ' + (list.length - CAP) + '개 더 있어요</div>' : "");
}

/* ── 일별 기록 ── */
function tkCountChip(kind, n) {
  return '<span class="tk-c ' + kind + (n ? " on" : "") + '">' + TK_LB[kind] + " <b>" + (n || "–") + "</b></span>";
}
function tkTagHtml(x) {
  if (x.kind === "ig") return '<span class="tk-tag ig">' + esc(cut(x.post.caption || "인스타 게시물", 40)) + " · 인스타</span>";
  var it = x.it;
  return '<button class="tk-tag" type="button" data-tkopen="' + esc(it.id) + '">' + esc(titleOf(it.text) || "(빈 아이디어)") + "</button>";
}
function tkGroupHtml(kind, list) {
  var shown = list.slice(0, 6).map(tkTagHtml).join("");
  return '<div class="tk-group"><span class="tk-group-lb ' + kind + '">' + TK_LB[kind] + " " + list.length + "</span><div class='tk-tags'>" + shown
    + (list.length > 6 ? '<span class="tk-tag more">+' + (list.length - 6) + "</span>" : "") + "</div></div>";
}
function renderTkDays(byDay, today) {
  var box = $("tkDays");
  if (!box) return;
  var keys = monthKeys(dashYm.y, dashYm.m).filter(function (k) {
    var d = byDay[k];
    return (d && (d.plan.length || d.film.length || d.edit.length || d.up.length)) || k === today;
  }).reverse();
  $("tkDaysSub").textContent = (dashYm.m + 1) + "월 · 기록 " + keys.filter(function (k) { return byDay[k]; }).length + "일";
  if (!keys.length) {
    box.innerHTML = '<div class="tk-empty">이 달 기록이 아직 없어요. 위에서 기획본을 눌러 기록해 보세요.</div>';
    return;
  }
  box.innerHTML = keys.map(function (k) {
    var d = byDay[k] || { plan: [], film: [], edit: [], up: [] };
    var dd = new Date(k + "T00:00:00");
    var open = tkOpenDay === k;
    var any = d.plan.length || d.film.length || d.edit.length || d.up.length;
    return '<div class="tk-dayrow' + (k === today ? " today" : "") + (open ? " open" : "") + '" data-day="' + k + '">'
      + '<button class="tk-dayhead" type="button" data-tkday="' + k + '" aria-expanded="' + (open ? "true" : "false") + '">'
      + '<span class="tk-daydate"><b>' + dd.getDate() + "</b><i>" + "일월화수목금토".charAt(dd.getDay()) + (k === today ? " · 오늘" : "") + "</i></span>"
      + '<span class="tk-daycounts">' + TK_KINDS.map(function (kind) { return tkCountChip(kind, d[kind].length); }).join("") + "</span>"
      + '<span class="tk-chev" aria-hidden="true">' + (open ? "⌄" : "›") + "</span></button>"
      + (open
        ? '<div class="tk-daybody">'
          + (any
            ? TK_KINDS.map(function (kind) { return d[kind].length ? tkGroupHtml(kind, d[kind]) : ""; }).join("")
            : '<div class="tk-empty" style="padding:2px 0 6px">이 날은 기록이 없어요.</div>')
          + '<button class="btn-line tk-addday" type="button" data-tkpickday="' + k + '">이 날짜로 기획본 체크하기</button></div>'
        : "")
      + "</div>";
  }).join("");
}

/* ── 기록하기(원탭) ── */
function tkSetRecordDate(v) {
  if (!isDateKey(v)) return;
  tkDate = v;
  renderTkCheck();
}
/* 날짜 있는 단계(촬영·편집·업로드)를 그 날짜로 켜고 끈다. 어디서든(대시보드 체크 · 달력 시트 · 상세) 같은 함수 */
function toggleStage(id, kind, dateStr) {
  var it = findItem(id);
  if (!it || kind === "plan") return null;
  var d = isDateKey(dateStr) ? dateStr : (tkDate || todayKey());
  var msg;
  if (kind === "film") {
    if (filmDateOf(it) === d) { it.filmedAt = ""; msg = "촬영 기록을 해제했어요"; }
    else { it.filmedAt = d; msg = "촬영 완료 · " + shortDate(d) + "로 기록했어요"; }
  } else if (kind === "edit") {
    if (editDateOf(it) === d) { it.editedAt = ""; msg = "편집 기록을 해제했어요"; }
    else { it.editedAt = d; msg = "편집 완료 · " + shortDate(d) + "로 기록했어요"; }
  } else {
    if (it.done && upDoneDateOf(it) === d && isoDay(it.uploadedAt) === d) {
      it.done = false; it.doneAt = 0; it.uploadedAt = "";
      msg = "업로드 기록을 해제했어요";
    } else {
      it.done = true;
      it.doneAt = Date.now();
      it.uploadedAt = d;
      it.uploadDate = d;
      var extra = [];
      if (!filmDateOf(it)) { it.filmedAt = d; extra.push("촬영"); }
      if (!editDateOf(it)) { it.editedAt = d; extra.push("편집"); }
      msg = "업로드 완료 · " + shortDate(d) + (extra.length ? " (" + extra.join("·") + "도 함께 기록)" : "");
    }
  }
  it.upd = Date.now();
  maybeSync();
  render();
  toast(msg);
  return it;
}
function tkPillTap(id, kind) {
  if (kind === "plan") {
    var it = findItem(id);
    if (!it) return;
    if (!hasPlan(it)) {
      openAtStep(id, "3");
      toast("3단계 해결책을 쓰면 기획 완료로 기록돼요");
    } else {
      toast("기획 완료 · " + shortDate(planDateOf(it)) + " — 3단계 해결책을 처음 쓴 날이에요");
    }
    return;
  }
  toggleStage(id, kind);
}
function tkJumpDay(k) {
  if (!isDateKey(k)) return;
  var y = Number(k.slice(0, 4)), m = Number(k.slice(5, 7)) - 1;
  if (y !== dashYm.y || m !== dashYm.m) dashYm = { y: y, m: m };
  tkOpenDay = tkOpenDay === k ? "" : k;
  renderDash();
  var el = document.querySelector('.tk-dayrow[data-day="' + k + '"]');
  if (el && el.scrollIntoView) { try { el.scrollIntoView({ block: "center", behavior: "smooth" }); } catch (e) {} }
}

function renderDash() {
  var y = dashYm.y, m = dashYm.m, key = ymKey(y, m);
  $("monthLabel").textContent = y + "년 " + (m + 1) + "월";
  var plan = planItemsOf(y, m);
  var ups = uploadItemsOf(y, m);
  var igP = igPostsOf(y, m);
  paintGoal();
  paintRatio("plan", plan);
  paintRatio("up", ups);
  renderCal(y, m, ups, igP);
  renderTrack();
  $("calSub").textContent = (ups.length || igP.length)
    ? ("업로드 " + ups.length + "개 · 인스타 " + igP.length + "개")
    : "이 달 기록 없음";
}

function dayEntries(k) {
  var b = trackData()[k] || { plan: [], film: [], edit: [], up: [] };
  var out = [], seen = {};
  function put(kind, x) {
    if (x.kind === "ig") {
      var key = "ig:" + x.post.id;
      if (!seen[key]) {
        seen[key] = {
          kind: "ig", id: x.post.id, post: x.post, stages: [],
          title: cut(x.post.caption || "인스타 게시물", 60), type: x.post.type,
          thumb: x.post.thumb || "", url: x.post.permalink || "", channel: ""
        };
        out.push(seen[key]);
      }
      if (seen[key].stages.indexOf(kind) === -1) seen[key].stages.push(kind);
      return;
    }
    var it = x.it, key2 = "it:" + it.id;
    if (!seen[key2]) {
      var post = igFindByLink(it.uploadUrl || it.url);
      seen[key2] = {
        kind: "item", id: it.id, it: it, stages: [],
        title: cut(firstSentenceOf(it.text), 60) || "(빈 아이디어)",
        type: it.type, thumb: it.thumb || (post && post.thumb) || "",
        url: it.uploadUrl || it.url || "", channel: it.channel
      };
      out.push(seen[key2]);
    }
    if (seen[key2].stages.indexOf(kind) === -1) seen[key2].stages.push(kind);
  }
  TK_KINDS.forEach(function (kind) {
    (b[kind] || []).forEach(function (x) { put(kind, x); });
  });
  return out;
}

function renderCal(y, m, ups, igP) {
  var byDay = trackData();
  var startDow = new Date(y, m, 1).getDay();
  var days = new Date(y, m + 1, 0).getDate();
  var today = todayKey();
  var cells = [];
  for (var i = 0; i < startDow; i++) cells.push('<div class="cal-cell blank"></div>');
  for (var d = 1; d <= days; d++) {
    var k = ymKey(y, m) + "-" + pad2(d);
    var evs = byDay[k] || { plan: [], film: [], edit: [], up: [] };
    var upList = evs.up || [];
    var first = upList[0];
    var evHtml = "";
    if (first) {
      var fIt = first.kind === "ig" ? null : first.it;
      var fPost = first.kind === "ig" ? first.post : null;
      var fType = fIt ? fIt.type : fPost.type;
      var fThumb = fIt ? fIt.thumb : (fPost.thumb || "");
      evHtml = '<div class="cal-ev bg-' + typeKey(fType) + '">'
        + (fThumb
          ? '<img src="' + esc(fThumb) + '" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'
          : '<span class="cal-badge bg-' + typeKey(fType) + '">' + esc(shortType(fType)) + "</span>")
        + "</div>";
    }
    /* v9: 그 날 기획 완료 · 촬영 · 편집 · 업로드 개수 배지 */
    var badges = TK_KINDS.map(function (kind) {
      var n = (evs[kind] || []).length;
      if (!n) return "";
      return '<b class="tkb ' + kind + '" title="' + esc(TK_LB[kind] + " " + n + "개") + '">' + TK_SHORT[kind] + n + "</b>";
    }).join("");
    var total = TK_KINDS.reduce(function (a, kind) { return a + (evs[kind] || []).length; }, 0);
    cells.push('<div class="cal-cell' + (k === today ? " today" : "") + (total ? " has-ev" : "") + '" data-day="' + k + '" role="button" tabindex="0" aria-label="'
      + (m + 1) + "월 " + d + "일" + (total ? " · 기록 " + total + "개" : "") + '">'
      + '<div class="cal-dayrow"><span class="cal-day">' + d + "</span>"
      + (badges ? '<span class="cal-tk">' + badges + "</span>" : "")
      + "</div>" + evHtml
      + (upList.length > 1 ? '<div class="cal-more">+' + (upList.length - 1) + "</div>" : "")
      + "</div>");
  }
  while (cells.length % 7) cells.push('<div class="cal-cell blank"></div>');
  $("cal").innerHTML = cells.join("");
}

function dayItemHtml(e) {
  var th = e.thumb
    ? '<img src="' + esc(e.thumb) + '" alt="" onerror="this.style.visibility=\'hidden\'">'
    : '<span class="cal-badge bg-' + typeKey(e.type) + '">' + esc(shortType(e.type)) + "</span>";
  var tags = e.stages.map(function (k) {
    return '<span class="tk-stg ' + k + '">' + TK_LB[k] + "</span>";
  }).join("");
  var mini = e.kind === "item"
    ? '<div class="tk-mini">' + ["film", "edit", "up"].map(function (kind) {
      var d = stageDateOf(e.it, kind);
      return '<button class="tk-pill ' + kind + (d ? " on" : " off") + '" type="button" data-tkstg="' + kind + '" data-id="' + esc(e.id) + '" aria-pressed="' + (d ? "true" : "false") + '">'
        + TK_LB[kind] + (d ? " " + shortDate(d) : "") + "</button>";
    }).join("") + "</div>"
    : "";
  return '<div class="day-item' + (e.kind === "ig" ? " ig" : "") + '" data-day-item="' + esc(e.id) + '" data-kind="' + e.kind + '">'
    + '<div class="th bg-' + typeKey(e.type) + '">' + th + "</div>"
    + '<div class="m"><button class="t" type="button" data-open-item="' + esc(e.id) + '">' + esc(e.title) + "</button>"
    + '<div class="s">' + esc(e.type) + (e.channel ? " · " + esc(e.channel) : "") + (e.kind === "ig" ? " · 인스타 연동" : "") + "</div>"
    + (tags ? '<div class="tk-stgs">' + tags + "</div>" : "")
    + mini
    + '<div class="row">'
    + (e.url ? '<a class="btn-line" href="' + esc(e.url) + '" target="_blank" rel="noopener">게시물 열기</a>' : "")
    + (e.kind === "item" ? '<button class="btn-line" type="button" data-open-item="' + esc(e.id) + '">카드 열기</button>' : "")
    + (e.kind === "ig" ? '<select class="sel" data-igtype="' + esc(e.id) + '" aria-label="유형 바꾸기">'
      + TYPES.map(function (t) { return '<option value="' + esc(t) + '"' + (t === e.type ? " selected" : "") + ">" + esc(t) + "</option>"; }).join("")
      + "</select>" : "")
    + "</div></div></div>";
}

function openDay(k) {
  if (!isDateKey(k)) return;
  dayOpenKey = k;
  var d = new Date(k + "T00:00:00");
  var entries = dayEntries(k);
  var b = trackData()[k] || { plan: [], film: [], edit: [], up: [] };
  var cnt = TK_KINDS.map(function (kind) { return TK_LB[kind] + " " + (b[kind] || []).length; }).join(" · ");
  $("dayTitle").textContent = (d.getMonth() + 1) + "월 " + d.getDate() + "일 (" + "일월화수목금토".charAt(d.getDay()) + ")";
  $("daySub").textContent = entries.length ? cnt + " · 눌러서 바로 수정" : "아직 기록이 없어요";
  var html = entries.length
    ? entries.map(dayItemHtml).join("")
    : '<div class="day-empty">이 날 기록이 없어요. 아래에서 기획본을 골라 <b>촬영 · 편집 · 업로드</b>를 바로 체크할 수 있어요.</div>';
  /* 이 날짜에 아직 단계를 안 찍은 기획본을 바로 체크할 수 있게 */
  var pick = state.items.slice().sort(function (a, b2) { return (b2.upd || 0) - (a.upd || 0); }).slice(0, 6);
  html += '<div class="day-add"><div class="hint">이 날짜로 <b>촬영 · 편집 · 업로드</b>를 바로 체크할 기획본</div>'
    + '<div class="day-pick">' + pick.map(function (it) {
      return '<div class="day-pick-row"><button class="dp-title" type="button" data-open-item="' + esc(it.id) + '">' + esc(titleOf(it.text) || "(빈 아이디어)") + "</button>"
        + '<div class="tk-mini">' + ["film", "edit", "up"].map(function (kind) {
          var dd = stageDateOf(it, kind);
          return '<button class="tk-pill ' + kind + (dd === k ? " on" : " off") + '" type="button" data-tkstg="' + kind + '" data-id="' + esc(it.id) + '" data-day="' + k + '" aria-pressed="' + (dd === k ? "true" : "false") + '">'
            + TK_LB[kind] + (dd === k ? " ✓" : "") + "</button>";
        }).join("") + "</div></div>";
    }).join("") + "</div>"
    + '<button class="btn-line" type="button" id="dayToInbox">인박스로 가기</button></div>';
  $("dayBody").innerHTML = html;
  $("dayModal").classList.add("open");
  lockScroll(true);
}

function closeDay() {
  $("dayModal").classList.remove("open");
  dayOpenKey = "";
  lockScroll(false);
}

/* ── 인스타그램 연결 ── */
var IG_API_V = "v21.0";
function igToken() { try { return localStorage.getItem(IGKEY_LS) || ""; } catch (e) { return ""; } }
function setIgToken(v) {
  try { if (v) localStorage.setItem(IGKEY_LS, v); else localStorage.removeItem(IGKEY_LS); } catch (e) {}
}
function igUserId() { try { return localStorage.getItem(IGUID_LS) || ""; } catch (e) { return ""; } }
function setIgUserId(v) {
  try { if (v) localStorage.setItem(IGUID_LS, v); else localStorage.removeItem(IGUID_LS); } catch (e) {}
}
/* 토큰 종류 — IG…는 Instagram Graph, EAA…(Unified Login·시스템 사용자·페이지 토큰)는 Facebook Graph 경유 */
function igTokenKind(t) {
  var s = String(t || "").trim();
  if (!s) return "";
  return /^IG/i.test(s) ? "instagram" : "facebook";
}
/* Meta 오류를 한국어로 */
function igApiErr(j) {
  var e = j && j.error;
  if (!e) return "";
  var m = String(e.message || e.type || "인스타 API 오류");
  if (/expired|session has been invalidated|validating access token|invalid oauth/i.test(m)) {
    return "토큰이 만료됐거나 이미 무효화됐어요 — Meta 콘솔에서 새 액세스 토큰을 만들어 다시 저장해 주세요. (" + m + ")";
  }
  if (/permission|scope|not authorized|does not have permission/i.test(m)) {
    return "이 토큰에 게시물을 읽을 권한(instagram_basic · pages_read_engagement)이 없어요. Meta 콘솔에서 권한을 추가해 주세요. (" + m + ")";
  }
  if (/nonexisting field|unsupported get request|unknown path|does not exist/i.test(m)) {
    return "계정 ID를 찾지 못했어요 — IG 계정 ID를 직접 넣어 다시 시도해 주세요. (" + m + ")";
  }
  if (/rate limit|too many|limit reached/i.test(m)) {
    return "요청이 너무 많아요. 1~2분 뒤 다시 시도해 주세요. (" + m + ")";
  }
  return "인스타에서 불러오지 못했어요 — " + m;
}
function igGet(url) {
  return fetch(url, { cache: "no-store" }).then(function (r) {
    return r.json().then(function (j) { return { ok: r.ok, j: j }; });
  });
}
/* 게시물 불러오기 — 토큰 종류에 따라 경로를 고른다.
   IG…  : https://graph.instagram.com/v21.0/me/media
   EAA… : /me/accounts → instagram_business_account.id → /{ig_id}/media
          (연결된 계정이 없으면 입력한 IG 계정 ID → 그것도 없으면 graph.instagram.com/me/media) */
function igFetchAll(token, igId, maxPages) {
  var fields = "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp";
  var FB = "https://graph.facebook.com", IG = "https://graph.instagram.com";
  var out = [];
  function mediaUrl(base, id) {
    return base + "/" + IG_API_V + "/" + (id ? encodeURIComponent(id) + "/media" : "me/media")
      + "?fields=" + fields + "&limit=50&access_token=" + encodeURIComponent(token);
  }
  function page(url, n) {
    return igGet(url).then(function (res) {
      if (res.j && res.j.error) throw new Error(igApiErr(res.j));
      if (!res.ok) throw new Error("HTTP " + res.status);
      (res.j.data || []).forEach(function (x) { out.push(x); });
      var next = res.j.paging && res.j.paging.next;
      if (next && n < (maxPages || 3)) return page(next, n + 1);
      return out;
    });
  }
  if (igTokenKind(token) === "instagram") return page(mediaUrl(IG, ""), 1);
  var accountsUrl = FB + "/" + IG_API_V + "/me/accounts?fields=instagram_business_account{id,username}&limit=100&access_token=" + encodeURIComponent(token);
  return igGet(accountsUrl).then(function (res) {
    if (res.j && res.j.error) throw new Error(igApiErr(res.j));
    var list = (res.j && res.j.data) || [];
    var found = null;
    for (var i = 0; i < list.length; i++) {
      if (list[i] && list[i].instagram_business_account && list[i].instagram_business_account.id) { found = list[i].instagram_business_account; break; }
    }
    var id = (found && found.id) || String(igId || "").trim();
    if (id) {
      return page(mediaUrl(FB, id), 1).catch(function (e) {
        if (found) throw e;                          // 연결된 계정은 확실하니 그 오류를 보여 준다
        return page(mediaUrl(IG, ""), 1);            // 직접 넣은 ID가 틀렸으면 IG 그래프로 한 번 더
      });
    }
    return page(mediaUrl(IG, ""), 1);
  });
}

function mergeIgPosts(list) {
  var now = Date.now();
  var posts = ((state.ig && state.ig.posts) || []).slice();
  var byId = {};
  posts.forEach(function (p) { byId[p.id] = p; });
  list.forEach(function (raw) {
    var p = igPostFromRaw(raw, now);
    if (!p) return;
    var prev = byId[p.id];
    if (prev) {
      prev.thumb = p.thumb || prev.thumb;
      prev.mediaUrl = p.mediaUrl || prev.mediaUrl;
      prev.caption = p.caption || prev.caption;
      prev.permalink = p.permalink || prev.permalink;
      prev.ts = p.ts || prev.ts;
      if (!prev.manual) prev.type = p.type;
      prev.at = now;
    } else {
      posts.push(p);
      byId[p.id] = p;
    }
  });
  posts.sort(function (a, b) { return (b.ts || 0) - (a.ts || 0); });
  state.ig = { handle: (state.ig && state.ig.handle) || "", posts: posts.slice(0, 400), at: now };
  maybeSync();
  render();
}

function renderIgPanel() {
  if (!$("igHandle")) return;
  var ig = state.ig || { posts: [] };
  var tok = igToken();
  if (document.activeElement !== $("igHandle")) $("igHandle").value = ig.handle || "";
  if ($("igToken") && document.activeElement !== $("igToken") && $("igToken").type === "password") {
    $("igToken").value = tok ? "••••••••••" : "";
  }
  if ($("igUserId") && document.activeElement !== $("igUserId")) $("igUserId").value = igUserId();
  var n = (ig.posts || []).length;
  $("igState").textContent = tok ? ("연결됨 · 게시물 " + n + "개") : (n ? "수동 기록 " + n + "개" : "연결 안 됨");
}

/* 토큰 저장 — 이 기기의 localStorage에만 (코드·공개 파일에 넣지 않는다) */
function igSaveToken() {
  var val = ($("igToken").value || "").trim();
  var token = val && val.indexOf("•") !== 0 ? val : igToken();
  var id = ($("igUserId").value || "").trim();
  if (!token) { toast("액세스 토큰을 넣어 주세요"); $("igToken").focus(); return false; }
  setIgToken(token);
  setIgUserId(id);
  renderIgPanel();
  $("igNote").innerHTML = "토큰을 <b>이 기기에만</b> 저장했어요 (" + (igTokenKind(token) === "instagram" ? "Instagram Graph" : "Facebook 경유") + "). 이제 <b>인스타 게시물 동기화</b>를 눌러 주세요.";
  toast("토큰을 이 기기에만 저장했어요");
  return true;
}

function igConnect() {
  var val = ($("igToken").value || "").trim();
  var token = val && val.indexOf("•") !== 0 ? val : igToken();
  var igId = (($("igUserId") && $("igUserId").value) || "").trim() || igUserId();
  if (!token) {
    toast("액세스 토큰을 넣어 주세요 — 없으면 업로드 기록으로 썸네일을 넣을 수 있어요");
    if ($("igToken")) $("igToken").focus();
    return;
  }
  setIgToken(token);
  if (igId) setIgUserId(igId);
  var btn = $("igConnect");
  btn.disabled = true;
  btn.textContent = "불러오는 중…";
  $("igNote").textContent = "인스타에서 게시물을 불러오는 중… (" + (igTokenKind(token) === "instagram" ? "Instagram Graph" : "Facebook 경유") + ")";
  igFetchAll(token, igId, 3).then(function (list) {
    if (!list || !list.length) {
      $("igNote").innerHTML = "게시물을 받지 못했어요 — 토큰 권한(<b>instagram_basic</b>)과 계정 유형(프로페셔널)을 확인해 주세요. IG 계정 ID를 직접 넣어 다시 시도해도 됩니다.";
      toast("게시물을 받지 못했어요 — 권한·계정 유형을 확인해 주세요");
      return;
    }
    mergeIgPosts(list);
    $("igNote").innerHTML = "게시물 <b>" + list.length + "개</b>를 불러와 달력·업로드 기록에 반영했어요. 게시물의 올린 날짜가 업로드 날짜로 집계됩니다. 유형은 캡션 키워드로 자동 분류했고 달력에서 바꿀 수 있어요.";
    renderIgPanel();
    renderDash();
    toast("📸 인스타 게시물 " + list.length + "개를 달력에 반영했어요");
  }).catch(function (e) {
    var msg = (e && e.message) || "";
    if (/Failed to fetch|NetworkError|load failed/i.test(msg)) {
      $("igNote").innerHTML = "브라우저에서 인스타 API 호출이 막혔어요(CORS). <b>JSON 붙여넣기</b>나 단축어로 가져오면 똑같이 달력에 반영됩니다.";
    } else {
      $("igNote").innerHTML = "⚠️ <b>인스타 연결 실패</b> — " + esc(msg);
    }
    toast("인스타 연결 실패 — " + cut(msg, 60));
  }).then(function () {
    btn.disabled = false;
    btn.textContent = "인스타 게시물 동기화";
  });
}

function igToggleTokenView() {
  var el = $("igToken");
  if (!el) return;
  var eye = $("igTokenEye");
  if (el.type === "password") {
    var tok = igToken();
    if (!tok) { toast("저장된 토큰이 없어요 — 먼저 붙여넣고 저장해 주세요"); return; }
    el.type = "text";
    el.value = tok;
    if (eye) { eye.textContent = "숨기기"; eye.setAttribute("aria-pressed", "true"); }
  } else {
    el.type = "password";
    el.value = igToken() ? "••••••••••" : "";
    if (eye) { eye.textContent = "보기"; eye.setAttribute("aria-pressed", "false"); }
  }
}

function igJsonImport() {
  var raw = ($("igJson").value || "").trim();
  if (!raw) { toast("JSON을 붙여넣어 주세요"); return; }
  var data = safeParse(raw, null);
  if (!data) { toast("JSON 형식을 읽지 못했어요 — data 배열([{…}]) 형태로 넣어 주세요"); return; }
  var list = Array.isArray(data) ? data : (data.data || data.posts || data.items || []);
  if (!list || !list.length) { toast("게시물이 없어요 — data 배열을 확인해 주세요"); return; }
  mergeIgPosts(list);
  $("igJson").value = "";
  var n = (state.ig.posts || []).length;
  $("igNote").textContent = "JSON에서 " + list.length + "개를 반영했어요 (전체 " + n + "개).";
  renderIgPanel(); renderDash();
  toast("📸 인스타 게시물 " + list.length + "개를 달력에 반영했어요");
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
  if (state.ig) { state.ig.posts = []; state.ig.at = now; }
  closeDetail();
  maybeSync();
  render();
  toast("모두 지웠어요");
}

/* ───────────────── 14-1. 우측 하단 FAB · 바로 쓰기 ─────────────────
   어느 탭(인박스·대시보드)이나 어느 스크롤 위치에서든 누르면 열리고,
   입력창에 바로 커서가 가서 그 자리에서 적고 Enter로 담는다.
   저장은 상단 입력창과 똑같은 addIdea() 길로 가서 데이터 형식이 갈라지지 않는다. */
var quickTouched = { type: false, due: false, channel: false, star: false };

function refreshQuickPreview() {
  var ta = $("quickInput");
  if (!ta) return;
  ta.style.height = "auto";
  // 좁은 화면에서는 입력칸을 110~120px로 묶어 키보드 위 가시영역(약 460px) 안에 모달 전체가 들어오게 한다
  var narrow = window.innerWidth <= 700;
  var minH = narrow ? 110 : 132;
  var cap = narrow ? 120 : window.innerHeight * 0.46;
  ta.style.height = Math.min(Math.max(ta.scrollHeight, minH), cap) + "px";
  var cls = classify(ta.value, "");
  if (!quickTouched.type) $("quickType").value = cls.type;
  if (!quickTouched.due) $("quickDue").value = cls.due;
  if (!quickTouched.channel) $("quickChannel").value = cls.channel;
  if (!quickTouched.star) {
    $("quickStar").classList.toggle("on", !!cls.star);
    $("quickStar").setAttribute("aria-pressed", cls.star ? "true" : "false");
  }
  syncChipRows(["quickType", "quickDue", "quickChannel"]);
  if ($("quickNarr")) $("quickNarr").textContent = narrCounter(ta.value);
}

/* iOS 키보드(visualViewport) 대응 — 키보드가 올라오면 보이는 영역(높이·offsetTop)을 모달에 알려 준다.
   모바일에서 바로 쓰기·상세·업로드 모달이 보이는 영역 안에 머물도록 위치·높이를 맞춘다. */
function syncModalViewport() {
  var vv = window.visualViewport;
  if (kbOpen && window.innerWidth > 700) setKbOpen(false);   // v21: 넓은 화면으로 돌아오면 컴팩트 모드 해제
  var els = ["quickModal", "detailModal", "uploadModal"].map(function (id) { return $(id); }).filter(Boolean);
  if (!vv || window.innerWidth > 700) {
    els.forEach(function (el) { el.style.removeProperty("--vv-top"); el.style.removeProperty("--vv-h"); });
    return;
  }
  var h = Math.max(0, Math.round(vv.height));
  var top = Math.max(0, Math.round(vv.offsetTop));
  els.forEach(function (el) { el.style.setProperty("--vv-top", top + "px"); el.style.setProperty("--vv-h", h + "px"); });
  /* v21: 키보드가 올라온 채 입력 중이면 새 높이에 맞춰 입력칸을 다시 보이게 */
  if (kbOpen) {
    var t = detailFieldEl(document.activeElement);
    if (t) requestAnimationFrame(function () { revealFieldInBody(t, false); });
  }
}

function initViewportSync() {
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", syncModalViewport);
    window.visualViewport.addEventListener("scroll", syncModalViewport);
  }
  window.addEventListener("resize", syncModalViewport);
  window.addEventListener("orientationchange", function () { setTimeout(syncModalViewport, 250); });
}

/* ═══════════════════════════════════════════════════════════════
   v21 — 상세 모달: 키보드가 올라오면 '입력 전용' 컴팩트 모드
   본문(단계 안) 입력칸에 포커스하면 body.kb-open을 켜서
   유형/기한/채널 칩·타이머·제작 단계·단계 탭을 접고 제목 + ✓/✕만 남긴다.
   그리고 포커스된 칸(라벨 포함)이 본문 스크롤 안에 넉넉히 보이도록 스크롤을 맞춘다.
   ═══════════════════════════════════════════════════════════════ */
var kbOpen = false;
var kbLastField = null;

/* 지금 포커스된 칸이 '본문(단계 패널) 안의 글 입력칸'일 때만 그 칸을 돌려준다.
   타이머의 '분' 입력칸처럼 상단 블록에 있는 칸은 접지 않는다(접히면 칸이 사라진다). */
function detailFieldEl(a) {
  if (!a || a.id === "iosFocusProxy" || !a.closest) return null;
  /* 단계 패널 안의 글 입력칸만 — 상단 블록(타이머 '분' 칸)·버튼·체크박스는 제외 */
  if (!a.closest("#dtBody section[data-panel]")) return null;
  if (a.tagName !== "TEXTAREA" && a.tagName !== "INPUT") return null;
  if (a.tagName === "INPUT" && /^(checkbox|radio|button|submit|range|file)$/i.test(a.type || "")) return null;
  if (a.readOnly || a.disabled) return null;
  return a;
}

function setKbOpen(on) {
  on = !!on && window.innerWidth <= 700;
  if (on === kbOpen) return;
  var body = $("dtBody");
  kbOpen = on;
  document.body.classList.toggle("kb-open", on);
  var m = $("detailModal");
  if (m) m.classList.toggle("kb-open", on);
  syncModalViewport();
  if (on) {
    var t = detailFieldEl(document.activeElement);
    if (t) scheduleFieldReveal(t, true);
  } else if (body) {
    /* 키보드가 내려가면 칩·타이머·제작 단계가 다시 나타난 만큼 스크롤을 내려
       보고 있던 칸(방금 쓴 글)이 시야에서 튀지 않게 한다 */
    requestAnimationFrame(function () {
      if (kbOpen || !body) return;
      var tb = $("dtTopBlock");
      var add = 0;
      if (tb) {
        var cs = getComputedStyle(tb);
        add = tb.offsetHeight + (parseFloat(cs.marginBottom) || 0);
      }
      if (add > 0) body.scrollTop = Math.max(0, body.scrollTop + add);
      if (kbLastField && body.contains(kbLastField)) setTimeout(function () { revealFieldInBody(kbLastField, false); }, 60);
    });
  }
}

/* 입력칸(라벨 포함)이 본문 스크롤 안에 보이도록 — 키보드 높이 변화에 맞춰 여러 번 시도 */
function scheduleFieldReveal(el, atFocus) {
  [0, 90, 200, 340, 520, 760].forEach(function (ms) {
    setTimeout(function () {
      if (document.activeElement !== el && ms > 0) return;
      revealFieldInBody(el, atFocus && ms < 400);
    }, ms);
  });
}

/* textarea 안 캐럿이 위에서 몇 px 떨어졌는지 대략 계산 (줄바꿈·줄넘김 어림) */
function caretOffsetInTa(ta) {
  try {
    var cs = getComputedStyle(ta);
    var fs = parseFloat(cs.fontSize) || 15;
    var lh = parseFloat(cs.lineHeight) || fs * 1.55;
    var padT = parseFloat(cs.paddingTop) || 0;
    var usable = Math.max(60, (ta.clientWidth || 280) - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0));
    var perLine = Math.max(6, Math.floor(usable / (fs * 0.94)));   // 한글 기준 어림
    var before = String(ta.value || "").slice(0, ta.selectionStart || 0);
    var lines = 0;
    before.split("\n").forEach(function (row) {
      lines += Math.max(1, Math.ceil(row.length / perLine));
    });
    return padT + Math.max(1, lines) * lh;
  } catch (e) { return null; }
}

function revealFieldInBody(el, useCaret) {
  var body = $("dtBody");
  if (!body || !el || !body.contains(el)) return;
  var box = (el.closest && el.closest(".field")) || el;
  var b = body.getBoundingClientRect();
  var r = box.getBoundingClientRect();
  var padT = 8, padB = 10;
  var visTop = b.top + padT, visBot = b.bottom - padB;
  var visH = Math.max(40, visBot - visTop);
  if (!b.height) return;
  if (r.height >= visH) {
    /* 칸이 화면보다 큼 → 라벨부터 위쪽에 붙이되, 캐럿이 아래로 멀면 캐럿까지 따라간다 */
    var delta = r.top - visTop;
    if (useCaret && el.tagName === "TEXTAREA") {
      var caret = caretOffsetInTa(el);
      if (caret != null) {
        var er = el.getBoundingClientRect();
        var caretY = (er.top - r.top) + caret;
        if (caretY > visH - 56) delta = (r.top - visTop) + (caretY - (visH - 56));
      }
    }
    body.scrollTop += Math.round(delta);
    return;
  }
  if (r.bottom > visBot) body.scrollTop += Math.round(r.bottom - visBot);
  else if (r.top < visTop) body.scrollTop += Math.round(r.top - visTop);
}

function initDetailKeyboardMode() {
  var m = $("detailModal");
  if (!m) return;
  m.addEventListener("focusin", function (e) {
    var t = detailFieldEl(e.target);
    if (!t) return;
    kbLastField = t;
    if (window.innerWidth <= 700) setKbOpen(true);      // 키보드가 올라오기 전에 먼저 자리를 비켜 준다
    scheduleFieldReveal(t, true);
  });
  m.addEventListener("focusout", function () {
    setTimeout(function () {
      if (!detailFieldEl(document.activeElement)) setKbOpen(false);
    }, 70);
  });
  /* 키보드가 내려가거나 화면이 돌아가면 모드·스크롤을 원래대로 */
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden") setKbOpen(false);
  });
}

/* iOS 가상 키보드: 사용자 제스처 안에서 '지금' 입력칸에 포커스
   iOS Safari는 ① display:none인 모달 안의 입력칸이나 ② 화면 밖에 있는 입력칸에 포커스를 주면
   가상 키보드를 올리지 않고, 사용자 제스처 밖(setTimeout)의 focus도 무시한다.
   그래서 FAB를 누른 그 동기 콜스택 안에서
   ① 늘 화면 안에 있는 2px 프록시(#iosFocusProxy)에 포커스해 키보드 세션을 열고
   ② 모달을 열어(display:block) 애니메이션 없이(.instant) 화면 안에 놓은 뒤
   ③ void ta.offsetHeight로 강제 동기 리플로우하고
   ④ 같은 콜스택에서 실제 입력칸으로 포커스를 넘긴다.
   프록시는 ta로 포커스가 옮겨간 뒤에도 그대로 두고(먼저 blur하면 iOS가 키보드를 내린다),
   모달을 닫을 때 dropSheetFocus()로 정리한다. */
var kbTargetId = null;
function iosKbProxy() {
  var p = $("iosFocusProxy");
  if (!p) return null;
  try { p.focus({ preventScroll: true }); } catch (e) { try { p.focus(); } catch (_e) {} }
  return p;
}
function focusNow(id) {
  var t = $(id || kbTargetId);
  if (!t) return false;
  try { t.focus({ preventScroll: true }); } catch (e) { try { t.focus(); } catch (_e) { return false; } }
  return document.activeElement === t;
}
function revealInstant(el) {
  if (!el) return;
  el.classList.add("instant");
  void el.offsetHeight;              // 강제 동기 리플로우 — 첫 프레임부터 화면 안
}
function settleInstant(el) {
  if (!el) return;
  requestAnimationFrame(function () {
    requestAnimationFrame(function () { el.classList.remove("instant"); });
  });
}
function dropSheetFocus() {
  var a = document.activeElement;
  if (!a || a === document.body) return;
  if (a.id === "iosFocusProxy") { try { a.blur(); } catch (e) {} return; }
  try { if (a.closest && a.closest(".modal")) a.blur(); } catch (e) {}
}

function openQuick() {
  var m = $("quickModal");
  if (!m) return;
  kbTargetId = "quickInput";
  iosKbProxy();                     // ① 제스처 안에서 키보드 세션 열기
  m.classList.add("open");          // ② 모달 열기(display:block)
  lockScroll(true);
  syncModalViewport();
  quickTouched = { type: false, due: false, channel: false, star: false };
  var ta = $("quickInput");
  ta.value = "";
  refreshQuickPreview();
  revealInstant(m);
  void ta.offsetHeight;             // ③ 강제 동기 리플로우
  focusNow("quickInput");           // ④ 같은 동기 콜스택에서 실제 입력칸으로
  settleInstant(m);
  // 레이아웃·visualViewport가 늦게 잡히는 경우를 위한 한 번의 재시도
  setTimeout(function () {
    if (!m.classList.contains("open")) return;
    if (document.activeElement === ta) return;
    syncModalViewport();
    focusNow("quickInput");
  }, 150);
}

function closeQuick() {
  var m = $("quickModal");
  if (!m) return;
  m.classList.remove("open");
  m.classList.remove("instant");
  lockScroll(false);
  dropSheetFocus();                 // 모달을 닫으면 포커스(키보드)도 함께 정리
}

function submitQuick() {
  var ta = $("quickInput");
  var v = ta.value.trim();
  if (!v) { ta.focus(); return; }
  var url = "";
  var m = v.match(/https?:\/\/[^\s]+/);
  if (m && m[0].length > 12) url = m[0];
  var it = addIdea(v, url, {
    type: $("quickType").value, due: $("quickDue").value, channel: $("quickChannel").value,
    star: $("quickStar").classList.contains("on")
  });
  quickTouched = { type: false, due: false, channel: false, star: false };
  ta.value = "";
  closeQuick();
  if (it) {
    toast("인박스에 담았어요 · " + it.type + " · " + it.due + " · " + it.channel);
    if (!authUser && pendingCount === 1) setTimeout(function () { toast("로그인하면 폰·노트북이 이어져요"); }, 2100);
  }
}

function initQuick() {
  fillSelect($("quickType"), TYPES, "정보신뢰형");
  fillSelect($("quickDue"), DUES, "1주일 내");
  fillSelect($("quickChannel"), CHANNELS, "스레드");
  $("quickType").classList.add("type");
  renderChipRow("quickType"); renderChipRow("quickDue"); renderChipRow("quickChannel");

  $("fabWrite").addEventListener("click", openQuick);
  // 프록시에 글자가 들어오면 = 포커스 넘기기가 늦은 경우 — 그 글자를 실제 입력칸으로 옮기고 다시 포커스
  var proxy = $("iosFocusProxy");
  if (proxy) proxy.addEventListener("input", function () {
    var v = proxy.value; proxy.value = "";
    var t = kbTargetId ? $(kbTargetId) : null;
    if (!t) return;
    if (v) { t.value += v; t.dispatchEvent(new Event("input", { bubbles: true })); }
    focusNow(kbTargetId);
  });
  $("quickClose").addEventListener("click", closeQuick);
  $("quickAdd").addEventListener("click", submitQuick);
  $("quickSaveTop").addEventListener("click", submitQuick);

  var ta = $("quickInput");
  ta.addEventListener("input", refreshQuickPreview);
  if ($("quickNarr")) $("quickNarr").textContent = narrCounter("");
  ta.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); submitQuick(); }
  });
  $("quickStar").addEventListener("click", function () {
    quickTouched.star = true;
    var on = !this.classList.contains("on");
    this.classList.toggle("on", on);
    this.setAttribute("aria-pressed", on ? "true" : "false");
  });
  [["quickType", "type"], ["quickDue", "due"], ["quickChannel", "channel"]].forEach(function (p) {
    $(p[0]).addEventListener("change", function () { quickTouched[p[1]] = true; });
  });

  // 백업 안내 바
  $("backupBarSave").addEventListener("click", exportJson);
  $("backupBarHide").addEventListener("click", function () {
    try { localStorage.setItem(BACKUP_BAR_LS, "1"); } catch (e) {}
    renderBackupBar();
  });
}

/* 로그인 전(이 기기에만 있는) 아이디어가 있을 때만 — 1탭 백업 안내 */
function renderBackupBar() {
  var el = $("backupBar");
  if (!el) return;
  var hidden = false;
  try { hidden = localStorage.getItem(BACKUP_BAR_LS) === "1"; } catch (e) {}
  var show = !authUser && state.items.length > 0 && !hidden;
  el.hidden = !show;
  if (show) $("backupBarN").textContent = state.items.length + "개";
}

/* ───────────────────────── 15. 이벤트 연결 ───────────────────────── */
function initComposer() {
  fillSelect($("pvType"), TYPES, "정보신뢰형");
  fillSelect($("pvDue"), DUES, "1주일 내");
  fillSelect($("pvChannel"), CHANNELS, "스레드");
  $("pvType").classList.add("type");
  renderChipRow("pvType"); renderChipRow("pvDue"); renderChipRow("pvChannel");
  var touched = { type: false, due: false, channel: false, star: false };

  function refresh() {
    var cls = classify($("composerInput").value, "");
    if (!touched.type) $("pvType").value = cls.type;
    if (!touched.due) $("pvDue").value = cls.due;
    if (!touched.channel) $("pvChannel").value = cls.channel;
    if (!touched.star && cls.star) { $("pvStar").classList.add("on"); $("pvStar").setAttribute("aria-pressed", "true"); }
    else if (!touched.star && !cls.star) { $("pvStar").classList.remove("on"); $("pvStar").setAttribute("aria-pressed", "false"); }
    syncChipRows(["pvType", "pvDue", "pvChannel"]);
  }
  var ta = $("composerInput");
  ta.addEventListener("input", function () {
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, window.innerHeight * 0.42) + "px";
    if ($("composerNarr")) $("composerNarr").textContent = narrCounter(ta.value);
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
    if ($("composerNarr")) $("composerNarr").textContent = narrCounter("");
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
    var dn = e.target.closest("[data-done]");
    if (dn) { e.stopPropagation(); toggleDone(dn.dataset.done); return; }
    var rec = e.target.closest("[data-rec]");
    if (rec) { e.stopPropagation(); openUpload(rec.dataset.rec); return; }
    var star = e.target.closest("[data-star]");
    if (star) { e.stopPropagation(); toggleStar(star.dataset.star); return; }
    var card = e.target.closest(".card");
    if (card) openDetail(card.dataset.id);
  });
}

function initDetail() {
  initOrigRef();                       // v14: '처음 던진 원문' 참고 박스 접기/펼치기
  initDetailKeyboardMode();            // v21: 입력칸 포커스 시 상단 접기 + 입력칸 보이게
  $("dtClose").addEventListener("click", closeDetail);
  $("dtSaveTop").addEventListener("click", saveDetailNow);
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
  /* 상세 모달 — 제작 단계 원탭 */
  if ($("dtTrack")) $("dtTrack").addEventListener("click", function (e) {
    var b = e.target.closest("[data-dtk]");
    if (!b) return;
    var kind = b.dataset.dtk;
    var it = findItem(currentId);
    if (!it) return;
    if (kind === "plan") {
      if (!hasPlan(it)) { showStep("3"); toast("3단계 해결책을 쓰면 기획 완료로 기록돼요"); }
      else toast("기획 완료 · " + shortDate(planDateOf(it)) + " — 3단계 해결책을 처음 쓴 날이에요");
      return;
    }
    toggleStage(it.id, kind, todayKey());
    renderDetailTrack(findItem(currentId));
  });
  /* 1단계 레퍼런스 링크 키워드 칩 → 유튜브 Shorts */
  if ($("refKwChips")) $("refKwChips").addEventListener("click", function (e) {
    var b = e.target.closest("[data-refkw]");
    if (b) openRefKw(b.dataset.refkw);
  });
  Object.keys(FIELD_MAP).forEach(function (id) {
    var el = $(id);
    if (!el) return;
    el.addEventListener("input", function () { applyField(id, el.value); });
  });
  if ($("fDraftNote")) $("fDraftNote").addEventListener("input", function () { renderDraftSeedNote(findItem(currentId)); });
  if ($("draftReloadBtn")) $("draftReloadBtn").addEventListener("click", reloadDraftFromOrig);
  /* v24: 5단계 최종 기획본 — 3단계 수정본 다시 채우기 */
  if ($("planReloadBtn")) $("planReloadBtn").addEventListener("click", reloadPlanFrom3);
  /* v24: 5단계 '내가 완성한 초반 3초' — 기획본 [훅] 줄에 넣기 / 복사 */
  if ($("planHookToPlan")) $("planHookToPlan").addEventListener("click", hookToPlan);
  if ($("planHookCopy")) $("planHookCopy").addEventListener("click", function () {
    var it = findItem(currentId);
    var v = String((it && it.stage && it.stage.hook) || "").trim();
    if (!v) { toast("복사할 초반 3초 문장이 없어요"); return; }
    copyText(v);
    toast("초반 3초 문장을 복사했어요");
  });
  /* 원문 칸은 입력하는 동안 높이가 글 길이를 따라간다 */
  if ($("fOrig")) $("fOrig").addEventListener("input", function () { autosizeTa(this); renderFirstLineCheck(); });
  if ($("fYtIntro")) $("fYtIntro").addEventListener("input", function () { renderFirstLineCheck(); });
  window.addEventListener("resize", function () { if (currentStep === "1") autosizeOrig(); });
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
  /* v25: 스레드 포맷 빈 틀 — 메모에 이미 쓴 글이 있으면 지우지 않고 아래에 덧붙인다 */
  if ($("thfFill")) $("thfFill").addEventListener("click", function () {
    var ta = $("fOrig");
    if (!ta) return;
    var tpl = "첫 줄 (핵심 문장): \n\n본문 (후킹): \n\n[댓글 1]\n\n[댓글 2]\n\n[댓글 3]\n\n[마지막 댓글 — 링크 + CTA]";
    if (ta.value.trim()) {
      ta.value = ta.value.replace(/\s+$/, "") + "\n\n──────────\n\n" + tpl;
    } else {
      ta.value = tpl;
    }
    ta.dispatchEvent(new Event("input", { bubbles: true }));
    autosizeTa(ta);
    renderFirstLineCheck();
    try { ta.focus({ preventScroll: true }); } catch (e) { }
    toast("스레드 포맷 틀을 넣었어요 — 순서대로 채워 보세요");
  });

  $("dtStar").addEventListener("click", function () { toggleStar(currentId); });
  $("dtDoneBtn").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    if (it.done) {
      setDone(currentId, false);
      toast("완료를 취소했어요");
    } else {
      var d = setDone(currentId, true);
      if (!openParty(d, currentStep === "5")) {
        toastAction("✓ 완료! 빨간 줄 그었어요 · " + shortDate(d.uploadDate) + " 업로드", "업로드 정보", function () { openUpload(currentId || d.id); }, 6000);
      }
    }
    renderDoneHead(findItem(currentId));
    renderDetailMeta();
  });
  /* v17: 5단계 맨 아래 '🎉 기획 완성 — 완료 처리' */
  if ($("planDoneBtn")) $("planDoneBtn").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    if (!it.done) {
      setDone(currentId, true);
      renderDoneHead(findItem(currentId));
      renderDetailMeta();
    }
    openParty(findItem(currentId), true);
  });
  document.querySelectorAll("#dlvSeg button").forEach(function (b) {
    b.addEventListener("click", function () {
      var it = findItem(currentId);
      if (!it) return;
      it.deliver = b.dataset.dlv;
      it.upd = Date.now();
      renderDlv(it);
      maybeSync();
      renderDetailMeta();
      if (currentStep === "5") renderBrief();
    });
  });
  $("hookSug").addEventListener("click", function (e) {
    var b = e.target.closest("[data-hookuse]");
    if (!b) return;
    var sg = hookSugCache[Number(b.dataset.hookuse)];
    if (!sg) return;
    $("fHook").value = sg.text;
    applyField("fHook", sg.text);
    toast("후킹 문장을 넣었어요 — " + sg.name);
  });
  $("dtCopy").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    var txt = [it.stage.plan || it.stage.brain || it.text, it.stage.hook ? "\n\n[3초 훅] " + it.stage.hook : "",
      it.stage.caption ? "\n\n[캡션 메모] " + it.stage.caption : "",
      it.stage.cta ? "\n\n[CTA 방향] " + it.stage.cta : ""].join("");
    copyText(txt.trim());
    toast("기획본을 복사했어요");
  });
  $("dtDelete").addEventListener("click", function () { deleteIdea(currentId); });

  // 키워드 (v17: 4단계는 1단계와 같은 'refkw' 카드 · 키워드를 누르면 유튜브 Shorts)
  if ($("kwChips")) $("kwChips").addEventListener("click", function (e) {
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
      renderKw(); renderRefKw4(); renderDetailMeta(); maybeSync();
      return;
    }
    var chip = e.target.closest("[data-kw]");
    if (chip) {
      var key = chip.dataset.kw;
      kwSel[key] = !kwSel[key];
      renderKw();
    }
  });
  if ($("refKw4Chips")) $("refKw4Chips").addEventListener("click", function (e) {
    var b = e.target.closest("[data-refkw4]");
    if (b) openRefKw(b.dataset.refkw4);
  });
  function addKeyword() {
    var it = findItem(currentId);
    if (!it || !$("kwInput")) return;
    var v = $("kwInput").value.trim().replace(/^#/, "");
    if (!v) return;
    var list = it.kw.length ? it.kw.slice() : it.kwAuto.slice();
    if (list.indexOf(v) === -1) list.push(v);
    it.kw = list;
    it.kwManual = uniqList((it.kwManual || []).concat(v), 20);
    it.kwEdited = true; it.upd = Date.now();
    $("kwInput").value = "";
    renderKw(); renderRefKw4(); renderRefKw(); renderDetailMeta(); maybeSync();
  }
  if ($("kwAdd")) $("kwAdd").addEventListener("click", addKeyword);
  if ($("kwInput")) $("kwInput").addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); addKeyword(); }
  });
  if ($("kwMoreBtn")) $("kwMoreBtn").addEventListener("click", expandKeywords);
  if ($("kwReextract")) $("kwReextract").addEventListener("click", function () {
    var it = findItem(currentId);
    if (!it) return;
    it.kwEdited = false;
    it.kwAuto = extractKeywords(kwSource(it));
    it.kw = uniqList((it.kwManual || []).concat(it.kwAuto), 10);
    it.upd = Date.now();
    kwSel = {};
    renderKw(); renderRefKw4(); renderDetailMeta(); maybeSync();
    toast("주제 키워드를 다시 뽑았어요 — " + (it.kwAuto.length ? it.kwAuto.join(", ") : "클러스터를 못 찾았어요"));
  });

  // 유튜브 (v17: 4단계는 키워드 칩 하나로 바로 Shorts를 연다 — 별도 버튼 없음)
  if ($("ytSearchBtn")) $("ytSearchBtn").addEventListener("click", function () { openYt("views"); });
  if ($("ytShortsBtn")) $("ytShortsBtn").addEventListener("click", function () { openYt("shorts"); });
  if ($("ytApiBtn")) $("ytApiBtn").addEventListener("click", function () {
    var q = currentKeywordQuery();
    if (!q) { toast("키워드를 먼저 골라 주세요"); return; }
    ytApiSearch(q);
  });
  if ($("ytResults")) $("ytResults").addEventListener("click", function (e) {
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
    var mine = e.target.closest("[data-benchmine]");
    if (mine) { focusHookForMine(); return; }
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
    var pbox = $("benchPsy-" + b.id);
    if (pbox) pbox.innerHTML = benchPsyHtml(b);
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () { maybeSync(); flashSaved(); }, 350);
  });

  function updateYtNote() {
    var q = currentKeywordQuery();
    $("ytNote").textContent = q
      ? "선택: " + q + " — 조회수순 / Shorts로 바로 열립니다."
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
  /* 예전 버전이 계정 정보(user_metadata)에 남긴 content_inbox_state 키를 한 번만 지운다.
     — 지우지 않으면 세션 JWT가 계속 커져 다른 앱 요청까지 실패할 수 있다.
     아이디어 본문은 content_inbox_states 테이블과 이 기기 localStorage에 그대로 있다. */
  if ($("setCleanMeta")) $("setCleanMeta").addEventListener("click", function () {
    if (!sbClient || !authUser) { toast("로그인하면 지울 수 있어요"); return; }
    if (!window.confirm("계정 정보에 남은 예전 백업(아이디어 사본)을 지울까요?\n아이디어는 이 기기와 content_inbox_states 테이블에 그대로 남습니다.")) return;
    var btn = $("setCleanMeta");
    btn.disabled = true;
    btn.textContent = "지우는 중…";
    var patch = {};
    patch[META_KEY] = null;
    sbClient.auth.updateUser({ data: patch }).then(function (res) {
      btn.disabled = false;
      btn.textContent = "계정에 남은 예전 백업 지우기 (권장)";
      if (res && res.error) { toast("지우지 못했어요 — " + (res.error.message || "잠시 뒤 다시")); return; }
      if (res && res.data && res.data.user) authUser = res.data.user;
      if ($("cleanMetaNote")) $("cleanMetaNote").innerHTML = "예전 백업을 <b>지웠어요.</b> 다음에 새로 로그인하면 토큰이 가벼워집니다. 아이디어는 <b>content_inbox_states 테이블</b>과 이 기기에 그대로 있어요.";
      toast("☀️ 계정에 남은 예전 백업을 지웠어요");
    }).catch(function (e) {
      btn.disabled = false;
      btn.textContent = "계정에 남은 예전 백업 지우기 (권장)";
      toast("지우지 못했어요 — " + ((e && e.message) || "잠시 뒤 다시"));
    });
  });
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
  initOAuthRecovery();
  $("authBtn").addEventListener("click", function () {
    if (authUser) { $("authModal").classList.add("open"); lockScroll(true); }
    else openAuth("login");
  });
  $("authClose").addEventListener("click", closeAuth);
  $("kakaoBtn").addEventListener("click", signInKakao);
  $("googleBtn").addEventListener("click", signInGoogle);
  /* v13: 마케팅 수신 동의 체크박스 — 로그인 모달·계정·설정이 같은 상태를 본다 */
  MKT_BOX_IDS.forEach(function (id) {
    var el = $(id);
    if (el) el.addEventListener("change", function () { setMarketingConsent(!!el.checked); });
  });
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

/* ── v27: ✉️ 매주 해외 SNS 실행형 인사이트 — 이메일 신청 → Supabase newsletter_subscribers ── */
var NL_STORE = "ci_nl_v1";
function nlRead() {
  try { var o = JSON.parse(localStorage.getItem(NL_STORE) || "{}"); return o && typeof o === "object" ? o : {}; }
  catch (e) { return {}; }
}
function nlWrite(o) { try { localStorage.setItem(NL_STORE, JSON.stringify(o)); } catch (e) { } }
function nlSay(text, kind) {
  var msg = $("nlMsg");
  if (!msg) return;
  msg.hidden = false;
  msg.className = "nl-msg " + (kind || "");
  msg.textContent = text;
}
function nlDone(email) {
  var card = $("nlCard");
  if (card) card.classList.add("is-done");
  nlSay("구독 신청이 완료되었어요! 매주 인사이트 보내드릴게요 ✨", "ok");
  var s = nlRead(); s.email = email; s.at = Date.now(); delete s.pending; nlWrite(s);
}
function nlPost(email, token, uid) {
  return fetch(SB_URL + "/rest/v1/newsletter_subscribers", {
    method: "POST",
    headers: {
      "apikey": SB_KEY,
      "Authorization": "Bearer " + (token || SB_KEY),
      "Content-Type": "application/json",
      "Prefer": "return=minimal"
    },
    body: JSON.stringify([{ email: email, user_id: uid || null, source: "content-inbox" }])
  });
}
/* 이메일 하나를 실제로 보낸다 — 인박스 하단 카드와 로그인 게이트가 같이 쓴다 */
function nlSend(email, cb) {
  var send = function (token, uid) {
    nlPost(email, token, uid).then(function (r) {
      cb((r.ok || r.status === 409) ? "ok" : "err");   // 409 = 이미 신청된 이메일
    }).catch(function () { cb("err"); });
  };
  if (sbClient && sbClient.auth && sbClient.auth.getSession) {
    sbClient.auth.getSession().then(function (res) {
      var sess = (res && res.data && res.data.session) || null;
      send(sess && sess.access_token, sess && sess.user && sess.user.id);
    }).catch(function () { send(null, null); });
  } else {
    send(null, null);
  }
}
function nlBusy(btn, on) {
  if (!btn) return;
  btn.disabled = !!on;
  btn.textContent = on ? "보내는 중…" : "신청하기";
}
function nlPending(email) {
  var s = nlRead(); s.pending = email; nlWrite(s);
}
/* 한 폼을 붙인다 — ids: {form, input, btn, msg, card} */
function nlBind(ids, opts) {
  var form = $(ids.form), inp = $(ids.input), btn = $(ids.btn), msg = $(ids.msg), card = ids.card ? $(ids.card) : null;
  if (!form || !inp) return;
  var say = function (text, kind) {
    if (!msg) return;
    msg.hidden = false;
    msg.className = "nl-msg " + (kind || "");
    msg.textContent = text;
  };
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var email = (inp.value || "").trim().toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
      say("이메일 주소를 한 번만 확인해 주세요.", "err");
      try { inp.focus(); } catch (e2) { }
      return;
    }
    nlBusy(btn, true);
    nlSend(email, function (res) {
      nlBusy(btn, false);
      if (res === "ok") {
        var s = nlRead(); s.email = email; s.at = Date.now(); delete s.pending; nlWrite(s);
        if (card) card.classList.add("is-done");
        say("구독 신청이 완료되었어요! 매주 인사이트 보내드릴게요 ✨", "ok");
        toast("구독 신청 완료 — 매주 인사이트 보내드릴게요 ✨");
        return;
      }
      /* 저장이 안 됐을 때도 이메일을 잃지 않게 기기에 임시로 남겨 둔다 */
      nlPending(email);
      say("지금은 신청을 저장하지 못했어요. 잠시 후 다시 한 번 눌러 주세요.", "err");
    });
  });
  return { say: say };
}
function initNewsletter() {
  var s = nlRead();
  /* 인박스 하단 카드 */
  if ($("nlForm")) {
    nlBind({ form: "nlForm", input: "nlEmail", btn: "nlBtn", msg: "nlMsg", card: "nlCard" });
    if (s.email) {
      if ($("nlCard")) $("nlCard").classList.add("is-done");
      nlSay("이미 신청한 이메일이에요 — 매주 인사이트 보내드릴게요 ✨", "ok");
    } else if (s.pending && $("nlEmail")) {
      $("nlEmail").value = s.pending;
      nlSay("지난번 신청이 저장되지 않았어요. 다시 한 번 눌러 주세요.", "err");
    }
  }
  /* 로그인 게이트 — 로그인 없이도 신청할 수 있게 */
  if ($("gateNlForm")) {
    var g = nlBind({ form: "gateNlForm", input: "gateNlEmail", btn: "gateNlBtn", msg: "gateNlMsg" });
    if (s.email) {
      if (g) g.say("이미 신청한 이메일이에요 — 매주 인사이트 보내드릴게요 ✨", "ok");
      if ($("gateNlForm")) $("gateNlForm").style.display = "none";
    } else if (s.pending && $("gateNlEmail")) {
      $("gateNlEmail").value = s.pending;
      if (g) g.say("지난번 신청이 저장되지 않았어요. 다시 한 번 눌러 주세요.", "err");
    }
  }
}

/* ── v27: '기획본 잘 짜는 법' 팁 모음 — 팁을 추가하면 배지 개수가 자동으로 따라간다 ── */
function initWriteTips() {
  var list = $("tipList");
  var badge = $("tipCount");
  if (!list || !badge) return;
  var n = list.querySelectorAll(".tip-item").length;
  badge.textContent = "팁 " + n + "개";
  var books = $("bookList"), bookBadge = $("bookCount");
  if (books && bookBadge) {
    var b = books.querySelectorAll(".book-item").length;
    bookBadge.textContent = b + "분야";
  }
}

/* ── v25: 인박스 상단 가이드 — 누르면 입력창에 바로 담기 (v28: 개수 배지 자동) ── */
function initGuide() {
  var box = $("ideaGuide");
  if (!box) return;
  var cnt = $("guideCount");
  if (cnt) cnt.textContent = box.querySelectorAll("[data-guide]").length + "가지";
  box.addEventListener("click", function (e) {
    var b = e.target && e.target.closest ? e.target.closest("[data-guide]") : null;
    if (!b) return;
    var txt = b.getAttribute("data-guide") || "";
    var ta = $("composerInput");
    if (!ta) return;
    ta.value = txt;
    ta.dispatchEvent(new Event("input", { bubbles: true }));   // 자동 분류·글자수 갱신
    box.open = false;
    try { ta.focus({ preventScroll: true }); ta.setSelectionRange(txt.length, txt.length); } catch (e2) { }
    b.classList.add("flash");
    setTimeout(function () { b.classList.remove("flash"); }, 900);
    toast("가이드를 입력창에 담았어요 — 문장만 다듬어 보세요");
    if (ta.scrollIntoView) ta.scrollIntoView({ block: "center", behavior: "smooth" });
  });
}

function initTabs() {
  document.querySelectorAll("#mainTabs button").forEach(function (b) {
    b.addEventListener("click", function () { setView(b.dataset.view); });
  });
}

function initDash() {
  $("mPrev").addEventListener("click", function () { shiftMonth(-1); });
  $("mNext").addEventListener("click", function () { shiftMonth(1); });
  $("mNow").addEventListener("click", function () {
    var d = new Date();
    dashYm = { y: d.getFullYear(), m: d.getMonth() };
    renderDash();
  });
  ["change", "blur"].forEach(function (ev) {
    $("goalInput").addEventListener(ev, function () { setGoal(this.value); });
  });
  $("goalInput").addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); setGoal(this.value); this.blur(); }
  });
  $("cal").addEventListener("click", function (e) {
    var cell = e.target.closest(".cal-cell[data-day]");
    if (cell) openDay(cell.dataset.day);
  });
  $("cal").addEventListener("keydown", function (e) {
    if (e.key !== "Enter" && e.key !== " ") return;
    var cell = e.target.closest(".cal-cell[data-day]");
    if (cell) { e.preventDefault(); openDay(cell.dataset.day); }
  });
  $("dayClose").addEventListener("click", closeDay);
  $("dayBody").addEventListener("click", function (e) {
    var stg = e.target.closest("[data-tkstg]");
    if (stg) {
      var dk = stg.dataset.day || dayOpenKey;
      toggleStage(stg.dataset.id, stg.dataset.tkstg, dk);
      if (dayOpenKey) openDay(dayOpenKey);
      return;
    }
    var open = e.target.closest("[data-open-item]");
    if (open) {
      var row = open.closest(".day-item");
      if (row && row.dataset.kind === "ig") return;   // 인스타 게시물은 카드가 따로 없다
      closeDay(); openDetail(open.dataset.openItem); return;
    }
    if (e.target.id === "dayToInbox") { closeDay(); setView("inbox"); }
  });
  $("dayBody").addEventListener("change", function (e) {
    var sel = e.target.closest("[data-igtype]");
    if (!sel) return;
    var post = igFindById(sel.dataset.igtype);
    if (!post) return;
    post.type = sel.value;
    post.manual = true;
    post.at = Date.now();
    if (state.ig) state.ig.at = Date.now();
    maybeSync();
    render();
    openDay(dayOpenKey);
    toast("유형을 " + sel.value + "(으)로 바꿨어요");
  });
  $("chBanner").addEventListener("click", function (e) {
    var b = e.target.closest("[data-make]");
    if (!b) return;
    var it = findItem(b.dataset.make);
    if (!it) return;
    openAtStep(it.id, Math.min(5, devCount(it) + 1));
  });
  $("igHandleSave").addEventListener("click", function () {
    var v = ($("igHandle").value || "").trim().replace(/^@+/, "");
    state.ig = state.ig || { handle: "", posts: [], at: 0 };
    state.ig.handle = v ? "@" + v : "";
    state.ig.at = Date.now();
    maybeSync();
    renderIgPanel();
    renderDash();
    toast(v ? "@" + v + " 저장했어요" : "핸들을 지웠어요");
  });
  $("igConnect").addEventListener("click", igConnect);
  if ($("igSaveToken")) $("igSaveToken").addEventListener("click", igSaveToken);
  if ($("igTokenEye")) $("igTokenEye").addEventListener("click", igToggleTokenView);
  if ($("igUserId")) $("igUserId").addEventListener("change", function () { setIgUserId(($("igUserId").value || "").trim()); });
  if ($("igToken")) $("igToken").addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); igConnect(); }
  });
  $("igDisconnect").addEventListener("click", function () {
    setIgToken("");
    setIgUserId("");
    $("igToken").value = "";
    if ($("igUserId")) $("igUserId").value = "";
    renderIgPanel();
    renderDash();
    toast("인스타 연결을 해제했어요 — 이미 불러온 게시물은 그대로 남습니다");
  });
  $("igJsonImport").addEventListener("click", igJsonImport);

  /* ── 제작 트래킹(v9) ── */
  if ($("tkDateInput")) {
    var onTkDate = function () { tkSetRecordDate(this.value); };
    $("tkDateInput").addEventListener("change", onTkDate);
    $("tkDateInput").addEventListener("input", onTkDate);
  }
  if ($("tkDateToday")) $("tkDateToday").addEventListener("click", function () { tkSetRecordDate(todayKey()); });
  if ($("tkScope")) $("tkScope").addEventListener("click", function (e) {
    var b = e.target.closest("[data-tkscope]");
    if (!b) return;
    tkScope = b.dataset.tkscope === "all" ? "all" : "todo";
    renderTkCheck();
  });
  if ($("tkList")) $("tkList").addEventListener("click", function (e) {
    var pill = e.target.closest("[data-tkset]");
    if (pill) { tkPillTap(pill.dataset.id, pill.dataset.tkset); return; }
    var open = e.target.closest("[data-tkopen]");
    if (open) { openDetail(open.dataset.tkopen); return; }
    var sc = e.target.closest("[data-tkscope]");
    if (sc) { tkScope = sc.dataset.tkscope === "all" ? "all" : "todo"; renderTkCheck(); return; }
    if (e.target.closest("[data-tkgo]")) setView("inbox");
  });
  if ($("tkWeek")) $("tkWeek").addEventListener("click", function (e) {
    var b = e.target.closest("[data-tkweek]");
    if (b) tkJumpDay(b.dataset.tkweek);
  });
  if ($("tkDays")) $("tkDays").addEventListener("click", function (e) {
    var open = e.target.closest("[data-tkopen]");
    if (open) { openDetail(open.dataset.tkopen); return; }
    var pick = e.target.closest("[data-tkpickday]");
    if (pick) {
      tkSetRecordDate(pick.dataset.tkpickday);
      var pane = document.querySelector(".tk-check-pane");
      if (pane && pane.scrollIntoView) { try { pane.scrollIntoView({ block: "start", behavior: "smooth" }); } catch (e2) {} }
      toast(shortDate(pick.dataset.tkpickday) + "로 기록할 기획본을 눌러 주세요");
      return;
    }
    var head = e.target.closest("[data-tkday]");
    if (head) tkJumpDay(head.dataset.tkday);
  });
}

function initUpload() {
  $("upClose").addEventListener("click", closeUpload);
  $("upSaveTop").addEventListener("click", function () { $("upSave").click(); });
  $("upSave").addEventListener("click", function () {
    var it = findItem(upId);
    if (it && !it.done) setDone(upId, true);
    closeUpload();
    toast("업로드 기록을 저장했어요");
  });
  $("upDoneToggle").addEventListener("click", function () {
    var it = findItem(upId);
    if (!it) return;
    var toDone = !it.done;
    setDone(upId, toDone);
    renderUpDone(findItem(upId));
    renderThumb(findItem(upId));
    if (toDone) openParty(findItem(upId), false);
  });
  $("fUpDate").addEventListener("change", function () { updateUpload({ date: this.value }); });
  $("fUpType").addEventListener("change", function () { updateUpload({ type: this.value }); });
  $("fUpChannel").addEventListener("change", function () { updateUpload({ channel: this.value }); });
  $("fUpUrl").addEventListener("change", function () { updateUpload({ url: this.value }); });
  var upTimer = null;
  $("fUpUrl").addEventListener("input", function () {
    var v = this.value;
    clearTimeout(upTimer);
    upTimer = setTimeout(function () { updateUpload({ url: v }); }, 450);
  });
  $("fUpDate").addEventListener("input", function () {
    var v = this.value;
    if (isDateKey(v)) updateUpload({ date: v });
  });
  $("thumbPick").addEventListener("click", function () { $("thumbFile").click(); });
  $("thumbClear").addEventListener("click", function () { updateUpload({ thumb: "" }); });
  $("thumbFile").addEventListener("change", function () {
    var f = this.files && this.files[0];
    this.value = "";
    if (!f) return;
    compressImage(f, function (dataUrl) {
      if (!dataUrl) { toast("이미지를 읽지 못했어요"); return; }
      if (dataUrl.length > 90000) { toast("이미지가 너무 커요 — 다른 사진을 골라 주세요"); return; }
      updateUpload({ thumb: dataUrl });
      toast("썸네일을 넣었어요");
    });
  });
}

function initModals() {
  document.querySelectorAll("[data-close]").forEach(function (el) {
    el.addEventListener("click", function () {
      var k = el.dataset.close;
      if (k === "detail") closeDetail();
      else if (k === "settings") closeSettings();
      else if (k === "auth") closeAuth();
      else if (k === "day") closeDay();
      else if (k === "upload") closeUpload();
      else if (k === "quick") closeQuick();
    });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      if ($("partyModal") && !$("partyModal").hidden) return closeParty();
      if ($("kakaoCard") && !$("kakaoCard").hidden) return dismissKakaoCard();
      if ($("detailModal").classList.contains("open")) closeDetail();
      else if ($("settingsModal").classList.contains("open")) closeSettings();
      else if ($("authModal").classList.contains("open")) closeAuth();
      else if ($("uploadModal").classList.contains("open")) closeUpload();
      else if ($("dayModal").classList.contains("open")) closeDay();
      else if ($("quickModal").classList.contains("open")) closeQuick();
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
  navigator.serviceWorker.register("sw.js?v=28").catch(function () {});
}

/* v11 — 옛 서비스워커가 옛 styles.css를 내려 화면이 깨지는 경우를 막는 안전망.
   '오늘의 제작 현황' 그리드(.tk-sum-grid)가 grid로 안 그려졌다면 스타일이 옛 버전이므로
   한 번만 캐시를 비껴 새로고침한다. (정상이면 아무 일도 안 함) */
function guardStyleVersion(tries) {
  tries = tries || 0;
  var grid = document.querySelector(".tk-sum-grid");
  if (!grid) return;
  /* styles.css가 아직 안 내려왔으면 판단하지 않고 조금 더 기다린다 (성급한 새로고침 방지) */
  var ready = false;
  try {
    for (var i = 0; i < document.styleSheets.length; i++) {
      var sh = document.styleSheets[i];
      if ((sh.href || "").indexOf("styles.css") === -1) continue;
      if (sh.cssRules && sh.cssRules.length) { ready = true; break; }
    }
  } catch (e) { ready = true; }
  if (!ready) {
    if (tries < 6) setTimeout(function () { guardStyleVersion(tries + 1); }, 700);
    return;
  }
  var ds = "";
  try { ds = getComputedStyle(grid).display; } catch (e) { return; }
  if (ds === "grid") return;
  var KEY = "ci_style_guard_v15";
  try {
    if (sessionStorage.getItem(KEY) === "1") return;
    sessionStorage.setItem(KEY, "1");
  } catch (e) { return; }
  try {
    var u = new URL(location.href);
    u.searchParams.set("v", "15");
    u.searchParams.set("fresh", String(Date.now()));
    location.replace(u.toString());
  } catch (e) { location.reload(); }
}

function init() {
  loadLocal();
  initGate();            // v25: 로그인 전 첫 화면 게이트
  initPickers();
  initComposer();
  initQuick();
  initTabs();
  initGuide();           // v25: 상단 가이드 (v28: 8가지)
  initWriteTips();       // v27: 기획본 잘 짜는 법 팁 개수 배지
  initNewsletter();      // v27: 주간 인사이트 뉴스레터 신청
  initFilters();
  initGrid();
  initDetail();
  initPlanTimer();
  initSettings();
  initAuth();
  initOnboarding();      // v25: 튜토리얼·카톡 채널 카드
  initDash();
  initUpload();
  initModals();
  initViewportSync();
  initSyncTriggers();
  renderAuth();
  render();
  handleOAuthReturn();
  registerSw();
  setTimeout(guardStyleVersion, 900);
  bootSupabase().then(function () { handleQuickAdd(); });

  // 테스트·디버그용 (읽기 전용 도우미)
  window.CI = {
    classify: classify,
    extractKeywords: extractKeywords,
    hookReport: hookReport,
    snapshot: function () { return snapshot(); },
    state: function () { return state; },
    mkt: function () {
      var p = ""; try { p = localStorage.getItem(MKT_LS) || ""; } catch (e) { }
      return { on: state.marketingConsent === true, at: state.marketingConsentAt || "", email: state.email || "", pending: p };
    },
    setMkt: setMarketingConsent,
    /* v25: 첫 화면 게이트 · 1/5 튜토리얼 상태 (읽기 전용) */
    onboarding: function () {
      return {
        gate: gateOpen, boot: gateBoot, gateHidden: !!($("authGate") && $("authGate").hidden),
        tutOpen: tutOpen, tutStep: tutStep, tutorialDone: state.tutorialDone === true,
        kakaoCard: !!($("kakaoCard") && !$("kakaoCard").hidden)
      };
    },
    mergeSnapshots: mergeSnapshots,
    ytSearchUrl: ytSearchUrl,
    oauthRedirect: oauthRedirect,
    debug: function () { return { auth: !!authUser, tableState: tableState, pushBusy: pushBusy, timer: !!pushTimer, items: state.items.length, del: Object.keys(state.deleted).length }; },
    psychReport: psychReport,
    hookSuggest: hookSuggest,
    HOOK_PSY: HOOK_PSY,
    setDone: setDone,
    toggleDone: toggleDone,
    openParty: openParty,
    closeParty: closeParty,
    setGoal: setGoal,
    goalOf: goalOf,
    channelPending: channelPending,
    dash: function () {
      return {
        ym: ymKey(dashYm.y, dashYm.m),
        goal: goalOf(ymKey(dashYm.y, dashYm.m)),
        plan: planItemsOf(dashYm.y, dashYm.m).length,
        uploads: uploadItemsOf(dashYm.y, dashYm.m).length,
        igPosts: igPostsOf(dashYm.y, dashYm.m).length
      };
    },
    setMonth: function (y, m) { dashYm = { y: y, m: m - 1 }; renderDash(); },
    /* 제작 트래킹(v9) */
    track: function () {
      var b = trackData(), t = todayKey(), wk = weekKeys(t);
      return {
        today: t, date: tkDate || t, week: wk, scope: tkScope,
        plan: dayCount(b, t, "plan"), film: dayCount(b, t, "film"), edit: dayCount(b, t, "edit"), up: dayCount(b, t, "up"),
        weekPlan: sumKeys(b, wk, "plan"), weekFilm: sumKeys(b, wk, "film"), weekEdit: sumKeys(b, wk, "edit"), weekUp: sumKeys(b, wk, "up"),
        monthPlan: sumKeys(b, monthKeys(dashYm.y, dashYm.m), "plan"),
        monthFilm: sumKeys(b, monthKeys(dashYm.y, dashYm.m), "film"),
        monthEdit: sumKeys(b, monthKeys(dashYm.y, dashYm.m), "edit"),
        monthUp: sumKeys(b, monthKeys(dashYm.y, dashYm.m), "up"),
        byDay: b
      };
    },
    trackOf: function (id) {
      var it = findItem(id);
      if (!it) return null;
      return { plan: planDateOf(it), film: filmDateOf(it), edit: editDateOf(it), up: upDoneDateOf(it), hasPlan: hasPlan(it), done: !!it.done, uploadDate: it.uploadDate || "" };
    },
    toggleStage: toggleStage,
    stageDateOf: function (id, kind) { var it = findItem(id); return it ? stageDateOf(it, kind) : ""; },
    tkSet: tkPillTap,
    tkDate: function (v) { if (v) tkSetRecordDate(v); return tkDate || todayKey(); },
    tkScope: function (v) { if (v) tkScope = v === "all" ? "all" : "todo"; renderTkCheck(); return tkScope; },
    view: function () { return view; },
    setView: setView,
    titleOf: titleOf,
    planSecOf: planSecOf,
    planHuman: planHuman,
    planRunning: planRunning,
    firstSentenceOf: firstSentenceOf,
    version: "content-inbox-v24"
  };
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
else init();

})();
