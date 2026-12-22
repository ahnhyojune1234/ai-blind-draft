# 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 (v13-e E-ink 리더 극단 심플 UI)

> **한 줄 정의** — 회사를 고르면 **3턴 훈련**이 바로 시작되고, 마치면 GenRank 4주 동반 언급 그래프로 계산한 **경쟁사 묶임 지수**(0~100%) · **4주 흐름 성향** · **1분 답변 조립기**(칩 3개 → 3문장 초안)까지 담은 **면접 패스**가 발급되는 3분 면접 훈련. **E-ink 전자책 리더처럼 조용한 흑백 4탭 홈(홈 · 회사 · 발견 · 내 기록)**. **163개 정적 URL**(홈 1 + 주제 18 + 브랜드 144), 빌드·브라우저 API 호출 0회.
>
> **공모전 작품명** — `면접 패스 — 3분 기업 훈련 & 1분 답변 조립기` · GenRank.com 개발·영상 공모전 2027 개발 트랙 · 참가 번호 0249 · 안효준
>
> **라이브 서비스** — https://ahnhyojune1234.github.io/ai-blind-draft/ (GitHub Pages) · **저장소** — https://github.com/ahnhyojune1234/ai-blind-draft
>
> **실행 방법** — `python3 -m http.server 8000 -d dist` (빌드 `python3 scripts/build_site.py` · 정적 검증 `python3 scripts/verify_site.py` · 브라우저 검증 `python3 scripts/test_playwright.py` · 스크린샷 `python3 scripts/screenshots.py`)
>
> **✅ v13-e는 사용자 확인 후 GitHub Pages에 배포되어 라이브 서비스에 반영되어 있습니다.**
>
> **실제 호출 API 경로 9개** (`scripts/build_data.py`, 모두 GET, 키는 환경변수만) — `/api/v2/runs` · `/api/v2/methodology` · `/api/v2/models` · `/api/v2/categories` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/history` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/graph` · `/api/v2/categories/{key}/questions` (문서 https://www.genrank.com/api/v2/docs.md)
>
> **v13-e 새 기능 (E-ink 리더 극단 심플 UI)** — ① **전면 E-ink 모노크롬 리디자인**: 사용자가 보내 준 **E-ink 전자책 리더 홈 화면 사진**처럼 — 따뜻한 종이 캔버스 `#F4F2EC` · 테두리 없는 평평한 회색 타일 `#E2E0D8` · 패널 `#ECEAE3`/`#FBF9F4` + `1px solid #D5D2C9` 헤어라인 · 잉크 `#1F1F1D` · 보조 `#52514C` · 뮤트 `#66655F` · 진행 바 트랙 `#D5D3CB`/채움 `#2B2B28`. **파랑·보라·그라데이션·그림자 0개**, 스탬프·펀칭·티켓 장식 없음, `tabular-nums`와 넉넉한 여백만. ② **4탭 하단 고정 바 (`#tabbar`)**: `홈 · 회사 · 발견 · 내 기록` — 상단 활성 표시선 + 얇은 선 아이콘 + 한 단어 라벨. ③ **홈은 390×844 한 화면에 조용히 들어옴**: 상단 마이크로 상태 바(`면접 준비 · 2026-W52`) → 거대한 `D-day`/`D-4` + `면접일 정하기 ›` 인라인 날짜 선택 → 평평한 3타일(`연속 준비일 · 완료한 회사 · 복습할 오답`) → 하나의 집중 블록(`지금 준비 중인 회사` 모노그램 커버 `SK` · 회사명 · 경쟁사 · 진행 바 `%` · `묶임 지수` · `최근 4주` · `약 3분 소요`) → `3분 훈련 시작` 버튼. ④ **회사 탭**: 검색 + 18개 주제 필터 pill + **144개 브랜드 평면 목록**(모노그램 · 이름 · `묶임 61.9% · 안정형` · `›`) — 탭하면 바로 3턴 훈련. ⑤ **발견 탭**: 계산된 발견 3가지(치지직 82.5% · 애니타임 피트니스 28.7% · Microsoft Copilot +571.0% vs ChatGPT +4.5%) + 모노크롬 **2축 포지션 매트릭스**. ⑥ **내 기록 탭**: D-day 4단계 + **4 VEVENT `.ics`** · 저장한 1분 답변 초안 · 복습할 오답 · 50문제+ 심화 훈련 · A4 1장 치트시트 인쇄 · 1080×1350 PNG 카드 · 출처 안내. ⑦ **기존 기능 전부 유지**: 163개 정적 HTML · 144개 브랜드 × 66~74 심화 문항 · Jaccard 묶임 지수 · 3가지 발견 · 8초 `AbortController` 타임아웃 + 스켈레톤 + 오프라인 재시도.
>
> **데이터·주간 갱신** — 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** · `.github/workflows/weekly-snapshot.yml` **매주 월요일 03:00 KST** 자동 갱신 · 빌드·브라우저 API 호출 0회

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 지원할 회사를 고르면 **3턴 훈련**이 바로 시작됩니다. ① 경쟁사 차별화 → ② 시장 관심도·핵심 사실(+GenRank 실측 3칸) → ③ 실전 질문 답변. 결과는 **「내 면접 패스」**: `면접 준비도 %` · **경쟁사 묶임 지수** · **4주 흐름 성향** · **포지션 매트릭스** · 3턴 결과 · **1분 답변 조립기**(칩 3개 → 3문장 초안) · D-day 4단계 복습 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · 실측 3칸. 액션: **면접 패스 PNG 저장(1080×1350)** · `?challenge=` 도전장 · `.ics`(단일 + 4단계) · 치트시트 복사 · A4 1장 인쇄 · 선택형 **심화 50문제+** |
| **해결하는 문제** | 면접 전날 “이 회사가 무엇을 하고, 누구와 비교되며, 1분 답변에 무엇을 넣어야 하는지”를 한 번에 정리하기 어렵습니다. GenRank.com의 실제 언급 데이터를 **첫 화면 D-day 바 → 3턴 훈련 → 경쟁사 묶임 지수 → 1분 답변 조립기 → D-day 4단계 복습(.ics·치트시트)** 루틴으로 바꿔, 3분 만에 1분 답변 초안까지 끝내고 **내일 다시 찾아올 이유**(오답·준비도 변화·연속 준비 일수·D-day 체크포인트)를 첫 화면에 바로 보여 줍니다. |
| **GenRank 데이터의 새 쓰임 (새 발견)** | 캐시된 `/categories/{key}/graph` 4주 창(2026-11-29~2026-12-20)의 `edges[].answers`(함께 언급)와 `nodes[].answers`(합집합)만으로 **경쟁사 묶임 지수 = 39 ÷ (50 + 52 − 39) = 61.9%**(SK하이닉스 × Samsung Electronics)를 141개 브랜드 전부에 대해 계산하고, 144개 전수에서 ① **치지직 82.5%**(80 ÷ 97 · 중앙값 39.4% 대비 **+43.1%p**, SOOP) ② **애니타임 피트니스 28.7%**(27 ÷ 94 · 중앙값 47.6% 대비 **-18.9%p**) ③ **Microsoft Copilot (Microsoft 365용) +571.0%**(9.1 → 61.0점 · 변동폭 **152.7%**) vs 같은 주제 **ChatGPT +4.5%**(변동폭 4.5%)를 자동으로 찾아냅니다. 두 지표를 교차한 **2축 포지션 매트릭스**도 원문 페이지에는 없는 새 값입니다. |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{brand_slug}/index.html`, 안전한 ASCII 슬러그 — SK하이닉스는 `sk-hynix`). 144개 브랜드 페이지에는 묶임 지수·4주 흐름·**포지션 매트릭스 SVG**·면접 패스 CTA가 **no-JS SSR**로 들어 있습니다. `sitemap.xml`에 **163개 URL** 전부 수록. |
| **라이브 서비스** | **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages, `/ai-blind-draft/` 하위 경로) |
| **데이터 기준일** | GenRank.com 주간 스냅샷 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** |
| **v13-e 새 파일** | `docs/screenshots/v13e-home-desktop.png` · `v13e-home-mobile.png` · `v13e-companies-mobile.png` · `v13e-discoveries-mobile.png` · `v13e-records-mobile.png` · `v13e-result-mobile.png` · `v13e-result-desktop.png` · `v13e-quiz-desktop.png` · `v13e-quiz-mobile.png` · `v13e-answer-builder-mobile.png` · `v13e-card-1080x1350.png` · `v13e-error-state.png` · `v13e-loading-state.png` · `v13e-home-mobile-returning.png` · 다운로드 사본 `downloads/v13e-*.png` · `downloads/v13e-sample-review.ics` · `downloads/v13e-sample-milestones.ics` |
| **검증** | `scripts/verify_site.py` 정적 검증 **112/112 통과** · `scripts/test_playwright.py` 브라우저 검증 **276/276 통과** · API 키 노출 0건 · 이전 프레임 문구 0건 · 141개 묶임 지수 0~100% 범위·공식 일치 검사 · 발견 3가지 독립 재계산 일치 · 144개 브랜드 전수 심화 문항 검사(66~74문항, 중복 0, 단일 정답) · WCAG AA 대비 14쌍 검사 |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·3턴 구성·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v13-e E-ink 리더 극단 심플 UI — 디자인 근거

사용자가 보내 준 **E-ink 전자책 리더 홈 화면 사진**을 그대로 참고했습니다. "단순히 봐도 뭔지 탁 알고 기능이 간단한 것"이 목표입니다. 사진의 비율과 리듬만 가져왔고 로고·아이콘·에셋은 복사하지 않았습니다.

1. **따뜻한 흑백 전자잉크 팔레트** — 캔버스 `#F4F2EC` · 테두리 없는 평평한 타일 `#E2E0D8` · 패널 `#ECEAE3`/`#FBF9F4` + `1px solid #D5D2C9` 헤어라인 · 잉크 `#1F1F1D` · 보조 `#52514C` · 뮤트 `#66655F` · 진행 바 트랙 `#D5D2C9`/채움 `#2B2B28`. **파랑·보라 같은 강조색, 그라데이션, 그림자(`box-shadow`), 기울어진 스탬프, 티켓 펀칭이 전부 0개**입니다.
2. **타이포그래피·여백** — Pretendard/Noto Sans KR, 숫자는 `tabular-nums`, 거대한 D-day(사진의 시계 자리) · 3개의 평평한 통계 타일 · 책 표지 비율의 모노그램 커버(`96×132`, `#1F1F1D` 바탕에 종이색 글자) · 화면당 하나의 집중 블록. 데스크톱 1280×800에서는 `#EAE8E1` 여백 위 **620px 조용한 E-ink 컬럼**으로 가운데 정렬됩니다.
3. **4탭 하단 고정 바(`#tabbar`)** — `홈 · 회사 · 발견 · 내 기록` 네 개의 한 단어 탭. 얇은 선 SVG 아이콘 + 활성 탭 위 2px 잉크 선(사진의 활성 표시선)으로, 홈 화면은 사진처럼 "뭐가 뭔지 탁" 보입니다.
4. **모든 텍스트 대비 WCAG AA ≥ 4.5:1** — `#1F1F1D` on `#F4F2EC` 14.75:1 · `#52514C` on `#E2E0D8` 6.02:1 · `#66655F` on `#F4F2EC` 5.22:1 · `#5D5C56` on `#E2E0D8` 5.07:1 · 종이색 글자 `#F4F2EC` on 잉크 버튼 `#1F1F1D` 14.75:1 (14쌍 전부 통과).

## v13-e 스크린샷 갤러리

실제 v13-e 빌드(`dist/`)를 모바일 `390×844`, 데스크톱 `1280×800`으로 캡처한 화면입니다. `scripts/screenshots.py`가 매번 새로 만듭니다.

| 홈 `390×844` — 거대한 D-day · 3타일 · 집중 블록 | 홈 `1280×800` — 620px E-ink 컬럼 | 회사 `390×844` — 검색 + 주제 pill + 144개 목록 |
| --- | --- | --- |
| ![v13e 홈 모바일](docs/screenshots/v13e-home-mobile.png) | ![v13e 홈 데스크톱](docs/screenshots/v13e-home-desktop.png) | ![v13e 회사 모바일](docs/screenshots/v13e-companies-mobile.png) |

| 발견 `390×844` — 발견 3가지 + 포지션 매트릭스 | 내 기록 `390×844` — D-day 4단계 · 초안 · 키트 | 재방문 홈 `390×844` — D-4 · 67% · 이어서 준비하기 |
| --- | --- | --- |
| ![v13e 발견 모바일](docs/screenshots/v13e-discoveries-mobile.png) | ![v13e 내 기록 모바일](docs/screenshots/v13e-records-mobile.png) | ![v13e 재방문 홈 모바일](docs/screenshots/v13e-home-mobile-returning.png) |

| 면접 패스 `390×844` — 67% · 61.9% | 면접 패스 `1280×800` | 1분 답변 조립기 `390×844` |
| --- | --- | --- |
| ![v13e 결과 모바일](docs/screenshots/v13e-result-mobile.png) | ![v13e 결과 데스크톱](docs/screenshots/v13e-result-desktop.png) | ![v13e 1분 답변 조립기 모바일](docs/screenshots/v13e-answer-builder-mobile.png) |

| 3턴 훈련 `1280×800` | 3턴 피드백 `390×844` | v13-e 면접 패스 PNG `1080×1350` |
| --- | --- | --- |
| ![v13e 퀴즈 데스크톱](docs/screenshots/v13e-quiz-desktop.png) | ![v13e 퀴즈 피드백 모바일](docs/screenshots/v13e-quiz-feedback-mobile.png) | ![v13e 면접 패스 PNG 1080×1350](docs/screenshots/v13e-card-1080x1350.png) |

| 오프라인 배너 (스냅샷 실패 + 다시 시도) `1280×800` | 로딩 스켈레톤 (느린 응답) `1280×800` |
| --- | --- |
| ![v13e 오프라인 배너](docs/screenshots/v13e-error-state.png) | ![v13e 로딩 스켈레톤](docs/screenshots/v13e-loading-state.png) |

다운로드 사본: `downloads/v13e-home-mobile.png`, `v13e-home-desktop.png`, `v13e-companies-mobile.png`, `v13e-discoveries-mobile.png`, `v13e-records-mobile.png`, `v13e-result-mobile.png`, `v13e-card-1080x1350.png`, `v13e-sample-review.ics`, `v13e-sample-milestones.ics`.

## v13-e 체험 구조 — 4탭 E-ink 리더

### 1. 홈 탭 (기본) — 390×844 한 화면에 조용히

- **상단 마이크로 상태 바**: 왼쪽 `면접 준비` · 오른쪽 `2026-W52`(측정 주 에디션).
- **거대한 D-day 히어로** (사진의 시계 자리): 면접일이 있으면 `D-4` + `2026년 12월 26일 면접`, 없으면 `D-day` + `면접일 정하기 ›`. 날짜를 누르면 인라인 날짜 입력(`#dday-quick-date`, 44/48px)이 열리고, 고르는 순간 `localStorage` `activity.examDate`에 저장되며 D-day가 다시 계산됩니다.
- **평평한 3통계 타일** (사진의 3개 회색 타일): `연속 준비일` · `완료한 회사` · `복습할 오답`.
- **하나의 집중 블록 — 「지금 준비 중인 회사」**: 왼쪽 모노그램 커버(`SK`, 책 표지 비율) · 회사명 · `기업 · 경쟁사 Samsung Electronics` · 진행 바 `0%`~`67%` · 세 줄(`묶임 지수 61.9% (비교 집중형)` · `최근 4주 +3.4% · 안정형` · `약 3분 소요`) · 아래 `3분 훈련 시작`(기록이 있으면 `이어서 준비하기` → 저장한 면접 패스 복원). 기본 표시 회사는 아직 기록이 없을 때 `SK하이닉스`입니다.
- 여기에 더 이상 히어로 배너·카드 18장·발견 카드가 섞이지 않아, 홈은 **스크롤 없이 한 화면**으로 끝납니다(Playwright가 `#view-home` 하단 ≤ `#tabbar` 상단을 검증).

### 2. 회사 탭 — 144개 브랜드 · 18개 주제

- 검색 입력(`#company-search`)으로 회사·주제 이름 실시간 필터.
- 가로 스크롤 주제 pill 19개(`전체` + 18개 주제).
- 144개 평면 목록: 40px 모노그램 타일 + 회사명 + `묶임 61.9% · 안정형` + `›`. 탭하면 그 회사의 **3턴 훈련이 바로 시작**됩니다(홈에 내장되지 않은 주제는 캐시된 `data/snapshot.json`에서 해석).
- 아래에 18개 주제 페이지 링크(SEO)·훈련 방법·데이터 안내를 조용히 접어 두었습니다.

### 3. 발견 탭 — 계산된 발견 3가지 + 2축 포지션 매트릭스

- **발견 01 치지직 82.5%** (+43.1%p · 80 ÷ 합집합 97) · **발견 02 애니타임 피트니스 28.7%** (-18.9%p · 27 ÷ 합집합 94) · **발견 03 Microsoft Copilot +571.0%** (변동폭 152.7%) vs **ChatGPT +4.5%**.
- 각 카드에 `3분 훈련 시작 →` · `GenRank 원본 ↗` · `회사 페이지`.
- 아래에 모노크롬 **2축 포지션 매트릭스**(가로=경쟁사 묶임 × 세로=4주 변동폭, 현재 집중 회사 기준 · 같은 주제 8곳 중앙값 점 ○).

### 4. 내 기록 탭 — 한 번에 키트

- **면접 D-day 4단계**: `D-7 경쟁사 차별화 · D-3 답변 조립기 다듬기 · D-1 50문제+ 취약 복습 · 당일 A4 1장 치트시트` + **`4단계 복습 일정 .ics 저장 (4 VEVENT)`**(`#rec-btn-ics`).
- **저장한 1분 답변 초안**: 집중 회사의 3문장 초안과 내 메모 + `복습할 오답 다시 풀기`(오답 0개면 비활성) + `50문제+ 심화 훈련`.
- **면접 전날 키트**: `A4 1장 치트시트 인쇄`(`body.records-print` 전용 인쇄 CSS) · `면접 패스 카드 PNG 저장 (1080×1350)` · E-ink 모노크롬 미리보기.
- **출처 안내**: `출처: GenRank.com · 측정 주 2026-12-20 (제52주) · 방법론 v7.2 · 매주 월요일 갱신 · 면접 패스 · NO. 0249 · 2026-W52`.

### 5. 훈련·결과 흐름 (기존 그대로, E-ink 스타일만)

- 3턴 훈련 상단: `← 돌아가기` + 작은 `1 / 3` 진행 헤어라인, 질문 하나 + 평평한 선택 행(48px+), 답하면 피드백.
- 결과: `내 면접 준비도 %` 진행 바 + 독자 계산 `경쟁사 묶임 지수` + **1분 답변 조립기**(모노크롬 pill 9개 → 3문장 초안) + 인라인 2축 매트릭스 + `.ics` / A4 치트시트 / PNG / `?challenge=` 도전장 / `50문제+ 심화` 버튼.

### 2. 3턴 훈련 (모든 144개 브랜드)

| 턴 | 면접관 질문 | 답하면 공개되는 실제 데이터 | 출처 배지 |
| --- | --- | --- | --- |
| **1턴 · 경쟁사 차별화** | 「우리 회사 경쟁사, 어디라고 생각하세요?」 같은 카테고리 4곳 중 선택 | 실제 `co_top`(1위 동반 언급 경쟁사)을 **면접 차별화 답변 포인트**로 공개: `실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다 (SK하이닉스 × Samsung Electronics · 39건 동반 언급)…` + `동반 언급 답변 39건 · surfaces 8 · questions 4` + GenRank 원본 링크 | `GenRank 실측` |
| **2턴 · 핵심 사실 체크** (18개 프로필) | 실제 면접 핵심 사업 질문(Q1) | 핵심 사업 해설(공개 정보 기반) + **GenRank 실측 근거 3칸**: 이번 주 순위·점수(1위 · 160.1점) / 지난주 대비(▼ 3.3점) / 언급 지표(AI 6곳 중 6곳 · 46/144회) | `공개 정보 기반` + `GenRank 실측` |
| **2턴 · 시장 관심도 체크** (그 외 126개) | 이번 주 순위와 지난주 대비 변동 4지선다 | 실제 순위·변동 해설 + 실측 근거 3칸 | `GenRank 실측` |
| **3턴 · 실전 질문 답변** (18개 프로필) | 실제 면접 질문(Q4) | 공개 정보 기반 해설 + GenRank 원본 링크 | `공개 정보 기반` |
| **3턴 · 실전 질문 답변** (그 외 126개) | 같은 카테고리 8곳 중 순위가 높은 회사 수 4지선다 | 실제 상위 company 목록·순위 해설 | `GenRank 실측` |

### 3. 「내 면접 패스」 — 결과 화면

- **헤더**: `면접 패스 · INTERVIEW PASS` · 회사명 · `NO. 0249 · 2026-W52` · **모노크롬 상태 배지** `PASS 2 / 3`(3/3이면 `ALL PASS`). 기울어진 스탬프·펀칭선·상단 색 띠는 없앴습니다.
- **내 면접 준비도** `67%` · `2 / 3 완료` · 한 줄 총평.
- **독자 계산 인사이트 — 경쟁사 묶임 지수**: `61.9%` · `비교 집중형` · `함께 언급 39답변 ÷ 합집합 63답변 (50 + 52 − 39) = 61.9% · 4주 창 2026-11-29~2026-12-20` · `카테고리 중앙값 57.9% 대비 +4.0%p · 이 주제 8곳 중 공동 1위` · 조언 · **4주 흐름 성향** `안정형 · 최근 4주 점수 +3.4% · 변동폭 10.1%`.
- **포지션 매트릭스 (v13)**: 가로=경쟁사 묶임(0~100%), 세로=4주 변동폭(주제 최대값 기준) — `SK하이닉스` 점(61.9% · 10.1%)과 같은 주제 8곳 중앙값 점(57.9% · 18.0%)을 **순수 인라인 SVG** 한 장에 표시. 브랜드 페이지에는 같은 SVG가 **no-JS SSR**로 들어 있습니다.
- **면접 D-day 복습 4단계 (v13)**: `D-7 경쟁사 차별화 · D-3 답변 조립기 다듬기 · D-1 50문제+ 취약 복습 · 당일 A4 1장` — **`3단계 복습 일정 한 번에 .ics`** 버튼으로 4개 VEVENT를 한 파일로 받습니다(기존 `면접 복습 일정 .ics` 단일 일정 버튼도 그대로 유지).
- **1분 답변 조립기**: ① 강점 ② 차별화 포인트 ③ 직무 키워드 칩 3개를 탭하면 3문장 초안이 실시간으로 바뀌고 `localStorage` `drafts[qid]`에 저장됩니다.
- 이어서 3턴 결과 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · GenRank 실측 3칸 · 액션 바(도전장 · PNG · .ics · 치트시트 복사 · A4 1장 인쇄 · 틀린 턴 다시 보기 · 다음 회사 · 다시 훈련 · 심화 50문제+) · 면접 포인트 · 핵심 사업·키워드 · 경쟁사·언급 현황 · 내 면접 준비함 · 바로 이어서 할 일 · 치트시트 · 상세 데이터 표.

## 데이터가 먼저 찾아낸 의외의 패턴 3가지 (v13 — 144개 브랜드 전수)

`scripts/build_site.py`의 `compute_discoveries()`가 18개 주제 144개 브랜드의 **이미 계산된 경쟁사 묶임 지수(Jaccard)** 와 **4주 흐름(최근 5개 측정 주)** 만으로 결정적으로 찾습니다. 지어낸 값은 없고, 모든 카드는 `GenRank 원본 ↗` 링크와 함께 그 회사의 3분 훈련으로 바로 이어집니다.

| # | 규칙 (전수 계산) | 실제로 찾아낸 값 | 공식 (분자 ÷ 분모) | 면접 의미 |
| --- | --- | --- | --- | --- |
| **발견 01 · 의외의 경쟁사 고착도** | 카테고리 **3위 이내** 중 `(묶임 지수 − 카테고리 중앙값)` 최대 | **치지직** (라이브 스트리밍 1위) **82.5%** · 중앙값 39.4% 대비 **+43.1%p** · 경쟁사 **SOOP** | 함께 언급 **80** ÷ 합집합 **97** (94 + 83 − 80) = 82.5% | 지원자는 예상보다 훨씬 자주 ‘SOOP’과 비교 질문을 받습니다. 차별화 한 문장을 꼭 준비하세요. |
| **발견 02 · 의외의 독립 포지션** | 카테고리 **3위 이내** 중 `(묶임 지수 − 카테고리 중앙값)` 최소 | **애니타임 피트니스** (헬스장 3위) **28.7%** · 중앙값 47.6% 대비 **-18.9%p** · 경쟁사 스포애니 | 함께 언급 **27** ÷ 합집합 **94** (39 + 82 − 27) = 28.7% | 특정 경쟁사보다 산업 전반의 역할·성장성을 묻는 질문이 중심. 최근 4주 흐름 **+32.9%**(급상승형)도 함께 말하면 좋아요. |
| **발견 03 · 4주 변동폭 최대 vs 최저** | 144개 전체에서 `abs(4주 점수 변화율)` 최대 ↔ **같은 주제** 가장 잔잔한 브랜드 | **Microsoft Copilot (Microsoft 365용)** **+571.0%** (9.1 → 61.0점 · 4개 측정 주) · 변동폭 **152.7%** ↔ **ChatGPT +4.5%** · 변동폭 4.5% (안정형) | (61.0 − 9.1) ÷ 9.1 = **+571.0%** · 변동폭 (최대−최소)÷평균 = **152.7%** | 최근 4주간 언급 비중이 크게 바뀐 기업이라 최신 이슈·신제품 질문 대비가 유리해요. |

- **모바일**: 발견 카드 3장은 가로 스와이프 대신 **한 열 세로 스택**으로 조용히 쌓입니다(가로 넘침 0).
- **링크**: 각 카드에 `3분 훈련 시작 →`(해당 회사 1턴 훈련으로 바로 진입) · `GenRank 원본 ↗` · `회사 페이지`.
- **검증**: `verify_site.py`가 dist 스냅샷에서 144개를 **독립적으로 다시 계산**해 argmax/argmin과 공식 문자열이 홈 HTML과 일치하는지 확인합니다.

## 독자 계산 — 공식과 정직성 검증

**경쟁사 묶임 지수(%) = `shared ÷ (self + rival − shared) × 100`** (Jaccard 합집합 비율, 항상 0~100%)

- `shared` = GenRank `/categories/{key}/graph` 4주 창의 `edges[].answers` — 두 회사가 **함께** 언급된 답변 수 (SK하이닉스 × Samsung Electronics = 39).
- `self` = `nodes[].answers` — 이 회사를 언급한 4주 답변 수 (50), `rival` = 경쟁사를 언급한 4주 답변 수 (52).
- 합집합 = `self + rival − shared` = 63 → `39 / 63 = 61.9%`.
- **한 주 언급 수(`mentions_total`)는 분모로 쓰지 않았습니다.** 4주 창 edge 답변 ÷ 한 주 `mentions_total` 은 31개 브랜드에서 100%를 넘었습니다(최대 112.5%). 측정 창이 다르면 비율이 왜곡되므로, 같은 4주 그래프 응답 안의 답변 수끼리만 나눕니다.
- `co_top`이 없는 3개 브랜드(갤럭시탭 S10 FE · 샐러디 · 탕화쿵푸마라탕)는 값을 지어내지 않고 **`기록 없음`** 으로 둡니다. 포지션 매트릭스에서는 가로 위치를 표시하지 않습니다.
- 판정: **≥ 50% `비교 집중형`** (77개) · **< 50% `독립 인지도형`** (64개) · 없음 `기록 없음` (3개).
- **4주 흐름 성향**: 최근 5개 측정 주(4주 변화) 점수 변화율 ≥ +20% → `급상승형`(35개), 아니면서 변동폭 `(최대−최소)/평균` ≥ 15% → `변동형`(34개), 그 외 → `안정형`(75개).

실제 계산 코드 (`scripts/build_site.py` `enrich_with_graph()` 원문 발췌 — 빌드 때 `data/raw/{key}_graph.json` 캐시(없으면 `data/snapshot.json`의 `graph_answers`·`rival_answers`)만 읽고 0 API calls):

```python
        for b in cat["pool"]:
            node = nodes.get(b["id"])
            if node is not None and isinstance(node.get("answers"), (int, float)):
                b["graph_answers"] = int(node["answers"])
            if b.get("graph_answers") is None:
                raise SystemExit(f"missing graph_answers for {cat['key']} / {b['name']}: "
                                 f"data/raw graph is absent and snapshot has no graph_answers (run scripts/build_data.py)")
            ct = b.get("co_top")
            if ct and isinstance(ct.get("answers"), (int, float)):
                rn = by_name.get(ct.get("name"))
                if rn is not None and isinstance(rn.get("answers"), (int, float)):
                    ct["rival_answers"] = int(rn["answers"])
                rival_a = ct.get("rival_answers")
                shared = int(ct["answers"])
                self_a = int(b["graph_answers"])
                if isinstance(rival_a, (int, float)):
                    rival_a = int(rival_a)
                    union = self_a + rival_a - shared
                    if union > 0 and 0 <= shared <= min(self_a, rival_a):
                        pct = round(shared / union * 100.0, 1)
                        ct["lock"] = {"pct": pct, "shared": shared, "self": self_a, "rival": rival_a,
                                      "union": union, "window_from": win.get("from_week"),
                                      "window_to": win.get("to_week"), "weeks": win.get("weeks")}
                        lk_rows.append((b["id"], pct))
            b["momentum"] = momentum_of(b)
```

`scripts/build_site.py` v13 발견 계산 원문 (`compute_discoveries` — 144개 전수, 0 API calls):

```python
def _momentum_pts(brand: dict) -> list[dict]:
    hist = [h for h in (brand.get("history") or []) if isinstance(h.get("score"), (int, float))]
    return hist[-5:]


def compute_discoveries(snapshot: dict) -> list[dict]:
    rows: list[dict] = []
    for c in snapshot["categories"]:
        for b in c["pool"]:
            rows.append({"cat": c, "brand": b, "lk": (b.get("co_top") or {}).get("lock"),
                         "m": b.get("momentum") or {}})
    top3 = [r for r in rows if r["lk"] and r["brand"]["rank"] <= 3]
    if not top3:
        return []
    tight = max(top3, key=lambda r: (r["lk"]["delta"], -r["brand"]["rank"], r["brand"]["name"]))
    standalone = min(top3, key=lambda r: (r["lk"]["delta"], r["brand"]["rank"], r["brand"]["name"]))
    moving = [r for r in rows if r["m"].get("change_pct") is not None]
    swing = max(moving, key=lambda r: (abs(r["m"]["change_pct"]), -r["brand"]["rank"], r["brand"]["name"]))
    peers = [r for r in moving if r["cat"]["key"] == swing["cat"]["key"] and r["brand"]["id"] != swing["brand"]["id"]]
    steady = min(peers, key=lambda r: (r["m"]["range_pct"], abs(r["m"]["change_pct"]), r["brand"]["name"])) if peers else None

    def base(kind: str, r: dict) -> dict:
        b, c = r["brand"], r["cat"]
        return {"id": kind, "num": DISCOVERY_META[kind]["num"], "kicker": DISCOVERY_META[kind]["kicker"],
                "tag": DISCOVERY_META[kind]["tag"], "cat_key": c["key"], "cat_name": c["name"],
                "brand_id": b["id"], "brand_name": b["name"], "brand_slug": b.get("slug"),
                "rank": b["rank"], "score": round(float(b["score"]), 1), "gr_url": b["gr_url"]}

    lock_t = base("rival_lock", tight)
    lk = tight["lk"]
    lock_t.update({
        "pct": lk["pct"], "median": lk["median"], "delta": lk["delta"], "shared": lk["shared"],
        "self": lk["self"], "rival_answers": lk["rival"], "union": lk["union"],
        "rival": (tight["brand"].get("co_top") or {}).get("name"),
        "window_from": lk["window_from"], "window_to": lk["window_to"], "n": lk["n"],
        "lock_rank": lk["rank"], "lock_tied": bool(lk.get("tied")),
    })

    lock_s = base("standalone", standalone)
    lk2 = standalone["lk"]
    m2 = standalone["m"]
    lock_s.update({
        "pct": lk2["pct"], "median": lk2["median"], "delta": lk2["delta"], "shared": lk2["shared"],
        "self": lk2["self"], "rival_answers": lk2["rival"], "union": lk2["union"],
        "rival": (standalone["brand"].get("co_top") or {}).get("name"),
        "window_from": lk2["window_from"], "window_to": lk2["window_to"], "n": lk2["n"],
        "momentum_label": m2.get("label"), "change_pct": m2.get("change_pct"), "range_pct": m2.get("range_pct"),
    })

    mom = base("momentum", swing)
    ms = swing["m"]
    spts = _momentum_pts(swing["brand"])
    mom.update({
        "change_pct": ms["change_pct"], "range_pct": ms["range_pct"], "label": ms["label"],
        "points": ms["points"], "from_week": ms["from_week"], "to_week": ms["to_week"],
        "first_score": round(float(spts[0]["score"]), 1) if spts else None,
        "last_score": round(float(spts[-1]["score"]), 1) if spts else None,
    })
    if steady:
        sb = steady["brand"]
        sm = steady["m"]
        mom["compare"] = {"brand_id": sb["id"], "brand_name": sb["name"], "brand_slug": sb.get("slug"),
                           "rank": sb["rank"], "gr_url": sb["gr_url"], "change_pct": sm["change_pct"],
                           "range_pct": sm["range_pct"], "label": sm["label"], "points": sm["points"]}
    else:
        mom["compare"] = None
    return [lock_t, lock_s, mom]
```

`scripts/build_site.py` 포지션 매트릭스 SVG 원문 (브랜드 페이지 SSR · 결과 화면 JS와 같은 기하):

```python
def _pm_scale(cat: dict, brand: dict):
    lk = (brand.get("co_top") or {}).get("lock")
    mom = brand.get("momentum") or {}
    lmed = (cat.get("lock_stats") or {}).get("median")
    rmed = (cat.get("momentum_stats") or {}).get("range_median")
    rmax = (cat.get("momentum_stats") or {}).get("range_max") or 20.0
    y_max = max(20.0, float(-(-int(rmax * 1.15) // 10) * 10))  # ceil to 10, +15% headroom
    return lk, mom, lmed, rmed, y_max


# 2-axis mini matrix geometry (viewBox 340×214) — shared by SSR brand page & JS result
def position_matrix_svg(cat: dict, brand: dict, *, svg_id: str = "brand-position-svg") -> str:
    lk, mom, lmed, rmed, y_max = _pm_scale(cat, brand)
    X0, X1, Y0, Y1 = 54.0, 324.0, 26.0, 150.0

    def px(pct: float) -> float:
        return round(X0 + max(0.0, min(100.0, pct)) / 100.0 * (X1 - X0), 1)

    def py(rng: float) -> float:
        return round(Y1 - max(0.0, min(y_max, rng)) / y_max * (Y1 - Y0), 1)

    rng = mom.get("range_pct")
    pct_txt = f"{lk['pct']:.1f}%" if lk else "기록 없음"
    rng_txt = f"{rng:.1f}%" if rng is not None else "—"
    lmed_txt = f"{lmed:.1f}%" if lmed is not None else "—"
    rmed_txt = f"{rmed:.1f}%" if rmed is not None else "—"
    aria = (f"포지션 매트릭스 — {brand['name']}: 경쟁사 묶임 {pct_txt}, 카테고리 중앙값 {lmed_txt}; "
            f"4주 변동폭 {rng_txt}, 카테고리 중앙값 {rmed_txt}")
    parts = [
        f'<svg id="{esc(svg_id)}" class="pmsvg" viewBox="0 0 340 214" role="img" focusable="false" '
        f'aria-label="{esc(aria)}">'
    ]
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="14">↑ 4주 변동폭 (안정 ↔ 변동) · 최대 {y_max:.0f}%</text>')
    parts.append(f'<line class="pm__axis" x1="{X0}" y1="{Y1}" x2="{X1}" y2="{Y1}"/>')
    parts.append(f'<line class="pm__axis" x1="{X0}" y1="{Y1}" x2="{X0}" y2="{Y0}"/>')
    parts.append(f'<line class="pm__grid" x1="{px(50):.1f}" y1="{Y0}" x2="{px(50):.1f}" y2="{Y1}"/>')
    mx = px(lmed) if lmed is not None else None
    my = py(rmed) if rmed is not None else None
    if mx is not None:
        parts.append(f'<line class="pm__guide" x1="{mx}" y1="{Y0}" x2="{mx}" y2="{Y1}" stroke-dasharray="3 3"/>')
    if my is not None:
        parts.append(f'<line class="pm__guide" x1="{X0}" y1="{my}" x2="{X1}" y2="{my}" stroke-dasharray="3 3"/>')
    if mx is not None and my is not None:
        parts.append(f'<circle class="pm__median" cx="{mx}" cy="{my}" r="4.5"><title>카테고리 중앙값: 묶임 {lmed:.1f}% · 변동폭 {rmed:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label" x="{mx + 7:.1f}" y="{my - 6:.1f}">중앙값 {lmed:.1f}% · {rmed:.1f}%</text>')
    if lk and rng is not None:
        bx, by = px(lk["pct"]), py(rng)
        anchor = "end" if bx > 250 else "start"
        lx = bx - 9 if anchor == "end" else bx + 9
        parts.append(f'<circle class="pm__brand" cx="{bx}" cy="{by}" r="7"><title>{esc(brand["name"])}: 묶임 {lk["pct"]:.1f}% · 변동폭 {rng:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label pm__label--brand" text-anchor="{anchor}" x="{lx:.1f}" y="{by - 9:.1f}">{esc(brand["name"])}</text>')
    elif rng is not None:
        bx, by = px(50), py(rng)
        parts.append(f'<circle class="pm__brand pm__brand--open" cx="{bx}" cy="{by}" r="7"><title>{esc(brand["name"])}: 묶임 기록 없음 · 변동폭 {rng:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label pm__label--brand" x="{bx + 9:.1f}" y="{by - 9:.1f}">{esc(brand["name"])} · 묶임 기록 없음</text>')
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="168">← 경쟁사 묶임 낮음 · 독립 인지도형</text>')
    parts.append(f'<text class="pm__cap" x="{X1:.0f}" y="168" text-anchor="end">비교 집중형 · 높음 →</text>')
    pct_txt = f"{lk['pct']:.1f}%" if lk else "기록 없음"
    parts.append(f'<text class="pm__cap pm__cap--strong" x="{X0:.0f}" y="188">가로 묶임 {pct_txt} · 세로 변동폭 {rng_txt} (중앙값 {rmed_txt})</text>')
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="205">점 = 이 회사 · ○ = 같은 주제 8곳 중앙값 · 4주 창 {esc((lk or {}).get("window_from") or "2026-11-29")}~{esc((lk or {}).get("window_to") or "2026-12-20")}</text>')
    parts.append('</svg>')
    return "".join(parts)
```

## 오류·빈 상태 처리 (실제 코드 위치 — `src/app.js`)

모든 함수는 캐시된 스냅샷만 쓰고 새 API를 호출하지 않습니다(`fetch(`는 `PAGE.dataPath` 1곳뿐). v13은 **8초 `AbortController` 타임아웃 · 로딩 스켈레톤 · 오프라인 배너 · 다시 시도**를 갖췄습니다.

| # | 상황 | 전용 핸들러 (실제 위치) | 화면에 나타나는 것 | 동작·복구 | 검증 |
| --- | --- | --- | --- | --- | --- |
| 1 | **느린 응답 · 로딩 중** — 스냅샷 확인이 140ms 초과 / 딥링크 회사 탐색 중 | `showLoadingNotice()` · `showCompanyLoadingPanel(q)` | `#notice-root .notice--loading#snapshot-loading`(스피너 + `최신 스냅샷을 확인하는 중이에요…` + **`.skel__bar` 2줄 스켈레톤**) · `#picker-state.statepanel--loading` | 응답이 오면 자동으로 사라지고 훈련 시작 | Playwright: 0.9초 지연 서버에서 `#snapshot-loading .skel__bar` 2개 확인 → 응답 후 사라짐 · 캡처 `docs/screenshots/v13e-loading-state.png` |
| 2 | **8초 타임아웃** — 응답이 오지 않음 | `fetchJsonWithTimeout()`의 `setTimeout` + `ctrl.abort()` → `showSnapshotFailureNotice('응답이 8초 안에 오지 않았습니다.')` | `#offline-banner.notice--offline` **`최신 스냅샷 확인 실패 — 응답이 8초 안에 오지 않았습니다. 오프라인 상태예요. 화면에 들어 있는 2026-12-20 데이터로 면접은 그대로 진행됩니다.`** + `다시 시도` / `홈으로` | 내장 스냅샷으로 훈련·패스 그대로 동작. `다시 시도`로 재요청 | Playwright: fetch를 영원히 대기시켜 약 8초 뒤 배너 문구·`다시 시도` 확인 |
| 3 | **스냅샷 fetch 실패** — 네트워크 끊김·HTTP 오류(`code: 'http'`)·JSON 오류 | `showSnapshotFailureNotice(message)` · `showSnapshotFormatErrorNotice()` ← `checkSnapshot` | 같은 오프라인 배너 + `다시 시도` / `홈으로` | 네트워크 복구 후 `다시 시도` → 배너 사라짐. 면접은 내장 데이터로 계속 | Playwright: route abort → `.notice--offline` 문구 확인 → unroute + `다시 시도` → 배너 제거 · 캡처 `docs/screenshots/v13e-error-state.png` |
| 4 | **없는 회사 주소** `?company=unknown` | `showCompanyNotFoundPanel(q)` ← `openCompanyByQuery` | `#picker-state.statepanel--error` **`회사를 찾지 못했어요.`** + `다시 시도` / `홈으로` | 같은 주소 재조회 · 홈 복귀 | Playwright `?company=unknown` 통과 |
| 5 | **localStorage 불가** — 저장소 차단·용량 초과 | `showStorageDisabledPanel()` ← startup | `#storage-state.statepanel--error` **`저장 기능을 쓸 수 없어요.`** + `다시 시도` / `홈으로` | 재검사, 훈련·패스·PNG·답변 복사는 정상 동작 | Playwright: storage 차단 후 3 / 3 = 100% 리포트 확인 |
| 6 | **빈 상태** — 동반 언급 상대 0곳 / 1턴 동반 언급 기록 없음 / 묶임 지수 기록 없음 / 심화 피드백 잠금 / 미응답 주제 | `showEmptyRivalsBlock(block)` · `buildTurn1` fallback · `rivalLockInfo` none 분기 · `openDrillFeedback()` | `이번 주에는 뚜렷한 동반 언급 상대가 없어요.` · 동반 언급 1위 기록 없음 → 순위 이웃 기준 · `기록 없음`(3개 브랜드) · `최소 10문항에 답하면 최종 모의면접 피드백이 열려요 (현재 N/10).` · `미응답` | 다음 행동 버튼·순위 이웃 대체·잠금 해제 안내 | Playwright 샐러디 fallback · drill 10문항 잠금 해제 통과 |
| 7 | **payload 파싱 실패** — `#abd-page-data`가 비거나 깨진 경우 | 인라인 오류 블록(`#payload-state`) · startup catch(`#boot-state`) | `페이지 데이터를 읽지 못했어요.` / `앱을 시작하지 못했어요.` + `다시 시도` / `홈으로` | 새로고침·홈 이동 | 코드 경로 확인 |

### 핸들러 실제 코드 (원문 그대로 — `src/app.js`)

스냅샷 확인은 `var FETCH_TIMEOUT_MS = 8000;`로 시작합니다.

```js
  function fetchJsonWithTimeout(url, ms) {
    return new Promise(function (resolve, reject) {
      var ctrl = null, timer = null, done = false;
      function finish(fn, val) { if (done) return; done = true; if (timer) clearTimeout(timer); fn(val); }
      try {
        ctrl = ('AbortController' in window) ? new AbortController() : null;
        timer = setTimeout(function () {
          if (ctrl) { try { ctrl.abort(); } catch (e) {} }
          finish(reject, { code: 'timeout', message: '응답이 ' + Math.round(ms / 1000) + '초 안에 오지 않았습니다.' });
        }, ms);
        var opts = { cache: 'no-store' };
        if (ctrl) opts.signal = ctrl.signal;
        fetch(url, opts).then(function (res) {
          if (!res.ok) { finish(reject, { code: 'http', message: '서버가 ' + res.status + ' 응답을 보냈습니다.' }); return; }
          res.text().then(function (txt) {
            try { finish(resolve, JSON.parse(txt)); }
            catch (e) { finish(reject, { code: 'json', message: '스냅샷 파일을 읽지 못했습니다 (JSON 형식 오류).' }); }
          }, function () { finish(reject, { code: 'network', message: '응답을 읽는 중 연결이 끊겼습니다.' }); });
        }, function (err) {
          var aborted = err && (err.name === 'AbortError');
          if (!done) finish(reject, { code: aborted ? 'timeout' : 'network', message: aborted ? '응답이 ' + Math.round(ms / 1000) + '초 안에 오지 않았습니다.' : '네트워크에 연결하지 못했습니다.' });
        });
      } catch (e) {
        finish(reject, { code: 'unknown', message: '요청을 시작하지 못했습니다.' });
      }
    });
  }
  function fetchJsonWithTimeout(url, ms) {
    return new Promise(function (resolve, reject) {
      var ctrl = null, timer = null, done = false;
      function finish(fn, val) { if (done) return; done = true; if (timer) clearTimeout(timer); fn(val); }
      try {
        ctrl = ('AbortController' in window) ? new AbortController() : null;
        timer = setTimeout(function () {
          if (ctrl) { try { ctrl.abort(); } catch (e) {} }
          finish(reject, { code: 'timeout', message: '응답이 ' + Math.round(ms / 1000) + '초 안에 오지 않았습니다.' });
        }, ms);
        var opts = { cache: 'no-store' };
        if (ctrl) opts.signal = ctrl.signal;
        fetch(url, opts).then(function (res) {
          if (!res.ok) { finish(reject, { code: 'http', message: '서버가 ' + res.status + ' 응답을 보냈습니다.' }); return; }
          res.text().then(function (txt) {
            try { finish(resolve, JSON.parse(txt)); }
            catch (e) { finish(reject, { code: 'json', message: '스냅샷 파일을 읽지 못했습니다 (JSON 형식 오류).' }); }
          }, function () { finish(reject, { code: 'network', message: '응답을 읽는 중 연결이 끊겼습니다.' }); });
        }, function (err) {
          var aborted = err && (err.name === 'AbortError');
          if (!done) finish(reject, { code: aborted ? 'timeout' : 'network', message: aborted ? '응답이 ' + Math.round(ms / 1000) + '초 안에 오지 않았습니다.' : '네트워크에 연결하지 못했습니다.' });
        });
      } catch (e) {
        finish(reject, { code: 'unknown', message: '요청을 시작하지 못했습니다.' });
      }
    });
  }
```

```js
  function showLoadingNotice() {
    if (!noticeEl) return null;
    clear(noticeEl);
    var box = ce('div', 'notice notice--loading');
    box.id = 'snapshot-loading';
    box.setAttribute('role', 'status');
    box.appendChild(ce('span', 'spinner'));
    box.appendChild(ce('span', 'notice__text', '최신 스냅샷을 확인하는 중이에요…'));
    var sk = ce('div', 'skel');
    sk.appendChild(ce('span', 'skel__bar'));
    sk.appendChild(ce('span', 'skel__bar skel__bar--short'));
    box.appendChild(sk);
    noticeEl.appendChild(box);
    return box;
  }
```

```js
  function showSnapshotFailureNotice(message) {
    return showNotice('error', '최신 스냅샷 확인 실패 — ' + (message || '알 수 없는 오류') +
      ' 오프라인 상태예요. 화면에 들어 있는 ' + SNAP.weekStart + ' 데이터로 면접은 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ], 'notice--offline');
  }
  function showSnapshotFormatErrorNotice() {
    return showNotice('error', '스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. 이 화면은 들어 있는 ' + SNAP.weekStart + ' 데이터로 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ]);
  }
```

```js
  function showCompanyNotFoundPanel(q) {
    setPickerState({
      kind: 'error',
      title: '회사를 찾지 못했어요.',
      text: '‘' + q + '’에 해당하는 회사를 목록에서 찾지 못했습니다. 주소를 확인하거나 아래에서 회사를 다시 골라 주세요.',
      buttons: [
        { label: '다시 시도', id: 'picker-retry', onClick: function () { openCompanyByQuery(q); } },
        { label: '홈으로', id: 'picker-home', primary: true, onClick: goHomeAction }
      ]
    });
  }
```

```js
  function showStorageDisabledPanel() {
    var old = $('#storage-state');
    if (old) old.parentNode.removeChild(old);
    var host = pickerStateHost();
    var panel = ce('section', 'statepanel statepanel--error');
    panel.id = 'storage-state';
    panel.setAttribute('role', 'alert');
    var t = ce('div', 'statepanel__text');
    t.appendChild(ce('b', null, '저장 기능을 쓸 수 없어요.'));
    t.appendChild(document.createTextNode(' 이 브라우저에서는 localStorage가 꺼져 있어 오답 복습·내 면접 준비함·메모가 저장되지 않습니다. 면접 훈련·피드백 리포트·PNG 저장은 그대로 쓸 수 있어요.'));
    panel.appendChild(t);
    var btns = ce('div', 'statepanel__buttons');
    var retry = ce('button', 'btn btn--sm', '다시 시도');
    retry.type = 'button'; retry.id = 'storage-retry';
    retry.addEventListener('click', function () {
      STORE_OK = storageUsable();
      if (STORE_OK) {
        store = loadStore();
        var panelNow = $('#storage-state');
        if (panelNow) panelNow.parentNode.removeChild(panelNow);
        renderPrepHub();
        toast('저장 기능이 켜졌어요');
      } else {
        showStorageDisabledPanel();
      }
    });
    var home = ce('button', 'btn btn--sm btn--primary', '홈으로');
    home.type = 'button'; home.id = 'storage-home';
    home.addEventListener('click', goHomeAction);
    btns.appendChild(retry); btns.appendChild(home);
    panel.appendChild(btns);
    var hero = host.querySelector('.hero');
    var hub = host.querySelector('#prep-hub');
    if (hub) host.insertBefore(panel, hub);
    else host.insertBefore(panel, hero ? hero.nextSibling : host.firstChild);
  }
```

### D-day 4단계 `.ics` 실제 코드 (원문 그대로 — `src/app.js`)

```js
  function buildMilestonesIcs(cat, brand, examDate) {
    var exam = /^\d{4}-\d{2}-\d{2}$/.test(String(examDate || '')) ? examDate : chosenExamDate();
    var url = brandPageUrl(cat, brand);
    var mProf = (state.cat === cat && state.brand === brand && state.profile) ? state.profile : findProfile(cat, brand);
    var qid = mProf ? mProf.id : (brand.slug || brand.id);
    var rival = (brand.co_top && brand.co_top.name) ? brand.co_top.name : '경쟁사';
    var lk = rivalLockInfo(cat, brand);
    var draft = assembleAnswer(cat, brand, mProf, draftSelFor(qid)).join(' ');
    var plans = [
      { day: -7, hour: 19, min: 0, dur: 20, code: 'D-7', title: '경쟁사 차별화', desc: '1턴 경쟁사 차별화 답변 포인트 확인 + ‘' + rival + '’ 대비 차별점 한 문장 정리' },
      { day: -3, hour: 19, min: 0, dur: 20, code: 'D-3', title: '1분 답변 조립기 다듬기', desc: '1분 답변 조립기 3문장을 소리 내어 3번 말하고 칩 선택을 다듬기' },
      { day: -1, hour: 19, min: 0, dur: 40, code: 'D-1', title: '심화 50문제+ 취약 복습', desc: '심화 50문제+에서 틀린 취약 주제만 다시 풀고 예상 질문 3선 확인' },
      { day: 0, hour: 7, min: 30, dur: 20, code: '당일', title: 'A4 1장 치트시트', desc: '인쇄한 A4 1장 치트시트만 훑고 면접 입장' }
    ];
    var crlf = '\r\n';
    var stamp = icsUtcStamp(new Date());
    var evs = [];
    plans.forEach(function (pl) {
      var dateIso = addDaysIso(exam, pl.day);
      var when = icsKstBlock(dateIso, pl.hour, pl.min, pl.dur);
      var uid = 'interview-milestone-' + qid.replace(/[^a-zA-Z0-9_-]/g, '-') + '-' + pl.day + '-' + exam.replace(/-/g, '') + '@ahnhyojune1234.github.io';
      var lines = [
        '[면접 패스] ' + pl.code + ' ' + pl.title + ' — ' + brand.name,
        pl.desc,
        '기업: ' + brand.name + ' (' + cat.name + ' ' + brand.rank + '위 · 측정 주 ' + cat.week_start + ')',
        '경쟁사 묶임 지수: ' + (lk.has ? lk.pctTxt + '% (' + lk.typeLabel + ') · ‘' + lk.rivalName + '’' : '기록 없음'),
        '1분 답변 초안: ' + draft,
        '면접일: ' + exam + ' · 측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version + ' · 출처: GenRank.com',
        '회사 페이지: ' + url
      ];
      evs.push([
        'BEGIN:VEVENT',
        'UID:' + uid,
        'DTSTAMP:' + stamp,
        'DTSTART:' + icsUtcStamp(when.start),
        'DTEND:' + icsUtcStamp(when.end),
        foldIcsLine('SUMMARY:' + icsEscape('[면접 패스] ' + pl.code + ' ' + pl.title + ' — ' + brand.name)),
        foldIcsLine('DESCRIPTION:' + icsEscape(lines.join('\n'))),
        foldIcsLine('URL:' + icsEscape(url)),
        'SEQUENCE:0', 'STATUS:CONFIRMED', 'TRANSP:OPAQUE', 'END:VEVENT'
      ].join(crlf));
    });
    var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Interview Pass v13//KO', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
      .concat(evs).concat(['END:VCALENDAR']).join(crlf) + crlf;
    return { text: ics, exam: exam, count: plans.length, url: url, filename: 'interview-milestones_' + qid + '_' + exam + '.ics' };
  }
```

## 모바일 390×844 — 실제 CSS (`src/styles.css` 원문 발췌)

- 아래는 `src/styles.css`에서 **그대로 발췌한** v13-e E-ink 모바일 블록과 하단 탭 바 기본 규칙입니다.
- 홈 한 화면 유지(`#view-home`), 44~48px 터치 타깃(`.ehero__sub`, `.btn`, `.tabbar__btn`, `.company-row`, `.rec-actions .btn`, `.abchip`, `.mobilebar__btn`), 하단 고정 탭 바(`.tabbar`, 활성 탭 위 2px 잉크 선 `.tabbar__btn.is-active::before`), 훈련 화면의 떠 있는 진행 필(`.mobilebar` + `body.has-mobilebar`).

```css
/* ---------- bottom fixed tab bar (e-ink home bar) ---------- */
.tabbar {
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 80;
  display: grid; grid-template-columns: repeat(4, 1fr);
  height: calc(var(--tabbar-h) + env(safe-area-inset-bottom, 0px));
  padding-bottom: env(safe-area-inset-bottom, 0px);
  background: var(--bg); border-top: 1px solid var(--line);
}
.tabbar[hidden] { display: none !important; }
.tabbar__btn {
  position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 4px; min-height: 48px; padding: 6px 4px 4px; border: 0; background: transparent;
  color: var(--muted); font-size: 11.5px; font-weight: 600; letter-spacing: -0.01em; cursor: pointer;
}
.tabbar__btn svg { width: 23px; height: 23px; stroke: currentColor; fill: none; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.tabbar__btn.is-active { color: var(--ink); font-weight: 800; }
.tabbar__btn.is-active::before {
  content: ""; position: absolute; top: 0; left: 24%; right: 24%; height: 2px;
  border-radius: 2px; background: var(--ink);
}
.tabbar__btn:focus-visible { outline: 2px solid var(--ink); outline-offset: -3px; border-radius: 8px; }

/* ---------- flow views: calm paper panels, no shadows / stamps ---------- */
.receipt.receipt--pass { border-radius: 16px; background: var(--card); border: 1px solid var(--line); }
.receipt__stamp { width: 58px; height: 58px; border-radius: 10px; background: var(--ink); color: var(--bg); border: 0; transform: none; box-shadow: none; }
.receipt__stamp.is-perfect { background: var(--ink); color: var(--bg); border: 0; }
.receipt__kicker, .lockcard__kicker, .milesbox__kicker, .pmcard__kicker { color: var(--muted); }
.lockcard, .lockcard--focus, .lockcard--broad, .lockcard--none { background: var(--card); border: 1px solid var(--line); border-radius: 14px; }
.receipt--pass::before { display: none; }
.perf { display: none; }
.lockcard__num { color: var(--ink); }
.pmcard { background: var(--card); border: 1px solid var(--line); border-radius: 14px; }
.abuilder { background: var(--card); border: 1px solid var(--line); border-radius: 14px; }
.abdraft { background: var(--tile); border: 1px solid var(--line); border-radius: 12px; }
.query__ticket, .quiz__ticket { background: transparent; }

@media (min-width: 700px) {
  body[data-page="index"] { background: #eae8e1; }
  body[data-page="index"] .wrap.ewrap {
    padding: 26px 32px calc(var(--tabbar-h) + 40px);
    border-left: 1px solid #dedbd1; border-right: 1px solid #dedbd1;
  }
  body[data-page="index"] .tabbar {
    left: 50%; right: auto; transform: translateX(-50%);
    width: 620px; border-left: 1px solid var(--line); border-right: 1px solid var(--line);
  }
  body[data-page="index"] .topicpills { margin-inline: -32px; padding-inline: 32px; }
}

@media (max-width: 599px) {
  body[data-page="index"] .wrap.ewrap { padding: 10px 20px calc(var(--tabbar-h) + 24px + env(safe-area-inset-bottom, 0px)); }
  .statusbar { padding-top: 4px; font-size: 12px; }
  .ehero { padding: 10px 0 14px; }
  .ehero__dday { font-size: 88px; }
  .ehero__sub { margin-top: 6px; font-size: 15px; min-height: 44px; padding: 8px 6px; display: inline-flex; align-items: center; }
  .etiles { gap: 8px; }
  .etile { padding: 12px 4px 11px; min-height: 78px; border-radius: 12px; }
  .etile__num { font-size: 25px; }
  .etile__label { font-size: 11.5px; }
  .efocus { margin-top: 22px; }
  .efocus__label { margin-bottom: 10px; }
  .efocus__body { gap: 14px; }
  .efocus__cover { width: 88px; height: 120px; font-size: 27px; }
  .efocus__name { font-size: 19px; }
  .efocus__meta { font-size: 12.5px; }
  .pbar { margin-top: 10px; }
  .efocus__lines { margin-top: 9px; gap: 3px; font-size: 12.5px; }
  .efocus__cta { margin-top: 16px; min-height: 50px; }
  .pagehead { padding: 2px 2px 10px; }
  .pagehead h1 { font-size: 22px; }
  .topicpills { margin-inline: -20px; padding-inline: 20px; }
  .company-row { min-height: 58px; padding: 9px 2px; }
  .rec-actions .btn { min-height: 48px; }
  .tabbar__btn { font-size: 11px; }
  /* home view must read as ONE calm screen: hide overflow-y only on the home tab */
  #view-home { min-height: 0; }
}
```

훈련 화면의 떠 있는 진행 필도 같은 `@media (max-width: 599px)` 안에서 이렇게 동작합니다(원문 그대로):

```css
  .mobilebar {
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 90;
    display: flex; align-items: center; gap: 7px;
    padding: 9px 14px calc(9px + env(safe-area-inset-bottom, 0px));
    background: #f4f2ec; border-top: 1px solid var(--line);
    box-shadow: none;
  }
  .mobilebar[hidden] { display: none; }
```

Playwright(`390×844`, `is_mobile=True`)가 확인하는 것: 홈 한 화면(`#view-home` 하단 ≤ `#tabbar` 상단, `scrollHeight ≤ 844`, 가로 넘침 0), 3타일·집중 블록·CTA 모두 첫 화면 안, `.tabbar__btn` 4개·`#hero-dday-btn`·`#btn-focus-start` ≥ 44px, 날짜 입력 ≥ 48px, 회사 목록 행 ≥ 56px, `.abchip` 9개 ≥ 48px, `#mobile-next` ≥ 48px, 결과 화면 `.mobilebar__btn` 3개 ≥ 48px, 내 기록 버튼 `.ics`/치트시트/PNG ≥ 48px.

## 실제 결과물 — v13-e E-ink 면접 패스 PNG와 `.ics` 복습 일정

- **면접 패스 PNG** `downloads/v13e-card-1080x1350.png` — 실제 `면접 패스 PNG 저장`(`#btn-png`) 버튼으로 내려받은 1080×1350 Canvas 결과물: 종이 캔버스 `#F4F2EC` · 카드 `#FBF9F4`(헤어라인 `#D5D2C9`, 그림자 없음) · **모노크롬 잉크 배지 `PASS 2 / 3`** · `67%` · **경쟁사 묶임 지수 61.9%** 종이 패널(공식·중앙값·안정형) · **1분 자기소개 초안 3문장**(잉크 번호 배지) · 3턴 결과 · 핵심 키워드 3칩 · 보완 포인트 2줄 · `출처: GenRank.com`. 기울어진 스탬프·펀칭 노치·컬러 강조는 없앴습니다.
- **단일 `.ics` 샘플** `downloads/v13e-sample-review.ics` — 기존 `면접 복습 일정 .ics`(`#btn-ics`)로 내려받은 RFC 5545 단일 VEVENT 파일(면접 날짜 `2026-12-26` 07:30–08:00 KST, CRLF, 75옥텟 줄바꿈 접기, `PRODID:-//Interview Pass v13//KO`). 기존 호환을 그대로 유지합니다.
- **4단계 milestones `.ics` 샘플** `downloads/v13e-sample-milestones.ics` — **`3단계 복습 일정 한 번에 .ics`**(결과 화면 `#btn-ics-milestones`, 내 기록 탭 `#rec-btn-ics`)로 내려받은 **4 VEVENT** 파일입니다(면접일 `2026-12-26` 기준, KST, CRLF, 75옥텟 접기):

| VEVENT | SUMMARY | DTSTART (KST → UTC) |
| --- | --- | --- |
| D-7 | `[면접 패스] D-7 경쟁사 차별화 — SK하이닉스` | 2026-12-19 19:00 → `20261219T100000Z` |
| D-3 | `[면접 패스] D-3 1분 답변 조립기 다듬기 — SK하이닉스` | 2026-12-23 19:00 → `20261223T100000Z` |
| D-1 | `[면접 패스] D-1 심화 50문제+ 취약 복습 — SK하이닉스` | 2026-12-25 19:00 → `20261225T100000Z` |
| 당일 | `[면접 패스] 당일 A4 1장 치트시트 — SK하이닉스` | 2026-12-26 07:30 → `20261225T223000Z` |

각 VEVENT DESCRIPTION에는 기업·측정 주·경쟁사 묶임 지수·1분 답변 초안·회사 페이지 URL·`출처: GenRank.com`이 들어갑니다.

## 무엇이 실측이고 무엇이 참고용인가 (절대 섞지 않음)

| 구분 | 내용 | 출처 |
| --- | --- | --- |
| **GenRank 실측** | 이번 주 순위·점수(score), 지난주 대비 변동, 최근 5주 history, 동반 언급 경쟁사(`co_top`: answers·surfaces·questions)와 `co_pairs`, AI 6곳별 언급 횟수(`surfaces[]`), AI 6곳 중 언급한 곳 수, 최근 4주 추세, 2턴 비프로필 순위·변동, 3턴 비프로필 카테고리 내 위치, 4주 그래프 `nodes[].answers`·`edges[].answers` | GenRank.com API v2 · 측정 주 `2026-12-20` · 방법론 v7.2 · 그래프 4주 창 2026-11-29~2026-12-20 |
| **공개 정보 기반 참고** | 18개 프로필 회사의 핵심 사업·키워드·업종 요약, 2턴 핵심 사실(Q1), 3턴 실전 질문(Q4), 심화 「면접 핵심」의 Q1·Q4·업종·키워드·핵심 사업 설명 문항 | `src/company_profiles.json` (널리 알려진 공개 정보 기반 정리) |
| **자동 계산(스냅샷만 사용)** | 면접 준비도 %, **경쟁사 묶임 지수**(Jaccard 4주 동반 언급 비율) · 카테고리 중앙값·순위 · **비교 집중형/독립 인지도형** · **4주 흐름 성향**, **발견 3가지**(고착도·독립 포지션·변동폭 최대/최저), **포지션 매트릭스 좌표**, **1분 답변 초안 3문장**, 1분 답변 핵심 키워드 3개, 경쟁사 차별화 메모, 보완 포인트, 심화 문항·해설·주제별 정답률·취약 패턴 피드백·예상 질문 3선 | `data/snapshot.json` + `data/raw/*_graph.json` + `src/company_profiles.json` (새 API 호출 0회) |

- 점수(score)는 AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교합니다.
- 공개된 출처 도메인 목록은 결과 화면에 표시하지 않으며, 추천 빈도를 과장하는 표현을 쓰지 않습니다.

## 데이터·계산 방식

- **면접 준비도** = `round(3턴 중 정답 수 / 3 × 100)` → 0 / 33 / 67 / 100%. 저장 기록에는 `correct`, `syncPct`, `flags`, `picks`를 남겨 이전 도전과 비교합니다.
- **경쟁사 묶임 지수** = `round(shared / (self + rival − shared) × 100, 1)` — 위 4절 참고.
- **4주 흐름 성향** = 최근 5개 측정 주(4주 변화) 점수 `change_pct = (마지막 − 처음) / 처음 × 100`, `range_pct = (최대 − 최소) / 평균 × 100` → `급상승형`(`change >= 20.0`) / `변동형`(range ≥ 15%) / `안정형`.
- **발견 3가지** = `compute_discoveries()` — 위 「데이터가 먼저 찾아낸 의외의 패턴 3가지」 참고.
- **포지션 매트릭스** = x: 묶임 지수(0~100%), y: 4주 변동폭(0~`max(20, ceil(카테고리 최대 변동폭 × 1.15 / 10) × 10)`%). 중앙값 점 = `(카테고리 묶임 중앙값, 카테고리 변동폭 중앙값)`.
- **D-day 바** = `store.activity = { days: { 'YYYY-MM-DD': true }, lastPct, lastAt, examDate }` — 방문 시 오늘 날짜 기록, 연속 일수는 오늘(또는 어제)부터 거꾸로 연속된 날 수. `지난 방문 대비 준비도` = 최신 준비도 − 방문 시작 기준선(`lastPct`, 없으면 같은 회사 이전 도전 준비도).
- **1턴** = `brand.co_top`. `co_top`이 없는 3개 브랜드는 같은 카테고리 순위 이웃을 기준으로 쓰고 문장에 `동반 언급 기록 없음(0건)`이라고 밝힙니다.
- **2턴(프로필)** = `profile.q1` 4지선다 + `evidenceCells()` 3칸. **2턴(비프로필)** = 순위·변동 4지선다. **3턴(프로필)** = `profile.q4`, **3턴(비프로필)** = 같은 카테고리 8곳 중 순위가 높은 회사 수 4지선다.
- **심화 50문제+** = `buildDrill(cat, brand, profile)` — 언급 지표·경쟁사·카테고리 비교·주간 흐름·면접 핵심 5개 주제. 144개 브랜드 전수 66~74문항, 문항 텍스트 정규화 중복 제거, 선택지 중복 제거, 정답 1개.

## 사용한 GenRank API v2 경로 9개 (`scripts/build_data.py`)

| # | 경로 | 쓰임 |
| --- | --- | --- |
| 1 | `/api/v2/runs` | 측정 주·방법론 버전 확인 |
| 2 | `/api/v2/methodology` | 측정 방법론 메타 |
| 3 | `/api/v2/models` | AI 6곳(패널) 목록 |
| 4 | `/api/v2/categories` | 18개 주제 목록 |
| 5 | `/api/v2/categories/{key}/rankings` | 주제별 상위 8곳 순위·점수 |
| 6 | `/api/v2/categories/{key}/history` | 최근 5주 순위·점수 기록 |
| 7 | `/api/v2/categories/{key}/matrix` | 브랜드×AI 6곳 언급 횟수(`surfaces[]`) |
| 8 | `/api/v2/categories/{key}/graph` | 동반 언급(`co_top`, `co_pairs`) + 4주 노드/엣지 답변 수(묶임 지수) |
| 9 | `/api/v2/categories/{key}/questions` | 주제별 질문 원문·GenRank 링크 |

- 스냅샷은 `data/snapshot.json`에, 4주 그래프 원본은 `data/raw/{key}_graph.json`에 캐시되어 빌드(`scripts/build_site.py`)와 브라우저(`src/app.js`)는 **새 API 호출 0회**로 동작합니다. `build_site.py`가 `data/snapshot.json` + `data/raw/*_graph.json`으로 묶임 지수·흐름 성향·발견 3가지·포지션 매트릭스를 계산해 `dist/data/snapshot.json`과 각 페이지 payload에 넣습니다. `data/raw/`가 없는 CI에서도 스냅샷에 이관된 `graph_answers`·`rival_answers`로 같은 값이 재현됩니다.
- 주간 자동 갱신은 `.github/workflows/weekly-snapshot.yml`(매주 월요일 03:00 KST)에 있으며, `GENRANK_API_KEY` Actions 시크릿은 저장소 설정에서 직접 등록하면 됩니다(선택).

## 폴더·빌드·검증

```
src/app.js                  v13-e E-ink 4탭(홈·회사·발견·내 기록) · 3턴 훈련 · 경쟁사 묶임 지수 · 포지션 매트릭스 · 1분 답변 조립기 · milestones .ics · 8s timeout/offline · 심화 50문제+ (의존성 0)
src/styles.css              v13-e E-ink 토큰(#F4F2EC/#E2E0D8/#FBF9F4/#1F1F1D/#52514C/#66655F/#D5D2C9) + 4탭/홈/목록/기록 컴포넌트 + @media print (파랑·그림자·그라데이션 0)
src/company_profiles.json   18개 회사 프로필(공개 정보 기반: summary, keywords, q1, q4)
data/snapshot.json          GenRank.com API v2 주간 실측 캐시 (측정 주 2026-12-20)
data/raw/{key}_graph.json   GenRank.com /graph 4주 창 캐시 (묶임 지수 원자료 · gitignore, 스냅샷에 graph_answers·rival_answers로도 이관)
scripts/build_data.py       API v2 → snapshot.json (9개 경로)
scripts/build_site.py       163개 정적 HTML + 묶임 지수/흐름/발견 3가지/포지션 매트릭스 계산 + sitemap/robots/404 + OG 이미지
scripts/verify_site.py      정적 검증 (163페이지·링크·README 코드 스니펫·자산·대비·키 노출 0·이전 프레임 0·묶임 지수 범위·발견 재계산)
scripts/test_playwright.py  브라우저 검증 (D-day 바·발견 카드·매트릭스·milestones .ics·8s 타임아웃·오프라인·모바일 390×844)
scripts/screenshots.py      v13-e 스크린샷 재생성 (docs/screenshots/v13e-*.png · downloads/v13e-*.png)
docs/screenshots/v13e-*.png  v13 화면 캡처 17장
```

```bash
python3 scripts/build_site.py      # dist/ 빌드 (163 pages)
python3 scripts/verify_site.py     # 정적 검증 (111 checks)
python3 scripts/test_playwright.py # 브라우저 검증 (276 checks)
python3 scripts/screenshots.py     # v13-e 스크린샷 재생성
python3 -m http.server 8000 -d dist
```

## 이전 버전 기록 (v4 → v13)

- **v4** — 회사 선택 → 4문제 면접 퀴즈 → 면접 전날 요약 카드로 노선 전환.
- **v5** — 「데이터로 찾은 면접 포인트」 · `localStorage` 「내 면접 준비함」 · 오답 복습 · 오류/로딩 상태.
- **v6** — AI 6곳 언급 분포 + 최근 4주 스파크라인 · WCAG AA 대비 · 모바일 2단 비교 막대.
- **v7** — 144개 브랜드 개별 정적 페이지(총 163 URL) · no-JS SSR 실측 요약 · 브랜드 페이지 자동 시작.
- **v8** — `.ics` 복습 일정 · A4 1장 치트시트 · 랜덤 질문 버튼 · 3분 리허설 코스.
- **v9** — 홈 첫 뷰포트 6카드 · 결과 3칸 실측 요약 · 오류·빈 상태 전용 핸들러.
- **v10** — 3턴 데이터 퀴즈 + 결과 카드 + `?challenge=` 도전장 + PNG 카드 + 선택 모드 「심화 50문제+ → 최종 모의면접 피드백」.
- **v11** — 표현을 면접 훈련·피드백 중심으로 재정리.
- **v12** — 「면접 패스 (Interview Pass)」 티켓 디자인 + 독자 계산 경쟁사 묶임 지수(Jaccard, 141개 브랜드, 0~100% 검증) · 4주 흐름 성향 + 1분 답변 조립기(3칩 → 3문장) + 수험표형 PNG 1080×1350 + 모바일 고정 하단 필·48px 터치 타깃.
- **v13** — (초안) 클린 심플 UI 시도(코발트 `#2563EB`) — 사용자 피드백 "그래도 ui가 좀 어지러워. 위 사진처럼 단순이 봐도 뭔지 탁 알고 기능이 간단한게 제일 좋거든"으로 v13-e로 대체.
- **v13-e** — **E-ink 리더 극단 심플 리디자인**: 사용자 사진의 종이 모노크롬(`#F4F2EC`/`#E2E0D8`/`#1F1F1D`) · **4탭 하단 바(홈·회사·발견·내 기록)** · 한 화면 홈(거대 D-day + 3타일 + 집중 블록) · 144개 브랜드 검색/주제 목록 · 발견+매트릭스 · 내 기록 허브(4 VEVENT `.ics`·초안·치트시트·PNG). v13 기능(발견 3가지·매트릭스·8초 타임아웃·오프라인 재시도)은 그대로 유지.
- (이전) **v13 클린 심플 UI 시도**(Toss·Stripe·Linear·Wise 원칙: `#F7F8FA` 캔버스 · 흰 카드 · `#EAECEF` 헤어라인 · 단일 `#2563EB` · 16~20px 라운드 · `tabular-nums` · 떠 있는 모바일 CTA 필) + **첫 화면 D-day 바**(첫 방문 날짜 선택 → D-day+오늘 할 일 1개, 재방문 D-X·복습 오답·지난 방문 대비 준비도 ±%p·연속 N일·오늘의 1분 복습) + **D-day 4단계 복습·4 VEVENT `.ics`** + **144개 전수 발견 3가지**(치지직 82.5% +43.1%p · 애니타임 28.7% -18.9%p · Copilot +571.0% vs ChatGPT +4.5%) + **2축 포지션 매트릭스 SVG** + **8초 타임아웃·로딩 스켈레톤·오프라인 배너**.

## AI 도구 사용 고지

기획·회사 선정·3턴 구성·심화 50문제+의 방향·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했고, 코드 작성·빌드·테스트·UI 구성은 Pickle AI 어시스턴트의 도움을 받았습니다. 외부 코드·이미지·음악은 사용하지 않았습니다.

## 알려진 한계 / 다음 단계

- 심화 50문제+의 모든 문항은 캐시된 스냅샷(측정 주 2026-12-20)과 18개 프로필에서 자동 생성되므로, 스냅샷이 바뀌면 문항 ID 순서와 정답 수가 달라질 수 있습니다(저장된 답안은 같은 ID가 있을 때만 이어집니다).
- 경쟁사 묶임 지수는 4주 그래프의 답변 수 비율(Jaccard)이라 100%에 가까운 브랜드(예: KT × LG유플러스 100%)는 두 회사가 거의 항상 함께 불린다는 뜻입니다. 품질·순위 지표가 아닙니다.
- Microsoft Copilot의 4주 변화율(+571.0%)은 스냅샷에 점수가 기록된 4개 측정 주(2026-11-29→2026-12-20) 기준입니다.
- v13-e는 로컬 빌드·검증·스크린샷을 마치고 사용자 확인을 받아 GitHub Pages에 배포했습니다. 라이브 서비스에서 바로 확인할 수 있습니다.
- `GENRANK_API_KEY` Actions 시크릿 수동 등록은 선택 사항이며, 등록 전에는 `scripts/build_data.py`를 로컬에서 실행해 스냅샷을 갱신합니다.
- 시연 영상은 제출된 공개 YouTube 링크(`https://www.youtube.com/watch?v=KRg3mDh5N9g`)를 유지하며, 문구·디자인 이전 빌드 화면이 담겨 있습니다. v13 화면은 로컬 `dist/` 화면과 커밋에서 확인할 수 있습니다.
