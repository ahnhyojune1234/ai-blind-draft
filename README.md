# AI 면접 퀴즈 · 면접 전날, 우리 회사 30초 퀴즈 (v7) — 이전 (v6)

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 지원할 회사를 고르면 4문제로 핵심 사업·경쟁사·최근 AI 언급 추세·면접 연습 질문을 외우고, **실측 데이터에서 뽑은 차별화 면접 포인트**(AI 6곳 언급 편차 · 최근 4주 점수 추세선)와 **내 면접 준비함(localStorage)** 으로 이어서 준비하는 정적 웹 퀴즈. v7에서는 **18개 주제 × 8곳 = 144개 브랜드가 각자 별도 정적 페이지(`/c/{주제}/{브랜드}/`)**를 갖고, 홈 첫 화면에 **「이번 주 AI 반전 발견 TOP 5」** 실측 교차 카드가 서버 렌더로 바로 보입니다 (가입 없음, 0 API 호출로 동작). |
| **해결하는 문제** | 면접 전날, 여러 회사의 사업 특징·경쟁사·최근 AI 언급 흐름을 짧은 시간에 머리에 넣기 어렵습니다. 회사별 4문제 퀴즈 → 「면접 전날 요약 카드」 → 「데이터로 찾은 면접 포인트」(비교 막대 + AI 6곳 편차 + 4주 추세선) → 「바로 이어서 할 일 3가지」 → 「내 면접 준비함」으로 바꿔, 퀴즈 한 판이 실제 면접 준비로 이어지게 합니다. v7은 여기에 **검색·공유용 개별 브랜드 주소 144개**(예: `/c/orgs-companies/sk-hynix/`), **홈 「이번 주 AI 반전 발견」 4건**, **v7 시연 영상**을 더했습니다. |
| **GenRank 데이터의 새 쓰임** | GenRank.com API v2 주간 실측 데이터(언급 순위·점수·지난주 대비 변동·최근 5주 기록·함께 언급되는 경쟁사·AI 6곳별 언급 횟수)를 순위표로만 보여 주지 않고 ① 회사별 4문제의 정답·해설 ② **데이터로 찾은 면접 포인트**(점수 격차·% 차·동반 언급 답변 수·AI 6곳 중 동시 언급 수·지난주 대비 변동·차별화 1줄 + 인라인 비교 막대) ③ **단일 순위표에서 바로 계산되지 않는 실측 교차 지표 — AI 6곳 간 언급 편차와 최근 4주 점수 추세 인라인 SVG 스파크라인** ④ **144개 브랜드 전수 교차 계산으로 자동 선별한 「이번 주 AI 반전 발견」 4건**(AI 편차 최대 · 4주 최대 변동 · 순위권인데 한 AI에서 덜 언급 · 가장 팽팽한 라이벌 쌍) ⑤ **144개 개별 브랜드 정적 페이지**의 첫 본문 실측 요약(순위·점수·변동·AI 6곳 편차·4주 추세·경쟁사 격차·면접 핵심 1줄)으로 변환합니다. 데이터는 이미 받아 둔 스냅샷(`data/snapshot.json`)만 사용하고 브라우저·빌드 시 API 호출은 0회입니다. |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{brand_slug}/index.html`, 안전한 ASCII 슬러그 — SK하이닉스는 `sk-hynix`). `sitemap.xml`에 163개 URL 전부 수록. |
| **라이브 서비스** | **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages, `/ai-blind-draft/` 하위 경로) |
| **공개 저장소** | https://github.com/ahnhyojune1234/ai-blind-draft |
| **데이터 기준일** | GenRank.com 주간 스냅샷 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** |
| **v7 시연 영상** | `downloads/ai-blind-draft-v7-demo.mp4` — 1280×720 H.264(`yuv420p`, 무음, 40~50초) · 대표 프레임 `downloads/v7-demo-frame-1.png`~`3.png` (홈 반전 발견 → SK하이닉스 개별 페이지 퀴즈 → 결과 인사이트 → 모바일 390×844 합성) |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·4문제 구성·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v7 스크린샷 갤러리

실제 v7 빌드(`dist/`)를 데스크톱 `1280×800`과 모바일 `390×844` 뷰포트로 캡처한 화면입니다. `scripts/screenshots.py`가 스냅샷·SK하이닉스 4문제 풀이·준비함 저장·브랜드 페이지(JS 없음/JS 자동 시작)·모바일까지 실제로 진행한 뒤 매번 새로 만듭니다.

| 데스크톱 홈 — 첫 방문 재방문 안내 바 + 6곳 카드 + `회사 페이지` `1280×800` | 홈 「이번 주 AI 반전 발견 TOP 5」 실측 2×2 카드 `1280×800` |
| --- | --- |
| ![v7 데스크톱 홈](docs/screenshots/v7-home-1280x800.png) | ![v7 홈 반전 발견](docs/screenshots/v7-home-findings-1280x800.png) |

| SK하이닉스 개별 브랜드 페이지 — JS 없이도 보이는 정적 실측 요약 `1280×800` | 개별 브랜드 페이지 — JS 켜짐 시 즉시 1번 문제 자동 시작 `1280×800` |
| --- | --- |
| ![v7 SK하이닉스 브랜드 페이지](docs/screenshots/v7-brand-sk-hynix-1280x800.png) | ![v7 브랜드 페이지 자동 퀴즈](docs/screenshots/v7-brand-quiz-1280x800.png) |

| 결과 — 데이터로 찾은 면접 포인트 · 비교 막대 · AI 6곳 편차 · 4주 스파크라인 `1280×800` | 모바일 `390×844` — 2열 카드 + `회사 페이지`·`GenRank 원본 ↗` |
| --- | --- |
| ![v7 결과 인사이트](docs/screenshots/v7-result-insight-1280x800.png) | ![v7 모바일 홈](docs/screenshots/v7-home-mobile-390x844.png) |

| 모바일 결과 `390×844` — 2단 비교 막대 · AI 6곳 편차 · 4주 스파크라인 | 1080×1350 저장용 면접 카드 PNG |
| --- | --- |
| ![v7 모바일 결과](docs/screenshots/v7-result-mobile-390x844.png) | ![v7 면접 카드 PNG](docs/screenshots/v7-result-card-1080x1350.png) |

추가 v7 스크린샷: `docs/screenshots/v7-brand-sk-hynix-full.png`(브랜드 페이지 전체 — 정적 요약·같은 주제 8곳·더 알아보기), `docs/screenshots/v7-brand-quiz-1280x800.png`(자동 시작 Q1). 다운로드 사본: `downloads/v7-home-desktop.png`, `v7-home-findings.png`, `v7-brand-sk-hynix.png`, `v7-brand-quiz.png`, `v7-result-desktop.png`, `v7-home-mobile.png`, `v7-result-mobile.png`, `v7-result-card-1080x1350.png`.

## v6 스크린샷 갤러리 (이전 버전 기록)

v6 공개 당시의 화면입니다. `docs/screenshots/v6-*.png`로 저장소에 남아 있습니다.

| 데스크톱 홈 — 내 면접 준비함 · GenRank 원본 `1280×800` | 모바일 홈 — 준비함 · 2열 카드 `390×844` |
| --- | --- |
| ![v6 데스크톱 홈](docs/screenshots/v6-home-desktop.png) | ![v6 모바일 홈](docs/screenshots/v6-home-mobile.png) |

| 퀴즈 화면 + 즉시 피드백 `1280×800` | 결과 요약 카드 — 비교 막대 · AI 6곳 편차 · 4주 추세선 `1280×800` |
| --- | --- |
| ![v6 퀴즈 피드백](docs/screenshots/v6-quiz-feedback-1280x800.png) | ![v6 결과 인사이트](docs/screenshots/v6-result-insight-1280x800.png) |

| 모바일 결과 화면 — 비교 막대 · AI 6곳 편차 · 4주 추세선 `390×844` | 1080×1350 저장용 PNG 카드 |
| --- | --- |
| ![v6 모바일 결과](docs/screenshots/v6-result-mobile.png) | ![v6 면접 카드 PNG](docs/screenshots/v6-result-card-1080x1350.png) |

## 디자인 시스템 (v7 · v6 계승)

| 구분 | 값 | 쓰임 |
| --- | --- | --- |
| 배경 | `#FAFAFA` | 페이지 종이 |
| 카드 | `#FFFFFF` + `1px solid #E5E7EB` | 헤어라인 카드 · 입력 · 버튼 |
| 먹색 | `#111827` | 제목 · 핵심 문장 |
| 본문 회색 | `#4B5563` · `#374151` | 요약 · 해설 · 근거 문장 |
| 보조 회색 | `#5F6775` · `#6B7280` | 캡션 · 태그 · 순위 (작은 글자도 AA 4.5:1 이상) |
| 포인트 코랄 | `#E05A2B` | 비교 막대 · 4주 추세선 · 진행 막대 · 점수 배지 (그래픽 3:1 이상) |
| 접근 코랄 잉크 | `#B8431B` | 작은 코랄 글자 · 주요 버튼 배경 (흰 글자 5.4:1 · AA) |
| 피드백 색 | 정답 `#15803D` on `#ECFDF5` · 오답 `#B91C1C` on `#FEF2F2` | 즉시 피드백 (각 4.8:1 · 6.2:1 — WCAG AA 이상) |
| 글꼴 | `Pretendard` → `Noto Sans KR` → `system-ui` 산세리프 | 한 가지 산세리프만, 숫자는 `tabular-nums`로 정렬 |
| 간격 · 반경 · 테두리 | 8px 리듬 · 카드 `14–24px` · 버튼 알약 `999px` · `1px` 헤어라인 | 그림자 없이 선과 여백으로 위계 |
| 모바일 `390×844` 기준 | 최소 터치 영역 **44px** (보기 58px · 탭 44px · 버튼 44px), 가로 넘침 0, 비교 막대 라벨 2단 배치, 카드 2열, 카드 아래 `회사 페이지`·`GenRank 원본 ↗` 링크 겹침 0 | 손가락으로 누르기 편하고 라벨이 잘리지 않게 |
| 의도적으로 피한 AI 클리셰 | 보라/파란 그라데이션, 네온, 빛나는 유리 효과(glassmorphism), 과한 이모지 장식, 하드 오프셋 그림자, 점선 상자, 이중 테두리 | “AI 티 없이” 차분한 종이·잉크·코랄 한 색 |

## v7에서 새로 해결한 것 — 1차 심사 54.9 / 80 감점 5개 정조준

| # | 심사 항목 (v6 1차) | v7에서 실제로 만든 것 | 수정 파일 |
| --- | --- | --- | --- |
| 1 | **독창성** (2.7 / 10) — “퀴즈와 순위 데이터 결합은 익숙한 형식” | 홈 첫 화면에 **「이번 주 AI 반전 발견 TOP 5」** — 144개 브랜드 전수 계산으로만 나오는 교차 발견 4건을 서버 렌더 정적 카드(2×2 헤어라인)로 바로 표시. ① **AI 6곳 편차 최대** `스포애니`(Gemini 24회 vs 네이버 AI탭 2회 · 편차 22건) ② **최근 4주 최대 변동** `Microsoft Copilot (Microsoft 365용)`(9.1 → 61.0점 · +51.9점, 최대 하락은 메가커피 −30.4점) ③ **순위권인데 한 AI에서 덜 언급** `Genshin Impact`(1위 · 159.4점인데 네이버 AI탭 0회, 자기 평균 8.5회) ④ **가장 팽팽한 라이벌 쌍** `메가커피 126.3점 ↔ 빽다방 126.1점 — 0.2점 차`(답변 34개 동반). 카드를 누르면 그 회사 4문제로 즉시 이동. 하단에 `이 카드 4건은 스냅샷 144개 브랜드 전수 계산 결과 · 측정 주 2026-12-20 · 출처: GenRank.com` 명시. | `scripts/build_site.py` (`weekly_twists`, `weekly_twists_html`), `src/styles.css` (`.findings*`, `.finding*`) |
| 2 | **데이터의 새 쓰임** (4.5 / 10) — “발견한 사실과 근거가 화면에 드러나지 않음” | **144개 개별 브랜드 정적 페이지**의 첫 본문(JS 미실행 시에도 보임)에 실측 근거를 그대로 렌더: 회사명·카테고리·이번 주 순위·점수·지난주 변동·측정 주 / **AI 6곳 언급 편차**(최다 AI·최소 AI·편차·자기 평균) / **최근 4주 점수 추세 수치 + 정적 SVG 스파크라인** / **함께 언급된 1위 경쟁사·점수 격차(점·%)·AI 동시 언급 수** / **면접 핵심 1줄**(`공개 정보 기반 참고`와 `GenRank 실측` 라벨 분리) / `GenRank 원본 ↗`. 모든 값은 스냅샷에서 결정적으로 계산하며 프로필이 없는 126곳은 공개 정보 문구 없이 `GenRank 실측`만 표시합니다. | `scripts/build_site.py` (`build_brand`, `ai_spread_of`, `trend4_of`, `data_insight`, `spark_svg_static`) |
| 3 | **디자인과 만듦새** (6.5 / 10) — “모바일 실제 모습·반응형 자료 부족” | ① **v7 시연 영상**(`downloads/ai-blind-draft-v7-demo.mp4`, 1280×720 H.264 `yuv420p`, 무음, 40~50초)을 새로 녹화 — 데스크톱 홈 반전 카드 → SK하이닉스 개별 페이지 4문제 → 결과 인사이트 → **모바일 `390×844` 홈 2열 카드 + 모바일 결과 2단 비교 막대·4주 스파크라인 나란히 합성**. ② README 최상단 v7 갤러리 8장(데스크톱 홈·반전 카드·브랜드 페이지 정적/자동 퀴즈·결과·모바일 홈·모바일 결과·1080×1350 PNG). ③ 모바일 카드에 `회사 페이지` + `GenRank 원본 ↗` 두 링크가 28px 이상 터치 영역으로 겹침 없이 들어가고 2열 그리드 유지(390×844 가로 넘침 0 검증). | `downloads/ai-blind-draft-v7-demo.mp4`, `scripts/screenshots.py`, `src/styles.css`, `README.md` |
| 4 | **검색 노출** (8.5 / 10) — “각 회사가 따로 열리는 작품 내 주소 없음” | **144개 브랜드 개별 정적 HTML `/c/{category_key}/{brand_slug}/index.html`** — 안전한 ASCII 슬러그(`sk-hynix` 등) 결정적 생성, 각 페이지 고유 `<title>`·`meta description`·`og:title`·`og:description`·`canonical`·JSON-LD(`WebApplication`+`WebPage`+`BreadcrumbList`)·정적 본문. `sitemap.xml` **163개 URL**(홈 1 + 주제 18 + 브랜드 144). 홈 18개 카드·주제 144개 카드에 `회사 페이지` 링크, 브랜드 페이지에는 같은 주제 8곳 링크. | `scripts/build_site.py` (`build_slug_map`, `build_brand`, `build_sitemap`), `src/app.js` |
| 5 | **안정성** (7.5 / 10) — “README 실행 방법·API 경로 9개·오류 안내를 더 쉽게” | README 최상단 3초 요약 + 실행 방법(`python3 -m http.server 8000 -d dist`) + `scripts/build_data.py`가 실제 호출하는 **API 경로 9개 표** + **오류 처리 4종**(딥링크 없음·스냅샷 실패/파싱 오류·느린 응답 로딩·localStorage 비활성)을 한눈에 정리. 브랜드 페이지는 payload 누락 시에도 `홈으로` 경로가 `../../../index.html`로 동작. | `README.md`, `src/app.js`, `scripts/verify_site.py` |

## 163개 정적 페이지 및 이번 주 AI 반전 발견 (v7)

### 144개 브랜드 개별 페이지

| 항목 | 내용 |
| --- | --- |
| 경로 | `dist/c/{category_key}/{brand_slug}/index.html` — 예: `/c/orgs-companies/sk-hynix/` |
| 슬러그 규칙 | 프로필 18곳은 큐레이션 id(`sk-hynix`, `apple`, `samsung-electronics` …), 나머지는 GenRank ASCII 슬러그 또는 한글 로마자 표기(`seupoaeni` = 스포애니, `genshin-impact-2` = Genshin Impact). 소문자 `[a-z0-9-]`만 사용, 같은 주제 안에서 중복 시 `-2`를 붙여 결정적·중복 없음. |
| 페이지 수 | **163개 HTML** = 홈 1 + 주제 18 + 브랜드 **144** (18개 주제 × 8곳) · `sitemap.xml` 163개 URL |
| 첫 정적 본문 (JS 없이 보임) | ① 회사명·카테고리·이번 주 순위·점수·지난주 변동·측정 주 `2026-12-20` ② AI 6곳 언급 편차(최다 AI·최소 AI·편차·자기 평균) ③ 최근 4주 점수 추세 수치(`11.29 152.4 → 12.06 147.7 → 12.13 163.4 → 12.20 160.1`)와 1색 코랄 SVG 스파크라인 ④ 함께 언급된 1위 경쟁사·점수 격차(점·%)·AI 동시 언급 수 ⑤ 면접 핵심 1줄 — 프로필 18곳은 `공개 정보 기반 참고` + `GenRank 실측` 2장, 나머지는 `GenRank 실측` 1장만 ⑥ `GenRank 원본 ↗` 직접 링크 ⑦ 같은 주제 8곳 링크 + 홈/주제/푸는 법/데이터 안내 |
| JS 켜짐 | 페이지에 들어가면 `PAGE.mode = 'brand'`로 브랜드를 바로 찾아 **그 회사 4문제(1 / 4)로 즉시 진입**. 주소는 `/c/orgs-companies/sk-hynix/` 그대로 유지(`?company=` 없음)하고 공유·PNG 카드 하단 주소도 이 주소입니다. |
| 메타 | `<title>`·`meta description`·`og:title`·`og:description` 모두 그 회사의 순위·점수·AI 편차·4주 변동·경쟁사 격차·측정 주를 포함한 고유 문구(163개 제목 전부 중복 0). `canonical` = `https://ahnhyojune1234.github.io/ai-blind-draft/c/{category}/{slug}/` |
| 카드 링크 | 홈 18개 카드(`./c/{category}/{slug}/`) · 주제 144개 카드(`../../c/{category}/{slug}/`)의 `회사 페이지` 링크 — `/ai-blind-draft/` 하위 경로에서도 그대로 동작하는 상대 경로 |

### 이번 주 AI 반전 발견 (홈 정적 카드) — 144개 브랜드 전수 계산

빌드 시점(`scripts/build_site.py`의 `weekly_twists`)에 `data/snapshot.json`의 **144개 브랜드 전부**(`surfaces[]`·`history[]`·`co_pairs`·`rankings`)를 계산해 아래 4건을 자동 선별합니다. 하드코딩·날조 0건이며 `verify_site.py`가 스냅샷에서 독립 재계산해 일치를 검증합니다.

| 카드 | 규칙 | 이번 주 (측정 주 2026-12-20) 실제 선별 결과 |
| --- | --- | --- |
| ① AI 6곳 편차 최대 | `surfaces[]` 최대 언급 − 최소 언급이 가장 큰 브랜드 | **스포애니** (서비스·헬스장) — Gemini 24회 vs 네이버 AI탭 2회 · **편차 22건** · 이번 주 1위 277.8점 · AI 6곳 중 4곳 적극 언급 → `/c/services-fitness-gyms/seupoaeni/` |
| ② 최근 4주 최대 변동 | `history[]` 마지막 4주 첫 주→마지막 주 변동 폭 최대 (+ 최대 하락 별도 표기) | **Microsoft Copilot (Microsoft 365용)** (AI 어시스턴트) — 9.1 → 61.0점 · **+51.9점** · 이번 주 7위 · 4주 최대 하락은 메가커피 −30.4점 → `/c/software-ai-assistants/microsoft-copilot-microsoft-365yong/` |
| ③ 순위권인데 한 AI에서 덜 언급 | 1~3위 중 `최소 언급 ÷ 자기 평균`이 가장 낮은 브랜드(편차 > 0, ①② 제외) | **Genshin Impact** (모바일 게임) — 1위 · 159.4점인데 **네이버 AI탭 0회** (자기 평균 8.5회) · 최다 Gemini 18회 · 편차 18건 → `/c/content-gaming-mobile/genshin-impact-2/` |
| ④ 가장 팽팽한 라이벌 쌍 | 함께 언급(`co_pairs`) 쌍 중 점수 격차 최소 (동점 시 동반 답변 수 많은 쌍) | **메가커피 126.3점 ↔ 빽다방 126.1점 — 0.2점 차** (카페·베이커리 · 답변 34개에서 함께 언급 · 3위 vs 4위) → `/c/places-cafes/megakeopi/` |

> 이 카드 4건은 스냅샷 144개 브랜드 전수 계산 결과 · 측정 주 2026-12-20 · 출처: GenRank.com

- 배치: 기존 회사 선택 그리드 **아래** 홈 `#home-view` 안(퀴즈·결과보다 위)에 컴팩트한 2×2 카드로 넣어 “설명 안 읽고 1초 만에 퀴즈 시작” 감각을 유지합니다. 모바일 `390×844`에서는 1열 4장으로 쌓입니다.
- 클릭: 각 카드는 `<a class="finding">` 정적 링크라 JS 없이도 그 회사 개별 페이지로 이동합니다.

## v6에서 새로 해결한 것 — 2차 AI 심사 감점 TOP 3 → 실제 구현

| # | 심사 항목 | v6에서 실제로 만든 것 | 수정 파일 |
| --- | --- | --- | --- |
| 1 | **디자인과 만듦새** (3.3 / 10) | ① README 최상단에 **실제 v6 화면 갤러리 6장(데스크톱 1280×800 · 모바일 390×844 · 1080×1350 PNG)** 과 **디자인 시스템 표**(색 토큰 · 글꼴 · 간격 · 모바일 기준 · 피한 클리셰)를 배치. ② 타이포 위계·행간·자간을 다듬고 숫자 전반에 `tabular-nums` 적용. ③ 카드 · 보기 · 버튼에 호버/포커스(`:focus-visible`)/눌림 전환 추가. ④ 정답/오답 피드백과 작은 코랄 글자의 색 대비를 **WCAG AA(4.5:1) 이상**으로 점검(`#B8431B` 접근 코랄 잉크 토큰). ⑤ 모바일 `390×844`: 준비함 카드 · 회사 카드 2열 · `GenRank 원본 ↗` 링크(넓은 터치 영역) · 탭/버튼 44px · 보기 버튼 58px · **비교 막대 라벨을 2단(이름+점수 / 막대)으로 바꿔 잘림 제거**. | `src/styles.css`, `src/app.js`, `scripts/build_site.py`, `scripts/screenshots.py`, `README.md` |
| 2 | **데이터의 새 쓰임** (4.5 / 10) | 결과 화면 「데이터로 찾은 면접 포인트」 안에 **교차 인사이트 2장**을 추가 — ① **AI 6곳 언급 편차**: `brand.surfaces[]`에서 가장 자주 언급된 AI와 가장 적게 언급된 AI, 편차 건수, 자기 평균 이상으로 언급한 AI 수(`AI 6곳 중 3곳은 적극 언급, 3곳은 상대적으로 낮음 (편차 6건)`) → 면접 전 공식 보도·기술 블로그 요약 보완 포인트. ② **최근 4주 점수 추세**: `brand.history[]` 마지막 4개 측정 주를 **1색 코랄 인라인 SVG 스파크라인**으로 그리고 `152.4 → 160.1 · +7.7점`처럼 변동을 표시. 데이터가 2개 미만인 브랜드는 해당 카드만 조용히 생략하며 수치를 지어내지 않습니다. | `src/app.js` (`aiSpreadOf`, `trend4Of`, `sparkSvg`, `sparkGeometry`, `dataInsight`), `src/styles.css` (`.crossgrid`, `.crosscard`, `.spark*`) |
| 3 | **사용자와 문제** (7.0 / 10) | `localStorage`가 비어 있는 **첫 방문자**에게도 홈 상단 회사 카드 위에 군더더기 없는 **1줄 재방문 안내 바** — `틀린 문제 자동 복습 · 면접 D-day · 주간 순위 변동 비교` — 를 작고 담백하게 표시. 저장하면 기존 「내 면접 준비함」 카드로 자연스럽게 전환됩니다. | `src/app.js` (`renderPrepHub`, `#prephub-revisit`), `src/styles.css` (`.prephub__revisit`) |

## v5에서 새로 해결한 것 — 1차 AI 심사에서 감점된 TOP 5 → 실제 구현

| # | 심사 항목 | v5에서 실제로 만든 것 | 수정 파일 |
| --- | --- | --- | --- |
| 1 | **데이터의 새 쓰임** | 결과 화면·PNG 카드에 **「데이터로 찾은 면접 포인트」** 블록. 스냅샷에서 자동 계산한 ① 경쟁사 대비 점수 격차(점·%) ② 함께 언급된 답변 수 ③ AI 6곳 중 두 회사가 모두 언급된 곳 수 ④ 지난주 대비 점수 변동(▲/▼/유지) ⑤ 카테고리 내 위/아래 이웃과의 점수 차 ⑥ 차별화 면접 포인트 1줄 ⑦ **내 지원 회사 vs 경쟁사 vs 순위 이웃 인라인 비교 막대**(CSS bar / Canvas bar). 모두 `data/snapshot.json` 값에서만 계산하며 지어낸 수치는 없습니다. `GenRank 실측` 라벨 유지. | `src/app.js` (`dataInsight`, `bothSurfaces`, `scoreDeltaOf`, `drawShareCard`), `src/styles.css`, `scripts/verify_site.py`, `scripts/test_playwright.py` |
| 2 | **사용자와 문제 — 다시 찾아올 이유** | **`localStorage` 기반 「내 면접 준비함」** — ① **오답 복습 큐**: 틀린 문제를 즉시 저장하고 첫 화면 상단에 `복습할 오답 N개 →` 버튼 노출(누르면 틀린 문제만 다시 풀기, 맞히면 큐에서 제거) ② **저장한 지원 회사 + 면접 D-day + 체크리스트 3항목**(`핵심 사업 암기` / `경쟁사 차별점 정리` / `모의 질문 답변 작성`) 상태 저장 → 첫 화면 상단 「내 면접 준비함」에서 `이어서 준비`·`퀴즈 다시 풀기` ③ **이전 기록 비교**: 회사별 최근 풀이(측정 주·순위·점수·퀴즈 점수·문항별 정오)를 저장해 두고 재방문/재풀이 시 `지난 풀이(측정 주 …): 3/4 → 이번: 4/4 (+1문제) · 1위 유지 · 점수 160.1` 처럼 변화 표시. | `src/app.js` (`STORE_KEY`, `loadStore/persist`, `renderPrepHub`, `renderResult`, `finishQuiz`, `startRestored`), `src/styles.css`, `scripts/build_site.py` (`#prep-hub`) |
| 3 | **핵심 기능 — 결과 후 바로 이어서 할 일** | 결과 화면 **「바로 이어서 할 일」 3가지** — ① `틀린 문제 N개 다시 풀기 →` (오답 0개면 "이번에 틀린 문제가 없어요. 바로 경쟁사 퀴즈로 이동해 보세요 ↓" 안내와 함께 ②의 경쟁사 버튼을 `경쟁사 퀴즈로 이동: …` primary로 강조) ② `Samsung Electronics 퀴즈 →` 처럼 `GenRank 실측` 동반 언급 1~2순위(없으면 순위 이웃) 브랜드 퀴즈 즉시 시작 ③ **나만의 1줄 면접 답변 메모**(`textarea` → `localStorage` 자동 저장 + `저장됨 ✓` 상태/토스트, 다시 열어도 유지). | `src/app.js` (`rivalChallengeList`, `block-next`, `beginReview`, `finishReview`), `src/styles.css` |
| 4 | **GenRank.com 연결** | 홈 `기업`·`AI·테크` 탭 18개 카드와 18개 주제 페이지 144개 카드 모두에 작은 **`GenRank 원본 ↗`** 링크 추가(`snapshot.json`의 실제 브랜드 `gr_url` = `https://www.genrank.com/ko-kr/e/{slug}`, 새 탭·`rel="noopener"`). 결과 화면·PNG·주제 페이지·푸터에 `측정 주 2026-12-20` + `출처: GenRank.com` + 원본 링크 유지. | `scripts/build_site.py` (`pick_card_html`), `src/styles.css` (`.pickcard`, `.pick__ext`) |
| 5 | **안정성** | (a) 이 README에 스냅샷 수집 스크립트 `scripts/build_data.py`가 실제로 호출하는 **정확한 GenRank API v2 경로(`/api/v2/...`) 전체**를 표로 명시(아래 표). (b) 앱 내 상태 UI: 느린 스냅샷 확인 중 **로딩 스피너 공지**, 홈에 없는 회사 딥링크 시 **스켈레톤 패널** → 퀴즈 시작, `?company=invalid` → **「회사를 찾지 못했어요.」 패널 + `[다시 시도]` / `[홈으로]`**, 스냅샷 fetch 실패·JSON 파싱 오류 → **오류 공지 + `[다시 시도]` / `[홈으로]`**(오프라인에서도 페이지 내장 데이터로 퀴즈 진행), **`localStorage` 비활성 환경** → 앱이 깨지지 않고 「저장 기능을 쓸 수 없어요.」 안내 + `[다시 시도]` / `[홈으로]`(퀴즈·결과 카드·PNG는 그대로 동작). | `src/app.js` (`setPickerState`, `showStoragePanel`, `showNotice`, `checkSnapshot`), `src/styles.css` (`.statepanel--loading`, `.skel`, `.spinner`, `.toast`), `README.md` |

## 화면에서 직접 확인 가능한 기능

라이브 사이트 **https://ahnhyojune1234.github.io/ai-blind-draft/** 에서 아래 순서대로 직접 눌러 확인할 수 있습니다. 별도 로그인·입력·설치가 필요 없습니다.

| 기능 | 라이브 화면에서 확인하는 방법 | 구현 위치 |
| --- | --- | --- |
| **홈 「이번 주 AI 반전 발견 TOP 5」 (v7)** | 첫 화면 회사 카드 그리드 아래에 2×2 정적 카드 4장이 바로 보입니다. ① AI 6곳 편차 최대 `스포애니`(Gemini 24회 vs 네이버 AI탭 2회 · 편차 22건) ② 최근 4주 최대 변동 `Microsoft Copilot (Microsoft 365용)`(9.1 → 61.0점 · +51.9점) ③ 순위권인데 한 AI에서 덜 언급 `Genshin Impact`(1위 159.4점인데 네이버 AI탭 0회 · 평균 8.5회) ④ 가장 팽팽한 라이벌 쌍 `메가커피 126.3점 ↔ 빽다방 126.1점 — 0.2점 차`. 하단에 `이 카드 4건은 스냅샷 144개 브랜드 전수 계산 결과 · 측정 주 2026-12-20 · 출처: GenRank.com`. 카드를 누르면 그 회사 4문제로 이동합니다. | `dist/index.html`, `scripts/build_site.py` (`weekly_twists`, `weekly_twists_html`), `src/styles.css` (`.findings*`) |
| **144개 브랜드 개별 페이지 `/c/{category}/{slug}/` (v7)** | 예: `https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/`. JS가 꺼져 있어도 첫 본문에 회사명·카테고리·이번 주 순위·점수·지난주 변동·측정 주, AI 6곳 편차(최다/최소/편차/평균), 최근 4주 점수 추세 수치+스파크라인, 함께 언급 1위 경쟁사·점수 격차·동시 언급 수, 면접 핵심 1줄(`공개 정보 기반 참고`·`GenRank 실측` 구분), `GenRank 원본 ↗`, 같은 주제 8곳 링크가 정적 HTML로 보입니다. JS를 켜면 그 회사 4문제 `1 / 4`로 즉시 들어가고 주소는 `?company=` 없이 그대로 유지됩니다. | `dist/c/{category}/{slug}/index.html`, `scripts/build_site.py` (`build_slug_map`, `build_brand`), `src/app.js` (`PAGE.mode === 'brand'`) |
| **카드의 `회사 페이지` 링크 (v7)** | 홈 18개 카드 왼쪽 아래 `회사 페이지`(예: `./c/orgs-companies/sk-hynix/`) · 주제 페이지 8개 카드의 `회사 페이지`(`../../c/{key}/{slug}/`)를 누르면 그 브랜드 전용 페이지로 이동하며 바로 퀴즈가 열립니다. 기존 `시작하기 →` 버튼은 그 자리에서 바로 4문제 퀴즈를 시작합니다. | `scripts/build_site.py` (`pick_card_html`), `src/styles.css` (`.pick__page`) |
| **홈 18개 카드 + `GenRank 원본 ↗`** | 첫 화면 `기업` 탭 6곳(SK하이닉스·애플·Samsung Electronics·엔비디아·아마존·알파벳) · `AI·테크` 탭 12곳(AI 4·통신 3·은행 5) 카드의 `시작하기 →`로 바로 Q1 시작. 각 카드 오른쪽 아래 작은 `GenRank 원본 ↗`는 해당 브랜드의 GenRank 원본 페이지를 새 탭으로 엽니다. | `dist/index.html`, `src/app.js`, `scripts/build_site.py` |
| **내 면접 준비함 (홈 상단)** | 첫 방문에는 담백한 한 줄 안내와 함께 **`틀린 문제 자동 복습 · 면접 D-day · 주간 순위 변동 비교`** 재방문 안내 바가 작게 보입니다. 결과 화면에서 `내 준비함에 저장`을 누르면 첫 화면 상단에 회사명·`면접 D-5`·`체크 1/3`·`지난 기록 3/4 (12.20)`·`메모 있음` + `이어서 준비`·`퀴즈 다시 풀기` 버튼이 나타납니다. 새로고침해도 유지됩니다. | `src/app.js` (`renderPrepHub`, `openPrep`, `openPrepQuiz`), `scripts/build_site.py` (`#prep-hub`), `src/styles.css` (`.prephub__revisit`) |
| **첫 방문 재방문 안내 바 (v6)** | `localStorage`가 비어 있는 첫 방문 홈에서 `내 면접 준비함` 자리(히어로 바로 아래, 회사 카드 위)에 `틀린 문제 자동 복습 · 면접 D-day · 주간 순위 변동 비교` 한 줄이 작게 보입니다. 결과를 저장하면 이 안내는 사라지고 저장한 회사·D-day·체크리스트가 담긴 「내 면접 준비함」 카드로 바뀝니다. | `src/app.js` (`renderPrepHub`, `#prephub-revisit`), `src/styles.css` |
| **AI 6곳 언급 편차 · 최근 4주 점수 추세 (v6)** | 결과 화면 `데이터로 찾은 면접 포인트` 안의 비교 막대 아래에 카드 2장이 나옵니다. ① `AI 6곳 언급 편차` — 예) SK하이닉스: `AI 6곳 중 3곳은 적극 언급, 3곳은 상대적으로 낮음 (편차 6건)` + `가장 많이 구글 AI 개요 11회 · 가장 적게 네이버 AI 브리핑 5회` + 면접 전 공식 보도·기술 블로그 요약 보완 포인트. ② `최근 4주 점수 추세` — `152.4 → 160.1 · +7.7점` + 4개 측정 주(`11.29 · 12.06 · 12.13 · 12.20`)를 잇는 1색 코랄 인라인 SVG 스파크라인. 숫자가 부족한 브랜드는 해당 카드만 조용히 빠집니다. | `src/app.js` (`aiSpreadOf`, `trend4Of`, `sparkSvg`, `sparkGeometry`, `#insight-cross`), `src/styles.css` (`.crosscard`, `.spark`) |
| **복습할 오답 N개** | 아무 문제나 틀리면 첫 화면 상단 준비함 아래에 코랄색 **`복습할 오답 1개 →`** 버튼이 바로 보입니다. 누르면 틀린 문제만 모아 `1 / 1 · 오답 복습`으로 다시 풀고, 맞히면 큐에서 지워져 `복습할 오답을 모두 지웠어요!`가 됩니다. | `src/app.js` (`recordWrong`, `startReviewFromStore`, `beginReview`, `finishReview`) |
| **4문제 퀴즈 + 즉시 피드백** | 회사 선택 후 한 화면에 1문제: 보기 4개 중 하나를 누르면 즉시 초록(정답)/빨강(오답) 피드백·한 줄 해설, `1 / 4` 진행 막대, `다음 문제`(4번은 `결과 카드 보기`). 보기 순서는 회사·문제마다 결정적으로 섞입니다. | `src/app.js` |
| **데이터로 찾은 면접 포인트** | 결과 화면 위쪽 `데이터로 찾은 면접 포인트` (`GenRank 실측`): 예) SK하이닉스 → `‘SK하이닉스’와 ‘Samsung Electronics’가 AI 답변 39개에서 함께 언급됐어요. 점수는 33.0점(26.0%) 앞서요. 면접에서 ‘Samsung Electronics’ 대비 차별점을 준비하세요.` + 비교 막대(SK하이닉스 160.1 · 애플 151.0 · Samsung Electronics 127.1) + **AI 6곳 언급 편차 / 최근 4주 점수 추세 스파크라인** + 근거 칩(지난주 대비 ▼ 3.3점 · 이번 주 1위 · 유지 · ‘Samsung Electronics’ 답변 39개 동반 언급 · AI 6곳 중 6곳이 두 회사 모두 언급 · 2위 ‘애플’와 9.1점 차). | `src/app.js` (`dataInsight`, `aiSpreadOf`, `trend4Of`, `bothSurfaces`, `scoreDeltaOf`, `block-insight`) |
| **바로 이어서 할 일 3가지** | 결과 화면 `바로 이어서 할 일`: ① `틀린 문제 1개 다시 풀기 →`(오답 0개면 경쟁사 이동 강조) ② `Samsung Electronics 퀴즈 →`(클릭 즉시 해당 경쟁사 Q1 시작) ③ 1줄 면접 답변 메모(`textarea`, 입력하면 `저장됨 ✓ 21:07` + 토스트, 다시 열어도 유지). | `src/app.js` (`block-next`, `rivalChallengeList`) |
| **내 면접 준비함 (결과 화면)** | 결과 화면 `내 면접 준비함`: `내 준비함에 저장` · `면접 날짜` 입력 → `면접 D-5`/`D-DAY`/`D+…` 계산 · 체크리스트 3항목(`핵심 사업 암기` / `경쟁사 차별점 정리` / `모의 질문 답변 작성`) + `면접 준비 체크 1 / 3` · `이전 기록 비교` 한 줄. 모두 `localStorage`에 자동 저장됩니다. | `src/app.js` (`block-prep`, `ddayInfo`, `ensurePrep`) |
| **면접 전날 요약 카드** | 4문제 후 결과 화면: 점수 배지 → 핵심 사업·키워드(`공개 정보 기반`) → 함께 언급되는 경쟁사(`GenRank 실측`) + 이번 주 AI 언급 현황(`GenRank 실측`) → 데이터로 찾은 면접 포인트 → 바로 이어서 할 일 → 내 면접 준비함 → 모의 면접 연습 질문(`공개 정보 기반 참고`) → `질문 복사` | `src/app.js` |
| **1080×1350 PNG 저장** | 결과 화면 `면접 카드 이미지 저장` → 「{회사} 면접 전날 요약 카드」 PNG(1080×1350) 다운로드. Canvas 2D로 그리고 카드에도 **데이터로 찾은 면접 포인트 + 비교 막대 + 한 줄 면접 포인트**와 하단 `출처: GenRank.com`·측정 주·방법론·참고용 안내를 넣습니다. | `src/app.js` (`drawShareCard`) |
| **원본 GenRank.com 링크** | 결과 화면 `GenRank에서 ‘{회사}’ 원본 보기 ↗` → `https://www.genrank.com/ko-kr/e/{slug}`. 주제 페이지에는 카테고리(`/ko-kr/c/{key}`)·질문(`/ko-kr/q/{slug}`)·8곳 엔티티 링크와 각 카드의 `GenRank 원본 ↗`가 있습니다. | `src/app.js`, `scripts/build_site.py` |
| **18개 주제 정적 페이지 `/c/{key}/`** | 홈 → `전체 18개 주제 ↓` → 예: `/c/orgs-companies/`. 주제마다 GenRank 실제 순위 8곳 카드·주제별 `<title>`·OG 이미지·JSON-LD가 서버 렌더된 정적 HTML(18개 페이지, 총 144곳). 각 카드의 `회사 페이지`로 그 브랜드 전용 페이지(`/c/{key}/{slug}/`)로 이동합니다. | `scripts/build_site.py` |
| **오류·로딩·오프라인·저장소 비활성** | `?company=invalid-xyz` → 「회사를 찾지 못했어요.」 패널 + `다시 시도` / `홈으로`. 느린 네트워크 → `최신 스냅샷을 확인하는 중이에요…` 스피너 → 실패 시 「최신 스냅샷 확인 실패」 + `다시 시도` / `홈으로`(퀴즈는 내장 2026-12-20 데이터로 진행). 첫 화면에 없는 회사 딥링크(예: `/index.html?company=버거킹`) → 스켈레톤 패널 후 스냅샷에서 찾아 시작. `localStorage`가 꺼진 브라우저 → 「저장 기능을 쓸 수 없어요.」 + `다시 시도` / `홈으로`, 퀴즈·결과·PNG는 정상 동작. | `src/app.js` (`setPickerState`, `showStoragePanel`, `showNotice`) |
| **모바일 390×844** | 좁은 화면에서 준비함·재방문 안내·2열 3행 회사 카드·`회사 페이지` + `GenRank 원본 ↗`(둘 다 28px 이상 터치 영역 · 겹침 0)·탭/버튼 44px·보기 58px·비교 막대 라벨 2단 배치·AI 6곳 편차·4주 스파크라인·다음 단계·체크리스트·브랜드 페이지 자동 퀴즈·홈 반전 카드 4장 모두 가로 넘침 없음. | `src/styles.css`, `src/app.js` |
| **주간 자동 갱신·배포 워크플로** | `.github/workflows/weekly-snapshot.yml`(매주 월요일 03:00 KST) · `.github/workflows/deploy-pages.yml`(`main` 푸시 시 빌드·검증·Pages 배포). 빌드·브라우저 동작의 API 호출은 0회입니다. | `.github/workflows/` |

## 데이터로 찾은 면접 포인트 — 계산 방식 (모두 캐시된 실측값에서 유도)

`src/app.js`의 `dataInsight(cat, brand)`가 결과 화면과 PNG 카드에 같은 값을 계산합니다. 서버·API 호출은 없습니다.

| 표시 항목 | 계산 | 예 (SK하이닉스 · 측정 주 2026-12-20) |
| --- | --- | --- |
| 경쟁사(동반 언급 1순위) | `brand.co_top` (스냅샷 `co_pairs`의 최다 동반 언급) | Samsung Electronics · 답변 39개 |
| 점수 격차(점·%) | `brand.score − peer.score`, `(차이 ÷ peer.score) × 100` | 160.1 − 127.1 = **33.0점** · **+26.0%** |
| AI 6곳 중 동시 언급 수 | 최근 4주 `matrix`의 두 회사 `surfaces[].mentions > 0`인 AI surface 수 | AI 6곳 중 **6곳**이 두 회사 모두 언급 |
| 지난주 대비 변동 | `history[-1].score − history[-2].score` + `previous_rank` 대비 순위 변동 | 점수 ▼ **3.3점** (163.4 → 160.1) · 1위 유지 |
| 카테고리 이웃 격차 | 바로 위(없으면 아래) 순위 브랜드와의 점수 차 (담배 브랜드는 제외) | 2위 애플과 **9.1점** 차 |
| 비교 막대 | 내 지원(코랄) + 경쟁사 + 순위 이웃, 폭 = `score ÷ 카테고리 1위 score` | SK하이닉스 160.1(100%) · 애플 151.0(94%) · Samsung Electronics 127.1(79%) |
| 차별화 면접 포인트 1줄 | 위 수치를 위상(앞섬/뒤짐/순위 이웃)에 맞춰 문장으로 조합 | `‘SK하이닉스’와 ‘Samsung Electronics’가 AI 답변 39개에서 함께 언급됐어요. 점수는 33.0점(26.0%) 앞서요. 면접에서 ‘Samsung Electronics’ 대비 차별점을 준비하세요.` |
| **AI 6곳 언급 편차** (v6) | `brand.surfaces[]`(AI 6곳별 최근 4주 언급 횟수)에서 최댓값 AI · 최솟값 AI · 편차(최댓값 − 최솟값) · 자기 평균(`mentions_total ÷ 6`) 이상인 AI 수(적극 언급)와 그 아래 수(상대적으로 낮음) | 구글 AI 개요 11회 vs 네이버 AI 브리핑 5회 → **AI 6곳 중 3곳은 적극 언급, 3곳은 상대적으로 낮음 (편차 6건)** |
| **최근 4주 점수 추세** (v6) | `brand.history[]` 마지막 4개 측정 주의 점수 → 인라인 SVG 폴리라인(1색 코랄, 값에 비례한 y좌표) + 첫 주 → 마지막 주 변동 | 11.29 152.4 → 12.06 147.7 → 12.13 163.4 → 12.20 160.1 · **+7.7점** |

- 동반 언급 상대(`co_top`)가 없는 엔티티(샐러디·탕화쿵푸마라탕·갤럭시탭 S10 FE)는 **순위 이웃** 기준으로 같은 숫자를 계산합니다(지어낸 경쟁사 없음).
- AI별 언급 행(`surfaces[]`)이나 4주 기록(`history[]`)이 2개 미만인 브랜드는 **해당 교차 카드만 조용히 생략**하고 수치를 지어내지 않습니다(`aiSpreadOf`/`trend4Of`가 `null` 반환).
- 모든 값은 `data/snapshot.json`에서만 계산하며, 하드코딩된 예시 수치·브랜드 이름은 코드에 없습니다(`verify_site.py`에서 검사).
- `GenRank 실측` 라벨을 붙이고, `공개 정보 기반`(핵심 사업·연습 질문)과 섞지 않습니다.

## 내 면접 준비함 (localStorage) — 저장 항목과 한계

- **저장 위치**: 브라우저 `localStorage`의 키 `ai-interview-quiz:v5:store` 하나에만 저장합니다. 서버·계정·전송 없음(화면에도 `이 브라우저에만 저장 · 서버 전송 없음` 표시).
- **스키마**:

```json
{
  "v": 5,
  "wrong":   { "<seedId>": { "seedId": "sk-hynix:q1", "qid": "sk-hynix", "catKey": "orgs-companies", "brandId": "…", "brandName": "SK하이닉스", "qIndex": 0, "question": "…", "at": 1797854369479 } },
  "prep":    { "sk-hynix": { "qid": "sk-hynix", "catKey": "orgs-companies", "brandId": "…", "brandName": "SK하이닉스", "savedAt": 0, "examDate": "2026-12-26", "checklist": { "core": true, "rival": false, "answer": false } } },
  "attempts":{ "sk-hynix": [ { "at": "…", "weekStart": "2026-12-20", "rank": 1, "score": 160.1026, "quizScore": 3, "total": 4, "flags": [false, true, true, true] } ] },
  "notes":   { "sk-hynix": { "text": "D램·HBM에 집중하고, …", "at": 0 } }
}
```

- **오답 복습 큐 규칙**: 오답을 고르는 즉시 큐에 저장(중간에 나가도 유지). 복습에서 맞히거나 다시 푼 퀴즈에서 맞히면 큐에서 제거. 홈 `복습할 오답 N개 →`는 큐 최대 10개를 최신순으로 다시 풉니다.
- **D-day**: 면접 날짜(`input type="date"`)를 넣으면 KST 오늘 기준 `D-N` / `D-DAY` / `D+N`을 계산해 결과 화면과 홈 준비함에 표시합니다.
- **이전 기록 비교**: 회사별 최근 5회까지 저장하며, 새 풀이가 끝나면 직전 기록과 `퀴즈 점수 변화(+N문제) · 순위 변동 · 점수 변화`를 보여 줍니다. 측정 주가 바뀌면 `스냅샷 측정 주 이전 → 현재`도 함께 표시합니다.
- **저장소가 꺼진 환경**: `Storage.prototype.setItem` 등이 막혀 있으면 앱이 죽지 않고 홈 상단에 「저장 기능을 쓸 수 없어요.」 패널(`다시 시도` / `홈으로`)을 보여 주며, 퀴즈·결과·PNG·공유는 그대로 동작하고 저장 시도 시 `저장하지 못했어요` 안내를 냅니다.

## 데이터 출처 및 정직성 구분

| 구분 | 화면 라벨 | 어디에 쓰이는가 | 원본 |
| --- | --- | --- | --- |
| **GenRank.com API v2 실측** | `GenRank 실측` | Q2 함께 언급되는 경쟁사 · Q3 최근 AI 언급 추세 · 결과 카드의 경쟁사·AI 언급 현황(순위·점수·유지/변동·AI 6곳 중 언급 수) · **데이터로 찾은 면접 포인트의 모든 수치와 비교 막대** | `data/snapshot.json` (API v2 실제 응답 캐시) |
| **공개 정보 기반** | `공개 정보 기반` · `공개 정보 기반 참고` | Q1 핵심 사업·특징 · Q4 모의 면접 연습 질문 · 결과 카드의 핵심 사업·키워드 요약 (18개 회사) | `src/company_profiles.json` (실적 수치 없음) |
| **GenRank 실측에서 자동 생성** | `GenRank 실측` | 프로필이 없는 나머지 126곳(18개 주제 × 8곳 = 144곳 중 18곳 제외)의 Q1·Q2·Q4와 면접 포인트 | `data/snapshot.json`만으로 계산 (지어낸 회사 정보 없음) |

- **출처: GenRank.com** · 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2`
- 점수는 GenRank.com 주간 점수(score)입니다. **AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.** GenRank.com은 이 퀴즈를 운영·보증하는 공식 서비스가 아닙니다.
- 지어낸 점수·실적·회사 특징은 하나도 없습니다. 결과 카드 하단 문구: “AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.”
- 화면에는 항상 작은 라벨(`GenRank 실측` / `공개 정보 기반` / `공개 정보 기반 참고`)로 구분하고, `blog.naver.com` 같은 인용 도메인 표시나 “AI가 이 회사를 추천한다”는 식의 오해 문구는 쓰지 않습니다.

## 폴더·아키텍처 지도

```
projects/ai-blind-draft/
├── site.config.json            # base_url / repo_url / 참가 정보 (0249)
├── data/snapshot.json          # GenRank API v2 실측 캐시 (커밋 대상, 18주제 × 8곳 × 5주 × AI 6곳)
├── src/
│   ├── app.js                  # 퀴즈 엔진 · 데이터 인사이트 · localStorage 준비함/오답 · Canvas PNG
│   ├── styles.css              # v5 최소 UI (#FAFAFA · 흰 헤어라인 카드 · 코랄 #E05A2B)
│   └── company_profiles.json   # 공개 정보 기반 18개 회사 프로필 (핵심 사업 · Q1 · Q4)
├── scripts/
│   ├── build_data.py           # GenRank API v2 → data/snapshot.json (환경변수 GENRANK_API_KEY만 읽음)
│   ├── build_site.py           # snapshot + profiles → dist/ (정적 HTML 163장 · 브랜드 144 · 홈 반전 발견 · OG · sitemap 163 · 404 · robots)
│   ├── og_images.py            # 1200×630 공유 이미지 PNG + SVG
│   ├── verify_site.py          # 비밀값 · 데이터 · 프로필 · 메타 · 링크 · v5·v6·v7 요구사항 검증 (437 checks)
│   ├── screenshots.py          # docs/screenshots + downloads/v6-*.png·v7-*.png 재생성 (Playwright)
│   ├── test_playwright.py      # 4문제 흐름 · v5·v6·v7 기능 · 오류/로딩 · PNG · 하위 경로 · 모바일 (186 checks)
│   └── weekly-snapshot.yml · deploy-pages.yml   # 워크플로 템플릿 (.github/workflows/ 와 동일)
├── .github/workflows/          # weekly-snapshot.yml · deploy-pages.yml
├── dist/                       # 빌드 산출물 = GitHub Pages 배포 대상
│   ├── index.html · 404.html · sitemap.xml · robots.txt · favicon.svg
│   ├── c/{key}/index.html      # 18개 주제 정적 페이지 (주제별 메타 · OG · JSON-LD · 8곳 카드 SSR + GenRank 원본 링크)
│   ├── c/{key}/{slug}/index.html # 144개 브랜드 개별 정적 페이지 (ASCII 슬러그 · SSR 실측 요약 · JS 즉시 퀴즈)
│   ├── og/                     # 1200×630 공유 이미지 (home + 18개 주제)
│   ├── assets/                 # styles.css · app.js
│   └── data/                   # snapshot.json · company_profiles.json
└── docs/screenshots/           # 데스크톱 · 인사이트 · 다음 단계 · 준비함 · 퀴즈 · 결과 · 모바일 · 면접 카드 PNG
```

```
GenRank API v2 ──(주 1회 · 94 GET)──▶ data/snapshot.json ──┐
                                                          ├─▶ build_site.py ─▶ dist/ ─▶ GitHub Pages
src/company_profiles.json (공개 정보 18곳) · src/app.js ──┘        │
                                                                   └─▶ verify_site.py (437 checks)
```

### GenRank API v2 경로 — `scripts/build_data.py`가 실제로 호출하는 전체 경로

> 스냅샷을 받는 스크립트는 `scripts/build_data.py`입니다(이 저장소에는 `fetch_genrank.py`가 없습니다). 코드의 `API_BASE = "https://www.genrank.com/api/v2"` + 아래 `api.get(...)` 경로·쿼리 파라미터를 그대로 옮겼습니다. 추측한 경로는 없습니다.

| 전체 경로 (모두 GET) | 호출 수 | 이 퀴즈에서 쓰는 것 |
| --- | --- | --- |
| `https://www.genrank.com/api/v2/runs?language=ko&weeks=3` | 1 | 최신 **완료된** 한국어 주간 측정 주(`week_start`, `previous_week`) 확인 |
| `https://www.genrank.com/api/v2/methodology?language=ko` | 1 | 현재 방법론 버전(`7.2`), 문서 링크 |
| `https://www.genrank.com/api/v2/models?language=ko` | 1 | AI 6개 서비스 이름·가중치(패널) |
| `https://www.genrank.com/api/v2/categories?language=ko&limit=1000` | 1 | 카테고리 목록(18개) 확인 |
| `https://www.genrank.com/api/v2/categories/{key}/rankings?language=ko&limit=8` | 18 | 이번 주 순위·점수(`score`)·지난주 순위(`previous_rank`) — Q1(일반)·Q3·결과 카드·면접 포인트 |
| `https://www.genrank.com/api/v2/categories/{key}/history?language=ko&weeks=5&top=8` | 18 | 최근 5주 순위·점수 — Q3 추세·면접 포인트의 지난주 대비 점수 변동 |
| `https://www.genrank.com/api/v2/categories/{key}/matrix?language=ko&limit=8` | 18 | 최근 4주 AI 6곳별 언급 횟수/답변 수 — `AI ○/6곳`·면접 포인트의 **AI 6곳 중 동시 언급 수** |
| `https://www.genrank.com/api/v2/categories/{key}/graph?language=ko&nodes=10&min_answers=1&domains=10` | 18 | 함께 언급된 브랜드(`co_top`·`co_pairs`) — Q2·결과 카드 경쟁사·면접 포인트의 동반 언급 답변 수 (인용 도메인은 화면에 표시하지 않음) |
| `https://www.genrank.com/api/v2/categories/{key}/questions?language=ko&limit=3` | 18 | 질문 알약·상세 표에 쓰는 질문 원문과 `/q/{slug}` 링크 |
| **합계** | **94** (4 + 18×5) | 호출 간격 2.2초(분당 약 27회 < 대회 개발 트랙 30회/분) · API 문서: https://www.genrank.com/api/v2/docs.md |

- API 문서: https://www.genrank.com/api/v2/docs.md · OpenAPI: https://www.genrank.com/api/v2/docs
- API 경로 9개(아래 표)는 `scripts/build_data.py`가 실제로 호출하는 경로를 그대로 옮겼고, 사이트 빌드·브라우저 동작은 API 호출 0회입니다.
- 공개 페이지 링크 형식(모두 실제로 열리는 주소): `https://www.genrank.com/ko-kr/c/{key}`, `https://www.genrank.com/ko-kr/e/{slug}`, `https://www.genrank.com/ko-kr/q/{slug}`
- 사이트 빌드(`build_site.py`)와 브라우저 동작(v5 데이터 인사이트·준비함 포함)은 **API 호출 0회**로, `data/snapshot.json` 캐시만 사용합니다.

### 로컬 재현 명령어

```bash
cd projects/ai-blind-draft

# 1) 이미 빌드된 정적 사이트 열기 (API 호출·키 불필요)
python3 -m http.server 8000 -d dist      # http://localhost:8000/index.html

# 2) 스냅샷 + 프로필 → dist/ 다시 빌드 (API 호출 0회 · Pillow만 필요)
python3 scripts/build_site.py

# 3) 검증 (비밀값 · 스냅샷 · 프로필 · 메타 · 링크 · v5·v6·v7 요구사항 · 437 checks)
python3 scripts/verify_site.py

# 4) (선택) Playwright 동작·레이아웃 테스트 186 checks — playwright + chromium 필요
python3 scripts/test_playwright.py

# 5) (선택) GenRank API v2 주간 스냅샷 새로 받기 — 약 4분, 94회 호출
export GENRANK_API_KEY="..."             # https://www.genrank.com/api-key 발급, 키는 파일·커밋에 쓰지 않음
python3 scripts/build_data.py            # → data/snapshot.json 갱신
```

---

**지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외우고, 데이터에서 뽑은 차별화 포인트와 내 면접 준비함으로 이어 가는 30초 퀴즈.**  
GenRank.com 주간 데이터를 회사별 4문제 퀴즈 + 「면접 전날 요약 카드」 + 「데이터로 찾은 면접 포인트」로 바꾼 정적 웹 앱입니다. v3의 깔끔한 인디 웹 UI(`#FAFAFA` 종이, 흰 헤어라인 카드, 먹색 글자, 코랄 강조색 하나)는 그대로 두고, **GenRank.com API v2 실측 데이터는 퀴즈 엔진과 면접 포인트 계산의 핵심**이며(새 API 호출 0회), 회사 특징·연습 질문은 공개 정보 기반 참고 내용으로 분리해 표기합니다.

> **출처: GenRank.com** · 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2`  
> 점수는 GenRank.com 주간 점수(score)입니다. **AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.**

- 라이브 서비스: **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages 배포 완료, `/ai-blind-draft/` 하위 경로)
- 공개 저장소: https://github.com/ahnhyojune1234/ai-blind-draft (`main` 브랜치에 푸시하면 GitHub Actions가 `dist/`를 빌드·검증해 GitHub Pages에 자동 배포)
- 공모전: **GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준**
- 하는 일: 회사 고르기 → 4문제 즉시 피드백 → 면접 전날 요약 카드 + 데이터로 찾은 면접 포인트 → 바로 이어서 할 일 3가지 → 내 면접 준비함(D-day·체크리스트·오답 복습·메모) → 1080×1350 PNG 저장 · 가입 없음 · 18개 주제 144곳 · 모바일 우선 · **0 API 호출로 빌드**

| 데스크톱 첫 화면 — 준비함·오답·GenRank 원본 (1280×800) | 퀴즈 Q1 (1280×800) | 결과 — 면접 전날 요약 카드 (1280×800) |
| --- | --- | --- |
| ![데스크톱 첫 화면](docs/screenshots/desktop-1280x800.png) | ![데스크톱 퀴즈](docs/screenshots/desktop-quiz-1280x800.png) | ![데스크톱 결과](docs/screenshots/desktop-reveal-1280x800.png) |

| 데이터로 찾은 면접 포인트 | 바로 이어서 할 일 3가지 | 내 면접 준비함 (D-day·체크리스트) |
| --- | --- | --- |
| ![인사이트](docs/screenshots/desktop-insight-1280x800.png) | ![다음 단계](docs/screenshots/desktop-next-1280x800.png) | ![준비함](docs/screenshots/desktop-prep-1280x800.png) |

| 모바일 첫 화면 (390×844) | 면접 카드 PNG (1080×1350) |
| --- | --- |
| ![모바일 첫 화면](docs/screenshots/mobile-390x844.png) | ![면접 카드 PNG](docs/screenshots/result-card-1080x1350.png) |

추가 스크린샷: `desktop-tech-1280x800.png`(AI·테크 탭), `desktop-quiz-feedback-1280x800.png`(오답 피드백), `desktop-quiz-q4-feedback-1280x800.png`, `desktop-topics-1280x800.png`(주제별 데이터 둘러보기), `desktop-category-1280x800.png`(주제 페이지), `desktop-reveal-full.png`, `mobile-quiz-390x844.png`, `mobile-reveal-390x844.png`, `mobile-reveal-full.png`, `mobile-category-390x844.png`.

---

## v4에서 달라진 것 (v5)

- **결과 화면**: 「데이터로 찾은 면접 포인트」(근거 수치 + 인라인 비교 막대 + 1줄 면접 포인트) · 「바로 이어서 할 일」3가지(틀린 문제 다시 풀기 / 경쟁사 바로 도전 / 1줄 면접 답변 메모) · 「내 면접 준비함」(저장 · 면접 날짜 D-day · 체크리스트 3항목 · 이전 기록 비교) 블록이 추가됐습니다.
- **홈**: 히어로 바로 아래 `내 면접 준비함`(첫 방문엔 한 줄 안내, 저장하면 이어서 준비·반복 오답 배지)이 생겼고, 모든 회사 카드에 `GenRank 원본 ↗` 링크가 붙었습니다.
- **퀴즈**: 오답 복습 모드(`n / N · 오답 복습`)가 추가됐습니다.
- **PNG 카드**: 「데이터로 찾은 면접 포인트」(비교 막대 + 1줄) 섹션이 들어갔고, 경쟁사/현황을 2단으로 재배치했습니다.
- **안정성**: 로딩 스피너/스켈레톤, `?company=invalid`·스냅샷 실패·JSON 오류·`localStorage` 비활성 안내와 `다시 시도` / `홈으로` 버튼이 생겼습니다.
- 유지: `#FAFAFA` 배경·흰 헤어라인 카드·먹색 `#111827`·코랄 `#E05A2B`·산세리프 전용, 그라데이션·유리 효과·과한 이모지 없음. 스냅샷·새 API 호출 0회. v4의 4문제 구성·난이도·표기 원칙 그대로.

### 무엇이 실측이고 무엇이 참고용인가 (절대 섞지 않음)

| 구분 | 어디에 쓰나 | 어디서 오나 |
| --- | --- | --- |
| **GenRank.com API v2 실측** | Q2 함께 언급되는 경쟁사, Q3 최근 AI 언급 추세, 결과 카드의 경쟁사·이번 주 AI 언급 현황, **데이터로 찾은 면접 포인트의 모든 수치·막대** | `data/snapshot.json` (실제 API v2 응답 캐시) |
| **공개 정보 기반 참고** | Q1 핵심 사업·특징, Q4 모의 면접 연습 질문, 결과 카드의 핵심 사업·키워드 요약 | `src/company_profiles.json` (18개 회사, 공개 정보 정리 · 실적 수치 없음) |
| **GenRank 실측에서 자동 생성** | 위 18개 프로필이 없는 **나머지 126곳**의 Q1·Q2·Q4와 면접 포인트 | `data/snapshot.json`만으로 계산 (지어낸 회사 정보 없음) |

---

## 첫 화면 — 회사 고르기 (바로 시작)

- 작은 상단바: 왼쪽 `AI 면접 퀴즈`, 오른쪽 `출처 GenRank · 12.20`.
- 두 줄 히어로: **`면접 전날, 우리 회사 30초 퀴즈`** / `지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외울 수 있어요.`
- 히어로 바로 아래 **`내 면접 준비함`** 한 줄: 첫 방문에는 `결과 화면에서 [내 준비함에 저장]을 누르면 면접 D-day·체크리스트·오답이 여기에 모여요.` · 저장 후에는 회사명·D-day 칩·`체크 1/3`·`지난 기록 3/4 (12.20)`·`메모 있음` + `이어서 준비` / `퀴즈 다시 풀기`, 오답이 있으면 `복습할 오답 N개 →`.
- 탭: **`기업`** / **`AI·테크`** / **`전체 18개 주제 ↓`**.
- 회사 카드: **이름 + 한 줄 분야 + `시작하기 →` + `GenRank 원본 ↗`**. `GenRank 원본 ↗`는 버튼 밖의 작은 링크라 퀴즈를 시작하지 않고 원본 페이지만 새 탭으로 엽니다.

### `기업` 탭 — 6곳 (GenRank `orgs-companies` 상위 6, 담배 브랜드 제외)

| 회사 | 한 줄 분야 | 이번 주 GenRank | 지난주 대비 |
| --- | --- | --- | --- |
| SK하이닉스 | 반도체 · 메모리 | 1위 · 160.1점 | 유지 |
| 애플 | 스마트폰 · 소프트웨어 | 2위 · 151.0점 | 유지 |
| Samsung Electronics | 종합 전자 · 반도체 | 3위 · 127.1점 | 유지 |
| 엔비디아 | 반도체 · AI GPU | 4위 · 84.1점 | 유지 |
| 아마존 | 클라우드 · 커머스 | 5위 · 83.4점 | 1계단 상승 (6→5) |
| 알파벳 | 인터넷 · AI | 6위 · 80.6점 | 3계단 상승 (9→6) |

> `data/snapshot.json`에는 `기업 및 회사` 실제 순위 8곳이 그대로 보존되어 있습니다(8위 `한국필립모리스` 포함). 홈 회사 고르기·퀴즈 보기·면접 포인트의 비교 대상에서는 담배 브랜드를 제외했고, `기업 및 회사` 주제 페이지에서는 실제 순위 8곳을 데이터 그대로 보여 줍니다.

### `AI·테크` 탭 — 12곳

| 분야 | 회사 (이번 주 순위) |
| --- | --- |
| AI 어시스턴트 | ChatGPT(1위) · Google Gemini(2위) · Claude(3위) · Perplexity AI(4위) |
| 이동통신 | SK텔레콤(1위) · KT(2위) · LG유플러스(3위) |
| 은행 | 카카오뱅크(1위, 1계단 상승) · 토스뱅크(2위, 1계단 하락) · KB국민은행(3위) · 신한은행(4위) · 하나은행(5위) |

---

## 4문제 구성과 실제 예시 (SK하이닉스)

한 번에 1문제씩, `1 / 4` 진행 막대와 큰 보기 버튼 4개. 누르면 **즉시** 초록(정답)/빨강(오답) 피드백 + 한 줄 해설이 열리고, 아래 큰 **`다음 문제`** 버튼(4번 문제는 `결과 카드 보기`)으로 넘어갑니다. 보기 순서는 회사·문제마다 결정적으로 섞여 정답이 항상 A에 오지 않습니다.

1. **핵심 사업·특징** (공개 정보 기반)  
   Q. `SK하이닉스의 핵심 주력 사업으로 가장 알맞은 것은?`  
   → **HBM·D램·낸드플래시 등 메모리 반도체 설계·제조가 매출의 중심이다**
2. **함께 언급되는 경쟁사** (GenRank API v2 실측 `co_mentions`)  
   Q. `AI 검색에서 SK하이닉스와 가장 자주 함께 언급되는 경쟁사는?` → **Samsung Electronics**  
   해설: GenRank.com 이번 주 데이터에서 SK하이닉스와 ‘Samsung Electronics’가 답변 39개에서 함께 언급됐어요.
3. **최근 AI 언급 추세** (GenRank API v2 실측 최근 5주 기록 — 이번 주 순위 + 지난주 대비 변동 4지선다)  
   Q. `이번 주 SK하이닉스의 AI 언급 순위와 지난주 대비 변동을 가장 정확하게 고른 것은?` → **1위 · 지난주와 유지**
4. **면접 실전 포인트** (공개 정보 기반 + 실제 1순위 경쟁사)  
   Q. `면접관이 ‘SK하이닉스와 Samsung Electronics의 가장 큰 차이점은?’이라고 묻는다면, 가장 정확한 답변은?`

**프로필이 없는 126곳**은 ① 그 카테고리에서의 이번 주 순위 ② 함께 언급되는 경쟁사(없으면 “AI 6곳 중 몇 곳이 언급했나”로 대체) ③ 이번 주 순위 + 지난주 대비 변동 ④ “면접에서 이 회사의 최근 AI 언급 흐름을 묻는다면?” — 모두 `data/snapshot.json`의 실제 값으로만 만듭니다.

---

## 결과 화면 = 「{회사} 면접 전날 요약 카드」 (v5)

1. 점수 배지(`3 / 4`, `4 / 4` …) + 한 줄 응원 멘트
2. **핵심 사업·키워드** (`공개 정보 기반` 라벨) — 한 줄 요약 + 키워드 칩
3. **함께 언급되는 경쟁사** (`GenRank 실측`) + **이번 주 AI 언급 현황** (`GenRank 실측`) — `1위 · 160.1점 · 유지` + `지난주와 같은 1위 유지 · AI 6곳 모두 언급 · 답변 46/144회`
4. **데이터로 찾은 면접 포인트** (`GenRank 실측`) — 1줄 면접 포인트 + 인라인 비교 막대(내 지원 코랄 / 경쟁사 / 순위 이웃) + **v6 교차 인사이트 2장**(AI 6곳 언급 편차 · 최근 4주 점수 추세 스파크라인) + 근거 칩 + `새 API 호출 없음` 각주
5. **바로 이어서 할 일** — ① 틀린 문제만 다시 풀기(오답 0개면 경쟁사 이동 강조) ② 경쟁사 바로 도전하기 ③ 1줄 면접 답변 메모
6. **내 면접 준비함** — `내 준비함에 저장` · 면접 날짜 + D-day · 체크리스트 3항목 · 이전 기록 비교
7. **모의 면접 연습 질문 1개** (`공개 정보 기반 참고`) — 질문 + 추천 답변 키워드 + 한 줄 팁 + `질문 복사`
8. **GenRank 원본 링크** — `https://www.genrank.com/ko-kr/e/{slug}`
9. 버튼: `면접 카드 이미지 저장`(1080×1350 PNG) · `공유`(`?company=sk-hynix` 링크 복사) · `다른 회사 풀기` · `다시 풀기`
10. 접힌 `이 회사의 GenRank.com 데이터 자세히 보기` 표와 카테고리 질문 링크
11. 하단 투명 안내: **“AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.”**

### 면접 카드 PNG (1080×1350)

Canvas 2D로 그리는 흰 배경 PNG. 헤더(`AI 면접 퀴즈` · `출처 GenRank · 12.20`) → 점수 배지 → 회사 이름·분야 → 핵심 사업·키워드 → 함께 언급되는 경쟁사 / 이번 주 AI 언급 현황(2단) → **데이터로 찾은 면접 포인트(1줄 + 비교 막대 3줄 + 근거 1줄)** → 모의 면접 연습 질문·추천 키워드·팁 → 푸터(`출처: GenRank.com` · 측정 주·제N주·방법론 · 참고용 안내 · 공유 주소). 글꼴은 `Pretendard / Noto Sans KR / Noto Sans CJK KR` 산세리프 하나만 씁니다. 긴 이름·긴 문장은 자동 축약(`fitLabel`/`wrapClamp`)으로 겹치지 않게 처리합니다.

---

## 바로 실행하기

```bash
python3 -m http.server 8000 -d dist
# http://localhost:8000/index.html
```

`dist/` 안에서는 모든 내부 링크가 상대 경로라서 GitHub Pages의 `/ai-blind-draft/` 하위 경로와 로컬 `http.server` 양쪽에서 그대로 동작합니다.

### 바로 열 수 있는 주소

- 회사 퀴즈(홈): `/index.html?company=sk-hynix` — 프로필 18곳 모두 `?company=`로 바로 열립니다 (`apple`, `samsung-electronics`, `nvidia`, `amazon`, `alphabet`, `chatgpt`, `google-gemini`, `claude`, `perplexity-ai`, `sk-telecom`, `kt`, `lg-uplus`, `kakao-bank`, `toss-bank`, `kb-kookmin-bank`, `shinhan-bank`, `hana-bank`). 홈에 없는 다른 주제 브랜드도 `?company=버거킹` 처럼 열면 스냅샷에서 찾아 퀴즈를 시작합니다.
- 주제 페이지: `/c/{key}/` — 8곳 중 하나를 골라 퀴즈 시작. 특정 엔티티로 바로: `/c/{key}/?company={slug}` 또는 `?company={id}`.
- 없는 회사: `/index.html?company=invalid-xyz` → 「회사를 찾지 못했어요.」 패널 + `다시 시도` / `홈으로`.

---

## 데이터 갱신 (주간 스냅샷)

```bash
export GENRANK_API_KEY="..."     # https://www.genrank.com/api-key 에서 발급 (키는 절대 파일에 쓰지 않습니다)
python3 scripts/build_data.py    # GenRank API v2 → data/snapshot.json  (약 4분, 94회 호출)
python3 scripts/build_site.py    # data/snapshot.json + src/company_profiles.json → dist/  (정적 HTML 163장 + OG + sitemap 163 URL; API 0회)
python3 scripts/verify_site.py   # 비밀값·JSON·프로필·메타·링크·v5 요구사항·OG·스크린샷 검증 (실패 시 exit 1)
```

- v5 업그레이드는 **이미 받아 둔 `data/snapshot.json`과 `data/raw/` 캐시만으로 빌드**했습니다. 새 API 호출은 0회입니다.
- `scripts/build_data.py`는 `GENRANK_API_KEY` 환경변수만 읽고, 키를 출력·기록하지 않습니다.
- 호출 간격 2.2초(분당 약 27회 < 대회 개발 트랙 30회/분), `429`/`503`은 `Retry-After`만큼 기다렸다가 최대 4회 재시도합니다.
- 응답은 `data/raw/`에 캐시합니다(`.gitignore`에 포함). 스냅샷에는 `week_start`, `previous_week`, `edition`, `methodology_version`, `generated_at`, 6개 AI 패널과 가중치, 카테고리별 상위 8개 브랜드(순위·점수·지난주 순위·최근 5주 기록·AI별 4주 언급 횟수·동반 언급·GenRank 링크·질문)가 들어갑니다.
- **지어낸 브랜드나 점수는 하나도 없습니다.** 회사 특징·연습 질문(`src/company_profiles.json`)만 공개 정보 기반 참고이며, 빌드가 프로필의 회사 이름·Q4 경쟁사(`rival`)가 스냅샷의 실제 `co_top`과 일치하는지 매번 검사합니다.

### 자동 주간 갱신

- `scripts/weekly-snapshot.yml` — GitHub Actions 템플릿. **매주 월요일 03:00 KST**(= 일요일 18:00 UTC, cron `0 18 * * 0`)에 `secrets.GENRANK_API_KEY`로 스냅샷을 받아 `data/snapshot.json`과 `dist/`를 다시 만들고 검증 후 커밋합니다.
- `.github/workflows/deploy-pages.yml` — `main` 브랜치 푸시 시 `build_site.py`·`verify_site.py`를 돌려 `dist/`를 GitHub Pages에 배포합니다.
- **새 주 알림**: 앱은 `data/snapshot.json`을 6초 타임아웃으로 다시 읽어 ① 파일의 `week_start`가 더 최신이면 「새 판 열기」 배너 ② 달력이 새 GenRank 주(일요일 시작)로 넘어갔으면 「GenRank.com 최신 순위 보기」 배너를 띄웁니다.

---

## 주제 18개

| 편성 | 주제 (GenRank.com key) |
| --- | --- |
| **기업·AI·테크·금융** (홈 탭과 연결) | 기업 및 회사 `orgs-companies` · AI 어시스턴트 및 챗봇 `software-ai-assistants` · 이동통신 `services-telecom-mobile` · 은행 및 뱅킹 `services-financial-banks` |
| **나머지 14개 주제** | 학습 및 스킬 개발 `activities-learning` · 스마트폰 및 태블릿 `products-electronics-phones` · 라이브 스트리밍 플랫폼 `software-entertainment-live` · e스포츠 `content-gaming-esports` · 모바일 게임 `content-gaming-mobile` · 영상 스트리밍 앱 `software-entertainment-videostreaming` · 외식 프랜차이즈 `services-restaurant-brands` · 카페 및 베이커리 `places-cafes` · 커피 `products-food-coffee` · 음식 배달 및 밀키트 `services-food` · 항공사 `services-travel-airlines` · 관광 명소 `places-travel-attractions` · 헬스장 `services-fitness-gyms` · 쇼핑 앱 및 오픈마켓 `software-ecommerce-shopping` |

모든 주제 페이지는 실제 순위 8곳을 회사 카드(`GenRank 원본 ↗` 포함)로 보여 주고, 그중 프로필이 있는 18곳은 맞춤 Q1·Q4, 나머지 126곳은 GenRank 실측 기반 문제로 4문제 퀴즈를 풉니다.

---

## 오류 처리 4종 · 빈 결과 · 느린 응답 · 저장소 비활성 처리 (v5·v7)

> **오류 처리 4종 요약** — ① **로딩(느린 응답)**: 140ms 넘으면 스피너 공지, 6초 타임아웃 안내 ② **딥링크/없는 회사**: `?company=invalid` 오류 패널(`다시 시도`/`홈으로`), 없는 정적 주소는 `404.html` ③ **스냅샷 fetch 실패·JSON 파싱 오류**: 오류 공지 + 페이지 내장 2026-12-20 데이터로 퀴즈 계속 ④ **`localStorage` 비활성**: 「저장 기능을 쓸 수 없어요」 패널, 퀴즈·결과·PNG·공유는 정상 동작. 브랜드 페이지도 payload 누락 시 `홈으로`가 `../../../index.html`로 동작합니다.

- **로딩**: 스냅샷 확인이 140ms를 넘기면 `최신 스냅샷을 확인하는 중이에요…` 스피너 공지. 첫 화면에 없는 회사 딥링크는 `.statepanel--loading` 스켈레톤 바 2줄과 `‘{q}’ 회사를 찾는 중이에요…`를 보여 준 뒤 찾으면 퀴즈를 시작합니다.
- **네트워크 실패**: 「최신 스냅샷 확인 실패 — 네트워크에 연결하지 못했습니다. 화면에 들어 있는 2026-12-20 데이터로 퀴즈는 그대로 진행됩니다.」 + **`다시 시도`** / **`홈으로`** 버튼. 퀴즈는 페이지에 들어 있는 데이터로 오프라인에서도 그대로 시작됩니다.
- **6초 타임아웃**: 「응답이 6초 안에 오지 않았습니다」 안내 + 다시 시도 / 홈으로.
- **JSON 오류**: 「스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다」 또는 「JSON 형식 오류」 안내 + 다시 시도 / 홈으로.
- **없는 회사**: `/index.html?company=invalid-xyz` → 「회사를 찾지 못했어요.」 패널 + **`다시 시도`** / **`홈으로`**. 정적 경로 `/c/없는키/`는 `dist/404.html`이 받아 요청 주소와 18개 주제 링크를 보여 줍니다.
- **`localStorage` 비활성**: 홈 상단 「저장 기능을 쓸 수 없어요. — 이 브라우저에서는 localStorage가 꺼져 있어 오답 복습·내 면접 준비함·메모가 저장되지 않습니다. 퀴즈·결과 카드·PNG 저장은 그대로 쓸 수 있어요.」 + **`다시 시도`** / **`홈으로`**. 저장 시도 시 `저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).`만 표시하고 앱은 계속 동작합니다.
- **페이지 데이터가 깨졌을 때**: 「페이지 데이터를 읽지 못했어요」 패널 + 다시 시도 / 홈으로.
- **동반 언급이 없는 엔티티**(샐러디, 탕화쿵푸마라탕, 갤럭시탭 S10 FE): 지어낸 경쟁사를 만들지 않고 Q2는 「AI 6곳 중 몇 곳이 언급했나요?」로, 면접 포인트는 **순위 이웃** 기준으로 자연스럽게 대체합니다.
- **키 보호**: `scripts/verify_site.py`가 `dist/`·`data/`·`scripts/`·`src/`·README 전체에서 API 키 접두사와 `GENRANK_API_KEY` 값을 검사해 하나라도 있으면 실패합니다. 브라우저는 API를 직접 호출하지 않습니다(키가 화면·네트워크에 나오지 않음).

---

## 디자인 근거 (v3 미학 유지 · v4 회사 우선 · v5 이어하기 · v6 정교화 · v7 정적 페이지·반전 발견)

“대중이 쓰기 쉽게, 간단하게, AI 티 없이”가 기준입니다.

- **색**: `#FAFAFA` 배경, `#FFFFFF` 카드 + `1px solid #E5E7EB`, `#111827` 먹색, `#4B5563`·`#5F6775`·`#6B7280` 회색, 강조색은 코랄 `#E05A2B` 하나. 작은 코랄 글자·주요 버튼 배경에는 같은 계열의 더 진한 `#B8431B`(흰 글자 5.4:1)를 써서 작은 글자도 AA 4.5:1 이상. 피드백에만 초록(`#15803D` on `#ECFDF5`)·빨강(`#B91C1C` on `#FEF2F2`)을 아주 좁게 씁니다. 그라데이션·유리 효과·하드 오프셋 그림자·점선 상자·이중 테두리 없음.
- **타이포**: Pretendard / Noto Sans KR / Noto Sans CJK KR 산세리프 하나. 숫자는 `tabular-nums`(순위·점수·D-day·날짜·비교 막대 값·D-day 칩·스파크라인 주차). 명조·모노 없음.
- **첫 화면(1280×800)**: 상단바 한 줄 → 히어로 두 줄 → `내 면접 준비함`(첫 방문엔 재방문 안내 바 한 줄, 저장 후엔 회사·D-day 카드) → 탭 세 개 → 회사 카드 3×2(6곳, 모두 접힘선 위) → 그 아래 「이번 주 AI 반전 발견 TOP 5」 2×2 헤어라인 카드(설명을 읽지 않아도 바로 퀴즈를 시작하는 감각 유지). 모바일 390×844에서는 준비함 + 2열 3행으로 같은 6곳이 이어지고 반전 카드는 1열 4장입니다.
- **회사 카드**: `이름` · `순위` · `분야` · `시작하기 →` · 아래 왼쪽 작은 `회사 페이지`(개별 브랜드 URL) · 오른쪽 작은 `GenRank 원본 ↗`. 모바일에서 두 링크 모두 28px 이상 터치 영역이며 서로 겹치지 않습니다. 호버/포커스/눌림 상태 전환.
- **브랜드 개별 페이지(v7)**: 상단바 → 브레드크럼(회사 고르기 / 주제 / 제52주) → 회사명 + 이번 주 순위·점수 요약 + `4문제 퀴즈 바로 풀기 →` → 2×2 실측 카드(순위·점수 / AI 6곳 편차 / 최근 4주 스파크라인 / 1위 경쟁사 격차) → 2장의 `면접 핵심 1줄`(공개 정보 기반 참고 · GenRank 실측) → `GenRank 원본 ↗` → 같은 주제 8곳 → 더 알아보기. JS를 켜면 이 정적 화면이 즉시 그 회사 1번 문제로 바뀝니다.
- **퀴즈 카드**: 회사명(+`· 오답 복습`) + `1 / 4` + 진행 막대 → `1번 · 핵심 사업·특징` → 질문 한 줄 → 보기 4개(A·B·C·D, 모바일 58px) → 즉시 피드백(AA 대비) → 큰 `다음 문제`.
- **결과 카드**: 점수 배지 + 회사명 → 핵심 사업·키워드 → 경쟁사 / AI 언급 현황 2단 → 데이터로 찾은 면접 포인트(코랄 막대 하나 + 회색 막대 / 데스크톱 2열·모바일 1열의 **AI 6곳 편차 카드 + 최근 4주 스파크라인 카드** / 근거 칩) → 바로 이어서 할 일 3개 카드 → 내 면접 준비함 → 연습 질문 → GenRank 원본 링크 → 버튼 4개 → 투명 안내 문구.
- **모바일 390×844 기준**: 최소 터치 영역 44px(탭·버튼·체크리스트·날짜 입력), 보기 58px, 비교 막대는 `이름 · 점수` 윗줄 + 막대 아랫줄의 2단 그리드라 긴 이름(`Samsung Electronics`)도 잘리지 않음, 모든 카드·그리드에 `minmax(0, 1fr)`와 `min-width: 0`으로 가로 넘침 0.
- **문구**: 「AI 기반」「한눈에」「인사이트」 같은 빈말 없이, 이 퀴즈에서 실제로 일어나는 일(4문제, GenRank 실측 값, 공개 정보 참고, 내 브라우저에만 저장)만 적었습니다.

---

## 검색 노출 · 정적 HTML

`python3 scripts/build_site.py`가 만드는 것:

- `dist/index.html` — 회사 고르기 홈. 6+12개 회사 카드(`회사 페이지`·`GenRank 원본 ↗` 포함), 18개 주제 링크, 히어로, `#prep-hub` 자리, **「이번 주 AI 반전 발견 TOP 5」 정적 카드 4건**(`#weekly-twists`), 푸는 법, 데이터 안내, 푸터가 **서버 렌더**되어 추가 요청 없이 바로 고를 수 있습니다. 퀴즈·결과·준비함은 같은 HTML에 들어 있는 페이지 데이터(`abd-page-data`)로 즉시 그립니다.
- `dist/c/{key}/index.html` — 18개 주제 페이지. 주제마다 다른 `<title>`, `<meta name="description">`, `og:*`, `canonical`, JSON-LD, 8곳 카드 SSR + `GenRank 원본 ↗` + `회사 페이지` 링크, `#prep-hub`, GenRank 주제·질문·8곳 링크, 다른 주제 17개.
- `dist/c/{key}/{slug}/index.html` — **144개 브랜드 개별 페이지**(총 정적 HTML **163개** = 홈 1 + 주제 18 + 브랜드 144). 각 페이지는 그 회사만의 `<title>`·`meta description`·`og:title`·`og:description`·`canonical`·JSON-LD(`WebApplication`+`WebPage`+`BreadcrumbList`)와 JS 없이도 보이는 실측 요약(순위·점수·지난주 변동·측정 주·AI 6곳 편차·최근 4주 추세 수치+SVG 스파크라인·경쟁사 격차·면접 핵심 1줄 출처 구분·`GenRank 원본 ↗`·같은 주제 8곳)을 담습니다. JS가 켜지면 그 회사 4문제로 즉시 진입합니다.
- `dist/og/home.png`·`.svg`, `dist/og/{key}.png`·`.svg` — 1200×630 공유 이미지(Pillow 생성 + SVG 원본).
- `dist/sitemap.xml`(**163개 URL** = 홈 1 + 주제 18 + 브랜드 144), `dist/robots.txt`, `dist/404.html`, `dist/favicon.svg`.
- `dist/assets/styles.css`, `dist/assets/app.js`, `dist/data/snapshot.json`, `dist/data/company_profiles.json`.

### 검증

```bash
python3 scripts/verify_site.py
python3 scripts/test_playwright.py   # playwright + chromium 필요
```

- **`verify_site.py` — 437/437 통과.** 비밀값 검사 · 스냅샷 유효성(18개 카테고리 × 8개 브랜드 × 5주 기록 × 6개 AI 표면) · `company_profiles.json` 유효성 · 모든 페이지 메타/OG/canonical/JSON-LD/상대 링크 · 홈 회사 고르기(6+12, 담배 브랜드 0) · 18개 주제 페이지(8곳 SSR 카드 + GenRank 링크) · 오해성 추천 빈도 문구 0건 · 결과 카드 `blog.naver.com` 0건 · OG 1200×630 · sitemap/robots/404 · 워크플로 템플릿 · README · 스크린샷 · **v5 추가 검사**(홈 18개·주제 144개 카드의 `GenRank 원본 ↗` 실제 `gr_url` 일치, `#prep-hub` 위치, app.js의 인사이트·준비함·오류/로딩 상태 구현과 하드코딩 0·새 API 호출 0, v5 CSS 클래스, README의 전체 `/api/v2/...` 경로 9개가 `build_data.py` 호출과 일치, v5 스크린샷 존재) · **v6 추가 검사 8개**(app.js의 `aiSpreadOf`·`trend4Of`·`sparkSvg`·첫 방문 재방문 바 구현, 하드코딩 숫자·브랜드 0 · 새 API 호출 0, 데이터 부족 시 조용한 생략 가드, v6 CSS 토큰·스파크라인·44px·`grid-template-areas`, **WCAG AA 텍스트 대비 7상(#15803D on #ECFDF5 4.8:1 · #B91C1C on #FEF2F2 6.2:1 · #B8431B on #FFFFFF/#FAFAFA · 흰 글자 on #B8431B · #5F6775/#6B7280 on #FAFAFA)**, README 갤러리 6장·디자인 시스템 표·배치 순서, v6 스크린샷 6장의 정확한 픽셀 크기(1280×800 · 390×844 · 1080×1350)) · **v7 추가 검사 24개**(144개 ASCII 슬러그·`sk-hynix` 결정성, 정적 HTML 정확히 163장(홈 1+주제 18+브랜드 144), `sitemap.xml` 163개 URL·중복 0, 144개 브랜드 페이지 각각의 고유 title/description/og:title·canonical·og:url·OG·JSON-LD·payload, JS 없는 첫 본문 실측 사실 일치(순위·점수·지난주 변동·측정 주·출처·면접 고지), AI 6곳 편차 최다/최소/편차 일치, 최근 4주 추세 수치+정적 SVG 스파크라인 일치, 경쟁사 격차·동반 답변 수 일치, 면접 핵심 1줄 출처 분리(프로필 18곳만 공개 정보 카드), `GenRank 원본 ↗`·홈/주제/같은 주제 7곳 링크·상대 링크 무결성, 163개 제목 전부 중복 0, 홈 반전 발견 4건 **스냅샷 144개 행에서 독립 재계산**한 값·링크·하단 문구 일치, 홈 18개·주제 144개 카드의 `회사 페이지` 링크, 브랜드 모드 app.js 자동 시작·깨끗한 공유 주소·결과 브랜드 페이지 링크, v7 CSS 클래스·금지 클리셰 0, README v7 갤러리 8장·163p 섹션·배치 순서·v7 스크린샷 8장 정확한 픽셀 크기).
- **`test_playwright.py` — 186/186 통과.** 기존 90개(데스크톱 1280×800 회사 고르기 접힘선 위·탭 전환, SK하이닉스 Q1 오답 → Q2~Q4 정답 → 3/4 결과, 즉시 피드백, PNG 1080×1350 다운로드, 공유·질문 복사·다시 풀기·다른 회사 풀기, `?company=nvidia` 4/4·`chatgpt`, 맘스터치 일반 4문제·샐러디 대체 문제, 404, 네트워크 실패 오프라인 시작, `/ai-blind-draft/` 하위 경로, 모바일 390×844, 18개 주제 페이지) + **v5 48개** + **v6 19개** + **v7 29개**: 홈 「이번 주 AI 반전 발견 TOP 5」 2×2 헤어라인 카드 4장이 144개 행 재계산 결과·브랜드 페이지 링크·하단 문구와 일치, 카드 클릭 → 스포애니 브랜드 페이지 자동 퀴즈 진입, 홈 `회사 페이지` 18개 링크, 카드 클릭 → `/c/orgs-companies/sk-hynix/` 자동 Q1, 브랜드 페이지에서 4/4 → 결과 교차 카드·전용 페이지 링크·깨끗한 공유 주소(`?company=` 없음)·다시 풀기·다른 회사 고르기(홈 이동), 비프로필 브랜드(Genshin Impact) 일반 4문제·정직한 GenRank 실측 결과, JS 없는 브랜드 페이지 정적 사실(순위·점수·AI 6곳 편차·4주 수치·경쟁사 격차·출처 라벨 2종)과 퀴즈 숨김, 비프로필 스포애니 페이지 공개 정보 카드 0, 주제 페이지 8개 `회사 페이지` 링크 → 클릭 자동 퀴즈, **144개 브랜드 URL 전부 직접 진입해 각 회사 1 / 4 자동 시작(오류 0)**, 모바일 390×844에서 `회사 페이지`+`GenRank 원본 ↗` 28px 이상·겹침 0·2열 유지·반전 카드 4장 겹침/넘침 0·카드 클릭 → 브랜드 페이지 자동 퀴즈·모바일 결과 2단 비교 막대·스파크라인·교차 카드·전용 페이지 링크가 카드 안에 들어옴).

---

## 프로젝트 구조

```
projects/ai-blind-draft/
├── README.md
├── site.config.json            # base_url / repo_url / 참가 정보
├── requirements.txt            # pillow (OG PNG용)
├── .gitignore                  # data/raw/ 등
├── data/
│   ├── snapshot.json           # 실제 GenRank.com API v2 데이터 (커밋 대상)
│   └── raw/                    # API 원본 캐시 (git 제외)
├── scripts/
│   ├── build_data.py           # API → snapshot (키는 환경변수만)
│   ├── build_site.py           # snapshot + profiles → dist (SSR 회사 카드·주제·메타·sitemap·404·OG)
│   ├── og_images.py            # 1200×630 v4 PNG + SVG (4문제 칩)
│   ├── verify_site.py          # 비밀값·JSON·프로필·메타·링크·v5·v6·v7 요구사항 검증 (437 checks)
│   ├── screenshots.py          # docs/screenshots + downloads/v6-*.png·v7-*.png 재생성 (Playwright)
│   ├── test_playwright.py      # 4문제 흐름·v5·v6·v7 기능·오류/로딩·PNG·하위 경로·모바일 테스트 (186 checks)
│   ├── weekly-snapshot.yml     # 주간 자동 갱신 워크플로 템플릿 (.github/workflows/에 배포됨)
│   └── deploy-pages.yml        # GitHub Pages 배포 워크플로 템플릿 (.github/workflows/에 배포됨)
├── src/
│   ├── company_profiles.json   # 공개 정보 기반 회사 18곳 (핵심 사업·키워드·Q1·Q4)
│   ├── styles.css              # v6 minimal UI (v3 팔레트 유지 · WCAG AA 코랄 잉크 · 모바일 44px · 스파크라인)
│   └── app.js                  # 4문제 퀴즈·즉시 피드백·면접 포인트·AI 6곳 편차·4주 스파크라인·준비함·Canvas 1080×1350
├── dist/                       # 빌드 산출물 (정적 사이트 전체)
└── docs/screenshots/           # v7 갤러리 8장 + v6 갤러리 6장 + 데스크톱·인사이트·다음 단계·준비함·퀴즈·결과·모바일·면접 카드 PNG
```

빌드 요구사항: Python 3.10+ (`build_data.py`·`build_site.py`는 표준 라이브러리만, OG PNG에 `pillow`, 한국어 글꼴 `fonts-noto-cjk` 또는 `ABD_FONT_SANS` 경로).  
스크린샷·Playwright 테스트에는 `playwright`와 Chromium이 필요합니다. 리눅스 컨테이너에 `/etc/fonts/fonts.conf`가 없으면 두 스크립트가 임시 fonts.conf로 `Noto Sans CJK KR`을 잡아줘서 한글이 픽셀 폰트(Unifont)로 떨어지지 않습니다. (공유 라이브러리가 없는 컨테이너에서는 Chromium 실행 시 `LD_LIBRARY_PATH`로 `libnspr4`·`libnss3`가 있는 폴더를 지정합니다.)

---

## AI 도구 사용 고지

- 이 작품은 **안효준(참가 번호 0249)** 이 기획·제작했으며, **Pickle(AI 어시스턴트)** 을 코드 작성·빌드·테스트·UI 구성 보조 도구로 사용했습니다. 아이디어(면접 전날 회사별 30초 퀴즈로 바꾸기), 회사 선정, 4문제 구성, v4·v5 문구·디자인 방향은 참가자가 정했고, 코드 작성·데이터 파이프라인·빌드·테스트·UI 구성은 Pickle의 도움을 받았습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다.
- 외부 코드·이미지·음악은 쓰지 않았습니다(폰트는 시스템의 Noto Sans CJK, 아이콘은 전부 CSS/인라인 SVG). OG 이미지·면접 카드 PNG는 모두 코드가 그립니다.
- 데이터는 GenRank.com API v2를 대회 규정에 맞게 출처를 밝혀 사용합니다. **GenRank.com은 이 퀴즈를 운영·보증하지 않는 공식 서비스가 아닙니다.** 브랜드 순위는 GenRank.com의 측정 결과이며 이 퀴즈의 평가가 아닙니다. 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.
- API 키는 저장소·화면·산출물 어디에도 들어 있지 않으며, 주간 갱신은 GitHub Actions Secret으로만 전달됩니다.

---

## 알려진 한계 / 다음 단계

- 스냅샷 갱신은 주간 워크플로가 담당합니다. 현재 배포된 빌드는 `2026-12-20` 측정 주 기준이며, 새 주가 시작되면 화면 배너로 안내합니다. 주간 자동 갱신을 켜려면 저장소 Secret `GENRANK_API_KEY`를 한 번 등록해야 합니다.
- `src/company_profiles.json`의 Q4 문제는 2026-12-20 스냅샷의 실제 1순위 동반 언급 경쟁사(`co_top`)를 기준으로 썼습니다. 이후 주간 갱신에서 `co_top`이 바뀌면 빌드가 그 회사의 Q4를 GenRank 실측 기반 일반 문제로 자동 대체합니다.
- 「내 면접 준비함」·오답 복습·메모·이전 기록은 서버가 없는 정적 앱이므로 **그 브라우저의 `localStorage`에만** 저장됩니다(다른 기기·브라우저와 동기화되지 않고, 브라우저 데이터를 지우면 함께 지워집니다).
- 홈 `기업` 탭은 `orgs-companies` 상위 6곳(담배 브랜드 제외)으로 고정되어 있습니다. 다음 갱신 때 상위 8곳 구성이 크게 바뀌면 `src/company_profiles.json`의 `tabs.company.ids`도 함께 확인하는 것이 좋습니다.
- 면접 카드 PNG는 브라우저 폰트로 그리므로 기기에 따라 굵기 표현이 조금 다를 수 있습니다. 아주 긴 이름/문장은 2~3줄에서 `…`로 잘립니다.
- 공개 저장소(`https://github.com/ahnhyojune1234/ai-blind-draft`)와 GitHub Pages 라이브 배포(`https://ahnhyojune1234.github.io/ai-blind-draft/`)는 v7 기준으로 로컬 빌드·검증(verify 437/437 · Playwright 186/186) 후 커밋·푸시·배포합니다. 공모전 재제출은 사용자 확인 후 진행합니다. 남은 일(사람이 직접): ① 저장소 Secret `GENRANK_API_KEY` 등록(주간 자동 갱신용, 선택) ② v7 시연 영상(`downloads/ai-blind-draft-v7-demo.mp4`) YouTube 업로드 ③ 공모전 개발 트랙 최종 재제출.
- 스크린샷·Playwright 테스트를 다시 돌리려면 `pip install playwright pillow`와 `python3 -m playwright install chromium`이 필요합니다(사이트 빌드에는 불필요).
