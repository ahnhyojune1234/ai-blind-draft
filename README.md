# 면접 패스 — 1분 음성 압박 면접관 (v14 · E-ink 리더 미니멀 UI)

> **한 줄 정의** — 회사를 고르고 **🎙 1분 음성 답변 시작**을 누르면, GenRank 실측 데이터로 만든 **압박 질문 1개**와 **60.0s 카운트다운**이 바로 시작되고, 브라우저 내장 **Web Speech API(ko-KR · 실시간 한국어 전사)**로 말하는 동안 받아쓴 뒤 **즉시 채점 리포트**가 나옵니다 — **종합 준비도 0–100** · **이전 시도 대비 변화** · **GenRank 실측 키워드 적중표(말함 ✓ / 빠짐 ✗)** · **말 빠르기(자/분)** · **군더더기** · **추상 빈말** · **맞춤 압박 꼬리질문 1개** · **3문장 개선 답변 초안** — 그리고 **같은 질문 60초 다시 도전 · 꼬리질문 바로 연습 · 복습 일정 .ics · 결과 카드 PNG(1080×1350) · 개선 답변 복사**로 바로 이어집니다. 마이크가 없거나 권한이 거부돼도 **같은 타이머·같은 채점기의 타이핑 60초 모드**와 **예시 답변 1클릭 미리보기**로 전체 경험을 체험할 수 있어요. **E-ink 전자책 리더처럼 조용한 흑백 4탭 홈(홈 · 회사 · 발견 · 내 기록)** · **163개 정적 URL** · 빌드·브라우저 API 호출 0회.
>
> **공모전 작품명** — `면접 패스 — 1분 음성 압박 면접관` · GenRank.com 개발·영상 공모전 2027 개발 트랙 · 참가 번호 0249 · 안효준
>
> **라이브 서비스** — https://ahnhyojune1234.github.io/ai-blind-draft/ (GitHub Pages · v14 배포) · **저장소** — https://github.com/ahnhyojune1234/ai-blind-draft · **시연 영상** — https://www.youtube.com/watch?v=RjxCc6JBKBU (0:52, 무음)
>
> **실행 방법** — `python3 -m http.server 8000 -d dist` (빌드 `python3 scripts/build_site.py` · 정적 검증 `python3 scripts/verify_site.py` · 브라우저 검증 `python3 scripts/test_playwright.py` · 스크린샷 `python3 scripts/screenshots_v14.py` · 시연 영상 `python3 scripts/record_demo_v14.py`)
>
> **✅ v14는 GitHub Pages에 배포되어 라이브 서비스에 반영되어 있습니다.** 시연 영상은 YouTube에 업로드한 `https://www.youtube.com/watch?v=RjxCc6JBKBU` (0:52)이며 GenRank 공모전(참가 0249)에 재제출합니다.
>
> **실제 호출 API 경로 9개** (`scripts/build_data.py`, 모두 GET, 키는 환경변수만) — `/api/v2/runs` · `/api/v2/methodology` · `/api/v2/models` · `/api/v2/categories` · `/api/v2/categories/{key}/rankings` · `/api/v2/categories/{key}/history` · `/api/v2/categories/{key}/matrix` · `/api/v2/categories/{key}/graph` · `/api/v2/categories/{key}/questions` (문서 https://www.genrank.com/api/v2/docs.md)
>
> **데이터·주간 갱신** — 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** · `.github/workflows/weekly-snapshot.yml` **매주 월요일 03:00 KST** 자동 갱신 · 빌드·브라우저 API 호출 0회

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 「퀴즈 앱」에서 **「면접 패스 — 1분 음성 압박 면접관」**으로의 도약(v14)입니다. 홈의 **ONE CTA `🎙 1분 음성 답변 시작`** → 60초 음성 압박 면접(카운트다운·진행 바·마이크 레벨·실시간 한국어 전사) → 즉시 채점 리포트(준비도 0–100 · 이전 시도 대비 · GenRank 실측 키워드 적중표 · 말 빠르기 · 군더더기 · 추상 빈말 · 꼬리질문 · 3문장 개선 답변) → 다음 할 일 바(같은 질문 60초 다시 도전 · 꼬리질문 바로 연습 · 복습 일정 .ics · 결과 카드 PNG 1080×1350 · 개선 답변 복사). 키보드로 60초 연습과 예시 답변으로 채점 미리보기(1클릭)도 같은 타이머·같은 채점기입니다. |
| **해결하는 문제** | “머리는 아는데 입으로는 안 나온다” — 면접 전날 1분 자기소개를 **실제로 말해 보고**, 빠진 GenRank 실측 키워드·말 빠르기·군더더기·추상 빈말을 **바로** 짚어 주고, **그 자리에서 꼬리질문으로 한 번 더 말하게** 만듭니다. |
| **GenRank 데이터의 새 쓰임** | 캐시된 `snapshot.json`의 `co_top`(4주 동반 언급)·`lock`(경쟁사 묶임 지수)·`rank`/`score`/`momentum`·`surfaces`·주제를 **60초 압박 질문 · 키워드 적중표 4행 · 꼬리질문 · 3문장 개선 답변 초안**으로 바꿉니다. 기기 안 음성 인식(Web Speech API) + 발화 속도/군더더기/빈말 분석과 GenRank 실측을 **한 화면에서 교차**합니다. 새 API 호출 **0회**. |
| **정적 페이지** | **총 163개 HTML** = 홈 1 + 주제 18 + **브랜드 144** (`dist/c/{category_key}/{slug}/index.html`, ASCII 슬러그). 144개 브랜드 페이지 각각의 **모든 실측 블록 옆에 `GenRank 원본 ↗`** 링크, `sitemap.xml` 163개 URL. |
| **라이브 서비스** | https://ahnhyojune1234.github.io/ai-blind-draft/ (v14 배포) · 시연 영상 https://www.youtube.com/watch?v=RjxCc6JBKBU |
| **v14 새 파일** | `docs/screenshots/v14-*.png` · 다운로드 사본 `downloads/v14-home-mobile.png` · `v14-home-desktop.png` · `v14-voice-active-mobile.png` · `v14-feedback-mobile.png` · `v14-card-1080x1350.png` · `downloads/ai-blind-draft-v14-demo.mp4` (52.1초 · 1280×720 · H.264 `yuv420p`) · `downloads/v14-demo-frame-1~3.png` · `downloads/v14-sample-milestones.ics` · `downloads/ai-blind-draft-v14-youtube-draft.md` · `scripts/screenshots_v14.py` · `scripts/record_demo_v14.py` |
| **검증** | `scripts/verify_site.py` **125/125** · `scripts/test_playwright.py` **323/323** (아래 「폴더·빌드·검증」) · API 키 노출 0건 · 금지 문구 0건 · 163 페이지 고유 title/description/canonical · WCAG AA 대비 · Web Speech API 가짜 인식기로 실시간 전사·오류 fallback 실제 검증 |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## v14 핵심 — 1분 음성 압박 면접관 (무엇이 달라졌나)

v13-e의 조용한 E-ink 4탭 껍데기(`#F4F2EC` 종이 · `#E2E0D8` 평평한 타일 · `#1F1F1D` 잉크 · `#D5D2C9` 헤어라인, 파랑·보라·그라데이션·그림자 0)는 그대로 두고, **홈의 주인공을 퀴즈에서 60초 음성 면접으로 바꿨습니다.**

1. **홈 (`390×844` 한 화면)** — 짧은 한 줄 제목 `1분 음성 압박 면접관` + 거대한 `D-day`(인라인 면접일 선택) + 평평한 3타일 `연속 훈련일 · 실전 답변 수 · 평균 키워드 적중` + 활성 지원 회사 카드(**모노그램 · 회사명 · `GenRank 실측` 1줄 · `GenRank 원본 ↗`**) + **ONE CTA `🎙 1분 음성 답변 시작`** + 그 아래 조용한 보조 토글 `키보드로 60초 연습` / `예시 답변으로 채점 미리보기`.
2. **60초 음성 압박 세션** — `snapshot.json`만으로 만든 압박 질문 1개(`압박 질문 · GenRank 실측` + 근거 줄 + `GenRank 원본 ↗`), **60.0s 카운트다운**(`tabular-nums`), 얇은 헤어라인 진행 바, 조용한 **Web Audio 마이크 레벨 바**(모노크롬), **실시간 한국어 전사**(`SpeechRecognition` / `webkitSpeechRecognition`, `lang: 'ko-KR'`, `interimResults: true`, `continuous: true`). `답변 완료 & 즉시 채점` 조기 종료, `0s` 자동 채점, `예시 답변 넣어 보기` 1클릭.
3. **명시적 오류·대체 경로** — 브라우저가 음성 인식을 지원하지 않으면(`unsupported`) 즉시 **타이핑 60초 모드**(같은 타이머·같은 채점기). 마이크 권한 거부(`not-allowed`/`service-not-allowed`) → 안내 + **마이크 다시 켜기** 또는 타이핑 전환. `no-speech` → 다시 말하라는 안내 + 타이핑 전환 버튼. `network`/`audio-capture`/`language-not-supported` → 타이핑 60초 모드로 자동 전환. 타이머는 어느 경우에도 멈추지 않습니다.
4. **즉시 채점 리포트** — 종합 준비도 **0–100** + **이전 시도 대비 `+N점`**(같은 질문의 이전 시도는 `localStorage`에 남음) + **GenRank 실측 키워드 적중표 4행**: ① 회사명 ② 경쟁사 비교(`co_top`) ③ 주제·도메인 키워드 ④ 실측 지표(`rank`/`score`/`lock`/`momentum`) — 각 행 `말함 ✓` / `빠짐 ✗` + 실측 근거 + **`GenRank 원본 ↗`**. 아래 **말하기 습관 분석**: 말 빠르기(자/분, 240–320 안정적) · 시간 활용(초/60초) · 군더더기 횟수와 단어 · 추상 빈말 개수, 그리고 **이 회사 GenRank 실측으로 바꿔 말하는 교체 문장**.
5. **꼬리질문과 개선 초안** — 빠진 키워드(경쟁사 → 실측 지표 → 도메인 → 회사명) · 추상 빈말 · 군더더기 순으로 **맞춤 압박 꼬리질문 1개**를 만들고, 같은 실측을 넣은 **3문장 개선 답변 초안**을 제시합니다.
6. **다음 할 일 바** — ① **`같은 질문 60초 다시 도전`**(primary · 다시 하면 이전 시도 대비 변화 갱신) ② **`꼬리질문 바로 연습`** ③ **`복습 일정 .ics 저장`**(D-7/D-3/D-1/당일 4 VEVENT) ④ **`결과 카드 PNG 저장 (1080×1350)`** ⑤ **`개선 답변 복사`** ⑥ 보조 링크로 **`50문제+ 심화 훈련` · `3턴 훈련` · `홈으로`** — 이전 버전의 3턴 퀴즈·1분 답변 조립기·심화 50문제+는 회사 탭과 리포트 보조 링크에서 그대로 이어집니다.
7. **모든 데이터 블록 옆 `GenRank 원본 ↗`** — 홈 활성 카드 · 음성 질문 근거 · 리포트 키워드표 4행 · 꼬리질문 근거 · 회사 목록 144행 · 발견 카드 3장 · 포지션 매트릭스 · 내 기록 · 카테고리/브랜드 163페이지(브랜드 페이지는 실측 fact 카드 6~7개마다 `GenRank 원본 ↗`).

## 채점 공식 (0–100 · 전부 기기 안에서 계산 · 새 API 호출 0회)

```
종합 준비도 = clamp(0, 100,
    키워드 적중     (최대 60)  = 회사명 10 + 경쟁사 비교 20 + 주제·도메인 15 + 실측 지표 15
  + 말 빠르기 SPM   (최대 15)  = 240–320자/분 안정적 15 · 180–240 / 320–380 조금 느림·빠름 10 · 120–180 / 380–450 5
  + 시간 활용       (최대 10)  = round(min(1, 발화 초 / 25) × 10)
  + 답변 분량       (최대 15)  = round(min(1, 공백 제외 글자 수 / 120) × 15)
  − 군더더기        (최대 −10) = min(10, 군더더기 개수)
  − 추상 빈말       (최대 −10) = min(10, 빈말 종류 × 5)
)
```

- **말 빠르기(SPM)** = `공백 제외 글자 수 ÷ 발화 초 × 60` (자/분). 조기 종료 시 실제 발화 초, 60초 만료 시 60초, 예시 답변 체험은 25초 기준.
- **키워드 적중** = 발화문을 공백 제거·소문자로 정규화한 뒤 각 행의 토큰(회사명·별칭 / `co_top` 이름(없으면 같은 주제 8곳 이름) / 프로필·주제 키워드 / `N위`·`score`·`lock`·`momentum` 토큰) 중 하나라도 포함되면 `말함 ✓`. `co_top`이 없는 3개 브랜드는 같은 주제 8곳 경쟁사 이름으로 대체하고 기록 없음을 밝힙니다.
- **군더더기** = `음 · 어 · 그 · 약간 · 좀 · 그냥 · 이제 · 뭐지 · 진짜 · 되게`. 한 글자(`음/어/그`)는 낱말 경계에서만 셉니다(예: ‘그리고’는 세지 않음).
- **추상 빈말** = `열심히 하겠습니다 · 최선을 다하겠습니다 · 성실하게 · 배우는 자세 · 기여하고 싶습니다 · 누구보다 · 책임감 있게 · 어떤 일이든 · 열정을 가지고`.
- **등급** = 85+ `면접관을 사로잡음` · 70+ `합격권` · 55+ `한 번 더 말하면 합격권` · 40+ `근거 보강 필요` · 그 아래 `처음부터 다시`.
- **이전 시도 대비** = 같은 `질문키(qid:level)`의 직전 시도 점수와 비교 (`+12점 (63 → 75)`). 모든 시도는 `store.voice.attempts`(최대 60개)에 남고 홈 타일 `실전 답변 수`·`평균 키워드 적중`과 내 기록 `내 1분 음성 답변 기록`에 반영됩니다.

## v14 스크린샷 갤러리

실제 v14 빌드(`dist/`)를 모바일 `390×844`, 데스크톱 `1280×800`으로 캡처했습니다. `scripts/screenshots_v14.py`가 매번 새로 만듭니다.

| 홈 `390×844` — D-day · 3타일 · GenRank 실측 1줄 + GenRank 원본 ↗ · ONE CTA | 홈 `1280×800` — 620px E-ink 컬럼 | 60초 음성 세션 `390×844` — 37.4s · 진행 바 · 마이크 레벨 · 실시간 전사 |
| --- | --- | --- |
| ![v14 홈 모바일](docs/screenshots/v14-home-mobile.png) | ![v14 홈 데스크톱](docs/screenshots/v14-home-desktop.png) | ![v14 음성 세션 모바일](docs/screenshots/v14-voice-active-mobile.png) |

| 즉시 채점 리포트 `390×844` (전체) | 즉시 채점 리포트 `1280×800` (전체) | 결과 카드 PNG `1080×1350` |
| --- | --- | --- |
| ![v14 피드백 모바일 전체](docs/screenshots/v14-feedback-mobile-full.png) | ![v14 피드백 데스크톱 전체](docs/screenshots/v14-feedback-desktop-full.png) | ![v14 결과 카드 1080×1350](docs/screenshots/v14-card-1080x1350.png) |

| 회사 `390×844` — 144개 + 1분 음성 버튼 + GenRank 원본 ↗ | 발견 `390×844` — 이 수치로 1분 답변 연습하기 → | 내 기록 `390×844` — 음성 답변 기록 |
| --- | --- | --- |
| ![v14 회사 모바일](docs/screenshots/v14-companies-mobile.png) | ![v14 발견 모바일](docs/screenshots/v14-discoveries-mobile.png) | ![v14 내 기록 모바일](docs/screenshots/v14-records-mobile.png) |

| 내 기록 — 1분 음성 답변 기록 `390×844` | 브랜드 페이지 no-JS SSR `1280×800` (fact마다 GenRank 원본 ↗) | 오프라인 배너 `1280×800` |
| --- | --- | --- |
| ![v14 음성 기록 모바일](docs/screenshots/v14-records-voice-mobile.png) | ![v14 브랜드 페이지](docs/screenshots/v14-brand-sk-hynix-noscript.png) | ![v14 오프라인 배너](docs/screenshots/v14-error-state.png) |

| 로딩 스켈레톤 `1280×800` | 즉시 채점 리포트 상단 `1280×800` | 즉시 채점 리포트 상단 `390×844` |
| --- | --- | --- |
| ![v14 로딩 스켈레톤](docs/screenshots/v14-loading-state.png) | ![v14 피드백 데스크톱](docs/screenshots/v14-feedback-desktop.png) | ![v14 피드백 모바일](docs/screenshots/v14-feedback-mobile.png) |

다운로드 사본: `downloads/v14-home-mobile.png`, `v14-home-desktop.png`, `v14-voice-active-mobile.png`, `v14-feedback-mobile.png`, `v14-card-1080x1350.png`, `v14-companies-mobile.png`, `v14-discoveries-mobile.png`, `v14-records-mobile.png`, `v14-sample-milestones.ics`. 시연 영상: `downloads/ai-blind-draft-v14-demo.mp4` (52.1초 · 1280×720 · H.264 `yuv420p` · 무음 AAC · faststart) + 검수 프레임 `downloads/v14-demo-frame-1.png` · `v14-demo-frame-2.png` · `v14-demo-frame-3.png`.

## v14 체험 구조 — 4탭 E-ink 리더

### 1. 홈 탭 (기본) — 390×844 한 화면에 조용히

- **상단 마이크로 상태 바**: `면접 준비` · `2026-W52`, 그 아래 한 줄 제목 `1분 음성 압박 면접관`.
- **거대한 D-day 히어로**: 면접일이 있으면 `D-4` + `2026년 12월 26일 면접`, 없으면 `D-day` + `면접일 정하기 ›`(인라인 날짜 선택, `localStorage` `activity.examDate`).
- **평평한 3통계 타일**: `연속 훈련일` · `실전 답변 수` · `평균 키워드 적중`.
- **지금 지원할 회사 1블록**: 모노그램 커버(책 표지 비율) · 회사명 · `기업 · 경쟁사 Samsung Electronics` · `GenRank 실측` 1줄(`이번 주 1위 · 160.1점 · ‘Samsung Electronics’와 묶임 61.9% · 최근 4주 +3.4% 안정형`) · **`GenRank 원본 ↗`** · `회사 바꾸기 ›`.
- **ONE CTA**: `🎙 1분 음성 답변 시작` → 60초 음성 세션. 보조: `키보드로 60초 연습` · `예시 답변으로 채점 미리보기`.
- Playwright가 `#view-home` 하단 ≤ `#tabbar` 상단·가로 넘침 0·스크롤 없음(390×844 · 1280×800)을 검증합니다.

### 2. 60초 음성 압박 세션 (`#voice-view`)

- **압박 질문**은 회사마다 결정적(`fnv1a(brand.id + ':voice') % 3`)으로 3가지 압박 화법 중 하나를 고르고, `co_top`이 없는 3개 브랜드는 “단독 언급” 질문을 씁니다. 질문 아래 근거 줄과 **`GenRank 원본 ↗`**.
- **타이머**: `60.0s`에서 0.1초 단위로 줄어드는 큰 숫자, 얇은 진행 바(`role="progressbar"`), `0s`가 되면 자동으로 `timeout` 채점.
- **Web Speech API**: `SpeechRecognition` / `webkitSpeechRecognition`, `lang='ko-KR'`, `interimResults=true`, `continuous=true`, `onresult`에서 final/interim을 합쳐 실시간 전사, `onend`면 최대 3회 자동 재시작. **Web Audio** `getUserMedia → AnalyserNode`로 조용한 모노크롬 마이크 레벨.
- **오류·대체 경로**는 아래 표 8~13번. **`예시 답변 넣어 보기`**는 현재 세션을 25초 기준 예시 답변으로 즉시 채점합니다.
- **타이핑 60초 모드**는 같은 `#voice-view`에서 `#voice-textarea`만 보이며 같은 타이머·같은 채점기를 씁니다.

### 3. 즉시 채점 리포트 (`#vreport-view`)

- **점수 카드**: `70 / 100` · `합격권` · `첫 시도 · 같은 질문 60초 다시 도전하면 변화를 보여 드려요` 또는 `이전 시도 대비 +22점 (26 → 48)` (예시 답변 1클릭 미리보기는 `78 / 100 · 269자/분 안정적`).
- **GenRank 실측 키워드 적중표**: 4행(`회사명` · `경쟁사 비교` · `주제·도메인 키워드` · `실측 지표`), `말함 ✓`/`빠짐 ✗`, 실측 근거, 행마다 `GenRank 원본 ↗`.
- **말하기 습관 분석**: `말 빠르기 239자/분 · 조금 느림`, `시간 활용 23초 / 60초 · 9/10점`, `군더더기 1회 · ‘음’ 1회`, `추상 빈말 1개 · 열심히 하겠습니다` + **교체 문장**.
- **맞춤 압박 꼬리질문 1개** + 근거와 `GenRank 원본 ↗`.
- **3문장 개선 답변 초안** (복사 가능) — 실측 수치·경쟁사 비교·직무 연결.
- **다음 할 일 바**: `같은 질문 60초 다시 도전`(primary) · `꼬리질문 바로 연습` · `복습 일정 .ics 저장` · `결과 카드 PNG 저장 (1080×1350)` · `개선 답변 복사` · 보조 `50문제+ 심화 훈련 · 3턴 훈련 · 홈으로`.

### 4. 회사 · 발견 · 내 기록 탭

- **회사**: 검색 + 18개 주제 필터 + 144개 브랜드. 줄마다 `🎙 1분 음성`(그 회사 60초 세션 시작) · `GenRank 원본 ↗`(그 회사 원문). 회사 이름을 누르면 기존 **3턴 훈련**. 아래 18개 주제 SEO 링크·훈련 방법·데이터 안내 유지.
- **발견**: 계산된 발견 3가지(치지직 82.5% · 애니타임 피트니스 28.7% · Microsoft Copilot +571.0%) 카드마다 **`🎙 이 수치로 1분 답변 연습하기 →`** + `GenRank 원본 ↗` + `회사 페이지`, 아래 2축 포지션 매트릭스 + `GenRank 실측` 줄 + **`GenRank 원본 ↗`** + `🎙 이 수치로 1분 답변 연습하기 →`.
- **내 기록**: 면접 D-day 4단계 + 4 VEVENT `.ics`, 저장한 1분 답변 초안, **내 1분 음성 답변 기록**(최근 6회: 점수·키워드 적중·말 빠르기·군더더기·빈말·시간), `🎙 1분 음성 답변 시작`, `50문제+ 심화 훈련`, A4 1장 치트시트 인쇄, 면접 패스 PNG, 출처(`GenRank 원본 ↗` 링크 포함).

### 5. 기존 기능 유지

- **3턴 훈련** (회사 이름 클릭) → **면접 패스**(`면접 준비도 %` · 경쟁사 묶임 지수 · 4주 흐름 성향 · 포지션 매트릭스 · 1분 답변 조립기) → `?challenge=` 도전장 · PNG 1080×1350 · `.ics` · A4 치트시트 · **심화 50문제+ → 최종 모의면접 피드백(최소 10문항부터)**. v14 리포트의 보조 링크에서 `50문제+ 심화 훈련`·`3턴 훈련`으로 바로 갈 수 있습니다.
- **8초 `AbortController` 타임아웃 · 로딩 스켈레톤 · 오프라인 배너 · 다시 시도**는 홈에서도 그대로 동작합니다(`checkSnapshot`이 `data/snapshot.json` 신선도를 확인).

## 데이터가 먼저 찾아낸 의외의 패턴 3가지 (144개 브랜드 전수)

`scripts/build_site.py`의 `compute_discoveries()`가 18개 주제 144개 브랜드의 **경쟁사 묶임 지수(Jaccard)** 와 **4주 흐름(최근 5개 측정 주)** 만으로 결정적으로 찾습니다. 지어낸 값은 없습니다.

| # | 규칙 (전수 계산) | 실제로 찾아낸 값 | 공식 (분자 ÷ 분모) | 면접 의미 |
| --- | --- | --- | --- | --- |
| **발견 01 · 의외의 경쟁사 고착도** | 카테고리 **3위 이내** 중 `(묶임 지수 − 카테고리 중앙값)` 최대 | **치지직** (라이브 스트리밍 1위) **82.5%** · 중앙값 39.4% 대비 **+43.1%p** · 경쟁사 **SOOP** | 함께 언급 **80** ÷ 합집합 **97** (94 + 83 − 80) = 82.5% | 지원자는 예상보다 훨씬 자주 ‘SOOP’과 비교 질문을 받습니다. 차별화 한 문장을 꼭 준비하세요. |
| **발견 02 · 의외의 독립 포지션** | 카테고리 **3위 이내** 중 `(묶임 지수 − 카테고리 중앙값)` 최소 | **애니타임 피트니스** (헬스장 3위) **28.7%** · 중앙값 47.6% 대비 **-18.9%p** · 경쟁사 스포애니 | 함께 언급 **27** ÷ 합집합 **94** (39 + 82 − 27) = 28.7% | 특정 경쟁사보다 산업 전반의 역할·성장성을 묻는 질문이 중심. 최근 4주 흐름 **+32.9%**(급상승형)도 함께 말하면 좋아요. |
| **발견 03 · 4주 변동폭 최대 vs 최저** | 144개 전체에서 `abs(4주 점수 변화율)` 최대 ↔ **같은 주제** 가장 잔잔한 브랜드 | **Microsoft Copilot (Microsoft 365용)** **+571.0%** (9.1 → 61.0점 · 4개 측정 주) · 변동폭 **152.7%** ↔ **ChatGPT +4.5%** · 변동폭 4.5% (안정형) | (61.0 − 9.1) ÷ 9.1 = **+571.0%** · 변동폭 (최대−최소)÷평균 = **152.7%** | 최근 4주간 언급 비중이 크게 바뀐 기업이라 최신 이슈·신제품 질문 대비가 유리해요. |

## 독자 계산 — 공식과 정직성 검증

**경쟁사 묶임 지수(%) = `shared ÷ (self + rival − shared) × 100`** (Jaccard 합집합 비율, 항상 0~100%)

- `shared` = GenRank `/categories/{key}/graph` 4주 창의 `edges[].answers` — 두 회사가 **함께** 언급된 답변 수 (SK하이닉스 × Samsung Electronics = 39).
- `self` = `nodes[].answers` — 이 회사를 언급한 4주 답변 수 (50), `rival` = 경쟁사를 언급한 4주 답변 수 (52).
- 합집합 = `self + rival − shared` = 63 → `39 / 63 = 61.9%`.
- **한 주 언급 수(`mentions_total`)는 분모로 쓰지 않았습니다.** 4주 창 edge 답변 ÷ 한 주 `mentions_total` 은 31개 브랜드에서 100%를 넘었습니다(최대 112.5%).
- `co_top`이 없는 3개 브랜드(갤럭시탭 S10 FE · 샐러디 · 탕화쿵푸마라탕)는 값을 지어내지 않고 **`기록 없음`** 으로 둡니다.
- 판정: **≥ 50% `비교 집중형`** (77개) · **< 50% `독립 인지도형`** (64개) · 없음 `기록 없음` (3개).
- **4주 흐름 성향**: 최근 5개 측정 주 점수 변화율 ≥ +20% → `급상승형`(35개), 아니면서 변동폭 `(최대−최소)/평균` ≥ 15% → `변동형`(34개), 그 외 → `안정형`(75개).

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

`scripts/build_site.py` 발견 계산 원문 (`compute_discoveries` — 144개 전수, 0 API calls):

```python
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

## Web Speech API + 타이핑 60초 fallback — 오류·빈 상태 처리 (`src/app.js`)

모든 함수는 캐시된 스냅샷만 쓰고 새 API를 호출하지 않습니다(`fetch(`는 `PAGE.dataPath` 1곳뿐). v14는 여기에 **음성 인식 6가지 오류·대체 경로**를 더했습니다.

| # | 상황 | 전용 핸들러 (실제 위치) | 화면에 나타나는 것 | 동작·복구 | 검증 |
| --- | --- | --- | --- | --- | --- |
| 1 | **느린 응답 · 로딩 중** | `showLoadingNotice()` · `showCompanyLoadingPanel(q)` | `#notice-root .notice--loading#snapshot-loading` + `.skel__bar` 2줄 스켈레톤 | 응답이 오면 자동으로 사라지고 훈련 시작 | Playwright: 0.9초 지연 서버 → `#snapshot-loading .skel__bar` 2개 → 응답 후 사라짐 · 캡처 `docs/screenshots/v14-loading-state.png` |
| 2 | **8초 타임아웃** | `fetchJsonWithTimeout()`의 `setTimeout` + `ctrl.abort()` → `showSnapshotFailureNotice(...)` | `#offline-banner.notice--offline` + `다시 시도` / `홈으로` | 내장 스냅샷으로 그대로 동작 | Playwright: fetch를 영원히 대기시켜 타임아웃 배너 확인 |
| 3 | **스냅샷 fetch 실패** — 네트워크·HTTP(`code: 'http'`)·JSON 오류 | `showSnapshotFailureNotice(message)` · `showSnapshotFormatErrorNotice()` | 같은 오프라인 배너 + `다시 시도` | `다시 시도` → 배너 제거 | Playwright: route abort → `.notice--offline` → unroute + 다시 시도 · 캡처 `v14-error-state.png` |
| 4 | **없는 회사 주소** `?company=unknown` | `showCompanyNotFoundPanel(q)` | `#picker-state.statepanel--error` `회사를 찾지 못했어요.` + `다시 시도` / `홈으로` | 재조회·홈 복귀 | Playwright `?company=unknown` |
| 5 | **localStorage 불가** | `showStorageDisabledPanel()` | `#storage-state.statepanel--error` + `다시 시도` / `홈으로` | 훈련·채점·PNG·복사는 정상 | Playwright: storage 차단 후에도 흐름 동작 |
| 6 | **빈 상태** — `co_top` 없음 / 묶임 지수 없음 / 심화 피드백 잠금 | `showEmptyRivalsBlock` · `rivalLockInfo` none 분기 · `openDrillFeedback` | `기록 없음` · `최소 10문항에 답하면 최종 모의면접 피드백이 열려요` | 순위 이웃 대체·잠금 해제 안내 | Playwright 샐러디 fallback · drill 10문항 |
| 7 | **payload 파싱 실패** | 인라인 오류 블록(`#payload-state`) · startup catch(`#boot-state`) | `페이지 데이터를 읽지 못했어요.` + `다시 시도` / `홈으로` | 새로고침·홈 이동 | 코드 경로 |
| 8 | **음성 인식 미지원** `unsupported` — `SpeechRecognition`/`webkitSpeechRecognition` 없음 | `startVoiceSession` → `switchVoiceToType('unsupported')` | `#voice-error[data-code="unsupported"]` **`이 브라우저는 음성 인식(Web Speech API)을 지원하지 않아요.`** + 타이핑 60초 모드 | **같은 타이머** 유지, `#voice-textarea` 표시·포커스, 우하단 `예시 답변 넣어 보기` | Playwright: `SpeechRecognition` 삭제 주입 → `data-code=unsupported` · textarea 표시 |
| 9 | **마이크 권한 거부** `not-allowed` / `service-not-allowed` | `voiceHandleSpeechError` → `switchVoiceToType('mic-denied')` | `#voice-error` **`마이크 권한이 거부됐어요.`** + `마이크 다시 켜기` 버튼 | 타이머 계속, 이미 받아쓴 텍스트를 textarea로 이전, `마이크 다시 켜기`로 같은 타이머에서 음성 재시도 | Playwright: 가짜 인식기 `fail('not-allowed')` → 모드 태그 `타이핑 60초 모드` · textarea 표시 · `#voice-error-mic` 존재 |
| 10 | **무음** `no-speech` | `voiceHandleSpeechError` | `아직 말소리가 잡히지 않았어요.` + `타이핑 60초 모드로 전환` 버튼 | 음성 모드 유지, 버튼으로 전환 | 코드 경로 + Playwright `fail('no-speech')` |
| 11 | **네트워크** `network` | `voiceHandleSpeechError` → `switchVoiceToType('network')` | `음성 인식 서버에 연결하지 못했어요(오프라인·방화벽).` | 자동으로 타이핑 60초 모드 | Playwright `fail('network')` |
| 12 | **마이크 장치 없음 / 언어 미지원** `audio-capture` · `language-not-supported` | `voiceHandleSpeechError` → `switchVoiceToType(...)` | 각 안내 문구 + 타이핑 모드 | 자동 전환·타이머 계속 | 코드 경로 |
| 13 | **빈 답변 제출** | `finishVoiceSession('manual')` | `아직 답변이 비어 있어요.` | 채점하지 않고 세션 유지. 60초 만료 시에는 0점 리포트 | Playwright |
| 14 | **예시 답변 1클릭** | `#btn-demo-grade`(홈) / `#voice-sample`(세션) → `buildSampleAnswer` | 25초 기준으로 즉시 채점 리포트 | 마이크 없이도 전체 흐름 체험 | Playwright: `#vf-score` 70~80 · 키워드 3✓/1✗ · 꼬리질문 = 실측 지표 |
| 15 | **결과 카드 그리기 실패** | `saveVoiceCardPng` try/catch | `#vf-msg` `결과 카드를 그리지 못했어요.` | 다른 버튼은 그대로 | 코드 경로 |

### 음성 인식·대체 경로 실제 코드 (원문 그대로 — `src/app.js`)

```js
  function voiceStartRecognition() {
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return false;
    try {
      var rec = new SR();
      rec.lang = 'ko-KR'; rec.interimResults = true; rec.continuous = true; rec.maxAlternatives = 1;
      voiceState.recognition = rec; voiceState.recActive = true; voiceState.hadError = false;
      rec.onstart = function () {
        var st = $('#voice-mic-status');
        if (st) st.textContent = '듣는 중… 말하면 바로 받아써요';
      };
      rec.onresult = function (ev) {
        var res = ev && ev.results ? ev.results : [];
        var fin = '', inter = '';
        for (var i = 0; i < res.length; i++) {
          var r = res[i];
          if (!r || !r[0]) continue;
          if (r.isFinal) fin += r[0].transcript; else inter += r[0].transcript;
        }
        voiceState.finalText = fin;
        voiceState.interimText = inter;
        voiceRenderTranscript();
        voiceUpdateStats();
      };
      rec.onerror = function (ev) { voiceHandleSpeechError((ev && ev.error) || 'unknown'); };
      rec.onend = function () {
        voiceState.recActive = false;
        if (!voiceState.active || voiceState.finished) return;
        if (voiceState.mode === 'voice' && voiceState.hadError !== true && voiceState.recRestarts < 3) {
          voiceState.recRestarts += 1;
          setTimeout(function () {
            if (voiceState.active && !voiceState.finished && voiceState.mode === 'voice' && !voiceState.recActive && voiceState.recognition) {
              try { voiceState.recognition.start(); voiceState.recActive = true; } catch (e) {}
            }
          }, 250);
        }
      };
      rec.start();
      return true;
    } catch (e) { return false; }
  }
```

```js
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

```js
  function switchVoiceToType(reason) {
    if (!voiceState.active || voiceState.finished) return;
    voiceState.mode = 'type';
    if (voiceState.recognition) {
      var rec = voiceState.recognition;
      voiceState.recActive = false; voiceState.recognition = null;
      try { rec.onend = null; rec.onresult = null; rec.onerror = null; rec.stop(); } catch (e) {}
    }
    stopVoiceMeter();
    var tag = $('#voice-mode-tag');
    if (tag) tag.textContent = (voiceState.level > 0 ? '꼬리질문' : '질문') + ' · 타이핑 60초 모드';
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

### 채점 실제 코드 (원문 그대로 — `src/app.js`)

```js
  function analyzeSpeech(cat, brand, profile, text, spokenSec) {
    var raw = String(text || '').trim();
    var noSpace = raw.replace(/\s/g, '');
    var chars = noSpace.length;
    var sec = Math.max(1, Math.min(VOICE_SECONDS, Number(spokenSec) || 1));
    var spm = chars > 0 ? Math.round(chars / sec * 60) : 0;
    var spmLabel, spmPts;
    if (chars < 10) { spmLabel = '답변 부족'; spmPts = 0; }
    else if (spm >= 240 && spm <= 320) { spmLabel = '안정적'; spmPts = 15; }
    else if (spm >= 180 && spm < 240) { spmLabel = '조금 느림'; spmPts = 10; }
    else if (spm > 320 && spm <= 380) { spmLabel = '조금 빠름'; spmPts = 10; }
    else if (spm >= 120 && spm < 180) { spmLabel = '많이 느림'; spmPts = 5; }
    else if (spm > 380 && spm <= 450) { spmLabel = '많이 빠름'; spmPts = 5; }
    else { spmLabel = spm < 120 ? '많이 느림' : '많이 빠름'; spmPts = 0; }
    var compact = voiceCompact(raw);
    var kws = buildVoiceKeywordModel(cat, brand, profile).map(function (k) {
      var hit = false;
      for (var i = 0; i < k.tokens.length; i++) {
        if (k.tokens[i] && compact.indexOf(k.tokens[i]) !== -1) { hit = true; break; }
      }
      return { key: k.key, label: k.label, weight: k.weight, shown: k.shown, evidence: k.evidence, link: k.link, hit: hit };
    });
    var kwPts = 0, hitCount = 0, missing = [];
    kws.forEach(function (k) { if (k.hit) { kwPts += k.weight; hitCount += 1; } else missing.push(k.key); });
    var fillers = countFillers(raw);
    var fillerCount = fillers.reduce(function (s, f) { return s + f.count; }, 0);
    var cliches = detectCliches(raw);
    var timePts = Math.round(Math.min(1, sec / 25) * 10);
    var lenPts = Math.round(Math.min(1, chars / 120) * 15);
    var fillerPenalty = Math.min(10, fillerCount);
    var clichePenalty = Math.min(10, cliches.length * 5);
    var score = Math.max(0, Math.min(100, kwPts + spmPts + timePts + lenPts - fillerPenalty - clichePenalty));
    var verdict = score >= 85 ? '면접관을 사로잡음' : score >= 70 ? '합격권' : score >= 55 ? '한 번 더 말하면 합격권' : score >= 40 ? '근거 보강 필요' : '처음부터 다시';
    var wc = raw ? raw.split(/\s+/).filter(Boolean).length : 0;
    return {
      cat: cat, brand: brand, profile: profile, text: raw, chars: chars, words: wc, sec: Math.round(sec),
      spm: spm, spmLabel: spmLabel, spmPts: spmPts, timePts: timePts, lenPts: lenPts,
      kws: kws, hitCount: hitCount, kwPts: kwPts, missing: missing,
      fillers: fillers, fillerCount: fillerCount, fillerPenalty: fillerPenalty,
      cliches: cliches, clicheCount: cliches.length, clichePenalty: clichePenalty,
      score: score, verdict: verdict, followupLevel: 0, prevScore: null, delta: null, at: new Date().toISOString()
    };
  }
```

```js
  function countFillers(text) {
    var t = String(text || '');
    var out = [];
    VOICE_FILLERS.forEach(function (w) {
      var n = 0;
      if (w.length === 1) {
        var re = new RegExp('(^|[\\s.,!?\u2026~\\n])' + w + '+(?=$|[\\s.,!?\u2026~\\n])', 'g');
        var m = t.match(re);
        n = m ? m.length : 0;
      } else {
        var idx = 0;
        while ((idx = t.indexOf(w, idx)) !== -1) { n += 1; idx += w.length; }
      }
      if (n > 0) out.push({ word: w, count: n });
    });
    return out;
  }
```

```js
  function detectCliches(text) {
    var t = String(text || '');
    var out = [];
    VOICE_CLICHES.forEach(function (c) { if (c.re.test(t) && out.indexOf(c.label) === -1) out.push(c.label); });
    return out;
  }
```

### 스냅샷 확인·오류 핸들러 실제 코드 (원문 그대로 — `src/app.js`)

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

v14가 추가한 음성·리포트 컴포넌트의 모바일 규칙입니다(그 위에 v13-e의 `body[data-page="index"] .wrap.ewrap`, `.tabbar`, `.company-row`, `.efocus__cover` 규칙이 그대로 있습니다).

```css
@media (max-width: 599px) {
  .etitle { font-size: 14px; margin-top: 4px; }
  .efocus__change { min-height: 40px; }
  .efocus__alt { font-size: 12px; gap: 2px 6px; margin-top: 6px; }
  .linkbtn { min-height: 40px; font-size: 12.5px; }
  .mini-btn { min-height: 40px; padding: 6px 12px; font-size: 12.5px; }
  .mini-link { min-height: 40px; display: inline-flex; align-items: center; }
  .company-line .company-row { min-height: 50px; padding-bottom: 2px; }
  .vq__text { font-size: 17px; }
  .vclock__num b { font-size: 58px; }
  .vtype, .vtranscript { font-size: 15px; }
  .vrep-title { font-size: 24px; }
  .vscore__num { font-size: 56px; }
  .vrep-actions__grid { grid-template-columns: 1fr; }
  .vrep-actions__grid .btn { min-height: 48px; font-size: 13.5px; }
  .kw { grid-template-columns: 62px 1fr; }
  .kw__link { grid-column: 1 / -1; justify-self: start; padding: 2px 0 4px; }
  .vrep-secondary .linkbtn { min-height: 44px; }
}
```

```css
.company-row {
  display: grid; grid-template-columns: 40px minmax(0, 1fr) 14px; align-items: center; gap: 12px;
  width: 100%; padding: 10px 4px; min-height: 60px; background: transparent; border: 0; text-align: left; cursor: pointer;
}
.tabbar {
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 80; display: grid; grid-template-columns: repeat(4, 1fr);
  height: calc(var(--tabbar-h) + env(safe-area-inset-bottom, 0px)); background: var(--bg); border-top: 1px solid var(--line);
}
body[data-page="index"] .wrap.ewrap {
  max-width: 620px;
  padding: 14px 22px calc(var(--tabbar-h) + 30px + env(safe-area-inset-bottom, 0px));
  background: var(--bg);
  min-height: 100vh;
}
.tabbar__btn.is-active::before {
  content: ""; position: absolute; top: 0; left: 24%; right: 24%; height: 2px;
  border-radius: 2px; background: var(--ink);
}
.voice, .vreport { display: block; max-width: 620px; margin: 0 auto; padding-bottom: 40px; }
.vrep-actions__grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.vrep-actions__grid .btn { min-height: 52px; padding: 8px 6px; font-size: 12.5px; line-height: 1.3; text-align: center; }
.vrep-actions .btn { width: 100%; min-height: 50px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 14.5px; }
```

## 실제 결과물 — v14 결과 카드 PNG와 `.ics` 복습 일정

- **결과 카드 PNG** `downloads/v14-card-1080x1350.png` — 실제 `결과 카드 PNG 저장 (1080×1350)`(`#vf-btn-png`) 버튼으로 내려받은 1080×1350 Canvas 결과물: 종이 캔버스 `#F4F2EC` · 카드 `#FBF9F4`(헤어라인 `#D5D2C9`, 그림자 없음) · `70 / 100 합격권` · **GenRank 실측 키워드 적중표**(말함 ✓ 3 / 빠짐 ✗ 1) · **말하기 습관 분석 4칸**(239자/분 조금 느림 · 23초/60초 · 군더더기 1회 · 추상 빈말 1개) · **맞춤 압박 꼬리질문 1개** · **3문장 개선 답변 초안** · `출처: GenRank.com · 측정 주 2026-12-20 · 방법론 v7.2` · `NO. 0249`.
- **4단계 milestones `.ics` 샘플** `downloads/v14-sample-milestones.ics` — 리포트의 `복습 일정 .ics 저장`(`#vf-btn-ics`)과 내 기록 `#rec-btn-ics`가 만드는 **4 VEVENT** 파일입니다(면접일 `2026-12-26` 기준, KST, CRLF, 75옥텟 접기):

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
| **GenRank 실측** | 이번 주 순위·점수(score), 지난주 대비 변동, 최근 5주 history, 동반 언급 경쟁사(`co_top`: answers·surfaces·questions)와 `co_pairs`, AI 6곳별 언급 횟수(`surfaces[]`), 최근 4주 추세, 4주 그래프 `nodes[].answers`·`edges[].answers`, 질문 원문 — v14의 **압박 질문 · 키워드 적중표 4행 · 꼬리질문 · 개선 답변 근거** | GenRank.com API v2 · 측정 주 `2026-12-20` · 방법론 v7.2 · 그래프 4주 창 2026-11-29~2026-12-20 |
| **공개 정보 기반 참고** | 18개 프로필 회사의 핵심 사업·키워드·업종 요약, 2턴 핵심 사실(Q1), 3턴 실전 질문(Q4), 심화 「면접 핵심」의 일부 문항, **v14 도메인 키워드 보강(프로필 keywords·sector)** | `src/company_profiles.json` (널리 알려진 공개 정보 기반 정리) |
| **기기 안 자동 계산(스냅샷만 사용)** | **종합 준비도 0–100 · 키워드 적중 4행 · 말 빠르기 SPM · 시간 활용 · 군더더기 · 추상 빈말 · 꼬리질문 · 3문장 개선 답변 초안 · 결과 카드**, 그리고 경쟁사 묶임 지수(Jaccard 4주 동반 언급) · 카테고리 중앙값·순위 · 비교 집중형/독립 인지도형 · 4주 흐름 성향 · 발견 3가지 · 포지션 매트릭스 좌표 · 1분 답변 초안 · 심화 문항·해설·피드백 | `data/snapshot.json` + `data/raw/*_graph.json` + `src/company_profiles.json` (새 API 호출 0회) |
| **기기 안 음성 인식** | `SpeechRecognition` 전사 텍스트(브라우저·OS 제공 Web Speech API). 오디오 파일을 서버로 보내지 않으며 이 사이트는 오디오를 저장하지 않습니다. | 브라우저 내장 Web Speech API · 채점은 로컬 JS |

- 점수(score)는 AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교합니다.
- 공개된 출처 도메인 목록은 결과 화면에 표시하지 않으며, 추천 빈도를 과장하는 표현을 쓰지 않습니다.

## 데이터·계산 방식

- **1분 음성 채점** = 위 「채점 공식」 참고. `store.voice.attempts`에 `score · hits · kwPts · spm · spmLabel · sec · chars · fillerCount · clicheCount · level · question` 저장, 같은 `질문키(qid:level)`의 직전 점수와 비교합니다.
- **면접 준비도 (3턴)** = `round(3턴 중 정답 수 / 3 × 100)` → 0 / 33 / 67 / 100%.
- **경쟁사 묶임 지수** = `round(shared / (self + rival − shared) × 100, 1)` — 위 「독자 계산」 참고.
- **4주 흐름 성향** = 최근 5개 측정 주(4주 변화) 점수 `change_pct = (마지막 − 처음) / 처음 × 100`, `range_pct = (최대 − 최소) / 평균 × 100` → `급상승형`(`change >= 20.0`) / `변동형`(range ≥ 15%) / `안정형`.
- **발견 3가지** = `compute_discoveries()` — 위 참고.
- **포지션 매트릭스** = x: 묶임 지수(0~100%), y: 4주 변동폭(0~`max(20, ceil(카테고리 최대 변동폭 × 1.15 / 10) × 10)`%). 중앙값 점 = `(카테고리 묶임 중앙값, 카테고리 변동폭 중앙값)`.
- **D-day** = `store.activity = { days: { 'YYYY-MM-DD': true }, lastPct, lastAt, examDate, focus }` — 방문 시 오늘 날짜 기록, 연속 훈련일은 오늘(또는 어제)부터 거꾸로 연속된 날 수. `focus`는 마지막으로 연습한 회사.
- **홈 3타일** = `연속 훈련일` · `실전 답변 수`(voice attempts 수) · `평균 키워드 적중`(voice attempts의 `hits/4` 평균).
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

- 스냅샷은 `data/snapshot.json`에, 4주 그래프 원본은 `data/raw/{key}_graph.json`에 캐시되어 빌드(`scripts/build_site.py`)와 브라우저(`src/app.js`)는 **새 API 호출 0회**로 동작합니다. `data/raw/`가 없는 CI에서도 스냅샷에 이관된 `graph_answers`·`rival_answers`로 같은 값이 재현됩니다.
- 주간 자동 갱신은 `.github/workflows/weekly-snapshot.yml`(매주 월요일 03:00 KST)에 있으며, `GENRANK_API_KEY` Actions 시크릿은 저장소 설정에서 직접 등록하면 됩니다(선택).

## 폴더·빌드·검증

```
src/app.js                  v14 E-ink 4탭(홈·회사·발견·내 기록) · 1분 음성 압박 면접(Web Speech API · 타이핑 60초 fallback · 로컬 채점) · 즉시 채점 리포트 · 결과 카드 PNG · 3턴 훈련 · 경쟁사 묶임 지수 · 포지션 매트릭스 · 1분 답변 조립기 · milestones .ics · 8s timeout/offline · 심화 50문제+ (의존성 0)
src/styles.css              v14 E-ink 토큰(#F4F2EC/#E2E0D8/#FBF9F4/#1F1F1D/#52514C/#66655F/#D5D2C9) + 음성·리포트 컴포넌트 + @media print (파랑·그림자·그라데이션 0)
src/company_profiles.json   18개 회사 프로필(공개 정보 기반: summary, keywords, q1, q4)
data/snapshot.json          GenRank.com API v2 주간 실측 캐시 (측정 주 2026-12-20)
data/raw/{key}_graph.json   GenRank.com /graph 4주 창 캐시 (묶임 지수 원자료 · 스냅샷에 graph_answers·rival_answers로도 이관)
scripts/build_data.py       API v2 → snapshot.json (9개 경로)
scripts/build_site.py       163개 정적 HTML + 묶임 지수/흐름/발견 3가지/포지션 매트릭스 계산 + 브랜드 fact별 GenRank 원본 링크 + sitemap/robots/404 + OG 이미지
scripts/verify_site.py      정적 검증 (163페이지·링크·README 코드 스니펫·자산·대비·키 노출 0·금지 문구 0·묶임 지수 범위·발견 재계산·v14 음성/리포트 마커)
scripts/test_playwright.py  브라우저 검증 (v14 음성 UI · 타이머 · 타이핑 fallback · 1클릭 예시 채점 · 키워드 ✓/✗ · SPM/군더더기/빈말 · 꼬리질문 · 다음 할 일 · GenRank 원본 링크 · localStorage 이전/이후 점수 · 163페이지 · 8s 타임아웃 · 오프라인 · 모바일 390×844)
scripts/screenshots_v14.py  v14 스크린샷 재생성 (docs/screenshots/v14-*.png · downloads/v14-*.png · v14-sample-milestones.ics)
scripts/record_demo_v14.py  v14 시연 영상 녹화 (downloads/ai-blind-draft-v14-demo.mp4 · v14-demo-frame-1~3.png)
docs/screenshots/v14-*.png  v14 화면 캡처 15장
```

```bash
python3 scripts/build_site.py        # dist/ 빌드 (163 pages)
python3 scripts/verify_site.py       # 정적 검증 (125 checks)
python3 scripts/test_playwright.py   # 브라우저 검증 (323 checks)
python3 scripts/screenshots_v14.py   # v14 스크린샷 + sample .ics 재생성
python3 scripts/record_demo_v14.py   # v14 시연 영상 (52.1초 · 1280×720)
python3 -m http.server 8000 -d dist
```

### v14 배포 메모

- **v14는 `main`에 커밋·푸시되어 GitHub Actions `deploy-pages`로 배포됩니다.** 시연 영상은 `https://www.youtube.com/watch?v=RjxCc6JBKBU` (0:52)이며 GenRank 공모전에 재제출했습니다.
- CI에는 `data/raw/`가 없으므로, `snapshot.json`만으로 `build_site.py`가 동일한 `dist/`를 만드는지 확인했습니다(차이는 `sitemap.xml`의 `lastmod` 날짜뿐).
- 헤드리스 Chromium에는 마이크가 없으므로 스크린샷·테스트는 `SpeechRecognition`을 가짜로 주입해 `ko-KR`·`interimResults`·`continuous`·실시간 전사·`not-allowed`/`no-speech`/`network` 오류를 재현하고, 마이크 레벨은 `--use-fake-device-for-media-stream`으로 검증했습니다. 실제 마이크 음성 인식의 인식 정확도는 브라우저·OS의 Web Speech API에 따라 달라집니다.
- 음성 인식은 Chrome/Edge(Web Speech API)에서 가장 잘 동작하며, Firefox 등 미지원 브라우저는 자동으로 타이핑 60초 모드로 전환됩니다.

## 이전 버전 기록 (v4 → v14)

- **v4~v9** — 회사 선택 → 3~4지선다 면접 퀴즈 → 면접 패스. v9에서 57.4/80.
- **v10** — AI 언급 분포 체험 + 심화 50문제+ → 최종 모의면접 피드백.
- **v11** — 「면접 훈련 & 피드백」으로 노선 정리, 50+ 심화 피드백 강화.
- **v12** — 「면접 패스」 3턴 훈련, 독자 계산 경쟁사 묶임 지수, 1분 답변 조립기, 따뜻한 티켓 UI.
- **v13 / v13-e** — D-day 재방문 루프, 발견 3가지, 2축 포지션 매트릭스, 4 VEVENT `.ics`, **E-ink 리더 4탭 미니멀 UI**(`#F4F2EC`·`#E2E0D8`·`#1F1F1D`, 파랑·그림자·그라데이션 0). 이전 제출본(AI 1차 52.2/80).
- **v14** — **「면접 패스 — 1분 음성 압박 면접관」**. 퀴즈 앱에서 **60초 음성 압박 면접 + 즉시 말하기 코칭**으로 큰 도약. Web Speech API 실시간 한국어 전사, 60.0s 타이머·진행 바·마이크 레벨, GenRank 실측 키워드 적중표, 말 빠르기·군더더기·추상 빈말 분석, 맞춤 꼬리질문, 3문장 개선 답변, 이전 시도 대비 변화, 결과 카드 PNG 1080×1350, 모든 데이터 블록 옆 `GenRank 원본 ↗`, 타이핑 60초 fallback·예시 답변 1클릭.

## AI 도구 사용 고지

기획·회사 선정·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했고, 코드 작성·빌드·테스트·UI 구성은 Pickle AI 어시스턴트의 도움을 받았습니다. 외부 코드·이미지·음악은 사용하지 않았습니다.

## 알려진 한계 / 다음 단계

- 실제 마이크 음성 인식 품질은 브라우저의 Web Speech API에 의존합니다(Chrome/Edge 권장 · 미지원 시 타이핑 60초 모드).
- 1분 답변 채점은 정직하게 **키워드 적중·말 빠르기·군더더기·추상 빈말**만 로컬 규칙으로 계산하며, 문장 의미의 정확성을 판정하지 않습니다.
- v14 라이브 배포와 시연 영상(`RjxCc6JBKBU`) 교체·GenRank 재제출을 완료했습니다.
