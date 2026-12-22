# 면접 전날, 3분 실전 훈련 — AI 면접 퀴즈 (v11)

> **한 줄 정의** — 회사를 고르면 **핵심 3턴 훈련**(① 경쟁사 차별화 → ② 시장 관심도·핵심 사실 → ③ 실전 질문 답변)이 바로 시작되고, 답하면 **면접 준비도 % · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트**가 담긴 **「내 면접 피드백 리포트」** 와 **D-day 복습 일정(.ics)** 을 돌려받는 3분 면접 훈련. 회사 화면과 리포트에서 **선택형 「심화 50문제+ → 최종 모의면접 피드백」** 으로 더 깊이 연습할 수 있습니다. **163개 정적 URL**(홈 1 + 주제 18 + 브랜드 144), 빌드·브라우저 API 호출 0회.
>
> **공모전 작품명** — `면접 전날, 우리 회사 3분 훈련 — AI 면접 퀴즈` · GenRank.com 개발·영상 공모전 2027 개발 트랙 · 참가 번호 0249 · 안효준
>
> **라이브 서비스** — https://ahnhyojune1234.github.io/ai-blind-draft/ (GitHub Pages) · **저장소** — https://github.com/ahnhyojune1234/ai-blind-draft
>
> **실행 방법** — `python3 -m http.server 8000 -d dist` (빌드 `python3 scripts/build_site.py` · 정적 검증 `python3 scripts/verify_site.py` · 브라우저 검증 `python3 scripts/test_playwright.py` · 스크린샷 `python3 scripts/screenshots.py`)
>
> **실제 호출 API 경로 9개** (`scripts/build_data.py`, 모두 GET, 키는 환경변수만) — `/api/v2/runs` · `/api/v2/methodology` · `/api/v2/models` · `/api/v2/categories` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/history` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/graph` · `/api/v2/categories/{key}/questions` (문서 https://www.genrank.com/api/v2/docs.md)
>
> **v11 새 기능** — ① 이전 데이터 비교 프레임을 걷어내고 **면접 훈련·피드백** 중심으로 전면 재정리: 홈 「면접 전날, 3분 실전 훈련 — 회사를 고르면 핵심 3턴 훈련 → 나만의 1분 답변 피드백 → D-day 복습 일정(.ics)까지」 + 6개 회사 카드 첫 뷰포트 즉시 노출 ② 3턴 훈련: 1턴 실제 `co_top` 동반 언급을 **면접 차별화 답변 포인트**로 공개 · 2턴 핵심 사업(Q1) 또는 GenRank 실측 순위·변동 + **실측 근거 3칸** · 3턴 실전 질문(Q4) 또는 같은 카테고리 내 위치 ③ **「내 면접 피드백 리포트」**: 면접 준비도 % · `X/3 완료` · **1분 답변 핵심 키워드 3개** · **경쟁사 차별화 메모** · **보완 포인트** · GenRank 실측 3칸 ④ `?challenge={slug}&sync={pct}&turns={correct}` 친구 도전장(훈련 점수) ⑤ **피드백 카드 PNG(1080×1350)** ⑥ **선택형 「심화 50문제+ → 최종 모의면접 피드백」** (회사마다 66~74문항, 5개 주제, 첫 주제 **언급 지표**) ⑦ `.ics` 면접 복습 일정 · A4 1장 치트시트 · `localStorage` 내 면접 준비함 유지
>
> **데이터·주간 갱신** — 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** · `.github/workflows/weekly-snapshot.yml` **매주 월요일 03:00 KST** 자동 갱신 · 빌드·브라우저 API 호출 0회

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 지원할 회사를 고르면 **3턴 실전 훈련**이 바로 시작됩니다. 1턴 「우리 회사 경쟁사, 어디라고 생각하세요?」 → 실제 `co_top` 동반 언급을 **면접 차별화 답변 포인트**로 공개(*"실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다… 이 회사와 차별점을 1분 답변에 넣어 보세요."*), 2턴 **시장 관심도·핵심 사실 체크** — 18개 프로필 회사는 핵심 사업(Q1, 공개 정보 기반) + GenRank 실측 근거 3칸, 그 외 회사는 이번 주 순위·지난주 대비 변동(실측), 3턴 **실전 질문 답변 체크** — 18개 프로필은 실제 면접 질문(Q4), 그 외 회사는 같은 카테고리 내 위치(GenRank 실측). 결과는 **면접 준비도 % · X/3 완료 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · GenRank 실측 3칸**이 담긴 「내 면접 피드백 리포트」이며, **친구에게 도전장 보내기**(`?challenge=` 링크) · **피드백 카드 PNG(1080×1350)** · `.ics` 면접 복습 일정 · A4 1장 치트시트 · `localStorage` 「내 면접 준비함」으로 이어집니다. 회사 화면과 리포트의 **「선택형 심화 50문제+ → 최종 피드백」** 버튼으로 선택 심화 연습도 할 수 있습니다(기본 3턴은 잠그지 않음). 18개 주제 × 8곳 = **144개 브랜드가 각자 별도 정적 페이지(`/c/{주제}/{브랜드}/`)** 를 갖습니다. |
| **해결하는 문제** | 면접 전날 “이 회사가 무엇을 하고, 누구와 비교되며, 1분 답변에 무엇을 넣어야 하는지”를 한 번에 정리하기 어렵습니다. GenRank.com의 실제 언급 데이터와 공개 정보를 **3턴 훈련 → 피드백 리포트 → D-day 복습(.ics·치트시트)** 루틴으로 바꿔, 3분 만에 1분 답변의 뼈대(핵심 키워드·경쟁사 차별점·보완 포인트)를 만들게 합니다. |
| **GenRank 데이터의 새 쓰임** | GenRank.com API v2 주간 실측(언급 순위·점수·지난주 대비 변동·최근 5주 기록·동반 언급 경쟁사의 답변/surfaces/questions·AI 6곳별 언급 횟수)을 ① 1턴의 **경쟁사 차별화 답변 포인트**와 GenRank 원본 링크 ② 2턴의 **GenRank 실측 근거 3칸**(순위·점수 / 지난주 대비 / 언급 지표) ③ 피드백 리포트의 **보완 포인트·실측 3칸** ④ **심화 50문제+**의 문항·해설·취약 패턴 피드백·모의면접 예상 질문 3선 ⑤ **144개 브랜드 개별 정적 페이지**의 SSR 실측 요약 ⑥ `.ics` 일정 DESCRIPTION으로 변환합니다. 이미 받아 둔 스냅샷(`data/snapshot.json`)만 쓰고 브라우저·빌드 시 API 호출은 0회입니다. |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{brand_slug}/index.html`, 안전한 ASCII 슬러그 — SK하이닉스는 `sk-hynix`). `sitemap.xml`에 **163개 URL** 전부 수록. |
| **라이브 서비스** | **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages, `/ai-blind-draft/` 하위 경로) |
| **데이터 기준일** | GenRank.com 주간 스냅샷 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** |
| **v11 새 파일** | `docs/screenshots/v11-home-desktop.png` · `v11-home-mobile.png` · `v11-turn1-desktop.png` · `v11-turn2-evidence-desktop.png` · `v11-result-desktop.png` · `v11-result-mobile.png` · `v11-card-1080x1350.png` · `v11-drill50-feedback-mobile.png` · `v11-error-state.png` · `v11-brand-sk-hynix-noscript.png` · 다운로드 사본 `downloads/v11-*.png` · `downloads/v11-sample-review.ics` |
| **검증** | `scripts/verify_site.py` 정적 검증(84/84 통과) · `scripts/test_playwright.py` 브라우저 검증(198/198 통과) · API 키 노출 0건 · 이전 프레임 문구 0건 · 144개 브랜드 전수 심화 문항 생성 검사(66~74문항, 중복 0, 단일 정답) |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·3턴 구성·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v11 스크린샷 갤러리

실제 v11 빌드(`dist/`)를 데스크톱 `1280×800`, 모바일 `390×844`로 캡처한 화면입니다. `scripts/screenshots.py`가 매번 새로 만듭니다.

| 홈 `1280×800` — 면접 전날, 3분 실전 훈련 · 핵심 3턴 훈련 → 1분 답변 피드백 → D-day 복습(.ics) · 회사 카드 6곳 | 2턴 핵심 사실 체크 `1280×800` — 핵심 사업 Q1 + GenRank 실측 근거 3칸 (1위·160.1점 / ▼ 3.3점 / AI 6곳 중 6곳·46/144회) |
| --- | --- |
| ![v11 홈 데스크톱](docs/screenshots/v11-home-desktop.png) | ![v11 2턴 핵심 사실 체크](docs/screenshots/v11-turn2-evidence-desktop.png) |

| 내 면접 피드백 리포트 `1280×800` — 면접 준비도 67% · 2/3 완료 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 | 모바일 리포트 `390×844` — 면접 준비도·3턴 결과·핵심 키워드 |
| --- | --- |
| ![v11 피드백 리포트 데스크톱](docs/screenshots/v11-result-desktop.png) | ![v11 모바일 리포트](docs/screenshots/v11-result-mobile.png) |

| 모바일 홈 `390×844` — 2열 회사 카드 6곳 · 1줄 안내 | 심화 50문제+ 최종 피드백 `390×844` — 12/68 완료 · 주제별 정답률 · 취약 패턴 피드백 · 예상 질문 3선 |
| --- | --- |
| ![v11 모바일 홈](docs/screenshots/v11-home-mobile.png) | ![v11 심화 50문제+ 피드백 모바일](docs/screenshots/v11-drill50-feedback-mobile.png) |

| 저장용 피드백 카드 PNG `1080×1350` | 오류 화면 `?company=unknown` `1280×800` | 브랜드 페이지 no-JS SSR `1280×800` |
| --- | --- | --- |
| ![v11 피드백 카드 PNG 1080×1350](docs/screenshots/v11-card-1080x1350.png) | ![v11 오류 화면](docs/screenshots/v11-error-state.png) | ![v11 브랜드 페이지 no-JS](docs/screenshots/v11-brand-sk-hynix-noscript.png) |

다운로드 사본: `downloads/v11-home-desktop.png`, `v11-home-mobile.png`, `v11-turn2-evidence-desktop.png`, `v11-result-desktop.png`, `v11-result-mobile.png`, `v11-card-1080x1350.png`, `v11-drill50-feedback-mobile.png`, `v11-error-state.png`, `v11-sample-review.ics`.

## v11 체험 구조 — 「면접 전날, 3분 실전 훈련」

### 1. 홈 화면 (3분이면 피드백 리포트까지)

- 제목 `면접 전날, 3분 실전 훈련` / 부제 `회사를 고르면 핵심 3턴 훈련 → 나만의 1분 답변 피드백 → D-day 복습 일정(.ics)까지`.
- 첫 뷰포트에 **회사 카드 6곳**(`SK하이닉스`, `애플`, `Samsung Electronics`, `엔비디아`, `아마존`, `알파벳`) + `기업 6 / AI·테크 12 / 전체 18개 주제 ↓` 탭. 카드를 누르면 **바로 1턴 훈련 질문**이 열립니다(카드 버튼 `3분 훈련 시작 →`).
- 카드 아래 한 줄 안내(`#interview-intro`): `회사를 고르면 핵심 3턴 훈련이 바로 시작돼요 — ① 경쟁사 차별화 ② 시장 관심도·핵심 사실 ③ 실전 질문 답변. 마치면 내 면접 피드백 리포트(면접 준비도 % · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트)와 D-day 복습 일정(.ics)을 받아요. 심화 50문제+는 회사를 고른 뒤 선택할 수 있어요.` + `랜덤 회사로 3분 훈련 →` 버튼.
- 대시보드·순위표 없이, 회사 선택과 3턴 훈련이 첫 화면의 전부입니다.

### 2. 3턴 실전 훈련 (모든 144개 브랜드)

| 턴 | 면접관 질문 | 답하면 공개되는 실제 데이터 | 출처 배지 |
| --- | --- | --- | --- |
| **1턴 · 경쟁사 차별화** | 「우리 회사 경쟁사, 어디라고 생각하세요?」 같은 카테고리 4곳 중 선택 | 실제 `co_top`(1위 동반 언급 경쟁사)을 **면접 차별화 답변 포인트**로 공개: `실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다 (SK하이닉스 × Samsung Electronics · 39건 동반 언급). 이 회사와 차별점을 1분 답변에 넣어 보세요.` + `동반 언급 답변 39건 · surfaces 8 · questions 4` + GenRank 원본 링크 | `GenRank 실측` |
| **2턴 · 핵심 사실 체크** (18개 프로필) | 실제 면접 핵심 사업 질문(Q1) — 예: `SK하이닉스의 핵심 주력 사업으로 가장 알맞은 것은?` | 핵심 사업 해설(공개 정보 기반) + **GenRank 실측 근거 3칸**: 이번 주 순위·점수(1위 · 160.1점) / 지난주 대비(▼ 3.3점) / 언급 지표(AI 6곳 중 6곳 · 46/144회) | `공개 정보 기반` + `GenRank 실측` |
| **2턴 · 시장 관심도 체크** (그 외 126개) | `시장 관심도 체크 — 이번 주 {회사}의 GenRank 순위와 지난주 대비 변동은?` 4지선다 | 실제 순위·변동 해설 + **GenRank 실측 근거 3칸** | `GenRank 실측` |
| **3턴 · 실전 질문 답변** (18개 프로필) | 실제 면접 질문(Q4) — 예: `면접관이 ‘SK하이닉스와 Samsung Electronics의 가장 큰 차이점은?’이라고 묻는다면…` | 공개 정보 기반 해설 + GenRank 원본 링크 | `공개 정보 기반` |
| **3턴 · 실전 질문 답변** (그 외 126개) | `면접 준비 체크 — 같은 카테고리 8곳 중 ‘{회사}’({rank}위)보다 순위가 높은 회사는 모두 몇 곳?` | 실제 상위 company 목록·순위 해설(GenRank 실측) | `GenRank 실측` |

**동점·0회·기록 없음도 솔직하게 처리합니다.**

- 이번 주 동반 언급 1위 기록이 없는 3개 브랜드(갤럭시탭 S10 FE·샐러디·탕화쿵푸마라탕)는 `동반 언급 1위 기록은 없지만, 같은 카테고리 순위 이웃은 ‘…’이에요`로 솔직하게 안내합니다.
- 표면 언급이 0회인 AI가 있어도(예: 알파벳 네이버 AI 브리핑 0/24) 근거 3칸에는 `AI 6곳 중 5곳 · 29/144회`처럼 언급된 곳 수와 답변 수를 그대로 적습니다.
- 카테고리 풀에 담배 브랜드가 섞여 있어도 선택지·순위 설명에서 자동 제외합니다.

### 3. 내 면접 피드백 리포트 (결과 화면)

- **면접 준비도 %** — 3턴 정답 수를 `0 / 33 / 67 / 100%`로 계산하고 `2 / 3 완료`·한 줄 총평을 함께 보여 줍니다.
- **1분 답변 핵심 키워드 3개** — 18개 프로필은 회사별 핵심 키워드(예: `D램 · HBM · 낸드`), 그 외 회사는 `{카테고리} · {1위 경쟁사} · 이번 주 {rank}위` 조합.
- **경쟁사 차별화 메모 (GenRank 실측)** — `실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다 (동반 언급 답변 39건). 이 회사와 차별점을 1분 답변에 넣어 보세요.` + `동반 언급 답변 39건 · surfaces 8 · questions 4 · 점수 차 33.0점(26.0%) 앞섬` + `면접 답변 포인트: …` + `GenRank 원본 ↗` 링크.
- **보완 포인트** — 틀린 턴별 정답 안내 + `시장 관심도 한 줄`(이번 주 rank·score·변동) + `언급 지표 한 줄`(AI 6곳 중 몇 곳·몇/몇 회) + 핵심 사업 한 줄.
- **GenRank 실측 요약 3칸** — 이번 주 순위·점수 / 1위 경쟁사·동반 언급 / 지난주 대비 변동.
- 액션 바: **친구에게 도전장 보내기** · **피드백 카드 PNG 저장(1080×1350)** · `.ics` 면접 복습 일정 · 치트시트 복사 · **A4 1장 치트시트 인쇄** · 틀린 턴 다시 보기 · 다음 회사 3분 훈련 보기 · 다시 훈련 보기 · **선택형 심화 50문제+ → 최종 피드백**.
- 아래에 「이 회사 훈련 근거 — 면접 포인트」(비교 막대 · AI 6곳 언급 분포 · 최근 4주 스파크라인), 「핵심 사업·키워드」, 「함께 언급되는 경쟁사 / 이번 주 GenRank 언급 현황」, 「내 면접 준비함」, 「바로 이어서 할 일」, 「면접 전날 1장 치트시트」, 상세 데이터 표가 이어집니다.

### 4. 친구에게 도전장 보내기 (`?challenge=`)

- 리포트의 `친구에게 도전장 보내기`(`#btn-challenge`)를 누르면 아래 형식의 링크를 복사합니다.
  `https://ahnhyojune1234.github.io/ai-blind-draft/?company=sk-hynix&challenge=sk-hynix&sync=67&turns=2` (브랜드 페이지에서는 `…/c/orgs-companies/sk-hynix/?challenge=sk-hynix&sync=67&turns=2`).
- 링크를 열면 상단에 **도전장 배너**(`#challenge-banner`)가 떠서 `친구의 훈련 점수 67% (2/3 완료) · SK하이닉스 — 같은 회사 3분 훈련에 도전해 보세요!`를 보여 주고, 같은 회사의 1턴이 바로 시작됩니다. 3턴을 마치면 리포트에 `도전장 결과 · 친구 67% vs 나 100% — 내가 이겼어요!`가 붙습니다.

### 5. 선택 모드 — 심화 50문제+ → 최종 모의면접 피드백

기본 3턴 훈련은 그대로 즉시 시작되고, **심화 50문제+는 선택 버튼**으로만 들어갑니다(회사 화면의 `심화 50문제+ 연습 (선택) →`, 리포트의 `선택형 심화 50문제+ → 최종 피드백`, 브랜드 페이지 hero의 `심화 50문제+ 연습 (선택)`).

- **문항 은행**: `src/app.js`의 `buildDrill(cat, brand, profile)`이 캐시된 스냅샷과 프로필에서 **결정적으로** 생성합니다. 설계한 회사별 문항 수는 **66~74문항**(144개 브랜드 전수 검사, 중복 문항 0, 선택지 중복 0, 정답 1개). 지어낸 회사 상식은 넣지 않습니다.
- **5개 주제**: `언급 지표`(AI 6곳 1:1 언급 횟수 15쌍 + 최다/최소/0회/합계/횟수) · `경쟁사`(`co_top` 이름·답변·surfaces·questions·점수 차 + `co_pairs` 동반 언급) · `카테고리 비교`(같은 카테고리 7곳과 순위·점수·언급 합계·언급 AI 수 + 1위/상위 개수) · `주간 흐름`(측정 주 전환별 순위 변화 · 최고 순위 · 최고 점수 주 · 점수 변화 · 격차 · 지난주 순위) · `면접 핵심`(18개 프로필은 Q1·Q4·업종·키워드·핵심 사업 설명 / 그 외 회사는 순위·점수·언급 AI 수·언급 횟수·소개 문장).
- **출처 배지**: 모든 문항에 `GenRank 실측` 또는 `공개 정보 기반` 배지(`#drill-source-badge`)가 붙습니다.
- **진행**: 상단 `문항 1 / 68` 카운터, 5개 주제 칩, 진행률 바, `← 이전`, `다음 문항`, `문항 이동` 선택(`#drill-jump`), `나가기 (진행 저장)`. 답안은 `localStorage`의 `drills[qid]`에 저장돼 새로고침·재방문 시 **첫 미응답 문항부터 이어서** 풀립니다.
- **최종 피드백**: `바로 최종 모의면접 피드백 보기 →`는 **최소 10문항**부터 열립니다(그 전에는 `최소 10문항에 답하면 최종 모의면접 피드백이 열려요 … (현재 N/10)` 안내). 10문항 이상이면 언제든 열 수 있고, 전부 풀면 100% 기준 리포트가 됩니다.
  - 큰 정답률 배지 + `N / 68문항 완료 · 정답 K개 · 정답률 P%`
  - **주제별 정답률 막대 5개**(`#drill-topic-bars`) + `가장 강한 영역 / 가장 약한 영역`
  - **취약 패턴 기반 모의면접 피드백**(`#drill-analysis`) — 예: `언급 지표 문항 정답률이 67%예요. ‘구글 AI 개요’(11/24) · ‘네이버 AI 브리핑’(5/24) 차이(11회 vs 5회)를 먼저 기억해 두세요.` · `‘SK하이닉스’는 ‘Samsung Electronics’와 답변 39개에서 함께 언급됐어요 — 면접에서 ‘Samsung Electronics’ 대비 차별점을 준비하세요.`
  - **모의면접 예상 질문 3선**(`#drill-predicted`) — 가장 약한 주제를 우선해 고르고, 각 질문에 `GenRank 실측` / `공개 정보 기반` 배지를 붙입니다.
  - `틀린 문제만 다시` · `이어서 계속 풀기` · `3턴 실전 훈련으로` · `피드백 요약 복사` · `피드백 인쇄`(A4 1장 인쇄용 `#drill-print-sheet`).

## 오류·빈 상태 처리 (실제 코드 위치 — `src/app.js`)

모든 함수는 캐시된 스냅샷만 쓰고 새 API를 호출하지 않습니다(`fetch(`는 `PAGE.dataPath` 1곳뿐).

| # | 상황 | 전용 핸들러 (실제 위치) | 화면에 나타나는 것 | 동작·복구 | 검증 |
| --- | --- | --- | --- | --- | --- |
| 1 | **로딩 중 안내** — 스냅샷 확인이 140ms 초과 / 딥링크 회사 탐색 중 | `showLoadingNotice()` · `showCompanyLoadingPanel(q)` | `#notice-root .notice--loading`(스피너 + `최신 스냅샷을 확인하는 중이에요…`) · `#picker-state.statepanel--loading`(스켈레톤 + `‘q’ 회사를 찾는 중이에요…`) | 응답이 오면 자동으로 사라지고 훈련 시작 | Playwright `?company=샐러디`(스냅샷에서 해석) 통과 · 로딩 경로 코드 확인 |
| 2 | **없는 회사 주소** `?company=unknown` | `showCompanyNotFoundPanel(q)` ← `openCompanyByQuery` | `#picker-state.statepanel--error` **`회사를 찾지 못했어요.`** + `‘q’에 해당하는 회사를 목록에서 찾지 못했습니다. 주소를 확인하거나 아래에서 회사를 다시 골라 주세요.` + **`다시 시도`**(`#picker-retry`) / **`홈으로`**(`#picker-home`) | `다시 시도`는 같은 주소 재조회, `홈으로`는 오류 패널과 `?company=`를 지우고 홈 복귀 | `PASS ?company=unknown: error panel with 다시 시도 / 홈으로` · 캡처 `docs/screenshots/v11-error-state.png` |
| 3 | **스냅샷 fetch 실패** — 네트워크 끊김·6초 타임아웃·HTTP 오류 | `showSnapshotFailureNotice(message)` ← `checkSnapshot` 실패 콜백 | `#notice-root .notice--error` **`최신 스냅샷 확인 실패 — {사유} 화면에 들어 있는 2026-12-20 데이터로 면접은 그대로 진행됩니다.`** + `다시 시도` / `홈으로` | 공지가 떠도 페이지에 내장된 2026-12-20 스냅샷으로 훈련·리포트 그대로 동작 | `PASS snapshot fetch failure: friendly notice …` · `PASS … interview still starts with embedded data` |
| 3b | **스냅샷 형식·JSON 오류** | `showSnapshotFormatErrorNotice()` ← `checkSnapshot` | `#notice-root .notice--error` `스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. … 그대로 진행됩니다.` + `다시 시도` / `홈으로` | 내장 스냅샷으로 계속 | 코드 경로 확인 |
| 4 | **localStorage 불가** — 저장소 차단·용량 초과 | `showStorageDisabledPanel()` ← startup | `#storage-state.statepanel--error` **`저장 기능을 쓸 수 없어요.`** `이 브라우저에서는 localStorage가 꺼져 있어 오답 복습·내 면접 준비함·메모가 저장되지 않습니다. 면접 훈련·피드백 리포트·PNG 저장은 그대로 쓸 수 있어요.` + `다시 시도` / `홈으로` | `다시 시도`로 재검사, 훈련·리포트·PNG는 정상 동작 | `PASS localStorage disabled: dedicated error panel + interview still works` · `PASS … report still computed (3 / 3 = 100%)` |
| 5 | **빈 상태** — 동반 언급 상대 0곳 / 1턴 동반 언급 기록 없음 / 심화 피드백 잠금 / 미응답 주제 | `showEmptyRivalsBlock(block)` · `buildTurn1` fallback · `openDrillFeedback()` · `drillStats().topics` | `이번 주에는 뚜렷한 동반 언급 상대가 없어요.` · `동반 언급 1위 기록은 없지만, 같은 카테고리 순위 이웃은 ‘…’이에요.` · `최소 10문항에 답하면 최종 모의면접 피드백이 열려요 (현재 N/10).` · `미응답` | 다음 행동 버튼·순위 이웃 대체·잠금 해제 안내 | `PASS 샐러디 Turn 1 fallback …` · `PASS drill UI: <10 answered → 최소 10문항 message` · `PASS drill feedback: 5 topic bars (… 미응답)` |
| 6 | **payload 파싱 실패** — `#abd-page-data`가 비거나 깨진 경우 | 인라인 오류 블록(`#payload-state`) · startup catch(`#boot-state`) | `페이지 데이터를 읽지 못했어요.` / `앱을 시작하지 못했어요.` + `다시 시도` / `홈으로` | 새로고침·홈 이동 | 코드 경로 확인 |

## 실제 결과물 — 피드백 카드 PNG와 `.ics` 복습 일정

- **피드백 카드 PNG** `downloads/v11-card-1080x1350.png` — 실제 `피드백 카드 PNG 저장`(`#btn-png`) 버튼으로 내려받은 1080×1350 Canvas 결과물(면접 준비도 67% · 2/3 완료 · 3턴 결과 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · 실측 3칸 · 출처·측정 주·도전장 파라미터).
- **`.ics` 샘플** `downloads/v11-sample-review.ics` — `면접 복습 일정 .ics`(`#btn-ics`)로 내려받은 실제 RFC 5545 파일입니다(면접 날짜 `2026-12-26` 07:30–08:00 KST, CRLF, 75옥텟 줄바꿈 접기). 앞부분 원문:

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Interview Training v11//KO
CALSCALE:GREGORIAN
METHOD:PUBLISH
BEGIN:VEVENT
UID:interview-review-sk-hynix-20261226@ahnhyojune1234.github.io
DTSTAMP:20261222T013433Z
DTSTART:20261225T223000Z
DTEND:20261225T230000Z
SUMMARY:[면접 복습] SK하이닉스 3분 실전 훈련
DESCRIPTION:[면접 전날 3분 훈련] 면접 전날 3턴 실전 훈련 다시 보기 — 1턴 경쟁사 차별화 · 2턴 시장 관심도·핵심 사실 · 3턴 실전 질문 답변.
 \nGenRank 실측: 이번 주 1위 · 160.1점 · 지난주와 같은 1위 유지 (지난주 대비 ▼ 3.3점)
 \n1턴 경쟁사(동반 언급): Samsung Electronics — 동반 언급 답변 39건 · 점수 33.0점(26.0%) 앞섬
 \n2턴 핵심 사실: D램·HBM(고대역폭 메모리)·낸드플래시를 만드는 국내 대표 메모리 반도체 기업.
 \n3턴 실전 답변: 면접관이 ‘SK하이닉스와 Samsung Electronics의 가장 큰 차이점은?’이라고 묻는다면\, 가장 정확한 답변은? — SK하이닉스는 메모리 반도체에 집중하고\, Samsung Electronics는 스마트폰·가전·TV까지 아우르는 종합 전자 기업입니다
 \n언급 지표: ‘구글 AI 개요’ 11/24회 · ‘네이버 AI 브리핑’ 5/24회 언급했어요.
 \n측정 주 2026-12-20 · 방법론 v7.2 · 출처: GenRank.com
 \n회사 페이지: https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/
 \n출처: GenRank.com
URL:https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/
SEQUENCE:0
STATUS:CONFIRMED
TRANSP:OPAQUE
END:VEVENT
END:VCALENDAR
```

(`\n`은 RFC 5545 TEXT 이스케이프, 줄 앞 공백은 75옥텟 폴딩의 연속 줄입니다. 실제 파일은 75옥텟마다 줄이 접혀 있습니다.)

## 무엇이 실측이고 무엇이 참고용인가 (절대 섞지 않음)

| 구분 | 내용 | 출처 |
| --- | --- | --- |
| **GenRank 실측** | 이번 주 순위·점수(score), 지난주 대비 변동, 최근 5주 history, 동반 언급 경쟁사(`co_top`: answers·surfaces·questions)와 `co_pairs`, AI 6곳별 언급 횟수(`surfaces[]`), AI 6곳 중 언급한 곳 수, 최근 4주 추세, 2턴 비프로필 순위·변동, 3턴 비프로필 카테고리 내 위치 | GenRank.com API v2 · 측정 주 `2026-12-20` · 방법론 v7.2 |
| **공개 정보 기반 참고** | 18개 프로필 회사의 핵심 사업·키워드·업종 요약, 2턴 핵심 사실(Q1), 3턴 실전 질문(Q4), 심화 「면접 핵심」의 Q1·Q4·업종·키워드·핵심 사업 설명 문항 | `src/company_profiles.json` (널리 알려진 공개 정보 기반 정리) |
| **자동 계산(스냅샷만 사용)** | 면접 준비도 %, 1분 답변 핵심 키워드 3개, 경쟁사 차별화 메모, 보완 포인트, 심화 문항·해설·주제별 정답률·취약 패턴 피드백·예상 질문 3선 | `data/snapshot.json` + `src/company_profiles.json` (새 API 호출 0회) |

- 점수(score)는 AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교합니다.
- 공개된 출처 도메인 목록은 결과 화면에 표시하지 않으며, 추천 빈도를 과장하는 표현을 쓰지 않습니다.

## 데이터·계산 방식

- **면접 준비도** = `round(3턴 중 정답 수 / 3 × 100)` → 0 / 33 / 67 / 100%. 저장 기록에는 `correct`, `syncPct`, `flags`, `picks`를 남겨 이전 도전과 비교합니다(`지난 도전: 준비도 67% → 이번: 67% (준비도 같음) · 1위 유지 · 점수 유지 160.1`).
- **1턴** = `brand.co_top`(answers·surfaces·questions·gr_url). `co_top`이 없는 3개 브랜드는 같은 카테고리 순위 이웃을 기준으로 쓰고 문장에 `동반 언급 기록 없음(0건)`이라고 밝힙니다.
- **2턴(프로필)** = `profile.q1` 4지선다 + `evidenceCells()` 3칸(이번 주 순위·점수 / 지난주 대비 / 언급 지표: AI 6곳 중 몇 곳 · 답변 mentions_total/trials_total).
- **2턴(비프로필)** = `rank`, `previous_rank`, `history`로 만든 4지선다 순위·변동 문항 + 같은 실측 근거 3칸.
- **3턴(프로필)** = `profile.q4` 4지선다(실제 면접 질문 형식).
- **3턴(비프로필)** = 같은 카테고리 8곳 중 현재 순위보다 높은 회사 수(금지 브랜드 제외) 4지선다 + 상위 company 설명.
- **언급 지표/언급 분포** = `brand.surfaces[]`(같은 회사는 모든 AI의 `trials`가 동일)에서 가장 많이·적게 언급한 AI와 횟수, 0회 유무를 계산합니다. 화면에는 비율 경쟁 문구 대신 횟수와 AI 6곳 막대(상세 근거)로만 표시합니다.
- **심화 50문제+** = `buildDrill(cat, brand, profile)`:
  - 언급 지표: `surfaces[]` 6곳 → 1:1 언급 횟수 15쌍(동률이면 `두 AI가 같다 (N회)`가 정답) + 최다/최소(유일할 때)/0회(유일할 때)/합계/최고 횟수/최저 횟수.
  - 경쟁사: `co_top` 이름·답변·surfaces·questions·경쟁사 점수 차 + `co_pairs` 추가 쌍의 동반 언급 답변 수. `co_top`이 없으면 `기록 없음 (0건)`·순위 이웃·동반 언급 답변 0.
  - 카테고리 비교: 같은 카테고리 7곳과 순위·점수·언급 합계·언급 AI 수 4종(동등이면 `두 회사가 같다`) + 카테고리 1위 / 더 높은 회사 수 / 언급 합계가 더 많은 회사 수.
  - 주간 흐름: 최근 5주 연속 측정 주의 순위 변화 4건 + 최고 순위 + 최고 점수 주(동점이면 최고 점수) + 점수 범위 + 최신 주 점수 + 지난주 대비 점수 변화 + 지난주 순위.
  - 면접 핵심: 18개 프로필은 Q1·Q4·업종·키워드 조합·핵심 사업 설명(모두 `공개 정보 기반`) + 이번 주 소개 문장(`GenRank 실측`), 그 외 브랜드는 순위·점수·언급 AI 수·언급 횟수·소개 문장(`GenRank 실측`).
  - 문항 텍스트는 전부 정규화 후 중복 제거, 선택지도 중복 제거, 정답은 정확히 1개.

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
| 8 | `/api/v2/categories/{key}/graph` | 동반 언급(`co_top`, `co_pairs`) |
| 9 | `/api/v2/categories/{key}/questions` | 주제별 질문 원문·GenRank 링크 |

- 스냅샷은 `data/snapshot.json`에 캐시되어 빌드(`scripts/build_site.py`)와 브라우저(`src/app.js`)는 **새 API 호출 0회**로 동작합니다.
- 주간 자동 갱신은 `.github/workflows/weekly-snapshot.yml`(매주 월요일 03:00 KST)에 있으며, `GENRANK_API_KEY` Actions 시크릿은 저장소 설정에서 직접 등록하면 됩니다(선택).

## 폴더·빌드·검증

```
src/app.js                  v11 3턴 실전 훈련 · 피드백 리포트 · 도전장 · 심화 50문제+ (의존성 0)
src/styles.css              미니멀 토큰(#FAFAFA/#FFFFFF/#111827/#E05A2B) + v11 컴포넌트 + @media print
src/company_profiles.json   18개 회사 프로필(공개 정보 기반: summary, keywords, q1, q4)
data/snapshot.json          GenRank.com API v2 주간 실측 캐시 (측정 주 2026-12-20)
scripts/build_data.py       API v2 → snapshot.json (9개 경로)
scripts/build_site.py       163개 정적 HTML + sitemap/robots/404 + OG 이미지
scripts/verify_site.py      정적 검증 (163페이지·링크·README·자산·대비·키 노출 0·이전 프레임 0)
scripts/test_playwright.py  브라우저 검증 (3턴 훈련·엣지·도전장·심화 50+·오류·모바일)
scripts/screenshots.py      v11 스크린샷 재생성 (docs/screenshots · downloads)
docs/screenshots/v11-*.png  v11 화면 캡처
```

```bash
python3 scripts/build_site.py      # dist/ 빌드 (163 pages)
python3 scripts/verify_site.py     # 정적 검증 (84 checks)
python3 scripts/test_playwright.py # 브라우저 검증 (198 checks)
python3 scripts/screenshots.py     # v11 스크린샷 재생성
python3 -m http.server 8000 -d dist
```

## 이전 버전 기록 (v4 → v10)

- **v4** — 회사 선택 → 4문제 면접 퀴즈 → 면접 전날 요약 카드로 노선 전환. 난이도 상향 4지선다.
- **v5** — 「데이터로 찾은 면접 포인트」 · `localStorage` 「내 면접 준비함」 · 오답 복습 · 오류/로딩 상태.
- **v6** — AI 6곳 언급 분포 + 최근 4주 스파크라인 · WCAG AA 대비 · 모바일 2단 비교 막대.
- **v7** — 144개 브랜드 개별 정적 페이지(총 163 URL) · no-JS SSR 실측 요약 · 브랜드 페이지 자동 시작.
- **v8** — `.ics` 복습 일정 · A4 1장 치트시트 · 랜덤 질문 버튼 · 3분 리허설 코스.
- **v9** — 홈 첫 뷰포트 6카드 · 결과 3칸 실측 요약 · 오류·빈 상태 전용 핸들러 4종.
- **v10** — 3턴 데이터 퀴즈 + 결과 카드 + `?challenge=` 도전장 + PNG 카드 + 선택 모드 「심화 50문제+ → 최종 모의면접 피드백」.
- **v11** — 표현을 **면접 훈련·피드백** 중심으로 전면 재정리: 「면접 전날, 3분 실전 훈련」 3턴(경쟁사 차별화 · 시장 관심도·핵심 사실 + 실측 근거 3칸 · 실전 질문 답변) → 「내 면접 피드백 리포트」(면접 준비도 % · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트) · 주제 칩 `언급 지표` · 피드백 카드 PNG · `.ics` · A4 치트시트.

## AI 도구 사용 고지

기획·회사 선정·3턴 구성·심화 50문제+의 방향·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했고, 코드 작성·빌드·테스트·UI 구성은 Pickle AI 어시스턴트의 도움을 받았습니다. 외부 코드·이미지·음악은 사용하지 않았습니다.

## 알려진 한계 / 다음 단계

- 심화 50문제+의 모든 문항은 캐시된 스냅샷(측정 주 2026-12-20)과 18개 프로필에서 자동 생성되므로, 스냅샷이 바뀌면 문항 ID 순서와 정답 수가 달라질 수 있습니다(저장된 답안은 같은 ID가 있을 때만 이어집니다).
- `GENRANK_API_KEY` Actions 시크릿 수동 등록은 선택 사항이며, 등록 전에는 `scripts/build_data.py`를 로컬에서 실행해 스냅샷을 갱신합니다.
- 시연 영상은 제출된 공개 YouTube 링크(`https://www.youtube.com/watch?v=KRg3mDh5N9g`)를 유지하며, 문구·프레임 재정리 이전 빌드 화면이 담겨 있습니다.
