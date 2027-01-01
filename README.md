# 반씩 살기 v18.0.1 — 1초 스와이프 매칭 + 한 학기 방 규칙 청구서

GenRank.com 개발·영상 공모전 2027 · 개발 트랙 참가 번호 **0249** · 제작 안효준
라이브: https://ahnhyojune1234.github.io/ai-blind-draft/ · GitHub: https://github.com/ahnhyojune1234/ai-blind-draft

한 줄 요약: 기숙사·자취 첫 입주, **갈등 카드 8장을 1초씩 스와이프**(왼쪽 ✕ 선 넘음 · 오른쪽 ✓ 괜찮아 · ↺ 되돌리기)하면 **한 학기 방 규칙 청구서**(충돌 위험 TOP 3 · 합의 1순위 · 학기 누적 시간 · 예상 손실 환산)가 바로 나오고, 2인 매칭 링크로 룸메가 같은 8장을 넘기면 **엇갈린 카드만 붉은 카드로 걸러진 비교 뷰**가 나옵니다. 설문지형 8문제 읽기→선택 대신, 앱을 열면 바로 뜨는 풀스크린 스와이프 카드 8장으로 코어 루프를 바꾼 시스템 개편입니다.

## 첫 30줄 요약 — API v2 8경로 · GenRank.com 직링크 · 화면 · 외부 기준

| # | 메서드 · 경로 (`https://www.genrank.com/api/v2`) | 호출 | 화면 사용처 |
|---:|---|---:|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | 측정 주 (2026-12-20 · 제2026-52주 · 다음 주 2026-12-27) |
| 2 | `GET /methodology?language=ko` | 1 | 측정 방법 v7.2 (다음 v7.3) |
| 3 | `GET /models?language=ko` | 1 | 화면 표시 보조 (6개 화면) |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | 카테고리 6곳 |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | 브랜드 48개 · 합의 1순위 후보 |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | 5주 순위 추이 · 4주 변동 `vol` |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | 질문 18개 |
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | 4주 화면별 언급 표 · `split` · `solo` · `r` · `w` |

- 스냅샷 기준일 **2026-12-20** (제2026-52주) · 한 번의 갱신 = **28회 호출**(지수 4 + 카테고리 6 × 4) · `data/snapshot.json` · 주간 자동 갱신은 `scripts/refresh-data.workflow.yml` 사본 준비 상태이며 `GENRANK_API_KEY` 시크릿 등록·활성화 후 매주 월요일 03:00 KST에 실행됩니다.
- 첫 HTML(JS 없이) GenRank.com 직접 링크 **149개(고유 73개: 카테고리 6 · 브랜드 48 · 질문 18 · 방법론 1)** · 정적 HTML **115개**(첫 화면 1 + 상황 8 + 카테고리 6 + `c/` 브랜드 48 + **`/b/` 브랜드 단독 48** + 안내 3 + 404 1) · sitemap 114 URL · OG 이미지 65장.
- v18.0.1 외부 기준 출처: 학기 16주 = 112일 [이화여대 2027 학사일정](https://www.ewha.ac.kr/ewha/bachelor/calendar2027.do) · [인하대 2027 학사일정(16주차 보강주간)](https://newdept.inha.ac.kr/bbs/naoe/477/197529/artclView.do) · 청소년 권장 수면 8~10시간 [대한수면학회](https://www.sleepmed.or.kr/content/info/healthysleep02.html) · [질병관리청(13세 이상 최소 8시간)](https://health.kdca.go.kr/healthinfo/biz/health/ntcnInfo/healthSourc/thtimtCntnts/thtimtCntntsView.do?thtimt_cntnts_sn=58) · 공동주택 야간 소음 기준 38 dB(A) [국토교통부·환경부 규칙](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lspttninfSeq=114969) · [2026년 최저임금 10,320원](https://www.minimumwage.go.kr/customer/notice/view.do?bultnId=4657).

| v18 첫 화면 390×844 | 스와이프 드래그 | 한 학기 청구서 | 오류 상태 UI | 데스크톱 1280×800 |
|---|---|---|---|---|
| ![v18 첫 화면](docs/screenshots/v18-home-swipe-mobile.png) | ![v18 드래그](docs/screenshots/v18-swipe-drag-mobile.png) | ![v18 청구서](docs/screenshots/v18-result-bill-mobile.png) | ![v18 오류 상태](docs/screenshots/v18-error-state-mobile.png) | ![v18 데스크톱](docs/screenshots/v18-home-desktop.png) |

- 팔레트: `--paper #FAF9F6` · `--card #FFFFFF` · `--paper-2 #F1EFE8` · `--ink #181816` · `--line #E7E4DC` · `--hair #DDDAD2` · `--muted #5F5C55` · `--stamp #B03A2E` · `--teal #1F5C58` · `--danger #b91c1c` — 글꼴 `Hahmlet`(제목 800~900) + 산세리프 16px(본문 행간 1.6) — 반응형 중단점 `390px`(첫 화면 카드) · `720px`(모바일) · `900px`(데스크톱 560px 앱 컨테이너) — 그림자 0 · 그라데이션 0 · 최소 터치 44px · 최소 대비 5.71:1.

## 프로젝트 소개

반씩 살기는 로그인도 서버 저장도 없이 브라우저에서 바로 쓰는 룸메이트 방 규칙 합의 도구예요. 답은 링크(`#me=…&b=…`)에만 담기고, GenRank.com API v2의 주간 실측 데이터(측정 주 `2026-12-20`, 제2026-52주)를 빌드 타임에 `data/snapshot.json`으로 받아 계산에 사용합니다.

- **1초 스와이프 매칭 (v18.0.1 핵심)**: 앱을 열면 긴 안내문이나 시작 버튼 없이 **풀스크린 갈등 카드 8장**이 바로 떠요. 카드 위쪽에는 상황별 미니 SVG 아이콘(형광등·청소기·이어폰·배달·에어컨·현관문·지갑·세탁기)과 `이 규칙 터지면 학기 +27.6시간` 같은 한 학기 영향 뱃지가 붙어요. 상단엔 얇은 앱바(`반씩 살기 v18.0.1 · 2026-12-20` · `상태` 버튼)과 얇은 진행률 바(`1 / 8`), 하단엔 `✕ 선 넘음` / `↺ 되돌리기` / `✓ 괜찮아` 버튼과 `방 침범 · 합의서 · 판결` 서브 탭만 있어요.
- **한 학기 방 규칙 청구서**: 8장을 넘기면 충돌 위험 TOP 3(실측 w 순), 합의 1순위, 한 학기 수면·야간 방해 누적 시간, 총 손실 시간, 최저임금 환산 금액, 야간 38 dB(A) 기준 넘는 밤이 바로 계산돼요. 2인 매칭 링크·단톡방 문구 복사·합의서 PNG·주간 재점검 `.ics`도 이 카드에서 나와요.
- **2인 매칭 비교 뷰**: 룸메가 2인 매칭 링크를 열면 별도 안내 없이 같은 8장을 스와이프하고, 완료 즉시 **두 사람의 답이 엇갈린 카드만 붉은 카드(`#b91c1c` 테두리)**로 걸러진 비교 뷰가 나와요.
- **기존 자산 보존**: 10초 방 침범 시뮬레이터(`#simulator`, 8구역 도면 · 침범 칩 6종 · 4방향 빠른 선택), 10초 갈등 판결소(`#court`, 사건 6종 × 2 × 3 · 판결 영수증 PNG 1080×1350), 합의서 PNG, `.ics` 4종(주간 리마인더 포함), 재방문 비교(`localStorage`), 교차 파생 지표(`#derived`)는 서브 탭과 청구서 결과 카드 안으로 그대로 흡수했어요.

## v18.0.1 — 1초 스와이프 매칭 엔진 (시스템 전면 개편)

| 대형 앱 문법 | v18.0.1 설계 | 요소·코드 |
|---|---|---|
| 틱톡·릴스식 풀스크린 카드 | 첫 화면 = 앱바(44px) → 진행률 바 `1 / 8` → **풀스크린 갈등 카드**(1번: 「새벽 1시 형광등, 켜 둘까요?」) → `✕ 선 넘음` / `↺ 되돌리기` / `✓ 괜찮아`(56px) → 누적 게이지 → 서브 탭. 안내문·시작 버튼 거치지 않음 | `#swipe-app` · `#deck-root` · `#deck-card` · `#deck-count` · `#deck-bar` · `#deck-actions` |
| 틴더식 포인터 드래그 물리 | `pointerdown`/`pointermove`/`pointerup` 드래그로 카드가 좌우로 밀리며 **각도 회전 + 붉은 「선 넘음」 / 청록 「괜찮아」 도장이 실시간 반응**, 임계값(`max(72px, 24vw)`) 초과 시 날아가고 다음 카드가 올라옴. 임계값 미만은 제자리 복귀 | `onDeckPointerDown` · `onDeckPointerMove` · `onDeckPointerEnd` · `dragThreshold()` · `#stamp-no` · `#stamp-yes` |
| 되돌리기 · 키보드 | `↺ 되돌리기` 버튼, 키보드 `←`(선 넘음) `→`(괜찮아) `Backspace`/`z`(되돌리기). 입력칸에 포커스가 있거나 카드가 화면 밖이면 무시 | `undoDeck()` · `onDeckKey` |
| 실시간 가중치 반응 | 카드 1장마다 `#deck-react`에 `✕ 선 넘음 · 수면 실측 w 0.739 → 학기 +27.6시간` 반응 줄이 짧게 뜨고, `#deck-gauge`의 선 넘음 장수·누적 장수·학기 손실 시간·금액이 바로 갱신 | `updateDeckGauge()` · `#deck-react` · `#deck-gauge` |
| 8장 완료 → 공유 카드 | 완료 즉시 **한 학기 방 규칙 청구서**로 전환: 4개 큰 숫자(수면·야간 방해 시간 · 총 손실 시간 · 예상 손실 환산 금액 · 야간 기준 초과 박수) → 충돌 위험 TOP 3 → 합의 1순위 → 2인 매칭 링크 → PNG·단톡방 복사·주간 `.ics` → 외부 기준 출처 | `renderBill()` · `#bill-title` · `#bill-stats` · `#bill-top3` · `#bill-first` · `#match-link` · `#save-png` · `#save-ics-weekly` |
| 2인 매칭 비교 뷰 | `#me=<내 답>` 링크로 들어온 룸메가 같은 8장을 스와이프하면 완료 즉시 `#compare-view`: **엇갈린 카드만 `#clash-list`의 붉은 카드**로, 일치 카드는 접힌 `#match-list`로. 두 사람 기준 청구서도 아래에 다시 계산 | `renderCompare()` · `#clash-list .clash-card` · `data-clash-idx` · `#match-list` |
| 2인 링크 바로 열기 | 완료 후 주소가 `#me=<A>&b=<B>`로 바뀌어 같은 링크를 다시 열면 스와이프 없이 비교 뷰가 바로 열림. 이전 4지선다 시절 `#me=&b=` 링크도 그대로 열림 | `finishDeck()` · `route()` |

## 한 학기 방 규칙 청구서 — GenRank 실측 + 공개 기준

GenRank.com 실측은 영역별 위험 가중치 w(0.5 + r/100)뿐이고, 아래 공개 자료의 숫자와 이 앱이 정한 분 단위 방해 시간(가정)을 결합해 **한 학기 누적 시간과 예상 손실 환산 금액**을 계산합니다. 결과 화면과 `#bill` 절에 출처 링크와 "가정" 표시를 그대로 붙입니다.

```
영역 i가 선 넘음(1)일 때 학기 누적 시간 = 가정 분(min_i) × (112일 또는 16주) × w_i ÷ 60
한 학기 총 손실 시간 = Σ(선 넘음 영역) · 예상 손실 환산 = 총 손실 시간 × 10,320원
수면·야간 방해 누적 = (수면 + 소음) 누적 시간 · 야간 기준 초과 박수 = 112박 (수면·소음 중 선 넘음이 있을 때)
충돌 위험 TOP 3 = 선 넘음 영역을 d=100 × w 순으로 정렬 (선 넘음 0개면 w가 큰 3곳을 예방 순위로)
```

**외부 기준 — 공개 자료에서 가져온 숫자 (`data/snapshot.json` 밖, `src/content.json`의 `sources`)**

| 기준 | 값 | 출처 |
|---|---|---|
| 학기 길이 | 16주 = 112일 (2027학년도 1학기 개강 3.2 ~ 종강 6.21, 인하대 16주차 보강주간까지) | [이화여자대학교 2027학사일정](https://www.ewha.ac.kr/ewha/bachelor/calendar2027.do) · [인하대학교 2027학사일정](https://newdept.inha.ac.kr/bbs/naoe/477/197529/artclView.do) |
| 권장 수면 시간 | 청소년(14~17세) 8~10시간 → 기준 8시간(하한) · 13세 이상 최소 8시간 | [대한수면학회](https://www.sleepmed.or.kr/content/info/healthysleep02.html) · [질병관리청 국가건강정보포털](https://health.kdca.go.kr/healthinfo/biz/health/ntcnInfo/healthSourc/thtimtCntnts/thtimtCntntsView.do?thtimt_cntnts_sn=58) |
| 공동주택 야간 소음 기준 | 직접충격 1분 등가소음도 주간 43 / **야간 38 dB(A)** · 공기전달 5분 등가소음도 주간 45 / 야간 40 dB(A) | [국토교통부·환경부 「공동주택 층간소음의 범위와 기준에 관한 규칙」 별표](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lspttninfSeq=114969) (시행 2023-01-02) |
| 최저임금 | 2026년 적용 시간급 10,320원 (고시 제2025-47호) | [최저임금위원회](https://www.minimumwage.go.kr/customer/notice/view.do?bultnId=4657) |

**가정한 방해 시간 — 이 앱이 정한 추정치 (공개 기준과 구분 표시)**

| 영역 | 가정 (1회) | 계산 | 선 넘음일 때 학기 누적 |
|---|---:|---|---:|
| 수면 | 20분 / 1박 | × 112일 × w 0.739 | 27.6시간 |
| 소음 | 15분 / 1박 | × 112일 × w 0.546 | 15.3시간 |
| 냉난방 | 10분 / 1박 | × 112일 × w 0.547 | 10.2시간 |
| 청소 | 25분 / 1주 | × 16주 × w 0.668 | 4.5시간 |
| 빨래·쓰레기 | 20분 / 1주 | × 16주 × w 0.668 | 3.6시간 |
| 야식·배달 | 10분 / 1주 | × 16주 × w 0.553 | 1.5시간 |
| 손님·귀가 | 15분 / 1주 | × 16주 × w 0.506 | 2.0시간 |
| 예산 | 5분 / 1주 | × 16주 × w 0.593 | 0.8시간 |

- 정적 `#bill` 절의 샘플 청구서(내 답 `[선 넘음 × 4 · 괜찮아 × 4]` = `[1,4,1,4,1,4,1,4]`): 수면·야간 방해 **42.9시간** · 총 손실 **53.9시간** · 예상 손실 **556,028원** · 기준 초과 **112박**. 앱의 8장 스와이프 결과·캡처·설명문도 같은 답과 같은 숫자를 씁니다.
- 브라우저의 `computeBill()`(`src/app.js`)과 빌드의 `compute_bill()`(`scripts/build_site.py`)이 같은 식을 씁니다. GenRank 실측 w는 `data/snapshot.json`의 4주 화면별 언급 표와 5주 순위 추이에서 계산합니다.
- 2인 매칭 청구서는 두 사람 답이 **엇갈린 영역**을 선 넘음과 같은 d=100으로 두고 같은 식으로 다시 계산해요.

## 상태 UI — 빈 결과 · 느린 응답 · API 오류 (상태 버튼으로 직접 확인)

상단 `상태` 버튼(`#status-btn`)을 누르면 `#state-sheet`가 열리고, 세 상태를 직접 눌러 실제 화면과 같은 안내·복구 버튼을 확인할 수 있어요.

| 상태 | 화면에 나오는 말 | 복구 동작 |
|---|---|---|
| 빈 결과 (`#state-btn-empty`, `snapStatus='empty'`) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. · 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | [다시 불러오기] `#state-retry` · [마지막 정상 스냅샷으로 복구] `#state-recover` |
| 느린 응답 (`#state-btn-slow`, 1.2초 타이머) | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. | [다시 불러오기] · [마지막 정상 스냅샷으로 복구] |
| API 오류 (`#state-btn-error`, 8초 타임아웃 · 네트워크 실패) | GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. | [다시 불러오기] · [마지막 정상 스냅샷으로 복구] |

- 실제 `data/snapshot.json` 요청에서도 같은 상태가 자동으로 뜹니다: 1.2초 넘으면 느린 응답, 8초 `AbortController` 타임아웃이나 HTTP·네트워크 실패면 `#data-status.is-failed` 배너 + `#retry-data` + `#restore-data`. 복구하면 마지막 정상 스냅샷(`app.lastGood`) 또는 빌드 내장 2026-12-20 실측 위험 가중치로 계산을 이어가요.
- 청구서 화면의 `상태 · 오류 화면 보기` 버튼(`#bill-state-btn`)으로도 같은 시트를 열 수 있고, 어느 상태에서도 합의서 PNG·`.ics`·체크판·판결소는 그대로 동작합니다.

## 핵심 설계 요약

| 영역 | 설계 | 근거·요소 |
|---|---|---|
| 상태 UI · 안정성 | README **맨 위 30줄 안**에 `GET /api/v2/...` 8경로 요약 표 + 스냅샷 기준일 2026-12-20 배치 · 앱에 **빈 결과 / 느린 응답 / API 오류 3가지 상태 UI** 구현(재시도 + 마지막 정상 스냅샷 복구, 상태 버튼으로 직접 확인) | 위 30줄 표 · `#state-sheet` · `renderStateLive()` · `restoreSnapshot()` · `#data-status` |
| 데이터 결합 계산 | GenRank 실측 수면·생활 브랜드 데이터(w)에 **검증 가능한 공개 기준**(학기 16주=112일 · 청소년 권장 수면 8시간 · 공동주택 야간 38 dB(A) · 2026년 최저임금 10,320원)을 결합해 **한 학기 누적 수면·시간·예상 손실 환산 청구서**를 계산·표시. 가정과 공개 기준을 구분 표기 | `#bill` · `#source-table` · `#assume-table` · `computeBill()` · `compute_bill()` |
| 검색 노출 | 48개 브랜드 각각 **`/b/{slug}.html` 단독 정적 페이지** 생성(67 → **115 HTML**). 고유 `<title>`·`<meta name="description">`·`og:image`·브랜드별 GenRank.com 원본 직링크·`<h1>`·카테고리 역링크 | `build_brand_standalone()` · `dist/b/*.html` 48장 · sitemap 114 URL |
| GenRank.com 연결 | README 상단과 화면에 **직접 링크 총개수 149개(고유 73개)** 명시. 카테고리·브랜드·질문 예시 주소 그대로 노출. 주간 자동 갱신은 `scripts/refresh-data.workflow.yml` 사본 준비 상태(시크릿 등록 후 활성화)로 사실 표기 | 첫 HTML 링크 149 · `/b/` 48장 각 1개 원본 링크 · `#week` · 푸터 |
| 디자인과 만듦새 | README 상단에 모바일 390×844 실캡처 5장 링크, 색상표 `#hex`, 글꼴(`Hahmlet`), 반응형 중단점(390/720/900px), 터치 44px · 대비 5.71:1 수록. 6폭 × 8화면 48회 실측(`docs/phone.md`) | 위 캡처 표 · `docs/phone-v180.json` · `scripts/measure_phone.py` |
| 코어 루프 | 풀스크린 갈등 카드 8장을 1초씩 넘기는 **스와이프 매칭 + 한 학기 방 규칙 청구서 + 엇갈린 카드 비교 뷰**. 카드 위 미니 아이콘과 `이 규칙 터지면 학기 +XX.X시간` 뱃지로 첫 화면에서 바로 임팩트를 보여 줌 | `#swipe-app` · `#deck-card` · `#deck-icon` · `#deck-impact` · `renderCompare()` |

## 빠른 실행

```bash
python3 scripts/build_site.py && python3 scripts/verify_site.py    # 정적 빌드(115 HTML · 65 OG) + 검증 **225 / 225 통과**
python3 scripts/test_playwright.py                                 # 브라우저 E2E **85 / 85 통과**
python3 -m http.server 8000 --directory dist                       # http://localhost:8000/ 미리보기
python3 scripts/measure_phone.py                                   # 6폭 × 8화면 = 48회 실측 → docs/phone.md · docs/phone-v180.json
python3 scripts/screenshots_v180.py                                # v18.0.1 화면 캡처 5장 → docs/screenshots/v18-*.png (+ downloads/ 미러)
```

주간 스냅샷 갱신만 따로 돌릴 때: `GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/fetch_snapshot.py` → `python3 scripts/build_site.py` → `python3 scripts/verify_site.py` (아래 "주간 갱신 구조" 참고).

## 사용하는 GenRank API v2 경로

- Base: `https://www.genrank.com/api/v2` · 한국어 `language=ko` · 인증은 `GENRANK_API_KEY` 환경변수만 사용합니다(`scripts/build_data.py`의 `Authorization` 헤더 — 키는 출력·파일·로그·저장소 어디에도 남기지 않음).
- 호출 간격 **2.2초**(`MIN_INTERVAL = 2.2`), 요청 타임아웃 **45초**(`REQUEST_TIMEOUT = 45`), 429/503은 `Retry-After`만큼 대기 후 최대 **4회** 재시도(`MAX_RETRIES = 4`). 원본 응답은 git-ignore된 `data/raw/`에 캐시합니다.
- **한 번의 갱신 = 28회 호출 = 지수 4회 + 카테고리 6곳 × 4회.** 8개 경로는 `data/snapshot.json`의 `fetch.endpoints`에 그대로 기록됩니다(`calls_this_run` 0 · `cache_hits_this_run` 28 · `built_from_cache` true — 2026-12-20 스냅샷은 캐시에서 빌드).
- `{key}` 6개: `products-health-sleep` · `products-home-cleaning` · `services-food` · `places-study-cafes` · `software-entertainment-videostreaming` · `products-home-air`.

| # | 메서드 · 경로 | 호출 횟수 | 스냅샷 저장 필드 (`data/snapshot.json`) | 화면 사용처 |
|---:|---|---:|---|---|
| 1 | `GET /runs?language=ko&weeks=3` | 1 | `week_start` · `previous_week` · `next_week` · `edition` | 측정 주 표기(2026-12-20 · 제2026-52주 · 다음 주 2026-12-27) — 상단 앱바 칩 |
| 2 | `GET /methodology?language=ko` | 1 | `methodology_version` · `methodology_url` · `methodology_next` | 푸터·측정 주 표·판결소 안내(측정 방법 v7.2, 다음 v7.3) |
| 3 | `GET /models?language=ko` | 1 | `surfaces` 메타 | 화면 이름 표기 보조 |
| 4 | `GET /categories?language=ko&limit=1000` | 1 | `categories[].key`·`name`·`name_en`·`level` 검증 | 카테고리 페이지 6곳 |
| 5 | `GET /categories/{key}/rankings?language=ko&limit=8` | 6 | `categories[].brands[]`(순위·지수·지난주 순위·`gr_url`) | 후보 카드 · `/b/` 48장 · 판결소 1·2위 격차 · 합의 1순위 |
| 6 | `GET /categories/{key}/history?language=ko&weeks=5&top=8` | 6 | `categories[].history_weeks` · `brands[].history[]` | 5주 순위 추이 · 4주 변동 `vol` · 실측 발견 |
| 7 | `GET /categories/{key}/questions?language=ko&limit=3` | 6 | `categories[].questions[]`(질문 3개 · `gr_url`) | 질문 링크 18개(카테고리 페이지) |
| 8 | `GET /categories/{key}/matrix?language=ko&limit=8` | 6 | `categories[].matrix`(4주 창 · 6개 화면 × 상위 8개 브랜드 언급 수 · `coverage`) | 화면 분열 `split` · `solo` · 위험지수 `r` · 가중치 `w` · 교차 파생 지표 |
|  | **합계** | **28** | `fetch.endpoints`에 8개 경로 기록 | | |

- **브라우저 쪽 fetch**: 앱은 위 8개 경로를 직접 부르지 않고 `data/snapshot.json` 하나만 불러옵니다(`fetch` 1회). 1.2초 넘으면 "시간이 걸리고 있어요", 8초 타임아웃(`AbortController`) 또는 HTTP·네트워크 실패면 실패 배너 + [다시 불러오기] + [마지막 정상 스냅샷으로 복구]가 뜨고, 결과는 첫 HTML `#bs-state`에 박힌 2026-12-20 실측 위험 가중치로 그대로 계산됩니다. 빌드 타임 갱신이 실패하면 `scripts/build_data.py`는 기존 `data/snapshot.json`을 덮어쓰지 않습니다.

**실패·빈 결과 시 화면 문구 4종 (실제 코드 원문)**

| 상황 | 화면에 나오는 말 |
|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. |
| 느린 응답 (1.2초) | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. |
| 8초 타임아웃 · API 실패 | GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 아래 결과는 빌드에 들어 있는 2026-12-20 측정 주 위험 가중치로 계산했어요. [다시 불러오기] [마지막 정상 스냅샷으로 복구] |

## 모바일 화면 (390×844) · 데스크톱 (1280×800)

| ![v18 첫 화면](docs/screenshots/v18-home-swipe-mobile.png) | ![v18 스와이프 드래그](docs/screenshots/v18-swipe-drag-mobile.png) | ![v18 한 학기 청구서](docs/screenshots/v18-result-bill-mobile.png) | ![v18 오류 상태 UI](docs/screenshots/v18-error-state-mobile.png) |
|---|---|---|---|
| **첫 화면 1 / 8** — 얇은 앱바(반씩 살기 · v18.0.1 · 2026-12-20 · 상태) · 진행률 바 `1 / 8` · 풀스크린 갈등 카드 「새벽 1시 형광등, 켜 둘까요?」 · 상황 미니 SVG 아이콘(형광등) + `이 규칙 터지면 학기 +27.6시간` 뱃지 · 실측 w 0.739 · `✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아` · 누적 게이지 · 서브 탭(방 침범 · 합의서 · 판결) | **스와이프 드래그 중** — 카드가 왼쪽으로 기울고(rotate) 붉은 「선 넘음」 도장이 실시간으로 나타남 · 임계값 넘기면 날아가 다음 카드 | **8장 완료 → 한 학기 방 규칙 청구서** — 제 v18.0.1-20261220-42호 · 42.9시간 · 53.9시간 · 556,028원 · 112박 · 충돌 위험 TOP 3(수면 73.9 · 예산 59.3 · 냉난방 54.7) · 합의 1순위 | **상태 · 오류 화면 미리보기** — 상태 버튼 → API 오류 상태: 8초 타임아웃 안내 + [다시 불러오기] + [마지막 정상 스냅샷으로 복구] |

![v18 데스크톱 첫 화면](docs/screenshots/v18-home-desktop.png)

데스크톱 1280×800 — 중앙 560px 앱 컨테이너 · 풀스크린 카드가 첫 화면(800px) 안에 들어오고 · 하단 서브 탭 3개는 데스크톱에서도 보임 · 키보드 ← → / Backspace·z 로 8장 → 청구서.

- v18.0.1 캡처 5장은 `docs/screenshots/v18-*.png`와 `downloads/v18-*.png`에 같은 파일이 있습니다(`scripts/screenshots_v180.py` — `v18-home-swipe-mobile.png` · `v18-swipe-drag-mobile.png` · `v18-result-bill-mobile.png` · `v18-error-state-mobile.png` · `v18-home-desktop.png`).
- 이전 버전 캡처는 `docs/screenshots/`에 기록용으로 보관합니다 — v17.0.1 13장(`docs/screenshots/v17-home-mobile.png` · `docs/screenshots/v17-quiz-mobile.png` · `docs/screenshots/v17-result-mobile.png` · `docs/screenshots/v17-home-desktop.png` 등), v16.7 10장(`docs/screenshots/v16-7-home-mobile.png` 등), v16.6 7장(`docs/screenshots/v16-6-home-mobile.png` 등), v16.5~v16.2 캡처.

**반응형 실측 표 (`python3 scripts/measure_phone.py`, `docs/phone.md` · `docs/phone-v180.json`)**

Playwright(Chromium)로 폭 **320 · 360 · 390 · 412 · 768 · 1280**에서 화면 8장(첫 화면 스와이프 덱 · 청구서 `#demo=owl` · 방 침범 시뮬레이터 `#simulator` · 판결소 `#court` · 브랜드 단독 `/b/` · 상황 · 카테고리 · 안 될 때 안내)을 매번 다시 잽니다 = **6폭 × 8화면 = 48회**.

| 항목 | v18.0.1 실측값 |
|---|---|
| 가로 넘침 | 48회 중 **0 / 48** (`documentElement.scrollWidth − innerWidth ≤ 1px`) |
| 가장 낮은 단추·입력칸·탭 높이 | **44px** (상태 버튼 `.top-status` 44px, 서브 탭 `.tab` 57px, 스와이프 버튼 `.swipe-btn` 56px, 주요 단추 `.btn` 48px, 침범 칩 `.chip` 48px) |
| 가장 낮은 글자 대비 | **5.71:1** (붉은 「반씩」 도장 `#B03A2E` on 종이 `#FAF9F6`, 기준 4.5:1) · 괜찮아 버튼 `#FFFFFF` on `#1F5C58`, 선 넘음 도장 `#b91c1c` on 흰 카드 6.47:1 · muted `#5F5C55` on 종이 6.33:1 |
| 첫 화면 390×844 (v18.0.1) | 앱바 `#topbar` 높이 45px · `#deck-count` 위 53px · 진행률 바 `#deck-bar` 위 79.8px · 풀스크린 카드 `#deck-card` 위 **117.8px**(높이 561.1px, 아래 끝 678.9px) · `✕ 선 넘음` `#swipe-no` 위 **688.9px**(56px) · `↺ 되돌리기` 56px · `✓ 괜찮아` 56px · `#deck-gauge` 위 752.9px · 하단 서브 탭 `.tabbar` 위 **787px**(높이 57px) |
| 첫 화면 390×844 첫 뷰포트 안 | 앱바 → 진행률 `1 / 8` → 카드 → `선 넘음 / 되돌리기 / 괜찮아` → 누적 게이지 → 서브 탭 — 전부 844px 안에 들어옴 |
| 첫 화면 1280×800 | 중앙 560px 앱 컨테이너 · `#deck-card` 아래 끝 635px · `#deck-gauge` 아래 끝 727px · 서브 탭 3개 표시 |
| 글꼴·행간 | 제목 `Hahmlet` 900 · 카드 질문 `clamp(25px, 7.4vw, 34px)` 행간 1.3 · 본문 산세리프 16px 행간 1.6 |

## 데이터 계산 방식 — 교차 파생 지표

GenRank.com의 개별 카테고리 페이지는 카테고리 하나의 주간 순위·지수·질문만 보여 줍니다. 이 프로젝트는 그 화면을 그대로 옮기지 않고, 6개 화면(GPT-6 Luna · Naver AI Briefing · Claude Haiku 5.5 · Gemini 3.5 Flash-Lite · Google AI Overviews · Naver AI Tab)의 4주 화면별 언급 표(`/categories/{key}/matrix`)와 5주 순위 추이(`/categories/{key}/history`)를 **서로 교차**해 카테고리마다 하나의 숫자로 다시 계산한 뒤, **4^8 = 65,535개 답 조합에 역산해 단순 평균 1순위가 실측 가중 w에서 뒤집히는 484조합(0.7%)**을 찾아냅니다.

```
화면 분열  split = 1 − (상위 8개 브랜드의 평균 화면 커버리지 ÷ 6)
4주 변동   vol   = 평균( min(|이번 주 순위 − 4주 전 순위|, 20) ) ÷ 20
단독 언급  solo  = (1개 화면에서만 언급된 상위 8개 브랜드 수) ÷ 8
생활 갈등 위험지수  r = (split + vol + solo) ÷ 3 × 100          (0~100)
합의 가중치        w = 0.5 + r ÷ 100                           (0.500 ~ 1.500)
싸움 위험 지수  = round( Σ 두 사람 답 차이 dᵢ × wᵢ ÷ Σ wᵢ )     (0~100)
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
- 전체 답 조합 검산: 4^8 = 65,536개 중 차이 0인 1개를 뺀 **65,535개** — 점수가 달라지는 조합 44,111개(67.3%) · 1순위가 달라지는 조합 16,166개(24.7%) · 1~3순위 구성이 달라지는 조합 38,285개(58.4%) · 단순 평균 1순위의 답 차이가 더 컸는데도 실측 가중에서 1순위가 바뀐 조합 **484개(0.7%, 모두 수면 1순위)**.
- **구분**: GenRank 실측은 가중치 w와 원천 지표(순위·지수·화면별 언급 수)이고, 청구서의 분 단위 방해 시간과 시뮬레이터의 거리·방해 시간은 표시용 가정(추정)입니다.
- 계산 코드: `scripts/build_site.py`의 `compute_risk()` · `compute_derived()` · `compute_bill()` · `compute_sim()`, `src/app.js`의 `computePair()` · `computeBill()` · `computeSim()` · `derivedCompareHtml()`.

## 오류 처리

| 오류 종류 | 화면에 나오는 말 | 코드 위치 (`src/app.js`) |
|---|---|---|
| 빈 결과 (두 사람 답 없음) | 결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기] | `renderBill()` → `emptyResultHtml()` |
| 빈 결과 (실측 후보 0개) | 이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요. | `candidatesHtml()` · `dataStatusHtml()` (`snapStatus='empty'`) |
| 느린 응답 (1.2초) · 8초 타임아웃 · API 실패 | GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요. / GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. … [다시 불러오기] [마지막 정상 스냅샷으로 복구] | `loadSnapshot()` (`slowTimer` 1,200ms · `AbortController` 8,000ms) · `dataStatusHtml()` · `restoreSnapshot()` |
| 상태 미리보기 (빈 결과 · 느린 응답 · API 오류) | 상태 · 오류 화면 미리보기 → 위 3가지 상태를 버튼으로 직접 확인·복구 | `openStateSheet()` · `setDemoState()` · `renderStateLive()` |
| 잘못된 공유 링크 (`#me=`, `#b=`) | 공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] | `route()` · `decToken()` (v1. 접두사·base64url·8개 값 1~4 검증) |
| 체크판 `localStorage` 손상·차단 | 저장된 체크판을 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요. | `readBoard()` · `openBoard()` · `saveBoard()` |
| 판결 장부 `localStorage` 손상·차단 | 저장된 판결 장부를 읽을 수 없어 새로 시작할게요. / 이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요. | `readCourtLedger()` · `loadCourtLedger()` · `ledgerHtml()` · `saveCourtVerdict()` |
| 클립보드 복사 차단 | 복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요. (읽기 전용 입력칸 `#chat-fallback` · `#court-chat-fallback`) | `copyChatText()` |
| 지난 방문 기록 `localStorage` 손상 | 지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요. | `readLast()` (`banssik.v16.last` 키만 지우고 새로 저장) |
| 화면 그리기 예외 | 화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요. | `render()` try/catch |

- 같은 안내 표가 첫 화면 `#trouble`과 `guide/trouble.html`에 있습니다.
- 실패해도 청구서·규칙 선택·합의서 PNG·`.ics` 4종·체크판·판결소는 그대로 동작합니다.

## 주간 갱신 구조

- GenRank.com은 매주 일요일 0시(KST)에 새 측정 주를 시작해 월요일 새벽에 결과를 마칩니다. 이 사이트는 **매주 월요일 03:00 KST(UTC 일요일 18:00)**에 GitHub Actions로 새 측정 주를 다시 계산하도록 구성해 두었습니다. 지금 저장소의 `.github/workflows/`에는 구 `weekly-snapshot.yml`만 있고 `refresh-data.yml`은 **사본 `scripts/refresh-data.workflow.yml`로만 준비**된 상태이며, `GENRANK_API_KEY` 시크릿도 아직 등록 전입니다. **GitHub Actions 시크릿(`GENRANK_API_KEY`) 등록·워크플로 활성화 후 매주 월요일 03:00 KST에 자동 실행**되도록 구성되어 있습니다.
- 기준 측정 주 **2026-12-20**(제2026-52주), 다음 측정 주 **2026-12-27**, 측정 방법 v7.2(다음 v7.3). v18.0.1 작업은 로컬 제작이라 추가 API 호출 0회 — 기존 2026-12-20 스냅샷을 그대로 씁니다.
- **다시 찾아오게 하는 장치**: 청구서 완료 시 `localStorage` `banssik.v16.last`에 마지막 청구서 점수·1순위·날짜를 저장(`writeLast('bill', …)`)하고, 다음 방문에 첫 화면 덱 반응 줄 `#deck-react`에 `지난 방문 청구서 점수 N → 오늘 다시 8장을 넘겨 변화를 비교해 보세요.`를, 청구서에는 `#result-last-delta`("지난번 청구서 → 지금")를 보여 줍니다. 주간 재점검 리마인더 `.ics`(`#save-ics-weekly`, `RRULE:FREQ=WEEKLY;BYDAY=MO` · 매주 월요일 08:00 KST), 당번(8주 16 VEVENT)·1개월 뒤 재점검·밤 10시 55분 소등 전 체크 `.ics`, 이번 달 체크판(`banssik.v16.board`), 판결 장부(`banssik.v16.court`), 시뮬레이터 상태(`banssik.v16.sim`) 유지.

## 주요 기능과 화면

| 영역 | 내용 | 코드·요소 |
|---|---|---|
| 앱 셸 · 서브 탭 | 얇은 앱바(브랜드 · `v18.0.1 · 2026-12-20` 칩 · 상태 버튼) + 하단 고정 **서브 탭 3개(방 침범 · 합의서 · 판결)** · 앵커 이동 `#simulator` / `#bill` / `#court` | `#topbar` · `#tabbar` · `#status-btn` · `updateTabs()` |
| 1초 스와이프 덱 | 풀스크린 카드 1~8 · 포인터 드래그 회전·도장 · 임계값 fly-out · `✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아` · 키보드 ← → Backspace·z · 실시간 반응 줄 · 누적 게이지 | `#swipe-app` · `#deck-card` · `#deck-actions` · `swipeDeck()` · `undoDeck()` |
| 한 학기 방 규칙 청구서 | 4개 큰 숫자 · 충돌 위험 TOP 3 · 합의 1순위 · 2인 매칭 링크 · PNG 저장 · 단톡방 문구 복사 · 주간 `.ics` · 외부 기준 출처 6개 · 접어 둔 상세(합의서 미리보기 · 단순 vs 가중 · 주간 체크 · 타협 규칙) | `renderBill()` · `#bill-title` · `#bill-stats` · `#bill-top3` · `#bill-first` · `#bill-more` |
| 2인 매칭 비교 뷰 | 엇갈린 카드만 붉은 카드 · 일치 카드 접힘 · 두 사람 기준 청구서 · `#me=&b=` 링크 바로 열기 | `renderCompare()` · `#clash-list` · `#match-list` |
| 방 침범 시뮬레이터 | 도면 카드 → 큰 점수 → 2열 칩 토글 6종(48px) + `모두 끄기` → 샘플 룸메 3종 → 추천 조항 → 침범 카드 피드 → 4방향 빠른 선택 | `#simulator` · `#hero-plan` · `#hero-score` · `#hero-chips` · `#quick` · `computeSim()` |
| 10초 갈등 판결소 | 사건 6종 × 주장 2 × 상황 3 = 36가지 판결 · 판결 영수증 PNG 1080×1350 · 판결 장부 | `#court` · `guide/court.html` · `courtVerdict()` · `paintReceipt()` |
| 합의서 PNG | 1080px 폭 · 문서 번호 `제 v18.0.1-20261220-42호` · 원형 「반씩」 직인 · 서명란 | `paintContract()` · `saveContractPng()` · `#save-png` |
| `.ics` 4종 | 당번(16 VEVENT, 8주) · 1개월 뒤 재점검 · 밤 10시 55분 소등 전 체크(14일) · 주간 재점검 리마인더 | `buildDutyIcs()` · `buildReviewIcs()` · `buildLightsIcs()` · `buildWeeklyIcs()` |
| 공유·복사 | 2인 매칭 링크 복사 · 단톡방 문구 복사 · 판결 요약 복사 · `navigator.share` · 수동 복사칸 | `#copy-match-link` · `#copy-chat-result` · `#copy-court-btn` |
| 체크판·판결 장부 | 이번 달 주차별 청소·쓰레기·빨래·환기 체크 · 규칙 체크 · 판결 횟수·양보 균형 | `#board` · `banssik.v16.board` · `banssik.v16.court` |

**디자인 토큰** (`src/styles.css` — 모든 페이지 첫 HTML `<style>`에 전체 CSS 인라인)

```css
--paper: #FAF9F6;   --card: #FFFFFF;    --paper-2: #F1EFE8;   --muted: #5F5C55;
--ink: #181816;     --line: #E7E4DC;    --hair: #DDDAD2;      --hair-strong: #B9B5A9;
--stamp: #B03A2E;   --danger: #b91c1c;  --teal: #1F5C58;
--display: "Hahmlet", "Noto Serif KR", serif;   --sans: "Pretendard", "Noto Sans KR", sans-serif;
```

- 앱 카드 모서리 스케일 6~22px · pill 999px · 원형 50% (그 밖의 값 0) · **그림자 0 · 그라데이션 0 · 이모지 0**(단, v18.0.1 하단 버튼 문자의 `✕ ✓ ↺`는 UI 기호로 허용) · 무채색 도면 + 활성 침범에만 경고 `#b91c1c`.

## 페이지 구성과 주소 구조

- 정적 HTML **115개** = 첫 화면 1 + 상황 8(`situations/*.html`) + 카테고리 6(`c/*.html`) + `c/` 브랜드 48 + **`/b/` 브랜드 단독 48(`b/{slug}.html`)** + 안내 3(`guide/*.html`) + `404.html` 1.
- `sitemap.xml` **114 URL**(404 제외, `/b/` 48 포함) · `robots.txt` Allow + Sitemap · `meta robots noindex` 0 · OG 이미지 **65장**(1200×630, `/b/` 48장은 브랜드별 기존 OG 이미지 재사용).
- 전 페이지 **고유 `<title>` 115 / 115** · `<meta name="description">` 115 / 115 · `rel="canonical"` 115 / 115 · `og:image` 115 / 115 · `<html lang="ko">` · `<h1>`.
- 모든 페이지 첫 HTML `<style>` 안에 전체 CSS 인라인 — `verify_site.py`가 115개 파일을 전수 검사합니다.

| 페이지 유형 (수) | 주소 예 | 내용 |
|---|---|---|
| 첫 화면 (1) | `/index.html` | 1초 스와이프 덱 + 정적 `#bill` 설명·샘플·외부 기준 표 + `#simulator` + `#court` + 발견 5건·측정 주·교차 파생 지표·카테고리 6곳·상황 링크·안 될 때 표 |
| 브랜드 단독 (48) | `/b/컴포럽-프리미엄-암막-수면안대.html` | 브랜드 하나만 따로 여는 단독 페이지 — 고유 title·description·og:image·`<h1>`·GenRank.com 원본 직링크(`#b-gr-origin`·`#b-gr-url`)·5주 추이·화면 언급·카테고리 역링크 |
| 상황 (8) | `/situations/sleep.html` | 생활 갈등 상황별 규칙·실측 후보·FAQ(JSON-LD) |
| 카테고리 (6) | `/c/products-health-sleep.html` | 상위 8개 브랜드·5주 추이·6개 화면 언급 표·질문 3개·r·w |
| 브랜드 상세 (48) | `/c/products-health-sleep/<브랜드>.html` | 순위·지수·4주 화면 언급·원본 링크 |
| 판결소 안내 (1) | `/guide/court.html` | 사건 6종 실측 근거 표·36가지 판결 기준·영수증 형식 |
| 사용 안내 (1) | `/guide/how-it-works.html` | v18 사용법(1초 스와이프·청구서·공개 기준·상태 UI)·가중치 공식·주간 재점검·개인정보 |
| 안 될 때 안내 (1) | `/guide/trouble.html` | 화면에 나오는 말·코드 위치 |
| 404 (1) | `/404.html` | 첫 화면 복귀 링크 |

- 첫 HTML(JS 없이)에 GenRank.com 직접 링크 **149개(고유 73개: 카테고리 6 · 브랜드 48 · 질문 18 · 방법론 1)** — 문 아래 카테고리 6 · 시뮬레이터 · 발견 카드 숫자 옆 · 교차 파생 표 · 카테고리 6 · 브랜드 48 · 질문 18 · 홈 숫자 카드 3스탯 · `#knock-foot` · `#qs-src` · `#derived` 실제 예 · 덱 카드 1 `#deck-src` · 방법론·출처 링크. 예: `https://www.genrank.com/ko-kr/c/products-health-sleep` · `https://www.genrank.com/methodology?hl=ko`. `/b/` 48장은 각 페이지에 자기 브랜드 원본 직링크 1개씩(48개 전부 서로 다름).

## 검증

| 검사 | 결과 |
|---|---|
| `python3 scripts/verify_site.py` | **225 / 225 통과** — 115 HTML(첫 화면 1 · 상황 8 · 카테고리 6 · c/ 브랜드 48 · /b/ 단독 48 · 안내 3 · 404 1) · 고유 title/description 115/115 · OG 파일 115/115 · sitemap 114 URL · 내부 링크 전수 · v18.0.1 첫 화면(앱바 v18.0.1 · 2026-12-20 · 진행률 1 / 8 · 카드 1 「새벽 1시 형광등, 켜 둘까요?」 · 미니 SVG 아이콘 `#deck-icon` + `이 규칙 터지면 학기 +27.6시간` 뱃지 `#deck-impact` · ✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아 · 서브 탭 3개) · #bill 외부 기준 6개 URL·가정 표·샘플 42.9/53.9/556,028/112 · 상태 시트(빈 결과·느린 응답·API 오류) · app.js 스와이프 함수(pointer·키보드·undo·computeBill·renderBill·renderCompare·deckCardTopHtml) · 첫 HTML 직링크 149(고유 73) · /b/ 48장 단독 검증 · README 상단 30줄 · phone-v180.json · v18 캡처 5장 · 설명문 초안 · 금지·지시문 표현 15종 0건 |
| `python3 scripts/test_playwright.py` | **85 / 85 통과** — 모바일 390×844 · 데스크톱 1280×800: 카드 1 미니 SVG 아이콘 + `이 규칙 터지면 학기 +27.6시간` 뱃지 · 실제 pointer 드래그(틸트·도장·임계값·복귀) · `←`/`→` 키보드 · `Backspace`/`z` · `↺ 되돌리기` · 8장 → 청구서(42.9/53.9/556,028/112 · TOP 3 수면·예산·냉난방 · 합의 1순위 · 외부 기준 6링크) · PNG·주간 `.ics` 다운로드 · 2인 매칭 링크 → 상대 8장 → 엇갈린 카드 3장 붉은 카드 비교 뷰 · `#me=&b=` 바로 열기 · 상태 시트 3상태 + 복구 · 실제 fetch 실패 → 재시도 복구 · `/b/` 48장 HTTP 200 · 보존 자산(시뮬레이터·판결소) · JS 오류 0 |
| `python3 scripts/measure_phone.py` | 6폭 × 8화면 = 48회: 가로 넘침 **0 / 48**, 최소 터치 **44px**, 최소 대비 **5.71:1**, `#deck-card` 위 117.8px(아래 끝 678.9px) · `#swipe-no` 위 688.9px(56px) · `.tabbar` 위 787px(57px) |
| 메타 고유성 | `<title>` 115 / 115 · `<meta name="description">` 115 / 115 · `canonical` 115 / 115 · `og:image` 115 / 115(파일 65장) |
| API 키 노출 | dist·src·data·scripts·README 전체에서 GenRank API 키 토큰 **0건**, `data/snapshot.json`에 인증 토큰 **0건** |
| 지시문·금지 표현 | README · dist 115 HTML/자산 · src · docs · scripts 전체에서 지정 표현 15종 **0건** |
| 이모지 | HTML·JS·CSS·JSON·XML·SVG·txt **0건**(v18 버튼 기호 `✕ ✓ ↺` 제외) |

## 폴더 구조

```
projects/ban-ssik-v16/                 (git 브랜치 v18-swipe-engine — v17-app-ux 0c1c8df 분기, main·이전 브랜치 보존)
  data/snapshot.json                   GenRank.com API v2 실측 6 카테고리 + 4주 화면 매트릭스 (기준 주 2026-12-20)
  data/raw/                            API 원본 캐시 (git-ignore)
  src/content.json                     8 영역·규칙·샘플 3종·침범 칩 6종·판결소 정의 + v18 deck(8 카드) · bill(16주·112일·8시간·38 dB·10,320원·가정 분) · sources(6 공개 자료)
  src/app.js                           클라이언트 앱 (v18 스와이프 엔진 · computeBill · renderBill · renderCompare · 상태 UI · 기존 시뮬레이터·판결소·PNG·.ics)
  src/styles.css                       앱 스타일 (v18 덱·청구서·상태 시트·/b/ 문서 + 기존 시뮬레이터·판결소, 모든 페이지 첫 HTML <style>에 인라인)
  scripts/build_site.py                dist/ 정적 사이트 빌더 (115 HTML, compute_risk·compute_derived·compute_findings·compute_sim·compute_court·compute_bill, /b/ 48장, OG 65장)
  scripts/og_images.py                 OG 이미지 1200×630 생성 (65장)
  scripts/verify_site.py               정적 검증 (v18.0.1 — 225 항목)
  scripts/test_playwright.py           E2E (v18.0.1 — 85 항목)
  scripts/measure_phone.py             폭 6개 × 화면 8장 측정 → docs/phone.md · docs/phone-v180.json
  scripts/screenshots_v180.py          v18.0.1 화면 캡처 5장 → docs/screenshots/v18-*.png (+ downloads/ 미러)
  scripts/refresh-data.workflow.yml    .github/workflows/refresh-data.yml 저장소 사본
  .github/workflows/deploy-pages.yml   main push 시 GitHub Pages 배포 (변경하지 않음)
  docs/phone.md                        폭별 측정표 · 390×844 좌표표
  docs/phone-v180.json                 v18.0.1 390×844 실측 좌표 (12개 요소) · phone-v170·v167·v166·v165·v164.json 보관
  docs/screenshots/v18-*.png           v18.0.1 스크린샷 5장 (v17·v16-7~v16-2 캡처 보관)
  dist/                                빌드 결과물 (GitHub Pages 배포 대상, v18.0.1 = main 배포본)
```

- 작업 브랜치 `v18-swipe-engine` — `v17-app-ux`(`0c1c8df`)에서 분기해 v18.0.1 작업을 마치고 `main`에 머지했습니다. 이전 브랜치는 그대로 보존.
- v18.0.1은 `main` 머지 → `git push` → GitHub Pages 자동 배포(`deploy-pages`)로 라이브에 반영했고, GenRank 개발 트랙 0249 재제출과 YouTube `hyojune ahn` 전체 공개 업로드를 마쳤습니다.
- `.github/workflows/` 파일은 변경하지 않았습니다. GenRank API 추가 호출 0회(기존 2026-12-20 스냅샷 재사용).

## 변경 기록

- **v18.0.1 (이 버전)**: 3가지 보완 — ① 샘플 청구서 숫자 통일(정적 `#bill` 샘플을 앱·캡처와 같은 답 `[1,4,1,4,1,4,1,4]` → **42.9시간 · 53.9시간 · 556,028원 · 112박** 하나로) ② README 제목·문구를 중립적인 기능·설계 소개 중심으로 정리 ③ 갈등 카드 8장 위쪽에 상황별 **미니 SVG 아이콘**(형광등·청소기·이어폰·배달·에어컨·현관문·지갑·세탁기, 2px 라인·듀오톤·그림자·그라데이션 0)과 **`이 규칙 터지면 학기 +XX.X시간` 영향 뱃지**(붉은 `is-high` / 청록 `is-low`) 추가 · 문서 번호 `제 v18.0.1-20261220-42호` · v18.0.1 캡처 5장.
- **v18.0**: 시스템 전면 개편 — 첫 화면 풀스크린 **1초 스와이프 매칭 엔진**(pointer 드래그 회전·실시간 도장·임계값 fly-out · `✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아` · 키보드 `←`/`→`/`Backspace`/`z` · 실시간 가중치 반응·누적 게이지) · 8장 완료 즉시 **한 학기 방 규칙 청구서**(충돌 위험 TOP 3 · 합의 1순위 · 수면·야간 방해 누적 · 총 손실 시간 · 최저임금 환산 · 야간 38 dB(A) 기준 박수 · 2인 매칭 링크 · PNG · 주간 `.ics`) · **2인 매칭 비교 뷰**(엇갈린 카드만 붉은 카드) · **`/b/{slug}.html` 브랜드 단독 48장**(67 → 115 HTML, sitemap 114) · **빈 결과/느린 응답/API 오류 상태 UI + 상태 버튼 + 마지막 정상 스냅샷 복구** · 공개 기준 6개 출처(학사일정 16주·권장 수면 8시간·층간소음 38 dB(A)·최저임금 10,320원) 결합 · README 상단 30줄 요약 · 문서 번호 `제 v18.0-20261220-42호` · 첫 HTML 직링크 147 → **149개** · 기존 자산 전부 보존.
- **v17.0.1**: 대형 앱 UX 보완 — 데스크톱 CTA 겹침 수정 · 숫자 3스탯 원본 링크 · `#derived-hook` · 캐러셀 2번 대비 문장 · 직링크 147개 · 문서 번호 `제 v17.0.1-20261220-42호`.
- **v17.0**: 대형 앱 UX 리디자인 — 상단 앱바 + 하단 4탭 + Sticky CTA + 1화면 1질문 설문(→ v18.0에서 스와이프 덱으로 교체) + 인스타 피드식 결과 카드·캐러셀 + 앱 카드 모서리.
- **v16.7**: 교차 파생 지표 전면화(65,535개 답 조합 검산) · 주간 재점검 리마인더 `.ics` · 재방문 비교 · `scripts/fetch_snapshot.py`.
- **v16.6**: 무채색 도면 위 침대 1 활성 침범만 `#b91c1c` · 도면 눈금 체감 단위 · 원버튼 단톡방 문구 복사.
- **v16.5**: 문 아래 6개 카테고리 r 미니 요약 · 숫자 옆 GenRank.com 원본 직링크.
- **v16.4**: 똑똑 방 문 · 4방향 빠른 선택 · 평면도 라벨 겹침 0건 · 소등 전 체크 `.ics`.
- **v16.3**: 10초 방 침범 시뮬레이터 · 10초 갈등 판결소 · 판결 영수증 PNG · 등기 감성 합의서 PNG.
- **v16.2**: 실측 위험 가중치 r·w · 실측 발견 5건 · GenRank 직링크 · 주간 갱신 워크플로.

## 아직 하지 않은 것

- `.github/workflows/refresh-data.yml` 웹 UI 업로드(`scripts/refresh-data.workflow.yml` 사본) · 옛 `weekly-snapshot.yml` 삭제
- `GENRANK_API_KEY` GitHub Actions Secret 등록 — 등록·활성화 전까지 주간 자동 갱신 워크플로는 실행되지 않음(저장소 설정에서 수동)
