# 반씩 살기 v16.7 — 기숙사·자취 첫 입주 전날 밤, 둘이 3분 만에 쓰는 방 규칙 합의서

GenRank.com 개발·영상 공모전 2027 · 개발 트랙 참가 번호 **0249** · 제작 안효준
라이브: https://ahnhyojune1234.github.io/ai-blind-draft/ · GitHub: https://github.com/ahnhyojune1234/ai-blind-draft

한 줄 요약: 기숙사·자취 첫 입주 전날 밤, 첫 화면의 닫힌 방 문에서 **[똑똑, 방 침범 바로 보기]**를 한 번 누르면 10초 방 침범 시뮬레이터로 내려가요. 생활 패턴 8가지를 고르면 두 사람의 답 차이에 GenRank.com 6개 화면의 4주 언급 표와 5주 순위 추이를 교차해 만든 **생활 갈등 위험지수 r → 합의 가중치 w**를 곱해 싸움 위험 지수(0~100), 부딪히는 3곳, 합의 1순위 후보를 계산하고, 서명란·직인이 있는 **방 규칙 합의서 PNG(1080×1718)**, **판결 영수증 PNG(1080×1350)**, **.ics 일정 4종**, **단톡방 문구 복사**를 만들어 줘요. v16.7은 **주간 재점검 리마인더 `.ics`(매주 월요일 08:00 반복, `RRULE:FREQ=WEEKLY`)**, **지난 방문 점수·날짜 대비 변화 한 줄 비교**, **가중치 미적용(단순 평균) vs 실측 가중 w 교차 비교**를 더한 버전이에요. 합의서 문서 번호는 `제 v16.7-20261220-42호`입니다.

## 프로젝트 소개

반씩 살기는 로그인도 서버 저장도 없이 브라우저에서 바로 쓰는 룸메이트 방 규칙 합의 도구예요. 답은 링크(`#me=…&b=…`)에만 담기고, GenRank.com API v2의 주간 실측 데이터(측정 주 `2026-12-20`, 제2026-52주)를 빌드 타임에 `data/snapshot.json`으로 받아 계산에 사용합니다.

- **3분 합의서**: 생활 패턴 8문항(수면·청소·소음·야식·냉난방·손님·예산·빨래) → 두 사람 답 차이 `dᵢ` × 실측 가중치 `wᵢ` → 싸움 위험 지수, 부딪히는 3곳, 합의 1순위 후보, 타협 규칙, 합의서 PNG.
- **10초 방 침범 시뮬레이터**: 첫 화면 방 평면도(SVG)에서 생활 침범 칩 6종(새벽 2시 치킨·주말 아침 청소기·새벽 스탠드·친구 3명 외박·창문 닫고 라면·이어폰 안 낀 영상)과 4방향 빠른 선택(절대 안 돼 ×3 · 곤란 ×2 · OK ×1 · 상관없음 0×)으로 점수·평면도·추천 조항을 즉시 갱신.
- **10초 갈등 판결소**: 사건 6종 × 주장 2명 × 상황 3종 = 36가지 판결, 판결 영수증 PNG, 이번 달 판결 장부.
- **다시 찾아오는 구조**: 주간 재점검 리마인더 `.ics`, 이번 달 체크판, 지난 방문 대비 점수 변화 한 줄(`revisit-delta`), 결과 화면의 지난 합의서 대비 변화 한 줄(`result-last-delta`).

## 빠른 실행

```bash
python3 scripts/build_site.py && python3 scripts/verify_site.py    # 정적 빌드(67 HTML·65 OG) + 검증 **286 / 286 통과**
python3 scripts/test_playwright.py                                 # 브라우저 E2E **356 / 356 통과**
python3 -m http.server 8000 --directory dist                       # http://localhost:8000/ 미리보기
python3 scripts/measure_phone.py                                   # 6폭 × 8화면 = 48회 실측 → docs/phone.md · docs/phone-v167.json
python3 scripts/screenshots_v167.py                                # v16.7 화면·PNG 캡처 10장 → docs/screenshots/v16-7-*.png (+ downloads/ 미러)
```

주간 스냅샷 갱신만 따로 돌릴 때: `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/fetch_snapshot.py` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` (아래 "주간 갱신 구조" 참고).

## 사용하는 GenRank API v2 경로

- Base: `https://www.genrank.com/api/v2` · 한국어 `language=ko` · 인증은 `GENRANK_API_KEY` 환경변수만 사용합니다(`scripts/build_data.py`의 `Authorization: Bearer` 헤더 — 키는 출력·파일·로그·저장소 어디에도 남기지 않음).
- 호출 간격 **2.2초**(`MIN_INTERVAL = 2.2`), 요청 타임아웃 **45초**(`REQUEST_TIMEOUT = 45`), 429/503은 `Retry-After`만큼 대기 후 최대 **4회** 재시도(`MAX_RETRIES = 4`), 연결 실패는 5초 뒤 재시도. 원본 응답은 git-ignore된 `data/raw/`에 캐시합니다.
- **한 번의 갱신 = 28회 호출 = 지수 4회 + 카테고리 6곳 × 4회.** 이 8개 경로는 `data/snapshot.json`의 `fetch.endpoints`에 그대로 기록됩니다(`calls_this_run` 0 · `cache_hits_this_run` 28 · `built_from_cache` true — 2026-12-20 스냅샷은 캐시에서 빌드).
- `{key}` 6개: `products-health-sleep` · `products-home-cleaning` · `services-food` · `places-study-cafes` · `software-entertainment-videostreaming` · `products-home-air`.

| # | 메서드 · 경로 | 호출 횟수 | 스냅샷 저장 필드 (`data/snapshot.json`) | 화면 사용처 |
|---:|---|---:|---|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | `week_start` · `previous_week` · `next_week` · `edition` | 측정 주 표기(2026-12-20 · 제2026-52주 · 다음 주 2026-12-27) |
| 2 | `GET /methodology?language=ko` | 1 | `methodology_version` · `methodology_url` · `methodology_next` | 푸터·측정 주 표·판결소 안내(측정 방법 v7.2, 다음 v7.3) |
| 3 | `GET /models?language=ko` | 1 | `surfaces` 메타(화면 표시에는 미사용) | 화면 이름 표기 보조 |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | `categories[].key`·`name`·`name_en`·`level` 검증 | 카테고리 페이지 6곳 |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | `categories[].brands[]`(순위·지수·지난주 순위·`gr_url`) | 후보 카드 9개·브랜드 페이지 48개·판결소 1·2위 격차·합의 1순위 |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | `categories[].history_weeks` · `brands[].history[]` | 5주 순위 추이·4주 변동 `vol`·실측 발견 3·4·5주 1위 변동 |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | `categories[].questions[]`(질문 3개 · `gr_url`) | 질문 링크 18개(카테고리 페이지) |
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | `categories[].matrix`(4주 창 · 6개 화면 × 상위 8개 브랜드 언급 수 · `coverage`) | 화면 분열 `split`·단독 언급 `solo`·위험지수 `r`·가중치 `w`·화면 커버리지·교차 파생 지표 |
|  | **합계** | **28** | `fetch.endpoints`에 8개 경로 기록 | |

- **브라우저 쪽 fallback**: 앱은 위 8개 경로를 직접 부르지 않고 `data/snapshot.json` 하나만 불러옵니다(`fetch` 1회). 1.2초 넘으면 "시간이 걸리고 있어요", 8초 타임아웃(`AbortController`) 또는 HTTP·네트워크 실패면 실패 배너 + [다시 불러오기]가 뜨고, 결과는 첫 HTML `#bs-state`에 박힌 2026-12-20 실측 위험 가중치로 그대로 계산됩니다(규칙·합의서 PNG·`.ics`·체크판 계속 동작). 빌드 타임 갱신이 실패하면 `scripts/build_data.py`는 기존 `data/snapshot.json`을 덮어쓰지 않습니다.

**실패 시 화면 문구 4종 (실제 코드 원문)**

| 상황 | 화면에 나오는 말 |
|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. |
| 느린 응답 (1.2초) | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. |
| 8초 타임아웃 · API 실패 | GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. [다시 불러오기] |

## 모바일 화면 (390×844)

| ![v16.7 홈 모바일](docs/screenshots/v16-7-home-mobile.png) | ![v16.7 시뮬레이터 3칩](docs/screenshots/v16-7-simulator-3chips.png) | ![v16.7 결과 주간 재방문](docs/screenshots/v16-7-result-weekly-mobile.png) | ![v16.7 재방문 비교](docs/screenshots/v16-7-revisit-mobile.png) |
|---|---|---|---|
| 첫 화면 390×844 — 닫힌 방 문·한 줄 발견·문 버튼·6개 카테고리 r 미니 요약·[내 답 고르기 시작 · 3분](아래 끝 828.2px, 844px 안) | 침범 칩 3개(스탠드·청소기·치킨) → 무채색 도면 위 **침대 1에 닿은 붉은 침범만**(`#b91c1c`) · 점수 55 · 요약 아래 도면 추정 거리·가정 시간 | 모바일 결과 — 다음 행동 3단계 + [단톡방 문구 복사] + [주간 재점검 리마인더 .ics 저장](매주 월요일 08:00 반복) | 재방문 화면 — `banssik.v16.last` 기록과 비교한 "지난 방문 대비 지난번(2026년 12월 29일) 45 → 지금 55 (+10) · 1순위 수면 유지" |

데스크톱 첫 화면(1280×800) · 교차 파생 지표 절(`#derived`) · 결과 다음 행동(단톡방 문구 복사 + 주간 재점검 리마인더 `.ics`) · 합의서 PNG(문서 번호 `제 v16.7-20261220-42호`) · 판결 영수증 PNG(1080×1350) · 4방향 빠른 선택(390×844):

| ![v16.7 첫 화면 데스크톱](docs/screenshots/v16-7-home-desktop.png) | ![v16.7 교차 파생 지표](docs/screenshots/v16-7-derived-desktop.png) | ![v16.7 결과 다음 행동](docs/screenshots/v16-7-result-nextsteps.png) |
|---|---|---|
| ![v16.7 합의서 PNG](docs/screenshots/v16-7-exported-contract.png) | ![v16.7 판결 영수증 PNG](docs/screenshots/v16-7-verdict-receipt.png) | ![v16.7 4방향 빠른 선택](docs/screenshots/v16-7-swipe-mobile.png) |

- v16.7 실제 화면·PNG 캡처 10장은 `docs/screenshots/v16-7-*.png`와 `downloads/v16-7-*.png`에 같은 파일이 있습니다(`scripts/screenshots_v167.py`).
- 이전 버전 캡처는 `docs/screenshots/`에 기록용으로 보관합니다 — v16-6 7장(`v16-6-home-desktop.png` · `v16-6-home-mobile.png` · `v16-6-simulator-3chips.png` · `v16-6-swipe-mobile.png` · `v16-6-verdict-receipt.png` · `v16-6-exported-contract.png` · `v16-6-result-nextsteps.png`), v16-5 7장 , v16-4 5장, v16-3 14장, v16-2 13장. 대표 보관 파일: `docs/screenshots/v16-5-result-nextsteps.png`, `docs/screenshots/v16-4-home-mobile.png`, `docs/screenshots/v16-3-home-desktop.png`, `docs/screenshots/v16-3-home-mobile.png`, `docs/screenshots/v16-3-simulator-mobile.png`, `docs/screenshots/v16-3-verdict-receipt.png`, `docs/screenshots/v16-3-exported-contract.png`, `docs/screenshots/v16-2-home-desktop.png`, `docs/screenshots/v16-2-result-agreement.png`, `docs/screenshots/v16-2-findings.png`.

**반응형 실측 표 (`python3 scripts/measure_phone.py`, `docs/phone.md` · `docs/phone-v167.json`)**

Playwright(Chromium)로 폭 **320 · 360 · 390 · 412 · 768 · 1280**에서 화면 8장(첫 화면 · 결과 · 판결소 홈 `#court` · 판결소 안내 · 상황 · 카테고리 · 사용 안내 · 안 될 때 안내)을 매번 다시 잽니다 = **6폭 × 8화면 = 48회**.

| 항목 | 실측값 |
|---|---|
| 가로 넘침 | 48회 중 **0 / 48** (`documentElement.scrollWidth − innerWidth ≤ 1px`) |
| 가장 낮은 단추·입력칸 높이 | **44px** (주요 단추 `.btn` 48px, 설문 선택지 `.opt` 56px, 침범 칩 `.chip`·샘플 룸메 `.preset`·4방향 단추 44px+) |
| 가장 낮은 글자 대비 | **5.71:1** (붉은 「반씩」 도장 `#B03A2E` on 종이 `#FAF9F6`, 기준 4.5:1) · 활성 칩 `#FFFFFF` on `#b91c1c` **6.47:1** · 보조 글씨 `#5F5C55` on 종이 6.33:1 |
| 첫 화면 390×844 | `#knock-finding` 위 **134.7px** · `#knock-btn` 위 **305.9px** · `#knock-cats` 위 **370.9px** · `.hero-title` 위 **465.7px** · `#start-btn` 위 **780.2px**(아래 끝 828.2px, 844px 안) · `#hero-plan svg` 위 1185px |
| 첫 화면 390×844 (아래쪽) | `#hero-derived-compare` 위 **2175.3px**(높이 63.3px) · `#quick-card` 위 **2408.4px** · 4방향 단추 최소 높이 **52px** · 최소 너비 97.7px |
| 첫 화면 1280×800 | `#start-btn` 위 **792px** · `#hero-score` 아래 끝 683px · `#agree-open` 아래 끝 1081px |
| 글꼴·행간 | 제목 `Hahmlet` 600~900, 본문 산세리프 17px(모바일 16px), 본문 행간 1.65 · 히어로 제목 `clamp(60px, 7.2vw, 100px)` |

## 데이터 계산 방식 — 교차 파생 지표

GenRank.com의 개별 카테고리 페이지는 카테고리 하나의 주간 순위·지수·질문을 보여 줍니다. 이 프로젝트는 6개 화면(GPT-6 Luna · Naver AI Briefing · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Tab)의 4주 화면별 언급 표(`/categories/{key}/matrix`)와 5주 순위 추이(`/categories/{key}/history`)를 **서로 교차**해 카테고리마다 하나의 숫자로 다시 계산하고, 그 숫자를 두 사람의 답에 곱합니다.

```
화면 분열  split = 1 − (상위 8개 브랜드의 평균 화면 커버리지 ÷ 6)
4주 변동   vol   = 평균( min(|이번 주 순위 − 4주 전 순위|, 20) ) ÷ 20
단독 언급  solo  = (1개 화면에서만 언급된 상위 8개 브랜드 수) ÷ 8
생활 갈등 위험지수  r = (split + vol + solo) ÷ 3 × 100          (0~100)
합의 가중치        w = 0.5 + r ÷ 100                           (0.500 ~ 1.500)
싸움 위험 지수  = round( Σ 두 사람 답 차이 dᵢ × wᵢ ÷ Σ wᵢ )     (0~100)
부딪히는 3곳   = dᵢ × wᵢ 가 큰 순서 상위 3개
```

**6개 카테고리 r · w 교차 표 (2026-12-20 스냅샷에서 직접 계산)**

| 카테고리 | 화면 분열 `split` | 4주 변동 `vol` | 단독 언급 `solo` | 생활 갈등 위험지수 `r` | 합의 가중치 `w` | 원본 |
|---|---:|---:|---:|---:|---:|---|
| 수면 용품 (`products-health-sleep`) | 35.4 | 23.8 | 12.5 | **23.9** | **0.739** | https://www.genrank.com/ko-kr/c/products-health-sleep |
| 세제 및 청소용품 (`products-home-cleaning`) | 29.2 | 21.3 | 0.0 | 16.8 | 0.668 | https://www.genrank.com/ko-kr/c/products-home-cleaning |
| 음식 배달 및 밀키트 (`services-food`) | 2.1 | 13.8 | 0.0 | 5.3 | 0.553 | https://www.genrank.com/ko-kr/c/services-food |
| 공기청정기 및 냉난방 가전 (`products-home-air`) | 4.2 | 10.0 | 0.0 | 4.7 | 0.547 | https://www.genrank.com/ko-kr/c/products-home-air |
| 스터디카페 및 독서실 (`places-study-cafes`) | 6.3 | 7.5 | 0.0 | 4.6 | 0.546 | https://www.genrank.com/ko-kr/c/places-study-cafes |
| 영상 스트리밍 앱 (`software-entertainment-videostreaming`) | 0.0 | 1.9 | 0.0 | 0.6 | 0.506 | https://www.genrank.com/ko-kr/c/software-entertainment-videostreaming |
| **평균** | | | | 9.3 | 0.593 | |

- `공용 물건 예산` 영역은 연결된 측정 카테고리가 없어 6개 카테고리 평균 r(9.3 · w 0.593)을 씁니다.
- 48개 브랜드 중 6개 화면 모두가 말한 브랜드는 28 / 48(58%)이고, 수면 용품은 **0 / 8**입니다.

**가중치 미적용(단순 평균) vs 실측 가중 w — 실제 2인 응답 3쌍** (기준 답 `[2,2,2,2,2,2,2,2]`, 상대는 샘플 룸메)

| 샘플 룸메 | 단순 평균 점수 | 실측 가중 점수 (차이) | 단순 평균 1~3순위 | 실측 가중 1~3순위 | 달라진 점 |
|---|---:|---:|---|---|---|
| 야행성 룸메 | 42 | **42** (0) | 수면 · 소음 · 손님·귀가 | 수면 · 빨래·쓰레기 · 소음 | 빨래·쓰레기 4위→2위, 소음 2위→3위, 손님·귀가 3위→4위 |
| 깔끔주의 룸메 | 28 | **29** (+1) | 청소 · 소음 · 야식·배달 | 청소 · 빨래·쓰레기 · 수면 | 빨래·쓰레기 4위→2위, 수면 4위→3위, 소음 2위→4위, 야식·배달 3위→4위 |
| 배달파 룸메 | 41 | **40** (−1) | 야식·배달 · 손님·귀가 · 예산 | 예산 · 야식·배달 · 손님·귀가 | 예산 3위→1위, 야식·배달 1위→2위, 손님·귀가 2위→3위 |

- **단순 평균 1순위가 실측 가중에서 바뀌는 실제 예**: 기준 답 `[2,2,2,2,2,2,2,2]` vs `[1,2,1,1,1,1,1,2]` → 답 차이 `[29, 0, 33, 33, 33, 33, 33, 0]`. 단순 평균 **24점** · 1~3순위 소음 · 야식·배달 · 냉난방 → 실측 가중 **23점** (−1) · 1~3순위 **수면 · 예산 · 야식·배달**. 수면은 답 차이 29로 33인 영역들보다 작지만, 수면 용품 w 0.739가 가장 커서 실측 가중 1순위로 올라옵니다.
- **전체 답 조합 검산** — 4^8 = 65,536개 조합(차이 0인 1개 제외 → **65,535개**)을 모두 계산하면: 점수가 달라지는 조합 **44,111개(67.3%)** · 1순위가 달라지는 조합 **16,166개(24.7%)**(그중 15,682개는 단순 평균에서 동률이던 1순위가 실측 w로 갈린 경우) · 1~3순위 구성이 달라지는 조합 **38,285개(58.4%)** · 순서까지 달라지는 조합 55,232개(84.3%) · 단순 평균 1순위의 답 차이가 더 컸는데도 실측 가중에서 1순위가 바뀐 조합 **484개(0.7%)** — 모두 수면이 1순위로 올라온 경우입니다.
- 이 표는 첫 화면 `#derived` 절에 그대로 있고, 홈 시뮬레이터(`#hero-derived-compare`)와 결과 화면(`#derived-compare` · `derived-line` · `derived-note`)은 지금 고른 답에서 같은 비교를 실시간으로 다시 계산합니다.
- **구분**: GenRank 실측은 가중치 w와 원천 지표(순위·지수·화면별 언급 수)이며, 시뮬레이터의 거리·방해 시간(예: 침대 1까지 2.2m·다시 잠들기 20분)은 표시용 도면 추정치예요.
- 계산 코드: `scripts/build_site.py`의 `compute_risk()` · `compute_derived()` · `compute_sim()`, `src/app.js`의 `computePair()` · `computeSim()` · `derivedCompareHtml()`.

## 오류 처리

| 오류 종류 | 화면에 나오는 말 | 코드 위치 (`src/app.js` 2,608줄 기준) |
|---|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] | `renderResult()` — 1225행~ |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | `candidatesHtml()` — 1099행~ |
| 느린 응답 (1.2초) · 8초 타임아웃 · API 실패 | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. / GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. … [다시 불러오기] | `loadSnapshot()` — 259행~ (`slowTimer` 1,200ms · `AbortController` 8,000ms) · `dataStatusHtml()` — 1065행~ |
| 잘못된 공유 링크 (`#me=`, `#b=`) | 공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] | `route()` · `decToken()` (v1. 접두사·base64url·8개 값 1~4 검증) |
| 체크판 `localStorage` 손상·차단 | 저장된 체크판을 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요. | `readBoard()` 1316행~ · `openBoard()` 1327행~ · `saveBoard()` 1928행~ |
| 판결 장부 `localStorage` 손상·차단 | 저장된 판결 장부를 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요. | `readCourtLedger()` 2006행~ · `loadCourtLedger()` 2018행~ · `ledgerHtml()` 2039행~ · `saveCourtVerdict()` 2288행~ |
| 클립보드 복사 차단 | 복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요. (읽기 전용 입력칸 `#chat-fallback` · `#court-chat-fallback`) | `copyChatText()` — 2533행~ |
| **지난 방문 기록** `localStorage` 손상 (v16.7) | 지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요. | `readLast()` 758행~ (`banssik.v16.last` 키만 지우고 새로 저장) |
| 화면 그리기 예외 | 화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요. | `render()` try/catch — 963행~ |

- 같은 안내 표가 첫 화면 `#trouble`(12행)과 `guide/trouble.html`(13행, 코드 위치·설명 포함)에 있습니다.
- 실패해도 규칙 선택·합의서 PNG·`.ics` 4종·체크판·판결소는 그대로 동작합니다.

## 주간 갱신 구조

- GenRank.com은 매주 일요일 0시(KST)에 새 측정 주를 시작해 월요일 새벽에 결과를 마칩니다. 이 사이트는 **매주 월요일 03:00 KST(UTC 일요일 18:00)**에 GitHub Actions 워크플로 `.github/workflows/refresh-data.yml`(저장소 사본 `scripts/refresh-data.workflow.yml`)로 새 측정 주를 다시 계산합니다.
- 순서: `python3 scripts/fetch_snapshot.py`(= `scripts/build_data.py --refresh` 실행) → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` → `data/snapshot.json` + `dist/` 커밋·push → `deploy-pages.yml`이 GitHub Pages 배포. 필요한 저장소 시크릿은 `GENRANK_API_KEY` 하나이며 키는 환경변수에서만 읽습니다.
- 기준 측정 주 **2026-12-20**(제2026-52주), 다음 측정 주 **2026-12-27**, 측정 방법 v7.2(다음 v7.3).
- 새 측정 주가 나오면 `data/snapshot.json`·`#week` 표·가중치 r·w·합의 1순위 후보·교차 파생 지표가 모두 다시 계산됩니다. (이번 v16.7 작업은 로컬 제작이라 추가 API 호출 0회 — 기존 2026-12-20 스냅샷을 그대로 씁니다.)
- **다시 찾아오게 하는 장치**:
  - 결과 화면 다음 행동 영역과 이번 달 체크판에 **주간 재점검 리마인더 `.ics`** 버튼(`#save-ics-weekly` · `#board-ics-weekly`, `buildWeeklyIcs()` 1884행~). 매주 월요일 08:00(KST) 시작, `RRULE:FREQ=WEEKLY;BYDAY=MO` 반복, 설명에 합의서 다시 보기 링크 포함.
  - 기존 `.ics` 3종 유지: 청소·쓰레기 당번(8주 16 VEVENT), 1개월 뒤 재점검, 밤 10시 55분 소등 전 체크(14일).
  - 이 기기의 `localStorage` `banssik.v16.last`에 마지막 점수·날짜·1순위를 저장(`writeLast()` 772행~)하고, 재방문 시 첫 화면 `#revisit-delta`("지난 방문 대비" 한 줄)와 결과 화면 `#result-last-delta`("지난번 합의서 → 지금")로 변화를 보여 줍니다.
  - 이번 달 체크판(`banssik.v16.board`), 판결 장부(`banssik.v16.court`), 시뮬레이터 상태(`banssik.v16.sim`) 유지.

## 주요 기능과 화면

| 영역 | 내용 | 코드·요소 |
|---|---|---|
| 첫 화면 문 | 닫힌 방 문 SVG → [똑똑, 방 침범 바로 보기] 원버튼 → 시뮬레이터로 스크롤 | `#knock` · `#knock-btn` · `#knock-finding` · `#knock-cats` · `#revisit` |
| 10초 방 침범 시뮬레이터 | 생활 침범 칩 6종(44px+) · 샘플 룸메 3종 · **무채색 도면 + 침대 1에 닿은 활성 침범만 `#b91c1c`** · 도면 눈금 체감 단위(`sense-unit`) · 가중치 미적용 vs 실측 가중 비교 | `#hero-plan` · `#hero-summary` · `#hero-sense-note` · `#hero-derived-compare` · `computeSim()` |
| 4방향 빠른 선택 | ↑ 절대 안 돼 ×3 · ← 곤란 ×2 · → OK ×1 · ↓ 상관없음 0× — 같은 `computeSim` 엔진에 배수 적용 | `#quick` · `#quick-up` · `#quick-left` · `#quick-right` · `#quick-down` |
| 3분 합의서 | 답 8개를 URL 해시 `#me=…&b=…`로 전달 · 싸움 위험 지수 · 부딪히는 3곳 · 합의 1순위 후보 · 타협 규칙 · 반반 예산 | `#start` · `#next-steps` · `#derived-compare` |
| 10초 갈등 판결소 | 사건 6종 × 주장 2 × 상황 3 = 36가지 · 실측 r 밴드(높음 ≥15 · 중간 ≥5 · 낮음 <5) · 판결 장부 · 영수증 PNG | `#court` · `#court-next-steps` · `guide/court.html` |
| 합의서·영수증 PNG | 합의서 1080×1718(문서 번호 `제 v16.7-20261220-42호`, 원형 「반씩」 직인, 서명란) · 판결 영수증 1080×1350(절취선·붉은 직인 「판결 확정」) | `paintContract()` 1483행~ · `paintReceipt()` · `#save-png` · `#court-save` |
| `.ics` 4종 | 당번(16 VEVENT, 8주) · 1개월 뒤 재점검 · 밤 10시 55분 소등 전 체크(14일) · **주간 재점검 리마인더(`RRULE:FREQ=WEEKLY;BYDAY=MO`)** | `buildDutyIcs()` · `buildReviewIcs()` · `buildLightsIcs()` · `buildWeeklyIcs()` |
| 공유·복사 | [단톡방 문구 복사] · [판결 요약 복사] · `navigator.share` 지원 시 [공유 시트로 보내기] · 복사 차단 시 수동 복사칸 | `#copy-chat-result` · `#copy-court-btn` · `#share-chat-result` · `#share-court-btn` |
| 체크판·판결 장부 | 이번 달 주차별 청소·쓰레기·빨래·환기 체크 · 규칙 체크 · 판결 횟수·양보 균형 | `#board` · `#board-ics-weekly` · `banssik.v16.board` · `banssik.v16.court` |

**디자인 토큰** (`src/styles.css` — 모든 페이지 첫 HTML `<style>`에 전체 CSS 인라인)

```css
--paper: #FAF9F6;   --ink: #181816;     --paper-2: #F1EFE8;   --muted: #5F5C55;
--hair: #DDDAD2;    --hair-strong: #B9B5A9;
--stamp: #B03A2E;   --danger: #b91c1c;  --teal: #1F5C58;
--display: "Hahmlet", "Noto Serif KR", serif;   --sans: "Pretendard", "Noto Sans KR", sans-serif;
```

- 무채색 도면(먹·연회색·종이색) + 활성 침범에만 경고 `#b91c1c`(흰 글자 6.47:1) · 그림자 0 · 그라데이션 0 · 둥근 모서리 0 · 이모지 0 · 숫자 타일 격자 0.
- 평면도 라벨 겹침 `getBBox()` **0건** — `.fx-tag` 종이 태그 7개 · `.plan-pill` 종이 마스크 9개 레이어 분리(fx-layer → fx-tag-layer → plan-labels → tape-layer 순서).
- 첫 화면 순서: `#knock`(문) → `#knock-cats`(6개 카테고리 r 미니 요약) → `.hero-title` → `#start-btn` · `#board` · `#court-btn` → `#hero-clause`; 오른쪽 시뮬레이터(평면도 → 칩 6개 → 샘플 룸메 3종 → 점수·요약·체감 단위·교차 비교 → [이 룸메와 합의서 열기] → 4방향 빠른 선택).

## 페이지 구성과 주소 구조

- 정적 HTML **67개** = 첫 화면 1 + 상황 8(`situations/*.html`) + 카테고리 6(`c/*.html`) + 브랜드 48(`c/<key>/*.html`) + 안내 3(`guide/*.html`) + `404.html` 1.
- `sitemap.xml` **66 URL**(404 제외) · `robots.txt` Allow + Sitemap · `meta robots noindex` 0 · OG 이미지 **65장**(1200×630).
- 전 페이지 **고유 `<title>` 67 / 67** · `<meta name="description">` 67 / 67 · `rel="canonical"` 67 / 67 · `og:image` 67 / 67 · `og:title` · `og:description` · `og:url` · `twitter:card` · `twitter:image` · `<html lang="ko">` · `<h1>`.
- 모든 페이지 첫 HTML `<style>` 안에 전체 CSS 인라인(외부 `<link rel="stylesheet" href="assets/styles.css">` 없음) — `verify_site.py`가 67개 파일을 전수 검사합니다.

| 페이지 유형 (수) | 주소 예 | 내용 |
|---|---|---|
| 첫 화면 (1) | `/index.html` | 문·시뮬레이터·판결소·발견 5건·측정 주·교차 파생 지표·카테고리 6곳·브랜드 48개·상황 링크·안 될 때 표 |
| 상황 (8) | `/situations/sleep.html` | 생활 갈등 상황별 규칙·실측 후보·FAQ(JSON-LD) |
| 카테고리 (6) | `/c/products-health-sleep.html` | 상위 8개 브랜드·5주 추이·6개 화면 언급 표·질문 3개·r·w |
| 브랜드 (48) | `/c/products-health-sleep/<브랜드>.html` | 순위·지수·4주 화면 언급·원본 링크 |
| 판결소 안내 (1) | `/guide/court.html` | 사건 6종 실측 근거 표·36가지 판결 기준·영수증 형식 |
| 사용 안내 (1) | `/guide/how-it-works.html` | 사용법·가중치 공식·교차 파생 지표·주간 재점검·개인정보 |
| 안 될 때 안내 (1) | `/guide/trouble.html` | 화면에 나오는 말 13행 · 코드 위치 |
| 404 (1) | `/404.html` | 첫 화면 복귀 링크 |

- 첫 HTML에 GenRank.com 직접 링크 **141개(고유 73개)** — 문 아래 카테고리 6 · 시뮬레이터 6 · 발견 카드 숫자 옆 29 · 교차 파생 표 6 · 카테고리 6 · 브랜드 48 · 질문 18 · 출처 링크. JS 없이도 읽히는 정적 HTML이며, 모든 실측 숫자 옆에 측정 주 `2026-12-20`과 `GenRank.com 원본 ↗` 링크가 붙습니다.
- JS 없이 첫 HTML에 들어 있는 실측 발견 5건(숫자 29곳이 원본 직링크): 6개 화면 모두 언급 브랜드 28/48(수면 용품 0/8) · 수면 1위 컴포럽은 4개 화면만 언급 · 4주 만에 172계단 오른 수면공감 · 5주 동안 1위가 바뀐 카테고리 3곳 · 1위÷2위 = 2.00배(스터디카페) / 1.07배(세제·청소).

## 검증

| 검사 | 결과 |
|---|---|
| `python3 scripts/verify_site.py` | **286 / 286 통과** — 67 HTML 메타 고유성(67/67), OG 65장, sitemap 66 URL, 내부 링크 전수, 이모지 0, 금지 문구 0, `grk_` 0, Bearer 0, 스냅샷(6 카테고리 × 8 브랜드 × 3 질문 × 6 화면 매트릭스 · 2026-12-20), 첫 HTML GenRank 직링크 141개(고유 73개), 교차 파생 지표(#derived · 65,535 · 44,111 · 16,166 · 38,285 · 484), 주간 재점검 `RRULE:FREQ=WEEKLY;BYDAY=MO` · `banssik.v16.last` · `revisit-delta` · `result-last-delta`, `scripts/fetch_snapshot.py` · `refresh-data.yml`, `docs/phone-v167.json`, v16.7 스크린샷 10장, 이전 버전 캡처 보관, 설명문 초안, 지시문 표현 15종 0건 검사 |
| `python3 scripts/test_playwright.py` | **356 / 356 통과** — 데스크톱 1280×800 · 모바일 390×844 |
| `python3 scripts/measure_phone.py` | 6폭 × 8화면 = 48회: 가로 넘침 **0 / 48**, 최소 터치 **44px**, 최소 대비 **5.71:1**, `#start-btn` 위 780.2px(844px 안) |
| 메타 고유성 | `<title>` 67 / 67 · `<meta name="description">` 67 / 67 · `canonical` 67 / 67 · `og:image` 67 / 67(파일 65장) |
| API 키 노출 | dist·src·data·scripts·README 전체에서 토큰 형태 `grk_` **0건**, `data/snapshot.json`에 `Bearer` 0건 |
| 지시문·금지 표현 | README · dist 67 HTML/자산 · src · docs · scripts 전체에서 지정 표현 15종 **0건** |
| 이모지 | HTML·JS·CSS·JSON·XML·SVG·txt **0건** |

## 폴더 구조

```
projects/ban-ssik-v16/                 (git 브랜치 v16-7-clean — main 86d8e78 보존)
  data/snapshot.json                   GenRank.com API v2 실측 6 카테고리 + 4주 화면 매트릭스 (기준 주 2026-12-20)
  data/raw/                            API 원본 캐시 (git-ignore)
  src/content.json                     8 질문·옵션·규칙 3개·샘플 프리셋 3종·생활 침범 칩 6종(meter·sense)·4방향 선택·판결소 정의
  src/app.js                           클라이언트 앱 2,608줄 (해시 라우터, computePair, computeSim, derivedCompareHtml, buildWeeklyIcs, readLast·writeLast, courtVerdict·paintReceipt, paintContract, 다음 행동, 복사·공유)
  src/styles.css                       인쇄 차림표·종이 합의서 스타일 + v16.3~v16.7 칩·fx(is-hit)·판결소·교차 비교·주간 리마인더 (모든 페이지 첫 HTML <style>에 인라인)
  scripts/build_data.py                GenRank API v2 → data/snapshot.json (8개 경로 · 28회 · 2.2초 간격 · 45초 타임아웃 · 429/503 Retry-After 최대 4회)
  scripts/fetch_snapshot.py            주간 갱신 진입점 (scripts/build_data.py --refresh 실행 · 키는 환경변수만)
  scripts/build_site.py                dist/ 정적 사이트 빌더 (67 HTML — guide/court.html 포함, compute_risk·compute_derived·compute_findings·compute_sim·compute_court, OG 65장)
  scripts/og_images.py                 OG 이미지 1200×630 생성 (65장)
  scripts/verify_site.py               정적 검증 (286 항목)
  scripts/test_playwright.py           E2E (356 항목)
  scripts/measure_phone.py             폭 6개 × 화면 8장 측정 → docs/phone.md · docs/phone-v167.json
  scripts/screenshots_v167.py          v16.7 화면·PNG 캡처 10장 → docs/screenshots/v16-7-*.png (+ downloads/ 미러)
  scripts/refresh-data.workflow.yml    .github/workflows/refresh-data.yml 저장소 사본 (GitHub 웹 업로드용)
  .github/workflows/deploy-pages.yml   main push 시 GitHub Pages 배포 (변경하지 않음)
  docs/phone.md                        폭별 측정표 · 390×844 좌표표
  docs/phone-v167.json                 v16.7 390×844 실측 좌표 (12개 요소) · phone-v166.json·v165.json·v164.json 보관
  docs/screenshots/v16-7-*.png         v16.7 스크린샷 10장 (v16-6·v16-5·v16-4·v16-3·v16-2 캡처 보관)
  dist/                                빌드 결과물 (GitHub Pages 배포 대상, v16.7은 아직 배포 전)
```

- 작업 브랜치: `v16-7-clean` — `main`(`86d8e78`, v16.6)에서 분기. 기존 브랜치(`v16-6-top5`·`v16-5-evidence`·`v16-4-top1`·`v16-3-innovate` 등)는 그대로 보존.
- v16.7은 아직 `main` 머지·`git push`·GitHub Pages 배포·GenRank 0249 재제출 전입니다(로컬 브랜치 완성 상태).
- `.github/workflows/` 파일은 변경하지 않았고, `verify_site.py`는 `scripts/refresh-data.workflow.yml` 사본으로 워크플로 검사를 통과합니다.
- GenRank API 추가 호출 0회(기존 2026-12-20 스냅샷 재사용).

## 변경 기록

- **v16.7 (이 버전)**: 교차 파생 지표 전면화(`#derived` · `#hero-derived-compare` · `#derived-compare` · 65,535개 답 조합 검산) · 주간 재점검 리마인더 `.ics`(`RRULE:FREQ=WEEKLY;BYDAY=MO` · 결과·체크판) · 재방문 비교(`banssik.v16.last` · `revisit-delta` · `result-last-delta`) · `scripts/fetch_snapshot.py` · README를 일반 기술 문서로 재작성(지시문 표현 0건) · v16.7 캡처 10장 · 문서 번호 `제 v16.7-20261220-42호`.
- **v16.6**: 무채색 도면 위 침대 1에 닿은 활성 침범만 `#b91c1c`(`.fx.is-hit`) · 도면 눈금 체감 단위(`sense-unit`, 2.2m·20분 등) · 원버튼 단톡방 문구 복사·`navigator.share` · 활성 칩 대비 6.47:1.
- **v16.5**: 문 아래 6개 카테고리 r 미니 요약 · 숫자 옆 GenRank.com 원본 직링크 29곳 · 결과·판결소 다음 행동 3단계.
- **v16.4**: 똑똑 방 문 · 4방향 빠른 선택(절대 안 돼 ×3 · 곤란 ×2 · OK ×1 · 상관없음 0×) · 평면도 라벨 겹침 0건(`fx-tag`·`plan-pill`) · 밤 10시 55분 소등 전 체크 `.ics` · `banssik.v16.sim` 재방문 복원.
- **v16.3**: 10초 방 침범 시뮬레이터 · 10초 갈등 판결소 · 판결 영수증 PNG 1080×1350 · 등기 합의서 PNG.
- **v16.2**: 실측 위험 가중치 r·w · 실측 발견 5건 · GenRank 직링크 · 주간 갱신 워크플로.
- **v16.1**: 2단 인터랙티브 히어로 방 평면도 SVG · Hahmlet 서체 대비 · `#b91c1c` 이전 도장 `#B03A2E` 규칙.

## 아직 하지 않은 것

- `v16-7-clean` → `main` 머지 · `git push` · GitHub Pages 배포 · GenRank 개발 트랙 0249 **재제출** (사용자 확인 후)
- v16.7 새 시연 영상 (YouTube 업로드 후 링크)
- `.github/workflows/refresh-data.yml` 웹 UI 업로드 · 옛 `weekly-snapshot.yml` 삭제
- `GENRANK_API_KEY` GitHub Actions Secret 등록 (주간 자동 갱신을 쓰려면 저장소 설정에서 수동)
