# AI 면접 퀴즈 · 면접 전날, 우리 회사 30초 퀴즈 (v4)

## 3초 요약

| 항목 | 내용 |
| --- | --- |
| **한 줄 정의** | 지원할 회사를 고르면 4문제로 핵심 사업·경쟁사·최근 AI 언급 추세·면접 연습 질문을 외우는 정적 웹 퀴즈 (가입 없음, 0 API 호출로 동작) |
| **해결하는 문제** | 면접 전날, 여러 회사의 사업 특징·경쟁사·최근 AI 언급 흐름을 짧은 시간에 머리에 넣기 어렵습니다. 회사별 4문제 퀴즈와 「면접 전날 요약 카드」로 바꿔 바로 외울 수 있게 합니다. |
| **GenRank 데이터의 새로운 쓰임** | GenRank.com API v2 주간 실측 데이터(언급 순위·점수·지난주 대비 변동·함께 언급되는 경쟁사)를 순위표로만 보여 주지 않고, 회사별 4문제 퀴즈의 정답·해설과 요약 카드의 `GenRank 실측` 항목으로 변환합니다. 데이터는 이미 받아 둔 스냅샷(`data/snapshot.json`)만 사용하고 브라우저·빌드 시 API 호출은 0회입니다. |
| **라이브 서비스** | **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages, `/ai-blind-draft/` 하위 경로) |
| **공개 저장소** | https://github.com/ahnhyojune1234/ai-blind-draft |
| **데이터 기준일** | GenRank.com 주간 스냅샷 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2` · **출처: GenRank.com** |
| **AI 도구 사용 범위** | Pickle AI 어시스턴트를 코드 작성·빌드·테스트·UI 구성 보조에 사용했습니다. 기획·회사 선정·4문제 구성·문구·디자인 방향은 참가자 안효준(참가 번호 0249)이 정했습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다. |
| **공모전** | GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준 |

## 화면에서 직접 확인 가능한 기능

라이브 사이트 **https://ahnhyojune1234.github.io/ai-blind-draft/** 에서 아래 순서대로 직접 눌러 확인할 수 있습니다. 별도 로그인·입력·설치가 필요 없습니다.

| 기능 | 라이브 화면에서 확인하는 방법 | 구현 위치 |
| --- | --- | --- |
| **홈 6개 대표 기업 즉시 플레이** | 첫 화면 `기업` 탭의 SK하이닉스·애플·Samsung Electronics·엔비디아·아마존·알파벳 카드 중 하나의 `시작하기 →` 클릭 → 로딩 없이 바로 Q1 시작. 바로 열기: `/index.html?company=sk-hynix` (프로필 18곳 모두 `?company=` 지원) | `dist/index.html`, `src/app.js` |
| **`AI·테크` 탭 12곳** | 홈 → `AI·테크` 탭: AI 어시스턴트 4곳(ChatGPT·Google Gemini·Claude·Perplexity AI) · 이동통신 3곳(SK텔레콤·KT·LG유플러스) · 은행 5곳(카카오뱅크·토스뱅크·KB국민은행·신한은행·하나은행) | `dist/index.html`, `src/app.js` |
| **18개 주제 정적 페이지 `/c/{key}/`** | 홈 → `전체 18개 주제 ↓` 또는 상단 `기업 및 회사` 주제 카드 클릭 → 예: `/c/orgs-companies/`. 주제마다 GenRank 실제 순위 8곳 카드·주제별 `<title>`·OG 이미지·JSON-LD가 서버 렌더된 정적 HTML로 있습니다(18개 페이지, 총 144곳) | `scripts/build_site.py`, `dist/c/{key}/index.html` |
| **Q1~Q4 4문제 퀴즈** | 회사 선택 후 한 화면에 1문제: 보기 4개(A·B·C·D) 중 하나를 누르면 즉시 초록(정답)/빨강(오답) 피드백과 한 줄 해설이 열리고, `1 / 4` 진행 막대와 `다음 문제`(4번 문제는 `결과 카드 보기`) 버튼이 활성화됩니다. 보기 순서는 회사·문제마다 결정적으로 섞입니다. | `src/app.js` |
| **면접 전날 요약 카드** | 4문제 후 결과 화면: 점수 배지 → 핵심 사업·키워드(`공개 정보 기반`) → 함께 언급되는 경쟁사(`GenRank 실측`) + 이번 주 AI 언급 현황(`GenRank 실측`, 순위·점수·유지/변동·AI 6곳 중 언급 수) → 모의 면접 연습 질문(`공개 정보 기반 참고`) → `질문 복사` | `src/app.js` |
| **1080×1350 PNG 저장** | 결과 화면의 `면접 카드 이미지 저장` 버튼 클릭 → 「{회사} 면접 전날 요약 카드」 PNG(1080×1350) 다운로드. Canvas 2D로 그리며 하단에 `출처: GenRank.com`·측정 주·방법론·참고용 안내를 넣습니다. | `src/app.js` |
| **원본 GenRank.com 링크** | 결과 화면 `GenRank에서 ‘{회사}’ 원본 보기 ↗` → `https://www.genrank.com/ko-kr/e/{slug}`. 주제 페이지에는 카테고리(`/ko-kr/c/{key}`)·질문(`/ko-kr/q/{slug}`)·8곳 엔티티 링크가 있습니다. | `src/app.js`, `scripts/build_site.py` |
| **공유·다시 풀기·다른 회사** | 결과 화면 `공유`( `?company={slug}` 링크 복사 ) · `다시 풀기` · `다른 회사 풀기` | `src/app.js` |
| **오류·빈 결과 처리** | `/index.html?company=nope-nope` → 「회사를 찾지 못했어요.」 패널. 없는 주제 경로(예: `/c/없는키/`) → `404.html`. 네트워크가 끊겨도 페이지에 들어 있는 2026-12-20 데이터로 퀴즈는 그대로 진행됩니다. | `src/app.js`, `dist/404.html` |
| **모바일 390×844** | 좁은 화면에서 2열 3행 회사 카드, 가로 넘침 없음, 4문제·결과 카드 동일 동작 | `src/styles.css`, `src/app.js` |
| **주간 자동 갱신 워크플로** | `.github/workflows/weekly-snapshot.yml` — 매주 월요일 03:00 KST(= 일요일 18:00 UTC)에 `secrets.GENRANK_API_KEY`로 API v2 스냅샷을 받아 `data/snapshot.json`과 `dist/`를 다시 만들고 검증 후 커밋. Actions 탭에서 `weekly-genrank-snapshot` 수동 실행도 가능. (저장소 Secret에 키를 한 번 등록해야 동작) | `.github/workflows/weekly-snapshot.yml`, `scripts/build_data.py` |
| **자동 배포 워크플로** | `.github/workflows/deploy-pages.yml` — `main` 브랜치 푸시마다 `build_site.py`·`verify_site.py` 실행 후 `dist/`를 GitHub Pages에 배포 | `.github/workflows/deploy-pages.yml` |

## 데이터 출처 및 정직성 구분

| 구분 | 화면 라벨 | 어디에 쓰이는가 | 원본 |
| --- | --- | --- | --- |
| **GenRank.com API v2 실측** | `GenRank 실측` | Q2 함께 언급되는 경쟁사 · Q3 최근 AI 언급 추세(이번 주 순위 + 지난주 대비 변동) · 결과 카드의 경쟁사(동반 언급 답변 수) · 이번 주 AI 언급 현황(순위·점수·유지/변동·AI 6곳 중 언급 수) | `data/snapshot.json` (API v2 실제 응답 캐시) |
| **공개 정보 기반** | `공개 정보 기반` · `공개 정보 기반 참고` | Q1 핵심 사업·특징 · Q4 모의 면접 연습 질문 · 결과 카드의 핵심 사업·키워드 요약 (18개 회사) | `src/company_profiles.json` (실적 수치 없음) |
| **GenRank 실측에서 자동 생성** | `GenRank 실측` | 프로필이 없는 나머지 126곳(18개 주제 × 8곳 = 144곳 중 18곳 제외)의 Q1·Q2·Q4 | `data/snapshot.json`만으로 계산 (지어낸 회사 정보 없음) |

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
│   ├── app.js                  # 퀴즈 엔진 · 즉시 피드백 · 요약 카드 · Canvas 1080×1350 PNG
│   ├── styles.css              # v4 최소 UI (#FAFAFA · 흰 헤어라인 카드 · 코랄 #E05A2B)
│   └── company_profiles.json   # 공개 정보 기반 18개 회사 프로필 (핵심 사업 · Q1 · Q4)
├── scripts/
│   ├── build_data.py           # GenRank API v2 → data/snapshot.json (환경변수 GENRANK_API_KEY만 읽음)
│   ├── build_site.py           # snapshot + profiles → dist/ (정적 HTML 19장 · OG · sitemap · 404 · robots)
│   ├── og_images.py            # 1200×630 공유 이미지 PNG + SVG
│   ├── verify_site.py          # 비밀값 · 데이터 · 프로필 · 메타 · 링크 · 요구사항 검증 (390 checks)
│   ├── screenshots.py          # docs/screenshots 재생성 (Playwright)
│   ├── test_playwright.py      # 4문제 흐름 · PNG · 하위 경로 · 모바일 테스트 (90 checks)
│   └── weekly-snapshot.yml · deploy-pages.yml   # 워크플로 템플릿 (.github/workflows/ 와 동일)
├── .github/workflows/          # weekly-snapshot.yml · deploy-pages.yml
├── dist/                       # 빌드 산출물 = GitHub Pages 배포 대상
│   ├── index.html · 404.html · sitemap.xml · robots.txt · favicon.svg
│   ├── c/{key}/index.html      # 18개 주제 정적 페이지 (주제별 메타 · OG · JSON-LD · 8곳 카드 SSR)
│   ├── og/                     # 1200×630 공유 이미지 (home + 18개 주제)
│   ├── assets/                 # styles.css · app.js
│   └── data/                   # snapshot.json · company_profiles.json
└── docs/screenshots/           # 데스크톱 · 퀴즈 · 결과 · 모바일 · 면접 카드 PNG
```

```
GenRank API v2 ──(주 1회 · 94 GET)──▶ data/snapshot.json ──┐
                                                          ├─▶ build_site.py ─▶ dist/ ─▶ GitHub Pages
src/company_profiles.json (공개 정보 18곳) · src/app.js ──┘        │
                                                                   └─▶ verify_site.py (390 checks)
```

### GenRank API v2 사용 엔드포인트 및 호출 수

주간 스냅샷 갱신(`scripts/build_data.py`) 1회 = **총 94회 GET**(호출 간격 2.2초, 분당 약 27회 < 대회 개발 트랙 30회/분). 사이트 빌드(`build_site.py`)와 브라우저 동작은 **API 호출 0회**로, `data/snapshot.json` 캐시만 사용합니다.

| 경로 (모두 GET, `language=ko`) | 호출 수 | 쓰는 것 |
| --- | --- | --- |
| `/runs` | 1 | 최신 완료 한국어 측정 주(`week_start`) |
| `/methodology` | 1 | 방법론 버전(7.2)·문서 링크 |
| `/models` | 1 | AI 6개 서비스 이름·가중치 |
| `/categories` | 1 | 카테고리 목록(18개) |
| `/categories/{key}/rankings` | 18 | 이번 주 순위·점수·지난주 순위 |
| `/categories/{key}/history` | 18 | 최근 5주 순위·점수 |
| `/categories/{key}/matrix` | 18 | AI 6곳별 4주 언급 횟수 · 답변 수 |
| `/categories/{key}/graph` | 18 | 함께 언급된 브랜드(`co_top` · `co_pairs`) |
| `/categories/{key}/questions` | 18 | 질문 원문과 `/q/{slug}` 링크 |
| **합계** | **94** (4 + 18×5) | API 문서: https://www.genrank.com/api/v2/docs.md |

### 로컬 재현 명령어

```bash
cd projects/ai-blind-draft

# 1) 이미 빌드된 정적 사이트 열기 (API 호출·키 불필요)
python3 -m http.server 8000 -d dist      # http://localhost:8000/index.html

# 2) 스냅샷 + 프로필 → dist/ 다시 빌드 (API 호출 0회 · Pillow만 필요)
python3 scripts/build_site.py

# 3) 검증 (비밀값 · 스냅샷 · 프로필 · 메타 · 링크 · 390 checks)
python3 scripts/verify_site.py

# 4) (선택) Playwright 동작·레이아웃 테스트 90 checks — playwright + chromium 필요
python3 scripts/test_playwright.py

# 5) (선택) GenRank API v2 주간 스냅샷 새로 받기 — 약 4분, 94회 호출
export GENRANK_API_KEY="..."             # https://www.genrank.com/api-key 발급, 키는 파일·커밋에 쓰지 않음
python3 scripts/build_data.py            # → data/snapshot.json 갱신
```

---

**지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외우는 30초 퀴즈.**  
GenRank.com 주간 데이터를 회사별 4문제 퀴즈 + 「면접 전날 요약 카드」로 바꾼 정적 웹 앱입니다. v3의 깔끔한 인디 웹 UI(`#FAFAFA` 종이, 흰 헤어라인 카드, 먹색 글자, 코랄 강조색 하나)는 그대로 두고, 노선을 **회사 선택 → 4문제 → 요약 카드**로 바꿨습니다. **GenRank.com API v2 실측 데이터는 퀴즈의 핵심 엔진**이고(새 API 호출 0회, 기존 `data/snapshot.json` 캐시만 사용), 회사 특징·연습 질문은 공개 정보 기반 참고 내용(`src/company_profiles.json`)으로 분리해 표기합니다.

> **출처: GenRank.com** · 측정 주 `2026-12-20` (제2026-52주) · 방법론 `v7.2`  
> 점수는 GenRank.com 주간 점수(score)입니다. **AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.**

- 라이브 서비스: **https://ahnhyojune1234.github.io/ai-blind-draft/** (GitHub Pages 배포 완료, `/ai-blind-draft/` 하위 경로)
- 공개 저장소: https://github.com/ahnhyojune1234/ai-blind-draft (`main` 브랜치에 푸시하면 GitHub Actions가 `dist/`를 빌드·검증해 GitHub Pages에 자동 배포)
- 공모전: **GenRank.com 개발·영상 공모전 2027 — 개발 트랙, 참가 번호 0249, 안효준**
- 하는 일: 회사 고르기 → 4문제 즉시 피드백 → 면접 전날 요약 카드 → 1080×1350 PNG 저장 · 가입 없음 · 18개 주제 144곳 · 모바일 우선 · **0 API 호출로 빌드**

| 데스크톱 첫 화면 — 회사 고르기 (1280×800) | 퀴즈 Q1 (1280×800) | 결과 — 면접 전날 요약 카드 (1280×800) |
| --- | --- | --- |
| ![데스크톱 첫 화면](docs/screenshots/desktop-1280x800.png) | ![데스크톱 퀴즈](docs/screenshots/desktop-quiz-1280x800.png) | ![데스크톱 결과](docs/screenshots/desktop-reveal-1280x800.png) |

| 모바일 첫 화면 (390×844) | 면접 카드 PNG (1080×1350) |
| --- | --- |
| ![모바일 첫 화면](docs/screenshots/mobile-390x844.png) | ![면접 카드 PNG](docs/screenshots/result-card-1080x1350.png) |

추가 스크린샷: `desktop-tech-1280x800.png`(AI·테크 탭), `desktop-quiz-feedback-1280x800.png`(정답 피드백), `desktop-topics-1280x800.png`(주제별 데이터 둘러보기), `desktop-category-1280x800.png`(주제 페이지), `desktop-reveal-full.png`, `mobile-quiz-390x844.png`, `mobile-reveal-390x844.png`, `mobile-reveal-full.png`, `mobile-category-390x844.png`.

---

## v4에서 달라진 것 (사용자 피드백으로 노선 변경)

사용자 피드백: *“기업의 특징이나 면접 기출 문제들이 있을 거 아니야. 그 회사의 그런 거 넣고, 문제도 면접에서 나올 수 있는 질문을 만들면 좋겠어.”*, *“회사를 사용자가 정하면 게임을 통해서 그 회사에 대해 기억하고 암기할 수 있는 게임 쪽으로 노선을 바꾸자.”* → **GenRank API v2 데이터를 핵심 엔진으로 유지(공모전 요건)**하되, 경험을 **회사 우선 · 4문제 퀴즈 · 진짜 면접 준비에 쓸 수 있는 요약 카드 · 100% 정직한 표기**로 다시 만들었습니다.

### 무엇이 실측이고 무엇이 참고용인가 (절대 섞지 않음)

| 구분 | 어디에 쓰나 | 어디서 오나 |
| --- | --- | --- |
| **GenRank.com API v2 실측** | Q2 함께 언급되는 경쟁사, Q3 최근 AI 언급 추세, 결과 카드의 경쟁사·이번 주 AI 언급 현황(순위·점수·지난주 대비 변동·AI 6곳 중 언급 수) | `data/snapshot.json` (실제 API v2 응답 캐시) |
| **공개 정보 기반 참고** | Q1 핵심 사업·특징, Q4 모의 면접 연습 질문, 결과 카드의 핵심 사업·키워드 요약 | `src/company_profiles.json` (18개 회사, 공개 정보 정리 · 실적 수치 없음) |
| **GenRank 실측에서 자동 생성** | 위 18개 프로필이 없는 **나머지 126곳**(18개 주제 × 8곳 = 144곳 중 18곳 제외)의 Q1·Q2·Q4 | `data/snapshot.json`만으로 계산 (지어낸 회사 정보 없음) |

- 화면에는 항상 작은 라벨로 구분합니다: `GenRank 실측` / `공개 정보 기반` / `공개 정보 기반 참고`.
- 결과 카드 하단 문구: **“AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.”**
- **하지 않는 것**: AI가 ‘더 많이 추천’한다는 식의 오해 문구, `출처 blog.naver.com` 같은 무의미한 인용 도메인 표시, 지어낸 점수·실적·회사 특징.

---

## 첫 화면 — 회사 고르기 (바로 시작)

- 작은 상단바: 왼쪽 `AI 면접 퀴즈`, 오른쪽 `출처 GenRank · 12.20`.
- 두 줄 히어로: **`면접 전날, 우리 회사 30초 퀴즈`** / `지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외울 수 있어요.`
- 탭: **`기업`** / **`AI·테크`** / **`전체 18개 주제 ↓`** (→ 아래 `주제별 데이터 둘러보기`로 이동).
- 회사 카드는 **이름 + 한 줄 분야 + `시작하기 →`** 세 줄이 전부입니다.

### `기업` 탭 — 6곳 (GenRank `orgs-companies` 상위 6, 담배 브랜드 제외)

| 회사 | 한 줄 분야 | 이번 주 GenRank | 지난주 대비 |
| --- | --- | --- | --- |
| SK하이닉스 | 반도체 · 메모리 | 1위 · 160.1점 | 유지 |
| 애플 | 스마트폰 · 소프트웨어 | 2위 · 151.0점 | 유지 |
| Samsung Electronics | 종합 전자 · 반도체 | 3위 · 127.1점 | 유지 |
| 엔비디아 | 반도체 · AI GPU | 4위 · 84.1점 | 유지 |
| 아마존 | 클라우드 · 커머스 | 5위 · 83.4점 | 1계단 상승 (6→5) |
| 알파벳 | 인터넷 · AI | 6위 · 80.6점 | 3계단 상승 (9→6) |

> `data/snapshot.json`에는 `기업 및 회사` 실제 순위 8곳이 그대로 보존되어 있습니다(8위 `한국필립모리스` 포함). **홈 회사 고르기(기업·AI·테크 탭)에서는 담배 브랜드를 제외**했고, 퀴즈 보기(distractor)에도 담배 브랜드가 나오지 않습니다. `기업 및 회사` 주제 페이지에서는 실제 순위 8곳을 데이터 그대로 보여 줍니다.

### `AI·테크` 탭 — 12곳

| 분야 | 회사 (이번 주 순위) |
| --- | --- |
| AI 어시스턴트 | ChatGPT(1위) · Google Gemini(2위) · Claude(3위) · Perplexity AI(4위) |
| 이동통신 | SK텔레콤(1위) · KT(2위) · LG유플러스(3위) |
| 은행 | 카카오뱅크(1위, 1계단 상승) · 토스뱅크(2위, 1계단 하락) · KB국민은행(3위) · 신한은행(4위) · 하나은행(5위) |

### `전체 18개 주제 ↓` — `주제별 데이터 둘러보기`

홈 아래 보조 섹션에 18개 주제 링크가 모두 있습니다. 각 주제 페이지(`/c/{key}/`)는 그 카테고리의 **실제 GenRank 순위 8곳**을 회사 카드로 보여 주고, 아무 곳이나 골라 같은 4문제 퀴즈를 풀 수 있습니다(프로필이 있으면 맞춤 Q1·Q4, 없으면 GenRank 실측 기반 문제).

---

## 4문제 구성과 실제 예시 (SK하이닉스)

한 번에 1문제씩, `1 / 4` 진행 막대와 큰 보기 버튼 4개. 누르면 **즉시** 초록(정답)/빨강(오답) 피드백 + 한 줄 해설이 열리고, 아래 큰 **`다음 문제`** 버튼(4번 문제는 `결과 카드 보기`)으로 넘어갑니다. 보기 순서는 회사·문제마다 결정적으로 섞여 정답이 항상 A에 오지 않습니다.

> **난이도 상향(2026-12-21)**: 모든 보기를 “같은 업종·실제 이웃 브랜드의 그럴듯한 오해”로 다시 썼습니다. Q1·Q4는 업종 용어(메모리 vs 파운드리, 하드웨어 vs 플랫폼, 통신 vs 금융, 계열사·모델명 등)를 섞은 4개의 긴 문장 보기, Q2는 실측 동반 언급 상위·같은 카테고리 순위 이웃 브랜드, Q3은 `순위 + 지난주 대비 변동` 4지선다입니다. UI·레이아웃과 API 호출 0회 원칙은 그대로입니다.

1. **핵심 사업·특징** (공개 정보 기반)  
   Q. `SK하이닉스의 핵심 주력 사업으로 가장 알맞은 것은?`  
   → **HBM·D램·낸드플래시 등 메모리 반도체 설계·제조가 매출의 중심이다** / 오답: 모바일 AP 등 시스템 반도체 파운드리 수탁생산이 메모리보다 매출 비중이 더 크다 · 스마트폰·TV·가전 완제품 사업부가 주력 수익원이다 · 디스플레이 패널(OLED)과 2차전지 소재 제조가 매출의 중심이다  
   해설: SK하이닉스는 D램·HBM·낸드플래시 등 메모리 반도체가 매출의 핵심이에요. 모바일 AP 파운드리나 완제품·디스플레이가 주력이라는 설명은 사실과 다릅니다.
2. **함께 언급되는 경쟁사** (GenRank API v2 실측 `co_mentions`)  
   Q. `AI 검색에서 SK하이닉스와 가장 자주 함께 언급되는 경쟁사는?`  
   → **Samsung Electronics** / 오답: 같은 카테고리에서 동반 언급이 많은 브랜드 → 순위가 가까운 이웃(애플·엔비디아·아마존, 담배 브랜드 제외)  
   해설: GenRank.com 이번 주 데이터에서 SK하이닉스와 ‘Samsung Electronics’가 답변 39개에서 함께 언급됐어요.
3. **최근 AI 언급 추세** (GenRank API v2 실측 최근 5주 기록 — 이번 주 순위 + 지난주 대비 변동 4지선다)  
   Q. `이번 주 SK하이닉스의 AI 언급 순위와 지난주 대비 변동을 가장 정확하게 고른 것은?`  
   → **1위 · 지난주와 유지** / 오답: `2위 · 지난주 대비 1계단 상승` · `4위 · 지난주 대비 1계단 하락` · `5위 · 지난주 대비 1계단 상승` (회사·문제마다 결정적으로 생성되는 서로 다른 순위·변동 조합)  
   해설: 지난주 1위 → 이번 주 1위 (지난주와 같은 1위 유지) · GenRank.com 점수 160.1점 · 측정 주 2026-12-20.
4. **면접 실전 포인트** (공개 정보 기반 + 실제 1순위 경쟁사)  
   Q. `면접관이 ‘SK하이닉스와 Samsung Electronics의 가장 큰 차이점은?’이라고 묻는다면, 가장 정확한 답변은?`  
   → **SK하이닉스는 메모리 반도체에 집중하고, Samsung Electronics는 스마트폰·가전·TV까지 아우르는 종합 전자 기업입니다** / 오답: 완제품·메모리만의 역할을 서로 바꾼 답변 · 파운드리 주력으로 잘못 말한 답변 · “둘 다 메모리 반도체만 생산” 같은 단순화 오류  
   팁: 핵심은 사업 폭입니다. SK하이닉스는 D램·HBM·낸드 등 메모리 반도체에 집중하고, Samsung Electronics는 스마트폰·가전·TV까지 아우르는 종합 전자 기업이에요.

**프로필이 없는 126곳**은 ① 그 카테고리에서의 이번 주 순위(순위 이웃 4개 보기) ② 함께 언급되는 경쟁사(실측, 동반 언급이 없으면 “AI 6곳 중 몇 곳이 언급했나”로 자연스럽게 대체, 오답은 순위 이웃 브랜드) ③ 이번 주 순위 + 지난주 대비 변동 4지선다(Q3과 동일) ④ “면접에서 이 회사의 최근 AI 언급 흐름을 묻는다면?” → 실측과 맞는 문장 고르기(오답은 순위 이웃·비슷한 AI 언급 수) — 모두 `data/snapshot.json`의 실제 값으로만 만듭니다. Q2 동반 언급은 1순위와 동률인 브랜드가 있으면 오답에서 빼서 정답이 유일하도록 만듭니다.

---

## 결과 화면 = 「{회사} 면접 전날 요약 카드」

- 점수 배지(`4 / 4`, `3 / 4` …) + 한 줄 응원 멘트(`완벽해요! 이 카드만 다시 보고 면접에 들어가요.` 등).
- **핵심 사업·키워드** (`공개 정보 기반` 라벨) — 한 줄 요약 + 키워드 칩(예: `D램` `HBM` `낸드`).
- **함께 언급되는 경쟁사** (`GenRank 실측`) — 동반 언급 상위 1~2곳 + `답변 39개에서 함께 언급`.
- **이번 주 AI 언급 현황** (`GenRank 실측`) — `1위 · 160.1점 · 유지` + `지난주와 같은 1위 유지 · AI 6곳 모두 언급 · 답변 46/144회`.
- **모의 면접 연습 질문 1개** (`공개 정보 기반 참고`) — 질문 + 추천 답변 키워드 + 한 줄 팁 + **`질문 복사`** 버튼.
- **GenRank 원본 링크** — `https://www.genrank.com/ko-kr/e/{slug}`.
- 버튼: **`면접 카드 이미지 저장`**(1080×1350 PNG) · **`공유`**(`?company=sk-hynix` 링크 복사) · **`다른 회사 풀기`** · **`다시 풀기`**.
- 접힌 `이 회사의 GenRank.com 데이터 자세히 보기` 표(순위·점수·지난주·변동·AI 언급·함께 언급)와 카테고리 질문 링크.
- 하단 투명 안내: **“AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.”**
- 결과 카드에는 `blog.naver.com` 같은 인용 도메인 표시가 전혀 없습니다.

### 면접 카드 PNG (1080×1350)

Canvas 2D로 그리는 흰 배경 PNG. 헤더(`AI 면접 퀴즈` · `출처 GenRank · 12.20`) → 점수 배지 → 회사 이름·분야 → 핵심 사업·키워드 → 함께 언급되는 경쟁사 → 이번 주 AI 언급 현황 → 모의 면접 연습 질문·추천 키워드·팁 → 푸터(`출처: GenRank.com` · 측정 주·제N주·방법론 · 참고용 안내 · 공유 주소). 글꼴은 `Pretendard / Noto Sans KR / Noto Sans CJK KR` 산세리프 하나만 씁니다.

---

## 바로 실행하기

빌드 결과물은 이미 `dist/`에 들어 있습니다. 프로젝트 폴더에서:

```bash
python3 -m http.server 8000 -d dist
# http://localhost:8000/index.html
```

`dist/` 안에서는 모든 내부 링크가 상대 경로라서 GitHub Pages의 `/ai-blind-draft/` 하위 경로와 로컬 `http.server` 양쪽에서 그대로 동작합니다. (canonical · og:url · og:image · sitemap만 `https://ahnhyojune1234.github.io/ai-blind-draft/` 절대 URL을 씁니다.)

### 바로 열 수 있는 주소

- 회사 퀴즈(홈): `/index.html?company=sk-hynix` — 프로필 18곳 모두 `?company=`로 바로 열립니다 (`apple`, `samsung-electronics`, `nvidia`, `amazon`, `alphabet`, `chatgpt`, `google-gemini`, `claude`, `perplexity-ai`, `sk-telecom`, `kt`, `lg-uplus`, `kakao-bank`, `toss-bank`, `kb-kookmin-bank`, `shinhan-bank`, `hana-bank`).
- 주제 페이지: `/c/{key}/` — 8곳 중 하나를 골라 퀴즈 시작. 특정 엔티티로 바로: `/c/{key}/?company={slug}` (예: `/c/services-restaurant-brands/?company=버거킹`, `/c/activities-learning/?company=전기기능사`).
- 없는 회사: `/index.html?company=nope-nope` → `회사를 찾지 못했어요.` 패널.

---

## 데이터 갱신 (주간 스냅샷)

```bash
export GENRANK_API_KEY="..."     # https://www.genrank.com/api-key 에서 발급 (키는 절대 파일에 쓰지 않습니다)
python3 scripts/build_data.py    # GenRank API v2 → data/snapshot.json  (약 4분, 94회 호출)
python3 scripts/build_site.py    # data/snapshot.json + src/company_profiles.json → dist/  (정적 HTML 19장 + OG + sitemap; API 0회)
python3 scripts/verify_site.py   # 비밀값·JSON·프로필·메타·링크·v4 요구사항·OG·스크린샷 검증 (실패 시 exit 1)
```

- v4 피벗은 **이미 받아 둔 `data/snapshot.json`과 `data/raw/` 캐시만으로 빌드**했습니다. 새 API 호출은 0회입니다.
- `scripts/build_data.py`는 `GENRANK_API_KEY` 환경변수만 읽고, 키를 출력·기록하지 않습니다.
- 호출 간격 2.2초(분당 약 27회 < 대회 개발 트랙 30회/분), `429`/`503`은 `Retry-After`만큼 기다렸다가 최대 4회 재시도합니다.
- 응답은 `data/raw/`에 캐시합니다(`.gitignore`에 포함). 스냅샷에는 `week_start`, `previous_week`, `edition`, `methodology_version`, `generated_at`, 6개 AI 패널과 가중치, 카테고리별 상위 8개 브랜드(순위·점수·지난주 순위·최근 5주 기록·AI별 4주 언급 횟수·동반 언급·인용 출처·GenRank 링크)가 들어갑니다.
- **지어낸 브랜드나 점수는 하나도 없습니다.** 회사 특징·연습 질문(`src/company_profiles.json`)만 공개 정보 기반 참고이며, 빌드가 프로필의 회사 이름·Q4 경쟁사(`rival`)가 스냅샷의 실제 `co_top`과 일치하는지 매번 검사합니다.

### 쓰는 GenRank.com API v2 경로 (모두 GET, `language=ko`)

| 경로 | 이 퀴즈에서 쓰는 것 |
| --- | --- |
| `/runs?language=ko&weeks=3` | 최신 **완료된** 한국어 주간 측정 주(`week_start`) 확인 |
| `/methodology?language=ko` | 현재 방법론 버전(7.2), 문서 링크 |
| `/models?language=ko` | AI 6개 서비스 이름·가중치(패널) |
| `/categories?language=ko&limit=1000` | 카테고리 이름·브랜드 수·질문 수 확인 |
| `/categories/{key}/rankings?language=ko&limit=8` | 이번 주 순위·점수(`score`)·지난주 순위(`previous_rank`) — Q1(일반)·Q3·결과 카드 |
| `/categories/{key}/history?language=ko&weeks=5&top=8` | 최근 5주 순위·점수 — Q3 추세·결과 카드 변동 |
| `/categories/{key}/matrix?language=ko&limit=8` | 4주간 AI 6곳별 언급 횟수/답변 수 — `AI ○/6곳`·일반 Q2/Q4 보조 |
| `/categories/{key}/graph?language=ko&nodes=10&min_answers=1&domains=10` | 함께 언급된 브랜드(`co_top`·`co_pairs`) — Q2·결과 카드 경쟁사 (인용 도메인은 화면에 표시하지 않음) |
| `/categories/{key}/questions?language=ko&limit=3` | 질문 알약·상세 표에 쓰는 질문 원문과 `/q/{slug}` 링크 |

- API 문서: https://www.genrank.com/api/v2/docs.md · OpenAPI: https://www.genrank.com/api/v2/docs
- 공개 페이지 링크 형식(모두 실제로 열리는 주소): `https://www.genrank.com/ko-kr/c/{key}`, `https://www.genrank.com/ko-kr/e/{slug}`, `https://www.genrank.com/ko-kr/q/{slug}`

### 자동 주간 갱신

- `scripts/weekly-snapshot.yml` — GitHub Actions 템플릿. **매주 월요일 03:00 KST**(= 일요일 18:00 UTC, cron `0 18 * * 0`)에 `secrets.GENRANK_API_KEY`로 스냅샷을 받아 `data/snapshot.json`과 `dist/`를 다시 만들고 커밋합니다.
  - 일요일(KST)은 측정일이라 API 키 한도가 기본값(10/분·100/일)으로 내려가고, 이 작업은 94회를 호출하므로 **일요일을 피해 월요일 새벽**(주간 측정 완료 약 01:30 KST 이후)에 돌립니다.
  - 워크플로는 이미 `.github/workflows/weekly-snapshot.yml`에 올라가 있습니다. **처음 한 번만** 저장소에서 `Settings → Secrets and variables → Actions → New repository secret`로 이름 `GENRANK_API_KEY`, 값에 본인 API 키를 직접 등록하면 다음 월요일 03:00 KST부터 자동으로 갱신됩니다(또는 Actions 탭에서 `weekly-genrank-snapshot`을 수동 실행). 키는 GitHub Secrets에만 저장하고 파일·커밋·이슈 어디에도 적지 마세요.
- `.github/workflows/deploy-pages.yml` — `main` 브랜치 푸시 시 `build_site.py`·`verify_site.py`를 돌려 `dist/`를 GitHub Pages에 배포(Pages Source: GitHub Actions로 설정됨). 빌드 시 키는 필요 없습니다.
- **새 주 알림**: 앱은 `data/snapshot.json`을 6초 타임아웃으로 다시 읽어 ① 파일의 `week_start`가 더 최신이면 「새 판 열기」 배너 ② 달력이 새 GenRank 주(일요일 시작)로 넘어갔으면 「GenRank.com 최신 순위 보기」 배너를 띄웁니다.

---

## 주제 18개

| 편성 | 주제 (GenRank.com key) |
| --- | --- |
| **기업·AI·테크·금융** (홈 탭과 연결) | 기업 및 회사 `orgs-companies` · AI 어시스턴트 및 챗봇 `software-ai-assistants` · 이동통신 `services-telecom-mobile` · 은행 및 뱅킹 `services-financial-banks` |
| **나머지 14개 주제** | 학습 및 스킬 개발 `activities-learning` · 스마트폰 및 태블릿 `products-electronics-phones` · 라이브 스트리밍 플랫폼 `software-entertainment-live` · e스포츠 `content-gaming-esports` · 모바일 게임 `content-gaming-mobile` · 영상 스트리밍 앱 `software-entertainment-videostreaming` · 외식 프랜차이즈 `services-restaurant-brands` · 카페 및 베이커리 `places-cafes` · 커피 `products-food-coffee` · 음식 배달 및 밀키트 `services-food` · 항공사 `services-travel-airlines` · 관광 명소 `places-travel-attractions` · 헬스장 `services-fitness-gyms` · 쇼핑 앱 및 오픈마켓 `software-ecommerce-shopping` |

모든 주제 페이지는 실제 순위 8곳을 회사 카드로 보여 주고, 그중 프로필이 있는 18곳(기업 6 · AI 4 · 통신 3 · 은행 5)은 맞춤 Q1·Q4, 나머지 126곳은 GenRank 실측 기반 문제로 4문제 퀴즈를 풉니다.

---

## 오류·빈 결과·느린 응답 처리

- **네트워크 실패**: 「최신 스냅샷 확인 실패 — 네트워크에 연결하지 못했습니다. 화면에 들어 있는 2026-12-20 데이터로 퀴즈는 그대로 진행됩니다.」 + **다시 확인** 버튼. 퀴즈는 페이지에 들어 있는 데이터로 오프라인에서도 그대로 시작됩니다.
- **6초 타임아웃**: 「응답이 6초 안에 오지 않았습니다」 안내 + 다시 확인.
- **JSON 오류**: 「스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다」 안내 + 다시 확인.
- **없는 회사**: `/index.html?company=없는값` → 「회사를 찾지 못했어요.」 패널 + 「회사 다시 고르기」. 정적 경로 `/c/없는키/`는 `dist/404.html`이 받아 요청 주소와 18개 주제 링크를 보여 줍니다.
- **동반 언급이 없는 엔티티**(예: 샐러디, 탕화쿵푸마라탕, 갤럭시탭 S10 FE): 지어낸 경쟁사를 만들지 않고 Q2를 「AI 6곳 중 몇 곳이 언급했나요?」(`AI 언급 범위`)로 자연스럽게 대체합니다.
- **페이지 데이터가 깨졌을 때**: 「페이지 데이터를 읽지 못했어요」 패널.
- **키 보호**: `scripts/verify_site.py`가 `dist/`·`data/`·`scripts/`·`src/`·README 전체에서 API 키 접두사와 `GENRANK_API_KEY` 값을 검사해 하나라도 있으면 실패합니다. 브라우저는 API를 직접 호출하지 않습니다(키가 화면·네트워크에 나오지 않음).

---

## 디자인 근거 (v3 미학 유지 · v4 회사 우선)

“대중이 쓰기 쉽게, 간단하게, AI 티 없이”가 기준입니다.

- **색**: `#FAFAFA` 배경, `#FFFFFF` 카드 + `1px solid #E5E7EB`, `#111827` 먹색, `#6B7280` 회색, 강조색은 코랄 `#E05A2B` 하나. 피드백에만 초록(`#15803D`)·빨강(`#B91C1C`)을 아주 좁게 씁니다. 그라데이션·유리 효과·하드 오프셋 그림자·점선 상자·이중 테두리 없음.
- **타이포**: Pretendard / Noto Sans KR / Noto Sans CJK KR 산세리프 하나. 숫자는 `tabular-nums`. 명조·모노 없음.
- **첫 화면(1280×800)**: 상단바 한 줄 → 히어로 두 줄 → 탭 세 개 → 회사 카드 3×2(6곳)가 접힘선 위에 들어옵니다. 모바일 390×844에서는 2열 3행으로 같은 6곳이 첫 화면에 들어옵니다.
- **회사 카드**: `이름` · `1위` · `분야` · `시작하기 →`. 그 외 아무것도 없음.
- **퀴즈 카드**: 회사명 + `1 / 4` + 진행 막대 → `1번 · 핵심 사업·특징` → 질문 한 줄 → 보기 4개(A·B·C·D) → 즉시 피드백 → 큰 `다음 문제`.
- **결과 카드**: 점수 배지 + 회사명 → 핵심 사업·키워드 → 경쟁사 / AI 언급 현황 2단 → 모의 면접 연습 질문 → GenRank 원본 링크 → 버튼 4개 → 투명 안내 문구.
- **문구**: 「AI 기반」「한눈에」「인사이트」 같은 빈말 없이, 이 퀴즈에서 실제로 일어나는 일(4문제, GenRank 실측 값, 공개 정보 참고)만 적었습니다.

---

## 검색 노출 · 정적 HTML

`python3 scripts/build_site.py`가 만드는 것:

- `dist/index.html` — 회사 고르기 홈. 6+12개 회사 카드, 18개 주제 링크, 히어로, 푸는 법, 데이터 안내, 푸터가 **서버 렌더**되어 추가 요청 없이 바로 고를 수 있습니다. 퀴즈·결과 카드는 같은 HTML에 들어 있는 페이지 데이터(`abd-page-data`)로 즉시 그립니다.
- `dist/c/{key}/index.html` — 18개 주제 페이지. **페이지마다 다른** `<title>`, `<meta name="description">`, `og:title`, `og:description`, `og:image`(주제별 1200×630 PNG), `canonical`, `og:url`, `twitter:card`, JSON-LD(`WebApplication` + `WebPage` + `BreadcrumbList`). 8곳 회사 카드 SSR, GenRank 주제·질문·8곳 링크(접힌 원문 목록), 다른 주제 17개.
- `dist/og/home.png`·`home.svg`, `dist/og/{key}.png`·`.svg` — 1200×630 v4 공유 이미지(Pillow로 생성, 같은 내용의 SVG 원본 동봉).
- `dist/sitemap.xml`(19개 URL), `dist/robots.txt`, `dist/404.html`, `dist/favicon.svg`.
- `dist/assets/styles.css`, `dist/assets/app.js`, `dist/data/snapshot.json`, `dist/data/company_profiles.json`.

### 검증

```bash
python3 scripts/verify_site.py
```

- 비밀값 검사 · 스냅샷 유효성(18개 카테고리 × 8개 브랜드 × 5주 기록 × 6개 AI 표면) · `company_profiles.json` 유효성(18개 프로필, 보기 4개, Q4 경쟁사 = 스냅샷 `co_top`) · 모든 페이지 메타/OG/canonical/JSON-LD/상대 링크 · 홈 회사 고르기(6+12, 담배 브랜드 0) · 18개 주제 페이지(8곳 SSR 카드 + GenRank 링크) · 오해성 추천 빈도 문구 0건 · 결과 카드 `blog.naver.com` 0건 · OG 1200×630 · sitemap/robots/404 · 워크플로 템플릿 · README · 스크린샷 · v4 요구사항/CSS/app.js 검사.

**결과: 390/390 통과.** Playwright(headless Chromium) 동작·레이아웃 테스트는 `python3 scripts/test_playwright.py`로 다시 돌릴 수 있습니다 — **90/90 통과**: 데스크톱 1280×800(회사 고르기 첫 화면 접힘선 위, 탭 전환, 주제 18개), SK하이닉스 전체 4문제 흐름(Q1 오답 → Q2·Q3·Q4 정답 → 3/4 요약 카드), 즉시 피드백 색상, 진행 막대, `면접 카드 이미지 저장` PNG 1080×1350 다운로드, 공유 URL, 질문 복사, 다시 풀기, 다른 회사 풀기, `?company=nvidia` 4/4 · `?company=chatgpt` · 없는 회사 패널, 프로필 없는 주제 엔티티(맘스터치) 4문제, 동반 언급 없는 엔티티(샐러디) 대체 문제, 404, 네트워크 실패 오프라인 시작, `/ai-blind-draft/` 하위 경로, 모바일 390×844(2열 회사 고르기·가로 넘침 없음·4/4 결과), 18개 주제 페이지 8곳 카드.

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
│   ├── verify_site.py          # 비밀값·JSON·프로필·메타·링크·v4 요구사항 검증
│   ├── screenshots.py          # docs/screenshots 재생성 (Playwright)
│   ├── test_playwright.py      # 4문제 흐름·PNG·하위 경로·모바일 테스트 (Playwright)
│   ├── weekly-snapshot.yml     # 주간 자동 갱신 워크플로 템플릿 (.github/workflows/에 배포됨)
│   └── deploy-pages.yml        # GitHub Pages 배포 워크플로 템플릿 (.github/workflows/에 배포됨)
├── src/
│   ├── company_profiles.json   # 공개 정보 기반 회사 18곳 (핵심 사업·키워드·Q1·Q4)
│   ├── styles.css              # v4 minimal UI (v3 팔레트 유지)
│   └── app.js                  # 4문제 퀴즈·즉시 피드백·요약 카드·Canvas 1080×1350
├── dist/                       # 빌드 산출물 (정적 사이트 전체)
└── docs/screenshots/           # 데스크톱·퀴즈·결과·모바일·면접 카드 PNG
```

빌드 요구사항: Python 3.10+ (`build_data.py`·`build_site.py`는 표준 라이브러리만, OG PNG에 `pillow`, 한국어 글꼴 `fonts-noto-cjk` 또는 `ABD_FONT_SANS` 경로).  
스크린샷·Playwright 테스트에는 `playwright`와 Chromium이 필요합니다. 리눅스 컨테이너에 `/etc/fonts/fonts.conf`가 없으면 두 스크립트가 임시 fonts.conf로 `Noto Sans CJK KR`을 잡아줘서 한글이 픽셀 폰트(Unifont)로 떨어지지 않습니다. (공유 라이브러리가 없는 컨테이너에서는 Chromium 실행 시 `LD_LIBRARY_PATH`로 `libnspr4`·`libnss3`가 있는 폴더를 지정합니다.)

---

## AI 도구 사용 고지

- 이 작품은 **안효준(참가 번호 0249)** 이 기획·제작했으며, **Pickle(AI 어시스턴트)** 을 코드 작성·빌드·테스트·UI 구성 보조 도구로 사용했습니다. 아이디어(면접 전날 회사별 30초 퀴즈로 바꾸기), 회사 선정, 4문제 구성, v4 문구·디자인 방향은 참가자가 정했고, 코드 작성·데이터 파이프라인·빌드·테스트·UI 구성은 Pickle의 도움을 받았습니다. 데이터는 GenRank API v2 실측 데이터와 공개 정보 기반으로 제작했습니다.
- 외부 코드·이미지·음악은 쓰지 않았습니다(폰트는 시스템의 Noto Sans CJK, 아이콘은 전부 CSS/인라인 SVG). OG 이미지·면접 카드 PNG는 모두 코드가 그립니다.
- 데이터는 GenRank.com API v2를 대회 규정에 맞게 출처를 밝혀 사용합니다. **GenRank.com은 이 퀴즈를 운영·보증하지 않는 공식 서비스가 아닙니다.** 브랜드 순위는 GenRank.com의 측정 결과이며 이 퀴즈의 평가가 아닙니다. 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.
- API 키는 저장소·화면·산출물 어디에도 들어 있지 않으며, 주간 갱신은 GitHub Actions Secret으로만 전달됩니다.

---

## 알려진 한계 / 다음 단계

- 스냅샷 갱신은 주간 워크플로가 담당합니다. 현재 배포된 빌드는 `2026-12-20` 측정 주 기준이며, 새 주가 시작되면 화면 배너로 안내합니다. 주간 자동 갱신을 켜려면 저장소 Secret `GENRANK_API_KEY`를 한 번 등록해야 합니다.
- `src/company_profiles.json`의 Q4 문제는 2026-12-20 스냅샷의 실제 1순위 동반 언급 경쟁사(`co_top`)를 기준으로 썼습니다. 이후 주간 갱신에서 `co_top`이 바뀌면 빌드가 경고 없이 그 회사의 Q4를 GenRank 실측 기반 일반 문제로 자동 대체합니다(맞춤 질문을 유지하려면 `q4.rival`과 보기를 새 경쟁사에 맞게 손보면 됩니다).
- 홈 `기업` 탭은 `orgs-companies` 상위 6곳(담배 브랜드 제외)으로 고정되어 있습니다. 다음 갱신 때 상위 8곳 구성이 크게 바뀌면 `src/company_profiles.json`의 `tabs.company.ids`도 함께 확인하는 것이 좋습니다.
- 면접 카드 PNG는 브라우저 폰트로 그리므로 기기에 따라 굵기 표현이 조금 다를 수 있습니다.
- 공개 저장소(`https://github.com/ahnhyojune1234/ai-blind-draft`)와 GitHub Pages 라이브 배포(`https://ahnhyojune1234.github.io/ai-blind-draft/`)는 완료되었습니다. 남은 일(사람이 직접): ① 저장소 Secret `GENRANK_API_KEY` 등록(주간 자동 갱신용, 선택) ② 시연 영상 YouTube 업로드 ③ 공모전 개발 트랙 최종 제출(배포 주소·커밋 주소·영상 주소).
- 스크린샷·Playwright 테스트를 다시 돌리려면 `pip install playwright pillow`와 `python3 -m playwright install chromium`이 필요합니다(사이트 빌드에는 불필요).
