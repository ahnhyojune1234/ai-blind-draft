# 면접 패스 — 경쟁사 맞대결 1분 압박 면접관 (v15 · E-ink 인쇄지 UI)

## 화면 증거 (v15 · 실제 빌드 Playwright 캡처)

**v15 ① 첫 화면 (1280×800 데스크톱 · 2단 인쇄지 레이아웃)** — 왼쪽: D-day·지금 지원할 회사·두 CTA(경쟁사 맞대결 1분 압박 시작 / 1분 음성 답변 시작) / 오른쪽: 실측에서 처음 나온 사실 3건 + 맞대결 기록

![v15 홈 데스크톱](docs/screenshots/v15-home-desktop.png)

**v15 ② 첫 화면 (390×844 모바일)** — 이모지 0개, KPI 숫자 타일 격자 제거, 한 줄 훈련 장부(ledger)로 대체

![v15 홈 모바일](docs/screenshots/v15-home-mobile.png)

**v15 ③ 경쟁사 맞대결 실측 비교표 (390px 모바일)** — 항목마다 `우리 우위`/`경쟁사 우위` 표시, 오른쪽 `GenRank 원본 ↗` 링크, 아래 묶임 지수 계산식

![v15 경쟁사 맞대결 브리핑](docs/screenshots/v15-rival-brief-mobile.png)

**v15 ④ 실제 음성 답변 제출 후 즉시 채점 결과 (390px 모바일, 전체 스크롤)** — 고유 실측 키워드 적중 4/5 · 뻔한 답변 감점 −15 · 맞대결 꼬리질문 · 3문장 차별화 초안 · 다음 할 일 버튼

![v15 맞대결 채점 결과](docs/screenshots/v15-rival-result-mobile.png)

**v15 ⑤ 실측 발견 3건 근거 증명** — 각 수치 옆 계산식(1줄)과 `GenRank 원본 ↗` 직접 링크 (홈 화면에서 바로 보임)

![v15 실측 발견 근거](docs/screenshots/v15-discover-proof.png)

**v15 ⑥ 마이크 권한 거부(not-allowed) 오류 안내 + 같은 타이머 타이핑 60초 대체 입력** — 59.1초 카운트다운이 계속 흐르는 상태

![v15 오류 대체 입력](docs/screenshots/v15-error-fallback.png)

> **한 줄 정의** — 회사를 고르고 **`경쟁사 맞대결 1분 압박 시작`**을 누르면, GenRank 실측 데이터로 **가장 자주 함께 언급되는 경쟁사를 자동 매칭**해 두 회사의 실측 수치를 나란히 표로 비교하고, `"{회사} 지원자님, {경쟁사} 말고 꼭 {회사}여야 하는 이유를 60초 안에 말씀해 보세요."` 질문에 **60.0s 카운트다운 · Web Speech API(ko-KR 실시간 한국어 전사) · 타이핑 60초 대체 입력**으로 답하면 **내 회사 고유 실측 키워드 적중 vs 경쟁사에도 통하는 뻔한 답변 감점**으로 즉시 채점하고, **맞대결 꼬리질문 1개 · 3문장 차별화 초안 · 약점 질문 복습 리스트**로 이어집니다. 기존 **1분 음성 압박 면접관**(v14: 60초 음성 · 즉시 채점 · 3문장 개선 답변)도 나란히 유지합니다. 홈 화면에는 **144개 브랜드 전수 계산으로 처음 알게 된 사실 3건**이 계산식·`GenRank 원본 ↗`과 함께 바로 보입니다. **E-ink 인쇄지 미학**(`#F4F2EC` 종이 · `#E2E0D8` 평평한 면 · `#1F1F1D` 잉크 · `#D5D2C9` 헤어라인), **장식용 이모지 0개**, **대시보드형 숫자 타일 격자 제거**, **163개 정적 URL**, 빌드·브라우저 API 호출 0회.
>
> **공모전 작품명** — `면접 패스 — 경쟁사 맞대결 1분 압박 면접관` · GenRank.com 개발·영상 공모전 2027 개발 트랙 · 참가 번호 0249 · 안효준
>
> **라이브 서비스** — https://ahnhyojune1234.github.io/ai-blind-draft/ (GitHub Pages · v15 배포) · **저장소** — https://github.com/ahnhyojune1234/ai-blind-draft · **시연 영상** — https://www.youtube.com/watch?v=RjxCc6JBKBU (0:52, 공개 · v14 음성 면접 흐름. v15에서 바뀐 점은 아래에 솔직히 적었습니다)
>
> **v15에서 바뀐 점과 시연 영상의 차이** — 시연 영상은 v14 음성 면접 흐름을 담고 있고, v15에서는 ① 「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 1분 압박 모드 ② 홈 화면 실측 발견 3건 + 계산식 ③ 이모지·숫자 타일을 없앤 E-ink 인쇄지 UI ④ README 화면 증거 5장 + 오류 대체 입력 캡처를 추가했습니다. 위 스크린샷이 v15 실제 화면입니다.
>
> **실행 방법** — `python3 -m http.server 8000 -d dist` (빌드 `python3 scripts/build_site.py` · 정적 검증 `python3 scripts/verify_site.py` · 브라우저 검증 `python3 scripts/test_playwright.py` · v15 스크린샷 `python3 scripts/screenshots_v15.py`)
>
> **실제 호출 API 경로 9개** (`scripts/build_data.py`, 모두 GET, 키는 환경변수만) — `/api/v2/runs` · `/api/v2/methodology` · `/api/v2/models` · `/api/v2/categories` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/history` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/graph` · `/api/v2/categories/{key}/questions` (문서 https://www.genrank.com/api/v2/docs.md)
>
> **데이터·주간 갱신** — 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** · `.github/workflows/weekly-snapshot.yml` **매주 월요일 03:00 KST** 자동 갱신 · 빌드·브라우저 API 호출 0회

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | v15는 **「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 1분 압박 모드**와 **홈 화면 실측 발견 3건**, **E-ink 인쇄지 UI 체질 개선**을 한 번에 넣은 도약입니다. 경쟁사는 실측 4주 동반 언급 그래프의 1위(`co_top`)로 자동 매칭되고(3개 브랜드는 같은 주제 8곳 중 6개 모델 언급률이 가장 비슷한 회사로 대체), 두 회사의 순위·점수 / 4주 흐름 / 강세 AI 모델 / 단독 언급 답변 / 묶임 지수 / 6개 AI 전체 언급률을 **실측 비교표**로 나란히 보여 줍니다. 60초 음성·타이핑 답변 → **고유 실측 키워드 적중(최대 55) + 차별화 화법(20) + 말하기 습관(25) − 뻔한 답변 감점(최대 −20) − 군더더기(최대 −10)** 즉시 채점 → 꼬리질문 + 3문장 차별화 초안 → 약점 질문 복습 리스트. |
| **해결하는 문제** | 면접에서 실제로 가장 자주 나오는 질문은 “왜 우리 회사예요?”입니다. 그런데 막상 답해 보면 “업계 1위”, “복지가 좋은 회사”, “열심히 하겠습니다” 같은 **경쟁사에도 그대로 통하는 뻔한 답**이 나옵니다. v15는 내 회사만의 실측 수치(예: SK하이닉스 1위·160.1점·단독 11답변·구글 AI 개요 11/24)를 넣은 답인지, 경쟁사에도 통하는 상투 표현인지 **그 자리에서 즉시 감점과 함께** 보여 주고, 빠진 근거를 **맞대결 꼬리질문**으로 한 번 더 말하게 만듭니다. |
| **GenRank 데이터의 새 쓰임** | 캐시된 `snapshot.json`의 6개 모델별 `surfaces`(언급/시도), `co_top.lock`(4주 Jaccard 묶임 지수), `momentum`, `graph_answers`, `top_surface`를 **경쟁사 자동 매칭 · 실측 비교표 6행 · 고유 키워드 10종 · 뻔한 답변 감점 9종 · 단독 언급(전체 답변 − 함께 답변)**으로 바꿉니다. 새 API 호출 **0회**. |
| **홈 실측 발견 3건** | ① 스포애니 — 6개 AI 중 5곳 1위인데 네이버 AI탭 4위(6.2%) · 언급률 차이 **68.8%p** = Gemini 24/32(75.0%) − 네이버 AI탭 2/32(6.2%) ② KT ↔ LG유플러스 — 4주 103답변 전부 함께 등장, 단독 0답변 · Jaccard **100.0%** = 103 ÷ 합집합 103 (103 + 103 − 103) ③ 컴포즈커피 — 카페 및 베이커리 1위 194.1점 vs 커피 7위 44.4점 · **4.4배** · 순위 6계단 차 |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{slug}/index.html`, ASCII 슬러그). `sitemap.xml` 163개 URL. |
| **라이브 서비스** | https://ahnhyojune1234.github.io/ai-blind-draft/ (v15 배포) · 시연 영상 https://www.youtube.com/watch?v=RjxCc6JBKBU |
| **v15 새 파일** | `docs/screenshots/v15-*.png` 9장 · `scripts/screenshots_v15.py` · `downloads/v15-*.png` (작업 폴더 배포용 사본) |
| **검증** | `scripts/verify_site.py` **148/148** · `scripts/test_playwright.py` **354/354** · API 키 노출 0건 · 금지 문구 0건 · API 키 노출 0건 · 앱 UI 이모지 0개 · 163 페이지 고유 title/description/canonical · WCAG AA 대비 · Web Speech API 가짜 인식기로 실시간 전사·오류 대체 입력 실증 |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터입니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v15 핵심 — 무엇이 달라졌나

### 1) 「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 1분 압박 모드

- **경쟁사 자동 매칭** — `co_top`(4주 그래프에서 가장 많이 함께 언급된 회사)을 그대로 씁니다. 동반 언급 1위 기록이 없는 3개 브랜드(갤럭시탭 S10 FE · 샐러디 · 탕화쿵푸마라탕)는 같은 주제 8곳 중 **6개 모델 언급률 프로필이 가장 가까운 회사**(유클리드 거리)로 대체하고, 표 아래에 “동반 언급 1위 기록이 없어 자동 매칭”이라고 밝힙니다.
- **질문** — `SK하이닉스 지원자님, Samsung Electronics 말고 꼭 SK하이닉스여야 하는 이유를 60초 안에 말씀해 보세요.` (지원 회사가 바뀌면 그 회사와 자동 매칭된 경쟁사로 다시 만듭니다.)
- **실측 비교표 6행** — 각 행 오른쪽에 `GenRank 원본 ↗` 직접 링크, 각 회사 셀에 `우리 우위` / `경쟁사 우위` / `동일` / `공통` 표시.
  1. 이번 주 순위·점수 (SK하이닉스 1위 · 160.1점 vs Samsung Electronics 3위 · 127.1점 → 우리 우위)
  2. 최근 4주 점수 흐름 (안정형 +3.4% vs 급상승형 +35.1% → 경쟁사 우위)
  3. 강세 AI 모델 (구글 AI 개요 11/24 (45.8%) vs 13/24 (54.2%) → 경쟁사 우위)
  4. 단독 언급 답변 4주 (11답변 단독 vs 13답변 단독 → 경쟁사 우위 · 전체 답변 − 함께 언급)
  5. 함께 언급 · 묶임 지수 (39/63답변 · 61.9% → 공통)
  6. 6개 AI 전체 언급률 (46/144 (31.9%) vs 48/144 (33.3%) → 경쟁사 우위)
- **실측 차별 포인트** — 질문 아래 한 줄 `기억할 내 회사 수치 — 1위 · 160.1점 · 최근 4주 +3.4% 안정형 · 구글 AI 개요 11/24 (45.8%) · 단독 11답변 (묶임 39/63답변 · 61.9%)`.
- **즉시 채점** — `내 회사 고유 실측 키워드 적중` 5행(회사명 8 · 순위·점수 12 · 4주 흐름 10 · 강세 모델 10 · 단독 언급·묶임 15 = 최대 55) 각각 `말함 ✓ / 빠짐 ✗` + 실측 근거 + `GenRank 원본 ↗`, 그리고 `뻔한 답변 감점` 목록.
- **뻔한 답변 감점** — 경쟁사에도 그대로 통하는 표현을 잡습니다: `업계 1위` · `세계·국내 1위` · `시장 1위` · `압도적·독보적` · `대기업` · `좋은 회사` · `복지가 좋다` · `안정적인 회사` · `성장하는 회사` + 추상 빈말(`열심히 하겠습니다` 등 9종). 1개당 −5, 최대 −15. 경쟁사 이름만 대고 내 회사 실측 키워드가 0개면 `경쟁사 실측만 인용` −5.
- **맞대결 꼬리질문 1개** — 빠진 근거를 `단독 언급·묶임 → 강세 모델 → 4주 흐름 → 순위·점수 → 회사명` 순으로 짚고, 비교 표현이 없으면 “말고·달리·반면” 문장을 요구합니다.
- **3문장 차별화 초안** — ① 이번 주 순위·점수·4주 흐름 ② 경쟁사와 함께 언급 39건(61.9%)이지만 달리 강세 모델 11/24(45.8%)·단독 11답변 ③ 그래서 경쟁사가 아니라 이 회사의 강점을 업무에 연결.
- **다음 할 일** — `같은 맞대결 60초 다시 도전`(primary) · `1분 음성 답변으로 이어서` · `약점 질문에 저장` · `차별화 초안 복사` · `홈으로`.
- **localStorage 기록** — `store.rival.attempts`(최대 40회)와 `store.rival.weak`(약점 질문 최대 20개). 홈 하단 `맞대결 연습 기록 · 약점 질문`에 `맞대결 연습 N회 · 최고 XX점 · 약점 질문 M개 · 기록한 날 D일`을 조용히 표시하고, 약점 질문마다 `이 질문 다시 도전 →` 버튼을 둡니다. 점수 70점 미만이거나 실측 근거가 2종 미만이거나 비교 표현이 없으면 약점으로 남고, 70점 이상 + 근거 2종 이상 + 비교 표현이면 목록에서 빠집니다.

### 2) 홈 화면에 바로 보이는 실측 발견 3건 (전부 실제 데이터로 프로그램 계산 · 허구 0)

| # | 발견 | 수치 | 계산식 (화면 표시와 동일) | 원본 |
| --- | --- | --- | --- | --- |
| 01 | 모델 편차 최대 · 스포애니 (헬스장 1위 277.8점) | **68.8%p** | `68.8%p = Gemini 24/32 (75.0%) − 네이버 AI탭 2/32 (6.2%) · 헬스장 1위` — 6개 AI 중 5곳 1위, 네이버 AI탭에서만 4위 | `genrank.com/ko-kr/e/스포애니` + `/c/services-fitness-gyms` |
| 02 | 완전 동반 쌍 · KT ↔ LG유플러스 (이동통신) | **100.0%** | `100.0% = 함께 언급 103 ÷ 합집합 103 (103 + 103 − 103) · 중앙값 94.7% 대비 +5.3%p` — 단독 언급 103 − 103 = 0답변 | `genrank.com/ko-kr/e/kt` + `/e/lg-u` |
| 03 | 같은 회사, 다른 주제 · 컴포즈커피 | **4.4배** | `4.4배 = 194.1점 ÷ 44.4점 · 순위 차 1위 ↔ 7위 = 6계단` — 카페 및 베이커리 1위 vs 커피 7위 | `genrank.com/ko-kr/e/컴포즈커피` + `/c/places-cafes` + `/c/products-food-coffee` |

각 항목 옆에 `GenRank 원본 ↗` 링크가 항목별로 최소 2개(총 7개) 붙어 있고, 구현은 `scripts/build_site.py`의 `compute_v15_discoveries()`(L611)가 전수 계산합니다. 같은 계산을 `scripts/verify_site.py`의 `check_v15_discoveries()`가 독립적으로 다시 계산해 발표 수치가 실제 argmax/최댓값인지 검증합니다. (model_gap · co_lock · topic_gap의 `score_ratio` 포함)

```python
# scripts/build_site.py — def compute_v15_discoveries() (L611)
def _surface_rate(brand: dict, model_id: str):
    for s in brand.get("surfaces") or []:
        if s.get("model_id") == model_id and s.get("trials"):
            return s["mentions"] / s["trials"]
    return None

# 01 모델 편차 최대 — 144개 브랜드 × 6개 모델 언급률의 최대−최소
hi_mid, hi_rate = max(rates, key=lambda x: (x[1], labels[x[0]]))
lo_mid, lo_rate = min(rates, key=lambda x: (x[1], labels[x[0]]))
gap = round((hi_rate - lo_rate) * 100.0, 1)
key = (gap, b.get("mentions_total", 0), -b["rank"], b["name"])

# 02 완전 동반 쌍 — Jaccard 최댓값(동률은 함께 언급 수 → 합집합 → 순위 → 이름)
key = (lk["pct"], lk["shared"], lk["union"], -b["rank"], b["name"])

# 03 같은 회사, 다른 주제 — 주제 2곳에 모두 나오는 브랜드의 순위 차 → 점수비
ratio = hi_score / lo_score
key = (rd, round(ratio, 2), name)
```

### 3) 디자인 체질 개선 — E-ink 인쇄지 미학 (이모지 0개 · 숫자 타일 격자 제거)

- **장식용 이모지 제거** — v14의 마이크 그림 문자 이모지를 홈 CTA · 회사 목록 144행 · 발견 탭 · 내 기록 탭 · README에서 전부 제거했습니다. 앱 UI(`index.html` · `src/app.js`)의 장식용 이모지는 **0개**이며, `✓ / ✗` 같은 기능 기호만 남겼습니다.
- **숫자 타일 격자 제거** — 홈의 3타일(`연속 훈련일 / 실전 답변 수 / 평균 키워드 적중`)을 **한 줄 인쇄 장부**(`#home-ledger`: `연속 훈련일 1일 · 실전 답변 0회 · 평균 키워드 적중 0%`)로 바꿨습니다. 결과 리포트의 `말하기 습관 분석`도 2×2 타일에서 **헤어라인 구분선 목록**(라벨 / 값 / 태그 / 한 줄 설명)으로 바꿨습니다.
- **데스크톱 2단 인쇄지 레이아웃 (≥900px)** — 왼쪽 380px: D-day·훈련 장부·지원 회사·두 CTA / 오른쪽: 실측 발견 3건·맞대결 기록. 1280×800 첫 화면에 모두 들어가고 `#tabbar`와 겹치지 않습니다.
- **모바일 390px** — 가로 넘침 0, 두 CTA가 첫 화면 안에 들어오며(상단 y≈491px, 50px 터치 영역), 경쟁사 비교표는 4열 고정 레이아웃으로 390px에서도 잘리지 않습니다.
- **E-ink 토큰** — `#F4F2EC` 종이 · `#E2E0D8` 평평한 면 · `#1F1F1D` 잉크 · `#52514C` 보조 잉크 · `#66655F` 흐린 글자 · `#D5D2C9` 헤어라인. 파랑·보라·그라데이션·그림자 0, 로고 이미지 복제 0.
- **접근성** — WCAG AA ≥ 4.5:1 텍스트 대비 14쌍 검증, 두 CTA·입력·탭 44~52px 터치 영역.

### 4) 오류·무응답 처리와 대체 입력 (화면 증거 ⑥)

- 음성 인식이 **지원되지 않으면**(`unsupported`) 즉시 같은 타이머의 **타이핑 60초 모드**로 전환합니다.
- **마이크 권한 거부**(`not-allowed` / `service-not-allowed`) → 안내 문구 + `마이크 다시 켜기` 버튼 + 타이핑 전환, 타이머는 계속 흐릅니다(v15-error-fallback.png에서 59.1초 카운트다운과 입력창 확인).
- `no-speech` → 다시 말하라는 안내 + `타이핑 60초 모드로 전환` 버튼, `network` / `audio-capture` / `language-not-supported` → 자동으로 타이핑 모드.
- 타이머는 어느 경우에도 멈추지 않으며, 0초가 되면 자동 채점합니다.
- 이 처리는 **맞대결 모드와 1분 음성 모드가 같은 세션 코드**를 씁니다(`startVoiceSession(..., { rival: true })`).

## 채점 공식 (0–100 · 전부 기기 안에서 계산 · 새 API 호출 0회)

### v15 경쟁사 맞대결 — 맞대결 준비도

```
맞대결 준비도 = clamp(0, 100,
    내 회사 고유 실측 키워드 (최대 55) = 회사명 8 + 순위·점수 12 + 4주 흐름 10 + 강세 모델 10 + 단독 언급·묶임 15
  + 차별화 화법 (최대 20)             = 비교 표현(말고/달리/반면/차이/차별/비해/대비/비교) 10 + 실측 키워드 2종 이상 & 120자 이상 10
  + 말하기 습관 (최대 25)             = 말 빠르기(240–320자/분) 15 + 시간 활용(25초 이상) 10
  − 뻔한 답변 감점 (최대 −20)         = 상투 표현·추상 빈말 1개당 −5 (최대 −15) + 경쟁사 실측만 인용 −5
  − 군더더기 (최대 −10)               = min(10, 군더더기 개수)
)
```

- **등급** = 85+ `맞대결 압승` · 70+ `차별화 통함` · 55+ `한 가지 더 말하면 통함` · 40+ `근거 보강 필요` · 그 아래 `처음부터 다시`.
- **키워드 토큰** — ① 회사명(별칭 포함) ② `N위` · `160.1점` · `160.1` ③ 4주 라벨(`안정형`)과 `+3.4%` ④ 강세 모델 라벨·`11/24`·`45.8%` ⑤ `단독`·`11답변`·`39답변`·`61.9%`·`묶임`. 발화문을 공백 제거·소문자로 정규화해 토큰 포함 여부로 판정합니다.
- **뻔한 답변** — `RIVAL_GENERIC` 9종(업계 1위 · 세계·국내 1위 · 시장 1위 · 압도적·독보적 · 대기업 · 좋은 회사 · 복지가 좋다 · 안정적인 회사 · 성장하는 회사)과 추상 빈말 9종을 함께 셉니다.
- **v15 검증 예시** — 예시 답변(`buildRivalSampleAnswer`)은 5/5 키워드 적중으로 **90점 · 맞대결 압승**, `업계 1위`·`복지가 좋다`·`좋은 회사`가 들어간 실제 음성 답변은 4/5 적중이지만 뻔한 답변 감점 −15로 **75점 · 차별화 통함**이 나옵니다.

```javascript
// src/app.js — function analyzeRivalSpeech() 핵심 (L3219, 채점식 L3260 부근) · function detectRivalGeneric() (L3212)
var contrast = RIVAL_CONTRAST_RE.test(raw);
var contrastPts = contrast ? 10 : 0;
var evidencePts = (ownEvidenceHits >= 2 && chars >= 120) ? 10 : 0;
var timePts = Math.round(Math.min(1, sec / 25) * 10);
var generic = detectRivalGeneric(raw);
var genericPenalty = Math.min(15, generic.length * 5);
var rivalOnly = rivalMentioned && ownEvidenceHits === 0;
var rivalOnlyPenalty = rivalOnly ? 5 : 0;
var fillers = countFillers(raw);
var fillerPenalty = Math.min(10, fillerCount);
var score = Math.max(0, Math.min(100, kwPts + contrastPts + evidencePts + spmPts + timePts - genericPenalty - rivalOnlyPenalty - fillerPenalty));
var verdict = score >= 85 ? '맞대결 압승' : score >= 70 ? '차별화 통함' : score >= 55 ? '한 가지 더 말하면 통함' : score >= 40 ? '근거 보강 필요' : '처음부터 다시';
```

```javascript
// src/app.js — function rivalCompareRows() 실측 비교표 6행 (L3031) · Python SSR rival_compare_rows() (scripts/build_site.py L1498)와 동일 규칙
if (rb) w = t1.rate > t2.rate ? 'mine' : (t1.rate < t2.rate ? 'rival' : 'tie');
rows.push({ key: 'top_model', label: '강세 AI 모델 (최다 언급률)', mine: t1.text, theirs: t2.text, winner: w, link: brand.gr_url });
```

### v14 1분 음성 압박 면접관 (그대로 유지)

```
종합 준비도 = clamp(0, 100,
    키워드 적중     (최대 60)  = 회사명 10 + 경쟁사 비교 20 + 주제·도메인 15 + 실측 지표 15
  + 말 빠르기 SPM   (최대 15)  = 240–320자/분 안정적 15 · 180–240 / 320–380 10 · 120–180 / 380–450 5
  + 시간 활용       (최대 10)  = round(min(1, 발화 초 / 25) × 10)
  + 답변 분량       (최대 15)  = round(min(1, 공백 제외 글자 수 / 120) × 15)
  − 군더더기        (최대 −10) = min(10, 군더더기 개수)
  − 추상 빈말       (최대 −10) = min(10, 빈말 종류 × 5)
)
```

- **말 빠르기(SPM)** = `공백 제외 글자 수 ÷ 발화 초 × 60` (자/분).
- **군더더기** = `음 · 어 · 그 · 약간 · 좀 · 그냥 · 이제 · 뭐지 · 진짜 · 되게`(한 글자는 낱말 경계에서만). **추상 빈말** = `열심히 하겠습니다 · 최선을 다하겠습니다 · 성실하게 · 배우는 자세 · 기여하고 싶습니다 · 누구보다 · 책임감 있게 · 어떤 일이든 · 열정을 가지고`.

```javascript
// src/app.js — function analyzeSpeech() / function countFillers() / function detectCliches() (L2135~L2255)
if (chars < 10) { spmLabel = '답변 부족'; spmPts = 0; }
else if (spm >= 240 && spm <= 320) { spmLabel = '안정적'; spmPts = 15; }
var fillerPenalty = Math.min(10, fillerCount);
var clichePenalty = Math.min(10, cliches.length * 5);
var score = Math.max(0, Math.min(100, kwPts + spmPts + timePts + lenPts - fillerPenalty - clichePenalty));
```

## 오류·무응답 처리 코드 (파일 경로·라인 번호)

| 처리 | 위치 | 동작 |
| --- | --- | --- |
| `voiceStartRecognition()` | `src/app.js` L2397 | `ko-KR` · `interimResults = true` · `continuous = true`, `onresult` 실시간 전사, `onend` 3회까지 자동 재시작 |
| `voiceHandleSpeechError(code)` | `src/app.js` L2438 | `not-allowed`/`service-not-allowed` → 타이핑 전환+안내 / `network`·`audio-capture`·`language-not-supported` → 타이핑 전환 / `no-speech` → 안내+전환 버튼 |
| `switchVoiceToType(reason)` | `src/app.js` L2461 | 같은 타이머 유지, 트랜스크립트/마이크 숨김, `#voice-textarea` 표시·포커스, 이유별 한국어 안내 |
| `voiceShowError(code, msg, …)` | `src/app.js` L2306 | `#voice-error` 박스 + `타이핑 60초 모드로 전환` / `마이크 다시 켜기` 버튼 |
| `voiceSkipTo(remainSec)` | `src/app.js` L2520 부근 | 0초 자동 채점(`finishVoiceSession('timeout')`) 경로 |
| `fetchJsonWithTimeout()` | `src/app.js` L6308 | 8초 `AbortController` 타임아웃 · HTTP 오류 코드 · `다시 시도` |
| `showLoadingNotice()` | `src/app.js` L6461 | 스냅샷 지연 시 스켈레톤(`snapshot-loading` · `skel__bar`) |
| `showSnapshotFailureNotice()` | `src/app.js` L6490 | 오프라인 안내 배너(`notice--offline`) |
| `showStorageDisabledPanel()` | `src/app.js` L6506 | localStorage 차단 시 `statepanel--error` 안내 |
| `showCompanyNotFoundPanel()` · `showCompanyLoadingPanel()` · `showEmptyRivalsBlock()` · `showSnapshotFormatErrorNotice()` | `src/app.js` | 없는 회사·로딩·경쟁사 없음·형식 오류 안내 |

```javascript
// src/app.js L2397 — function voiceStartRecognition()
function voiceStartRecognition() {
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return false;
  try {
    var rec = new SR();
    rec.lang = 'ko-KR'; rec.interimResults = true; rec.continuous = true; rec.maxAlternatives = 1;
    voiceState.recognition = rec; voiceState.recActive = true; voiceState.hadError = false;
    rec.onerror = function (ev) { voiceHandleSpeechError((ev && ev.error) || 'unknown'); };
    rec.start();
    return true;
  } catch (e) { return false; }
}
```

```javascript
// src/app.js L2438 — function voiceHandleSpeechError(code)
function voiceHandleSpeechError(code) {
  if (!voiceState.active || voiceState.finished) return;
  var status = $('#voice-mic-status');
  if (code === 'aborted') return;
  if (code === 'not-allowed' || code === 'service-not-allowed') {
    voiceState.hadError = true;
    if (status) status.textContent = '마이크 권한이 필요해요';
    switchVoiceToType('mic-denied');
    return;
  }
  if (code === 'network' || code === 'audio-capture' || code === 'language-not-supported') {
    voiceState.hadError = true;
    if (status) status.textContent = '음성 인식을 계속할 수 없어요';
    switchVoiceToType(code);
    return;
  }
  if (code === 'no-speech') {
    voiceState.hadError = false;
    voiceShowError('no-speech', '아직 말소리가 잡히지 않았어요. 마이크에 조금 더 가까이 대고 다시 말해 보세요. 계속 안 되면 같은 타이머로 타이핑 60초 모드로 이어가세요.', '타이핑 60초 모드로 전환', false);
    return;
  }
  voiceShowError(code, '음성 인식 중 오류가 났어요(' + code + '). 같은 타이머로 타이핑 60초 모드를 이어서 하세요.', '타이핑 60초 모드로 전환', false);
}
```

```javascript
// src/app.js L2461 — function switchVoiceToType(reason)
function switchVoiceToType(reason) {
  if (!voiceState.active || voiceState.finished) return;
  voiceState.mode = 'type';
  stopVoiceMeter();
  var tag = $('#voice-mode-tag');
  if (tag) tag.textContent = voiceModePrefix() + ' · 타이핑 60초 모드';
  var mic = $('#voice-mic'); if (mic) mic.hidden = true;
  var tr = $('#voice-transcript'); if (tr) tr.hidden = true;
  var ta = $('#voice-textarea');
  if (ta) {
    ta.hidden = false;
    if (!ta.value) ta.value = (voiceState.finalText || '') + (voiceState.interimText || '');
    try { ta.focus(); } catch (e) {}
  }
  var msgs = {
    'unsupported': '이 브라우저는 음성 인식(Web Speech API)을 지원하지 않아요. 같은 60초 타이머로 이어지는 타이핑 60초 모드로 전환했어요. 예시 답변을 바로 채점해 볼 수도 있어요.',
    'mic-denied': '마이크 권한이 거부됐어요. 브라우저 주소창의 마이크 권한을 허용한 뒤 ‘마이크 다시 켜기’를 누르거나, 지금 바로 이어서 타이핑 60초 모드로 연습하세요. 타이머는 계속 흐릅니다.',
    'network': '음성 인식 서버에 연결하지 못했어요(오프라인·방화벽). 같은 타이머로 타이핑 60초 모드를 이어서 하세요.',
    'audio-capture': '마이크 장치를 찾지 못했어요. 같은 타이머로 타이핑 60초 모드를 이어서 하세요.',
    'language-not-supported': '한국어 음성 인식을 지원하지 않는 브라우저예요. 같은 타이머로 타이핑 60초 모드를 이어서 하세요.',
    'user': ''
  };
  var msg = msgs[reason] !== undefined ? msgs[reason] : '음성 인식을 쓸 수 없어 타이핑 60초 모드로 전환했어요.';
  if (msg) voiceShowError(reason, msg, '', reason !== 'user');
  else hideVoiceError();
  voiceUpdateStats();
}
```

```javascript
// src/app.js L6308 — function fetchJsonWithTimeout(url, ms)
function fetchJsonWithTimeout(url, ms) {
  return new Promise(function (resolve, reject) {
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); reject({ code: 'timeout' }); }, ms);
    fetch(url, { signal: ctrl.signal, cache: 'no-store' }).then(function (res) {
      if (!res.ok) { clearTimeout(timer); reject({ code: 'http', status: res.status }); return; }
      return res.json();
    }).then(function (data) { clearTimeout(timer); resolve(data); })
      .catch(function (err) { clearTimeout(timer); reject(err && err.code ? err : { code: 'network' }); });
  });
}
var FETCH_TIMEOUT_MS = 8000;
// function showLoadingNotice() → .snapshot-loading + .skel__bar
// function showSnapshotFailureNotice() → .notice--offline + 다시 시도
// function showStorageDisabledPanel() → .statepanel--error
```

## v15 화면 갤러리 (실제 빌드 캡처)

| 화면 | 파일 |
| --- | --- |
| 첫 화면 1280×800 | `docs/screenshots/v15-home-desktop.png` |
| 첫 화면 390×844 | `docs/screenshots/v15-home-mobile.png` |
| 맞대결 브리핑 390px | `docs/screenshots/v15-rival-brief-mobile.png` |
| 맞대결 브리핑 1280px | `docs/screenshots/v15-rival-brief-desktop.png` |
| 맞대결 60초 음성 진행 390px | `docs/screenshots/v15-rival-voice-mobile.png` |
| 맞대결 채점 결과 390px (전체) | `docs/screenshots/v15-rival-result-mobile.png` |
| 실측 발견 3건 근거 | `docs/screenshots/v15-discover-proof.png` |
| 오류 대체 입력 (not-allowed) | `docs/screenshots/v15-error-fallback.png` |
| 맞대결 기록·약점 질문 (홈) | `docs/screenshots/v15-home-rival-log-mobile.png` |

**v14 화면 갤러리 (유지)** — `docs/screenshots/v14-home-desktop.png` · `docs/screenshots/v14-home-mobile.png` · `docs/screenshots/v14-voice-active-mobile.png` · `docs/screenshots/v14-feedback-mobile.png` · `docs/screenshots/v14-feedback-desktop.png` · `docs/screenshots/v14-card-1080x1350.png` · `docs/screenshots/v14-companies-mobile.png` · `docs/screenshots/v14-discoveries-mobile.png` · `docs/screenshots/v14-records-mobile.png` · `docs/screenshots/v14-brand-sk-hynix-noscript.png` · `docs/screenshots/v14-error-state.png` · `docs/screenshots/v14-loading-state.png` · 실제 `.ics` 샘플 `downloads/v14-sample-milestones.ics` (4 VEVENT · RFC 5545 CRLF ≤75 octets)

## 화면 구조 (4탭 E-ink 리더 · 홈 · 회사 · 발견 · 내 기록)

홈 화면 `#view-home`에는 위 실측 발견 3건과 하단 `맞대결 연습 기록 · 약점 질문`(`#home-rival-log`)이 함께 있고, 고정 하단 `tabbar` 4탭으로 `홈 · 회사 · 발견 · 내 기록`을 오갑니다.

- **홈** — 상태 바(`면접 준비 · 2026-W52`) · 한 줄 제목 `경쟁사 맞대결 1분 압박 면접관` · 큰 `D-day`(인라인 면접일 선택) · 훈련 장부 1줄 · `지금 지원할 회사`(모노그램 · 회사명 · `GenRank 실측` 1줄 · `GenRank 원본 ↗`) · **두 CTA** `경쟁사 맞대결 1분 압박 시작`(primary) / `1분 음성 답변 시작`(outline) · 보조 `키보드로 60초 연습` / `예시 답변으로 채점 미리보기` · 오른쪽(모바일은 아래)에 **실측에서 처음 나온 사실 3** + **맞대결 기록·약점 질문**. 데스크톱은 2단 인쇄지 레이아웃.
- **회사** — 검색 + 18개 주제 필터 + **144개** 브랜드 목록. 줄마다 `1분 음성`(그 회사 60초 세션) · `GenRank 원본 ↗`. 회사 이름을 누르면 3턴 훈련(기존 경로 유지), 아래에 18개 주제 페이지 링크.
- **발견** — v13 계산 발견 3카드(치지직 82.5% +43.1%p · 애니타임 피트니스 28.7% -18.9%p · Microsoft Copilot +571.0% vs ChatGPT +4.5%) + 포지션 매트릭스. 카드마다 `이 수치로 1분 답변 연습하기 →` · `GenRank 원본 ↗`.
- **내 기록** — 면접 D-day 4단계(`D-7 · D-3 · D-1 · 당일`) + 4 VEVENT `.ics`, 저장한 1분 답변 초안, 최근 1분 음성 답변 기록, A4 1장 치트시트 인쇄, 1080×1350 결과 카드 PNG.
- **다른 화면** — 3턴 실전 훈련(`?challenge=` 친구 도전장), **심화 50문제+ → 최종 모의면접 피드백**(10문항 이상, `GenRank 실측` / `공개 정보 기반` 배지, localStorage 이어 풀기), 1080×1350 **결과 카드** PNG, 카테고리 18페이지, 브랜드 144페이지(SSR 사실 카드 + 경쟁사 묶임 지수 + 포지션 매트릭스 + `GenRank 원본 ↗`), 404.

## 이전 버전 요약 (v13 → v14 → v15)

- **v13** — E-ink 4탭 껍데기, 3턴 훈련·1분 답변 조립기·심화 50문제+, 경쟁사 묶임 지수(Jaccard 4주) 계산, 교차 브랜드 발견 3건.
- **v14** — 1분 음성 압박 면접관: Web Speech API(`ko-KR` · `interimResults` · `continuous`) 60.0s 카운트다운 · 진행 바 · 마이크 레벨 · 실시간 전사 · 조기 종료/자동 채점 · 키워드 적중표 · 말 빠르기(자/분) · 군더더기 · 추상 빈말 · 꼬리질문 · 3문장 개선 답변 · 결과 카드 PNG 1080×1350 · 복습 일정 `.ics`.
- **v15** — 경쟁사 맞대결 1분 압박 + 홈 실측 발견 3건 + E-ink 인쇄지 UI(이모지 0 · 타일 0) + 맞대결 기록·약점 질문 + README 화면 증거.
- **v13 발견 수치 (재검증됨)** — 치지직 82.5% (+43.1%p, SOOP) · 애니타임 피트니스 28.7% (-18.9%p) · Microsoft Copilot +571.0% (변동폭 152.7%, 9.1 → 61.0 vs ChatGPT +4.5%) — ``def compute_discoveries()`(L528)가 144개 브랜드에서 자동 계산하고 발견 탭에 표시합니다.
- **경쟁사 묶임 지수 계산** — 4주 그래프에서 `union = self_a + rival_a - shared`, `pct = round(shared / union * 100.0, 1)` (Jaccard). 한 주 언급 수 `mentions_total`은 창이 달라 분모로 쓰지 않으며 100%를 넘지 않습니다. 동반 언급이 50% 이상이면 `비교 집중형`, 미만이면 `독립 인지도형`, 기록 없으면 `기록 없음`, 4주 점수 변동이 `change >= 20.0`%면 `변동형`·상승이면 `급상승형`.

## 폴더·빌드·검증

```
projects/ai-blind-draft/
  data/snapshot.json               # 2026-12-20 측정 주 실측 스냅샷(0 API 호출 빌드)
  src/app.js · src/styles.css · src/company_profiles.json
  scripts/build_site.py            # compute_v15_discoveries (L611) · rival_compare_rows (L1498) · home_findings_html (L1615)
  scripts/verify_site.py           # 정적 검증 + v15 발견 독립 재계산
  scripts/test_playwright.py       # 데스크톱·모바일·가짜 SpeechRecognition·가짜 음성 오류·맞대결 흐름
  scripts/screenshots_v15.py       # v15 스크린샷 9장 재생성 (Playwright)
  docs/screenshots/v15-*.png       # README 최상단 임베드 화면 증거
  dist/                            # 163 HTML · 18 OG · sitemap · robots · 404 · favicon
```

- **빌드** `python3 scripts/build_site.py` → `dist/` 209파일 · 163 HTML · 새 API 호출 0회.
- **정적 검증** `python3 scripts/verify_site.py` → **148/148** (금지 문구 0 · API 키 노출 0 · 이모지 0 · 163페이지 메타·내부 링크·OG·sitemap·404 · WCAG AA · 발견 3건 독립 재계산).
- **브라우저 검증** `python3 scripts/test_playwright.py` → **354/354** (1280×800 · 390×844 넘침 0, v15 맞대결 브리핑·표·음성 채점·타이핑 대체·오류 안내·약점 질문·로컬 저장·뒤로가기·재도전).
- **CI 동일 조건** — `data/raw/`를 제외해도 빌드·검증 동일(스냅샷은 커밋됨). `scripts/verify_site.py`는 `downloads/`가 없는 CI 체크아웃에서도 통과합니다.
- **모바일 CSS 발췌** (`src/styles.css` v15)

```css
@media (max-width: 599px) {
  .eledger { font-size: 12px; }
  .efocus__ctas { margin-top: 16px; }
  .efocus__cta { min-height: 50px; }
  .rcmp thead th:first-child { width: 20%; }
  .rcmp thead th.rcmp__src { width: 17%; }
  .vrep-actions__grid { grid-template-columns: 1fr; }
  .vrep-actions__grid .btn { min-height: 48px; }
  .kw { grid-template-columns: 62px 1fr; }
  .vhabit { grid-template-columns: 78px minmax(0, 1fr) auto; column-gap: 8px; }
  .rweak { grid-template-columns: 1fr; }
}
.voice, .vreport { display: block; max-width: 620px; margin: 0 auto; padding-bottom: 40px; }
.tabbar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 80; }
.tabbar__btn.is-active::before { content: ""; position: absolute; top: 0; left: 24%; right: 24%; height: 2px; border-radius: 2px; background: var(--ink); }
.company-row { display: grid; grid-template-columns: 40px minmax(0, 1fr) 14px; align-items: center; gap: 12px; width: 100%; padding: 10px 4px; min-height: 60px; }
body[data-page="index"] .wrap.ewrap { max-width: 620px; padding: 14px 22px calc(var(--tabbar-h) + 30px + env(safe-area-inset-bottom, 0px)); }
@media (min-width: 900px) {
  body[data-page="index"] .wrap.ewrap { max-width: 1000px; padding: 26px 40px calc(var(--tabbar-h) + 40px); }
  .home-grid { display: grid; grid-template-columns: minmax(0, 380px) minmax(0, 1fr); column-gap: 44px; align-items: start; }
}
```

## 소개

면접 패스는 GenRank.com API v2의 실측 데이터(2026-12-20 측정 주 · 방법론 v7.2)를 써서 **회사를 고르고 → 경쟁사와의 실측 차이를 확인하고 → 60초 안에 말해 보면 → 내 회사만의 근거가 들어갔는지 즉시 채점하고 → 꼬리질문과 3문장 초안으로 한 번 더 말하게 만드는** 면접 준비 앱입니다. 18개 주제 144개 브랜드 전체를 정적 페이지로 제공하고, 모든 실측 블록 옆에 `GenRank 원본 ↗` 링크를 붙였습니다. 실제 하지 않은 활동은 실적처럼 쓰지 않으며, 실측과 공개 정보 기반을 구분해 표시합니다.

출처: GenRank.com · 측정 주 2026-12-20 (제2026-52주) · 방법론 v7.2 · 면접 패스 NO. 0249
