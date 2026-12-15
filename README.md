# 콘텐츠 인박스 (content-inbox)

떠오른 콘텐츠 아이디어를 1초에 던지면 **유형 · 기한 · 채널**로 자동 분류되고,
카드를 열어 **5단계로 디벨롭**한 뒤 **키워드로 유튜브 조회수 상위 영상의 3초 구조**를 가져오는 개인용 웹앱(PWA).

- 라이브: `https://achiever2520.github.io/content-inbox/`
- 계정: 인박스·훅팟과 같은 Supabase 프로젝트(`bdppkxapsetbbjjpqmah`) — 카카오 / 구글 / 이메일 로그인
- 저장: `localStorage(content_inbox_v1)` + Supabase 테이블 `content_inbox_states` + `user_metadata.content_inbox_state` 이중 백업
- 기존 `memo_inbox` · `hookpod_states` 데이터는 읽지도 쓰지도 않음(키·테이블 완전 분리)

## 화면 · 기능

### 1. 인박스 (첫 화면)
- 상단 입력창에 아이디어·링크를 던지고 **Enter**(줄바꿈은 Shift+Enter)로 저장. 입력하는 동안 자동 분류 결과가 칩으로 미리 보이고, 칩을 눌러 직접 바꿀 수 있음.
- 자동 분류(한국어 키워드 휴리스틱)
  - 유형: `스토리형` · `정보 전달형` · `판매 전환형`
  - 기한: `1일 내` · `3일 내` · `1주일 내` · `1개월 내`
  - 채널: `스레드` · `인스타 스토리` · `인스타 콘텐츠` · `유튜브 미드폼` (붙여넣은 URL로도 판별)
  - ⭐ 중요(터질 확률) 자동 표시 + 토글
- 필터: 전체 / ⭐ 중요 / 디벨롭 중 + 유형·기한·채널 + 검색
- 카드에 디벨롭 진행도(0~5/5), 키워드 미리보기, 링크 도메인, 최근 수정 시각 표시

### 2. 카드 → 5단 디벨롭
1. **브레인스토밍** — 처음 던진 원문(수정 가능) + 추가 메모 + 링크
2. **타겟 문제 인식** — 누가·어떤 상황·왜 멈추는가 (가이드 포함)
3. **해결책** — 오늘 바로 할 수 있는 3단계
4. **최종 기획본** — 훅 → 본문 → CTA
5. **초반 3초 점검** — 훅 문장 글자수·후킹 강도 0~100점·6개 체크리스트·실패 항목별 팁·터진 영상의 3초 구조 5패턴

입력할 때마다 자동 저장되고(디바운스 320ms) 로그인 상태면 계정으로 동기화됩니다.

### 3. 키워드 · 유튜브 벤치마크
- 기획본·메모·문제·해결책에서 **키워드 5~10개 자동 추출**(도메인 사전 + 토큰 빈도 + 복합어), 직접 추가/삭제, "다시 추출"
- 선택한 키워드(여러 개 = 조합)로 **조회수순**(`sp=CAMSAhAB`) / **Shorts 조회수순**(`sp=EgIQCQ%3D%3D`) 유튜브 검색을 새 탭으로 열기
- (선택) YouTube Data API v3 키를 넣으면 페이지 안에서 **조회수 TOP 10**을 불러오고, 각 영상을 **벤치마크로 담기**(URL + 조회수 + 초반 3초 구조 메모)
  - 키는 `localStorage(content_inbox_ytkey_v1)`에 **이 기기에만** 저장되며 동기화·공개되지 않음

### 4. 원클릭 수집 (`?quick_add=`)
```
https://achiever2520.github.io/content-inbox/?quick_add=1&url=<공유 URL>&memo=<공유 텍스트>
```
- 로그인 상태: 확인 후 카드로 바로 저장 → 토스트 → 주소창의 쿼리 자동 제거(새로고침해도 중복 없음)
- 로그인 전: 기기에 먼저 저장(pending) → 로그인 창 안내 → 로그인하면 자동으로 계정에 합쳐짐
- 아이폰 단축어 설정(5단계)과 인스타 DM 웹훅 구조 안내는 앱 → ⚙ 설정 → 「인스타·유튜브 링크 원클릭 담기」

## 파일

| 파일 | 역할 |
| --- | --- |
| `index.html` | 마크업(헤더·입력창·필터·카드·상세 모달·설정·로그인) |
| `styles.css` | 올 화이트 + 1px 헤어라인 + 고대비 타이포, 1440/390 반응형 |
| `app.js` | 분류·키워드·3초 점검·상태/저장·Supabase 동기화·모든 이벤트 |
| `sw.js` | 서비스 워커(앱 껍데기 캐시, 네트워크 우선 화면) |
| `manifest.json` | PWA 설치(홈 화면 추가) |
| `supabase_content_inbox.sql` | (선택) 대용량 안전 저장용 테이블 + RLS |
| `verify.py` | Playwright 검증 67개 + 스크린샷 |
| `make_icons.py` | 아이콘 생성(PIL) |

## 동기화 설계 (데이터 유실 방지)

메모 인박스 v11과 같은 패턴입니다.

- `pushRemote()`: 테이블 upsert와 `updateUser(metadata)`를 **독립 실행** — 하나가 실패해도 다른 쪽은 저장
- `pullRemote()`: 테이블 + `getUser()`(서버 최신 metadata, 캐시된 세션값 아님) → `mergeSnapshots()`로 3중 병합
- 항목마다 `upd` 타임스탬프, 삭제는 **톰스톤**(`deleted[id] = 시각`, 90일 보존)으로 양방향 전파 → 다른 기기에서 지운 것이 되살아나지 않음
- 동기화 트리거: 입력 후 900ms, ☁️ 버튼, 탭 복귀(15초), 창 포커스(30초), 온라인 복귀, 로그인 직후
- 계정 백업(metadata)이 18만 자를 넘으면 **요약본(lite)**으로 저장하고, 병합 시 원문이 있는 쪽이 항상 이깁니다(원문 덮어쓰기 방지). 아이디어가 아주 많아지면 `supabase_content_inbox.sql`을 실행해 테이블 저장을 켜세요. 테이블이 없으면 45초마다 재시도합니다.

## 배포

```bash
cd projects/content-inbox
git init -b main && git add -A && git commit -m "feat: 콘텐츠 인박스 v1"
git remote add origin https://github.com/achiever2520/content-inbox.git
git push -u origin main
git subtree push --prefix=. origin gh-pages   # 또는 별도 worktree로 gh-pages 브랜치 push
```
GitHub Pages: Settings → Pages → Source `Deploy from a branch` → `gh-pages` / `/ (root)`.
`deploy.sh`가 위 과정을 한 번에 처리합니다(비밀번호·토큰은 git credential 사용).

> 배포 전 `sw.js`의 `CACHE` 이름을 한 단계 올리세요(`content-inbox-v2` → `v3`). 자산은 캐시 먼저 + 뒤에서 갱신(stale-while-revalidate)이라 다음 실행 때 새 코드가 뜨지만, 캐시 이름을 올리면 즉시 확실히 교체됩니다.

## 검증

```bash
LD_LIBRARY_PATH=/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/libs/usr/lib/x86_64-linux-gnu:/workspace/libs/root/usr/lib/x86_64-linux-gnu \
python3 projects/content-inbox/verify.py
```
→ `67/67 PASS`, 스크린샷은 `downloads/content-inbox-preview/`.
`CI_BASE=https://achiever2520.github.io/content-inbox/` 로 실행하면 배포본에서 로컬 기능 테스트만 수행합니다.

## 남은 사용자 설정(1회)

1. **Supabase → Authentication → URL Configuration → Redirect URLs**에 `https://achiever2520.github.io/content-inbox/` 추가 (Site URL도 같은 값이면 더 좋음)
2. **Google 로그인**: 현재 Supabase에서 `provider is not enabled` (400). Authentication → Providers → Google에서 Client ID/Secret을 넣고 켜야 동작. Google Cloud의 승인된 리디렉션 URI는 `https://bdppkxapsetbbjjpqmah.supabase.co/auth/v1/callback`
3. (선택) `supabase_content_inbox.sql` 실행 → 앱 설정에서 '지금 동기화'
4. (선택) YouTube Data API v3 키 → 앱 설정
5. (선택) 아이폰 단축어 '인박스' 만들기 → 인스타 공유 시트에 추가
