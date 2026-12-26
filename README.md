# 반씩 살기 v16.2 — 룸메와 싸울 곳을 GenRank 실측으로 미리 채점하는 3분 방 규칙 합의서

GenRank.com 개발·영상 공모전 2027 · 개발 트랙 참가 번호 **0249** · 제작 안효준
라이브: https://ahnhyojune1234.github.io/ai-blind-draft/ · GitHub: https://github.com/ahnhyojune1234/ai-blind-draft

기숙사·자취 첫 입주 전날 밤, 룸메 둘이 생활 패턴 8가지를 고르면 **두 사람의 답 차이에 GenRank.com API v2 실측 위험 가중치를 곱한 「싸움 위험 지수(0~100)」** 와 부딪히는 3곳이 나오고, 타협 규칙·서명란 있는 방 규칙 합의서 PNG·청소·쓰레기 당번 .ics·1개월 재점검 .ics·이번 달 체크판까지 3분 만에 만들어지는 웹앱입니다.
**v16.2의 핵심 변화**: v16.1은 충돌 점수를 두 사람의 답만으로 계산했지만, v16.2는 **GenRank가 실제로 측정한 6개 화면의 4주 언급 표(`/categories/{key}/matrix`)와 5주 순위 추이(`/categories/{key}/history`)** 에서 영역마다 실측 위험 가중치를 계산해 핵심 결과에 직접 곱합니다. 첫 HTML에는 48개 브랜드를 전수 계산한 실측 발견 5건, 카테고리·브랜드·질문의 GenRank.com 직링크 93개(고유 73개), 주간 측정 주 표가 JS 없이 들어 있습니다.

| 첫 화면 (데스크톱 1280×800) | 첫 화면 (모바일 390×844) |
|---|---|
| ![v16.2 첫 화면 데스크톱](docs/screenshots/v16-2-home-desktop.png) | ![v16.2 첫 화면 모바일](docs/screenshots/v16-2-home-mobile.png) |

![v16.2 싸움 위험 지수 결과 — 실측 위험 가중치·합의 1순위 후보·규칙 선택](docs/screenshots/v16-2-result-agreement.png)

![내보낸 방 규칙 합의서 PNG (서명란 + 붉은 반씩 도장)](docs/screenshots/v16-2-exported-contract.png)

![잘못된 공유 링크 안내 화면](docs/screenshots/v16-2-error-fallback.png)

추가 캡처(같은 폴더, `downloads/v16-2-*.png`에 미러): `v16-2-findings.png`(실측 발견 5건) · `v16-2-week-tracker.png`(주간 측정 주 표) · `v16-2-data-links.png`(카테고리 6·브랜드 48 직링크) · `v16-2-trouble.png`(안 될 때 표) · `v16-2-network-fallback.png`(스냅샷 실패 배너) · `v16-2-board-desktop.png`(이번 달 체크판) · `v16-2-situation-sleep.png` · `v16-2-category-matrix.png`(6개 화면 언급 표).

---

## 돌려 보기 (실행 · 빌드 · 검증)

```bash
# 0) 의존성 (검증·OG 이미지까지 할 때만: Pillow, Playwright, 한글 폰트)
python3 -m pip install -r requirements.txt

# 1) 정적 사이트 빌드 — data/snapshot.json + src/* → dist/ (66 HTML + 64 OG + sitemap 65 URL)
python3 scripts/build_site.py

# 2) 정적 검증 (첫 HTML GenRank 직링크·실측 발견·위험 가중치·워크플로·README·docs/phone.md)
python3 scripts/verify_site.py            # 159/159

# 3) 브라우저 E2E (Chromium, 데스크톱 1280×800 + 모바일 390×844)
python3 scripts/test_playwright.py        # 196/196

# 4) 폭별 측정표(320·360·390·412·768·1280) + 스크린샷 13장
python3 scripts/measure_phone.py          # docs/phone.md
python3 scripts/screenshots_v16.py        # docs/screenshots/v16-2-*.png (+ downloads/ 미러)

# 5) 새 측정 주 데이터 다시 읽기 (GENRANK_API_KEY 환경변수 필요; 28회 호출)
GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py --refresh

# 6) 로컬 미리보기
python3 -m http.server 8000 --directory dist   # http://localhost:8000/
```

- 데이터가 이미 `data/snapshot.json`에 있으면 1~4는 API 키 없이 그대로 돌아갑니다.
- `data/raw/`는 API 원본 캐시이고 git에 올리지 않습니다(`.gitignore`). 스냅샷은 `data/snapshot.json`(62 KB)에 저장합니다.
- 주간 자동 갱신: **`.github/workflows/refresh-data.yml`** — 매주 월요일 03:00 KST(UTC 일요일 18:00, `cron: "0 18 * * 0"`)에 `python3 scripts/build_data.py --refresh` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` → `data/snapshot.json`·`dist/` 커밋 → `git push`. push(main)가 `deploy-pages.yml`을 깨워 GitHub Pages로 배포합니다. 키는 `secrets.GENRANK_API_KEY`로만 참조합니다.
- GitHub 연결 앱에 workflows 쓰기 권한이 없어 `.github/workflows/` 변경은 웹 UI로 올려야 합니다. 같은 내용을 `scripts/refresh-data.workflow.yml`에도 복사해 두었습니다.

## 심사 항목마다 볼 곳

| 항목 | 화면 | 코드·근거 |
|---|---|---|
| 독창성 | 첫 화면 2단 인터랙티브 방 평면도(샘플 룸메 3종 → 붉은 3구역·점수·3줄 요약), 결과의 붉은 「반씩」 인장 합의서, 싸움 위험 지수 | `index.html` 히어로 · `src/app.js` `applyHeroPreset()`·`paintContract()` |
| 데이터의 새 쓰임 | 실측 발견 5건, 실측 위험 가중치 r·w, 화면 커버리지·합의 1순위, URL 해시 2인 합치기, .ics 2종, 캔버스 PNG, 반반 예산, localStorage 주간 트래커 | `scripts/build_site.py` `compute_risk()`·`compute_findings()`, `src/app.js` `computePair()`·`weekTrackerHtml()` |
| 사용자와 문제 | 첫 화면 한 줄·3분 흐름, 주간 측정 주 트래커(“이번 주 2026-12-20 → 다음 주 2026-12-27”), 이번 달 체크판, 1개월 뒤 재점검 .ics | `index.html#week`, `src/app.js` `weekTrackerHtml()`·`renderBoard()`·`buildReviewIcs()` |
| 핵심 기능 | 싸움 위험 지수 0~100, 위험 1~3순위, 답 차이×w=위험 점수, 합의 1순위 후보, 타협 규칙 선택, 합의서 PNG, 당번 .ics, 체크판 | `src/app.js` `renderResult()`·`areaCardHtml()`·`candidatesHtml()` |
| 디자인과 만듦새 | 종이·먹·도장 3색, Hahmlet 900 대비, 0 그림자·0 그라데이션·0 둥근 모서리, **꾸밈 규칙 전부가 페이지 첫 HTML `<style>` 안에**, 6개 폭 실측표 | `src/styles.css`(인라인), `docs/phone.md` |
| 검색 노출 | 정적 HTML 66개, OG 이미지 64장, sitemap 65 URL, robots Allow, noindex 0, 본문이 첫 HTML에 그대로 | `scripts/build_site.py`, `dist/sitemap.xml` |
| GenRank.com 연결 | 첫 HTML에 GenRank.com 직링크 **93개(고유 73개)** — 카테고리 6 · 브랜드 48 · 질문 18 + 발견·출처 링크, 모든 데이터 옆 `2026-12-20` 측정 주, 주간 갱신 워크플로 | `dist/index.html`, `.github/workflows/refresh-data.yml` |
| 안정성 | 빈 결과·1.2초 느린 응답·8초 타임아웃·API 실패·잘못된 링크·localStorage 손상/차단 안내 표 + 아래 코드 스니펫 | `src/app.js` `loadSnapshot()`·`dataStatusHtml()`·`renderResult()`, `guide/trouble.html` |

## 데이터에서 찾은 것 (첫 HTML `#findings`에 그대로 있음)

2026-12-20 측정 주를 포함한 4주 답(6개 화면: GPT-6 Luna · Naver AI Briefing · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Tab)에서 6개 카테고리 48개 브랜드를 전수 계산했습니다. 숫자는 모두 `scripts/build_site.py`의 `compute_findings()`가 `data/snapshot.json`에서 계산합니다.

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
- 카테고리 페이지에는 **6개 화면별 언급 횟수 / 측정 횟수** 표(`/categories/{key}/matrix`)가 있고, 브랜드 페이지에도 4주 화면 언급이 있습니다.

## `GenRank 실측` vs `사용자 입력` 구분

| 구분 | 값 | 출처 / 성격 |
|---|---|---|
| **GenRank 실측** | 6개 카테고리 주간 순위 상위 8개(순위·지수·지난주 순위·5주 추이), 질문 문구 3개, **4주 화면별 언급 표(6개 화면 × 상위 8개 브랜드)**, 측정 주 `2026-12-20`(제2026-52주), 측정 방법 `v7.2`, 다음 주 `2026-12-27`·v7.3 | GenRank.com API v2 응답을 빌드 타임에 받아 `data/snapshot.json`에 그대로 저장. 출처 표기: `출처: GenRank.com`, 측정 주와 `GenRank.com 원본 ↗` 링크를 화면마다 표시. **실측 위험 가중치 r·w와 실측 발견 5건도 이 응답에서 계산** |
| **사용자 입력** | 8개 질문에 대한 두 사람의 답(1~4), 타협 규칙 선택(0~2), 서명 이름, 반반 분담 예산 금액(기본 참고값), 체크판 체크 상태 | 사용자가 직접 고르거나 넣는 값. 금액은 “금액은 사용자가 직접 넣는 참고용 값이에요. GenRank 순위에는 가격 정보가 없어요.”로 명시. GenRank 응답에는 가격이 없으므로 금액을 실측처럼 쓰지 않음 |
| **계산 값** | 실측 위험 가중치 r·w, 싸움 위험 지수(0~100), 부딪히는 3곳, 화면 커버리지, 합의 1순위 | r·w는 `build_site.py`의 `compute_risk()`(빌드 타임)와 `src/app.js`의 `computePair()`(브라우저)가 같은 공식으로 계산. 지수는 두 사람의 답과 w의 가중 평균 |

### GenRank 실측 6개 카테고리 (측정 주 2026-12-20, 상위 8위)

| 생활 갈등 영역 | GenRank 카테고리 (key) | 이번 주 1위 | 상위 8개 / 전체 | 질문 수 | 4주 창 · 화면당 측정 |
|---|---|---|---|---:|---|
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
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | 4주 창 화면별 언급 횟수(6개 화면 × 상위 8개 브랜드, counts only) | **실측 위험 가중치 r·w**, 화면 커버리지, 합의 1순위, 실측 발견 1·2 |

`{key}` = `products-health-sleep`, `products-home-cleaning`, `services-food`, `places-study-cafes`, `software-entertainment-videostreaming`, `products-home-air`.

재실행(주간 갱신 포함): `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py --refresh` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` (또는 `.github/workflows/refresh-data.yml`).

---

## 안 될 때 화면에 나오는 말

| 일 | 화면에 나오는 말 | 어디서 |
|---|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] | `src/app.js` `renderResult()` |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | `src/app.js` `candidatesHtml()` |
| 느린 응답 (1.2초) | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. | `src/app.js` `loadSnapshot()` → `dataStatusHtml()` |
| 8초 타임아웃 · 인터넷 끊김 · HTTP 오류 | **GenRank 실측 후보를 불러오지 못했어요.** 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. 규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요. [다시 불러오기] | `src/app.js` `loadSnapshot()`·`dataStatusHtml()` |
| 잘못된·빈 공유 링크 (`#me=`, `#b=`) | 공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] | `src/app.js` `route()`·`decToken()` |
| 알 수 없는 샘플 룸메 (`#demo=nope`) | 샘플 룸메를 찾을 수 없어요. 'nope' 이름의 샘플 룸메가 없어요. … | `src/app.js` `route()` |
| localStorage 체크판 손상 | 저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요. | `src/app.js` `readBoard()`·`openBoard()` |
| localStorage 차단 | 이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요. | `src/app.js` `readBoard()`·`saveBoard()` |
| 화면 그리기 예외 | 화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요. | `src/app.js` `render()` try/catch |

같은 표를 화면에서도 볼 수 있어요: 첫 화면 `#trouble`, 그리고 **`guide/trouble.html`**(코드 위치·설명 포함). Playwright 테스트가 이 상태들을 실제로 만들어 확인합니다.

## 오류 처리 코드 스니펫 (파일·라인 번호)

> 라인 번호는 이 커밋의 `src/app.js`(1,366줄) 기준입니다.

### 1) 빈 결과 — `src/app.js:662-670` (`renderResult`)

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

빈 결과(실측 후보 0개) — `src/app.js:559-562` (`candidatesHtml`)

```js
  if (!cat.brands || !cat.brands.length) {
    return '<p class="small cand-note">이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.</p>';
  }
```

### 2) 느린 응답(1.2초) · 8초 타임아웃 · API 실패 — `src/app.js:225-262` (`loadSnapshot`)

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
  var done = function (ok, data, reason) {
    clearTimeout(slowTimer); clearTimeout(to);
    if (req !== snapRequest) return;
    if (ok) { app.snapshot = data; app.snapStatus = 'ok'; app.snapReason = null; }
    else { app.snapStatus = 'failed'; app.snapReason = reason || 'network'; }
    refreshStatus();
  };
  try {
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
  } catch (e) { done(false, null, 'network'); }
}
```

상태별 안내 배너 — `src/app.js:515-529` (`dataStatusHtml`)

```js
if (app.snapStatus === 'loading') {
  return '<div class="data-status" id="data-status" role="status">GenRank 실측 위험 가중치와 후보를 불러오는 중이에요… …</div>';
}
if (app.snapStatus === 'slow') {
  return '<div class="data-status" id="data-status" role="status">GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.</div>';
}
var why = app.snapReason === 'timeout' ? '응답이 오지 않아요(8초 초과).' : '인터넷 연결을 확인해 주세요.';
return '<div class="data-status is-failed" id="data-status" role="alert">' +
  '<strong>GenRank 실측 후보를 불러오지 못했어요.</strong> ' + why +
  ' 아래 결과는 빌드에 들어 있는 ' + esc(META.week || '') + ' 측정 주 위험 가중치로 계산했어요. ' +
  '규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요.' +
  '<div><button type="button" class="btn" data-action="retry-data" id="retry-data">다시 불러오기</button></div></div>';
```

- 실패해도 규칙 선택·합의서 PNG·.ics·체크판은 그대로 동작하고, 후보 영역에는 “지금은 GenRank 실측 후보 없이 규칙만 보여 드려요.”가 표시됩니다 (`src/app.js:554-558`). `[다시 불러오기]` → `loadSnapshot()` 재시도.

### 3) 잘못된 공유 링크 — `src/app.js:136-172` (`route`) · `src/app.js:77-90` (`decToken`)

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
- 오류 화면 버튼(`src/app.js:712-725` `renderError`): `[내 답 고르기 시작]`(`#start`) · `[샘플 룸메로 체험하기]`(`#demo=owl`) · `[첫 화면으로]`(`#home`).

### 4) localStorage 손상 · 사용 불가 — `src/app.js:733-758` (`readBoard`·`openBoard`) · `src/app.js:1228-1252` (`saveBoard`)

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

### 5) 렌더링 예외 안전망 — `src/app.js:414-455`

`render()` 전체가 `try/catch`로 감싸져 있어, 예기치 못한 예외가 나도 “화면을 그리는 중 문제가 생겼어요” 카드와 `[첫 화면으로]` 버튼을 보여 줍니다.

## 화면 규칙 (디자인 토큰과 측정값)

`src/styles.css`는 **모든 페이지의 첫 HTML `<style>` 안에 그대로 인라인**되어 있습니다(외부 CSS 링크 없음 — 심사위원이 첫 HTML만 읽어도 꾸밈 규칙을 볼 수 있게). 핵심 토큰:

```css
:root {
  --paper: #FAF9F6;   /* 종이 */        --ink: #181816;     /* 먹색 글자·선·주 버튼 */
  --paper-2: #F1EFE8; /* 연한 음영 */   --muted: #5F5C55;   /* 보조 글씨 (대비 6.33:1) */
  --hair: #DDDAD2;    /* 헤어라인 */    --hair-strong: #B9B5A9;
  --stamp: #B03A2E;   /* 붉은 도장 — 부딪히는 구역·충돌 딱지·반씩 도장 (흰 글자 대비 6.02:1) */
  --teal: #1F5C58;    /* 청록 — 합의 완료·합의 1순위·GenRank 연결에만 소량 */
  --display: "Hahmlet", "Noto Serif KR", "Noto Serif CJK KR", "Nanum Myeongjo", "AppleMyungjo", Georgia, serif;
  --sans: "Pretendard", "Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
  --maxw: 1080px;
}
```

| 정한 것 | 값 |
|---|---|
| 첫 화면 순서 | 1280×800에서 왼쪽 큰 제목 `clamp(60px, 7.2vw, 100px)` 900 + `[내 답 고르기 시작 · 3분]`·`[이번 달 체크판]`, 오른쪽 방 평면도 SVG + 샘플 룸메 3종 + 싸움 위험 지수 + `[이 룸메와 합의서 열기]`(아래 끝 776px, 800px 안에 들어옴) |
| 색 | 종이 `#FAF9F6` · 먹 `#181816` · 헤어라인 `#DDDAD2` · 붉은 도장 `#B03A2E` · 청록 `#1F5C58` — 5개뿐. 배경 흰 카드·그림자·그라데이션 없음 |
| 글꼴 | 제목·점수·평면도 라벨 `Hahmlet` 600~900(한국어 세리프 폴백), 본문 산세리프 17px(모바일 16px), 키커 12.5px 자간 0.14em |
| 크기 | 히어로 제목 100px(최대) · 충돌 제목 34px · 결과 점수 92px(모바일 72px) · 영역 제목 25px · 발견 제목 24px · 본문 17px · 작은 글씨 13.5px |
| 여백 | `.wrap` 최대 1080px 좌우 28px(모바일 18px), 섹션 사이 38px, 섹션은 `2px solid #181816` 굵은 수평선으로 나눔 |
| 누르는 곳 | 주요 단추 `.btn` 48px, 설문 선택지 `.opt` 56px, 샘플 룸메 `.preset` 48px, 입력칸·접기 단추 44px 이상 (실측 최솟값 44px) |
| 폭 | 320부터 1열, 720px 이하에서 여백·제목 축소, 900px부터 히어로·카테고리 목록 2열 |
| 쓰지 않는 것 | 그림자, 둥근 모서리(border-radius 전부 0), 그라데이션, 이모지, 숫자 타일 격자, 카드 박스 |

**폭별 측정 (`docs/phone.md`, `python3 scripts/measure_phone.py`)**: 폭 320 · 360 · 390 · 412 · 768 · 1280에서 화면 6장, 총 36회를 Playwright로 쟀습니다.
- 가로로 넘친 화면 **0 / 36**
- 가장 낮은 단추·입력칸·접기 단추 **44px**, 주요 단추 `.btn` 48px
- 가장 낮은 글자 대비 **5.71:1** (붉은 「반씩」 도장 `#B03A2E` on 종이 `#FAF9F6`, 기준 4.5:1)
- 첫 화면 390×844: `#start-btn` 위 479px (844px 안에 들어옴) · 1280×800: `#agree-open` 아래 끝 776px

## 스크린샷 13장 (v16.2)

| 파일 | 내용 |
|---|---|
| `docs/screenshots/v16-2-home-desktop.png` | 첫 화면 1280×800 — 기본 「야행성 룸메」 싸움 위험 지수 42, 붉은 3구역(수면·빨래·쓰레기·소음) |
| `docs/screenshots/v16-2-home-mobile.png` | 첫 화면 390×844 |
| `docs/screenshots/v16-2-result-agreement.png` | 결과 1280×1400 — 싸움 위험 지수 42 · 답 차이 71×w 0.739=52.5 · 실측 위험 가중치 · GenRank 후보(화면 커버리지·합의 1순위) · 규칙 선택 |
| `docs/screenshots/v16-2-exported-contract.png` | `[합의서 PNG 저장]`으로 실제 다운로드된 1080px 합의서 PNG(서명란·붉은 반씩 도장) |
| `docs/screenshots/v16-2-error-fallback.png` | `#me=v1.broken` 잘못된 공유 링크 안내 |
| `docs/screenshots/v16-2-findings.png` | 실측 발견 5건 (`#findings`) |
| `docs/screenshots/v16-2-week-tracker.png` | 주간 측정 주 표 (`#week`) |
| `docs/screenshots/v16-2-data-links.png` | 카테고리 6곳·브랜드 48개 GenRank 직링크 (`#data`) |
| `docs/screenshots/v16-2-trouble.png` | 안 될 때 화면에 나오는 말 (`#trouble`) |
| `docs/screenshots/v16-2-network-fallback.png` | 스냅샷 요청 실패 배너(라우트 abort) |
| `docs/screenshots/v16-2-board-desktop.png` | 이번 달 당번·규칙 체크판 (측정 주 표시) |
| `docs/screenshots/v16-2-situation-sleep.png` | 상황 페이지(정적 SEO) |
| `docs/screenshots/v16-2-category-matrix.png` | 카테고리 페이지의 6개 화면 언급 표 |

`downloads/v16-2-*.png`에도 같은 13장이 미러되어 있습니다.

## 검증 결과

| 검사 | 결과 |
|---|---|
| `python3 scripts/verify_site.py` | **159 / 159 통과** — 66 HTML 메타 고유성, canonical/og, 내부 링크 전수, noindex 0, 이모지 0, 금지 문구 0, 그라데이션 0, 그림자 0, 둥근 모서리 0, `grk_` 0, Bearer 0, sitemap 65 URL, robots, 스냅샷(6 카테고리 × 8 브랜드 × 3 질문 × 6 화면 매트릭스, 2026-12-20, next 2026-12-27), **첫 HTML GenRank 직링크 93개(고유 73)**, 실측 발견 5건, 측정 주 표, 위험 가중치 w=0.5+r/100, 인라인 `<style>` 전 페이지, refresh-data.yml, docs/phone.md, README |
| `python3 scripts/test_playwright.py` | **196 / 196 통과** — 데스크톱 1280×800 · 모바일 390×844 |
| `python3 scripts/measure_phone.py` | 폭 6개 × 화면 6장 = 36회: 가로 넘침 0/36, 최소 단추 44px, 최소 대비 5.71:1 |
| API 키 노출 | dist·src·data·scripts·README 전체에서 토큰 형태 `grk_` **0건**, `data/snapshot.json`에 `Bearer` 0건 |
| 금지 문구 | AI 서비스 간 비교·지표 격자 표현 **0건** (verifier의 19개 패턴 검사) |
| 이모지 | HTML·JS·CSS·JSON·XML·SVG·txt **0건** (본문 링크의 `↗` U+2197은 글리프 화살표) |

Playwright 테스트가 실제로 확인한 것 (요약):

1. **첫 화면 인터랙티브 히어로**: 데스크톱 2단, 평면도 SVG 8구역, 기본 「야행성 룸메」 **42/100** · 수면·빨래·쓰레기·소음 3곳 강조, `#agree-open`이 800px 안, 깔끔주의 → **29** (청소·빨래·쓰레기·수면), 배달파 → **40** (예산·야식·손님), 위험 가중치 안내 문구, 요약·`#demo=` 링크·`aria-pressed` 즉시 변경, `[이 룸메와 합의서 열기]` → 해당 결과. 모바일 1단.
2. **2인 플로우**: 내 답 8개 → `#share` → 링크 복사 → 새 컨텍스트(룸메)가 `#me=` 링크 열기 → 룸메 답 8개 → `#me=..&b=..` 결과 — 싸움 위험 지수 42, 위험 1~3순위(수면 52.5 · 빨래·쓰레기 44.8 · 소음 36.6), 답 차이×w 계산 줄, 실측 위험 가중치 줄(w 0.739 = 0.5+23.9/100, 화면 분열 35.4·4주 변동 23.8·단독 언급 12.5), 후보 9개에 `화면 N/6곳 언급`·`합의 1순위`, `GenRank.com 원본 ↗`, 측정 주 2026-12-20, 주간 트래커(다음 주 2026-12-27), 예산 반반 계산.
3. **내보내기**: 합의서 PNG(1080×≥1400, `싸움 위험 지수 42 / 100`), 당번 .ics(16 VEVENT, CRLF, Asia/Seoul, 20:00), 재점검 .ics(1 VEVENT, `#me=` 링크).
4. **체크판**: 저장(측정 주·지수 함께 저장) → 열기 → 규칙·주차 체크 → 새로고침 유지 → `[합의서 다시 보기]` 복원 → 2단계 삭제.
5. **실측 위험 가중치·트래커**: 저장된 체크판의 측정 주와 지금 측정 주가 다르면 `지난번 저장(..) 42 → 지금(..) 45 (+3)` 같은 차이 문구.
6. **오류**: 잘못된 `#me=`·빈 토큰·잘못된 `b=`·알 수 없는 `#demo=`·빈 체크판·손상된 localStorage·localStorage 차단·실측 후보 0개(스냅샷을 빈 브랜드 목록으로 바꿔 응답)에서 한국어 안내, 답이 모두 같은 0점 결과는 정상 결과.
7. **느린 응답/네트워크 실패**: 1.6초 지연 서버에서 “불러오는 중…” → 1.2초 뒤 “시간이 걸리고 있어요” → 후보 표시. `data/snapshot.json` 요청을 abort 하면 실패 배너 + 규칙 선택·PNG 저장 계속 동작 → `[다시 불러오기]` 후 후보·배너 제거.
8. **하위 경로**: `/ai-blind-draft/` 아래에서 홈·데모·후보 링크·브랜드 페이지·복사 링크 경로.
9. **모바일 390×844**: 가로 넘침 0, 터치 대상 ≥44px, 설문→결과→내보내기→체크판→오류→상황/카테고리/안 될 때 페이지.

## 폴더 구조

```
projects/ban-ssik-v16/            (git worktree, 브랜치 v16-2-target75)
  data/snapshot.json              GenRank.com API v2 실측 6 카테고리 + 4주 화면 매트릭스 + 위험 가중치 (62 KB)
  data/raw/                       API 원본 캐시 (git-ignore)
  src/content.json                8 질문·옵션·규칙 3개·샘플 프리셋 3종
  src/app.js                      클라이언트 앱 (해시 라우터, 실측 위험 가중 계산, 히어로 평면도, 캔버스 합의서, ICS, 체크판, 주간 트래커)
  src/styles.css                  인쇄 차림표·종이 합의서 스타일 (모든 페이지 첫 HTML <style>에 인라인)
  scripts/build_data.py           GenRank API v2 → data/snapshot.json (runs·methodology·models·categories·rankings·history·questions·matrix)
  scripts/build_site.py           dist/ 정적 사이트 빌더 (66 HTML, 실측 발견 5건, 위험 가중치, 실측 위험 가중 표, 6개 화면 표, OG)
  scripts/og_images.py            OG 이미지 1200×630 생성
  scripts/verify_site.py          정적 검증 159항목
  scripts/test_playwright.py      E2E 196항목
  scripts/measure_phone.py        폭 6개 × 화면 6장 측정 → docs/phone.md
  scripts/screenshots_v16.py      실제 화면 캡처 13장 → docs/screenshots/v16-2-*.png (+ downloads/ 미러)
  scripts/refresh-data.workflow.yml  .github/workflows/refresh-data.yml 사본 (GitHub 웹 업로드용)
  .github/workflows/refresh-data.yml  매주 월요일 03:00 KST cron 갱신+빌드+검증+커밋
  .github/workflows/deploy-pages.yml  main push 시 GitHub Pages 배포
  docs/phone.md                   폭별 측정표 (320·360·390·412·768·1280)
  docs/screenshots/v16-2-*.png    스크린샷 13장
  dist/                           빌드 결과물 (GitHub Pages 배포 대상)
  site.config.json                사이트 메타 (base_url 등)
```

### 작업 경로·브랜치

- git worktree: `projects/ban-ssik-v16/` — 브랜치 **`v16-2-target75`** (기준 = `main` `e99e49d`, v16.1.1). v16.2는 `main`에 머지(머지 커밋 `3076583`)해 GitHub Pages에 배포했습니다.
- `.github/workflows/refresh-data.yml` 추가·`weekly-snapshot.yml` 삭제는 GitHub 연결 앱에 workflows 쓰기 권한이 없어 `main`에는 아직 반영되지 않았습니다(머지 커밋에서 `.github/workflows/`는 `e99e49d` 상태 유지). 웹 UI에서 `scripts/refresh-data.workflow.yml` 내용을 `refresh-data.yml`로 올리고 `weekly-snapshot.yml`을 지우면 됩니다. 그때까지 `verify_site.py`는 `scripts/refresh-data.workflow.yml` 사본으로 워크플로 검사를 통과합니다.

## 아직 하지 않은 것

- GenRank 개발 트랙 0249 **재제출** (YouTube 새 영상 업로드 후 링크와 함께)
- v16.2 새 시연 영상 YouTube 업로드 (`downloads/ban-ssik-v16-2-demo.mp4`)
- `.github/workflows/refresh-data.yml` 웹 UI 업로드 · `weekly-snapshot.yml` 삭제
- `GENRANK_API_KEY` GitHub Actions Secret 등록 (주간 자동 갱신을 쓰려면 저장소 설정에서 수동)
