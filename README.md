# 콘텐츠 인박스 (content-inbox)

떠오른 콘텐츠 아이디어를 1초에 던지면 **유형 · 기한 · 채널**로 자동 분류되고,
카드를 열어 **5단계로 기획**한 뒤 **초반 3초 후킹을 12가지 심리로 채점**하고,
**한 달 목표·비율·업로드 달력**을 대시보드에서 보는 개인용 웹앱(PWA).

- 라이브: `https://achiever2520.github.io/content-inbox/`
- 계정: 인박스·훅팟과 같은 Supabase 프로젝트(`bdppkxapsetbbjjpqmah`) — 카카오 / 구글 / 이메일 로그인
- 저장: `localStorage(content_inbox_v1)` + **보조 안전 사본 `localStorage(content_inbox_v1_backup)`** + Supabase 테이블 `content_inbox_states` + `user_metadata.content_inbox_state` 다중 백업
- 기존 `memo_inbox` · `hookpod_states` 데이터는 읽지도 쓰지도 않음(키·테이블 완전 분리)

## 화면 · 기능

### 1. 인박스 (첫 화면)
- 상단 입력창에 아이디어·링크를 던지고 **Enter**(줄바꿈은 Shift+Enter)로 저장. 입력하는 동안 자동 분류 결과가 칩으로 미리 보이고, 칩을 눌러 직접 바꿀 수 있음.
- 자동 분류(한국어 키워드 휴리스틱)
  - 유형: `스토리형` · `정보 전달형` · `판매 전환형`
  - 기한: `1일 내` · `3일 내` · `1주일 내` · `1개월 내`
  - 채널: `스레드` · `인스타 스토리` · `인스타 콘텐츠` · `유튜브 미드폼` (붙여넣은 URL로도 판별)
  - ⭐ 중요(터질 확률) 자동 표시 + 토글
- 필터: 전체 / ⭐ 중요 / 디벨롭 중 / ✓ 완료 + 유형·기한·채널 + 검색
- **채널별 7개 게이지**: 채널 4개마다 *미완료 개수 / 7*. 0~4개 차분한 회색, 5~6개 주황, **7개 이상 빨강**.
  7개를 넘어도 저장은 계속되고(차단 없음), 7개 이상이면 **실행 독려 배너**가 뜨며 *가장 마무리가 가까운 카드*(진행 단계 높은 순 → 기한 급한 순)를 추천하고 **바로 제작하기**로 그 카드의 현재 단계를 바로 엽니다.

### 1-1. 우측 하단 글쓰기 버튼(FAB) — 어디서든 바로 쓰기
- 화면 **오른쪽 아래 56px 원형 버튼**(연필 아이콘, `env(safe-area-inset-bottom)` 반영). **인박스·대시보드 어느 탭, 어느 스크롤 위치**에서나 그 자리에 떠 있습니다.
- 누르면 **바로 쓰기 모달**이 열리고 **입력창에 즉시 커서**가 갑니다. iOS는 화면 안 2px 프록시(`#iosFocusProxy`)로 사용자 제스처 안에서 키보드 세션을 연 뒤, 모달을 애니메이션 없이 화면 안에 열고(강제 리플로우) **같은 동기 콜스택**에서 입력칸으로 포커스를 넘겨 가상 키보드가 곧바로 올라옵니다(`setTimeout` 의존 없음). `Enter` 저장 · `Shift+Enter` 줄바꿈 · `Esc`/바깥/✕ 닫기.
- 모달 안에서도 **자동 분류 미리보기**(유형·기한·채널·⭐)가 그대로 동작하고, 칩을 눌러 직접 바꿀 수 있습니다. 저장은 상단 입력창과 **같은 `addIdea()` 경로**라 데이터 형식이 갈라지지 않습니다.
- 상단 입력창은 그대로 남아 있습니다. 모달이 열려 있는 동안에는 FAB가 숨고 뒤 페이지 스크롤이 잠깁니다.
- 모바일은 위에서 떠 있는 카드형(키보드가 올라와도 입력칸·버튼이 가려지지 않음 — `visualViewport` 높이·offsetTop에 맞춰 `max-height`·위치를 조정하고 입력칸은 110~120px), 데스크톱은 화면 가운데 정렬 모달.
- 모달 헤더 **오른쪽 위 파란 원형 ✓ 저장 버튼**(`aria-label="저장"`)을 누르면 아래 `인박스에 넣기`까지 스크롤하지 않고 바로 담고 닫힙니다(아래 버튼도 그대로).

### 2. 완료(빨간 줄) · 업로드 기록
- 카드의 **완료** 버튼 = 1클릭 토글. 완료해도 **목록에서 사라지지 않고 그 자리에 남으며** 제목에 **빨간 취소선**(`line-through`, `#EF4444`, 2px)이 그어집니다. 한 번 더 누르면 되돌아갑니다.
- **업로드 기록** 모달(카드의 `업로드 기록`, 또는 완료 토스트의 `업로드 정보`): 업로드 날짜 · 콘텐츠 유형 · 채널 · 게시물 링크 · 썸네일(360px JPEG 압축 DataURL). 인스타 링크가 연동된 게시물과 일치하면 썸네일·날짜가 자동으로 붙습니다.
- 상세 모달 헤더의 **✓ 완료** 버튼은 `저장 후 닫기`와 구분되는 색(민트)으로 분리되어 있습니다.
- 상세 모달과 업로드 기록 모달에도 헤더 오른쪽 위 **파란 원형 ✓ 저장 버튼**(`#dtSaveTop`·`#upSaveTop`, `aria-label="저장"`)이 있습니다. 상세 모달은 입력 중인 자동 저장 타이머(320ms)를 기다리지 않고 바로 저장한 뒤 닫습니다(`saveDetailNow()` — 대기 중 타이머를 비우고 `maybeSync()` 후 `closeDetail()`). 상세 모달은 모바일에서 `visualViewport`만큼만 차지해 헤더·상단 ✓·하단 `다음 →` 버튼이 모두 키보드 위에 보입니다.

### 3. 카드 → 5단계 기획
1. **브레인스토밍** — 처음 던진 원문(수정 가능, 내용만큼 세로로 늘어남) + 링크 + **캡션 추가 메모** + **CTA 방향성 추가 메모**
2. **타겟 문제 인식** — 이 기획본을 볼 **타겟이 지금 어떤 문제·상황에 놓여 있는지** 적는 칸 (예: *야망은 큰데 막상 몸이 안 따라줘서 게으른 상황에 머물러 있는 사람들*)
3. **해결책** — 타겟이 콘텐츠(본문·캡션·무료자료)에서 가져가는 핵심 해결책. **1개만 적어도 되고**, 전달 방식 칩(`본문에서 바로` / `캡션으로` / `무료자료로`) 선택. 같은 단계에 **초안 그대로 갈지 · 수정할 부분** 칸이 있어 2·3단계 기준으로 1단계 초안을 다시 봅니다.
4. **초반 3초 · 벤치마크** — 주제·영감 키워드(1~3단계 글에서 주제 클러스터 추론) → 유튜브 조회수순/Shorts 벤치마크 → 담아둔 벤치마크(3초 구조 메모) → **초반 3초 문장 + 후킹 강도 + 5가지 체크 + 훅 심리 12 + 추천 후킹 문구 4안(원클릭 적용)**
5. **최종 기획본** — 1~4단계 핵심 요약(접기/펼치기)을 보면서 훅 → 본문 → CTA 작성
- 스텝 바는 `1/5~5/5`이고, 활성 탭이 **가로 스크롤 가운데로 자동 이동**합니다(모바일에서 밖으로 밀리지 않음).

### 4. 키워드 · 벤치마크 (4단계 안)
- 브레인스토밍·문제·해결책·수정방향·기획본을 함께 읽고 **주제 클러스터를 추론**해 `목표 달성` `끌어당김의 법칙` `인스타 릴스 알고리즘` `SNS 수익화` 같은 **검색용 키워드 5~7개**를 뽑습니다. 감탄사·형식어(`하씨` `제발` `버려` `생각` `릴스` …)는 제외.
- 직접 추가한 키워드는 유지되고, `다시 추출`은 수동 키워드 + 새 주제 키워드로 갱신합니다.
- 선택한 키워드로 **조회수순**(`sp=CAMSAhAB`) / **Shorts 조회수순**(`sp=EgIQCQ%3D%3D`) 유튜브 검색, (선택) YouTube Data API v3 키로 페이지 안 TOP 10 → 벤치마크 담기(URL + 조회수 + 3초 구조 메모).
  - API 키는 `localStorage(content_inbox_ytkey_v1)`에 **이 기기에만** 저장.

### 5. 후킹 심리 12 (사용자 정리 기준표)
군중심리 · 의외성 · 반응 · 권위부여 · 호기심 공백 · 손실 회피 · 타겟 호명·공감 · 비밀·희소성 · 결과 선공개 · 비교 · 부정단어 · 과정 보여주기.
- 문장을 쓰면 **어떤 심리가 적중했는지(✓) / 빠졌는지**를 12칸으로 보여주고, 빠진 심리를 예시와 함께 짚어 줍니다.
- **빠진 심리 우선으로 추천 후킹 문구 4안**을 만들고, `이 문장 쓰기` 한 번으로 초반 3초 칸에 넣습니다(원문·타겟 문제·키워드·숫자 활용).

### 6. 대시보드 (한 달 기준)
`인박스 | 대시보드` 탭 전환. 기본값 이번 달, `<` `>`로 월 이동.
- **한 달 목표 vs 실제 업로드**: 목표 개수(월별 저장, 기본 20) 대비 완료(업로드) 개수 + 달성률 진행 바
- **기획본 비율**·**실제 업로드 비율**: `스토리형 / 정보 전달형 / 판매 전환형` 개수·비율(스택 바 + 가로 막대)
- **업로드 달력**: 그 날 업로드한 콘텐츠의 **썸네일**(없으면 유형 색 배지)이 날짜 칸에 표시. 날짜를 누르면 그날 기록 시트(카드 열기 · 게시물 열기 · 유형 변경)
- **인스타그램 계정 연결**
  - 핸들 저장, **Graph API 액세스 토큰**(이 기기에만 저장, 동기화 안 함)을 넣으면 `graph.instagram.com/me/media`에서 게시물·썸네일을 불러와 달력에 반영(캡션 키워드로 유형 자동 분류, 달력에서 수동 변경 가능)
  - 토큰이 없어도 **업로드 기록의 썸네일·링크**, **JSON 붙여넣기**, 아이폰 단축어로 동일하게 채울 수 있습니다. 토큰이 왜 필요한지·발급 절차는 패널 안 접이식 안내에 있습니다.

### 7. 원클릭 수집 (`?quick_add=`)
```
https://achiever2520.github.io/content-inbox/?quick_add=1&url=<공유 URL>&memo=<공유 텍스트>
```
- 로그인 상태: 카드로 바로 저장 → 토스트 → 주소창 쿼리 자동 제거(새로고침해도 중복 없음)
- 로그인 전: 기기에 먼저 저장(pending) → 로그인하면 계정에 합쳐짐
- 아이폰 단축어 5단계는 앱 → ⚙ 설정

## 파일

| 파일 | 역할 |
| --- | --- |
| `index.html` | 마크업(헤더·탭·입력창·게이지·카드·상세 5단계·대시보드·달력·업로드 기록·설정·로그인) |
| `styles.css` | 올 화이트 → **쿨 그레이 캔버스(#F2F4F6) + 흰 카드** 계층, 유형/상태 컬러 코딩, 1440/390 반응형 |
| `app.js` | 분류·주제 키워드·3초 점검·훅 심리 12·완료/업로드·대시보드·달력·인스타·동기화 |
| `sw.js` | 서비스 워커(앱 껍데기 캐시, 네트워크 우선 화면) |
| `manifest.json` | PWA 설치(홈 화면 추가) |
| `supabase_content_inbox.sql` | (선택) 대용량 안전 저장용 테이블 + RLS |
| `verify.py` | Playwright 검증 124개 + 스크린샷 |
| `verify_fab_backup.py` | FAB·바로 쓰기 모달·로컬 데이터 보존 검증 56개 (배치 390/1280, 리로드·SW 교체·보조 사본 복구·mergeSnapshots·mock 로그인 병합·JSON 백업) |
| `verify_top_save.py` | 헤더 우측 상단 ✓ 저장·모바일 상단 카드·iOS visualViewport 검증 39개 (390×844·390×480·visualViewport 480·offsetTop 24 mock·1280×800, content_inbox_v1 보존) |
| `verify_ios_keyboard.py` | FAB 클릭 **동기 콜스택**에서 iOS 키보드가 즉시 뜨는지 검증 29개 — 프록시(`#iosFocusProxy`) 스타일·탭 미가로챔, 클릭 핸들러 마지막 시점에 `activeElement === quickInput`·모달 카드가 뷰포트 안·`.instant`(pop 애니메이션 끔), 대기 0ms 재확인, iOS visualViewport(480·offsetTop 30) 가시영역, 대시보드 탭·데스크톱 중앙 모달, 저장·닫기 뒤 포커스 정리·프록시 글자 누수 0, 데이터 보존, 콘솔 에러 0 |
| `verify_live_v4.py` | 배포 라이브 URL에서 v4 항목 검증 12개 — HTTP 200·sw v5, 390×844 상단 ✓ 저장, 390×480 키보드 가시영역, visualViewport 480 mock, 스크린샷 `downloads/content-inbox-fab/live_*.png` |
| `verify_caption_cta.py` | v8 검증 43개 — 캡션·CTA 두 칸, 옛 `stage.brain` 마이그레이션·원본 보존, 원문 칸 자동 확장, 🎙️ 예상 나레이션(455자=1분 10초) |
| `verify_caption_cta.py` (`CI_BASE` 모드) | 같은 검증을 **배포 라이브 URL**에서 실행 — `CI_BASE=https://achiever2520.github.io/content-inbox/ CI_SHOTS=… python3 projects/content-inbox/verify_caption_cta.py` |
| `make_icons.py` | 아이콘 생성(PIL) |

## 로컬 데이터 보존 설계 (2026-12-16 v3)

카카오 로그인을 아직 붙이지 못한 상태에서 **비로그인으로 적어 둔 아이디어**를 지키기 위한 장치입니다.

| 층 | 내용 |
| --- | --- |
| ① 주 저장 키 | `content_inbox_v1` — **키 이름·스키마를 바꾸지 않았습니다**(v1 스냅샷도 그대로 읽힘). 새 버전 코드가 내려와도 이 키를 새로 만들거나 비우는 코드는 없습니다. |
| ② 보조 안전 사본 | `content_inbox_v1_backup` — `saveLocal()`이 주 키를 쓴 **직후** 같은 JSON을 한 번 더 남깁니다(3MB 미만일 때, 사본 실패해도 주 저장엔 영향 없음). |
| ③ 사본에서 되살리기 | 앱을 열 때 주 키가 **비었거나 깨졌을 때만** 사본을 읽어 복구합니다. 사용자가 스스로 지운 상태(빈 배열)는 사본으로 덮어쓰지 않습니다. |
| ④ 로그인 시 병합 | 로그인하는 순간 `pullRemote()` → `mergeSnapshots(로컬, 원격)`으로 **항목 단위 병합**(`upd` 최신 우선, 삭제 톰스톤 90일) 후 결과를 계정으로 업로드. 로그인 전 아이디어에 `pending`이 붙어 있고, 병합 뒤 토스트로 "공유해 둔 N개도 계정에 올렸습니다"를 알립니다. |
| ⑤ 1탭 JSON 백업 | 로그인 전 + 아이디어가 있을 때 인박스 위에 **백업 안내 바**(`이 기기에만 있는 아이디어 N개 · JSON 백업`)가 뜨고, 버튼 한 번으로 파일이 내려받아집니다. 설정 맨 위에도 **JSON 파일로 백업 / JSON 불러오기**가 있습니다(`exportJson()`·`importJson()` → 불러오기는 덮어쓰기가 아니라 병합). |
| ⑥ 서비스워커 | `sw.js`는 `localStorage`를 건드리지 않습니다. 캐시 이름만 `content-inbox-v8`로 올려 새 코드가 확실히 반영됩니다. |

## 검증 결과 (2026-12-17 — v8: 캡션·CTA 메모 두 칸 · 원문 칸 세로 확장 · 예상 나레이션 시간)

사은 님 요청 3건을 한 번에 반영했습니다.
1. 1단계 `브레인스토밍 추가 메모` → **`캡션 추가 메모` · `CTA 방향성 추가 메모` 두 칸**
2. `처음 던진 원문` 칸이 너무 작아 스크롤을 내려야 함 → **세로로 넉넉하게(내용만큼 자동 확장)**
3. 글자수 옆에 **🎙️ 예상 나레이션 시간**

- **캡션·CTA 칸**: 캡션 칸 안내는 *"캡션에 넣을 말 초안을 미리 적어주세요! 릴스가 너무 길어진다면, 정말 필요한 내용만 릴스에 남기고 나머지 내용은 캡션에 추가적으로 설명해 주시면 좋아요."*, CTA 칸은 *"무료 자료를 주거나, 특정 수익화와 연결지을 거라면 어떤 계획이신지 적어주세요!"*. 저장 키는 `stage.caption` · `stage.cta`(새 칸), 5단계 요약·기획본 복사·검색·키워드 추출에도 함께 반영됩니다.
- **데이터 보존(기존 `stage.brain`)**: 앱을 열 때 `stage.brain`에 값이 있고 `caption`이 비어 있으면 **한 번만** 캡션 칸으로 옮겨 담고(`stage.capFromBrain`), **원래 `stage.brain` 값은 저장 데이터에 그대로 남깁니다**(검색·복사·백업에 계속 포함). 캡션을 지우고 새로고침해도 옛 값이 되살아나지 않습니다. 옛 값이 옮겨진 동안에는 칸 아래에 *"이전 단계의 '브레인스토밍 추가 메모'에 적어 둔 내용을 그대로 옮겨 담았어요"* 안내가 뜹니다.
- **원문 칸**: `textarea#fOrig` 최소 높이 236px(모바일) / 212px(데스크톱), 입력하는 만큼 `scrollHeight`에 맞춰 자동 확장, 최대 64vh(모바일)·70vh에서 멈추고 그때만 칸 안 스크롤. 가로 폭·레이아웃은 그대로.
- **예상 나레이션**: 사은 님 실측 **455자(공백 미포함) = 70초 → 초당 6.5자**. `공백 미포함 글자수 ÷ 6.5`를 반올림해 `80자 · 🎙️ 약 12초` / `455자 · 🎙️ 약 1분 10초` / `0자 · 🎙️ 0초`로 표시합니다. 표시 위치는 1~5단계 모든 글자수 카운터(원문·캡션·CTA·문제·해결책·수정방향·초반 3초·최종 기획본)와 상단 입력창(`#composerNarr`), 바로 쓰기 모달(`#quickNarr`)입니다.
- `sw.js` 캐시 `content-inbox-v8`, `CI.version = content-inbox-v8`.

**검증**
- 신규 `verify_caption_cta.py` **43/43 PASS**(390×844 모바일 · 1280×900 데스크톱, 로컬 서버) — 두 칸 라벨·플레이스홀더, 옛 메모 마이그레이션·원본 보존·되살아나지 않음, 입력→자동 저장→새로고침 유지, 글자수+🎙️ 카운터, 455자=약 1분 10초 / 78자=약 12초 / 0자, 초반 3초·입력창 카운터, 원문 칸 최소 높이·자동 확장·내부 스크롤 0, 콘솔 에러 0.
- 회귀: `verify.py` **124/124**.
- 스크린샷: `downloads/content-inbox-caption-cta/` — `mobile-390-step1.png` · `mobile-390-orig-long.png` · `mobile-390-brief.png` · `mobile-390-narration-1m10s.png` · `mobile-390-step5-narration.png` · `mobile-390-composer-narration.png` · `desktop-1280-step1.png`

## 검증 결과 (2026-12-17 — v7: 맨 위 제목은 첫 문장 20자 · 유형·기한·채널 원탭 칩)

사은 님 요청: **"본문 수정하면 위에 제목 굵은 글씨까지 다 추가되는데 맨 위에는 첫 문장만 나오게(20자 이내)"** + **"정보 전달형·1주일 내·인스타 스토리를 각각 눌러 고르기 불편하니 상단에 쫙 펼쳐서 바로 누를 수 있게"**.

- **제목 규칙**: `titleOf()`가 본문에서 **첫 줄(첫 문장)** 만 뽑아 **20자 + `…`** 로 줄입니다. 문장부호(`. ! ? 。 ！ ？ …`) 뒤 공백/줄 끝에서 끊고, 목록 기호(`- · • * > #`, `1. 2)`)는 빼고, 끝 문장부호는 제목에서 지웁니다. 카드(`.card-text`)·상세 헤더(`#dtTitle`) 둘 다 같은 규칙을 쓰고, 상세 제목은 한 줄 말줄임(`text-overflow:ellipsis`)이라 본문을 고쳐도 헤더가 길어지지 않습니다.
- **본문 보존**: `text`(본문)는 **읽기만** 합니다 — 제목은 화면에 그릴 때만 계산하고 저장하지 않습니다. `content_inbox_v1` 스키마·`addIdea`·`mergeSnapshots`·Supabase `content_inbox_states` 연동은 손대지 않았습니다(기존 11건 본문 100% 유지).
- **카드 가독성**: 제목 아래에 `.card-sub`로 본문 나머지를 회색 2줄 미리보기로 붙여, 카드가 20자만 남아 비지 않게 했습니다(`bodyRestOf()`).
- **원탭 칩**: 쓰기 상단 입력창(`pvType/pvDue/pvChannel`)·바로 쓰기 모달(`quick*`)·상세 모달(`dt*`)의 세 드롭다운을 **유형 3 · 기한 4 · 채널 4개가 한 줄씩 펼쳐진 칩**(`.picker`)으로 바꿨습니다. 한 번 누르면 바로 선택되고, 고른 칩은 유형/기한 색으로 채워집니다. `<select>`는 **값 보관용으로만 남기고 숨김**이라 자동 분류·저장·동기화 코드는 그대로 동작합니다(자동 분류가 고른 값도 칩 표시가 따라갑니다).
- `sw.js` 캐시 `content-inbox-v7`.

**검증**
- 신규 `verify_title_pickers.py` **40/40** — `titleOf()` 경계값(20자 초과 말줄임, 짧은 문장 그대로, 문장부호 절단, 목록 기호 제거, 빈 줄 건너뛰기), 카드 11개 제목 전부 21자 이하, 상세 제목 = 첫 문장 20자·본문 textarea 원문 그대로, 본문 수정 시 제목만 따라옴, 칩 3·4·4개 펼침, 칩 한 번에 `select` 값 변경·저장까지 반영, 390×844 / 390×480(키보드 가시영역) / 1280×900에서 잘림·가로 넘침 0, 콘솔 에러 0.
- 회귀: `verify.py` **124/124**, `verify_fab_backup.py` **56/56**, `verify_top_save.py` **39/39**, `verify_ios_keyboard.py` **29/29**(분류 칩 id로 기대값 갱신).
- 스크린샷: `downloads/content-inbox-title20/` — `v7_main_top_390.png` · `v7_cards_390.png` · `v7_quick2_390.png` · `v7_detail2_390.png` · `v7_quick_390x480.png` · `v7_detail_390x480.png` · `v7_main_1280b.png` · `v7_quick_1280b.png` · `v7_detail_1280b.png`

## 검증 결과 (2026-12-16 — v6: FAB를 누르면 iOS 키보드가 즉시 올라오게)

- **원인**: `.modal`은 닫혀 있을 때 `display:none`이라, `openQuick()`이 `classList.add("open")` 직후 `ta.focus()`를 해도 iOS WebKit은 레이아웃 전 포커스를 거부했고 `setTimeout(..., 120)`의 재포커스는 사용자 제스처 밖이라 키보드가 뜨지 않았다.
- **수정**: `<body>` 맨 앞 화면 안 고정 2px 투명 프록시 `#iosFocusProxy`(`opacity:.001; font-size:16px; pointer-events:none; tabindex="-1"`)를 두고 `openQuick()`이 클릭 핸들러의 **같은 동기 콜스택**에서 ① 프록시 포커스 → ② `open` + `.instant`(`.modal.instant .sheet{animation:none}`) → ③ `void ta.offsetHeight` 강제 리플로우 → ④ `#quickInput` 포커스 이전 순서로 동작한다.
- **안전망**: 프록시에 글자가 들어오면(포커스 이전이 늦은 경우) `#quickInput`으로 옮기고 `input` 이벤트를 쏜 뒤 다시 포커스 — 키 입력 유실 없음. `closeQuick()`은 `dropSheetFocus()`로 포커스를 정리한다.
- **데이터 보존**: `content_inbox_v1`·`content_inbox_v1_backup` 키·스키마·`addIdea`·`mergeSnapshots`·동기화 로직은 손대지 않았다.
- `sw.js` 캐시 `content-inbox-v6`.

**검증**
- 신규 `verify_ios_keyboard.py` **29/29** — 클릭 핸들러의 **동기 콜스택 마지막**(앱 핸들러 뒤 등록 리스너, setTimeout·rAF 이전)에 이미 `document.activeElement.id === 'quickInput'`·모달 카드가 `rect.top>=0 && rect.bottom<=innerHeight`·`visibility:visible`·`animation-name:none`임을 확인. 대기 0ms, iOS visualViewport(480·offsetTop 30)에서 헤더·입력칸·분류·넣기·상단 ✓·닫기가 30~510px 안, 대시보드 탭·데스크톱 1280×800, 저장·닫기 뒤 포커스 잔류 0·프록시 누수 0, 새로고침 뒤 아이디어 4개 보존, 콘솔 에러 0.
- 회귀: `verify.py` **124/124**, `verify_fab_backup.py` **56/56**(sw v6 기대값으로 수정), `verify_top_save.py` **39/39**.

## 검증 결과 (2026-12-16 — v4: 헤더 우측 상단 ✓ 저장 · 모바일 상단 카드 · iOS visualViewport)

사은 님 요청: **"쓰기/수정 모달 우측 상단에 고정된 체크(✓) 저장 버튼"** + **"iOS 키보드가 올라와도 입력창·저장 버튼이 가려지지 않게"**.

- **헤더 우측 상단 ✓ 저장**: `바로 쓰기`(`#quickSaveTop`)·`상세`(`#dtSaveTop`)·`업로드 기록`(`#upSaveTop`) 모달 헤더 오른쪽 위에 40px(모바일)·36px(데스크톱) 파란 원형 ✓ 버튼(`aria-label="저장"`). 바로 쓰기는 기존 `submitQuick()`, 업로드는 기존 `#upSave` 핸들러를 그대로 호출하고, 상세는 새 `saveDetailNow()`(대기 중 자동 저장 타이머를 비우고 `maybeSync()` → `closeDetail()` → 토스트)로 즉시 저장·닫힘. 기존 하단 `인박스에 넣기`·`다음 →`·`저장 후 닫기` 버튼은 유지.
- **모바일 상단 카드 + visualViewport**: `window.visualViewport`의 `height`·`offsetTop`을 CSS 변수 `--vv-h`·`--vv-top`으로 모달(#quickModal·#detailModal·#uploadModal)에 전달, `resize/scroll/orientationchange`마다 갱신. 700px 미만에서 바로 쓰기·업로드 기록 모달은 `top: var(--vv-top)`·`max-height: calc(var(--vv-h) - safe-top - 22px)`의 상단 카드, 상세 모달은 `height: var(--vv-h)`로 키보드 위 가시영역만 차지. 바로 쓰기 입력칸은 모바일에서 110~120px로 고정(autoGrow 상한 120px).
- **데이터 보존**: `content_inbox_v1` 키·스키마·`mergeSnapshots`·보조 사본 로직은 바꾸지 않았다(화면·배치·저장 트리거만 변경).
- `sw.js` 캐시 `content-inbox-v5`. 배포 커밋 `089f417` — `main`·`gh-pages` 동일.

**검증 (전부 통과)**
- 신규 `verify_top_save.py` **39/39** — 390×844 상단 ✓(바로 쓰기·상세) 저장·닫힘·즉시 저장·토스트·새로고침 유지, 390×480 가시영역에서 바로 쓰기(헤더·입력칸·분류 칩·인박스 넣기·상단 ✓ 모두 보이고 가림 0, 입력칸 110~120px)와 상세(헤더·상단 ✓·하단 다음 버튼 모두 보임), visualViewport mock(높이 480 → 시트 0~480 안, offsetTop 24 → 24~504 안으로 따라 이동, 상세·업로드 모달도 0~480 안)에서 상단 ✓ 저장·닫힘, 1280×800 데스크톱, 콘솔 에러 0.
- 회귀: `verify.py` **124/124**, `verify_fab_backup.py` **56/56**(SW 캐시 v5 확인으로 수정).
- 라이브: `verify_live_v4.py` **12/12**, `CI_BASE=... verify.py` **64/64 (live)** — HTTP 200·sw v5, 390×844·390×480·visualViewport 480에서 모두 통과.
- 스크린샷: `downloads/content-inbox-fab/` — `top_save_quick_mobile.png` · `top_save_detail_mobile.png` · `top_save_quick_keyboard_390x480.png` · `top_save_detail_keyboard_390x480.png` · `top_save_vv_quick_mock.png` · `top_save_vv_detail_mock.png` · `live_top_save_quick_390x844.png` · `live_top_save_detail_390x844.png` · `live_quick_keyboard_390x480.png` · `live_detail_keyboard_390x480.png` · `live_vv_quick_mock.png`

## 동기화 설계 (데이터 유실 방지)

- `pushRemote()`: 테이블 upsert와 `updateUser(metadata)`를 **독립 실행** — 하나가 실패해도 다른 쪽은 저장
- `pullRemote()`: 테이블 + `getUser()`(서버 최신 metadata) → `mergeSnapshots()`로 3중 병합
- 항목마다 `upd` 타임스탬프, 삭제는 **톰스톤**(90일) → 다른 기기에서 지운 것이 되살아나지 않음
- 완료/업로드 기록, 월별 목표(`goals`), 인스타 게시물(`ig.posts`)도 같은 스냅샷에 들어가 기기 간에 병합됩니다(수동 분류한 유형이 우선).
- 계정 백업(metadata)이 18만 자를 넘으면 **요약본(lite)**으로 저장(원문이 있는 쪽이 항상 이김). 썸네일 DataURL은 lite에서 빠지므로, 썸네일을 많이 쓰면 `supabase_content_inbox.sql`로 테이블 저장을 켜세요.
- 로그인 버튼: 카카오·구글로 이동했다가 **외부 앱에서 돌아오면** `pageshow`/`visibilitychange`/`focus`에서 버튼이 자동 복구되고 `getSession()`을 다시 확인합니다(버튼이 "이동 중…"에 갇히지 않음).

## 배포

```bash
cd projects/content-inbox
bash deploy.sh     # main + gh-pages 푸시, Pages 확인
```
GitHub Pages: Settings → Pages → Source `Deploy from a branch` → `gh-pages` / `(root)`.

> 배포 전 `sw.js`의 `CACHE` 이름을 올리세요(현재 `content-inbox-v8`). 자산은 캐시 먼저 + 뒤에서 갱신이라 다음 실행 때 새 코드가 뜨지만, 이름을 올리면 즉시 확실히 교체됩니다.

## 검증

```bash
LD_LIBRARY_PATH=/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/libs/usr/lib/x86_64-linux-gnu:/workspace/libs/root/usr/lib/x86_64-linux-gnu \
python3 projects/content-inbox/verify.py                 # 로컬 124개
CI_BASE=https://achiever2520.github.io/content-inbox/ python3 .../verify.py   # 배포본
```
→ 로컬 `124/124 PASS`, 스크린샷 `downloads/content-inbox-v2/`.
FAB·데이터 보존은 `verify_fab_backup.py`로 따로 확인합니다 → `56/56 PASS`, 스크린샷 `downloads/content-inbox-fab/`.
`CI_BASE` 실행은 배포본에서 로그인 없는 기능(분류·키워드·심리·5단계·완료/빨간줄·업로드 기록)만 확인합니다.

## 남은 사용자 설정(1회)

1. **Supabase → Authentication → URL Configuration → Redirect URLs**에 `https://achiever2520.github.io/content-inbox/` 추가
2. **구글 로그인**: Supabase Authentication → Providers → Google에 Client ID/Secret 입력 후 켜기 (현재 `provider is not enabled`)
3. (선택) `supabase_content_inbox.sql` 실행 → 앱 설정에서 '지금 동기화'
4. (선택) YouTube Data API v3 키 → 앱 설정
5. (선택) 아이폰 단축어 '인박스' → 인스타 공유 시트에 추가
6. (선택) 인스타 자동 연동 → 대시보드의 **인스타그램 계정 연결**에 Graph API 토큰 입력
