# 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 (v12)

> **한 줄 정의** — 회사를 고르면 **3턴 훈련**이 바로 시작되고, 마치면 GenRank 4주 동반 언급 그래프로 계산한 **경쟁사 묶임 지수**(0~100%) · **4주 흐름 성향** · **1분 답변 조립기**(칩 3개 → 3문장 초안)까지 담은 **수험표형 「내 면접 패스」** 가 발급되는 3분 면접 훈련. **163개 정적 URL**(홈 1 + 주제 18 + 브랜드 144), 빌드·브라우저 API 호출 0회.
>
> **공모전 작품명** — `면접 패스 — 3분 기업 훈련 & 1분 답변 조립기` · GenRank.com 개발·영상 공모전 2027 개발 트랙 · 참가 번호 0249 · 안효준
>
> **라이브 서비스** — https://ahnhyojune1234.github.io/ai-blind-draft/ (GitHub Pages) · **저장소** — https://github.com/ahnhyojune1234/ai-blind-draft
>
> **실행 방법** — `python3 -m http.server 8000 -d dist` (빌드 `python3 scripts/build_site.py` · 정적 검증 `python3 scripts/verify_site.py` · 브라우저 검증 `python3 scripts/test_playwright.py` · 스크린샷 `python3 scripts/screenshots.py`)
>
> **실제 호출 API 경로 9개** (`scripts/build_data.py`, 모두 GET, 키는 환경변수만) — `/api/v2/runs` · `/api/v2/methodology` · `/api/v2/models` · `/api/v2/categories` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/history` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/graph` · `/api/v2/categories/{key}/questions` (문서 https://www.genrank.com/api/v2/docs.md)
>
> **v12 새 기능** — ① **「면접 패스 (Interview Pass)」** 전면 리디자인: 따뜻한 종이 캔버스 `#F6F3EC` · 카드 `#FFFEFB` · 차콜 잉크 `#17191C` · **면접 정장 포레스트 그린 `#1B4332`** · **주홍 잉크 스탬프 `#C84B31`**(D-DAY·PASS·비교 집중형) · `NO. 0249 · 2026-W52` 모노 일련번호 · 반원 노치 펀칭선 · -5° 회전 스탬프 ② **회사 카드 = 티켓 스텁**: 주제 배지 · `NO. 01` 일련번호 · **계산된 경쟁사 묶임 배지**(`Samsung Electronics 동반 62%` / `독립 인지도형 · 60%`) · `패스 발급 →` ③ **독자 계산 인사이트**: **경쟁사 묶임 지수**(= 함께 언급 답변 ÷ 합집합 답변, Jaccard 0~100%) + 카테고리 중앙값 대비 %p + **비교 집중형 / 독립 인지도형** + **4주 흐름 성향(안정형·급상승형·변동형)** ④ **1분 답변 조립기**: 강점 · 차별화 포인트 · 직무 키워드 칩 3개를 탭하면 **3문장 1분 자기소개 초안**이 실시간 조립 → `답변 복사` · `localStorage` 저장 · PNG·.ics·A4 인쇄에 반영 ⑤ **수험표형 면접 패스 PNG(1080×1350)** · `.ics` · A4 1장 치트시트에 묶임 지수·답변 초안 포함 ⑥ **모바일 390×844 전용 고정 하단 진행/액션 필**(`턴 1 / 3` 점 + `다음 턴 →` / `답변 복사 · 패스 PNG · 도전장`) + 48px 터치 타깃
>
> **데이터·주간 갱신** — 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** · `.github/workflows/weekly-snapshot.yml` **매주 월요일 03:00 KST** 자동 갱신 · 빌드·브라우저 API 호출 0회

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 지원할 회사를 고르면 티켓 스텁 카드에서 **3턴 훈련**이 바로 시작됩니다. ① 경쟁사 차별화 → ② 시장 관심도·핵심 사실(+GenRank 실측 3칸) → ③ 실전 질문 답변. 결과는 **「내 면접 패스」**: `면접 준비도 %` · **경쟁사 묶임 지수** · **4주 흐름 성향** · 3턴 결과 · **1분 답변 조립기**(칩 3개 → 3문장 초안) · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · 실측 3칸. 액션: **면접 패스 PNG 저장(1080×1350)** · `?challenge=` 도전장 · `.ics` 복습 일정 · 치트시트 복사 · A4 1장 인쇄 · 선택형 **심화 50문제+** |
| **해결하는 문제** | 면접 전날 “이 회사가 무엇을 하고, 누구와 비교되며, 1분 답변에 무엇을 넣어야 하는지”를 한 번에 정리하기 어렵습니다. GenRank.com의 실제 언급 데이터를 **3턴 훈련 → 경쟁사 묶임 지수 → 1분 답변 조립기 → D-day 복습(.ics·치트시트)** 루틴으로 바꿔, 3분 만에 1분 답변 초안까지 끝내게 합니다. |
| **GenRank 데이터의 새 쓰임 (새 발견)** | 캐시된 `/categories/{key}/graph` 4주 창(2026-11-29~2026-12-20)의 `edges[].answers`(두 회사가 함께 언급된 답변)와 `nodes[].answers`(**합집합**: 두 회사 중 하나라도 언급된 답변)만으로 **경쟁사 묶임 지수 = 39 ÷ (50 + 52 − 39) = 61.9%**(SK하이닉스 × Samsung Electronics)를 141개 브랜드 전부에 대해 결정적으로 계산하고, 카테고리 중앙값(57.9%) 대비 차이 · 순위 · **비교 집중형/독립 인지도형** · 면접 조언 문장으로 번역합니다. 최근 5개 측정 주 점수로 **4주 흐름 성향**도 계산합니다. GenRank 원문 페이지에는 없는, 두 지표를 교차해 새로 찾은 값입니다. |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{brand_slug}/index.html`, 안전한 ASCII 슬러그 — SK하이닉스는 `sk-hynix`). 144개 브랜드 페이지에는 묶임 지수·4주 흐름·면접 패스 CTA가 **no-JS SSR**로 들어 있습니다. `sitemap.xml`에 **163개 URL** 전부 수록. |
| **라이브 서비스** | **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages, `/ai-blind-draft/` 하위 경로) |
| **데이터 기준일** | GenRank.com 주간 스냅샷 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** |
| **v12 새 파일** | `docs/screenshots/v12-home-desktop.png` · `v12-home-mobile.png` · `v12-turn1-desktop.png` · `v12-turn2-evidence-desktop.png` · `v12-result-desktop.png` · `v12-result-mobile.png` · `v12-pass-mobile.png` · `v12-answer-builder-mobile.png` · `v12-card-1080x1350.png` · `v12-drill50-question-mobile.png` · `v12-drill50-feedback-mobile.png` · `v12-error-state.png` · `v12-brand-sk-hynix-noscript.png` · 다운로드 사본 `downloads/v12-*.png` · `downloads/v12-sample-review.ics` |
| **검증** | `scripts/verify_site.py` 정적 검증 **96/96 통과** · `scripts/test_playwright.py` 브라우저 검증 **217/217 통과** · API 키 노출 0건 · 이전 프레임 문구 0건 · 141개 묶임 지수 0~100% 범위·공식 일치 검사 · 144개 브랜드 전수 심화 문항 검사(66~74문항, 중복 0, 단일 정답) |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·3턴 구성·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v12 스크린샷 갤러리

실제 v12 빌드(`dist/`)를 데스크톱 `1280×800`, 모바일 `390×844`로 캡처한 화면입니다. `scripts/screenshots.py`가 매번 새로 만듭니다.

| 홈 `1280×800` — 티켓 스텁 회사 카드 6곳 + 계산된 묶임 배지 + `패스 발급 →` | 홈 `390×844` — 따뜻한 종이 톤 · `NO. 0249 · 2026-W52` · `D-DAY` 스탬프 |
| --- | --- |
| ![v12 홈 데스크톱](docs/screenshots/v12-home-desktop.png) | ![v12 홈 모바일](docs/screenshots/v12-home-mobile.png) |

| 면접 패스 `1280×800` — `면접 패스 · INTERVIEW PASS` · -5° PASS 스탬프 · 경쟁사 묶임 지수 61.9% | 1분 답변 조립기 `390×844` — 칩 3그룹 × 3개 · 3문장 초안 실시간 조립 · 고정 하단 필 |
| --- | --- |
| ![v12 면접 패스 데스크톱](docs/screenshots/v12-result-desktop.png) | ![v12 1분 답변 조립기 모바일](docs/screenshots/v12-pass-mobile.png) |

| 모바일 면접 패스 `390×844` — 67% · 2/3 완료 · 펀칭선 노치 · 묶임 지수 | 완성된 1분 초안 `390×844` — 강조 문장 3개 + `답변 복사` |
| --- | --- |
| ![v12 면접 패스 모바일](docs/screenshots/v12-result-mobile.png) | ![v12 완성 초안 모바일](docs/screenshots/v12-answer-builder-mobile.png) |

| 수험표형 면접 패스 PNG `1080×1350` | 심화 50문제+ 최종 피드백 `390×844` | 오류 화면 `?company=unknown` `1280×800` |
| --- | --- | --- |
| ![v12 면접 패스 PNG 1080×1350](docs/screenshots/v12-card-1080x1350.png) | ![v12 심화 50문제+ 피드백 모바일](docs/screenshots/v12-drill50-feedback-mobile.png) | ![v12 오류 화면](docs/screenshots/v12-error-state.png) |

| 2턴 핵심 사실 체크 `1280×800` — Q1 + GenRank 실측 근거 3칸 | 브랜드 페이지 no-JS SSR `1280×800` — 묶임 지수·4주 흐름·면접 패스 CTA |
| --- | --- |
| ![v12 2턴 핵심 사실 체크](docs/screenshots/v12-turn2-evidence-desktop.png) | ![v12 브랜드 페이지 no-JS](docs/screenshots/v12-brand-sk-hynix-noscript.png) |

다운로드 사본: `downloads/v12-home-desktop.png`, `v12-home-mobile.png`, `v12-result-desktop.png`, `v12-result-mobile.png`, `v12-pass-mobile.png`, `v12-card-1080x1350.png`, `v12-drill50-feedback-mobile.png`, `v12-error-state.png`, `v12-sample-review.ics`.

## v12 체험 구조 — 「면접 패스 (Interview Pass)」

### 1. 홈 — 수험표 스텁에서 패스 발급

- 상단: 워드마크 **`면접 패스`** + `INTERVIEW PASS` · **`NO. 0249 · 2026-W52`** · `출처 GenRank · 12.20`.
- 히어로: `INTERVIEW PASS · GENRANK 실측 · 측정 주 2026-12-20` (eyebrow) → **`면접 전날, 3분 면접 패스`** (H1) → `회사를 고르면 3턴 훈련 → 독자 계산 「경쟁사 묶임 지수」 → 1분 답변 조립기까지, 한 장의 면접 패스로` → 일련번호 칩 `NO. 0249 · 2026-W52` · `3턴 · 약 3분` · **`D-DAY` 스탬프(-3°)**.
- 회사 카드는 **티켓 스텁**입니다: 주제 배지 + `NO. 01` → 회사명 → 업종·순위 → **점선 펀칭선 + 좌우 반원 노치** → `Samsung Electronics 동반 62%`(계산된 경쟁사 묶임 배지, `비교 집중형`은 초록 / `독립 인지도형 · 60%`는 종이톤) + **`패스 발급 →`**. 카드 하단 `회사 페이지` · `GenRank 원본 ↗` 링크는 겹치지 않도록 34px 하단 패딩을 예약합니다.

### 2. 3턴 훈련 (모든 144개 브랜드)

| 턴 | 면접관 질문 | 답하면 공개되는 실제 데이터 | 출처 배지 |
| --- | --- | --- | --- |
| **1턴 · 경쟁사 차별화** | 「우리 회사 경쟁사, 어디라고 생각하세요?」 같은 카테고리 4곳 중 선택 | 실제 `co_top`(1위 동반 언급 경쟁사)을 **면접 차별화 답변 포인트**로 공개: `실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다 (SK하이닉스 × Samsung Electronics · 39건 동반 언급)…` + `동반 언급 답변 39건 · surfaces 8 · questions 4` + GenRank 원본 링크 | `GenRank 실측` |
| **2턴 · 핵심 사실 체크** (18개 프로필) | 실제 면접 핵심 사업 질문(Q1) | 핵심 사업 해설(공개 정보 기반) + **GenRank 실측 근거 3칸**: 이번 주 순위·점수(1위 · 160.1점) / 지난주 대비(▼ 3.3점) / 언급 지표(AI 6곳 중 6곳 · 46/144회) | `공개 정보 기반` + `GenRank 실측` |
| **2턴 · 시장 관심도 체크** (그 외 126개) | 이번 주 순위와 지난주 대비 변동 4지선다 | 실제 순위·변동 해설 + 실측 근거 3칸 | `GenRank 실측` |
| **3턴 · 실전 질문 답변** (18개 프로필) | 실제 면접 질문(Q4) | 공개 정보 기반 해설 + GenRank 원본 링크 | `공개 정보 기반` |
| **3턴 · 실전 질문 답변** (그 외 126개) | 같은 카테고리 8곳 중 순위가 높은 회사 수 4지선다 | 실제 상위 company 목록·순위 해설 | `GenRank 실측` |

훈련 화면 상단에는 `NO. 0249 · 2026-W52` · `면접 패스 · 3턴 훈련` 모노 스트립, 하단(모바일)에는 점 3개 + `턴 1 / 3` + `다음 턴 →` 고정 필이 붙습니다.

### 3. 「내 면접 패스」 — 수험표 결과 화면

- **헤더**: `면접 패스 · INTERVIEW PASS` · 회사명 · `NO. 0249 · 2026-W52` · **-5° 회전 주홍 스탬프** `PASS` / `2 / 3`(3/3이면 `ALL PASS`).
- **내 면접 준비도** `67%` · `2 / 3 완료` · 한 줄 총평 → **점선 펀칭선(좌우 반원 노치)**.
- **독자 계산 인사이트 — 경쟁사 묶임 지수**: `61.9%` · `비교 집중형` 배지 · `‘Samsung Electronics’와 함께 언급된 답변 비율` · `함께 언급 39답변 ÷ 합집합 63답변 (50 + 52 − 39) = 61.9% · 4주 창 2026-11-29~2026-12-20` · `카테고리 중앙값 57.9% 대비 +4.0%p · 이 주제 8곳 중 공동 1위` · 조언(`다른 지원자와 달리 ‘Samsung Electronics’과 직접 비교하는 질문이 나올 가능성이 높아요. 차별화 한 문장을 꼭 준비하세요.`) · **4주 흐름 성향** `안정형 · 최근 4주 점수 +3.4% · 변동폭 10.1% (5개 측정 주)`.
- **1분 답변 조립기**: ① 내가 강조할 강점 · ② 차별화할 경쟁사 포인트 · ③ 지원 직무 키워드 — 각 3개 칩 중 하나를 탭하면 3문장 초안이 실시간으로 바뀝니다. 선택은 `localStorage` `store.drafts[qid]`에 저장되고 `답변 복사`로 클립보드에 담습니다.
- 이어서 3턴 결과 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · GenRank 실측 3칸 · 액션 바(**친구에게 도전장 보내기** · **면접 패스 PNG 저장** · `.ics` · 치트시트 복사 · A4 1장 인쇄 · 틀린 턴 다시 보기 · 다음 회사 · 다시 훈련 · 선택형 심화 50문제+) · 면접 포인트(비교 막대·AI 6곳 언급 분포·4주 스파크라인) · 핵심 사업·키워드 · 경쟁사·언급 현황 · 내 면접 준비함 · 바로 이어서 할 일 · 1장 치트시트 · 상세 데이터 표.

### 4. 독자 계산 인사이트 — 공식과 정직성 검증

**경쟁사 묶임 지수(%) = `shared ÷ (self + rival − shared) × 100`** (Jaccard 합집합 비율, 항상 0~100%)

- `shared` = GenRank `/categories/{key}/graph` 4주 창의 `edges[].answers` — 두 회사가 **함께** 언급된 답변 수 (SK하이닉스 × Samsung Electronics = 39).
- `self` = `nodes[].answers` — 이 회사를 언급한 4주 답변 수 (50), `rival` = 경쟁사를 언급한 4주 답변 수 (52).
- 합집합 = `self + rival − shared` = 63 → `39 / 63 = 61.9%`.
- **한 주 언급 수(`mentions_total`)는 분모로 쓰지 않았습니다.** 4주 창 edge 답변 ÷ 한 주 `mentions_total` 은 31개 브랜드에서 100%를 넘었습니다(최대 112.5%). 측정 창이 다르면 비율이 왜곡되므로, 같은 4주 그래프 응답 안의 답변 수끼리만 나눕니다.
- `co_top`이 없는 3개 브랜드(갤럭시탭 S10 FE · 샐러디 · 탕화쿵푸마라탕)는 값을 지어내지 않고 **`기록 없음`** 으로 둡니다.
- 판정: **≥ 50% `비교 집중형`** (77개) · **< 50% `독립 인지도형`** (64개) · 없음 `기록 없음` (3개).
- **4주 흐름 성향**: 최근 5개 측정 주(4주 변화) 점수 변화율 ≥ +20% → `급상승형`(35개), 아니면서 변동폭 `(최대−최소)/평균` ≥ 15% → `변동형`(34개), 그 외 → `안정형`(75개).
- 홈 카드의 배지도 같은 값입니다: `Samsung Electronics 동반 62%`(= 61.9 반올림), SK하이닉스는 `카테고리 중앙값 57.9% 대비 +4.0%p · 8곳 중 공동 1위`.

실제 계산 코드 (`scripts/build_site.py` `enrich_with_graph()` 원문 발췌 — 빌드 때 `data/raw/{key}_graph.json` 캐시(없으면 `data/snapshot.json`의 `graph_answers`·`rival_answers`)만 읽고 0 API calls):

```python
        for b in cat["pool"]:
            node = nodes.get(b["id"])
            b["graph_answers"] = int(node["answers"]) if node and isinstance(node.get("answers"), (int, float)) else None
            ct = b.get("co_top")
            if ct and node and ct.get("name") in by_name:
                rn = by_name[ct["name"]]
                shared = int(ct["answers"])
                self_a = int(node["answers"])
                rival_a = int(rn["answers"])
                union = self_a + rival_a - shared
                if union > 0 and 0 <= shared <= min(self_a, rival_a):
                    pct = round(shared / union * 100.0, 1)
                    ct["rival_answers"] = rival_a
                    ct["lock"] = {"pct": pct, "shared": shared, "self": self_a, "rival": rival_a,
                                  "union": union, "window_from": win.get("from_week"),
                                  "window_to": win.get("to_week"), "weeks": win.get("weeks")}
                    lk_rows.append((b["id"], pct))
            b["momentum"] = momentum_of(b)
```

### 5. 1분 답변 조립기 — 칩 3개 → 3문장 초안

- ① 강점: 프로필 회사는 핵심 키워드(`D램 · HBM · 낸드`), 모든 회사 공통으로 `AI 6곳 모두에서 언급되는 존재감` · 4주 흐름 문장(`최근 4주 흔들림 없는 기업 및 회사 1위 실적`).
- ② 차별화 포인트: `‘Samsung Electronics’와 4주 답변 62% 공동 언급` · `‘Samsung Electronics’ 대비 앞서는 점수 격차 33.0점` · `AI 6곳 중 6곳에서 함께 언급`.
- ③ 지원 직무 키워드: `데이터 기반 문제 해결` · `현장 중심 실행` · `협업과 소통`.
- 조립 결과(기본값):
  1. `저는 ‘SK하이닉스’의 D램 · HBM · 낸드를 핵심 강점으로 봅니다.`
  2. `특히 ‘Samsung Electronics’와 4주 답변 62% 공동 언급 부분을 차별화 포인트로 강조하겠습니다.`
  3. `입사 후에는 데이터 기반 문제 해결 역량으로 ‘SK하이닉스’의 반도체 · 메모리 현장에 바로 기여하겠습니다.`
- `#btn-answer-copy` → 클립보드 복사 + `#answer-draft-msg`. 선택 칩은 `localStorage` `ai-interview-quiz:v5:store` → `drafts[qid] = {s, d, r, at}`에 저장됩니다.
- 같은 초안이 **면접 패스 PNG** · `.ics` DESCRIPTION · A4 1장 치트시트/인쇄 시트에도 그대로 들어갑니다.

### 6. 친구에게 도전장 (`?challenge=`) · 선택형 심화 50문제+

- `친구에게 도전장 보내기`(`#btn-challenge`) → `https://ahnhyojune1234.github.io/ai-blind-draft/?company=sk-hynix&challenge=sk-hynix&sync=67&turns=2` 복사. 링크를 열면 상단 배너에 `친구의 훈련 점수 67% (2/3 완료) · SK하이닉스 — 같은 회사 3분 훈련에 도전해 보세요!` 가 뜨고 1턴이 바로 시작됩니다.
- 기본 3턴 훈련은 즉시 시작되고, **심화 50문제+** 는 선택 버튼(회사 화면 `심화 50문제+ 연습 (선택) →`, 리포트 `선택형 심화 50문제+ → 최종 피드백`)으로만 들어갑니다. 144개 브랜드 전수 **66~74문항**(중복 0, 정답 1개), 5개 주제(첫 주제 `언급 지표`), `GenRank 실측` / `공개 정보 기반` 배지, 10문항부터 최종 모의면접 피드백(주제별 정답률·취약 패턴·예상 질문 3선), 진행 `localStorage` 저장·이어 풀기.

## 오류·빈 상태 처리 (실제 코드 위치 — `src/app.js`)

모든 함수는 캐시된 스냅샷만 쓰고 새 API를 호출하지 않습니다(`fetch(`는 `PAGE.dataPath` 1곳뿐).

| # | 상황 | 전용 핸들러 (실제 위치) | 화면에 나타나는 것 | 동작·복구 | 검증 |
| --- | --- | --- | --- | --- | --- |
| 1 | **로딩 중 안내** — 스냅샷 확인이 140ms 초과 / 딥링크 회사 탐색 중 | `showLoadingNotice()` · `showCompanyLoadingPanel(q)` | `#notice-root .notice--loading`(스피너 + `최신 스냅샷을 확인하는 중이에요…`) · `#picker-state.statepanel--loading`(스켈레톤 + `‘q’ 회사를 찾는 중이에요…`) | 응답이 오면 자동으로 사라지고 훈련 시작 | Playwright `?company=샐러디`(스냅샷에서 해석) 통과 · 로딩 경로 코드 확인 |
| 2 | **없는 회사 주소** `?company=unknown` | `showCompanyNotFoundPanel(q)` ← `openCompanyByQuery` | `#picker-state.statepanel--error` **`회사를 찾지 못했어요.`** + `‘q’에 해당하는 회사를 목록에서 찾지 못했습니다. 주소를 확인하거나 아래에서 회사를 다시 골라 주세요.` + **`다시 시도`**(`#picker-retry`) / **`홈으로`**(`#picker-home`) | `다시 시도`는 같은 주소 재조회, `홈으로`는 오류 패널과 `?company=`를 지우고 홈 복귀 | `PASS ?company=unknown: error panel with 다시 시도 / 홈으로` · 캡처 `docs/screenshots/v12-error-state.png` |
| 3 | **스냅샷 fetch 실패** — 네트워크 끊김·6초 타임아웃·HTTP 오류 | `showSnapshotFailureNotice(message)` ← `checkSnapshot` 실패 콜백 | `#notice-root .notice--error` **`최신 스냅샷 확인 실패 — {사유} 화면에 들어 있는 2026-12-20 데이터로 면접은 그대로 진행됩니다.`** + `다시 시도` / `홈으로` | 공지가 떠도 페이지에 내장된 2026-12-20 스냅샷으로 훈련·패스 그대로 동작 | `PASS snapshot fetch failure: friendly notice …` · `PASS … interview still starts with embedded data` |
| 3b | **스냅샷 형식·JSON 오류** | `showSnapshotFormatErrorNotice()` ← `checkSnapshot` | `#notice-root .notice--error` `스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. … 그대로 진행됩니다.` + `다시 시도` / `홈으로` | 내장 스냅샷으로 계속 | 코드 경로 확인 |
| 4 | **localStorage 불가** — 저장소 차단·용량 초과 | `showStorageDisabledPanel()` ← startup | `#storage-state.statepanel--error` **`저장 기능을 쓸 수 없어요.`** `이 브라우저에서는 localStorage가 꺼져 있어 오답 복습·내 면접 준비함·메모가 저장되지 않습니다. 면접 훈련·피드백 리포트·PNG 저장은 그대로 쓸 수 있어요.` + `다시 시도` / `홈으로` | `다시 시도`로 재검사, 훈련·패스·PNG·답변 복사는 정상 동작 | `PASS localStorage disabled: dedicated error panel + interview still works` · `PASS … report still computed (3 / 3 = 100%)` |
| 5 | **빈 상태** — 동반 언급 상대 0곳 / 1턴 동반 언급 기록 없음 / 묶임 지수 기록 없음 / 심화 피드백 잠금 / 미응답 주제 | `showEmptyRivalsBlock(block)` · `buildTurn1` fallback · `rivalLockInfo` none 분기 · `openDrillFeedback()` | `이번 주에는 뚜렷한 동반 언급 상대가 없어요.` · `동반 언급 1위 기록은 없지만, 같은 카테고리 순위 이웃은 ‘…’이에요.` · `기록 없음`(3개 브랜드) · `최소 10문항에 답하면 최종 모의면접 피드백이 열려요 (현재 N/10).` · `미응답` | 다음 행동 버튼·순위 이웃 대체·잠금 해제 안내 | `PASS 샐러디 Turn 1 fallback …` · `PASS drill UI: <10 answered → 최소 10문항 message` · `PASS drill feedback: 5 topic bars (… 미응답)` |
| 6 | **payload 파싱 실패** — `#abd-page-data`가 비거나 깨진 경우 | 인라인 오류 블록(`#payload-state`) · startup catch(`#boot-state`) | `페이지 데이터를 읽지 못했어요.` / `앱을 시작하지 못했어요.` + `다시 시도` / `홈으로` | 새로고침·홈 이동 | 코드 경로 확인 |

### 핸들러 실제 코드 (원문 그대로 — `src/app.js`)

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
  function showSnapshotFailureNotice(message) {
    return showNotice('error', '최신 스냅샷 확인 실패 — ' + (message || '알 수 없는 오류') +
      ' 화면에 들어 있는 ' + SNAP.weekStart + ' 데이터로 면접은 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ]);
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

## 모바일 390×844 — 실제 CSS (`src/styles.css` 원문 발췌)

- 아래는 `src/styles.css`에서 그대로 발췌한 v12 모바일 블록입니다.
- 48px 터치 타깃(`.abchip`, `.btn`, `.tab`, `.mobilebar__btn`), 하단 고정 진행/액션 필(`.mobilebar`), 본문 가림 방지(`body.has-mobilebar { padding-bottom: 86px; }`), 홈 카드 2열 그리드(기존 `.picker`), 긴 회사명·배지도 넘치지 않게 `word-break: keep-all` / `overflow-wrap: anywhere`.

```css
@media (max-width: 599px) {
  .wordmark__en { display: none; }
  .hero--pass { padding: 14px 0 8px; }
  .hero__eyebrow { font-size: 10px; letter-spacing: 0.07em; }
  .hero--pass h1 { font-size: clamp(25px, 7vw, 31px); }
  .hero__serial { margin-top: 10px; }
  .serial__chip { min-height: 24px; font-size: 10px; padding: 0 8px; }
  .pickcard--ticket .pick { padding: 11px 11px 34px; min-height: 152px; border-radius: 14px; }
  .pick__badge { font-size: 9.5px; padding: 1px 5px; }
  .pick__name { font-size: 15.5px; }
  .pick__sector { font-size: 11.5px; }
  .pick__perf { margin: 4px -11px 4px; }
  .pick__lock { font-size: 10px; padding: 2px 6px; }
  .pick__go { font-size: 11.5px; }
  .receipt--pass { padding: 20px 14px 16px; }
  .receipt__stamp { width: 62px; height: 62px; border-radius: 12px; }
  .receipt__stamptop { font-size: 13px; }
  .receipt__stampsub { font-size: 10px; }
  .lockcard { padding: 11px 12px; }
  .lockcard__num { font-size: 34px; }
  .lockcard__advice { font-size: 13px; }
  .abuilder { padding: 12px 12px 10px; }
  .abdraft__sent { font-size: 14px; }
  .abuilder__copy { min-height: 48px; }

  /* generous 48px touch targets for v12 controls */
  .abchip { min-height: 48px; padding: 8px 14px; font-size: 13px; }
  .btn { min-height: 48px; }
  .tab { min-height: 48px; }

  .mobilebar {
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 90;
    display: flex; align-items: center; gap: 7px;
    padding: 9px 14px calc(9px + env(safe-area-inset-bottom, 0px));
    background: rgba(255, 254, 251, 0.96); border-top: 1px solid var(--line);
    box-shadow: 0 -8px 24px rgba(23, 25, 28, 0.08);
  }
  .mobilebar[hidden] { display: none; }
  .mobilebar__step { font-family: var(--mono); font-size: 11.5px; font-weight: 700; color: var(--ink-2); white-space: nowrap; }
  .mobilebar__dots { display: inline-flex; gap: 4px; align-items: center; }
  .mbdot { width: 7px; height: 7px; border-radius: 50%; background: var(--line-2); }
  .mbdot.is-done { background: var(--accent); }
  .mbdot.is-now { background: var(--stamp); transform: scale(1.2); }
  .mobilebar__btn { flex: 1 1 auto; min-height: 48px; padding: 0 12px; font-size: 13px; white-space: nowrap; }
  #mobile-next { flex: 1.4 1 auto; }
  .mobilebar__btn[disabled] { opacity: 0.5; }
  body.has-mobilebar { padding-bottom: 86px; }
  body.has-mobilebar .toast { bottom: 92px; }
}
```

Playwright(`390×844`, `is_mobile=True`)가 확인하는 것: 홈·1턴·2턴·패스·심화 피드백 전 화면 `documentElement.scrollWidth == 390`(가로 넘침 0), `.abchip` 9개 모두 높이 ≥ 48px, `#mobile-next` ≥ 48px, 결과 화면 `.mobilebar__btn` 3개 모두 ≥ 48px, 퀴즈 중 `턴 1 / 3` + `.mbdot` 3개, 답한 뒤 `다음 턴 →` 활성화, 결과에서 `답변 복사 · 패스 PNG · 도전장`.

## 실제 결과물 — 수험표형 면접 패스 PNG와 `.ics` 복습 일정

- **면접 패스 PNG** `downloads/v12-card-1080x1350.png` — 실제 `면접 패스 PNG 저장`(`#btn-png`) 버튼으로 내려받은 1080×1350 Canvas 결과물: 종이 캔버스 `#F6F3EC` · 라운드 티켓 카드 · 좌우 반원 노치 + 점선 펀칭 2줄 · `NO. 0249 · 2026-W52` · -6° 회전 `PASS 2 / 3` 스탬프 · `67%` · **경쟁사 묶임 지수 61.9%** 공식·중앙값·안정형 · **1분 자기소개 초안 3문장**(번호 원형 배지) · 3턴 결과 · 핵심 키워드 3칩 · 보완 포인트 2줄 · `출처: GenRank.com`.
- **`.ics` 샘플** `downloads/v12-sample-review.ics` — `면접 복습 일정 .ics`(`#btn-ics`)로 내려받은 실제 RFC 5545 파일입니다(면접 날짜 `2026-12-26` 07:30–08:00 KST, CRLF, 75옥텟 줄바꿈 접기). 앞부분 원문(폴딩을 펼친 상태):

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Interview Pass v12//KO
CALSCALE:GREGORIAN
METHOD:PUBLISH
BEGIN:VEVENT
UID:interview-review-sk-hynix-20261226@ahnhyojune1234.github.io
DTSTAMP:20261222T020143Z
DTSTART:20261225T223000Z
DTEND:20261225T230000Z
SUMMARY:[면접 패스] SK하이닉스 3분 훈련
DESCRIPTION:[면접 패스] 3턴 실전 훈련 다시 보기 — 1턴 경쟁사 차별화 · 2턴 시장 관심도·핵심 사실 · 3턴 실전 질문 답변 · 1분 답변 조립기.\nGenRank 실측: 이번 주 1위 · 160.1점 · 지난주와 같은 1위 유지 (지난주 대비 ▼ 3.3점)\n경쟁사 묶임 지수: 61.9% (비교 집중형) = 함께 언급 39 ÷ 합집합 63 · ‘Samsung Electronics’ · 중앙값 대비 +4.0%p\n1턴 경쟁사(동반 언급): Samsung Electronics — 동반 언급 답변 39건 · 점수 33.0점(26.0%) 앞섬\n2턴 핵심 사실: D램·HBM(고대역폭 메모리)·낸드플래시를 만드는 국내 대표 메모리 반도체 기업.\n3턴 실전 답변: 면접관이 ‘SK하이닉스와 Samsung Electronics의 가장 큰 차이점은?’이라고 묻는다면\, 가장 정확한 답변은? — SK하이닉스는 메모리 반도체에 집중하고\, Samsung Electronics는 스마트폰·가전·TV까지 아우르는 종합 전자 기업입니다\n언급 지표: ‘구글 AI 개요’ 11/24회 · ‘네이버 AI 브리핑’ 5/24회 언급했어요.\n1분 답변 초안: 저는 ‘SK하이닉스’의 D램 · HBM · 낸드를 핵심 강점으로 봅니다. 특히 ‘Samsung Electronics’와 4주 답변 62% 공동 언급 부분을 차별화 포인트로 강조하겠습니다. 입사 후에는 데이터 기반 문제 해결 역량으로 ‘SK하이닉스’의 반도체 · 메모리 현장에 바로 기여하겠습니다.\n측정 주 2026-12-20 · 방법론 v7.2 · 출처: GenRank.com\n회사 페이지: https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/\n출처: GenRank.com
URL:https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/
SEQUENCE:0
STATUS:CONFIRMED
TRANSP:OPAQUE
END:VEVENT
END:VCALENDAR
```

(`\n`은 RFC 5545 TEXT 이스케이프, 실제 파일은 75옥텟마다 줄이 접혀 있습니다.)

## 무엇이 실측이고 무엇이 참고용인가 (절대 섞지 않음)

| 구분 | 내용 | 출처 |
| --- | --- | --- |
| **GenRank 실측** | 이번 주 순위·점수(score), 지난주 대비 변동, 최근 5주 history, 동반 언급 경쟁사(`co_top`: answers·surfaces·questions)와 `co_pairs`, AI 6곳별 언급 횟수(`surfaces[]`), AI 6곳 중 언급한 곳 수, 최근 4주 추세, 2턴 비프로필 순위·변동, 3턴 비프로필 카테고리 내 위치, 4주 그래프 `nodes[].answers`·`edges[].answers` | GenRank.com API v2 · 측정 주 `2026-12-20` · 방법론 v7.2 · 그래프 4주 창 2026-11-29~2026-12-20 |
| **공개 정보 기반 참고** | 18개 프로필 회사의 핵심 사업·키워드·업종 요약, 2턴 핵심 사실(Q1), 3턴 실전 질문(Q4), 심화 「면접 핵심」의 Q1·Q4·업종·키워드·핵심 사업 설명 문항 | `src/company_profiles.json` (널리 알려진 공개 정보 기반 정리) |
| **자동 계산(스냅샷만 사용)** | 면접 준비도 %, **경쟁사 묶임 지수**(Jaccard 4주 동반 언급 비율) · 카테고리 중앙값·순위 · **비교 집중형/독립 인지도형** · **4주 흐름 성향**, **1분 답변 초안 3문장**, 1분 답변 핵심 키워드 3개, 경쟁사 차별화 메모, 보완 포인트, 심화 문항·해설·주제별 정답률·취약 패턴 피드백·예상 질문 3선 | `data/snapshot.json` + `data/raw/*_graph.json` + `src/company_profiles.json` (새 API 호출 0회) |

- 점수(score)는 AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교합니다.
- 공개된 출처 도메인 목록은 결과 화면에 표시하지 않으며, 추천 빈도를 과장하는 표현을 쓰지 않습니다.

## 데이터·계산 방식

- **면접 준비도** = `round(3턴 중 정답 수 / 3 × 100)` → 0 / 33 / 67 / 100%. 저장 기록에는 `correct`, `syncPct`, `flags`, `picks`를 남겨 이전 도전과 비교합니다.
- **경쟁사 묶임 지수** = `round(shared / (self + rival − shared) × 100, 1)` — 위 4절 참고. `data/raw/{key}_graph.json`의 같은 4주 창 답변 수끼리만 계산합니다.
- **4주 흐름 성향** = 최근 5개 측정 주(4주 변화) 점수 `change_pct = (마지막 − 처음) / 처음 × 100`, `range_pct = (최대 − 최소) / 평균 × 100` → `급상승형`(change ≥ +20%) / `변동형`(range ≥ 15%) / `안정형`.
- **1턴** = `brand.co_top`(answers·surfaces·questions·gr_url). `co_top`이 없는 3개 브랜드는 같은 카테고리 순위 이웃을 기준으로 쓰고 문장에 `동반 언급 기록 없음(0건)`이라고 밝힙니다.
- **2턴(프로필)** = `profile.q1` 4지선다 + `evidenceCells()` 3칸(이번 주 순위·점수 / 지난주 대비 / 언급 지표). **2턴(비프로필)** = `rank`, `previous_rank`, `history`로 만든 순위·변동 4지선다.
- **3턴(프로필)** = `profile.q4` 4지선다, **3턴(비프로필)** = 같은 카테고리 8곳 중 현재 순위보다 높은 회사 수 4지선다.
- **언급 지표/언급 분포** = `brand.surfaces[]`에서 가장 많이·적게 언급한 AI와 횟수, 0회 유무를 계산합니다.
- **심화 50문제+** = `buildDrill(cat, brand, profile)` — 언급 지표·경쟁사·카테고리 비교·주간 흐름·면접 핵심 5개 주제. 문항 텍스트는 정규화 후 중복 제거, 선택지 중복 제거, 정답은 정확히 1개.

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

- 스냅샷은 `data/snapshot.json`에, 4주 그래프 원본은 `data/raw/{key}_graph.json`에 캐시되어 빌드(`scripts/build_site.py`)와 브라우저(`src/app.js`)는 **새 API 호출 0회**로 동작합니다. `build_site.py`가 `data/snapshot.json` + `data/raw/*_graph.json`으로 묶임 지수·흐름 성향을 계산해 `dist/data/snapshot.json`과 각 페이지 payload에 넣습니다.
- 주간 자동 갱신은 `.github/workflows/weekly-snapshot.yml`(매주 월요일 03:00 KST)에 있으며, `GENRANK_API_KEY` Actions 시크릿은 저장소 설정에서 직접 등록하면 됩니다(선택).

## 폴더·빌드·검증

```
src/app.js                  v12 3턴 훈련 · 경쟁사 묶임 지수 · 1분 답변 조립기 · 면접 패스 · 고정 모바일 필 · 심화 50문제+ (의존성 0)
src/styles.css              v12 종이 톤 토큰(#F6F3EC/#FFFEFB/#17191C/#1B4332/#C84B31) + 티켓 컴포넌트 + @media print
src/company_profiles.json   18개 회사 프로필(공개 정보 기반: summary, keywords, q1, q4)
data/snapshot.json          GenRank.com API v2 주간 실측 캐시 (측정 주 2026-12-20)
data/raw/{key}_graph.json   GenRank.com /graph 4주 창 캐시 (묶임 지수 원자료 · gitignore, 스냅샷에 graph_answers·rival_answers로도 이관)
scripts/build_data.py       API v2 → snapshot.json (9개 경로)
scripts/build_site.py       163개 정적 HTML + 묶임 지수/흐름 계산 + sitemap/robots/404 + OG 이미지
scripts/verify_site.py      정적 검증 (163페이지·링크·README 코드 스니펫·자산·대비·키 노출 0·이전 프레임 0·묶임 지수 범위)
scripts/test_playwright.py  브라우저 검증 (3턴·묶임 지수·답변 조립기·도전장·심화 50+·오류·모바일 390×844)
scripts/screenshots.py      v12 스크린샷 재생성 (docs/screenshots · downloads)
docs/screenshots/v12-*.png  v12 화면 캡처 14장
```

```bash
python3 scripts/build_site.py      # dist/ 빌드 (163 pages)
python3 scripts/verify_site.py     # 정적 검증 (96 checks)
python3 scripts/test_playwright.py # 브라우저 검증 (217 checks)
python3 scripts/screenshots.py     # v12 스크린샷 재생성
python3 -m http.server 8000 -d dist
```

## 이전 버전 기록 (v4 → v11)

- **v4** — 회사 선택 → 4문제 면접 퀴즈 → 면접 전날 요약 카드로 노선 전환. 난이도 상향 4지선다.
- **v5** — 「데이터로 찾은 면접 포인트」 · `localStorage` 「내 면접 준비함」 · 오답 복습 · 오류/로딩 상태.
- **v6** — AI 6곳 언급 분포 + 최근 4주 스파크라인 · WCAG AA 대비 · 모바일 2단 비교 막대.
- **v7** — 144개 브랜드 개별 정적 페이지(총 163 URL) · no-JS SSR 실측 요약 · 브랜드 페이지 자동 시작.
- **v8** — `.ics` 복습 일정 · A4 1장 치트시트 · 랜덤 질문 버튼 · 3분 리허설 코스.
- **v9** — 홈 첫 뷰포트 6카드 · 결과 3칸 실측 요약 · 오류·빈 상태 전용 핸들러.
- **v10** — 3턴 데이터 퀴즈 + 결과 카드 + `?challenge=` 도전장 + PNG 카드 + 선택 모드 「심화 50문제+ → 최종 모의면접 피드백」.
- **v11** — 표현을 면접 훈련·피드백 중심으로 재정리: 「면접 전날, 3분 실전 훈련」 3턴 → 「내 면접 피드백 리포트」 · 주제 칩 `언급 지표` · 피드백 카드 PNG · `.ics` · A4 치트시트.
- **v12** — **「면접 패스 (Interview Pass)」** 전면 리디자인(종이 톤 · 포레스트 그린 · 주홍 스탬프 · 티켓 스텁 카드 · 펀칭 노치 · 모노 일련번호) + **독자 계산 경쟁사 묶임 지수**(Jaccard, 141개 브랜드, 0~100% 검증) · 4주 흐름 성향 + **1분 답변 조립기**(3칩 → 3문장) + 수험표형 PNG 1080×1350 + 모바일 390×844 고정 하단 필·48px 터치 타깃.

## AI 도구 사용 고지

기획·회사 선정·3턴 구성·심화 50문제+의 방향·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했고, 코드 작성·빌드·테스트·UI 구성은 Pickle AI 어시스턴트의 도움을 받았습니다. 외부 코드·이미지·음악은 사용하지 않았습니다.

## 알려진 한계 / 다음 단계

- 심화 50문제+의 모든 문항은 캐시된 스냅샷(측정 주 2026-12-20)과 18개 프로필에서 자동 생성되므로, 스냅샷이 바뀌면 문항 ID 순서와 정답 수가 달라질 수 있습니다(저장된 답안은 같은 ID가 있을 때만 이어집니다).
- 경쟁사 묶임 지수는 4주 그래프의 답변 수 비율(Jaccard)이라 100%에 가까운 브랜드(예: KT × LG유플러스 100%)는 두 회사가 거의 항상 함께 불린다는 뜻입니다. 품질·순위 지표가 아닙니다.
- `GENRANK_API_KEY` Actions 시크릿 수동 등록은 선택 사항이며, 등록 전에는 `scripts/build_data.py`를 로컬에서 실행해 스냅샷을 갱신합니다.
- 시연 영상은 제출된 공개 YouTube 링크(`https://www.youtube.com/watch?v=KRg3mDh5N9g`)를 유지하며, 문구·디자인 이전 빌드 화면이 담겨 있습니다. v12 화면은 배포 URL과 커밋에서 확인할 수 있습니다.
