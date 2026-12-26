# 반씩 살기 (v16.1) — 기숙사·자취 첫 입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서

GenRank.com 개발·영상 공모전 2027 · 개발 트랙 참가 번호 **0249** · 제작 안효준
**v16.1.1 디자인 업그레이드 + 붉은 배지 글자색 수정본** — GenRank 개발 트랙 1·2·3등 작품의 디자인 법칙(첫 화면 인터랙티브 그림, 수평선 차림표 레이아웃, 강렬한 서체 대비)을 반영했습니다. v16.1.1에서 충돌 카드 우측 붉은 배지(`.area-rank.tag-hot`) 글자색이 뒤에 선언된 `.area-rank { color: var(--muted) }` 규칙(같은 선택자 특이도, 뒤에 와서 덮음 → 대비 1.11:1)에 묻히던 버그를 고쳐 글자색 `#FFFFFF`(대비 6.02:1)로 만들었고, `v16-ban-ssik`을 `main`에 머지해 GitHub Pages로 배포했습니다. GenRank 재제출은 새 YouTube 시연 영상 링크를 받은 뒤 진행합니다.

## 1. 서비스 요약표

| 항목 | 내용 |
|---|---|
| 서비스명 | **반씩 살기** |
| 부제 | 기숙사·자취 첫 입주 전날 밤, 둘이 3분 만에 쓰는 방 규칙 합의서 |
| 한 줄 설명 | 서로 다른 생활 패턴 8가지를 고르면 부딪히는 3곳과 타협 규칙, 서명란 있는 방 규칙 합의서를 3분 만에 만들어 주는 웹앱 |
| 타깃 | 새 학기 기숙사 입사생, 첫 자취 룸메이트 2명 |
| 여는 순간 | 입주 전날 밤, 서로 생활 패턴이 부딪힐까 걱정될 때 |
| 8개 생활 갈등 질문 | 수면 시간·조명 / 청소 주기·정리 기준 / 소음·통화·알람·집중 / 야식·배달·요리 / 냉난방 온도 / 손님 초대·귀가 시간 / 공용 물건 예산 감각 / 빨래·쓰레기 당번 |
| 2인 연동 | 서버 없음. 내 답을 `#me=v1.<base64url>` 링크에 담아 복사 → 룸메가 링크를 열고 자기 답만 고르면 결과 (`#me=..&b=..`) |
| 첫 화면 체험 | 2단 인터랙티브 히어로 — 오른쪽 **직접 그린 방 평면도 SVG**(8개 구역)에서 **샘플 룸메 3종 버튼: 야행성 룸메(44점) · 깔끔주의 룸메(29점) · 배달파 룸메(41점)** 중 하나를 누르면 부딪히는 3곳이 붉은 도장색(`#B03A2E`)으로 켜지고 점수와 3줄 요약이 즉시 바뀌며, `[이 룸메와 합의서 열기]` 한 번으로 결과 화면 직행 |
| 결과 화면 | 충돌 점수(0~100) + 3줄 충돌 요약 + 부딪히는 3개 영역의 타협 규칙 선택(영역마다 3개) + GenRank 실측 공용 후보 3개 + 반반 분담 예산 계산 + 서명란 합의서 PNG + 당번·재점검 `.ics` + 이번 달 체크판 |
| GenRank 연결 | GenRank.com API v2 실측 6개 생활 카테고리 · 측정 주 **2026-12-20** (제2026-52주, 측정 방법 v7.2) · 상위 8개 브랜드 × 6 = 48개 |
| 정적 페이지 | **65개 HTML** = 홈 1 + 상황별 8 + 카테고리 6 + 브랜드 48 + 사용 안내 1 + 404 1, OG 이미지 64장, `sitemap.xml`, `robots.txt` |
| 디자인 | 인쇄 차림표·종이 합의서 미학 — `#FAF9F6` 종이 · `#181816` 먹색 · `#DDDAD2` 헤어라인 · `#B03A2E` 붉은 도장(충돌 구역·딱지) · `#1F5C58` 청록(합의 완료·GenRank 연결에만 소량). 카드 테두리·그림자·둥근 모서리 0, 이모지 0, 그라데이션 0, 숫자 타일 격자 0. 제목 Hahmlet 900(한국어 세리프 폴백), 본문 산세리프 |
| 검증 | `verify_site.py` **111/111** · `test_playwright.py` **177/177** · `grk_` 0건 · 이모지 0건 · 그라데이션 0건 · 그림자 0건 · 금지 문구 0건 · 붉은 배지 흰 글자 `#FFFFFF` 대비 6.02:1 · 회색 배지 `#5F5C55` 대비 6.33:1 |
| 작업 위치 | `projects/ban-ssik-v16/` (git worktree) · 브랜치 `v16-ban-ssik` (기준 `main` = `e4bef03`, 무변경) |

### 실제 화면 스크린샷 5장 (v16.1 디자인)

| 첫 화면 (데스크톱 1280×800) | 첫 화면 (모바일 390×844) |
|---|---|
| ![v16.1 첫 화면 데스크톱](docs/screenshots/v16-1-home-desktop.png) | ![v16.1 첫 화면 모바일](docs/screenshots/v16-1-home-mobile.png) |

*위: 첫 화면 — 왼쪽 큰 타이포 제목과 `[내 답 고르기 시작 · 3분]` · `[이번 달 체크판]`, 오른쪽 직접 그린 방 평면도 SVG와 샘플 룸메 3종 전환 버튼(기본 「야행성 룸메」 — 44/100, 부딪히는 수면·소음·손님·귀가 3곳이 붉은 도장색으로 강조).*

![v16.1 2인 충돌 진단 + 방 평면도 요약 + GenRank 공용 타협안 + 규칙 선택](docs/screenshots/v16-1-result-agreement.png)

*위: 샘플 룸메 「야행성 룸메」 결과 — 충돌 점수 44/100(큰 Hahmlet 숫자) + 부딪히는 3곳을 표시한 방 평면도 요약 + 붉은 「반씩」 도장 + 충돌 포인트 3줄 요약(굵은 글씨 + 붉은 딱지) + 수면 영역 타협 규칙 선택기(밑줄 라디오) + GenRank 실측 수면 용품 1~3위 후보(측정 주 2026-12-20 + `GenRank.com 원본 ↗`).*

![내보낸 방 규칙 합의서 PNG (서명란 + 붉은 반씩 도장)](docs/screenshots/v16-1-exported-contract.png)

*위: 결과 화면의 `[합의서 PNG 저장]` 버튼으로 실제 다운로드된 1080px 합의서 PNG — 굵은 상단 선, Hahmlet 제목, 붉은 「반씩」 도장, 충돌 포인트 번호 딱지, 8개 영역 합의 규칙, 두 사람의 서명란(이름 + 점선 서명 + 붉은 원형 「반씩」 도장).*

![잘못된 공유 링크 안내 화면](docs/screenshots/v16-1-error-fallback.png)

*위: `#me=v1.broken` 같은 잘못된 공유 링크를 열었을 때의 한국어 안내 화면. `[내 답 고르기 시작]` · `[샘플 룸메로 체험하기]` · `[첫 화면으로]` 버튼으로 안전하게 복귀합니다.*

추가 캡처(같은 폴더): `v16-network-fallback.png`(GenRank 실측 후보 네트워크 실패 배너), `v16-board-desktop.png`(이번 달 체크판), `v16-situation-sleep.png`(상황 페이지), `v16-category-sleep.png`(GenRank 카테고리 페이지). 위 표시 이름의 미러도 새 디자인으로 함께 갱신했습니다: `docs/screenshots/v16-home-desktop.png`, `docs/screenshots/v16-home-mobile.png`, `docs/screenshots/v16-result-agreement.png`, `docs/screenshots/v16-exported-contract.png`, `docs/screenshots/v16-error-fallback.png`.

---

## 2. `GenRank 실측` vs `사용자 입력` 구분

| 구분 | 값 | 출처 / 성격 |
|---|---|---|
| **GenRank 실측** | 6개 카테고리 주간 순위 상위 8개 브랜드(순위·지수·지난주 순위·5주 추이), 카테고리별 질문 문구 3개, 측정 주 `2026-12-20`(제2026-52주), 측정 방법 `v7.2` | GenRank.com API v2 응답을 빌드 타임에 받아 `data/snapshot.json`에 그대로 저장. 출처 표기: `출처: GenRank.com`, 측정 주와 `GenRank.com 원본 ↗` 링크를 화면마다 표시 |
| **사용자 입력** | 8개 질문에 대한 두 사람의 답(1~4), 타협 규칙 선택(0~2), 서명 이름, **반반 분담 예산 금액**(기본 참고값 15,000~40,000원), 체크판 체크 상태 | 사용자가 직접 고르거나 넣는 값. 금액은 대화면에 “금액은 사용자가 직접 넣는 참고용 값이에요. GenRank 순위에는 가격 정보가 없어요.”로 명시. GenRank 응답에는 가격이 없으므로 금액을 실측처럼 쓰지 않음 |
| **계산 값** | 충돌 점수(0~100), 부딪히는 3곳, 요약 문구 | 두 사람의 사용자 입력만으로 클라이언트에서 계산. 공식: `score = round( Σ wᵢ·dᵢ / Σ wᵢ )`, `dᵢ = |axis_a − axis_b| / (max−min) × 100`, 가중치 수면 1.2·청소 1.0·소음 1.0·야식 0.9·손님 0.9·당번 0.9·냉난방 0.8·예산 0.8. 부딪히는 3곳은 가중 점수 `wᵢ·dᵢ` 내림차순 |

### GenRank 실측 6개 카테고리 (측정 주 2026-12-20, 상위 8위)

| 생활 갈등 영역 | GenRank 카테고리 (key) | 이번 주 1위 | 상위 8개 브랜드 수 | 묻는 질문 수 |
|---|---|---|---|---|
| 수면 시간·조명 | 수면 용품 (`products-health-sleep`) | 컴포럽 프리미엄 암막 수면안대 | 8 / 전체 308 | 3 |
| 청소·빨래·쓰레기 | 세제 및 청소용품 (`products-home-cleaning`) | 자연퐁 스팀워시 | 8 / 전체 546 | 3 |
| 야식·배달·요리 | 음식 배달 및 밀키트 (`services-food`) | 컬리 (Kurly) | 8 / 전체 199 | 3 |
| 소음·집중 | 스터디카페 및 독서실 (`places-study-cafes`) | Jaksim Study Cafe | 8 / 전체 167 | 3 |
| 손님·같이 노는 시간 | 영상 스트리밍 앱 (`software-entertainment-videostreaming`) | 넷플릭스 | 8 / 전체 95 | 3 |
| 냉난방 온도 | 공기청정기 및 냉난방 가전 (`products-home-air`) | LG전자 | 8 / 전체 338 | 3 |

- `공용 물건 예산` 영역은 실측 카테고리를 억지로 붙이지 않고 규칙 3가지 + 반반 분담 계산으로만 정리합니다(화면에 이유 표시).
- 후보 브랜드는 **부딪히는 3개 영역**에만 3개씩 보여 줍니다. “AI 서비스 간 비교·순위 대시보드” 프레임은 쓰지 않고, “GenRank.com이 이번 주 측정한 카테고리 순위”라는 단일 순위 정보로만 표기합니다.

## 3. 호출한 GenRank API v2 경로 목록

- Base: `https://www.genrank.com/api/v2`
- 인증: `GENRANK_API_KEY` 환경변수만 사용 (`scripts/build_data.py:305`, `Authorization: Bearer` 헤더는 `scripts/build_data.py:90`). 키는 출력·파일·로그·저장소 어디에도 남기지 않음.
- 호출 간격 2.2초 (`scripts/build_data.py:39`), 429/503은 `Retry-After`만큼 대기 후 최대 4회 재시도, 원본 응답은 git-ignore된 `data/raw/`에 캐시.
- **이번 실행: 총 22회 호출** (캐시 0) — 2026-12-26 13:29 UTC (22:29 KST)

| # | 경로 | 개수 | 용도 |
|---|---|---|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | 최신 완료 측정 주 확인 → `2026-12-20` |
| 2 | `GET /methodology?language=ko` | 1 | 측정 방법 v7.2 확인 |
| 3 | `GET /models?language=ko` | 1 | 측정 패널 메타(사용하지 않음) |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | 카테고리 슬러그·이름·규모 검증 (622개 중 6개 선정) |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | 카테고리 주간 순위 상위 8개 (순위·지수·지난주 순위) |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | 5주 순위·지수 추이 |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | 공개 질문 문구 3개 |

`{key}` = `products-health-sleep`, `products-home-cleaning`, `services-food`, `places-study-cafes`, `software-entertainment-videostreaming`, `products-home-air`.

호출 기록은 `data/snapshot.json`의 `fetch.endpoints` · `fetch.calls_this_run` · `fetch.category_keys`에 남습니다. 재실행(주간 갱신 포함)은 `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` 순서입니다.

---

## 4. 오류 처리 코드 스니펫 (파일·라인 번호 포함)

> 라인 번호는 이 커밋의 파일 기준입니다(`src/app.js` 1,277줄).

### 4-1. 잘못된 공유 링크 → 한국어 안내 + 기본 체험으로 복귀

`src/app.js:133-174` (발췌: 136-146)

```js
if (h.hasB) {
  var youAns = decToken(h.b);
  if (!meAns || !youAns) {
    showError('link-invalid', '공유 링크를 읽을 수 없어요',
      '링크가 중간에 잘렸거나 오래된 형식이에요. 룸메에게 링크를 다시 받거나, 아래에서 새로 시작해 주세요.',
      '보낸 링크 전체를 그대로 복사해야 열려요.');
    return;
  }
  ...
}
if (!meAns) {
  showError('link-invalid', '공유 링크를 읽을 수 없어요', ...);
  return;
}
```

- 토큰 검증: `decToken()` (`src/app.js:77-90`) — `v1.` 접두사, base64url 디코딩, 길이 8, 값 1~4 정수 여부까지 확인. 하나라도 어긋나면 `link-invalid`.
- 오류 화면 버튼(`src/app.js:626-638`): `[내 답 고르기 시작]`(`#start`) · `[샘플 룸메로 체험하기]`(`#demo=owl`) · `[첫 화면으로]`(`#home`).
- 같은 유형의 복귀 처리: 알 수 없는 샘플 프리셋 `src/app.js:126-132` (`demo-unknown`), 내 답이 사라진 `#share` `src/app.js:113-119` (`share-missing`).

### 4-2. 빈 결과(답이 없을 때)

`src/app.js:578-586`

```js
function renderResult() {
  var pair = currentPair();
  if (!pair) {
    return '<div class="error-card" role="alert"><p class="code">empty-result</p>' +
      '<h2>결과를 만들 답이 없어요</h2><p>두 사람의 답이 모두 있어야 결과를 만들 수 있어요.</p>' +
      '<div class="error-actions"><a class="btn btn-primary" href="#start">내 답 고르기 시작</a>' +
      '<a class="btn" href="#demo=owl">샘플 룸메로 체험하기</a></div></div>';
  }
```

### 4-3. 느린 응답 · 네트워크 실패 · 8초 타임아웃 (GenRank 스냅샷)

`src/app.js:225-262`

```js
function loadSnapshot() {
  var req = ++snapRequest;
  app.snapStatus = 'loading';
  app.snapReason = null;
  if (app.stage === 'result') render();
  var slowTimer = setTimeout(function () {
    if (req !== snapRequest) return;
    if (app.snapStatus === 'loading') { app.snapStatus = 'slow'; refreshStatus(); }
  }, 1200);                                                   // 1.2초 넘으면 "시간이 걸리고 있어요"
  var ctrl = null;
  try { ctrl = new AbortController(); } catch (e) { ctrl = null; }
  var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 8000);   // 8초 타임아웃
  ...
  fetch(SNAP_URL, { signal: ctrl ? ctrl.signal : undefined, cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (d) {
      if (!d || !Array.isArray(d.categories)) throw new Error('invalid snapshot');
      done(true, d);
    })
    .catch(function (err) {
      var reason = (err && err.name === 'AbortError') ? 'timeout' : 'network';
      done(false, null, reason);
    });
}
```

`src/app.js:492-509` (상태별 안내 배너)

```js
function dataStatusHtml() {
  if (app.snapStatus === 'ok') return '';
  if (app.snapStatus === 'loading') return '<div class="data-status" id="data-status" role="status">GenRank 실측 후보를 불러오는 중이에요…</div>';
  if (app.snapStatus === 'slow')    return '<div class="data-status" id="data-status" role="status">GenRank 실측 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.</div>';
  var why = app.snapReason === 'timeout' ? '응답이 오지 않아요(8초 초과).' : '인터넷 연결을 확인해 주세요.';
  return '<div class="data-status is-failed" id="data-status" role="alert">' +
    '<strong>GenRank 실측 후보를 불러오지 못했어요.</strong> ' + why +
    ' 규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요.' +
    '<div><button type="button" class="btn" data-action="retry-data" id="retry-data">다시 불러오기</button></div></div>';
}
```

- 실패해도 규칙 선택·합의서 PNG·`.ics`·체크판은 그대로 동작하고, 후보 영역에는 “지금은 GenRank 실측 후보 없이 규칙만 보여 드려요.”를 표시합니다 (`src/app.js:517-532`). `[다시 불러오기]` → `loadSnapshot()` 재시도 (`src/app.js:1175`).

### 4-4. localStorage 손상 · 사용 불가

`src/app.js:647-656`

```js
function readBoard() {
  var raw;
  try { raw = localStorage.getItem(LS_BOARD); } catch (e) { return { __unavailable: true }; }
  if (!raw) return null;
  try {
    var b = JSON.parse(raw);
    if (!b || typeof b !== 'object' || !b.names || !b.rules || !Array.isArray(b.me) || !Array.isArray(b.you)) return undefined;
    return b;
  } catch (e) { return undefined; }
}

function openBoard() {
  var b = readBoard();
  app.resetArmed = false;
  if (b && b.__unavailable) { app.board = null; app.boardEmpty = 'unavailable'; }
  else if (b === undefined) {
    try { localStorage.removeItem(LS_BOARD); } catch (e) { /* ignore */ }
    app.board = null; app.boardEmpty = 'corrupt';
  } else if (!b) { app.board = null; app.boardEmpty = 'empty'; }
```

`src/app.js:688-700` (체크판 빈 화면 안내)

```js
if (app.boardEmpty === 'unavailable') msg = '이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요.';
else if (app.boardEmpty === 'corrupt') msg = '저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요.';
else msg = '먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 누르면, 이번 달 주차별 청소·쓰레기·빨래·환기 체크판이 여기에 채워져요.';
```

`src/app.js:1155-1161` (저장 실패 시)

```js
try {
  localStorage.setItem(LS_BOARD, JSON.stringify(board));
  app.board = board;
  setSaveMsg('이번 달 체크판에 저장했어요. <a href="#board" id="open-board-link">이번 달 체크판 열기</a>', false);
} catch (e) {
  setSaveMsg('이 브라우저에서는 기기 저장소를 쓸 수 없어 체크판을 저장하지 못했어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요.', true);
}
```

### 4-5. 렌더링 예외 안전망

`src/app.js:391-430` — `render()` 전체가 `try/catch`로 감싸져 있어, 예기치 못한 예외가 나도 “화면을 그리는 중 문제가 생겼어요” 카드와 `[첫 화면으로]` 버튼을 보여 줍니다.

---

## 5. 구현 기능 요약

### 5-1. 2인 연동 (서버 없음, URL 해시 토큰)

| 해시 | 의미 |
|---|---|
| `#start` | 내 답 8개 고르기 (30초) |
| `#share` | 내 응답 링크 복사 + “같이 앉아서 이어서 하기” |
| `#me=v1.<base64url>` | 룸메가 보낸 링크. 열면 “룸메의 답 8개가 도착했어요” → 내 답만 고르면 결과 |
| `#me=v1.<..>&b=v1.<..>` | 두 사람 답. 새로고침·공유에도 결과가 그대로 (결과 링크로도 쓸 수 있음) |
| `#demo=owl` / `#demo=clean` / `#demo=delivery` | 샘플 룸메 3종으로 10초 만에 결과 |
| `#board` | 이번 달 당번·규칙 체크판 |
| `#home`, `#situations` 등 | 첫 화면 (알 수 없는 앵커는 무시하고 홈 유지) |

- 토큰 내용: 8개 답(각 1~4)의 JSON 배열 → base64url (`[4,2,4,3,3,4,2,4]` → `v1.WzQsMiw0LDMsMyw0LDIsNF0` 형태). 이름·개인정보는 들어가지 않음.
- 룸메 링크를 연 사람이 답을 마치면 주소가 `#me=..&b=..`로 바뀌고, 그 주소를 다시 열면 같은 결과가 재현됩니다.

### 5-2. 충돌 진단 · 타협 규칙 · GenRank 후보 · 예산

- 충돌 점수(0~100)와 4단계 문구: 15 이하 “거의 똑같아요 — 규칙 없이도 잘 맞는 사이” / 35 이하 “조금만 맞추면 편한 사이” / 60 이하 “규칙이 필요한 사이” / 그 이상 “합의서가 꼭 필요한 사이”.
- 3줄 요약 예: “취침 시간 2시간 30분 차 — ‘밤 11시~12시 취침’ vs ‘새벽 2시 이후 취침’”, “소음·통화·알람과 집중 — ‘낮만 스피커’ vs ‘새벽도 자유’”, “손님 초대와 귀가 시간 — ‘친구 한 명·11시 귀가’ vs ‘손님 OK·귀가 자유’”.
- 부딪히는 3개 영역(가중 점수 순)마다: 타협 규칙 3개 중 선택(라디오) + GenRank 실측 후보 3개(순위·지수 변동·측정 주·`GenRank.com 원본 ↗`·브랜드 상세 페이지) + 반반 분담 예산 입력(기본 참고값, 1인 부담 실시간 계산, 0 미만·빈 값 한국어 안내). 나머지 5개 영역도 `<details>` 안에서 규칙·예산을 정할 수 있습니다.
- 값 검증 예: `#demo=owl` → 44점 (수면·소음·손님 3곳, 후보 9개), `#demo=clean` → 29점 (수면·청소·소음), `#demo=delivery` → 41점 (야식·손님·예산 — 예산은 규칙·계산만, 후보 6개).

### 5-3. 결과 다음 행동 (화면 안에서 완결)

| 산출물 | 구현 |
|---|---|
| **방 규칙 합의서 PNG** | `<canvas id="contract-canvas">` 1080px 폭, 내용 높이 자동. 종이 배경·굵은 상단 선·Hahmlet 제목·붉은 「반씩」 도장·생활 패턴 차이·충돌 3줄(번호 딱지)·8개 합의 규칙·**서명란 2칸**(이름 + 점선 서명 + 붉은 원형 「반씩」 도장) → `canvas.toBlob` → `방규칙-합의서.png` 다운로드 (`src/app.js:811-966`) |
| **청소·쓰레기 당번 `.ics`** | 다음 주 월요일부터 8주: 월요일 20:00 청소 당번, 목요일 20:00 쓰레기 당번, 두 사람이 주마다 교대 → VEVENT 16개, `TZID=Asia/Seoul` + VTIMEZONE, RFC 5545 75옥텟 폴딩·CRLF → `반씩살기-청소-쓰레기-당번.ics` (`src/app.js:1041-1091`) |
| **1개월 뒤 재점검 `.ics`** | 한 달 뒤 같은 날 20:00 “반씩 살기 — 1개월 뒤 방 규칙 재점검” 1개 이벤트, 설명에 합의서 다시 열기 링크(`#me=..&b=..`) 포함 → `반씩살기-1개월-재점검.ics` (`src/app.js:1093-1127`) |
| **이번 달 당번·규칙 체크판** | `localStorage['banssik.v16.board']` — 이번 달 규칙 8개 체크 + 월~일 기준 주차별(4~6주) 청소·쓰레기·빨래·환기 체크(담당자 교대 표시). `[합의서 다시 보기]`로 돌아오면 저장된 이름·규칙 선택 복원, `[체크판 지우기]`는 두 번 눌러야 지워짐 (`src/app.js:647-772, 1141-1161`) |

### 5-4. 정적 SEO 구조

- `index.html`: 2단 인터랙티브 히어로(방 평면도 SVG + 샘플 룸메 3종 전환 버튼 + 점수/요약)와 3단계 설명·상황 8·GenRank 카테고리 6이 **첫 HTML에 그대로** 들어 있음(JS 없이도 본문과 기본 「야행성 룸메」 44/100 평면도가 읽힘). 앱 상태는 `<script id="bs-state" type="application/json">` 인라인 주입(평면도 템플릿 `planSvg` 포함).
- `situations/{sleep,clean,noise,food,temp,guest,budget,chores}.html` (8): 흔한 갈등 3 · 타협 규칙 3 · GenRank 실측 상위 3(측정 주 + 원본 링크) · FAQ 3(FAQPage + BreadcrumbList JSON-LD) · 다른 상황 링크.
- `c/{key}.html` (6): 이번 주 상위 8개 · 5주 순위 표 · 질문 3 · 연결된 상황 · 출처/측정 방법.
- `c/{key}/{brand}.html` (48): 순위·지수·지난주 대비·5주 추이·GenRank 원본 링크·타협 후보 활용법·이웃 순위 이동.
- `guide/how-it-works.html`: 사용법·데이터 구분·개인정보.
- `404.html` · `sitemap.xml`(64 URL, lastmod) · `robots.txt`(Allow / + Sitemap) · `og/*.png` 64장(홈 1 + 상황 8 + 카테고리 6 + 브랜드 48 + 안내 1) · `favicon.svg` · `.nojekyll`.
- 모든 페이지: 고유 `<title>`·`<meta description>`·`canonical`·`og:title/description/url/image`·`twitter:card=summary_large_image`, `noindex` 없음. 링크는 전부 상대 경로라 하위 경로(`/ai-blind-draft/`)에서도 동작.

### 5-5. 디자인 (v16.1 — GenRank 개발 트랙 1·2·3등 디자인 법칙 반영)

참고한 상위 3작품: 1등 `0463` 맛집옆집(78.7/80, 디자인 10/10) · 2등 `0469` 들어 보고 사세요(77.3/80) · 3등 `0357` 안 나온 말(77.1/80).

- **색은 딱 종이·먹·도장 3계열**: `#FAF9F6`(오프화이트 종이) · `#181816`(먹색 텍스트·선·주 버튼) · `#B03A2E`(붉은 도장색 — 부딪히는 구역·충돌 딱지·반씩 도장) · `#1F5C58`(청록 — 합의 완료·GenRank 연결에만 소량). 카드 배경 `#FFFFFF`·둥근 모서리·그림자 없음.
- **차림표·인쇄지 레이아웃(1등)**: 박스/테두리 카드 대신 `2px solid #181816` 굵은 수평선과 `1px solid #DDDAD2` 얕은 구분선으로 섹션·목록을 나누고, 상황 8·GenRank 카테고리 6은 데스크톱 2컬럼 수평선 목록으로 배치(모바일 1열).
- **첫 화면 2단 인터랙티브 히어로(1·2등)**: 데스크톱 900px 이상 2단(왼쪽 큰 타이포 + 액션 버튼, 오른쪽 직접 그린 방 평면도 SVG). 평면도의 8개 구역(`data-zone`)은 샘플 룸메 3종 버튼(야행성 44 / 깔끔주의 29 / 배달파 41)에 따라 부딪히는 3곳이 붉은 도장색으로 즉시 켜지고 점수·3줄 요약·`[이 룸메와 합의서 열기]` 링크가 바로 바뀝니다. 1280×800 첫 화면 안에 평면도·전환 버튼·`[이 룸메와 합의서 열기]`까지 모두 들어옵니다.
- **강렬한 서체 대비(3등)**: 제목·점수·평면도 라벨은 Google Fonts **Hahmlet 600~900**(한국어 세리프 `Noto Serif KR`/`Noto Serif CJK KR` 폴백, 실패 시에도 레이아웃 유지), 본문은 산세리프. 히어로 제목 `clamp(60px, 7.2vw, 100px)` 900 굵기 vs 12.5px 키커, 충돌 점수 92px vs 15px 밴드.
- **부딪히는 정도에 따른 강약**: 충돌 거리 `dist ≥ 50`은 붉은 딱지 + 굵은 18px 요약 행(`is-strong`), 그 미만은 회색 테두리 딱지 + 보조 글씨(`is-mild`). 결과 화면 상단에도 2인 점수와 함께 부딪히는 3곳을 표시한 평면도 요약 SVG를 배치.
- **결과 화면·합의서 PNG도 같은 미학**: 카드 박스 대신 굵은 수평선 섹션, 밑줄/연한 음영 라디오 규칙 선택기, 붉은 「반씩」 도장 마크, 캔버스 합의서 PNG도 굵은 상단 선·Hahmlet 제목·붉은 사각/원형 도장으로 다듬음.
- 0 이모지, 0 그라데이션, 0 그림자, 0 둥근 카드 모서리, 숫자 타일 격자 없음.
- 모바일 390×844: 히어로 1단(제목·버튼 → 평면도 → 샘플 버튼 → 점수), 모든 버튼 44px 이상, 가로 넘침 0. 데스크톱 1280×800: 최대 폭 1080px, 히어로 2단.

---

## 6. 검증 결과

| 검사 | 결과 |
|---|---|
| `python3 scripts/verify_site.py` | **111 / 111 통과** — 65 HTML 메타 고유성, canonical/og, 내부 링크 전수, `noindex` 0, 이모지 0, 금지 문구 0, 그라데이션 0, 그림자 0, 둥근 모서리 0, `grk_` 0, `Bearer` 토큰 0, sitemap 64 URL, robots, 스냅샷 구조(6 카테고리 × 8 브랜드 × 3 질문, 2026-12-20), 히어로 평면도 8구역·기본 강조 3구역·샘플 전환 버튼 3개·점수 44·Hahmlet 링크(전 페이지), README 스크린샷 10장·섹션 확인, 붉은 배지 `#FFFFFF`·대비 ≥ 4.5:1 가드 |
| `python3 scripts/test_playwright.py` | **177 / 177 통과** — 데스크톱 1280×800 · 모바일 390×844 (붉은 배지 실제 계산 색 rgb(255,255,255)·대비 6.02:1, 회색 배지 대비 6.33:1 검사 포함) |
| API 키 노출 | dist·src·data·scripts·README 전체에서 `grk_` 접두사 + 토큰 형태 **0건**, `data/snapshot.json`에 `Bearer` 0건 |
| 금지 문구 | AI 서비스 간 비교·지표 격자 표현 **0건** (verifier의 19개 패턴 검사) |
| 이모지 | HTML·JS·CSS·JSON·XML·SVG·txt **0건** (단, 본문 링크의 `↗` U+2197은 글리프 화살표로만 사용) |

Playwright 테스트가 실제로 확인한 것 (요약):

1. **첫 화면 인터랙티브 히어로**: 데스크톱 2단 배치, 평면도 SVG 8구역, 기본 「야행성 룸메」 44/100 · 수면·소음·손님·귀가 3곳 강조, `#agree-open`이 800px 첫 화면 안에 위치, 깔끔주의 → 29/수면·청소·소음, 배달파 → 41/예산·야식·손님·귀가, 요약·`#demo=` 링크·`aria-pressed` 즉시 변경, `[이 룸메와 합의서 열기]` → 해당 결과(44) + 결과 평면도 강조 3곳 일치. 모바일에서는 1단 전환·탭 전환·44px 이상.
2. **2인 플로우**: 내 답 8개 → `#share` → 링크 복사(클립보드 값 일치) → 새 컨텍스트(룸메)가 `#me=` 링크 열기 → 인트로 → 룸메 답 8개 → `#me=..&b=..` 결과 — 점수 44, 결과 평면도 강조 3곳(수면·소음·손님·귀가), 붉은 딱지 3개, 반씩 도장 마크, 3줄 요약, 후보 9개·측정 주·`GenRank.com 원본 ↗`, 브랜드 페이지 링크, 예산 30,000 → 각 15,000원, 40,000 → 20,000원, `-5` → 한국어 안내.
2. **내보내기**: 합의서 PNG(다운로드 파일명 `방규칙-합의서.png`, 1080×≥1400, 60KB↑), 당번 `.ics`(CRLF·VEVENT 16개·이름별 4회씩·Asia/Seoul·20:00), 재점검 `.ics`(VEVENT 1개·`#me=` 링크 포함).
3. **체크판**: 저장 → 열기 → 규칙 체크·주차 체크 localStorage 반영 → 새로고침 후 유지 → `[합의서 다시 보기]`가 이름·규칙 선택까지 복원 → `[체크판 지우기]` 2단계 확인.
4. **샘플 프리셋**: 3종 점수·상위 3곳·후보 수(9 / 9 / 6) 일치, 깔끔주의(29)는 약한 충돌(회색 딱지 `is-mild`)로 표시, 예산 영역은 후보 없이 규칙·계산만.
5. **오류**: 잘못된 `#me=`, 빈 토큰, 잘못된 `b=`, 알 수 없는 `#demo=`, 빈 체크판, 손상된 localStorage(키 정리), localStorage 차단(경고 + 빈 상태), 답이 모두 같은 0점 결과는 정상 결과로 표시.
6. **느린 응답/네트워크 실패**: 1.6초 지연 서버에서 “불러오는 중이에요” → “시간이 걸리고 있어요” → 후보 9개 표시. `data/snapshot.json` 요청을 abort 하면 실패 배너 + 규칙 선택·PNG 저장은 계속 동작 → `[다시 불러오기]` 후 후보 9개·배너 제거.
7. **하위 경로**: `/ai-blind-draft/` 아래에서 홈·데모·후보 링크·브랜드 페이지·복사 링크 경로 확인.
8. **모바일 390×844**: 가로 넘침 0, 터치 대상 ≥44px, 히어로 1단·평면도·탭 전환(29점), 설문→같이 하기→결과→더보기→PNG·ICS 다운로드→체크판→오류 화면→상황/카테고리 페이지까지 전체 흐름.

스크린샷 재생성: `python3 scripts/screenshots_v16.py` (→ `docs/screenshots/v16-*.png` + `v16-1-*.png`, `/workspace/downloads/v16-1-*.png`에 미러).

---

## 7. 폴더 구조와 실행 방법

```
projects/ban-ssik-v16/            (git worktree, 브랜치 v16-ban-ssik)
  data/snapshot.json              GenRank.com API v2 실측 6 카테고리 (33 KB)
  data/raw/                       API 원본 캐시 (git-ignore)
  src/content.json                8 질문·옵션·규칙 3개·샘플 프리셋 3종·가중치 (사용자 입력 정의)
  src/app.js                      클라이언트 앱 (해시 라우터, 충돌 계산, 히어로 평면도 전환, 캔버스 합의서, ICS, 체크판)
  src/styles.css                  인쇄 차림표·종이 합의서 스타일 (v16.1)
  scripts/build_data.py           GenRank API v2 → data/snapshot.json (환경변수 키 전용)
  scripts/build_site.py           dist/ 정적 사이트 빌더 (65 HTML, 히어로 평면도 SVG, Hahmlet 링크)
  scripts/og_images.py            OG 이미지 1200×630 생성
  scripts/verify_site.py          정적 검증 111항목 (붉은 배지 #FFFFFF·대비 4.5:1 가드 포함)
  scripts/test_playwright.py      E2E 177항목 (배지 실제 계산 색·대비 검사 포함)
  scripts/screenshots_v16.py      실제 화면 캡처 9장 + v16-1 미러 5장 (downloads/ 미러)
  docs/screenshots/v16*-*.png     스크린샷 (v16-1-* 포함)
  dist/                           빌드 결과물 (GitHub Pages 배포 대상)
  site.config.json                사이트 메타 (base_url 등)
```

```bash
# 1) 데이터 (이미 받아 둠; 재수집 시)
GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py
# 2) 정적 사이트 + OG
python3 scripts/build_site.py
# 3) 검증
python3 scripts/verify_site.py          # 111/111
python3 scripts/test_playwright.py      # 177/177
python3 scripts/screenshots_v16.py      # docs/screenshots/v16-*.png + v16-1-*.png (+ downloads/ 미러)
# 4) 로컬 미리보기
python3 -m http.server 8000 --directory dist
```

### 작업 경로·브랜치

- git worktree: `projects/ban-ssik-v16/` — 같은 저장소(`projects/ai-blind-draft/.git`)의 **`v16-ban-ssik` 브랜치** (기준 커밋 = `main` `e4bef034034f8568e2d1d5e18b73a4157eb5683a`, v15).
- `v16-ban-ssik`을 `main`에 머지해 GitHub Pages(`https://ahnhyojune1234.github.io/ai-blind-draft/`)로 배포합니다. 기존 v15 이력은 머지 커밋의 부모로 git에 그대로 남습니다.
- GenRank 재제출은 **새 시연 영상**(YouTube 업로드 후 링크 수령)과 함께 진행합니다.

## 8. 아직 하지 않은 것

- GenRank 개발 트랙 0249 **재제출** (제출 폼의 배포 URL·커밋·영상 3종 교체 — YouTube 업로드 후 링크 수령 시)
- `GENRANK_API_KEY` GitHub Actions Secrets 등록(주간 갱신 워크플로를 쓰려면 저장소 설정에서 수동)
