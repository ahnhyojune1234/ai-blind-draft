# 반씩 살기 v16.6 — TOP 5 공식 반영: 무채색 도면 위 침대 1 붉은 침범만 · 도면 눈금 체감 단위 · 원버튼 단톡방 문구 복사

GenRank.com 개발·영상 공모전 2027 · 개발 트랙 참가 번호 **0249** · 제작 안효준
라이브: https://ahnhyojune1234.github.io/ai-blind-draft/ · GitHub: https://github.com/ahnhyojune1234/ai-blind-draft

한 줄 요약: 기숙사·자취 첫 입주 전날 밤, 첫 화면의 **닫힌 방 문**에서 [똑똑, 방 침범 바로 보기]를 한 번 누르면 문이 열리며 **10초 방 침범 시뮬레이터**로 내려가요. v16.6은 GenRank TOP 5 우수작(`0463 맛집옆집` 78.7 · `0448 학원 가는 길` 77.6 · `0203 어둠 속 두 눈` 75.7)의 만점 공식을 반영한 버전이에요. **도면 색 절제**: 방 평면도의 벽·가구·바닥·비활성 구역을 전부 무채색(먹선·연회색·종이색)으로 낮추고, 붉은색(`#b91c1c`)은 **침대 1에 닿은 활성 침범의 파동·부채꼴·냄새·테이프에만** 남겼어요(침대 2와 나머지 구역은 회색). **체감 단위**: 시뮬레이터 요약마다 침대 1까지 거리(도면 눈금 1칸=1cm 추정, 예: 2.2m·0.9m)와 예상 방해 시간 가정(예: 다시 잠들기 20분)을 함께 적고, "표시용 도면 눈금의 추정치·가정 예시이며 GenRank 실측은 가중치 w뿐"이라고 밝혀요. **원버튼 단톡방 전송**: 결과 `#next-steps`의 [단톡방 문구 복사], 판결소 `#court-next-steps`의 [판결 요약 복사]로 룸메 단톡방용 요약을 한 번에 복사하고, 지원 브라우저에서는 [공유 시트로 보내기](`navigator.share`)가 나타나요. README 맨 위에는 **심사 항목 8개 1:1 매핑표**(화면·URL / 스크린샷 / 코드 줄)를 두었고, 합의서 문서 번호는 `제 v16.6-20261220-42호`예요.

로컬 실행 3줄:

```bash
python3 scripts/build_site.py && python3 scripts/verify_site.py   # 정적 빌드 + 검증 (**264 / 264 통과**)
python3 scripts/test_playwright.py                                 # 브라우저 E2E **332 / 332 통과**
python3 -m http.server 8000 --directory dist                       # http://localhost:8000/ 로 미리보기
python3 scripts/measure_phone.py && python3 scripts/screenshots_v166.py  # 6폭 실측 + v16.6 캡처 7장
```

주간 갱신(28회 호출): `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py --refresh` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` (또는 `.github/workflows/refresh-data.yml`, 사본 `scripts/refresh-data.workflow.yml`).

## 최상단 시각 증거 — 실제 모바일 390×844 캡처 4장 (첫 화면 · 시뮬레이터 3칩 · 4방향 선택 · 판결 영수증 PNG)

| ![v16.6 홈 모바일](docs/screenshots/v16-6-home-mobile.png) | ![v16.6 시뮬레이터 3칩](docs/screenshots/v16-6-simulator-3chips.png) | ![v16.6 4방향 빠른 선택](docs/screenshots/v16-6-swipe-mobile.png) | ![v16.6 판결 영수증](docs/screenshots/v16-6-verdict-receipt.png) |
|---|---|---|---|
| 첫 화면 390×844 — 똑똑 문 + 한 줄 발견 + 문 버튼 + **6개 카테고리 실측 r 미니 요약** + [내 답 고르기 시작 · 3분] (아래 끝 828.2px, 844px 안) | 침범 칩 3개(스탠드·청소기·치킨) → **무채색 도면 위 붉은 침범만**(침대 1 파동·부채꼴·냄새·테이프) · 점수 55 · 요약 아래 **도면 추정 2.2m·20분 가정** | 4방향 빠른 선택 ↑ 절대 안 돼 ×3 (새벽 2시 치킨) → 69 · 침대 1 경고 켜짐 | 실제 다운로드된 판결 영수증 PNG 1080×1350 (절취선·문서 번호·붉은 직인 「판결 확정」) |

데스크톱 첫 화면(1280×800) · 결과 버튼 아래 다음 행동 3단계 + **단톡방 문구 복사** 피드백 · 내보낸 합의서 PNG(1080×1718, 문서 번호 `제 v16.6-20261220-42호`, 서명란·원형 「반씩」 직인):

| ![v16.6 첫 화면 데스크톱](docs/screenshots/v16-6-home-desktop.png) | ![v16.6 결과 다음 행동 3단계·단톡방 문구 복사](docs/screenshots/v16-6-result-nextsteps.png) | ![v16.6 합의서 PNG](docs/screenshots/v16-6-exported-contract.png) |
|---|---|---|

- 실제 화면 캡처 7장은 `docs/screenshots/v16-6-*.png`와 `downloads/v16-6-*.png`에 같은 파일이 있어요 (`scripts/screenshots_v166.py`).
- v16.5 캡처 7장(`v16-5-*.png`)과 v16.4·v16.3·v16.2 캡처는 `docs/screenshots/`에 기록용으로 그대로 보관합니다.

## 심사 항목 8개 → 볼 화면·캡처·코드 1:1 매핑표 (v16.6 · `0463` 공식)

AI 심사위원 6명이 Evidence를 하나도 못 놓치게, 심사 항목 8개마다 **확인할 화면·URL / 스크린샷 파일 / 근거 코드 파일·줄 번호**를 1:1로 묶었습니다. (줄 번호는 이 커밋의 `src/app.js` 2,413줄 · `scripts/build_site.py` 2,330줄 기준)

| # | 심사 항목 | 확인할 화면·URL | 스크린샷 파일 | 근거 코드 파일·줄 번호 |
|---:|---|---|---|---|
| 1 | **독창성** | 첫 화면 `index.html#hero-plan` 10초 방 침범 시뮬레이터 — 무채색 도면 위 **침대 1에 닿은 활성 침범만 #b91c1c**(소음 파동·조명 부채꼴·냄새 물결·주의 테이프) · `index.html#court` 10초 갈등 판결소 판결 영수증 · `guide/court.html` | `docs/screenshots/v16-6-home-mobile.png` · `v16-6-simulator-3chips.png` · `v16-6-verdict-receipt.png` | `src/app.js:429-475` `computeSim()` · `src/app.js:508-589` `updateHero()` · `scripts/build_site.py:720-796` `plan_fx_layer()` · `scripts/build_site.py:934-955` `floor_plan_svg()` · `src/app.js:1774-1812` `courtVerdict()` |
| 2 | **데이터의 새 쓰임** | 첫 화면 `#knock-cats` 6개 카테고리 실측 r · `#hero-summary` 3줄(침범 강도 × 실측 w + 도면 추정 체감 단위) · `#findings` 발견 5건(숫자 29곳 GenRank.com 직링크) · `#data` 6개 카테고리 실측 표 · `c/<key>.html` | `docs/screenshots/v16-6-home-mobile.png` · `v16-6-simulator-3chips.png` · `v16-6-home-desktop.png` | `scripts/build_site.py:194-252` `compute_risk()` · `scripts/build_site.py:255-433` `compute_findings()` · `scripts/build_site.py:457-513` `compute_sim()` · `src/app.js:429-475` `computeSim()` · `data/snapshot.json`(2026-12-20) |
| 3 | **사용자와 문제** | 첫 화면 닫힌 방 문(`#knock`) → 10초 시뮬레이터 · 결과 `#next-steps` 다음 행동 3단계 + [단톡방 문구 복사] · 판결소 `#court-next-steps` + [판결 요약 복사] · `guide/how-it-works.html` | `docs/screenshots/v16-6-home-mobile.png` · `v16-6-result-nextsteps.png` · `v16-6-swipe-mobile.png` | `scripts/build_site.py:1280-1329` `_knock_html()` · `src/app.js:1093-1156` `renderResult()` · `scripts/build_site.py:1366-1457` `_court_section_html()` · `src/app.js:2288-2308` `resultChatText()` · `src/app.js:2310-2324` `courtChatText()` |
| 4 | **핵심 기능** | 싸움 위험 지수 0~100(기본 42 → 침범 3개 55 → 절대 안 돼 ×3 69) · 생활 침범 칩 6종 · 4방향 빠른 선택 · 침대 1 경고·테이프 · 합의서 PNG 1080×1718(문서 번호 `제 v16.6-20261220-42호`) · `.ics` 3종 · 판결 영수증 PNG 1080×1350 · 판결 장부 · 체감 단위 · 단톡방 문구 복사 | `docs/screenshots/v16-6-simulator-3chips.png` · `v16-6-exported-contract.png` · `v16-6-verdict-receipt.png` · `v16-6-result-nextsteps.png` | `src/app.js:429-475` `computeSim()` · `src/app.js:508-589` `updateHero()` · `src/app.js:1345-1501` `paintContract()`(v16.6 문서 번호 `:1366`) · `src/app.js:1970-2084` `paintReceipt()` · `src/app.js:2339-2365` `copyChatText()` · `src/app.js:2367-2382` `shareChatText()` |
| 5 | **디자인과 만듦새** | 종이·먹·연회색 도면 + 경고 `#b91c1c` 1색(침대 1 침범에만) · 활성 칩 #b91c1c 바탕 흰 글자 6.47:1 · 비활성 칩 #6E6B64 2px 테두리 · getBBox() 글자 겹침 0건 · 6폭×8화면 48회 390×844 가로 넘침 0 · 최소 터치 44px · 최소 대비 5.71:1 | `docs/screenshots/v16-6-home-mobile.png` · `v16-6-simulator-3chips.png` · `v16-6-home-desktop.png` | `src/styles.css:161-176` 도면 hot(무채)·invaded(빨강) · `src/styles.css:502-513` 칩 · `src/styles.css:523-547` fx `.is-hit` · `docs/phone-v166.json` · `scripts/measure_phone.py` |
| 6 | **검색 노출** | 정적 HTML 67개 · OG 65장 · `sitemap.xml` 66 URL · robots Allow · 고유 title·description 67/67 · canonical·og:image 67/67 · `situations/*.html` 8 · `c/*.html` 6 · `c/<key>/*.html` 48 · `guide/*.html` 3 · 질문 링크 18 | `docs/screenshots/v16-6-home-desktop.png` | `scripts/build_site.py:1615-1625` `build_home()` · `scripts/build_site.py:1628-1735` `build_situations()` · `scripts/build_site.py:1738-1856` `build_categories()` · `scripts/build_site.py:1858-1939` `build_brand()` · `dist/sitemap.xml` |
| 7 | **GenRank.com 연결** | 첫 HTML GenRank.com 직링크 **135개(고유 73개)** — 문 아래 6개 카테고리 원본 6 · 시뮬레이터 6 · 발견 카드 숫자 옆 29 · 카테고리 6 · 브랜드 48 · 질문 18 · 출처 링크 · 모든 데이터 옆 `2026-12-20` 측정 주 · 주간 갱신 워크플로 사본 | `docs/screenshots/v16-6-home-mobile.png` · `v16-6-home-desktop.png` | `scripts/build_site.py:1280-1329` `_knock_html()` · `scripts/build_site.py:1095-1105` `_linkify()` · `src/app.js:477-483` `areaSourceLink()` · `scripts/build_site.py:1178-1218` `_data_html()` · `scripts/refresh-data.workflow.yml` |
| 8 | **안정성** | 빈 결과·1.2초 느린 응답·8초 타임아웃·API 실패·잘못된 링크·체크판/판결 장부 손상·차단·클립보드 복사 실패까지 한국어 안내 + `#retry-data` · `guide/trouble.html`(12행) · `#trouble`(11행) · 오류 처리 표의 실제 줄 번호(아래) | `docs/screenshots/v16-6-result-nextsteps.png` | `src/app.js:257-293` `loadSnapshot()`(1200·8000ms) · `src/app.js:946-962` `dataStatusHtml()` · `src/app.js:1093-1100` `renderResult()` · `src/app.js:992-994` `candidatesHtml()` · `src/app.js:2339-2365` `copyChatText()` · `src/app.js:844-884` `render()` try/catch |

## v16.6에서 바뀐 것 (검증 가능한 체크)

| # | 보완 | 화면·코드 | 검증 |
|---|---|---|---|
| 1 | **도면 색 절제** — 기본 가구·벽·바닥·비활성 구역은 전부 무채색(먹선·연회색·종이색). 답의 위험 1~3순위(`.is-hot`)도 먹·회색 강조만. **붉은색 `#b91c1c`는 침대 1(`.b1`)에 닿은 활성 침범(`.fx.is-hit`: 파동·부채꼴·냄새)과 주의 테이프, 침대 1 구역(`.is-invaded`)에만** — 침대 2(`.b2`)와 침대 1에 못 미치는 활성 침범(친구 3명·라면)은 회색 `#6E6B64` | `scripts/build_site.py` `PLAN_ZONES`·`plan_fx_layer()`·`fx_label_tag()`·`plan_labels_svg()`·`floor_plan_svg()`, `src/styles.css` `.zone.is-hot`/`.zone.is-invaded`/`.fx.is-hit`, `src/app.js` `updateHero()` | Playwright v16.6 4건 + verify 5건 |
| 2 | **활성·비활성 칩 대비 선명하게** — 활성 칩 `#b91c1c` 바탕 + 흰 글자(**6.47:1**, v16.5 6.02:1보다 높음), 비활성 칩 종이 바탕 + `#6E6B64` **2px** 테두리, 4방향 단추도 같은 규칙. `getBBox()` 글자 겹침은 3칩·6칩 모두 **0건** 유지 | `src/styles.css` `.chip`·`.chip.is-active`·`.quick-dir`, `src/app.js` `updateHero()` | Playwright v16.6 1건 + verify 2건 |
| 3 | **도면 눈금 체감 단위** — 시뮬레이터 요약 각 줄 아래 `sense-unit`으로 **침대 1까지 거리(도면 눈금 1칸=1cm 추정) + 예상 방해 시간 가정**을 표기: 스탠드 2.2m·20분 / 청소기 0.9m·아침 수면 40분 / 치킨 2.8m·15분 / 친구 0.6m·대화 60분 / 라면 1.7m·30분 / 영상 2.4m·30분 지연. `#hero-sense-note`에 "표시용 도면 눈금(1칸 = 1cm, 방 안쪽 3.9m × 2.8m 가정)에서 잰 추정치와 가정 예시예요. GenRank 실측은 가중치 w뿐이에요."라고 명시 | `src/content.json` `intrusions[].meter`·`.sense`, `scripts/build_site.py` `compute_sim()`·`sim_summary_li()`·`home_body()`, `src/app.js` `computeSim()`·`simSummaryHtml()`, `src/styles.css` `.sense-unit`·`.hero-sense-note` | Playwright v16.6 3건 + verify 4건 |
| 4 | **원버튼 단톡방 문구 복사 + 지원 시 `navigator.share`** — 결과 `#next-steps`에 [단톡방 문구 복사](`#copy-chat-result`), 판결소 `#court-next-steps`에 [판결 요약 복사](`#copy-court-btn`). 복사 완료 피드백(`#copy-chat-msg`·`#copy-court-msg`, 글자 수 포함), 클립보드 차단 시 경고 + 읽기 전용 입력칸(`#chat-fallback`·`#court-chat-fallback`), `navigator.share`가 있으면 [공유 시트로 보내기](`#share-chat-result`·`#share-court-btn`, `data-share-when-supported`)가 나타남 | `src/app.js` `resultChatText()`·`courtChatText()`·`copyChatText()`·`shareChatText()`·`syncShareButtons()`, `scripts/build_site.py` `_court_section_html()`, `src/styles.css` `.chat-copy-row`·`.copy-msg`·`.chat-fallback` | Playwright v16.6 7건 + verify 4건 |
| 5 | **README 최상단 심사 항목 8개 → 볼 화면·캡처·코드 1:1 매핑표** — 독창성 / 데이터의 새 쓰임 / 사용자와 문제 / 핵심 기능 / 디자인과 만듦새 / 검색 노출 / GenRank.com 연결 / 안정성마다 확인할 화면·URL, 스크린샷 파일, 근거 코드 파일·줄 번호 | 이 README 최상단 표 | verify 4건 |
| 6 | **문서 번호 v16.6 · 안 될 때 표에 복사 실패 행** — 합의서 PNG `제 v16.6-20261220-42호`; 홈 `#trouble` 11행·`guide/trouble.html` 12행(클립보드 복사 차단) | `src/app.js` `paintContract()` `:1366`, `scripts/build_site.py` `_trouble_html()`·`build_trouble()` | Playwright 2건 + verify 3건 |

## 결과 → 다음 행동 흐름 (입력 → 계산 → 3가지 산출물 PNG · .ics · 공유 링크 → 실제로 쓰는 순간)

| 단계 | 입력 | 계산 | 3가지 산출물 (PNG · .ics · 공유 링크) | 실제로 쓰는 순간 |
|---|---|---|---|---|
| ① 입주 전날 밤 3분 합의서 | 내 답 8개(4지선다) → 답은 서버가 아니라 링크 `#me=v1.…`에 담겨 룸메에게 전달 → 룸메 답 `#me=…&b=…` | 두 사람 답 차이 dᵢ × GenRank 실측 위험 가중치 wᵢ(0.5 + r/100) → 싸움 위험 지수 0~100 · 부딪히는 3곳 · 합의 1순위 후보 | **합의서 PNG** 1080×1718(서명란·원형 「반씩」 직인) · **당번 `.ics`**(16 VEVENT, 8주) · **1개월 뒤 재점검 `.ics`** · **밤 10시 55분 소등 전 체크 `.ics`**(14일 22:55 KST) · **공유 링크** | 입주 전날 밤, 룸메와 같이. 버튼 바로 아래 `#next-steps` 다음 행동 3단계: 합의서 PNG 저장 → 룸메에게 단톡·메시지로 보내 서명 이름 확인 → 당번·재점검 `.ics`를 휴대폰 캘린더에 추가 → 이번 달 체크판에 저장 · **[단톡방 문구 복사]**로 룸메 단톡방용 요약을 한 번에 복사 |
| ② 입주 후 매주 체크 | 이번 달 체크판 체크(브라우저 `localStorage` `banssik.v16.board`) | 월~일 주차별 4개 항목(청소·쓰레기·소등 전 체크 등) | 체크 상태 저장 · `.ics` 다시 받기(당번·재점검·소등 전 체크) · 같은 공유 링크 | 입주 후 매주. 1개월 뒤 재점검 `.ics`가 그날 다시 열어 규칙을 다시 맞추라고 알려 줘요 |
| ③ 싸울 때마다 10초 갈등 판결소 (`#court`) | 사건 6종 × 주장 2명(나 A / 룸메 B) × 상황 3종 = 36가지 | 실측 r 밴드(높음 ≥15 · 중간 ≥5 · 낮음 <5) + 화면 분열·4주 변동·단독 언급·1·2위 격차·5주 1위 변동 → 판결·다음 행동·추천 합의 조항 | **판결 영수증 PNG** 1080×1350(절취선·문서 번호·붉은 직인 「판결 확정」) · **판결 장부**(`localStorage` `banssik.v16.court`, 이번 달 양보 균형) · 홈 `#court`·`guide/court.html` 링크 | 싸울 때마다·배달비 정산할 때. 버튼 바로 아래 `#court-next-steps` 다음 행동 3단계: 영수증 PNG를 단톡방에 올리기 → 판결 장부로 누가 몇 번 양보했는지 확인 → 추천 합의 조항을 3분 합의서 규칙에 적기 · **[판결 요약 복사]** |
| ④ 링크를 처음 연 친구 (첫 10초) | 첫 화면 문 [똑똑, 방 침범 바로 보기] · 생활 침범 칩 6개 · 4방향 빠른 선택(×3·×2·×1·0×) | 같은 `computeSim` 엔진: Σ d·w + Σ c·mult·w ÷ Σ w + Σ w | 10초 체험(점수·평면도·추천 조항·**도면 추정 체감 단위**) → [이 룸메와 합의서 열기] · 문 아래 6개 카테고리 r 직링크 | 링크를 연 첫 10초. 설명을 읽기 전에 버튼 한 번으로 바로 체험 |

- 앱이 쓰는 네트워크 요청은 `data/snapshot.json` 하나(`fetch(` 1회)뿐이고, 실패해도 빌드에 박힌 2026-12-20 측정 값으로 같은 계산을 그대로 합니다 (아래 API 경로 표의 fallback).

## GenRank.com API v2 경로 목록 — 실제 코드가 쓰는 8개 경로 전체 (28회 호출 → `data/snapshot.json`)

- Base: `https://www.genrank.com/api/v2` · 한국어 `language=ko` · 인증: `GENRANK_API_KEY` 환경변수만 사용(`scripts/build_data.py:89-93`, `Authorization: Bearer` 헤더 — 키는 출력·파일·로그·저장소에 남기지 않음).
- 호출 간격 2.2초(`MIN_INTERVAL = 2.2`, `scripts/build_data.py:42`), 요청 타임아웃 45초(`REQUEST_TIMEOUT = 45`, `:43`), 429/503은 `Retry-After`만큼 대기 후 최대 4회 재시도(`MAX_RETRIES = 4`, `:44`), 연결 실패는 5초 뒤 재시도, 원본 응답은 git-ignore된 `data/raw/`에 캐시. **한 번의 갱신 = 28회 = 지수 4회 + 카테고리 6곳 × 4회**. `data/snapshot.json`의 `fetch.endpoints`에 이 8개 경로가 그대로 기록됩니다 (`calls_this_run` 0 · `cache_hits_this_run` 28 · `built_from_cache` true — 2026-12-20 스냅샷은 캐시에서 빌드).
- `{key}` 6개: `products-health-sleep` · `products-home-cleaning` · `services-food` · `places-study-cafes` · `software-entertainment-videostreaming` · `products-home-air`.

| # | 경로 | 호출 | 용도 (응답 → 화면에서 쓰는 곳) | 실패 · 타임아웃 fallback |
|---:|---|---:|---|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | 완료된 한국어 측정 주 → `2026-12-20`(제2026-52주) · 다음 주 `2026-12-27` · 측정 주 표기 | 빌드: 45초 타임아웃 · 연결 실패 5초 뒤 최대 4회 재시도 · 받은 응답은 `data/raw/` 캐시(재실행 시 호출 0) |
| 2 | `GET /methodology?language=ko` | 1 | 측정 방법 v7.2(다음 v7.3) → 푸터·측정 주 표·판결소 안내 | 같음 (429/503은 `Retry-After`만큼 대기 후 최대 4회) |
| 3 | `GET /models?language=ko` | 1 | 패널 메타(화면 표시에는 미사용) | 같음 |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | 카테고리 622개 중 쓰는 6개 슬러그 검증 | 같음 |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | 주간 상위 8개(순위·지수·지난주 순위) → 후보 카드·판결소 1·2위 격차 | 카테고리 실패 시 `snapshot.skipped`에 이유를 남기고 나머지로 빌드 (실패한 카테고리는 6개에서 빠짐) |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | 5주 순위·지수 추이 → 4주 변동 `vol` · 실측 발견 3·4 | 같음 |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | 공개 질문 3개 → 질문 링크 18개 (카테고리 페이지) | 같음 |
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | 4주 화면별 언급(6개 화면 × 상위 8개 브랜드, counts) → 화면 분열 `split` · 단독 언급 `solo` · 위험 지수 `r` · 가중치 `w` · 화면 커버리지 · 합의 1순위 · 실측 발견 1·2 | 같음 |

- **브라우저 쪽 fallback**: 앱은 위 8개 경로를 직접 부르지 않고 `data/snapshot.json` 하나만 불러옵니다. 1.2초 넘으면 "시간이 걸리고 있어요", 8초 타임아웃(`AbortController`) 또는 HTTP·네트워크 실패면 "GenRank 실측 후보를 불러오지 못했어요" 배너 + `[다시 불러오기]`가 뜨고, 결과는 첫 HTML `bs-state`에 박힌 2026-12-20 실측 위험 가중치로 그대로 계산됩니다 (규칙·합의서 PNG·`.ics`·체크판 계속 동작). 빌드 타임 갱신이 실패하면 `scripts/build_data.py`는 종료하고 기존 `data/snapshot.json`을 덮어쓰지 않습니다.
- **v16.3~v16.6 추가 호출 0회** — 시뮬레이터의 w, 판결소 사건 6종의 실측 근거, 6개 카테고리 미니 요약, 도면 눈금 체감 단위·단톡방 문구 복사까지 모두 같은 `data/snapshot.json`과 `src/content.json`에서 빌드 타임에 계산합니다.

## 6개 카테고리 실측 표 (2026-12-20 스냅샷에서 직접 계산)

`data/snapshot.json`(GenRank.com API v2 · 측정 주 2026-12-20 · 측정 방법 v7.2)에서 `scripts/build_site.py`의 `compute_risk()`가 매번 다시 계산합니다. 합계 브랜드 **48개** 중 6개 화면 모두가 말한 브랜드는 **28 / 48 (58%)** 이에요.

| 카테고리 (key) | 브랜드 수 | 6개 화면 모두 언급 | 4주 평균 순위 이동 | 4주 변동 `vol` | 단독 언급 `solo` | 위험 지수 `r` | 가중치 `w` | 원본 GenRank 직링크 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 수면 용품 (`products-health-sleep`) | 8 | **0** | 4.75계단 | 23.8 | 12.5 | **23.9** | **0.739** | https://www.genrank.com/ko-kr/c/products-health-sleep |
| 세제 및 청소용품 (`products-home-cleaning`) | 8 | 1 | 4.25계단 | 21.3 | 0.0 | 16.8 | 0.668 | https://www.genrank.com/ko-kr/c/products-home-cleaning |
| 음식 배달 및 밀키트 (`services-food`) | 8 | 7 | 2.75계단 | 13.8 | 0.0 | 5.3 | 0.553 | https://www.genrank.com/ko-kr/c/services-food |
| 공기청정기 및 냉난방 가전 (`products-home-air`) | 8 | 6 | 2.00계단 | 10.0 | 0.0 | 4.7 | 0.547 | https://www.genrank.com/ko-kr/c/products-home-air |
| 스터디카페 및 독서실 (`places-study-cafes`) | 8 | 6 | 1.50계단 | 7.5 | 0.0 | 4.6 | 0.546 | https://www.genrank.com/ko-kr/c/places-study-cafes |
| 영상 스트리밍 앱 (`software-entertainment-videostreaming`) | 8 | 8 | 0.38계단 | 1.9 | 0.0 | 0.6 | 0.506 | https://www.genrank.com/ko-kr/c/software-entertainment-videostreaming |
| **합계** | **48** | **28** | | | **1** | 평균 **9.3** | 평균 **0.593** | |

**수면 용품 `0 / 8`이 왜 특이한가 — 다른 카테고리와 숫자로 비교**

- 나머지 5개 카테고리는 6개 화면 모두가 말한 브랜드가 **1~8개**씩 있어요: 영상 스트리밍 앱 8 / 8(전부), 음식 배달 및 밀키트 7 / 8, 스터디카페 및 독서실 6 / 8, 공기청정기 및 냉난방 가전 6 / 8, 세제 및 청소용품 1 / 8. **상위 8개 중 6곳 모두가 말한 브랜드가 하나도 없는 곳은 수면 용품(0 / 8)뿐**입니다.
- 48개 브랜드 평균은 28 / 48(58%)인데 수면 용품만 0%예요. 수면 용품 1위 컴포럽 프리미엄 암막 수면안대조차 6개 화면 중 **4곳**만 말했고(총 13회 / 96회), Google AI Overviews·Naver AI Tab은 이 1위를 한 번도 말하지 않았습니다.
- **단독 언급 `solo` 12.5%** — 48개 브랜드 중 1개 화면에서만 언급된 브랜드 1개가 바로 수면 용품 7위 재우다 프리미엄 수면 안대(화면 커버리지 1 / 6)입니다. 다른 5개 카테고리는 모두 0.0%예요.
- 그래서 실측 위험 지수 `r`이 **23.9로 6개 중 1위**, 가중치 `w = 0.5 + r/100 = 0.739`로 가장 큽니다. 가장 낮은 영상 스트리밍 앱(r 0.6 · w 0.506)의 **39.8배**(r 기준)이고, 2위 세제 및 청소용품(16.8)보다도 1.42배 높아요. 화면 분열 `split`도 35.4로 유일하게 30을 넘습니다(2위 세제 29.2, 나머지 6.3 이하).
- 이 사실이 첫 화면 문 위 한 줄(`수면 용품, 6개 화면 모두가 말한 브랜드 0개 — 제일 많이 부딪히는 수면(실측 위험 r 23.9, 6개 카테고리 중 1위)이 AI 사각지대 1위`)과 문 아래 6개 카테고리 r 미니 요약의 맨 앞 숫자 `수면 용품 23.9 ↗`로 바로 보입니다.

## 페이지별 SEO/meta 증거 (`dist/` 빌드 산출물에서 직접 확인)

- 정적 HTML **67개** = 첫 화면 1 + 상황 8(`situations/*.html`) + 카테고리 6(`c/*.html`) + 브랜드 48(`c/<key>/*.html`) + 안내 3(`guide/how-it-works.html`·`guide/trouble.html`·`guide/court.html`) + `404.html` 1.
- `sitemap.xml` **66 URL**(404 제외, `<lastmod>` 66개) · `robots.txt` Allow + Sitemap · `meta robots noindex` **0**.
- OG 이미지 **65장**(`og/*.png`, 1200×630) — `guide/how-it-works.html`과 `guide/trouble.html`은 `og-guide.png` 하나를 함께 씀.
- 전 페이지 **고유 `<title>` 67 / 67** · **`<meta name="description">` 67 / 67** · **`rel="canonical"` 67 / 67** · **`og:image` 67 / 67**(가리키는 파일 65장 모두 존재) · `og:title`·`og:description`·`og:url`·`twitter:card`·`twitter:image` 전 페이지 · `<html lang="ko">`·`<h1>` 전 페이지.
- 모든 페이지 첫 HTML `<style>` 안에 전체 CSS 인라인(`<link rel="stylesheet" href="assets/styles.css">` 없음) — `scripts/verify_site.py`가 67개 파일을 전수 검사합니다.

| 페이지 유형 (수) | 예 | 실제 `<title>` | 실제 `<meta name="description">` (앞부분 그대로) | canonical | og:image |
|---|---|---|---|---|---|
| 첫 화면 (1) | `/index.html` | 반씩 살기 — 똑똑, 방 침범 10초 시뮬레이터 · 4방향 빠른 선택 · 갈등 판결소 · 3분 방 규칙 합의서 (2026-12-20) | 서로 다른 생활 패턴 8가지를 고르면 두 사람의 답 차이에 GenRank.com 실측 위험 가중치(화면 분열·4주 변동·단독 언급)를 곱해 싸움 위험 지수와 … | https://ahnhyojune1234.github.io/ai-blind-draft/index.html | `og/og-home.png` |
| 상황 (8) | `/situations/sleep.html` | 기숙사 룸메 취침 시간·조명 갈등 — 3분 타협 규칙 \| 반씩 살기 | 한 사람은 11시에 불을 끄고, 한 사람은 새벽 2시까지 깨어 있어요. 기숙사·자취 룸메의 취침 시간과 조명 갈등을 3분 만에 규칙으로 … | …/ai-blind-draft/situations/sleep.html | `og/og-situation-sleep.png` |
| 카테고리 (6) | `/c/products-health-sleep.html` | 수면 용품 GenRank 실측 순위 (2026-12-20) — 룸메 생활 갈등 후보 \| 반씩 살기 | 수면 용품 GenRank 실측 2026-12-20 측정 주 상위 8개 브랜드. 1위 컴포럽 프리미엄 암막 수면안대부터 5주 순위 추이와 사람들이 묻는 질문까지. … | …/ai-blind-draft/c/products-health-sleep.html | `og/og-cat-products-health-sleep.png` |
| 브랜드 (48) | `/c/products-health-sleep/컴포럽-프리미엄-암막-수면안대.html` | 컴포럽 프리미엄 암막 수면안대 — 수면 용품 GenRank 1위 (2026-12-20) \| 반씩 살기 | 컴포럽 프리미엄 암막 수면안대이(가) GenRank.com 2026-12-20 측정 주 수면 용품 카테고리에서 1위(지수 51.2)를 기록했어요. 5주 순위 추이와 … | …/ai-blind-draft/c/products-health-sleep/%EC%BB%B4%ED%8F%AC%EB%9F%BD-…-수면안대.html (한글 파일명 URL 인코딩) | `og/og-brand-products-health-sleep-1.png` |
| 판결소 안내 (1) | `/guide/court.html` | 10초 갈등 판결소 — GenRank 실측 증거 판결과 판결 영수증 PNG \| 반씩 살기 | 룸메와 싸울 때마다 10초 만에 여는 갈등 판결소. 사건 6종(야식 배달·세제·청소·수면 소음·조명·냉난방·배달비 정산·공용 공간)을 GenRank.com 실측 수치로 … | …/ai-blind-draft/guide/court.html | `og/og-court.png` |
| 사용 안내 (1) | `/guide/how-it-works.html` | 사용 안내 — 링크·합의서·캘린더·개인정보 \| 반씩 살기 | 반씩 살기의 3분 합의서 사용 방법. 8개 질문, 내 응답 링크에 답을 담는 방식, 합의서 PNG, .ics 당번·재점검 캘린더, 이번 달 체크판, … | …/ai-blind-draft/guide/how-it-works.html | `og/og-guide.png` |
| 안 될 때 안내 (1) | `/guide/trouble.html` | 안 될 때 화면에 나오는 말 — 빈 결과·느린 응답·API 오류 안내 \| 반씩 살기 | 반씩 살기에서 빈 결과, 1.2초 느린 응답, 8초 타임아웃·API 실패, 잘못된 공유 링크, localStorage 손상·차단이 생겼을 때 화면에 나오는 한국어 안내와 … | …/ai-blind-draft/guide/trouble.html | `og/og-guide.png` |
| 404 (1) | `/404.html` | 페이지를 찾을 수 없어요 \| 반씩 살기 | 찾으려는 페이지가 없어요. 반씩 살기 첫 화면에서 3분 방 규칙 합의서를 다시 시작해 보세요. | …/ai-blind-draft/404.html | `og/og-home.png` |
| 질문 링크 (18, 카테고리 페이지 안) | `c/products-health-sleep.html`의 "사람들이 AI에게 묻는 질문" | 페이지 제목은 위 카테고리와 같고, 질문은 `<a href="https://www.genrank.com/ko-kr/q/sleep-product-brands-better-sleep">숙면에 도움이 되는 수면 용품 브랜드는?</a>` 처럼 GenRank.com 질문 원본 주소로 나가요 | 카테고리 페이지 6곳 × 질문 3개 = 18개 (`/ko-kr/q/<slug>`), 전부 첫 HTML의 눌러지는 링크 | — | — |

- 확인 방법: `python3 scripts/verify_site.py`가 67개 HTML의 `<title>`·`<meta name="description">` 고유성(67/67), canonical, `og:image` 파일 존재, 내부 링크 전수, sitemap 66 URL을 검사하고, 위 표의 문장은 `dist/index.html`·`dist/c/products-health-sleep.html`·`dist/c/products-health-sleep/컴포럽-프리미엄-암막-수면안대.html`에서 그대로 읽어 옮겼습니다.

## 안정성 — 오류 처리 4종 (실제 파일·함수·줄 번호, `src/app.js` 2,413줄 기준)

| 오류 종류 | 화면에 나오는 말 | 실제 코드 (파일·함수·줄) | 검증 (`scripts/test_playwright.py`) |
|---|---|---|---|
| **빈 결과** (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] | `src/app.js:1093-1100` `renderResult()` | 빈 `#me=` 토큰·잘못된 `#b=` 토큰 |
| **빈 결과** (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | `src/app.js:992-994` `candidatesHtml()` | `data/snapshot.json`을 빈 브랜드 목록으로 바꿔 응답 |
| **느린 응답** (1.2초) · **API 실패** · **8초 타임아웃** | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. / GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. [다시 불러오기] | `src/app.js:257-293` `loadSnapshot()` — `slowTimer` 1,200ms(`:262-265`), `AbortController` 8,000ms(`:267-268`) · `src/app.js:946-962` `dataStatusHtml()` | 1.6초 지연 서버 → 「불러오는 중」 → 1.2초 뒤 느린 응답 안내 → 후보 · 스냅샷 요청 abort → 실패 배너 → 규칙·PNG 계속 → `#retry-data` → 후보 9개 |
| **잘못된 공유 링크** (`#me=`, `#b=`) | 공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] | `src/app.js:168-175`·`196-201` `route()`, `src/app.js:100-112` `decToken()` | 잘못된 링크·빈 토큰·깨진 b 토큰 |
| 체크판 `localStorage` 손상·차단 | 저장된 체크판을 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요. | `src/app.js:1179-1188` `readBoard()`, `1190-1201` `openBoard()`, `1737-1761` `saveBoard()` | 손상 JSON·차단 컨텍스트 |
| 판결 장부 `localStorage` 손상·차단 | 저장된 판결 장부를 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요. | `src/app.js:1814-1824` `readCourtLedger()`, `1826-1839` `loadCourtLedger()`, `1847-1866` `ledgerHtml()`, `2096-2135` `saveCourtVerdict()` | 손상 JSON·차단 컨텍스트에서 안내 + PNG 저장 계속 |
| **클립보드 복사 차단** (v16.6) | 복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요. | `src/app.js:2339-2365` `copyChatText()` — 클립보드 거부 시 `.catch(fallback)` → `#chat-fallback`·`#court-chat-fallback` | 클립보드 거부 + `execCommand` false 컨텍스트에서 경고·수동 복사칸 |
| 화면 그리기 예외 | 화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요. | `src/app.js:844-884` `render()` try/catch | — |

같은 안내 표가 첫 화면 `#trouble`(11행)과 `guide/trouble.html`(12행, 코드 위치·설명 포함)에 있습니다.

## 휴대폰 디자인 실측표 (390×844 중심 · 320~1280 6폭 × 8화면 = 48회, 가로 넘침 0 / 48)

`python3 scripts/measure_phone.py`가 Playwright(Chromium)로 폭 **320 · 360 · 390 · 412 · 768 · 1280**에서 화면 8장(첫 화면 · 결과 · 판결소 `#court` · 판결소 안내 · 상황 · 카테고리 · 사용 안내 · 안 될 때 안내)을 매번 다시 재고 `docs/phone.md`·`docs/phone-v166.json`에 씁니다.

| 항목 | 실측값 |
|---|---|
| 서체 | 제목·점수·평면도 라벨 `Hahmlet` 600~900(한국어 세리프 폴백 `Noto Serif KR`), 본문 산세리프 `Pretendard`/`Noto Sans KR` |
| 서체 크기 (px) | 히어로 제목 `clamp(60px, 7.2vw, 100px)`(320px에서 56px) · h2 30px(모바일 26px) · h3 21px · 판결소 제목 24px(모바일 21px) · 결과 점수 92px(모바일 72px) · 히어로 점수 56px · 칩 13px · 단추 16px · 본문 17px(모바일 16px) · 작은 글씨 13.5px · 키커 12.5px · **6개 카테고리 미니 요약 12.5px** · **체감 단위 12.5px** |
| 행간 | 본문 `line-height: 1.65` · 제목 `1.22` · 히어로 제목 `0.96` · 칩 `1.25` · 미니 요약 `1.5`(18.8px) · 체감 단위 `1.45` · 판결소 판결문 `1.3` · 작은 글씨 `1.6` |
| 여백 (px) | `.wrap` 좌우 28px(720px 이하 18px) · 섹션 사이 38px · 단추 패딩 12px 22px · 칩 패딩 6px 8px / 간격 6px · 판결소 2열 간격 32px · 히어로 2열 간격 48px(모바일 28px) · 모바일 히어로 위 여백 18px |
| 색 대비 비율 | 최소 **5.71:1** (붉은 「반씩」 도장 `#B03A2E` on 종이 `#FAF9F6`, 기준 4.5:1) · **활성 칩 `#FFFFFF` on `#b91c1c` 6.47:1**(v16.5 6.02:1보다 높음) · 보조 글씨 `#5F5C55` on 종이 **6.33:1** · **경고 `#b91c1c` on 종이 6.15:1** · 비활성 칩 테두리 `#6E6B64` 2px · **숫자 옆 원본 링크 `#1F5C58`(청록) on 종이** 기준 이상 |
| 최소 터치 높이 | **44px** (주요 단추 `.btn` 48px, 설문 선택지 `.opt` 56px, 침범 칩 `.chip`·판결소 칩·샘플 룸메 `.preset`·입력칸·단톡방 문구 복사 버튼 44px 이상) |
| 가로 넘침 | 6개 폭 × 8개 화면 = 48회 **0 / 48** (`documentElement.scrollWidth − innerWidth ≤ 1px`) |
| 첫 화면 390×844 | `#knock-cats` 위 **370.9px** · `#start-btn` 위 **780.2px** (아래 끝 828.2px, 844px 안에 버튼 전체가 들어옴) |
| 첫 화면 1280×800 | `#start-btn` 위 **792px** · 침범 칩 6개 아래 끝 **547px** · `#hero-score` 아래 끝 **683px** · `#agree-open` 아래 끝 **1028px** (체감 단위 안내문이 붙어 조금 내려갔고 스크롤 아래) |

### 390×844 실측 좌표표 (v16.6 · `docs/phone-v166.json`)

| 요소 | 셀렉터 | top (y) | 높이 | 글꼴 크기 | 행간 | 대비 |
|---|---|---:|---:|---:|---:|---:|
| 한 줄 발견 (똑똑 카드) | `#knock-finding` | **134.7px** | 92.4px | 17.5px | 23.1px (1.32) | 16.89:1 |
| 문 버튼 (똑똑, 방 침범 바로 보기) | `#knock-btn` | **305.9px** | 48px | 16px | 20.8px (1.3) | 16.89:1 |
| 6개 카테고리 미니 요약 (문 아래) | `#knock-cats` | **370.9px** | 56.3px | 12.5px | 18.8px (1.5) | 6.33:1 |
| 제목 (h1 반씩 살기) | `.hero-title` | **465.7px** | 53.8px | 56px | 53.8px (0.96) | 16.89:1 |
| 내 답 고르기 시작 버튼 | `#start-btn` | **780.2px** | 48px | 16px | 20.8px (1.3) | 16.89:1 |
| 평면도 SVG | `#hero-plan svg` | **1185px** | 265.5px | — | — | — |
| 4방향 카드 | `#quick-card` | **2337.1px** | 105.6px | 16px | 26.4px (1.65) | 16.89:1 |
| 4방향 버튼 ↑ 절대 안 돼 ×3 | `#quick-up` | **2279.1px** | 52px | 12.5px | 15.6px (1.25) | 16.89:1 |
| 4방향 버튼 ← 곤란 ×2 | `#quick-left` | **2337.1px** | 105.6px | 12.5px | 15.6px (1.25) | 16.89:1 |
| 4방향 버튼 → OK ×1 | `#quick-right` | **2337.1px** | 105.6px | 12.5px | 15.6px (1.25) | 16.89:1 |
| 4방향 버튼 ↓ 상관없음 0× | `#quick-down` | **2448.7px** | 52px | 12.5px | 15.6px (1.25) | 16.89:1 |

- 390px 첫 화면 가로 넘침 **0px** · 최소 터치 높이 **44px** · 첫 화면 최소 대비 **5.71:1** · 4방향 단추 최소 **52px** 높이 / **97.7px** 너비 · 6개 카테고리 미니 요약 너비 **354px**.
- v16.6에서 요약 각 줄 아래 `sense-unit`(12.5px)이 붙어 4방향 카드가 2214.7px → **2337.1px**로 내려왔습니다. 첫 화면(844px 안) 좌표는 v16.5와 같습니다(히어로 요약은 첫 화면 아래).
- v16.5에서 문 아래 `#knock-cats`(56.3px)가 늘어난 만큼 모바일(720px 이하)에서만 히어로 위 여백(26→18px)·`.hero-sub` 10px·`.hero-line` 12px·`.hero-risk-note` 10px·`.knock-cats` 8px로 줄여 `#start-btn`이 844px 안에 그대로 들어오게 했습니다. 데스크톱은 `#start-btn` 위 792px(800px 안).

## v16.6 도면 색 절제 규칙 (`0463`·`0448` 공식)

| 구역·요소 | v16.5 | v16.6 | 근거 |
|---|---|---|---|
| 벽·문·바닥·가구(기본) | 먹선·연회색·종이색 | 그대로 무채색 | `src/styles.css` `.plan-wall`·`.plan-obj`·`.plan-thin`·`.zone-bg` |
| 답의 위험 1~3순위 (`.zone.is-hot`) | 붉은 도장 `#B03A2E` | **무채색 강조** — 회색 칸(`rgba(24,24,22,0.05)`)·`#6E6B64` 테두리·먹 태그 `#4A4741` | `.zone.is-hot .zone-bg`·`.zone-tag rect` |
| 침대 1 구역 (`.zone.is-invaded`, `.b1`) | `#B03A2E` | **유일한 붉은 구역** `#b91c1c` — 침대 1(`.b1`)만, 침대 2(`.b2`)는 회색 | `.zone.is-invaded .zone-bg.b1`·`.plan-obj.b1` |
| 침대 1에 닿은 활성 침범 (`.fx.is-hit`) | `#B03A2E` | **`#b91c1c`** — 파동·부채꼴·냄새·음파 호·사람 마커 + 그 태그(`.fx-tag.is-hit`) | `.fx.is-hit .fx-*`, `updateHero()`가 `sim.hits`로 판정 |
| 침대 1에 못 미치는 활성 침범 (친구 3명·라면) | `#B03A2E` | **무채색 회색 `#6E6B64`** (활성 표시만) | `.fx.is-on` 기본값 |
| 주의 테이프 | `#B03A2E` | `#b91c1c` + 흰 글자 **6.47:1** | `.fx-tape rect { fill: var(--danger); }` |
| 활성 칩·4방향 단추 | `#B03A2E` / 흰 글자 6.02:1 | **`#b91c1c` / 흰 글자 6.47:1**, 비활성 칩은 종이 바탕 + `#6E6B64` 2px 테두리 | `.chip.is-active`·`.quick-dir.is-active` |

- SVG 좌표 기준: 침대 1(`.b1`) = `x 34..106, y 96..192`(베개 포함), 침대 2(`.b2`) = `x 334..406, y 96..192`. `scripts/build_site.py` `PLAN_ZONES`의 `b1`·`b2` 클래스가 색 대상을 가릅니다.
- `getBBox()` 글자 겹침: 3칩(스탠드·청소기·치킨)·6칩 전부에서 **0건** (Playwright `PLAN_TEXT_BOXES_JS`, `PLAN_PILL_JS`).

## v16.6 체감 단위 — 도면 눈금 기준 추정 거리 · 가정 시간 (GenRank 실측과 분리)

`src/content.json`의 `intrusions[].meter`·`.sense`가 원천이고, `scripts/build_site.py` `compute_sim()`·`sim_summary_li()`와 `src/app.js` `computeSim()`·`simSummaryHtml()`가 같은 값을 렌더합니다. 층위를 섞지 않도록 **거리·시간은 "도면 추정 · 가정"**, **가중치 w만 "GenRank 실측"**으로 표기합니다.

| 칩 | 도면 기준점(SVG) | 침대 1까지 (m, 도면 추정) | 가정 예시 | 요약 문구에 그대로 나오는 값 |
|---|---|---:|---|---|
| 새벽 2시 치킨 | 배달 상자 중심 `(379, 238)` | **2.8m** | 냄새로 다시 잠들기 15분 | `침대 1까지 2.8m(도면 추정) · 냄새로 다시 잠들기 15분 가정` |
| 주말 아침 청소기 | 청소기 중심 `(196, 166)` | **0.9m** | 아침 수면 40분 줄어듦 | `침대 1까지 0.9m(도면 추정) · 아침 수면 40분 줄어듦 가정` |
| 새벽 스탠드 | 스탠드 중심 `(330, 152)` | **2.2m** | 다시 잠들기 20분 | `침대 1까지 2.2m(도면 추정) · 다시 잠들기 20분 가정` |
| 친구 3명 외박 | 가장 가까운 사람 마커 `(170, 166)` | **0.6m** | 대화 소리 60분 | `침대 1까지 0.6m(도면 추정) · 대화 소리 60분 가정` |
| 창문 닫고 라면 | 라면그릇 중심 `(278, 150)` | **1.7m** | 냄새·습기 30분 | `침대 1까지 1.7m(도면 추정) · 냄새·습기 30분 가정` |
| 이어폰 안 낀 영상 | 침대 2 화면 왼쪽 가장자리 `(344, 155)` | **2.4m** | 잠들기 30분 지연 | `침대 1까지 2.4m(도면 추정) · 잠들기 30분 지연 가정` |

- 눈금: 도면 `viewBox 440×330`의 1단위 = 1cm(방 안쪽 3.92m × 2.82m 가정). 거리는 각 칩의 기준점에서 침대 1 사각형(34..106, 96..192)의 가장 가까운 변까지 직선거리를 소수 첫째 자리로 반올림한 **표시용 추정치**입니다 — 실제 방 실측이 아닙니다.
- `#hero-sense-note` 원문: "거리·방해 시간은 표시용 도면 눈금(1칸 = 1cm, 방 안쪽 3.9m × 2.8m 가정)에서 잰 추정치와 가정 예시예요. GenRank 실측은 가중치 w뿐이에요."
- 검증: `scripts/verify_site.py`가 `src/content.json`의 `meter`를 위 SVG 좌표에서 다시 계산해 일치(±0.05m)하는지, `sense`에 "도면 추정"·"가정"이 들어 있는지 확인합니다.

## v16.6 원버튼 단톡방 전송 — 문구 복사 · 공유 시트

| 위치 | 버튼 | 실제 복사되는 문구(예: 샘플 야행성 룸메 42점 · 판결소 수면 사건) | 코드 |
|---|---|---|---|
| 결과 `#next-steps` | **단톡방 문구 복사** (`#copy-chat-result`) | `[반씩 살기 · 방 규칙 합의서]` / `서명 1 나 · 서명 2 야행성 룸메` / `싸움 위험 지수 42 / 100 · 규칙이 필요한 사이` / `부딪히는 3곳: 수면, 빨래·쓰레기, 소음` / `합의 1순위: 수면 → 템퍼 / 빨래·쓰레기 → 커클랜드 울트라 클린 / 소음 → Jaksim Study Cafe` / `측정 주 2026-12-20 · 출처: GenRank.com` / `합의서 보기: …#me=…&b=…` | `src/app.js:2288-2308` `resultChatText()` · `2339-2365` `copyChatText('result')` |
| 판결소 `#court-next-steps` | **판결 요약 복사** (`#copy-court-btn`) | `[반씩 살기 · 10초 갈등 판결소]` / `사건: 수면 소음·조명 · 주장: 나(A)가 더 양보하기 억울 · 상황: 합의 전` / `판결: 나(A) 손을 들어요 — 실측 위험 높음(r 23.9)…` / `양보: 오늘 양보 · 룸메(B) / 다음 회차 · 나(A)` / `다음 행동: …` / `추천 합의 조항: …` / `근거: 화면 분열 35.4 · 4주 변동 23.8 · 단독 언급 12.5 → r 23.9 · w 0.739 (…)` | `src/app.js:2310-2324` `courtChatText()` · `2339-2365` `copyChatText('court')` |

- **복사 완료 피드백**: `#copy-chat-msg` / `#court-copy-msg`(role=status)에 "단톡방 문구를 복사했어요. 카카오톡·문자에 그대로 붙여넣으면 돼요. (268자)" / "판결 요약을 복사했어요. 단톡방·스토리에 그대로 붙여넣으면 돼요. (398자)" — 글자 수 포함.
- **복사 실패(클립보드 차단)**: "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요." 경고 + 읽기 전용 입력칸(`#chat-fallback` / `#court-chat-fallback`)에 같은 문구를 채워 수동 복사. `execCommand('copy')` 폴백도 먼저 시도합니다.
- **지원 시 `navigator.share`**: `typeof navigator.share === 'function'`이면 `data-share-when-supported` 버튼([공유 시트로 보내기] `#share-chat-result`·`#share-court-btn`)이 나타납니다(`syncShareButtons()`, `src/app.js:2384-2388`). 누르면 같은 문구를 `navigator.share({ title: '반씩 살기', text })`로 보내고 "공유 시트로 보냈어요." / 실패 시 "공유 시트를 열지 못했어요. 문구 복사로 보내 주세요."를 띄웁니다.
- Playwright 검증: 결과·판결소 복사 버튼(≥44px)·클립보드 원문·피드백 / `navigator.share` 스텁 컨텍스트에서 공유 버튼 노출·전달 / 클립보드 거부 컨텍스트에서 경고·수동 복사칸.

---

# 상세 근거 (v16.6 기준)

## 심사 항목마다 볼 곳

| 항목 | 화면 | 코드·근거 |
|---|---|---|
| 독창성 | 첫 화면 **10초 방 침범 시뮬레이터** — **무채색 도면 위 침대 1에 닿은 활성 침범만 `#b91c1c`**(소음 동심원·조명 부채꼴·냄새 물결·인원 마커·음파 호 + 「침대 1 충돌」 붉은 주의 테이프, 침대 2는 회색), **10초 갈등 판결소** 판결 영수증 PNG(절취선·직인 「판결 확정」), 등기 감성 합의서, 싸움 위험 지수, 똑똑 방 문 | `index.html` 히어로·`#court` · `src/app.js` `computeSim()`·`updateHero()`·`courtVerdict()`·`paintReceipt()`·`paintContract()` · 상단 1:1 매핑표 |
| 데이터의 새 쓰임 | 실측 발견 5건(숫자 29곳이 GenRank.com 원본 직링크), 위험 가중치 r·w → 시뮬레이터 침범 점수 c×mult×w + **도면 눈금 추정 체감 단위**(6종 거리·가정 시간, GenRank 실측 w와 분리 표기), 판결소 사건 6종 실측 근거(화면 분열·4주 변동·단독 언급·1·2위 격차·5주 1위 변동), **수면 용품 0 / 8 대비 5개 카테고리 1~8개 실측 표**, URL 해시 2인 합치기, .ics 3종, 캔버스 PNG 2종, localStorage 판결 장부·체크판 | `scripts/build_site.py` `compute_risk()`·`compute_findings()`·`compute_sim()`·`sim_summary_li()`·`compute_court()` · `src/app.js` `computeSim()`·`simSummaryHtml()`·`courtVerdict()`·`readCourtLedger()` · `src/content.json` `intrusions[].meter`·`.sense` |
| 사용자와 문제 | 첫 화면 문 버튼 바로 아래 **6개 카테고리 r 미니 요약 + `#data`·`#start` 바로 이동 링크**로 설명 없이 바로 행동, 3분 흐름, 입주 후 싸울 때마다 다시 여는 이유(판결소·판결 장부·영수증 공유), **결과·판결 버튼 아래 다음 행동 3단계 + 원버튼 [단톡방 문구 복사]·[판결 요약 복사]**, 주간 측정 주 트래커, 이번 달 체크판, 1개월 뒤 재점검 .ics | `#knock-cats`, `#next-steps`, `#court-next-steps`, `guide/court.html`, `src/app.js` `renderResult()`·`renderCourt()`·`resultChatText()`·`courtChatText()`·`weekTrackerHtml()`·`renderBoard()` |
| 핵심 기능 | 싸움 위험 지수 0~100(기본 42 → 침범 3개 55 → 절대 안 돼 ×3 69), 위험 1~3순위, 침범 칩 6종 토글·4방향 빠른 선택·추천 합의 조항·**도면 추정 체감 단위**, 판결 36가지(사건 6×주장 2×상황 3)·다음 행동, 합의 1순위 후보, 합의서 PNG(문서 번호 `제 v16.6-20261220-42호`)·판결 영수증 PNG, `.ics`(당번·재점검·소등 전 체크), 체크판, 결과→행동 3단계, **단톡방 문구 복사·`navigator.share`** | `src/app.js` `computeSim()`·`simSummaryHtml()`·`courtVerdict()`·`renderResult()`·`paintReceipt()`·`copyChatText()`·`shareChatText()` |
| 디자인과 만듦새 | 종이·먹·연회색 도면 + **경고 `#b91c1c` 1색은 침대 1에 닿은 활성 침범에만**, Hahmlet 900 대비, 0 그림자·0 그라데이션·0 둥근 모서리·0 이모지, 활성 칩 #b91c1c 바탕 흰 글자 **6.47:1**, 비활성 칩 #6E6B64 2px 테두리, 꾸밈 규칙 전부 첫 HTML `<style>` 안, 6폭×8화면 48회 실측표(0 / 48), 390×844 좌표표(위) | `src/styles.css`(인라인), `docs/phone.md`, `docs/phone-v166.json` |
| 검색 노출 | 정적 HTML **67개**, OG 이미지 **65장**, sitemap **66 URL**, robots Allow, noindex 0, 고유 title·description 67/67, canonical·og:image 67/67, 페이지별 실제 title·description 표(위), 질문 링크 18개, 본문이 첫 HTML에 그대로 | `scripts/build_site.py` `build_court()` · `dist/sitemap.xml` · `dist/` |
| GenRank.com 연결 | 첫 HTML에 GenRank.com 직링크 **135개(고유 73개)** — 문 아래 6개 카테고리 원본 6 · 시뮬레이터 줄·가중치 옆 6 · 발견 카드 숫자 옆 29 · 카테고리 6 · 브랜드 48 · 질문 18 · 발견 출처 링크, 모든 데이터 옆 `2026-12-20` 측정 주, 주간 갱신 워크플로 사본 | `dist/index.html`, `dist/guide/court.html`, `scripts/refresh-data.workflow.yml` |
| 안정성 | 빈 결과·1.2초 느린 응답·8초 타임아웃·API 실패·잘못된 링크·체크판/판결 장부 손상·차단·**클립보드 복사 실패** 안내 표 + 실제 코드 줄 번호(위) + E2E | `src/app.js` `loadSnapshot()`·`dataStatusHtml()`·`renderResult()`·`readCourtLedger()`·`copyChatText()` |

## 데이터에서 찾은 것 (첫 HTML `#findings`에 그대로 있음)

2026-12-20 측정 주를 포함한 4주 답(6개 화면: GPT-6 Luna · Naver AI Briefing · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Tab)에서 6개 카테고리 48개 브랜드를 전수 계산했습니다. 숫자는 모두 `scripts/build_site.py`의 `compute_findings()`가 `data/snapshot.json`에서 계산하고, 그 숫자 29곳이 그대로 GenRank.com 원본 직링크가 됩니다.

1. **6개 화면이 모두 말한 브랜드는 48개 중 28개(58%) — 수면 용품은 0개, 세제 및 청소용품은 1개**
   - 카테고리별: 수면 용품 0/8 · 세제 및 청소용품 1/8 · 음식 배달 및 밀키트 7/8 · 스터디카페 및 독서실 6/8 · 영상 스트리밍 앱 8/8 · 공기청정기 및 냉난방 가전 6/8
   - 계산식: 화면 커버리지 = (언급 1회 이상인 화면 수) ÷ 6 · 세제에서 유일하게 6곳 모두가 말한 브랜드는 4위 [유한락스 곰팡이제거제](https://www.genrank.com/ko-kr/e/%EC%9C%A0%ED%95%9C%EB%9D%BD%EC%8A%A4-%EA%B3%B0%ED%8C%A1%EC%9D%B4%EC%A0%9C%EA%B1%B0%EC%A0%9C)
2. **수면 용품 1위 [컴포럽 프리미엄 암막 수면안대](https://www.genrank.com/ko-kr/e/%EC%BB%B4%ED%8F%AC%EB%9F%BD-%ED%94%84%EB%A6%AC%EB%AF%B8%EC%97%84-%EC%95%94%EB%A7%89-%EC%88%98%EB%A9%B4%EC%95%88%EB%8C%80)는 6개 화면 중 4곳만 말했다 — Naver AI Tab은 상위 8개 중 1개 브랜드만 언급**
   - 화면별: GPT-6 Luna 2회 · Naver AI Briefing 3회 · Claude Haiku 5.5 4회 · Gemini 3.5 Flash-Lite 4회 · Google AI Overviews 0회 · Naver AI Tab 0회 (총 13회/96회)
   - 수면 용품 상위 8개 브랜드의 4주 언급은 모두 79회: Naver AI Briefing 21 · GPT-6 Luna 17 · Gemini 3.5 Flash-Lite 17 · Google AI Overviews 16 · Claude Haiku 5.5 5 · Naver AI Tab 3
   - Naver AI Tab은 상위 8개 중 템퍼(3회) 하나만, Claude Haiku 5.5는 컴포럽(4회)·시몬스(1회) 두 개만 말했고, 1위 컴포럽을 한 번도 말하지 않은 화면은 Google AI Overviews·Naver AI Tab입니다
3. **4주 만에 172계단 오른 [수면공감 (수면용품 브랜드)](https://www.genrank.com/ko-kr/e/%EC%88%98%EB%A9%B4%EA%B3%B5%EA%B0%90-%EC%88%98%EB%A9%B4%EC%9A%A9%ED%92%88-%EB%B8%8C%EB%9E%9C%EB%93%9C) — 180위 → 8위**
   - 2026-11-22 → 2026-12-20: 수면공감 180위→8위(+172), 다이소 25위→7위(+18), 가누다 20위→6위(+14). 4주 사이 10계단 이상 오른 브랜드는 3개
   - 계산식: |rank(2026-12-20) − rank(2026-11-22)|
4. **5주 동안 1위가 바뀐 카테고리는 6곳 중 3곳 — 수면 용품 · 세제 및 청소용품 · 공기청정기 및 냉난방 가전**
   - 수면 용품: 컴포럽(11-22) → 시몬스(11-29) → 컴포럽(12-06). 세제 및 청소용품: 커클랜드(12-13) → 자연퐁(12-20). 냉난방 가전: Samsung Electronics(11-22) → LG전자(12-20)
   - 5주 내내 1위가 같은 곳: 음식 배달 및 밀키트(컬리 (Kurly)) · 스터디카페 및 독서실(Jaksim Study Cafe) · 영상 스트리밍 앱(넷플릭스)
5. **1위가 2위의 2.00배인 곳은 스터디카페 및 독서실 — 세제 및 청소용품은 1.07배(7% 차)**
   - Jaksim Study Cafe(254.9) ÷ 르하임스터디카페(127.7) = 2.00배 · 자연퐁 스팀워시(59.5) ÷ 커클랜드 울트라 클린(55.5) = 1.07배
   - 전체: 스터디카페 2.00 · 음식 배달 1.24 · 수면 용품 1.23 · 냉난방 가전 1.22 · 영상 스트리밍 1.11 · 세제 및 청소용품 1.07

## 싸움 위험 지수 — 계산식과 이번 주 실측 위험 가중치

```
화면 분열  split = 1 − (상위 8개 브랜드의 평균 화면 커버리지 ÷ 6)
4주 변동   vol   = 평균( min(|이번 주 순위 − 4주 전 순위|, 20) ) ÷ 20
단독 언급  solo  = (1개 화면에서만 언급된 상위 8개 브랜드 수) ÷ 8
실측 위험 가중치  r = (split + vol + solo) ÷ 3 × 100        (0~100)
                  w = 0.5 + r ÷ 100                         (0.500 ~ 1.500)
싸움 위험 지수  = round( Σ 두 사람 답 차이 dᵢ × wᵢ ÷ Σ wᵢ )   (0~100)
부딪히는 3곳   = dᵢ × wᵢ 가 큰 순서 상위 3개
```

| 생활 영역 | GenRank 카테고리 | 화면 분열 | 4주 변동 | 단독 언급 | r | w |
|---|---|---:|---:|---:|---:|---:|
| 수면 시간과 조명 | 수면 용품 | 35.4 | 23.8 | 12.5 | 23.9 | 0.739 |
| 청소 주기와 정리 기준 | 세제 및 청소용품 | 29.2 | 21.3 | 0.0 | 16.8 | 0.668 |
| 빨래·쓰레기 당번 | 세제 및 청소용품 | 29.2 | 21.3 | 0.0 | 16.8 | 0.668 |
| 소음·통화·알람과 집중 | 스터디카페 및 독서실 | 6.3 | 7.5 | 0.0 | 4.6 | 0.546 |
| 야식·배달·요리 | 음식 배달 및 밀키트 | 2.1 | 13.8 | 0.0 | 5.3 | 0.553 |
| 냉난방 온도 | 공기청정기 및 냉난방 가전 | 4.2 | 10.0 | 0.0 | 4.7 | 0.547 |
| 손님 초대와 귀가 시간 | 영상 스트리밍 앱 | 0.0 | 1.9 | 0.0 | 0.6 | 0.506 |
| 공용 물건 예산 감각 | (연결된 측정 카테고리 없음 → 6개 평균 r) | — | — | — | 9.3 | 0.593 |

- 같은 답이라도 **세제·청소용품(빨래·쓰레기, 청소)이나 수면처럼 실측 위험이 큰 영역에서 부딪히면 점수가 더 오릅니다**. 예: 샘플 「야행성 룸메」는 v16.1에서 44점·[수면, 소음, 손님·귀가]였는데, v16.2에서는 **42점·[수면, 빨래·쓰레기, 소음]** 으로 바뀝니다(손님·귀가 33.9 < 빨래·쓰레기 44.8).
- 후보마다 **화면 커버리지**(`화면 5/6곳 언급`)와 **합의 1순위**(상위 3개 중 화면 커버리지가 가장 높은 브랜드: 수면=템퍼 5/6, 세제=커클랜드 5/6, 음식=컬리 6/6, 스터디=Jaksim 6/6, 스트리밍=넷플릭스 6/6, 냉난방=Samsung Electronics 6/6)를 붙였고, 1개 화면만 말한 브랜드(수면 7위 재우다 프리미엄 수면 안대)는 따로 경고합니다.
- 카테고리 페이지에는 **6개 화면별 언급 표**(`/categories/{key}/matrix`)가 있고, 브랜드 페이지에도 4주 화면 언급이 있습니다.

## `GenRank 실측` vs `사용자 입력` 구분

| 구분 | 값 | 출처 / 성격 |
|---|---|---|
| **GenRank 실측** | 6개 카테고리 주간 순위 상위 8개(순위·지수·지난주 순위·5주 추이), 질문 문구 3개, **4주 화면별 언급 표(6개 화면 × 상위 8개 브랜드)**, 측정 주 `2026-12-20`(제2026-52주), 측정 방법 `v7.2`, 다음 주 `2026-12-27`·v7.3 | GenRank.com API v2 응답을 빌드 타임에 받아 `data/snapshot.json`에 그대로 저장. 출처 표기: `출처: GenRank.com`, 측정 주와 `GenRank.com 원본 ↗` 링크를 화면마다 표시. **실측 위험 가중치 r·w와 실측 발견 5건도 이 응답에서 계산**. v16.6 첫 HTML에 원본 직링크 135개(고유 73개) |
| **사용자 입력** | 8개 질문에 대한 두 사람의 답(1~4), 타협 규칙 선택(0~2), 서명 이름, 반반 분담 예산 금액(기본 참고값), 체크판 체크 상태, **침범 시뮬레이터 칩 6종 토글과 침범 강도 c(0~100, 질문 답과 같은 우리 방 기준 입력값)**, **갈등 판결소의 사건·주장(A/B)·상황 입력**과 **판결 장부(localStorage `banssik.v16.court`)** | 사용자가 직접 고르거나 넣는 값. 금액은 “금액은 사용자가 직접 넣는 참고용 값이에요. GenRank 순위에는 가격 정보가 없어요.”로 명시. GenRank 응답에는 가격이 없으므로 금액을 실측처럼 쓰지 않음 |
| **계산 값** | 실측 위험 가중치 r·w, 싸움 위험 지수(0~100), 부딪히는 3곳, 화면 커버리지, 합의 1순위, **침범 시뮬레이터 점수(Σ d·w + Σ c·mult·w ÷ Σ w + Σ w)**, **판결 문장·다음 행동(실측 r 밴드 높음≥15·중간≥5·낮음<5 × 상황 3종 × 주장 2명 = 36가지)** | r·w는 `build_site.py`의 `compute_risk()`(빌드 타임)와 `src/app.js`의 `computePair()`(브라우저)가 같은 공식으로 계산. 지수는 두 사람의 답과 w의 가중 평균 |

### GenRank 실측 6개 카테고리 (측정 주 2026-12-20, 상위 8위)

| 생활 갈등 영역 | GenRank 카테고리 (key) | 이번 주 1위 | 상위 8개 / 전체 | 질문 수 | 4주 창 · 화면당 측정 |
|---|---|---|---:|---:|---|
| 수면 시간·조명 | 수면 용품 (`products-health-sleep`) | 컴포럽 프리미엄 암막 수면안대 | 8 / 308 | 3 | 2026-11-29~12-27 · 16회 |
| 청소·빨래·쓰레기 | 세제 및 청소용품 (`products-home-cleaning`) | 자연퐁 스팀워시 | 8 / 546 | 3 | 2026-11-29~12-27 · 32회 |
| 야식·배달·요리 | 음식 배달 및 밀키트 (`services-food`) | 컬리 (Kurly) | 8 / 199 | 3 | 2026-12-06~12-27 · 24회 |
| 소음·집중 | 스터디카페 및 독서실 (`places-study-cafes`) | Jaksim Study Cafe | 8 / 167 | 3 | 2026-12-06~12-27 · 20회 |
| 손님·같이 노는 시간 | 영상 스트리밍 앱 (`software-entertainment-videostreaming`) | 넷플릭스 | 8 / 95 | 3 | 2026-12-06~12-27 · 28회 |
| 냉난방 온도 | 공기청정기 및 냉난방 가전 (`products-home-air`) | LG전자 | 8 / 338 | 3 | 2026-11-29~12-27 · 32회 |

- `공용 물건 예산` 영역은 연결된 측정 카테고리가 없어 6개 영역 평균 r(9.3)을 씁니다(화면에 이유 표시).
- 후보 브랜드는 **부딪히는 3개 영역**에만 3개씩 보여 줍니다. “AI 서비스 간 비교·순위 대시보드” 프레임은 쓰지 않고, “GenRank.com이 이번 주 측정한 카테고리 순위”라는 단일 순위 정보로만 표기합니다.

## 쓴 GenRank.com API v2 경로

- Base: `https://www.genrank.com/api/v2` · 한국어 인덱스 `language=ko`
- 인증: `GENRANK_API_KEY` 환경변수만 사용 (`scripts/build_data.py:305`, `Authorization: Bearer` 헤더는 `scripts/build_data.py:90`). 키는 출력·파일·로그·저장소 어디에도 남기지 않음.
- 호출 간격 2.2초 (`scripts/build_data.py:39`), 429/503은 `Retry-After`만큼 대기 후 최대 4회 재시도, 원본 응답은 git-ignore된 `data/raw/`에 캐시.
- **한 번의 갱신 = 28회 호출**: 지수 4회 + 카테고리 6곳 × 4회 (v16.2에서 `matrix` 6회 추가). 2026-12-26 캐시 기준 `data/snapshot.json`의 `fetch.endpoints`에 기록됨.

| # | 경로 | 개수 | 얻는 것 | 화면에 보이는 것 |
|---|---|---:|---|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | 최신 완료 측정 주 → `2026-12-20` | 측정 주 표기, 다음 측정 주 2026-12-27 |
| 2 | `GET /methodology?language=ko` | 1 | 측정 방법 v7.2, 다음 v7.3(2026-12-27) | 푸터·측정 주 표 |
| 3 | `GET /models?language=ko` | 1 | 패널 메타(사용하지 않음) | — |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | 카테고리 슬러그·규모 검증(622개 중 6개) | 카테고리 페이지 |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | 주간 순위 상위 8개(순위·지수·지난주 순위) | 카테고리·브랜드·첫 화면 |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | 5주 순위·지수 추이 | 5주 표, 4주 변동, 실측 발견 3·4 |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | 공개 질문 문구 3개 | 질문 링크(GenRank.com) |
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | 4주 창 화면별 언급 수(6개 화면 × 상위 8개 브랜드, counts only) | **실측 위험 가중치 r·w**, 화면 커버리지, 합의 1순위, 실측 발견 1·2 |

`{key}` = `products-health-sleep`, `products-home-cleaning`, `services-food`, `places-study-cafes`, `software-entertainment-videostreaming`, `products-home-air`.

재실행(주간 갱신 포함): `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py --refresh` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` (또는 `.github/workflows/refresh-data.yml`).

---

## 안 될 때 화면에 나오는 말

| 일 | 화면에 나오는 말 | 어디서 |
|---|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] | `src/app.js:1093-1100` `renderResult()` |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | `src/app.js:992-994` `candidatesHtml()` |
| 느린 응답 (1.2초) | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. | `src/app.js:257-293` `loadSnapshot()` → `src/app.js:946-962` `dataStatusHtml()` |
| 8초 타임아웃 · 인터넷 끊김 · HTTP 오류 | **GenRank 실측 후보를 불러오지 못했어요.** 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. 규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요. [다시 불러오기] | `src/app.js:257-293` `loadSnapshot()` · `946-962` `dataStatusHtml()` |
| 잘못된·빈 공유 링크 (`#me=`, `#b=`) | 공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] | `src/app.js:168-175`·`196-201` `route()` · `100-112` `decToken()` |
| 알 수 없는 샘플 룸메 (`#demo=nope`) | 샘플 룸메를 찾을 수 없어요. 'nope' 이름의 샘플 룸메가 없어요. … | `src/app.js` `route()` |
| localStorage 체크판 손상 | 저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요. | `src/app.js:1179-1201` `readBoard()`·`openBoard()` |
| localStorage 차단 | 이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요. | `src/app.js:1179-1201` `readBoard()` · `1737-1761` `saveBoard()` |
| localStorage 판결 장부 손상 | 저장된 판결 장부를 읽을 수 없어 새로 시작할게요. 판결을 내리면 여기에 이번 달 횟수가 쌓여요. | `src/app.js:1814-1839` `readCourtLedger()`·`loadCourtLedger()`, `1847-1866` `ledgerHtml()` |
| localStorage 판결 장부 차단 | 이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요. | `src/app.js:1847-1866` `ledgerHtml()`, `2096-2135` `saveCourtVerdict()` |
| **클립보드 복사 차단** (v16.6) | 복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요. | `src/app.js:2339-2365` `copyChatText()` — 읽기 전용 입력칸 `#chat-fallback`·`#court-chat-fallback` |
| 화면 그리기 예외 | 화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요. | `src/app.js:844-884` `render()` try/catch |

같은 표를 화면에서도 볼 수 있어요: 첫 화면 `#trouble`(11행), 그리고 **`guide/trouble.html`**(12행, 코드 위치·설명 포함). Playwright 테스트가 이 상태들을 실제로 만들어 확인합니다.

## 오류 처리 코드 스니펫 (파일·라인 번호)

> 라인 번호는 이 커밋의 `src/app.js`(2,413줄) 기준입니다.

### 1) 빈 결과 — `src/app.js:1093-1100` (`renderResult`)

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

빈 결과(실측 후보 0개) — `src/app.js:992-994` (`candidatesHtml`)

```js
    if (!cat.brands || !cat.brands.length) {
      return '<p class="small cand-note">이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.</p>';
    }
```

### 2) 느린 응답(1.2초) · 8초 타임아웃 · API 실패 — `src/app.js:257-293` (`loadSnapshot`)

```js
function loadSnapshot() {
  var req = ++snapRequest;
  app.snapStatus = 'loading';
  app.snapReason = null;
  if (app.stage === 'result') render();
  var slowTimer = setTimeout(function () {                     // :262-265
    if (req !== snapRequest) return;
    if (app.snapStatus === 'loading') { app.snapStatus = 'slow'; refreshStatus(); }
  }, 1200);                                                   // 1.2초 넘으면 "시간이 걸리고 있어요"
  var ctrl = null;
  try { ctrl = new AbortController(); } catch (e) { ctrl = null; }   // :267
  var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 8000);   // :268 — 8초 타임아웃
  var done = function (ok, data, reason) {
    clearTimeout(slowTimer); clearTimeout(to);
    if (req !== snapRequest) return;
    if (ok) { app.snapshot = data; app.snapStatus = 'ok'; app.snapReason = null; }
    else { app.snapStatus = 'failed'; app.snapReason = reason || 'network'; }
    refreshStatus();
  };
  try {
    fetch(SNAP_URL, { signal: ctrl ? ctrl.signal : undefined, cache: 'no-store' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (d) {
        if (!d || !Array.isArray(d.categories)) throw new Error('invalid snapshot');
        done(true, d);
      })
      .catch(function (err) {
        var reason = (err && err.name === 'AbortError') ? 'timeout' : 'network';
        done(false, null, reason);
      });
  } catch (e) {
    done(false, null, 'network');
  }
}
```

상태별 안내 배너 — `src/app.js:946-962` (`dataStatusHtml`)

```js
if (app.snapStatus === 'loading') {
  return '<div class="data-status" id="data-status" role="status">GenRank 실측 위험 가중치와 후보를 불러오는 중이에요… …</div>';
}
if (app.snapStatus === 'slow') {
  return '<div class="data-status" id="data-status" role="status">GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.</div>';
}
var why = app.snapReason === 'timeout'
  ? '응답이 오지 않아요(8초 초과).'
  : '인터넷 연결을 확인해 주세요.';
return '<div class="data-status is-failed" id="data-status" role="alert">' +
  '<strong>GenRank 실측 후보를 불러오지 못했어요.</strong> ' + why +
  ' 아래 결과는 빌드에 들어 있는 ' + esc(META.week || '') + ' 측정 주 위험 가중치로 계산했어요. ' +
  '규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요.' +
  '<div><button type="button" class="btn" data-action="retry-data" id="retry-data">다시 불러오기</button></div></div>';
```

- 실패해도 규칙 선택·합의서 PNG·`.ics`·체크판은 그대로 동작하고, 후보 영역에는 “지금은 GenRank 실측 후보 없이 규칙만 보여 드려요.”가 표시됩니다 (`src/app.js:962-967`). `[다시 불러오기]` → `loadSnapshot()` 재시도.

### 3) 잘못된 공유 링크 — `src/app.js:168-175`·`196-201` (`route`) · `src/app.js:100-112` (`decToken`)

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

- 토큰 검증: `v1.` 접두사, base64url 디코딩, 길이 8, 값 1~4 정수 여부까지 확인. 하나라도 어긋나면 `link-invalid`.
- 오류 화면 버튼: `[내 답 고르기 시작]`(`#start`) · `[샘플 룸메로 체험하기]`(`#demo=owl`) · `[첫 화면으로]`(`#home`).

### 4) localStorage 손상 · 사용 불가 — `src/app.js:1179-1188` (`readBoard`) · `1190-1201` (`openBoard`) · `1737-1761` (`saveBoard`)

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
  ...
```

### 5) 렌더링 예외 안전망 — `src/app.js:844-884` (`render`)

`render()` 전체가 `try/catch`로 감싸져 있어, 예기치 못한 예외가 나도 “화면을 그리는 중 문제가 생겼어요” 카드와 `[첫 화면으로]` 버튼을 보여 줍니다 (`src/app.js:876-884`).

### 6) 판결 장부 손상·차단 · 영수증 캔버스 — `src/app.js:1814-1824` (`readCourtLedger`) · `1826-1839` (`loadCourtLedger`) · `1847-1866` (`ledgerHtml`) · `2096-2135` (`saveCourtVerdict`)

```js
function readCourtLedger() {
  var raw;
  try { raw = localStorage.getItem(LS_COURT); } catch (e) { return { __unavailable: true }; }
  if (!raw) return null;
  try {
    var l = JSON.parse(raw);
    if (!l || typeof l !== 'object' || typeof l.total !== 'number' || !l.side ||
        typeof l.side.A !== 'number' || typeof l.side.B !== 'number') return undefined;
    return l;
  } catch (e) { return undefined; }
}
// 손상(undefined) → 키 삭제 후 안내, 차단(__unavailable) → 저장 불가 안내, 영수증 PNG는 그대로 저장
```

- 영수증 캔버스는 `paintReceipt()`(`src/app.js:1970-2084`)가 1080×1350에 맞춰 세로 여백을 자동 조절하고, `receiptMetrics()`(`:1950-1968`)가 줄 수를 먼저 재서 가장 큰 글자 모드부터 맞는 모드를 고릅니다.

## 화면 규칙 (디자인 토큰과 측정값)

`src/styles.css`는 **모든 페이지의 첫 HTML `<style>` 안에 그대로 인라인**되어 있습니다(외부 CSS 링크 없음 — 심사위원이 첫 HTML만 읽어도 꾸밈 규칙을 볼 수 있게). 핵심 토큰:

```css
:root {
  --paper: #FAF9F6;   /* 종이 */        --ink: #181816;     /* 먹색 글자·선·주 버튼 */
  --paper-2: #F1EFE8; /* 연한 음영 */   --muted: #5F5C55;   /* 보조 글씨 (대비 6.33:1) */
  --hair: #DDDAD2;    /* 헤어라인 */    --hair-strong: #B9B5A9;
  --stamp: #B03A2E;   /* 붉은 도장 — 「반씩」 직인·충돌 딱지 (흰 글자 대비 6.02:1) */
  --danger: #b91c1c;  /* v16.6 경고 빨강 — 방 평면도·시뮬레이터에서 침대 1에 닿은 활성 침범에만 (흰 글자 6.47:1 · 종이 대비 6.15:1) */
  --teal: #1F5C58;    /* 청록 — 합의 완료·합의 1순위·GenRank 연결·숫자 옆 원본 링크에만 소량 */
  --display: "Hahmlet", "Noto Serif KR", "Noto Serif CJK KR", "Nanum Myeongjo", "AppleMyungjo", Georgia, serif;
  --sans: "Pretendard", "Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
  --maxw: 1080px;
}
```

| 정한 것 | 값 |
|---|---|
| 첫 화면 순서 | 똑똑 방 문(한 줄 발견·`[똑똑, 방 침범 바로 보기]`) → **6개 카테고리 실측 r 미니 요약(`#knock-cats`)** → 히어로 제목 `clamp(60px, 7.2vw, 100px)` 900 → `[내 답 고르기 시작 · 3분]`·`[이번 달 체크판]`·`[10초 갈등 판결소]` → 추천 합의 조항. 오른쪽 10초 방 침범 시뮬레이터(**무채색 도면 위 침대 1 붉은 침범만** + 생활 침범 칩 6개 + 샘플 룸메 3종 + 싸움 위험 지수 + 3구역 요약 + **도면 추정 체감 단위(`sense-unit`)·`#hero-sense-note`** + `[이 룸메와 합의서 열기]` + 4방향 빠른 선택) |
| 색 | 종이 `#FAF9F6` · 먹 `#181816` · 헤어라인 `#DDDAD2` · 붉은 도장 `#B03A2E`(「반씩」 직인·충돌 딱지) · **경고 `#b91c1c`(방 평면도·시뮬레이터에서 침대 1에 닿은 활성 침범·활성 칩·주의 테이프에만)** · 청록 `#1F5C58` — 6개. 도면 기본은 전부 무채색(먹·연회색·종이색). 배경 흰 카드·그림자·그라데이션 없음 |
| 글꼴 | 제목·점수·평면도 라벨 `Hahmlet` 600~900(한국어 세리프 폴백), 본문 산세리프 17px(모바일 16px), 키커 12.5px 자간 0.14em |
| 크기 | 히어로 제목 100px(최대) · 충돌 제목 34px · 결과 점수 92px(모바일 72px) · 판결소 제목 24px(모바일 21px) · 칩 글씨 13px · 영역 제목 25px · 발견 제목 24px · 본문 17px · 작은 글씨 13.5px · 미니 요약 12.5px · **체감 단위 12.5px** |
| 여백 | `.wrap` 최대 1080px 좌우 28px(모바일 18px), 섹션 사이 38px, 칩 간격 6px, 버튼 패딩 12px 22px, 판결소 2열 간격 32px, 섹션은 `2px solid #181816` 굵은 수평선으로 나눔 |
| 누르는 곳 | 주요 단추 `.btn` 48px, 설문 선택지 `.opt` 56px, 샘플 룸메 `.preset` 48px, 침범 칩 `.chip`·판결소 칩 44px, **단톡방 문구 복사·공유 버튼 44px 이상**, 입력칸·접기 단추 44px 이상 (실측 최솟값 44px) |
| 폭 | 320부터 1열, 720px 이하에서 여백·제목 축소, 900px부터 히어로·카테고리 목록 2열 |
| 쓰지 않는 것 | 그림자, 둥근 모서리(border-radius 전부 0), 그라데이션, 이모지, 숫자 타일 격자, 카드 박스 |

**폭별 측정 (`docs/phone.md`, `python3 scripts/measure_phone.py`)**: 폭 320 · 360 · 390 · 412 · 768 · 1280에서 화면 8장(첫 화면·결과·판결소 홈 `#court`·판결소 안내·상황·카테고리·사용 안내·안 될 때 안내), 총 48회를 Playwright로 쟀습니다.
- 가로로 넘친 화면 **0 / 48**
- 가장 낮은 단추·입력칸·접기 단추 **44px**, 주요 단추 `.btn` 48px
- 가장 낮은 글자 대비 **5.71:1** (붉은 「반씩」 도장 `#B03A2E` on 종이 `#FAF9F6`, 기준 4.5:1)
- 첫 화면 390×844: `#start-btn` 위 780.2px (아래 끝 828.2px, 844px 안) · 1280×800: `#start-btn` 위 792px, 침범 칩 6개 아래 끝 547px, `#hero-score` 아래 끝 683px, `#agree-open` 아래 끝 1028px (체감 단위 안내문이 붙어 조금 내려갔고 스크롤 아래)

## 스크린샷 (v16.6 7장 · v16.5·v16.4·v16.3·v16.2 기록 보관)

v16.5·v16.4·v16.3에서 이어 오는 것(그대로 유지): 첫 화면 닫힌 문의 [똑똑, 방 침범 바로 보기], 6개 카테고리 실측 r 미니 요약, 숫자 옆 GenRank.com 원본 직링크, 4방향 빠른 선택(↑ 절대 안 돼 ×3 · ← 곤란 ×2 · → OK ×1 · ↓ 상관없음 0×), 평면도 라벨 겹침 0건(`.fx-tag` 종이 태그 7개 · `.plan-pill` 종이 마스크 9개 레이어 분리, 테이프가 붙으면 침대 1 자막 숨김), 밤 10시 55분 소등 전 체크 `.ics`(14일 22:55 KST), 마지막 침범 선택 `localStorage` `banssik.v16.sim` 복원 안내 · 지난 합의서 안내.

| 파일 | 내용 |
|---|---|
| `docs/screenshots/v16-6-home-desktop.png` | 첫 화면 1280×800 — 똑똑 문 + 6개 카테고리 r 미니 요약 + 시뮬레이터 51 (**무채색 도면 위 붉은 침범만**, 요약 아래 `침대 1까지 2.2m(도면 추정) · 다시 잠들기 20분 가정`) |
| `docs/screenshots/v16-6-home-mobile.png` | 첫 화면 390×844 — 문 카드 + 6개 카테고리 미니 요약 + 제목·[내 답 고르기 시작 · 3분]까지 844px 안 |
| `docs/screenshots/v16-6-simulator-3chips.png` | 모바일 390×844 침범 칩 3개(스탠드·청소기·치킨) → 점수 55 · 「침대 1 충돌 ×3」 · **무채색 도면 + 침대 1에 닿은 붉은 파동·부채꼴·냄새·테이프만** · 요약 3줄 아래 도면 추정 체감 단위 |
| `docs/screenshots/v16-6-swipe-mobile.png` | 모바일 390×844 4방향 빠른 선택 ↑ 절대 안 돼 ×3 (새벽 2시 치킨) → 69 · 경고 켜짐 |
| `docs/screenshots/v16-6-verdict-receipt.png` | 실제 다운로드된 판결 영수증 PNG 1080×1350 — 절취선·문서 번호·실측 근거·붉은 원형 직인 「판결 확정」·다음 행동 |
| `docs/screenshots/v16-6-exported-contract.png` | 실제 다운로드된 합의서 PNG 1080×1718 — 문서 번호 `제 v16.6-20261220-42호`·원형 「반씩」 직인·서명란 |
| `docs/screenshots/v16-6-result-nextsteps.png` | 결과 1280×800 — 다음 행동 3단계 + **[단톡방 문구 복사]** 원버튼 + 복사 완료 피드백(268자) |

- `downloads/v16-6-*.png`에 같은 7장이 미러되어 있습니다 (`scripts/screenshots_v166.py`).
- **v16.5 기록용 보관 (7장)**: `docs/screenshots/v16-5-home-desktop.png` · `v16-5-home-mobile.png` · `v16-5-simulator-3chips.png` · `v16-5-swipe-mobile.png` · `v16-5-verdict-receipt.png` · `v16-5-exported-contract.png` · `v16-5-result-nextsteps.png`
- **v16.4 기록용 보관 (5장)**: `docs/screenshots/v16-4-home-desktop.png` · `docs/screenshots/v16-4-home-mobile.png` · `docs/screenshots/v16-4-simulator-3chips.png` · `docs/screenshots/v16-4-swipe-mobile.png` · `docs/screenshots/v16-4-verdict-receipt.png`
- **v16.3 기록용 보관 (14장)**: `docs/screenshots/v16-3-home-desktop.png` · `docs/screenshots/v16-3-home-mobile.png` · `docs/screenshots/v16-3-simulator-mobile.png` · `docs/screenshots/v16-3-verdict-receipt.png` · `docs/screenshots/v16-3-exported-contract.png` · `v16-3-court-desktop.png` · `v16-3-court-mobile.png` · `v16-3-court-guide.png` · `v16-3-result-agreement.png` · `v16-3-board-desktop.png` · `v16-3-findings.png` · `v16-3-trouble.png` · `v16-3-network-fallback.png` · `v16-3-category-matrix.png`
- **v16.2 기록용 보관 (13장)**: `docs/screenshots/v16-2-home-desktop.png` · `docs/screenshots/v16-2-home-mobile.png` · `docs/screenshots/v16-2-result-agreement.png` · `docs/screenshots/v16-2-exported-contract.png` · `docs/screenshots/v16-2-findings.png` · `v16-2-week-tracker.png` · `v16-2-data-links.png` · `v16-2-trouble.png` · `v16-2-error-fallback.png` · `v16-2-network-fallback.png` · `v16-2-board-desktop.png` · `v16-2-situation-sleep.png` · `v16-2-category-matrix.png`

## 검증 결과

| 검사 | 결과 |
|---|---|
| `python3 scripts/verify_site.py` | **264 / 264 통과** — 67 HTML 메타 고유성(67/67 title·description, canonical·og:image 67/67), OG 65장, 내부 링크 전수, noindex 0, 이모지 0, 금지 문구 0, 그라데이션 0, 그림자 0, 둥근 모서리 0, `grk_` 0, Bearer 0, sitemap 66 URL, robots, 스냅샷(6 카테고리 × 8 브랜드 × 3 질문 × 6 화면 매트릭스, 2026-12-20, next 2026-12-27), **첫 HTML GenRank 직링크 135개(고유 73개)**, 실측 발견 5건, 측정 주 표, 위험 가중치 w = 0.5 + r/100, 인라인 `<style>` 전 페이지, **v16.6 도면 색 절제(`is-hit`·`.b1`·`#b91c1c` 6.47:1)·체감 단위 6종(meter 재계산 일치)·단톡방 복사 버튼·공유 버튼·README 1:1 매핑표·v16.6 문서 번호·`docs/phone-v166.json`·390×844 좌표**, v16.5 `#knock-cats`·원본 링크 6·발견 카드 숫자 29곳·`#court-next-steps`·app.js/CSS/bs-state, v16.4 `#knock`·4방향·라벨 겹침 0, refresh-data.yml, docs/phone.md, README 최단 상단 증거 표 전부, v16.6 스크린샷 7장·v16.5 보관 7장·v16.4 보관 5장, 설명문 초안(2,000자 이하·필수 근거 포함), 회귀 검사 |
| `python3 scripts/test_playwright.py` | **332 / 332 통과** — 데스크톱 1280×800 · 모바일 390×844 (v16.6 검사 20건 추가) |
| `python3 scripts/measure_phone.py` | 폭 6개 × 화면 8장 = 48회: 가로 넘침 0 / 48, 최소 단추 44px, 최소 대비 5.71:1, `#start-btn` 780.2px (844px 안) |
| 메타 고유성 | `<title>` 67 / 67 고유 · `<meta name="description">` 67 / 67 고유 · `canonical` 67 / 67 · `og:image` 67 / 67 (파일 65장) |
| API 키 노출 | dist·src·data·scripts·README 전체에서 토큰 형태 `grk_` **0건**, `data/snapshot.json`에 `Bearer` 0건 |
| 금지 문구 | AI 서비스 간 비교·지표 격자 표현 **0건** (verifier의 19개 패턴 검사) |
| 이모지 | HTML·JS·CSS·JSON·XML·SVG·txt **0건** (본문 링크의 `↗` U+2197은 글리프 화살표) |

Playwright 테스트가 실제로 확인한 것 (요약):

1. **v16.6 도면 색 절제**: 기본 상태에서 stand·vacuum `[data-fx]`가 `is-hit` + `.fx-light`/`.fx-wave` stroke `rgb(185,28,28)`·`.zone-bg.b1`·`.plan-obj.b1`·`.fx-tape rect`·침대 1 자막도 같은 빨강, 반면 `.zone.is-hot`의 noise·chores는 `rgb(110,107,100)` 회색, `.plan-obj.b2`(침대 2)는 먹색 유지. 6칩 전부 켰을 때 침대 1에 못 미치는 친구·라면은 `is-on`만(`is-hit` 없음) + `rgb(110,107,100)`, 영상·치킨은 `is-hit` + 빨강.
2. **v16.6 칩 대비**: 활성 칩 배경 `rgb(185,28,28)`·글자 `rgb(255,255,255)` 대비 ≥ 5.5:1, 비활성 칩 배경 `rgb(250,249,246)`·테두리 `rgb(110,107,100)` `2px`·글자 먹색.
3. **v16.6 도면 추정 체감 단위**: 기본 `#hero-summary .sense-unit` 2개(`2.2m(도면 추정) · 다시 잠들기 20분 가정`, `0.9m(도면 추정) · 아침 수면 40분 줄어듦 가정`), 치킨 추가 시 3개(`2.8m · 냄새로 15분`), `#hero-sense-note`에 "도면 눈금"·"추정치와 가정 예시"·"GenRank 실측은 가중치 w뿐", 390px에서도 렌더.
4. **v16.6 단톡방 문구 복사·공유**: 결과 `#copy-chat-result`(≥44px) 클릭 → `#copy-chat-msg.ok` 피드백 + 클립보드 원문에 `[반씩 살기 · 방 규칙 합의서]`·`싸움 위험 지수 42 / 100`·`부딪히는 3곳: 수면, 빨래·쓰레기, 소음`·`합의 1순위: 수면 → 템퍼`·`#me=v1.`; 판결소 `#copy-court-btn` → `[반씩 살기 · 10초 갈등 판결소]`·`판결:`·`양보:`·`다음 행동:`·`추천 합의 조항:`·`근거:`·측정 주; `navigator.share` 스텁에서 [공유 시트로 보내기] 노출·전달·피드백; 클립보드 거부 + `execCommand` false에서 경고 문구와 수동 복사칸(`#chat-fallback`·`#court-chat-fallback`).
5. **v16.6 문서 번호**: `assets/app.js`에 `제 v16.6-`이 들어가고 `v16.5-`가 없음, 모바일 결과·판결소 복사 버튼 ≥44px, 홈 `#trouble` 11행·`guide/trouble.html` 12행(클립보드 복사 차단).
6. **v16.5 문 아래 미니 요약·원본 링크**: `#knock-cats` 6개 카테고리 링크(href 전부 `genrank.com/ko-kr/c/…`)·`#data`·`#start`·숫자 23.9/16.8, 문 버튼 아래·제목 위 위치(≤40px 간격), `#hero-summary` 3줄 `a.num-src.sim-src`(첫 줄 `침범 강도 85 × w 0.739 = 62.8` + `수면 용품 원본`), `#hero-risk-note` 3개 원본 링크, `#findings` 카드 안 29개 인라인 링크.
7. **v16.5 다음 행동 3단계**: 결과 `#next-steps` li 3개(합의서 PNG 저장·당번·재점검 .ics 저장·이번 달 체크판에 저장·`#court` 링크)가 `.actions` 버튼 아래 0~60px 안, 판결소 `#court-next-steps` li 3개(판결 영수증 PNG 저장·이번 달 판결 장부 확인·추천 합의 조항을 방 규칙에 적기·`#start` 링크)가 판결소 버튼 아래.
8. **v16.4 똑똑 방 문**: 닫힌 문 SVG·한 줄 발견·원버튼·`transition 0.55s`·클릭 시 열림·`#hero-demo` 스크롤/포커스·reduced-motion 0s.
9. **10초 방 침범 시뮬레이터**: 칩 6종, 기본 stand+vacuum → 51, 치킨 추가 → 55, 끄기 → 42, 칩 단독 점수(48/47/47/47/46/45), 4방향 빠른 선택(OK 47 · 곤란 62 · 절대 안 돼 69 · 상관없음 42) — 같은 `computeSim` 엔진·`mult` ×3/×2/×1/0, 평면도 라벨 겹침 0건(getBBox), 밤 10시 55분 소등 전 체크 `.ics` 14일 22:55 KST, `banssik.v16.sim` 재방문 복원.
10. **10초 갈등 판결소**: 사건 6종·주장 2·상황 3, food/sleep/money/space/temp/clean 판결·실측 근거, 판결 영수증 PNG 1080×1350(톱니 alpha 0·붉은 직인 픽셀·다운로드 > 80KB), 판결 장부 `localStorage` 1→2→3건·양보 균형·손상/차단 안내.
11. **정적 페이지·2인 플로우·내보내기·오류·모바일**: 67 페이지 링크, 합의서 PNG·당번 `.ics` 16 VEVENT·재점검 `.ics`·소등 전 체크 `.ics`, 체크판 저장/복원, 잘못된 링크·손상 localStorage·후보 0개, 1.6초 지연 → 느린 응답 안내, abort → 실패 배너 → 다시 불러오기, `/ai-blind-draft/` 하위 경로, 모바일 390×844 넘침 0·터치 ≥44px·첫 화면 [내 답 고르기 시작] 보임.

## 폴더 구조

```
projects/ban-ssik-v16/            (git worktree, 브랜치 v16-6-top5 — main 67fd7ac 보존)
  data/snapshot.json              GenRank.com API v2 실측 6 카테고리 + 4주 화면 매트릭스 + 위험 가중치 (62 KB)
  data/raw/                       API 원본 캐시 (git-ignore)
  src/content.json                8 질문·옵션·규칙 3개·샘플 프리셋 3종·생활 침범 칩 6종(meter·sense 포함)·4방향 선택·판결소 정의
  src/app.js                      클라이언트 앱 2,413줄 (해시 라우터, computeSim, simSummaryHtml, courtVerdict·paintReceipt, areaSourceLink, paintContract, ICS, 체크판, 판결 장부, 다음 행동 3단계, v16.6 resultChatText·courtChatText·copyChatText·shareChatText·syncShareButtons)
  src/styles.css                  인쇄 차림표·종이 합의서 스타일 + v16.3~v16.6 칩·fx(is-hit)·판결소·미니 요약·다음 행동·체감 단위·문구 복사 (모든 페이지 첫 HTML <style>에 인라인)
  scripts/build_data.py           GenRank API v2 → data/snapshot.json (8개 경로 · 28회 · 2.2초 간격 · 45초 타임아웃 · 429/503 Retry-After 최대 4회)
  scripts/build_site.py           dist/ 정적 사이트 빌더 (67 HTML — guide/court.html 포함, 실측 발견 5건+인라인 원본 링크, 위험 가중치, 침범 시뮬레이터 기본값·is-hit·체감 단위, 판결소 사건 6종 evidence, 6개 카테고리 미니 요약, 다음 행동 3단계+판결 요약 복사, OG 65장)
  scripts/og_images.py            OG 이미지 1200×630 생성 (og-court.png 포함 65장)
  scripts/verify_site.py          정적 검증 264항목
  scripts/test_playwright.py      E2E 332항목
  scripts/measure_phone.py        폭 6개 × 화면 8장(판결소 포함) 측정 → docs/phone.md · docs/phone-v166.json
  scripts/screenshots_v166.py     v16.6 실제 화면·PNG 캡처 7장 → docs/screenshots/v16-6-*.png (+ downloads/ 미러)
  scripts/screenshots_v165.py     v16.5 캡처 스크립트 (보관)
  scripts/refresh-data.workflow.yml  .github/workflows/refresh-data.yml 사본 (GitHub 웹 업로드용)
  .github/workflows/deploy-pages.yml  main push 시 GitHub Pages 배포
  docs/phone.md                   폭별 측정표 (320·360·390·412·768·1280 × 8 화면) · 390×844 좌표표
  docs/phone-v166.json            v16.6 390×844 실측 좌표 (11개 요소) · docs/phone-v165.json·v164.json은 기록
  docs/screenshots/v16-6-*.png    v16.6 스크린샷 7장 (v16-5·v16-4·v16-3·v16-2 캡처도 보관)
  dist/                           빌드 결과물 (GitHub Pages 배포 대상, v16.6는 아직 배포 전)
  site.config.json                사이트 메타 (base_url 등)
```

### 작업 경로·브랜치

- git worktree: `projects/ban-ssik-v16/` — 새 로컬 브랜치 **`v16-6-top5`** (`v16-5-evidence` 커밋 `19e067f`에서 분기). `main`(`67fd7ac`)·`v16-5-evidence`·`v16-4-top1`·`v16-3-innovate` 등 다른 브랜치는 건드리지 않았습니다.
- v16.6은 아직 `main` 머지·`git push`·GitHub Pages 배포·GenRank 0249 재제출 전입니다(로컬 브랜치 완성 상태).
- `.github/workflows/`는 변경하지 않았고, `verify_site.py`는 `scripts/refresh-data.workflow.yml` 사본으로 워크플로 검사를 통과합니다.
- `git push`, 머지, 배포, GenRank 재제출, GenRank API 추가 호출은 하지 않았습니다(기존 `data/snapshot.json` 2026-12-20 스냅샷 재사용).

## 아직 하지 않은 것

- `v16-6-top5` → `main` 머지 · `git push` · GitHub Pages 배포 · GenRank 개발 트랙 0249 **재제출** (사용자 OK 후)
- v16.6 새 시연 영상 (YouTube 업로드 후 링크)
- `.github/workflows/refresh-data.yml` 웹 UI 업로드 · `weekly-snapshot.yml` 삭제
- `GENRANK_API_KEY` GitHub Actions Secret 등록 (주간 자동 갱신을 쓰려면 저장소 설정에서 수동)
