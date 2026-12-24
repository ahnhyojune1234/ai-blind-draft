/* 면접 패스 (v12) — 3분 기업 훈련 & 1분 답변 조립기 — client logic (vanilla JS, no dependencies)
 *
 * Flow: pick a company -> 핵심 3턴 실전 훈련
 *   1턴 「우리 회사 경쟁사, 어디라고 생각하세요?」 — 4지선다 → 실제 co_top 동반 언급을 ‘경쟁사 차별화 답변 포인트’로 공개
 *   2턴 「핵심 사실 체크」 — 18개 프로필은 핵심 사업(Q1) + GenRank 실측 근거, 그 외는 GenRank 실측 순위·변동
 *   3턴 「실전 질문 답변 체크」 — 18개 프로필은 실제 면접 질문 형식(Q4), 그 외는 같은 카테고리 내 위치 체크
 * -> 내 면접 피드백 리포트(면접 준비도 % · X/3 완료 · 1분 답변 핵심 키워드 3개 · 경쟁사 차별화 메모 · 보완 포인트 · 실측 3칸)
 *    + 친구에게 도전장(?challenge={slug}&sync={pct}&turns={correct}) + 피드백 카드 PNG(1080×1350)
 *    + .ics 면접 복습 일정 + A4 1장 치트시트 + localStorage 「내 면접 준비함」
 *
 * Honest data split (never blurred):
 *   - GenRank.com API v2 실측 (data/snapshot.json): 이번 주 순위·점수, 지난주 대비 변동,
 *     동반 언급 경쟁사(co_top: answers/surfaces/questions), AI 6곳별 언급 횟수(surfaces[]),
 *     최근 4주 점수 추세(history[]), AI 6곳 중 언급한 곳 수. -> 1턴·2턴(비프로필)·3턴(비프로필)·피드백 리포트 지표.
 *   - 공개 정보 기반 참고 (src/company_profiles.json): 핵심 사업·키워드 요약, 2턴 핵심 사실(Q1)·3턴 실전 질문(Q4) (18개 프로필).
 *   - Any entity without a curated profile gets an honest GenRank-derived 3턴 (no invented facts).
 *
 * Zero new API calls: everything is computed from the cached snapshot already in the page.
 * Never renders cited source domains on the feedback report, and never uses
 * misleading recommendation-frequency copy.
 */
(function () {
  'use strict';

  var TOTAL_TURNS = 3;
  var FETCH_TIMEOUT_MS = 8000; // v13: 8s AbortController timeout + retry + skeleton/offline banner
  var NOTICE_DISMISS_KEY = 'ai-interview-quiz:notice-dismissed';
  var STORE_KEY = 'ai-interview-quiz:v5:store';
  var BANNED_WORDS = ['필립모리스', 'kt&g', 'bat', '담배'];
  var MILESTONES = [
    { day: -7, code: 'D-7', title: '경쟁사 차별화', desc: '1턴 경쟁사 차별화 + 차별점 한 문장 정리 (20분)' },
    { day: -3, code: 'D-3', title: '답변 조립기 다듬기', desc: '1분 답변 조립기 3문장 소리 내어 3번 말해 보기 (20분)' },
    { day: -1, code: 'D-1', title: '50문제+ 취약 복습', desc: '심화 50문제+에서 틀린 취약 주제만 다시 풀기 (40분)' },
    { day: 0, code: '당일', title: 'A4 1장 치트시트', desc: '인쇄한 A4 1장 치트시트만 훑고 입장 (10분)' }
  ];
  var CHECKLIST = [
    { key: 'core', label: '핵심 사업 암기' },
    { key: 'rival', label: '경쟁사 차별점 정리' },
    { key: 'answer', label: '모의 질문 답변 작성' }
  ];
  var DRILL_TOPICS = [
    { key: 'bias', label: '언급 지표' },
    { key: 'rival', label: '경쟁사' },
    { key: 'compare', label: '카테고리 비교' },
    { key: 'weekly', label: '주간 흐름' },
    { key: 'core', label: '면접 핵심' }
  ];
  var DRILL_MIN_FEEDBACK = 10;

  // ------------------------------------------------------------------ utils
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function ce(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function clear(node) { while (node && node.firstChild) node.removeChild(node.firstChild); return node; }
  function fmt1(x) { return (Math.round((Number(x) + Number.EPSILON) * 10) / 10).toFixed(1); }
  function fmtRatio(r) { return (Math.round(r * 10) / 10).toFixed(1); }
  function mmdd(ws) {
    var p = String(ws || '').split('-');
    if (p.length !== 3) return String(ws || '');
    var d = parseInt(p[2], 10);
    return parseInt(p[1], 10) + '.' + (d < 10 ? '0' + d : String(d));
  }
  function hhmm() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    var h = d.getUTCHours(), m = d.getUTCMinutes();
    return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m;
  }
  function isBanned(name) {
    var low = String(name || '').toLowerCase();
    return BANNED_WORDS.some(function (w) { return low.indexOf(w) !== -1; });
  }
  function hasBatchim(word) {
    if (!word) return false;
    var s = String(word);
    var code = s.charCodeAt(s.length - 1);
    if (code >= 0xAC00 && code <= 0xD7A3) return (code - 0xAC00) % 28 !== 0;
    return false;
  }
  function withParticle(word, vowelForm, consForm) {
    return word + (hasBatchim(word) ? consForm : vowelForm);
  }
  function quote(name) { return '‘' + name + '’'; }
  function josa(word, afterCons, afterVowel) { return String(word) + (hasBatchim(word) ? afterCons : afterVowel); }
  function qj(name, afterCons, afterVowel) { return '‘' + name + '’' + (hasBatchim(name) ? afterCons : afterVowel); }

  // ------------------------------------------------------- deterministic rng
  function fnv1a(str) {
    var h = 2166136261 >>> 0;
    for (var i = 0; i < str.length; i++) {
      h = (h ^ str.charCodeAt(i)) >>> 0;
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }
  function lcg(seedInt) {
    var s = seedInt >>> 0;
    return function () {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }
  function shuffledOrder(n, seedStr) {
    var rng = lcg(fnv1a(seedStr));
    var arr = [];
    for (var i = 0; i < n; i++) arr.push(i);
    for (var a = n - 1; a > 0; a--) {
      var j = Math.floor(rng() * (a + 1));
      var t = arr[a]; arr[a] = arr[j]; arr[j] = t;
    }
    return arr;
  }
  function shuffledChoices(texts, answerIdx, seedStr) {
    var order = shuffledOrder(texts.length, seedStr);
    var out = order.map(function (i) { return { text: texts[i], correct: i === answerIdx }; });
    var ai = 0;
    out.forEach(function (c, i) { if (c.correct) ai = i; });
    return { choices: out, answerIndex: ai };
  }

  // ------------------------------------------------------- GenRank helpers
  function prevRankOf(brand) {
    if (brand.previous_rank !== null && brand.previous_rank !== undefined) return brand.previous_rank;
    var hist = brand.history || [];
    for (var i = hist.length - 2; i >= 0; i--) {
      if (hist[i] && hist[i].rank !== null && hist[i].rank !== undefined) return hist[i].rank;
    }
    return null;
  }
  function trendInfo(brand) {
    var prev = prevRankOf(brand);
    if (prev === null) {
      return { kind: 'new', word: '신규', long: '이번 주 ' + brand.rank + '위로 신규 진입', short: '신규 진입 ' + brand.rank + '위' };
    }
    if (brand.rank < prev) {
      return { kind: 'up', word: '상승', long: '지난주 ' + prev + '위 → 이번 주 ' + brand.rank + '위 상승', short: '지난주 ' + prev + '위 → ' + brand.rank + '위 상승' };
    }
    if (brand.rank > prev) {
      return { kind: 'down', word: '하락', long: '지난주 ' + prev + '위 → 이번 주 ' + brand.rank + '위 하락', short: '지난주 ' + prev + '위 → ' + brand.rank + '위 하락' };
    }
    return { kind: 'same', word: '유지', long: '지난주와 같은 ' + brand.rank + '위 유지', short: '지난주와 같은 ' + brand.rank + '위 유지' };
  }
  function coMentionsFor(cat, brand) {
    var out = [], seen = {};
    var pairs = [];
    (cat.co_pairs || []).forEach(function (e) {
      if (e.a === brand.id) pairs.push({ answers: e.answers, name: e.b_name });
      else if (e.b === brand.id) pairs.push({ answers: e.answers, name: e.a_name });
    });
    pairs.sort(function (x, y) { return y.answers - x.answers || (x.name < y.name ? -1 : 1); });
    pairs.forEach(function (p) {
      if (p.name && p.name !== brand.name && !seen[p.name]) { out.push(p); seen[p.name] = true; }
    });
    if (brand.co_top && brand.co_top.name && !seen[brand.co_top.name]) {
      out.push({ name: brand.co_top.name, answers: brand.co_top.answers || 0 });
      seen[brand.co_top.name] = true;
    }
    return out.slice(0, 2);
  }
  function surfsText(brand) {
    if (brand.ai_surfaces >= brand.ai_surfaces_total) return 'AI ' + brand.ai_surfaces_total + '곳 모두 언급';
    return 'AI ' + brand.ai_surfaces_total + '곳 중 ' + brand.ai_surfaces + '곳 언급';
  }
  function findPoolBrand(cat, nameOrId) {
    var pool = cat.pool || [];
    for (var i = 0; i < pool.length; i++) {
      if (pool[i].name === nameOrId || pool[i].id === nameOrId || pool[i].slug === nameOrId) return pool[i];
    }
    return null;
  }
  function scoreDeltaOf(brand) {
    var h = brand.history || [];
    if (h.length < 2) return null;
    var cur = h[h.length - 1], prev = h[h.length - 2];
    if (!cur || !prev || cur.score === null || cur.score === undefined || prev.score === null || prev.score === undefined) return null;
    return { delta: cur.score - prev.score, prev: prev.score, cur: cur.score, week: cur.week_start };
  }
  function sdText(sd) {
    if (!sd) return '—';
    if (sd.delta > 0.05) return '▲ ' + fmt1(sd.delta) + '점';
    if (sd.delta < -0.05) return '▼ ' + fmt1(Math.abs(sd.delta)) + '점';
    return '유지 0.0점';
  }
  // AI 6곳 언급 분포 — brand.surfaces[] is the cached matrix row for this brand.
  function aiSpreadOf(brand) {
    var list = (brand.surfaces || []).filter(function (s) {
      return s && typeof s.mentions === 'number' && isFinite(s.mentions) && s.label;
    });
    if (list.length < 2) return null;
    var total = 0;
    list.forEach(function (s) { total += s.mentions; });
    var avg = total / list.length;
    var maxS = list[0], minS = list[0];
    list.forEach(function (s) {
      if (s.mentions > maxS.mentions) maxS = s;
      if (s.mentions < minS.mentions) minS = s;
    });
    var active = list.filter(function (s) { return s.mentions >= avg; }).length;
    return {
      total: list.length, active: active, low: list.length - active,
      spread: maxS.mentions - minS.mentions, max: maxS, min: minS, avg: avg, list: list
    };
  }
  function trend4Of(brand) {
    var h = (brand.history || []).filter(function (p) {
      return p && typeof p.score === 'number' && isFinite(p.score) && p.week_start;
    });
    if (h.length < 2) return null;
    var pts = h.slice(-4);
    var first = pts[0], last = pts[pts.length - 1];
    return { points: pts, first: first, last: last, delta: last.score - first.score };
  }
  function delta4Text(d) {
    if (d > 0.05) return '+' + fmt1(d) + '점';
    if (d < -0.05) return '-' + fmt1(Math.abs(d)) + '점';
    return '0.0점';
  }
  function bothSurfaces(a, b) {
    var total = 0, both = 0;
    (a.surfaces || []).forEach(function (cell) {
      total += 1;
      var other = null;
      (b.surfaces || []).forEach(function (c2) { if (c2.model_id === cell.model_id) other = c2; });
      if (cell.mentions > 0 && other && other.mentions > 0) both += 1;
    });
    return { both: both, total: total || a.ai_surfaces_total || 6 };
  }
  function dataInsight(cat, brand) {
    var pool = cat.pool || [];
    var maxScore = 0;
    pool.forEach(function (b) { if (b.score > maxScore) maxScore = b.score; });
    if (!(maxScore > 0)) maxScore = brand.score || 1;
    var ct = (brand.co_top && brand.co_top.name) ? brand.co_top : null;
    var rival = ct ? findPoolBrand(cat, ct.name) : null;
    if (rival && (rival.name === brand.name || isBanned(rival.name))) rival = null;
    var above = null, below = null;
    pool.forEach(function (b) {
      if (b.rank === brand.rank - 1) above = b;
      if (b.rank === brand.rank + 1) below = b;
    });
    if (above && isBanned(above.name)) above = null;
    if (below && isBanned(below.name)) below = null;
    var peer = null, relation = 'none', answers = 0;
    if (rival) { peer = rival; relation = 'co'; answers = ct.answers || 0; }
    else if (above) { peer = above; relation = 'near'; }
    else if (below) { peer = below; relation = 'near'; }
    var gap = peer ? brand.score - peer.score : 0;
    var pct = (peer && peer.score) ? (gap / peer.score) * 100 : 0;
    var both = peer ? bothSurfaces(brand, peer) : { both: 0, total: brand.ai_surfaces_total || 6 };
    var sd = scoreDeltaOf(brand);
    var tr = trendInfo(brand);
    var rows = [{ name: brand.name, score: brand.score, self: true, rank: brand.rank }];
    if (peer) rows.push({ name: peer.name, score: peer.score, self: false, rank: peer.rank });
    var extra = null;
    if (above && (!peer || above.name !== peer.name)) extra = above;
    else if (below && (!peer || below.name !== peer.name)) extra = below;
    if (extra && extra.name !== brand.name) rows.push({ name: extra.name, score: extra.score, self: false, rank: extra.rank, extra: true });
    rows.sort(function (x, y) { return y.score - x.score || (x.self ? -1 : y.self ? 1 : 0); });
    rows.forEach(function (r) { r.width = Math.max(5, Math.min(100, Math.round((r.score / maxScore) * 100))); });

    var gapAbs = Math.abs(gap).toFixed(1);
    var pctAbs = Math.abs(pct).toFixed(1);
    var line;
    if (relation === 'co') {
      if (gap >= 0) {
        line = qj(brand.name, '과', '와') + ' ' + qj(peer.name, '이', '가') + ' AI 답변 ' + answers +
          '개에서 함께 언급됐어요. 점수는 ' + gapAbs + '점(' + pctAbs + '%) 앞서요. 면접에서 ‘' + peer.name + '’ 대비 차별점을 준비하세요.';
      } else {
        line = qj(brand.name, '과', '와') + ' ' + qj(peer.name, '이', '가') + ' AI 답변 ' + answers +
          '개에서 함께 언급됐어요. 점수는 ' + qj(peer.name, '이', '가') + ' ' + gapAbs + '점(' + pctAbs +
          '%) 앞서요. 면접에서 ‘왜 우리가 아닌지’에 답할 차별점을 준비하세요.';
      }
    } else if (relation === 'near') {
      line = '같은 카테고리 순위 이웃 ‘' + peer.name + '’(' + peer.rank + '위) 대비 점수 차 ' + gapAbs + '점(' + pctAbs +
        '%). 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점(' + tr.word + '). 면접에서 ‘' + peer.name + '’ 대비 차별점을 준비하세요.';
    } else {
      line = '이 카테고리에서 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + tr.word +
        '. 지난주 대비 변화와 ' + surfsText(brand) + '를 면접 답변 근거로 준비하세요.';
    }
    return {
      peer: peer, relation: relation, answers: answers, gap: gap, pct: pct, gapAbs: gapAbs, pctAbs: pctAbs,
      both: both, sd: sd, tr: tr, rows: rows, line: line, maxScore: maxScore, extra: extra,
      aiSpread: aiSpreadOf(brand), trend4: trend4Of(brand)
    };
  }
  // =====================================================================
  // v12: 독자 계산 인사이트 — 경쟁사 묶임 지수(rival lock) + 4주 흐름 성향
  //   build_site.py enrich_with_graph()가 캐시된 GenRank 4주 그래프
  //   (2026-11-29~2026-12-20)에서 미리 계산해 둔 brand.co_top.lock /
  //   brand.momentum 을 그대로 읽는다 (브라우저 계산·API 호출 없음).
  //   묶임 지수(%) = shared ÷ (self + rival − shared) × 100 (0~100%).
  //   한 주 언급 수(mentions_total)은 측정 창이 달라 분모로 쓰지 않는다.
  // =====================================================================
  function lockTypeLabel(kind) {
    return kind === 'focus' ? '비교 집중형' : kind === 'broad' ? '독립 인지도형' : '기록 없음';
  }
  function lockAdvice(kind, rivalName) {
    if (kind === 'focus') return '다른 지원자와 달리 ‘' + rivalName + '’과 직접 비교하는 질문이 나올 가능성이 높아요. 차별화 한 문장을 꼭 준비하세요.';
    if (kind === 'broad') return '단일 경쟁사보다 산업 전반의 역할과 최근 성과를 묻는 질문이 중심이 되기 쉬워요.';
    return '이번 주 동반 언급 경쟁사 기록이 없어요. 산업 전반의 역할과 최근 성과를 묻는 질문이 중심이 되기 쉬워요.';
  }
  function rivalLockInfo(cat, brand) {
    var ct = (brand && brand.co_top) ? brand.co_top : null;
    var lk = (ct && ct.lock && typeof ct.lock.pct === 'number') ? ct.lock : null;
    if (!lk) {
      return {
        has: false, pct: null, pctTxt: '—', type: 'none', typeLabel: '기록 없음',
        rivalName: (ct && ct.name) ? ct.name : '',
        advice: lockAdvice('none', (ct && ct.name) ? ct.name : ''),
        median: null, delta: null, rank: null, n: null, tied: false,
        shared: null, self: null, rival: null, union: null, windowFrom: null, windowTo: null
      };
    }
    return {
      has: true, pct: lk.pct, pctTxt: Number(lk.pct).toFixed(1), type: lk.type,
      typeLabel: lockTypeLabel(lk.type), rivalName: ct.name,
      shared: lk.shared, self: lk.self, rival: lk.rival, union: lk.union,
      median: typeof lk.median === 'number' ? lk.median : null,
      delta: typeof lk.delta === 'number' ? lk.delta : null,
      rank: lk.rank, n: lk.n, tied: !!lk.tied,
      windowFrom: lk.window_from, windowTo: lk.window_to,
      advice: lockAdvice(lk.type, ct.name)
    };
  }
  function lockBadgeText(cat, brand) {
    var lk = rivalLockInfo(cat, brand);
    if (!lk.has) return '경쟁사 기록 없음';
    if (lk.type === 'focus') return lk.rivalName + ' 동반 ' + Math.round(lk.pct) + '%';
    return '독립 인지도형 · 동반 ' + Math.round(lk.pct) + '%';
  }
  function serialNo() {
    var ed = String(SNAP.edition || '');
    if (/^\d{4}-\d{2}$/.test(ed)) ed = ed.slice(0, 4) + '-W' + ed.slice(5);
    return 'NO. ' + (CONFIG.participant || '0249') + ' · ' + ed;
  }
  function momentumText(brand) {
    var m = (brand && brand.momentum) ? brand.momentum : null;
    if (!m || m.change_pct === null || m.change_pct === undefined) return '';
    var sign = m.change_pct >= 0 ? '+' : '';
    return m.label + ' · 최근 4주 점수 ' + sign + m.change_pct + '% · 변동폭 ' + m.range_pct + '%';
  }

  // ---- 1분 답변 조립기: 3개 칩 그룹(강점 · 차별화 · 직무) → 3문장 초안
  function answerBuilderOptions(cat, brand, p, lk) {
    var ins = dataInsight(cat, brand);
    var mom = (brand && brand.momentum) ? brand.momentum : null;
    var strength = [];
    if (p && p.keywords && p.keywords.length) strength.push(p.keywords.slice(0, 3).join(' · '));
    if (brand.ai_surfaces && brand.ai_surfaces_total) {
      strength.push(brand.ai_surfaces === brand.ai_surfaces_total
        ? 'AI ' + brand.ai_surfaces_total + '곳 모두에서 언급되는 존재감'
        : 'AI ' + brand.ai_surfaces_total + '곳 중 ' + brand.ai_surfaces + '곳에서 언급되는 존재감');
    }
    if (mom && mom.change_pct !== null && mom.change_pct !== undefined) {
      var msign = mom.change_pct >= 0 ? '+' : '';
      if (mom.label === '급상승형') strength.push('최근 4주 점수 ' + msign + mom.change_pct + '% 급성장세');
      else if (mom.label === '변동형') strength.push('최근 4주 ' + mom.range_pct + '% 변동을 딛고 ' + cat.name + ' ' + brand.rank + '위');
      else strength.push('최근 4주 흔들림 없는 ' + cat.name + ' ' + brand.rank + '위 실적');
    }
    var sOut = [];
    strength.forEach(function (t) { if (t && sOut.indexOf(t) === -1) sOut.push(t); });
    var sFill = [cat.name + ' ' + brand.rank + '위 실적', 'AI ' + brand.ai_surfaces + '/' + brand.ai_surfaces_total + '곳 언급 존재감',
      '이번 주 ' + fmt1(brand.score) + '점 실적', cat.name + ' 상위권'];
    for (var i = 0; sOut.length < 3 && i < sFill.length; i++) if (sOut.indexOf(sFill[i]) === -1) sOut.push(sFill[i]);

    var diff = [];
    if (lk && lk.has) diff.push('‘' + lk.rivalName + '’와 4주 답변 ' + Math.round(lk.pct) + '% 공동 언급');
    if (ins.peer) diff.push('‘' + ins.peer.name + '’ 대비 ' + (ins.gap >= 0 ? '앞서는' : '뒤지는') + ' 점수 격차 ' + ins.gapAbs + '점');
    if (ins.both && ins.both.both) diff.push('AI ' + ins.both.total + '곳 중 ' + ins.both.both + '곳에서 함께 언급');
    var dFill = [cat.name + ' ' + brand.rank + '위 차별화', '이번 주 ' + fmt1(brand.score) + '점 · ' + ins.tr.word, 'AI ' + brand.ai_surfaces + '곳 언급'];
    for (var j = 0; diff.length < 3 && j < dFill.length; j++) if (diff.indexOf(dFill[j]) === -1) diff.push(dFill[j]);

    var role = ['데이터 기반 문제 해결', '현장 중심 실행', '협업과 소통'];
    return { strength: sOut.slice(0, 3), diff: diff.slice(0, 3), role: role };
  }
  function assembleAnswer(cat, brand, p, sel) {
    var opts = answerBuilderOptions(cat, brand, p, rivalLockInfo(cat, brand));
    var s = opts.strength[sel.s] || opts.strength[0];
    var d = opts.diff[sel.d] || opts.diff[0];
    var r = opts.role[sel.r] || opts.role[0];
    var s1 = '저는 ‘' + brand.name + '’의 ' + josa(s, '을', '를') + ' 핵심 강점으로 봅니다.';
    var s2 = '특히 ' + d + ' 부분을 차별화 포인트로 강조하겠습니다.';
    var s3 = '입사 후에는 ' + r + ' 역량으로 ‘' + brand.name + '’의 ' + (p && p.sector ? p.sector : cat.name) + ' 현장에 바로 기여하겠습니다.';
    return [s1, s2, s3];
  }
  function draftSelFor(qid) {
    var d = (store.drafts || {})[qid];
    if (!d || typeof d !== 'object') d = {};
    return { s: (d.s === 1 || d.s === 2) ? d.s : 0, d: (d.d === 1 || d.d === 2) ? d.d : 0, r: (d.r === 1 || d.r === 2) ? d.r : 0 };
  }
  function saveDraftSel(qid, sel) {
    if (!STORE_OK) return;
    if (!store.drafts) store.drafts = {};
    store.drafts[qid] = { s: sel.s, d: sel.d, r: sel.r, at: Date.now() };
    persist();
  }
  function currentAnswerDraft() {
    if (!state.brand || !state.cat) return '';
    return assembleAnswer(state.cat, state.brand, state.profile, draftSelFor(companyQueryId())).join(' ');
  }

  // inline 4-week sparkline (1-color coral SVG path, values straight from trend4Of).
  var SVG_NS = 'http://www.w3.org/2000/svg';
  function svgNode(tag, attrs) {
    var n = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, String(attrs[k])); });
    return n;
  }
  function sparkGeometry(pts) {
    var W = 260, H = 54, padX = 10, padTop = 12, padBottom = 10;
    var scores = pts.map(function (p) { return p.score; });
    var min = Math.min.apply(null, scores), max = Math.max.apply(null, scores);
    var span = max - min;
    var innerW = W - padX * 2, innerH = H - padTop - padBottom;
    var coords = pts.map(function (p, i) {
      var x = pts.length <= 1 ? padX + innerW / 2 : padX + (innerW * i) / (pts.length - 1);
      var y = span > 0.0001 ? padTop + innerH * (1 - (p.score - min) / span) : padTop + innerH / 2;
      return { x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, score: p.score, week: p.week_start };
    });
    return { W: W, H: H, padX: padX, coords: coords, min: min, max: max };
  }
  function sparkSvg(pts) {
    var g = sparkGeometry(pts);
    var svg = svgNode('svg', {
      viewBox: '0 0 ' + g.W + ' ' + g.H, role: 'img', focusable: 'false',
      'aria-label': '최근 4주 점수 추세: ' + pts.map(function (p) {
        return mmdd(p.week_start) + ' ' + fmt1(p.score) + '점';
      }).join(' → ') + ' (' + delta4Text(pts[pts.length - 1].score - pts[0].score) + ')'
    });
    svg.appendChild(svgNode('line', {
      class: 'spark__base', x1: g.padX, x2: g.W - g.padX, y1: g.H - 6, y2: g.H - 6, 'stroke-width': 1
    }));
    svg.appendChild(svgNode('polyline', {
      class: 'spark__line', fill: 'none', 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round',
      points: g.coords.map(function (c) { return c.x + ',' + c.y; }).join(' ')
    }));
    g.coords.forEach(function (c, i) {
      svg.appendChild(svgNode('circle', {
        class: 'spark__dot' + (i === g.coords.length - 1 ? ' is-last' : ''),
        cx: c.x, cy: c.y, r: i === g.coords.length - 1 ? 3.8 : 3, 'stroke-width': 2
      }));
    });
    return svg;
  }
  function rivalChallengeList(cat, brand, rivals) {
    var out = [], seen = {};
    seen[brand.name] = true;
    (rivals || []).forEach(function (r) {
      var b = findPoolBrand(cat, r.name);
      if (b && !seen[b.name] && !isBanned(b.name)) { out.push({ brand: b, relation: 'co', answers: r.answers }); seen[b.name] = true; }
    });
    if (!out.length) {
      var cands = (cat.pool || []).filter(function (b) { return b.name !== brand.name && !isBanned(b.name); });
      cands.sort(function (x, y) { return Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank); });
      cands.slice(0, 2).forEach(function (b) { out.push({ brand: b, relation: 'near' }); });
    }
    return out.slice(0, 2);
  }

  // =====================================================================
  // v11: GenRank 언급 지표 + 3턴 실전 면접 훈련 빌더
  //   모든 수치는 캐시된 snapshot.json의 brand/cat 필드에서만 계산한다.
  // =====================================================================
  function biasInfo(brand) {
    var cells = (brand.surfaces || []).filter(function (s) {
      return s && typeof s.mentions === 'number' && isFinite(s.mentions) && s.label;
    });
    if (cells.length < 2) return null;
    var maxM = -1, minM = Infinity;
    cells.forEach(function (s) {
      if (s.mentions > maxM) maxM = s.mentions;
      if (s.mentions < minM) minM = s.mentions;
    });
    var tops = cells.filter(function (s) { return s.mentions === maxM; });
    var lows = cells.filter(function (s) { return s.mentions === minM; });
    // Representative high: brand.top_surface when it matches max, else deterministic label order.
    var high = null;
    if (brand.top_surface && brand.top_surface.label) {
      high = tops.filter(function (s) { return s.label === brand.top_surface.label; })[0] || null;
    }
    if (!high) {
      high = tops.slice().sort(function (a, b) { return a.label < b.label ? -1 : a.label > b.label ? 1 : 0; })[0];
    }
    // Representative low: deterministic label order; never the same surface as high unless all equal.
    var lowCands = lows.slice().sort(function (a, b) { return a.label < b.label ? -1 : a.label > b.label ? 1 : 0; });
    var low = null;
    for (var i = 0; i < lowCands.length; i++) {
      if (lowCands[i].label !== high.label) { low = lowCands[i]; break; }
    }
    if (!low) low = lowCands[0];
    var total = cells.length;
    var trials = high.trials || low.trials || 0;
    var spread = maxM - minM;
    var equal = maxM === minM;
    var ratio = minM > 0 ? maxM / minM : null;
    var bucket;
    if (equal) bucket = 'equal';
    else if (minM === 0 || (ratio !== null && ratio >= 2)) bucket = 'x2';
    else if (ratio !== null && ratio >= 1.3) bucket = 'x13';
    else bucket = 'near';
    var sorted = cells.slice().sort(function (a, b) {
      return b.mentions - a.mentions || (a.label < b.label ? -1 : a.label > b.label ? 1 : 0);
    });
    return {
      cells: cells, sorted: sorted, total: total, trials: trials,
      maxM: maxM, minM: minM, spread: spread, equal: equal, ratio: ratio,
      high: high, low: low, tops: tops, lows: lows,
      highTied: tops.length > 1, lowTied: lows.length > 1, bucket: bucket
    };
  }
  function mentionOneLiner(b) {
    if (b.equal) return 'AI ' + b.total + '곳 모두 ' + b.maxM + '/' + b.trials + '회로 고르게 언급했어요.';
    if (b.minM === 0) return '‘' + b.high.label + '’ ' + b.maxM + '/' + b.trials + '회 · ‘' + b.low.label + '’ 0/' + b.trials + '회 언급했어요.';
    return '‘' + b.high.label + '’ ' + b.maxM + '/' + b.trials + '회 · ‘' + b.low.label + '’ ' + b.minM + '/' + b.trials + '회 언급했어요.';
  }
  function biasShortText(b) {
    if (b.equal) return '모두 ' + b.maxM + '회';
    if (b.minM === 0) return b.maxM + '회 vs 0회';
    return b.maxM + '회 vs ' + b.minM + '회';
  }
  function biasOneLiner(b) {
    return mentionOneLiner(b);
  }
  function biasTieNote(b) {
    if (b.equal) return '';
    var bits = [];
    if (b.highTied) bits.push(b.maxM + '회 공동 ' + b.tops.length + '곳(' + b.tops.map(function (s) { return s.label; }).join('·') + ')');
    if (b.lowTied) bits.push(b.minM + '회 공동 ' + b.lows.length + '곳(' + b.lows.map(function (s) { return s.label; }).join('·') + ')');
    return bits.length ? ' · ' + bits.join(' · ') : '';
  }
  function evidenceCells(cat, brand) {
    var tr = trendInfo(brand);
    var sd = scoreDeltaOf(brand);
    return [
      { k: '이번 주 순위', v: brand.rank + '위 · ' + fmt1(brand.score) + '점' },
      { k: '지난주 대비', v: sd ? sdText(sd) : tr.word },
      { k: '언급 지표', v: 'AI ' + brand.ai_surfaces_total + '곳 중 ' + brand.ai_surfaces + '곳 · ' + brand.mentions_total + '/' + brand.trials_total + '회' }
    ];
  }

  // ---- Turn 1: 경쟁사 (실제 co_top 동반 언급)
  function buildTurn1(cat, brand) {
    var ct = (brand.co_top && brand.co_top.name) ? brand.co_top : null;
    var correctName = null, fallback = false, fb = null;
    if (ct) {
      correctName = ct.name;
    } else {
      fallback = true;
      var cands = (cat.pool || []).filter(function (b) { return b.id !== brand.id && !isBanned(b.name) && b.name !== brand.name; });
      cands.sort(function (x, y) {
        return Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank) ||
          Math.abs(x.score - brand.score) - Math.abs(y.score - brand.score) ||
          (x.name < y.name ? -1 : 1);
      });
      fb = cands[0] || null;
      correctName = fb ? fb.name : null;
    }
    var seedBase = 'v10:t1:' + cat.key + ':' + brand.id;
    var distract = (cat.pool || []).filter(function (b) {
      return b.id !== brand.id && b.name !== correctName && b.name !== brand.name && !isBanned(b.name);
    });
    var tie = {};
    distract.forEach(function (b) { tie[b.id] = fnv1a(seedBase + ':tie:' + b.id) % 101; });
    distract.sort(function (x, y) {
      var xa = coAnswersBetween(cat, brand, x), ya = coAnswersBetween(cat, brand, y);
      return ya - xa || Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank) || tie[x.id] - tie[y.id];
    });
    var wrongNames = distract.slice(0, 3).map(function (b) { return b.name; });
    while (wrongNames.length < 3) wrongNames.push('후보 ' + (wrongNames.length + 1));
    var texts = [correctName].concat(wrongNames);
    var sh = shuffledChoices(texts, 0, seedBase + ':shuffle');

    function reveal(correct) {
      if (ct) {
        var dir = correct ? '정확해요!' : '흥미롭네요.';
        var title = (correct ? '정확해요!' : '흥미롭네요.') + ' 실제 면접에서 자주 함께 비교되는 경쟁사는 ' + correctName + '입니다 (' +
          brand.name + ' × ' + correctName + ' · ' + ct.answers + '건 동반 언급). 이 회사와 차별점을 1분 답변에 넣어 보세요.';
        var text = 'GenRank 실측 · 동반 언급 답변 ' + ct.answers + '건 · surfaces ' + ct.surfaces + ' · questions ' + ct.questions +
          ' · 측정 주 ' + cat.week_start + '.';
        return {
          title: title, text: text, linkText: 'GenRank에서 ‘' + correctName + '’ 원본 보기 ↗',
          linkUrl: ct.gr_url || (fb && fb.gr_url) || brand.gr_url, tone: correct ? 'ok' : 'bad'
        };
      }
      var nbr = fb;
      var t2 = correct
        ? '정확해요! 이번 주 ‘' + brand.name + '’의 동반 언급 1위 기록은 없지만, 같은 카테고리 순위 이웃은 ' + qj(correctName, '이에요', '예요') + '.'
        : '흥미롭네요. 이번 주 ‘' + brand.name + '’의 동반 언급 1위 기록은 없고, 같은 카테고리 순위 이웃은 ' + qj(correctName, '이에요', '예요') + '.';
      var d2 = nbr
        ? 'GenRank 실측 · 동반 언급 기록 없음(0건) · 순위 이웃 기준 ' + nbr.rank + '위 · ' + fmt1(nbr.score) + '점 · 측정 주 ' + cat.week_start + '.'
        : 'GenRank 실측 · 이번 주 동반 언급 기록이 없어요.';
      return { title: t2, text: d2, linkText: 'GenRank에서 ‘' + brand.name + '’ 원본 보기 ↗', linkUrl: nbr ? nbr.gr_url : brand.gr_url, tone: correct ? 'ok' : 'bad' };
    }
    return {
      index: 0, seedId: cat.key + ':' + brand.id + ':turn1',
      kicker: '면접관 · 1턴',
      label: '1턴 · 경쟁사 차별화',
      question: '우리 회사 경쟁사, 어디라고 생각하세요?',
      context: '지원 회사 ‘' + brand.name + '’ · 같은 카테고리 ' + texts.length + '곳 중 하나',
      choices: sh.choices, answerIndex: sh.answerIndex,
      answerText: correctName,
      source: 'genrank',
      fallback: fallback,
      meta: { correctName: correctName, answers: ct ? ct.answers : null, surfaces: ct ? ct.surfaces : null, questions: ct ? ct.questions : null },
      brief: function () {
        if (ct) return '면접 차별화 포인트: ' + correctName + ' (답변 ' + ct.answers + '건 동반 언급 · surfaces ' + ct.surfaces + ' · questions ' + ct.questions + ')';
        return '동반 언급 1위 기록 없음 → 순위 이웃 ' + correctName + ' 기준';
      },
      reveal: reveal
    };
  }
  function coAnswersBetween(cat, brand, other) {
    var best = 0;
    (cat.co_pairs || []).forEach(function (e) {
      if ((e.a === brand.id && e.b === other.id) || (e.b === brand.id && e.a === other.id)) {
        if (e.answers > best) best = e.answers;
      }
    });
    return best;
  }

  // ---- Turn 2: 시장 관심도·핵심 사실 체크
  //   18개 프로필: 핵심 사업·특징(Q1, 공개 정보 기반) + GenRank 실측 근거
  //   그 외 브랜드: 이번 주 GenRank 순위·지난주 대비 변동(실측) + GenRank 실측 근거
  function buildTurn2(cat, brand, profile) {
    var seedBase = 'v11:t2:' + cat.key + ':' + brand.id;
    var ev = evidenceCells(cat, brand);
    if (profile && profile.q1 && profile.q1.choices && profile.q1.choices.length >= 2) {
      var q1 = profile.q1;
      var texts1 = q1.choices.slice();
      var sh1 = shuffledChoices(texts1, q1.answer, seedBase + ':shuffle');
      var ans1 = q1.choices[q1.answer];
      return {
        index: 1, seedId: cat.key + ':' + brand.id + ':turn2',
        kicker: '면접관 · 2턴', label: '2턴 · 핵심 사실 체크',
        question: q1.question,
        context: '공개 정보 기반 · 핵심 사업·특징 (지원 회사 ‘' + brand.name + '’)',
        choices: sh1.choices, answerIndex: sh1.answerIndex, answerText: ans1,
        source: 'profile',
        brief: function () { var t = ans1.length > 36 ? ans1.slice(0, 36) + '…' : ans1; return '공개 정보 기반 핵심 사업 · 정답: ' + t; },
        reveal: function (correct) {
          return {
            title: correct ? '정확해요! 핵심 사업을 정확히 짚었어요.' : '아쉬워요 — 정답은 ‘' + ans1 + '’',
            text: q1.explain + ' (공개 정보 기반 참고) · GenRank 실측: 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + trendInfo(brand).long + '.',
            linkText: 'GenRank에서 ‘' + brand.name + '’ 이번 주 실측 보기 ↗', linkUrl: brand.gr_url,
            tone: correct ? 'ok' : 'bad', evidence: ev
          };
        }
      };
    }
    var tr = q3Trend(brand);
    var right = q3Label(brand.rank, tr.kind, tr.step);
    var wrong = q3WrongLabels(cat, brand, tr.kind);
    var sh2 = shuffledChoices([right].concat(wrong), 0, seedBase + ':shuffle');
    var explain2 = tr.prev === null
      ? '지난주 순위 기록 없이 이번 주 ' + brand.rank + '위 신규 진입 · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.'
      : (tr.kind === 'same'
        ? '지난주 ' + tr.prev + '위 → 이번 주 ' + brand.rank + '위 (지난주와 같은 ' + brand.rank + '위 유지) · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.'
        : '지난주 ' + tr.prev + '위 → 이번 주 ' + brand.rank + '위 (' + tr.step + '계단 ' + (tr.kind === 'up' ? '상승' : '하락') +
          ') · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.');
    return {
      index: 1, seedId: cat.key + ':' + brand.id + ':turn2',
      kicker: '면접관 · 2턴', label: '2턴 · 시장 관심도 체크',
      question: '시장 관심도 체크 — 이번 주 ' + brand.name + '의 GenRank 순위와 지난주 대비 변동은?',
      context: 'GenRank 실측 · 측정 주 ' + cat.week_start + ' · ' + cat.name,
      choices: sh2.choices, answerIndex: sh2.answerIndex, answerText: right,
      source: 'genrank', meta: { fallback: false },
      brief: function () { return 'GenRank 실측: ' + right + ' · ' + fmt1(brand.score) + '점'; },
      reveal: function (correct) {
        return {
          title: correct ? '정확해요! 시장 관심도를 정확히 짚었어요.' : '아쉬워요 — 정답은 ‘' + right + '’',
          text: explain2,
          linkText: 'GenRank에서 ‘' + brand.name + '’ 원본 보기 ↗', linkUrl: brand.gr_url,
          tone: correct ? 'ok' : 'bad', evidence: ev
        };
      }
    };
  }

  // ---- Turn 3: 실전 질문 답변 체크
  function q3Trend(brand) {
    var prev = prevRankOf(brand);
    if (prev === null) return { kind: 'new', step: 0, prev: null };
    if (brand.rank === prev) return { kind: 'same', step: 0, prev: prev };
    if (brand.rank < prev) return { kind: 'up', step: prev - brand.rank, prev: prev };
    return { kind: 'down', step: brand.rank - prev, prev: prev };
  }
  function q3Label(rank, kind, step) {
    if (kind === 'new') return rank + '위 · 신규 진입';
    if (kind === 'same') return rank + '위 · 지난주와 유지';
    return rank + '위 · 지난주 대비 ' + step + '계단 ' + (kind === 'up' ? '상승' : '하락');
  }
  function q3WrongLabels(cat, brand, trueKind) {
    var seedBase = cat.key + ':' + brand.id + ':t3';
    var rng = lcg(fnv1a(seedBase + ':move'));
    var R = brand.rank;
    var others = [];
    for (var r = 1; r <= 8; r++) if (r !== R) others.push(r);
    var tie = {};
    others.forEach(function (n) { tie[n] = fnv1a(seedBase + ':rank:' + n) % 101; });
    others.sort(function (a, b) { return Math.abs(a - R) - Math.abs(b - R) || tie[a] - tie[b]; });
    var near = others.slice(0, 4);
    var order = shuffledOrder(near.length, seedBase + ':picks');
    var ranks = order.slice(0, 3).map(function (i) { return near[i]; }).sort(function (a, b) { return a - b; });
    var avail = ['up', 'down', 'same'].filter(function (k) { return k !== trueKind; });
    var bag;
    if (avail.length >= 3) bag = shuffledOrder(3, seedBase + ':kinds').map(function (i) { return avail[i]; });
    else {
      var first = rng() < 0.5 ? 0 : 1;
      bag = [avail[first], avail[1 - first], avail[rng() < 0.5 ? 0 : 1]];
    }
    bag = shuffledOrder(3, seedBase + ':bag').map(function (i) { return bag[i]; });
    var out = [];
    ranks.forEach(function (n, i) {
      var k = bag[i];
      if (k === 'down' && n < 2) k = 'up';
      var step = 0;
      if (k === 'up') step = rng() < 0.3 ? 2 : 1;
      else if (k === 'down') step = (n >= 3 && rng() < 0.3) ? 2 : 1;
      out.push(q3Label(n, k, step));
    });
    return out;
  }
  function buildTurn3(cat, brand, profile) {
    var seedBase = 'v11:t3:' + cat.key + ':' + brand.id;
    if (profile && profile.q4 && brand.co_top && brand.co_top.name === profile.q4.rival) {
      var q = profile.q4;
      var texts = q.choices.slice();
      var sh = shuffledChoices(texts, q.answer, seedBase + ':shuffle');
      var qText = q.question.replace('{rival}', brand.co_top.name);
      var ansText = q.choices[q.answer];
      return {
        index: 2, seedId: cat.key + ':' + brand.id + ':turn3',
        kicker: '면접관 · 3턴', label: '3턴 · 실전 질문 답변',
        question: qText,
        context: '공개 정보 기반 · 실제 면접 질문 형식 (지원 회사 ‘' + brand.name + '’)',
        choices: sh.choices, answerIndex: sh.answerIndex, answerText: ansText,
        source: 'profile',
        brief: function () { var t = ansText.length > 36 ? ansText.slice(0, 36) + '…' : ansText; return '공개 정보 기반 실전 질문 · 정답: ' + t; },
        reveal: function (correct) {
          return {
            title: correct ? '정확해요! 실전 질문 답변을 정확히 골랐어요.' : '아쉬워요 — 정답은 ‘' + ansText + '’',
            text: q.explain + ' (공개 정보 기반 참고)',
            linkText: 'GenRank에서 ‘' + brand.name + '’ 이번 주 실측 보기 ↗', linkUrl: brand.gr_url,
            tone: correct ? 'ok' : 'bad'
          };
        }
      };
    }
    // Non-profile: practical preparation check grounded in real category standing.
    var higher = (cat.pool || []).filter(function (b) { return b.id !== brand.id && b.rank < brand.rank && !isBanned(b.name); });
    higher.sort(function (a, b) { return a.rank - b.rank; });
    var nHigher = higher.length;
    var right = nHigher + '곳';
    var poolCount = (cat.pool || []).length;
    var cands = [];
    for (var v = 0; v < poolCount; v++) if (v !== nHigher) cands.push(v);
    cands.sort(function (a, b) { return Math.abs(a - nHigher) - Math.abs(b - nHigher) || a - b; });
    var wrong3 = cands.slice(0, 3).map(function (x) { return x + '곳'; });
    var sh3 = shuffledChoices([right].concat(wrong3), 0, seedBase + ':shuffle');
    var higherTxt = higher.length ? higher.map(function (b) { return b.name + '(' + b.rank + '위)'; }).join(', ') : '';
    var explain3 = nHigher > 0
      ? '이번 주 ' + brand.name + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점. 바로 위에는 ' + higherTxt + ' — 같은 카테고리에서 순위가 더 높은 곳은 ' + nHigher + '곳이에요 (GenRank 실측 · 측정 주 ' + cat.week_start + ').'
      : '이번 주 ' + brand.name + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 — 같은 카테고리 ' + poolCount + '곳 중 가장 높은 순위예요 (GenRank 실측 · 측정 주 ' + cat.week_start + ').';
    return {
      index: 2, seedId: cat.key + ':' + brand.id + ':turn3',
      kicker: '면접관 · 3턴', label: '3턴 · 실전 질문 답변',
      question: '면접 준비 체크 — 같은 카테고리 ' + poolCount + '곳 중 ‘' + brand.name + '’(' + brand.rank + '위)보다 순위가 높은 회사는 모두 몇 곳?',
      context: 'GenRank 실측 · 측정 주 ' + cat.week_start + ' · ' + cat.name,
      choices: sh3.choices, answerIndex: sh3.answerIndex, answerText: right,
      source: 'genrank',
      brief: function () { return 'GenRank 실측: 같은 카테고리 ' + poolCount + '곳 중 상위 ' + nHigher + '곳 · 이번 주 ' + brand.rank + '위'; },
      reveal: function (correct) {
        return {
          title: correct ? '정확해요! 같은 카테고리 내 위치를 정확히 짚었어요.' : '아쉬워요 — 정답은 ‘' + right + '’',
          text: explain3,
          linkText: 'GenRank에서 ‘' + brand.name + '’ 원본 보기 ↗', linkUrl: brand.gr_url,
          tone: correct ? 'ok' : 'bad'
        };
      }
    };
  }
  function buildInterview(cat, brand, profile) {
    var turns = [buildTurn1(cat, brand), buildTurn2(cat, brand, profile), buildTurn3(cat, brand, profile)];
    return { turns: turns, bias: biasInfo(brand) };
  }

  // =====================================================================
  // v11 심화 연습: 회사별 50문제+ 데이터 문항 은행 (모두 캐시 스냅샷·프로필에서 결정적 생성)
  //   주제 5개: 언급 지표 / 경쟁사 / 카테고리 비교 / 주간 흐름 / 면접 핵심
  //   모든 문항은 정답 1개(단일 선택) · 중복 문항 0 · 출처 배지(GenRank 실측 / 공개 정보 기반).
  // =====================================================================
  function drillSourceLabel(q) { return q.source === 'profile' ? '공개 정보 기반' : 'GenRank 실측'; }
  function numericDistractors(value, k, minVal) {
    var min = (minVal === undefined) ? 0 : minVal;
    var cands = [];
    var deltas = [1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 8, -8, 10, -10, 12, -12, 15, -15, 20, -20];
    deltas.forEach(function (d) {
      var v = value + d;
      if (v >= min && v !== value && cands.indexOf(v) === -1) cands.push(v);
    });
    [Math.round(value / 2), Math.round(value * 1.5), Math.round(value * 2)].forEach(function (v) {
      if (v >= min && v !== value && cands.indexOf(v) === -1) cands.push(v);
    });
    cands.sort(function (a, b) { return Math.abs(a - value) - Math.abs(b - value) || a - b; });
    return cands.slice(0, k);
  }
  function moveLabelOf(rank, prev) {
    if (prev === null || prev === undefined) return rank + '위 · 신규 진입';
    if (rank === prev) return rank + '위 · 지난주와 유지';
    if (rank < prev) return rank + '위 · ' + (prev - rank) + '계단 상승';
    return rank + '위 · ' + (rank - prev) + '계단 하락';
  }
  function wrongMoveLabels(rank, prev, seedStr) {
    var correct = moveLabelOf(rank, prev);
    var all = [];
    [rank - 1, rank, rank + 1, rank - 2, rank + 2].forEach(function (r) {
      if (r < 1 || r > 8) return;
      [prev - 1, prev, prev + 1].forEach(function (p) {
        if (p === null || p < 1 || p > 8) return;
        var lab = moveLabelOf(r, p);
        if (lab !== correct && all.indexOf(lab) === -1) all.push(lab);
      });
    });
    var order = shuffledOrder(all.length, seedStr);
    return order.slice(0, 3).map(function (i) { return all[i]; });
  }
  function deltaLabelOf(v) {
    if (v > 0.05) return '▲ ' + fmt1(v) + '점';
    if (v < -0.05) return '▼ ' + fmt1(Math.abs(v)) + '점';
    return '유지 0.0점';
  }

  function buildDrill(cat, brand, profile) {
    var qs = [];
    var seen = {};
    var seq = 0;
    function norm(t) { return String(t || '').replace(/\s+/g, ' ').trim(); }
    function addQ(topic, source, question, context, choiceTexts, answerIdx, explain) {
      var qt = norm(question);
      if (!qt || seen[qt]) return false;
      var uniq = [];
      choiceTexts.forEach(function (c) {
        var t = norm(c);
        if (t && uniq.indexOf(t) === -1) uniq.push(t);
      });
      var correctText = norm(choiceTexts[answerIdx]);
      var correctPos = uniq.indexOf(correctText);
      if (correctPos === -1 || uniq.length < 2) return false;
      var seed = 'drill:' + cat.key + ':' + brand.id + ':' + topic + ':' + seq;
      var sh = shuffledChoices(uniq, correctPos, seed);
      seq += 1;
      seen[qt] = true;
      var topicObj = DRILL_TOPICS.filter(function (t) { return t.key === topic; })[0];
      qs.push({
        id: 'q' + seq, topic: topic, topicLabel: topicObj ? topicObj.label : topic,
        source: source, question: qt, context: context || '',
        choices: sh.choices, answerIndex: sh.answerIndex,
        correctText: uniq[correctPos], explain: explain || ''
      });
      return true;
    }

    // ---------------------------------------------------------- 1) 언급 지표
    var cells = (brand.surfaces || []).filter(function (s) {
      return s && typeof s.mentions === 'number' && s.label && (s.trials || 0) > 0;
    });
    var bias = biasInfo(brand);
    for (var i = 0; i < cells.length; i++) {
      for (var j = i + 1; j < cells.length; j++) {
        var A = cells[i], B = cells[j];
        var eq = A.mentions === B.mentions;
        var winnerLabel = eq ? ('두 AI가 같다 (' + A.mentions + '회)') : (A.mentions > B.mentions ? A.label : B.label);
        addQ('bias', 'genrank',
          qj(brand.name, '을', '를') + ' 언급 횟수가 더 많은 AI는? — ' + A.label + ' vs ' + B.label,
          'GenRank 언급 지표 · 1:1 언급 횟수 · 각 ' + A.trials + '회 질문 기준',
          [A.label, B.label, '두 AI가 같다'], eq ? 2 : (A.mentions > B.mentions ? 0 : 1),
          'GenRank 실측 · ' + A.label + ' ' + A.mentions + '/' + A.trials + '회 vs ' + B.label + ' ' + B.mentions + '/' + B.trials + '회 (측정 주 ' + cat.week_start + ').');
      }
    }
    if (bias) {
      var labels = cells.map(function (s) { return s.label; });
      if (bias.tops.length === 1) {
        var top = bias.tops[0];
        var otherLabels = labels.filter(function (l) { return l !== top.label; });
        var orderT = shuffledOrder(otherLabels.length, 'drill:top:' + cat.key + ':' + brand.id).slice(0, 3);
        addQ('bias', 'genrank', qj(brand.name, '을', '를') + ' 가장 많이 언급한 AI는?',
          'AI ' + bias.total + '곳 언급 횟수 · 측정 주 ' + cat.week_start,
          [top.label].concat(orderT.map(function (k) { return otherLabels[k]; })), 0,
          'GenRank 실측 · ' + top.label + ' ' + top.mentions + '/' + top.trials + '회로 가장 많아요.');
      }
      if (bias.lows.length === 1) {
        var low = bias.lows[0];
        var otherLabels2 = labels.filter(function (l) { return l !== low.label; });
        var orderL = shuffledOrder(otherLabels2.length, 'drill:low:' + cat.key + ':' + brand.id).slice(0, 3);
        addQ('bias', 'genrank', qj(brand.name, '을', '를') + ' 가장 적게 언급한 AI는?',
          'AI ' + bias.total + '곳 언급 횟수 · 측정 주 ' + cat.week_start,
          [low.label].concat(orderL.map(function (k) { return otherLabels2[k]; })), 0,
          'GenRank 실측 · ' + low.label + ' ' + low.mentions + '/' + low.trials + '회로 가장 적어요.');
      }
      var zeroCells = cells.filter(function (s) { return s.mentions === 0; });
      if (zeroCells.length === 1) {
        var zc = zeroCells[0];
        var otherLabels3 = labels.filter(function (l) { return l !== zc.label; });
        var orderZ = shuffledOrder(otherLabels3.length, 'drill:zero:' + cat.key + ':' + brand.id).slice(0, 3);
        addQ('bias', 'genrank', qj(brand.name, '을', '를') + ' ' + zc.trials + '번 질문 중 한 번도 언급하지 않은 AI는?',
          'GenRank 실측 · AI ' + bias.total + '곳 언급 횟수',
          [zc.label].concat(orderZ.map(function (k) { return otherLabels3[k]; })), 0,
          'GenRank 실측 · ' + zc.label + ' 0/' + zc.trials + '회 (미언급).');
      }
      var sumMentions = cells.reduce(function (a, s) { return a + s.mentions; }, 0);
      addQ('bias', 'genrank', '‘' + brand.name + '’의 AI ' + bias.total + '곳 언급 횟수 합계는?',
        'GenRank 실측 · 측정 주 ' + cat.week_start,
        [sumMentions + '회'].concat(numericDistractors(sumMentions, 3, 0).map(function (v) { return v + '회'; })), 0,
        'GenRank 실측 · AI ' + bias.total + '곳 합계 ' + sumMentions + '/' + (bias.trials * bias.total) + '회.');
      addQ('bias', 'genrank', qj(brand.name, '을', '를') + ' 가장 많이 언급한 AI의 언급 횟수는?',
        'GenRank 실측 · 각 ' + bias.trials + '회 질문 기준',
        [bias.maxM + '회'].concat(numericDistractors(bias.maxM, 3, 0).map(function (v) { return v + '회'; })), 0,
        'GenRank 실측 · 최고 ' + bias.maxM + '회 (' + bias.tops.map(function (s) { return s.label; }).join('·') + ').');
      addQ('bias', 'genrank', qj(brand.name, '을', '를') + ' 가장 적게 언급한 AI의 언급 횟수는?',
        'GenRank 실측 · 각 ' + bias.trials + '회 질문 기준',
        [bias.minM + '회'].concat(numericDistractors(bias.minM, 3, 0).map(function (v) { return v + '회'; })), 0,
        'GenRank 실측 · 최저 ' + bias.minM + '회 (' + bias.lows.map(function (s) { return s.label; }).join('·') + ').');
    }

    // ---------------------------------------------------------- 2) 경쟁사 · 동반 언급
    var pairs = [];
    var pairSeen = {};
    (cat.co_pairs || []).forEach(function (e) {
      var other = null;
      if (e.a === brand.id) other = e.b_name;
      else if (e.b === brand.id) other = e.a_name;
      if (!other || other === brand.name || isBanned(other)) return;
      if (pairSeen[other] === undefined) { pairSeen[other] = pairs.length; pairs.push({ name: other, answers: e.answers || 0 }); }
      else if ((e.answers || 0) > pairs[pairSeen[other]].answers) pairs[pairSeen[other]].answers = e.answers || 0;
    });
    pairs.sort(function (x, y) { return y.answers - x.answers || (x.name < y.name ? -1 : 1); });
    var ct = (brand.co_top && brand.co_top.name && !isBanned(brand.co_top.name)) ? brand.co_top : null;
    var sameCatDistract = (cat.pool || []).filter(function (b) {
      return b.id !== brand.id && b.name !== brand.name && !isBanned(b.name) && (!ct || b.name !== ct.name);
    });
    sameCatDistract.sort(function (x, y) {
      return (coAnswersBetween(cat, brand, y) - coAnswersBetween(cat, brand, x)) ||
        Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank) || (x.name < y.name ? -1 : 1);
    });
    if (ct) {
      addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' AI 답변에서 가장 자주 함께 언급되는 경쟁사는?',
        'GenRank 실측 · 동반 언급(co_top)',
        [ct.name].concat(sameCatDistract.slice(0, 3).map(function (b) { return b.name; })), 0,
        'GenRank 실측 · ‘' + brand.name + '’의 1위 동반 언급은 ‘' + ct.name + '’ (답변 ' + ct.answers + '개).');
      addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' ' + qj(ct.name, '이', '가') + ' 함께 언급된 답변은 몇 개일까요?',
        'GenRank 실측 · co_top answers',
        [ct.answers + '개'].concat(numericDistractors(ct.answers, 3, 1).map(function (v) { return v + '개'; })), 0,
        'GenRank 실측 · ai_direction/co_pairs answers=' + ct.answers + '.');
      addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' ' + qj(ct.name, '을', '를') + ' 함께 언급한 AI 표면은 몇 곳일까요?',
        'GenRank 실측 · co_top surfaces',
        [ct.surfaces + '곳'].concat(numericDistractors(ct.surfaces, 3, 1).map(function (v) { return v + '곳'; })), 0,
        'GenRank 실측 · surfaces=' + ct.surfaces + ' (두 브랜드를 함께 언급한 표면 수).');
      if (ct.questions !== undefined && ct.questions !== null) {
        addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' ‘' + ct.name + '’의 동반 언급은 몇 개 질문에서 나왔나요?',
          'GenRank 실측 · co_top questions',
          [ct.questions + '개'].concat(numericDistractors(ct.questions, 3, 1).map(function (v) { return v + '개'; })), 0,
          'GenRank 실측 · questions=' + ct.questions + ' (같이 등장한 질문 수).');
      }
      var rivalBrand = findPoolBrand(cat, ct.name);
      if (rivalBrand) {
        var gapV = Math.abs(brand.score - rivalBrand.score);
        addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' ‘' + ct.name + '’의 이번 주 GenRank 점수 차는?',
          'GenRank 실측 · 점수(score) 비교',
          [fmt1(gapV) + '점'].concat(numericDistractors(Math.round(gapV), 3, 1).map(function (v) { return fmt1(v) + '점'; })), 0,
          'GenRank 실측 · ‘' + brand.name + '’ ' + fmt1(brand.score) + '점 vs ‘' + ct.name + '’ ' + fmt1(rivalBrand.score) + '점 · 차이 ' + fmt1(gapV) + '점.');
      }
      pairs.forEach(function (pr) {
        if (pr.name === ct.name) return;
        addQ('rival', 'genrank', qj(brand.name, '과', '와') + ' ' + qj(pr.name, '이', '가') + ' 함께 언급된 답변은 몇 개일까요?',
          'GenRank 실측 · co_pairs answers',
          [pr.answers + '개'].concat(numericDistractors(pr.answers, 3, 1).map(function (v) { return v + '개'; })), 0,
          'GenRank 실측 · co_pairs answers=' + pr.answers + ' (답변 ' + pr.answers + '개에서 동반 언급).');
      });
    } else {
      addQ('rival', 'genrank', '이번 주 ‘' + brand.name + '’의 동반 언급 1위 기록은?',
        'GenRank 실측 · 이번 주 동반 언급 데이터',
        ['기록 없음 (0건)'].concat(sameCatDistract.slice(0, 3).map(function (b) { return b.name; })), 0,
        'GenRank 실측 · 이번 주 ‘' + brand.name + '’의 co_top·co_pairs 기록이 없어요(0건).');
      var nbrs = (cat.pool || []).filter(function (b) { return b.id !== brand.id && !isBanned(b.name); });
      nbrs.sort(function (x, y) { return Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank) || (x.name < y.name ? -1 : 1); });
      if (nbrs.length >= 4) {
        addQ('rival', 'genrank', '이번 주 ' + qj(brand.name, '과', '와') + ' 같은 카테고리에서 순위가 가장 가까운 이웃은?',
          'GenRank 실측 · 순위 이웃 (동반 언급 기록 없음)',
          [nbrs[0].name, nbrs[1].name, nbrs[2].name, nbrs[3].name], 0,
          'GenRank 실측 · ‘' + brand.name + '’ ' + brand.rank + '위 · 가장 가까운 순위 이웃은 ‘' + nbrs[0].name + '’ ' + nbrs[0].rank + '위.');
      }
      addQ('rival', 'genrank', '이번 주 ‘' + brand.name + '’의 동반 언급 답변 수는?',
        'GenRank 실측 · 동반 언급 기록 없음',
        ['0개', '2개', '4개', '6개'], 0,
        'GenRank 실측 · 이번 주 동반 언급 기록이 없어 0개예요.');
    }

    // ---------------------------------------------------------- 3) 동일 카테고리 브랜드 비교
    var peers = (cat.pool || []).filter(function (b) { return b.id !== brand.id && b.name !== brand.name && !isBanned(b.name); });
    peers.forEach(function (peer) {
      function cmpQ(question, valA, valB, explain) {
        var correct, idx;
        if (valA > valB) { correct = brand.name; idx = 0; }
        else if (valB > valA) { correct = peer.name; idx = 1; }
        else { correct = '두 회사가 같다'; idx = 2; }
        addQ('compare', 'genrank', question, 'GenRank 실측 · ' + cat.name + ' · 측정 주 ' + cat.week_start,
          [brand.name, peer.name, '두 회사가 같다'], idx, explain);
      }
      cmpQ(qj(brand.name, '과', '와') + ' ‘' + peer.name + '’ 중 이번 주 순위가 더 높은 쪽은?',
        brand.rank < peer.rank ? brand.rank + 1 : 0, brand.rank < peer.rank ? 0 : peer.rank + 1,
        'GenRank 실측 · ‘' + brand.name + '’ ' + brand.rank + '위 vs ‘' + peer.name + '’ ' + peer.rank + '위.');
      cmpQ(qj(brand.name, '과', '와') + ' ‘' + peer.name + '’ 중 이번 주 점수가 더 높은 쪽은?',
        brand.score, peer.score,
        'GenRank 실측 · ‘' + brand.name + '’ ' + fmt1(brand.score) + '점 vs ‘' + peer.name + '’ ' + fmt1(peer.score) + '점.');
      cmpQ(qj(brand.name, '과', '와') + ' ‘' + peer.name + '’ 중 AI 6곳 언급 횟수 합계가 더 많은 쪽은?',
        brand.mentions_total || 0, peer.mentions_total || 0,
        'GenRank 실측 · ‘' + brand.name + '’ ' + (brand.mentions_total || 0) + '회 vs ‘' + peer.name + '’ ' + (peer.mentions_total || 0) + '회.');
      cmpQ(qj(brand.name, '과', '와') + ' ‘' + peer.name + '’ 중 AI 6곳 중 언급한 곳이 더 많은 쪽은?',
        brand.ai_surfaces || 0, peer.ai_surfaces || 0,
        'GenRank 실측 · ‘' + brand.name + '’ ' + (brand.ai_surfaces || 0) + '곳 vs ‘' + peer.name + '’ ' + (peer.ai_surfaces || 0) + '곳.');
    });
    var poolSorted = (cat.pool || []).slice().sort(function (x, y) { return x.rank - y.rank; });
    if (poolSorted.length >= 4) {
      var first = poolSorted[0];
      var othersPool = poolSorted.slice(1, 8).filter(function (b) { return b.name !== first.name; });
      var pickO = shuffledOrder(othersPool.length, 'drill:pool1:' + cat.key + ':' + brand.id).slice(0, 3);
      addQ('compare', 'genrank', '‘' + cat.name + '’ 카테고리 8곳 중 이번 주 1위는?',
        'GenRank 실측 · 카테고리 순위 1위',
        [first.name].concat(pickO.map(function (k) { return othersPool[k].name; })), 0,
        'GenRank 실측 · 1위 ‘' + first.name + '’ ' + fmt1(first.score) + '점.');
      var higher = (cat.pool || []).filter(function (b) { return b.id !== brand.id && b.score > brand.score; }).length;
      addQ('compare', 'genrank', '‘' + cat.name + '’ 카테고리에서 ‘' + brand.name + '’보다 이번 주 점수가 높은 회사는 모두 몇 곳?',
        'GenRank 실측 · 카테고리 8곳 비교',
        [higher + '곳'].concat(numericDistractors(higher, 3, 0).map(function (v) { return v + '곳'; })), 0,
        'GenRank 실측 · ‘' + brand.name + '’ ' + brand.rank + '위 ' + fmt1(brand.score) + '점 · 더 높은 회사 ' + higher + '곳.');
      var higherMent = (cat.pool || []).filter(function (b) { return b.id !== brand.id && (b.mentions_total || 0) > (brand.mentions_total || 0); }).length;
      addQ('compare', 'genrank', '‘' + cat.name + '’ 카테고리에서 ‘' + brand.name + '’보다 AI 6곳 언급 횟수 합계가 많은 회사는 모두 몇 곳?',
        'GenRank 실측 · 카테고리 8곳 비교',
        [higherMent + '곳'].concat(numericDistractors(higherMent, 3, 0).map(function (v) { return v + '곳'; })), 0,
        'GenRank 실측 · ‘' + brand.name + '’ ' + (brand.mentions_total || 0) + '회 · 더 많은 회사 ' + higherMent + '곳.');
    }

    // ---------------------------------------------------------- 4) 최근 4주 추세·안정성
    var hist = (brand.history || []).filter(function (p) { return p && p.week_start && p.rank !== null && p.rank !== undefined && typeof p.score === 'number'; });
    for (var hi = 1; hi < hist.length; hi++) {
      var prevP = hist[hi - 1], curP = hist[hi];
      var trueLab = moveLabelOf(curP.rank, prevP.rank);
      addQ('weekly', 'genrank', mmdd(prevP.week_start) + ' → ' + mmdd(curP.week_start) + ' ‘' + brand.name + '’의 순위 변화는?',
        'GenRank 실측 · history[' + (hi - 1) + '→' + hi + ']',
        [trueLab].concat(wrongMoveLabels(curP.rank, prevP.rank, 'drill:wmove:' + cat.key + ':' + brand.id + ':' + hi)), 0,
        'GenRank 실측 · ' + mmdd(prevP.week_start) + ' ' + prevP.rank + '위 → ' + mmdd(curP.week_start) + ' ' + curP.rank + '위 (' + curP.score.toFixed(1) + '점).');
    }
    if (hist.length) {
      var bestRank = Math.min.apply(null, hist.map(function (p) { return p.rank; }));
      addQ('weekly', 'genrank', '최근 ' + hist.length + '주 중 ‘' + brand.name + '’의 가장 높은 순위는?',
        'GenRank 실측 · 최근 ' + hist.length + '주 history[]',
        [bestRank + '위'].concat(numericDistractors(bestRank, 3, 1).map(function (v) { return v + '위'; })), 0,
        'GenRank 실측 · 최근 ' + hist.length + '주 최고 순위 ' + bestRank + '위.');
      var maxScore = Math.max.apply(null, hist.map(function (p) { return p.score; }));
      var maxWeeks = hist.filter(function (p) { return Math.abs(p.score - maxScore) < 0.0001; });
      if (maxWeeks.length === 1) {
        var wright = mmdd(maxWeeks[0].week_start);
        var wothers = hist.filter(function (p) { return p.week_start !== maxWeeks[0].week_start; }).map(function (p) { return mmdd(p.week_start); });
        addQ('weekly', 'genrank', '최근 ' + hist.length + '주 중 ‘' + brand.name + '’의 점수가 가장 높았던 측정 주는?',
          'GenRank 실측 · 최고 점수 측정 주',
          [wright].concat(wothers.slice(0, 3)), 0,
          'GenRank 실측 · ' + wright + ' ' + fmt1(maxScore) + '점으로 가장 높았어요.');
      } else {
        addQ('weekly', 'genrank', '최근 ' + hist.length + '주 중 ‘' + brand.name + '’의 최고 점수는?',
          'GenRank 실측 · 최고 점수',
          [fmt1(maxScore) + '점'].concat(numericDistractors(Math.round(maxScore), 3, 0).map(function (v) { return fmt1(v) + '점'; })), 0,
          'GenRank 실측 · 최고 점수 ' + fmt1(maxScore) + '점 (' + maxWeeks.map(function (p) { return mmdd(p.week_start); }).join('·') + ').');
      }
      var minScore = Math.min.apply(null, hist.map(function (p) { return p.score; }));
      var range = maxScore - minScore;
      addQ('weekly', 'genrank', '최근 ' + hist.length + '주 ‘' + brand.name + '’ 점수의 최고-최저 격차는?',
        'GenRank 실측 · history[] 점수 범위',
        [fmt1(range) + '점'].concat(numericDistractors(Math.max(1, Math.round(range)), 3, 1).map(function (v) { return fmt1(v) + '점'; })), 0,
        'GenRank 실측 · 최고 ' + fmt1(maxScore) + '점 - 최저 ' + fmt1(minScore) + '점 = ' + fmt1(range) + '점.');
      var latest = hist[hist.length - 1];
      addQ('weekly', 'genrank', '‘' + brand.name + '’의 이번 주(' + mmdd(latest.week_start) + ') GenRank 점수는?',
        'GenRank 실측 · 최신 측정 주 점수',
        [fmt1(latest.score) + '점'].concat(numericDistractors(Math.round(latest.score), 3, 0).map(function (v) { return fmt1(v) + '점'; })), 0,
        'GenRank 실측 · ' + mmdd(latest.week_start) + ' 점수 ' + fmt1(latest.score) + '점.');
    }
    var sd = scoreDeltaOf(brand);
    if (sd) {
      var dTrue = deltaLabelOf(sd.delta);
      var dCands = [deltaLabelOf(-sd.delta), deltaLabelOf(sd.delta + 1.5), deltaLabelOf(sd.delta - 1.5), deltaLabelOf(sd.delta + 3.0), deltaLabelOf(sd.delta - 3.0)];
      var dWrong = [];
      dCands.forEach(function (x) { if (x !== dTrue && dWrong.indexOf(x) === -1 && dWrong.length < 3) dWrong.push(x); });
      if (dWrong.length === 3) {
        addQ('weekly', 'genrank', '지난주 대비 ‘' + brand.name + '’의 점수 변화는?',
          'GenRank 실측 · 지난주(' + mmdd(sd.week) + ') 대비 점수',
          [dTrue].concat(dWrong), 0,
          'GenRank 실측 · ' + fmt1(sd.prev) + '점 → ' + fmt1(sd.cur) + '점 (' + dTrue + ').');
      }
    }
    var prevRank = prevRankOf(brand);
    if (prevRank !== null) {
      addQ('weekly', 'genrank', '‘' + brand.name + '’의 지난주 순위는?',
        'GenRank 실측 · previous_rank',
        [prevRank + '위'].concat(numericDistractors(prevRank, 3, 1).map(function (v) { return v + '위'; })), 0,
        'GenRank 실측 · 지난주 ' + prevRank + '위 → 이번 주 ' + brand.rank + '위.');
    }

    // ---------------------------------------------------------- 5) 면접 핵심
    if (profile && profile.q1 && profile.q4) {
      if (profile.q1.choices && profile.q1.choices.length >= 2) {
        addQ('core', 'profile', profile.q1.question, '공개 정보 기반 · 핵심 사업·특징',
          profile.q1.choices.slice(), profile.q1.answer, '공개 정보 기반 참고 · ' + profile.q1.explain);
      }
      if (brand.co_top && brand.co_top.name === profile.q4.rival && profile.q4.choices) {
        addQ('core', 'profile', profile.q4.question.replace('{rival}', brand.co_top.name),
          '공개 정보 기반 · 면접 실전 질문', profile.q4.choices.slice(), profile.q4.answer,
          '공개 정보 기반 참고 · ' + profile.q4.explain);
      }
      var allProfiles = Object.keys(PROFILES).map(function (k) { return PROFILES[k]; });
      var otherSectors = [];
      var otherKeywords = [];
      var otherSummaries = [];
      allProfiles.forEach(function (pr) {
        if (pr.id === profile.id) return;
        if (pr.sector && pr.sector !== profile.sector && otherSectors.indexOf(pr.sector) === -1) otherSectors.push(pr.sector);
        if (pr.keywords && pr.keywords.join('|') !== (profile.keywords || []).join('|')) otherKeywords.push(pr);
        if (pr.summary && pr.summary !== profile.summary) otherSummaries.push(pr);
      });
      if (otherSectors.length >= 3) {
        var secOrder = shuffledOrder(otherSectors.length, 'drill:sec:' + profile.id).slice(0, 3);
        addQ('core', 'profile', '‘' + brand.name + '’의 업종(섹터)은?', '공개 정보 기반 · 업종',
          [profile.sector].concat(secOrder.map(function (k) { return otherSectors[k]; })), 0,
          '공개 정보 기반 참고 · ' + qj(brand.name, '은', '는') + ' ' + profile.sector + ' 분야로 정리했어요.');
      }
      if ((profile.keywords || []).length >= 2 && otherKeywords.length >= 3) {
        var kwOrder = shuffledOrder(otherKeywords.length, 'drill:kw:' + profile.id).slice(0, 3);
        var kwMine = profile.keywords.join(' · ');
        var kwWrong = kwOrder.map(function (k) { return otherKeywords[k].keywords.slice(0, 3).join(' · '); });
        addQ('core', 'profile', '‘' + brand.name + '’의 핵심 키워드 조합으로 알맞은 것은?', '공개 정보 기반 · 핵심 키워드',
          [kwMine].concat(kwWrong), 0,
          '공개 정보 기반 참고 · ‘' + brand.name + '’의 핵심 키워드는 ' + kwMine + '.');
      }
      if (otherSummaries.length >= 3 && profile.summary) {
        var smOrder = shuffledOrder(otherSummaries.length, 'drill:sm:' + profile.id).slice(0, 3);
        addQ('core', 'profile', '다음 중 ‘' + brand.name + '’의 핵심 사업 설명으로 알맞은 것은?', '공개 정보 기반 · 핵심 사업 요약',
          [profile.summary].concat(smOrder.map(function (k) { return otherSummaries[k].summary; })), 0,
          '공개 정보 기반 참고 · ' + profile.summary);
      }
    } else {
      addQ('core', 'genrank', '이번 주 ‘' + brand.name + '’의 ' + cat.name + ' 순위는?',
        'GenRank 실측 · 이번 주 순위',
        [brand.rank + '위'].concat(numericDistractors(brand.rank, 3, 1).map(function (v) { return v + '위'; })), 0,
        'GenRank 실측 · 측정 주 ' + cat.week_start + ' ‘' + brand.name + '’ ' + brand.rank + '위 · ' + fmt1(brand.score) + '점.');
      addQ('core', 'genrank', '이번 주 ‘' + brand.name + '’의 GenRank 점수는?',
        'GenRank 실측 · 이번 주 점수(score)',
        [fmt1(brand.score) + '점'].concat(numericDistractors(Math.round(brand.score), 3, 0).map(function (v) { return fmt1(v) + '점'; })), 0,
        'GenRank 실측 · 측정 주 ' + cat.week_start + ' ‘' + brand.name + '’ ' + fmt1(brand.score) + '점.');
      addQ('core', 'genrank', '이번 주 AI 6곳 중 ' + qj(brand.name, '을', '를') + ' 언급한 곳은 몇 곳?',
        'GenRank 실측 · ai_surfaces',
        [brand.ai_surfaces + '곳'].concat(numericDistractors(brand.ai_surfaces, 3, 0).map(function (v) { return v + '곳'; })), 0,
        'GenRank 실측 · AI ' + brand.ai_surfaces_total + '곳 중 ' + brand.ai_surfaces + '곳 언급.');
      addQ('core', 'genrank', '이번 주 ‘' + brand.name + '’의 AI 언급 횟수(답변)는?',
        'GenRank 실측 · mentions_total',
        [brand.mentions_total + '회'].concat(numericDistractors(brand.mentions_total, 3, 1).map(function (v) { return v + '회'; })), 0,
        'GenRank 실측 · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회 언급.');
    }
    var tr = trendInfo(brand);
    var introTrue = '‘' + cat.name + '’ ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + tr.word;
    var introWrongs = [
      '‘' + cat.name + '’ ' + (brand.rank === 1 ? 2 : brand.rank - 1) + '위 · ' + fmt1(brand.score + 4.2) + '점 · 상승',
      '‘' + cat.name + '’ ' + (brand.rank === 8 ? 7 : brand.rank + 1) + '위 · ' + fmt1(Math.max(1, brand.score - 5.3)) + '점 · 하락',
      '‘' + cat.name + '’ ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + (tr.word === '유지' ? '신규' : '유지')
    ].filter(function (x) { return x !== introTrue; });
    if (introWrongs.length >= 3) {
      addQ('core', 'genrank', '면접에서 이번 주 ' + qj(brand.name, '을', '를') + ' 소개할 때 맞는 문장은?',
        'GenRank 실측 · 이번 주 순위·점수·변동', [introTrue].concat(introWrongs.slice(0, 3)), 0,
        'GenRank 실측 · 측정 주 ' + cat.week_start + ' ' + qj(brand.name, '은', '는') + ' ' + introTrue + '.');
    }

    // topic order guarantee (bias, rival, compare, weekly, core)
    var topicOrder = {};
    DRILL_TOPICS.forEach(function (t, i) { topicOrder[t.key] = i; });
    qs.sort(function (a, b) { return (topicOrder[a.topic] - topicOrder[b.topic]) || (a.id < b.id ? -1 : 1); });
    return { questions: qs, topics: DRILL_TOPICS.slice() };
  }
  // test/debug hook (pure functions, no side effects)
  window.__abd = { buildDrill: buildDrill, buildInterview: buildInterview, biasInfo: biasInfo };

  // ------------------------------------------------------------- localStorage
  function storageUsable() {
    try {
      var k = '__abd_probe__';
      window.localStorage.setItem(k, '1');
      window.localStorage.removeItem(k);
      return true;
    } catch (e) { return false; }
  }
  var STORE_OK = storageUsable();
  function emptyStore() { return { v: 5, wrong: {}, prep: {}, attempts: {}, notes: {}, drills: {}, drafts: {}, voice: { attempts: [], last: null }, rival: { attempts: [], weak: [] }, activity: { days: {}, lastPct: null, lastAt: null, examDate: '', focus: null } }; }
  function loadStore() {
    if (!STORE_OK) return emptyStore();
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      if (!raw) return emptyStore();
      var o = JSON.parse(raw);
      if (!o || typeof o !== 'object') return emptyStore();
      var s = emptyStore();
      if (o.wrong && typeof o.wrong === 'object') s.wrong = o.wrong;
      if (o.prep && typeof o.prep === 'object') s.prep = o.prep;
      if (o.attempts && typeof o.attempts === 'object') s.attempts = o.attempts;
      if (o.notes && typeof o.notes === 'object') s.notes = o.notes;
      if (o.drills && typeof o.drills === 'object') s.drills = o.drills;
      if (o.drafts && typeof o.drafts === 'object') s.drafts = o.drafts;
      if (o.voice && typeof o.voice === 'object') {
        s.voice.attempts = Array.isArray(o.voice.attempts) ? o.voice.attempts.slice(0, 60) : [];
        s.voice.last = (o.voice.last && typeof o.voice.last === 'object') ? o.voice.last : null;
      }
      if (o.rival && typeof o.rival === 'object') {
        s.rival.attempts = Array.isArray(o.rival.attempts) ? o.rival.attempts.slice(0, 40) : [];
        s.rival.weak = Array.isArray(o.rival.weak) ? o.rival.weak.slice(0, 20) : [];
      }
      if (o.activity && typeof o.activity === 'object') {
        s.activity.days = (o.activity.days && typeof o.activity.days === 'object') ? o.activity.days : {};
        s.activity.lastPct = (typeof o.activity.lastPct === 'number') ? o.activity.lastPct : null;
        s.activity.lastAt = (typeof o.activity.lastAt === 'number') ? o.activity.lastAt : null;
        s.activity.examDate = (typeof o.activity.examDate === 'string') ? o.activity.examDate : '';
        s.activity.focus = (o.activity.focus && typeof o.activity.focus === 'object') ? o.activity.focus : null;
      }
      return s;
    } catch (e) { return emptyStore(); }
  }
  var store = loadStore();
  function persist() {
    if (!STORE_OK) return false;
    try { window.localStorage.setItem(STORE_KEY, JSON.stringify(store)); return true; }
    catch (e) { return false; }
  }
  function wrongCount() { return Object.keys(store.wrong || {}).length; }
  function recordWrong(entry, turn, turnIndex) {
    if (!STORE_OK) return;
    store.wrong[turn.seedId] = {
      seedId: turn.seedId,
      qid: entry.qid || qidFor(entry.cat, entry.brand),
      catKey: entry.cat.key,
      brandId: entry.brand.id,
      brandName: entry.brand.name,
      turnIndex: typeof turnIndex === 'number' ? turnIndex : 0,
      question: turn.question,
      at: Date.now()
    };
    persist();
  }
  function removeWrong(seedId) {
    if (!STORE_OK) return;
    if (store.wrong[seedId]) { delete store.wrong[seedId]; persist(); }
  }

  // ------------------------------------------------------------- d-day helpers
  function kstParts() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    return { y: d.getUTCFullYear(), m: d.getUTCMonth(), d: d.getUTCDate(), dow: d.getUTCDay() };
  }
  function ddayInfo(examDate) {
    if (!examDate || !/^\d{4}-\d{2}-\d{2}$/.test(examDate)) {
      return { cls: 'dday--none', text: '면접일 미입력', label: '면접일 미입력', diff: null };
    }
    var t = Date.UTC(+examDate.slice(0, 4), +examDate.slice(5, 7) - 1, +examDate.slice(8, 10));
    var now = kstParts();
    var n = Date.UTC(now.y, now.m, now.d);
    var diff = Math.round((t - n) / 86400000);
    if (diff > 0) return { cls: '', text: 'D-' + diff, label: '면접 D-' + diff, diff: diff };
    if (diff === 0) return { cls: 'dday--today', text: 'D-DAY', label: '면접 D-DAY', diff: 0 };
    return { cls: 'dday--past', text: 'D+' + (-diff), label: '면접일 지남 (D+' + (-diff) + ')', diff: diff };
  }
  function toast(text) {
    try {
      var t = $('#toast');
      if (!t) {
        t = ce('div', 'toast');
        t.id = 'toast';
        t.setAttribute('role', 'status');
        document.body.appendChild(t);
      }
      t.textContent = text;
      t.classList.add('is-on');
      clearTimeout(toast._timer);
      toast._timer = setTimeout(function () { t.classList.remove('is-on'); }, 1900);
    } catch (e) { /* ignore */ }
  }

  // --------------------------------------------------- v13 D-day bar helpers
  // 「지난 방문 대비 준비도 +X%p」 compares this session's latest readiness with
  // the readiness recorded at the end of the previous visit (store.activity.lastPct).
  var VISIT_BASELINE = (STORE_OK && store.activity && typeof store.activity.lastPct === 'number') ? store.activity.lastPct : null;
  function todayKst() {
    var k = kstParts();
    return k.y + '-' + pad2(k.m + 1) + '-' + pad2(k.d);
  }
  function weekBadgeText() {
    var ed = String(SNAP.edition || '');
    if (/^\d{4}-\d{2}$/.test(ed)) ed = ed.slice(0, 4) + '-W' + ed.slice(5);
    return (ed || '2026-W52') + ' · 매주 월요일 새 데이터 갱신';
  }
  function latestAttemptAny() {
    var best = null;
    Object.keys(store.attempts || {}).forEach(function (qid) {
      var list = store.attempts[qid] || [];
      var att = list.length ? list[list.length - 1] : null;
      if (!att) return;
      if (!best || String(att.at || '') > String(best.att.at || '')) best = { qid: qid, att: att };
    });
    return best;
  }
  function latestPrepAny() {
    var best = null;
    Object.keys(store.prep || {}).forEach(function (qid) {
      var p = store.prep[qid];
      if (!p) return;
      if (!best || (p.savedAt || 0) > (best.p.savedAt || 0)) best = { qid: qid, p: p };
    });
    return best;
  }
  function readinessNow() {
    var la = latestAttemptAny();
    if (!la) return null;
    var att = la.att;
    if (typeof att.syncPct === 'number') return Math.round(att.syncPct);
    if (typeof att.quizScore === 'number' && typeof att.total === 'number' && att.total) return Math.round(att.quizScore / att.total * 100);
    return null;
  }
  function markActivityDay() {
    if (!STORE_OK) return;
    if (!store.activity.days) store.activity.days = {};
    store.activity.days[todayKst()] = true;
  }
  function streakDays() {
    var days = (store.activity && store.activity.days) || {};
    var k = kstParts();
    var n = 0;
    for (var i = 0; i < 366; i++) {
      var d = new Date(Date.UTC(k.y, k.m, k.d) - i * 86400000);
      var key = d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
      if (days[key]) n += 1;
      else if (i === 0) continue; // today not marked yet — keep counting from yesterday
      else break;
    }
    return n;
  }
  function touchVisit() {
    if (!STORE_OK) return;
    if (!store.activity) store.activity = { days: {}, lastPct: null, lastAt: null, examDate: '' };
    markActivityDay();
    store.activity.lastPct = readinessNow();
    store.activity.lastAt = Date.now();
    persist();
  }
  function globalExamDate() {
    return (STORE_OK && store.activity && /^\d{4}-\d{2}-\d{2}$/.test(String(store.activity.examDate || ''))) ? store.activity.examDate : '';
  }
  function setGlobalExamDate(val) {
    if (!STORE_OK) return;
    if (!store.activity) store.activity = { days: {}, lastPct: null, lastAt: null, examDate: '' };
    store.activity.examDate = /^\d{4}-\d{2}-\d{2}$/.test(String(val || '')) ? String(val) : '';
    markActivityDay();
    persist();
    renderPrepHub();
  }
  function milestonesDom(examDate, prefix) {
    var dd = ddayInfo(examDate);
    var ol = ce('ol', 'miles' + (prefix === 'result' ? ' miles--result' : ''));
    ol.id = (prefix || 'dday') + '-miles';
    ol.setAttribute('aria-label', '면접 D-day 복습 일정 4단계');
    MILESTONES.forEach(function (m) {
      var today = dd.diff !== null && dd.diff === m.day;
      var li = ce('li', 'mile' + (today ? ' is-today' : ''));
      li.setAttribute('data-day', String(m.day));
      li.appendChild(ce('span', 'mile__code', m.code));
      var body = ce('span', 'mile__body');
      body.appendChild(ce('b', null, m.title));
      body.appendChild(ce('span', null, m.desc));
      li.appendChild(body);
      ol.appendChild(li);
    });
    return ol;
  }

  // ------------------------------------------------------------- page payload
  var raw = document.getElementById('abd-page-data');
  var PAYLOAD = null;
  try { PAYLOAD = raw ? JSON.parse(raw.textContent) : null; } catch (e) { PAYLOAD = null; }

  if (!PAYLOAD || !PAYLOAD.page || !Array.isArray(PAYLOAD.categories) || !PAYLOAD.categories.length) {
    (function () {
      var mainEl = $('main') || document.body;
      var pageMode = document.body && document.body.getAttribute('data-page');
      var isCat = pageMode === 'category';
      var isBrand = pageMode === 'brand';
      var homeHref = isBrand ? '../../../index.html' : (isCat ? '../../index.html' : './index.html');
      var err = ce('section', 'statepanel statepanel--error');
      err.id = 'payload-state';
      err.setAttribute('role', 'alert');
      var errTxt = ce('div', 'statepanel__text');
      errTxt.appendChild(ce('b', null, '페이지 데이터를 읽지 못했어요.'));
      errTxt.appendChild(document.createTextNode(' 스냅샷 JSON이 비어 있거나 형식이 바뀌었습니다. 다시 시도하거나 회사 고르기 홈으로 돌아가 주세요.'));
      err.appendChild(errTxt);
      var btns = ce('div', 'statepanel__buttons');
      var retry = ce('button', 'btn btn--sm', '다시 시도');
      retry.type = 'button'; retry.id = 'payload-retry';
      retry.addEventListener('click', function () { location.reload(); });
      var home = ce('a', 'btn btn--sm btn--primary', '홈으로');
      home.href = homeHref; home.id = 'payload-home';
      btns.appendChild(retry); btns.appendChild(home);
      err.appendChild(btns);
      mainEl.insertBefore(err, mainEl.firstChild);
    })();
    return;
  }

  var PAGE = PAYLOAD.page;
  var SNAP = PAYLOAD.snapshot;
  var CONFIG = PAYLOAD.config;
  var CATS = PAYLOAD.categories.slice();
  var PROFILES = PAYLOAD.profiles || {};

  var state = {
    cat: null, brand: null, profile: null,
    turns: [], index: 0, selected: null, answers: [], correctCount: 0,
    finished: false, review: null, wrongTurns: [], prevAttempt: null,
    restored: false, challenge: null, drill: null
  };

  var homeEl = $('#home-view') || $('#picker-wrap');
  var quizEl = $('#quiz-view');
  var resultEl = $('#result-view');
  var drillEl = $('#drill-view');
  var noticeEl = $('#notice-root');
  var challengeEl = $('#challenge-root');
  var mobilebarEl = $('#mobilebar');
  var ddayBarEl = $('#dday-bar-inner');
  var activeAnswerCopy = null;
  // v13-e: E-ink 4-tab shell refs (index page only)
  var TABBAR = $('#tabbar');
  var VIEWS = { home: $('#view-home'), companies: $('#view-companies'), discoveries: $('#view-discoveries'), records: $('#view-records') };
  var voiceEl = $('#voice-view');
  var vreportEl = $('#vreport-view');
  var rivalEl = $('#rival-view');
  var rivalReportEl = $('#rival-report-view');
  var TAB_KEYS = ['home', 'companies', 'discoveries', 'records'];
  var stateTab = 'home';
  var returnTab = 'home';

  function findCat(key) {
    for (var i = 0; i < CATS.length; i++) if (CATS[i].key === key) return CATS[i];
    return null;
  }
  function findProfile(cat, brand) {
    var ids = Object.keys(PROFILES);
    for (var i = 0; i < ids.length; i++) {
      var p = PROFILES[ids[i]];
      if (p.category === cat.key && p.name === brand.name) return p;
    }
    return null;
  }
  function qidFor(cat, brand) {
    var p = findProfile(cat, brand);
    return p ? p.id : brand.slug;
  }
  function companyQueryId() {
    if (state.profile) return state.profile.id;
    return state.brand ? state.brand.slug : '';
  }
  function syncPctOf(correct) { return Math.round((correct / TOTAL_TURNS) * 100); }
  function syncVerdict(correct) {
    if (correct >= 3) return '훈련 완료! 1분 답변에 핵심 사업·경쟁사 차별점·실전 답변을 모두 넣을 수 있어요.';
    if (correct === 2) return '잘했어요! 남은 1턴의 보완 포인트만 채우면 1분 답변이 완성돼요.';
    if (correct === 1) return '좋아요. 아래 보완 포인트를 한 번 더 읽고 바로 다시 훈련해 보세요.';
    return '괜찮아요. 아래 보완 포인트와 1분 답변 핵심 키워드 3개만 챙겨도 준비가 돼요.';
  }

  // -------------------------------------------------------------- URL helpers
  function setCompanyQuery(qid) {
    if (PAGE && PAGE.mode === 'brand') return; // clean brand page URL — no ?company=
    try {
      var url = new URL(location.href);
      if (qid) url.searchParams.set('company', qid);
      else url.searchParams.delete('company');
      history.replaceState(null, '', url.pathname + (url.search || '') + url.hash);
    } catch (e) { /* ignore */ }
  }
  function scrollTop() {
    try { window.scrollTo({ top: 0, behavior: 'auto' }); } catch (e) { window.scrollTo(0, 0); }
  }

  // ---------------------------------------------------------------- interview view
  function showOnly(which) {
    if (homeEl) homeEl.hidden = which !== 'home';
    if (quizEl) quizEl.hidden = which !== 'quiz';
    if (resultEl) resultEl.hidden = which !== 'result';
    if (drillEl) drillEl.hidden = which !== 'drill';
    if (voiceEl) voiceEl.hidden = which !== 'voice';
    if (vreportEl) vreportEl.hidden = which !== 'vreport';
    if (rivalEl) rivalEl.hidden = which !== 'rival';
    if (rivalReportEl) rivalReportEl.hidden = which !== 'rivalreport';
    if (TABBAR) TABBAR.hidden = which !== 'home';
    if (document.body) document.body.classList.toggle('flow-active', which !== 'home');
    renderMobileBar();
  }

  // ------------------------------------------------------- v13-e E-ink tabs
  function monogramOf(name) {
    var s = String(name || '').trim();
    var parts = s.replace(/·/g, ' ').split(/\s+/).filter(function (x) { return !!x; });
    if (parts.length >= 2) return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase();
    var m = s.match(/^([A-Za-z0-9]+)/);
    if (m && m[1].length >= 2) return m[1].slice(0, 2).toUpperCase();
    return s.slice(0, 2);
  }
  function dirShortOf(cat) {
    if (!cat) return '';
    var map = {
      'orgs-companies': '기업', 'activities-learning': '학습 및 스킬 개발', 'software-ai-assistants': 'AI 어시스턴트',
      'products-electronics-phones': '스마트폰', 'services-telecom-mobile': '이동통신', 'services-financial-banks': '은행',
      'software-entertainment-live': '라이브 스트리밍', 'content-gaming-esports': 'e스포츠', 'content-gaming-mobile': '모바일 게임',
      'software-entertainment-videostreaming': '영상 스트리밍', 'services-restaurant-brands': '외식 프랜차이즈',
      'places-cafes': '카페·베이커리', 'products-food-coffee': '커피', 'services-food': '음식 배달·밀키트',
      'services-travel-airlines': '항공사', 'places-travel-attractions': '관광 명소', 'services-fitness-gyms': '헬스장',
      'software-ecommerce-shopping': '쇼핑 앱'
    };
    return map[cat.key] || cat.name || '';
  }
  function doneCount() {
    var n = 0;
    Object.keys(store.attempts || {}).forEach(function (k) {
      var list = store.attempts[k] || [];
      if (list.length) n += 1;
    });
    return n;
  }
  // Current focus company: latest saved/attempted company, else calm default SK하이닉스.
  function focusCompany() {
    var t = STORE_OK ? ddayTarget() : null;
    var f = (STORE_OK && store.activity && store.activity.focus) ? store.activity.focus : null;
    var tAt = (t && t.at) ? t.at : 0;
    var fAt = (f && f.at) ? f.at : 0;
    if (f && fAt > tAt) {
      var fcat = findCat(f.catKey);
      if (fcat) {
        for (var fi = 0; fi < fcat.pool.length; fi++) {
          if (fcat.pool[fi].id === f.brandId) {
            var fbrand = fcat.pool[fi];
            return { qid: qidFor(fcat, fbrand), cat: fcat, brand: fbrand, profile: findProfile(fcat, fbrand) };
          }
        }
      }
    }
    if (t && t.cat && t.brand) {
      return { qid: t.qid || qidFor(t.cat, t.brand), cat: t.cat, brand: t.brand, profile: findProfile(t.cat, t.brand) };
    }
    var ids = Object.keys(PROFILES || {});
    var p = PROFILES['sk-hynix'] || (ids.length ? PROFILES[ids[0]] : null);
    if (p) {
      var c = findCat(p.category);
      if (c) {
        for (var i = 0; i < c.pool.length; i++) {
          if (c.pool[i].name === p.name) return { qid: p.id, cat: c, brand: c.pool[i], profile: p };
        }
      }
    }
    for (var a = 0; a < CATS.length; a++) {
      var ca = CATS[a];
      if (ca && ca.pool && ca.pool.length) {
        var br = ca.pool[0];
        return { qid: qidFor(ca, br), cat: ca, brand: br, profile: findProfile(ca, br) };
      }
    }
    return null;
  }
  function showTabview(name) {
    if (!VIEWS.home) return;
    if (TAB_KEYS.indexOf(name) < 0) name = 'home';
    stateTab = name;
    TAB_KEYS.forEach(function (k) { if (VIEWS[k]) VIEWS[k].hidden = (k !== name); });
    $$('.tabbar__btn[data-view]').forEach(function (b) {
      var on = b.getAttribute('data-view') === name;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
    if (name === 'home') renderEinkHome();
    if (name === 'records') renderRecords();
    if (name === 'discoveries') renderDiscoveriesMatrix();
    scrollTop();
  }
  function renderEinkHome() {
    if (!VIEWS.home) return;
    var ed = String(SNAP.edition || '');
    if (/^\d{4}-\d{2}$/.test(ed)) ed = ed.slice(0, 4) + '-W' + ed.slice(5);
    var wk = $('#status-week');
    if (wk) wk.textContent = ed || '2026-W52';
    var ddayEl = $('#hero-dday'), subEl = $('#hero-dday-btn'), dateEl = $('#dday-quick-date');
    var exam = STORE_OK ? globalExamDate() : '';
    if (exam) {
      var dd = ddayInfo(exam);
      if (ddayEl) {
        ddayEl.textContent = dd.text;
        ddayEl.className = 'ehero__dday' + (dd.cls === 'dday--today' ? ' is-today' : (dd.cls === 'dday--past' ? ' is-past' : ''));
      }
      if (subEl) subEl.textContent = exam.slice(0, 4) + '년 ' + parseInt(exam.slice(5, 7), 10) + '월 ' + parseInt(exam.slice(8, 10), 10) + '일 면접';
    } else {
      if (ddayEl) { ddayEl.textContent = 'D-day'; ddayEl.className = 'ehero__dday'; }
      if (subEl) subEl.textContent = '면접일 정하기 ›';
    }
    if (dateEl && document.activeElement !== dateEl) dateEl.value = exam || '';
    var sS = $('#stat-streak'); if (sS) sS.textContent = String(STORE_OK ? streakDays() : 0);
    var sA = $('#stat-answers'); if (sA) sA.textContent = String(STORE_OK ? voiceAttempts().length : 0);
    var sH = $('#stat-hit'); if (sH) sH.textContent = avgKeywordHitText();
    var fc = focusCompany();
    if (!fc) return;
    var brand = fc.brand, cat = fc.cat;
    var mono = monogramOf(brand.name);
    var cov = $('#focus-cover');
    if (cov) { cov.textContent = mono; cov.classList.toggle('efocus__cover--long', mono.length > 2); }
    var nm = $('#focus-name'); if (nm) nm.textContent = brand.name;
    var lk = rivalLockInfo(cat, brand);
    var rv = rivalFor(cat, brand);
    var meta = $('#focus-meta');
    if (meta) meta.textContent = dirShortOf(cat) + ' · 경쟁사 ' + (lk.rivalName || rv.name || '—');
    var ev = $('#focus-ev-text'); if (ev) ev.textContent = homeEvidence(cat, brand);
    var gr = $('#focus-gr'); if (gr) gr.setAttribute('href', brand.gr_url || '');
    var cta = $('#btn-voice-start');
    if (cta) cta.setAttribute('data-qid', fc.qid);
    var rcta = $('#btn-rival-start');
    if (rcta) rcta.setAttribute('data-qid', fc.qid);
    renderRivalLog();
  }
  function renderDiscoveriesMatrix() {
    var host = $('#disc-pm-host');
    if (!host) return;
    var fc = focusCompany();
    if (!fc || !findCat(fc.cat.key)) return;
    var svg = positionMatrixSvg(fc.cat, fc.brand);
    svg.id = 'disc-position-svg';
    clear(host);
    host.appendChild(svg);
    var lab = $('#disc-pos-label');
    if (lab) lab.textContent = '포지션 매트릭스 · ' + fc.brand.name;
    var link = $('#disc-pm-link'); if (link) link.setAttribute('href', fc.brand.gr_url || '');
    var ev = $('#disc-pos-ev');
    if (ev) {
      var lk0 = rivalLockInfo(fc.cat, fc.brand);
      ev.textContent = '이번 주 ' + fc.brand.rank + '위 · ' + fmt1(fc.brand.score) + '점' + (lk0.has ? ' · 묶임 ' + lk0.pctTxt + '%' : '');
    }
  }
  function prefixIds(node, pre) {
    if (!node) return node;
    if (node.id) node.id = pre + node.id;
    var kids = node.querySelectorAll ? node.querySelectorAll('[id]') : [];
    for (var i = 0; i < kids.length; i++) kids[i].id = pre + kids[i].id;
    return node;
  }
  // Run fn() with the calm focus company loaded as the active record context
  // (used by the 내 기록 hub for cheatsheet / PNG without an active interview).
  function withFocusRecord(fc, fn) {
    var saved = {
      cat: state.cat, brand: state.brand, profile: state.profile, turns: state.turns,
      answers: state.answers, correctCount: state.correctCount, restored: state.restored,
      prevAttempt: state.prevAttempt, wrongTurns: state.wrongTurns, index: state.index
    };
    var profile = fc.profile || findProfile(fc.cat, fc.brand);
    var turns = buildInterview(fc.cat, fc.brand, profile).turns;
    var att = latestAttempt(fc.qid);
    var answers = turns.map(function (t, i) {
      var ok = (att && att.flags && att.flags[i] !== undefined) ? !!att.flags[i] : false;
      var pk = att && att.picks && att.picks[i] ? att.picks[i] : null;
      return { correct: ok, seedId: t.seedId, pickedText: pk ? pk.picked : '', correctText: pk ? pk.answer : '' };
    });
    state.cat = fc.cat; state.brand = fc.brand; state.profile = profile;
    state.turns = turns; state.answers = answers;
    state.correctCount = (att && typeof att.correct === 'number') ? att.correct : 0;
    state.restored = !!att; state.prevAttempt = null; state.wrongTurns = []; state.index = 0;
    try { return fn(); } finally {
      state.cat = saved.cat; state.brand = saved.brand; state.profile = saved.profile; state.turns = saved.turns;
      state.answers = saved.answers; state.correctCount = saved.correctCount; state.restored = saved.restored;
      state.prevAttempt = saved.prevAttempt; state.wrongTurns = saved.wrongTurns; state.index = saved.index;
    }
  }
  function renderRecords() {
    if (!VIEWS.records) return;
    var fc = focusCompany();
    var exam = STORE_OK ? (globalExamDate() || defaultExamDate()) : defaultExamDate();
    var miles = $('#rec-miles');
    if (miles && miles.parentNode) miles.parentNode.replaceChild(milestonesDom(exam, 'rec'), miles);
    var dhost = $('#rec-draft');
    if (dhost) {
      clear(dhost);
      if (fc) {
        dhost.appendChild(ce('p', 'rec-draft__co', fc.brand.name + (fc.cat ? ' · ' + dirShortOf(fc.cat) : '') + ' · 내 면접 준비도 ' + (latestAttempt(fc.qid) && typeof latestAttempt(fc.qid).syncPct === 'number' ? latestAttempt(fc.qid).syncPct : 0) + '%'));
        var draftTxt = '';
        try {
          draftTxt = assembleAnswer(fc.cat, fc.brand, fc.profile || findProfile(fc.cat, fc.brand), draftSelFor(fc.qid)).join(' ');
        } catch (e) { draftTxt = ''; }
        if (draftTxt) dhost.appendChild(ce('p', 'rec-draft__txt', draftTxt));
        else dhost.appendChild(ce('p', 'rec-draft__empty', fc.brand.name + ' 1분 답변 초안은 3턴 훈련을 마치면 여기에 저장돼요.'));
        var memo = (STORE_OK && store.notes && store.notes[fc.qid] && store.notes[fc.qid].text) ? String(store.notes[fc.qid].text).trim() : '';
        if (memo) dhost.appendChild(ce('p', 'rec-draft__empty', '내 답변 메모: ' + memo));
      } else {
        dhost.appendChild(ce('p', 'rec-draft__empty', '아직 저장한 1분 답변 초안이 없어요. 회사 3턴 훈련을 마치면 여기에 저장됩니다.'));
      }
    }
    var rev = $('#rec-btn-review');
    if (rev) {
      var wn = STORE_OK ? wrongCount() : 0;
      rev.textContent = wn > 0 ? ('복습할 오답 ' + wn + '개 다시 풀기') : '복습할 오답 없음';
      rev.disabled = wn <= 0;
    }
    var dr = $('#rec-btn-drill');
    if (dr) { dr.disabled = !fc; dr.textContent = fc ? (fc.brand.name + ' 50문제+ 심화 훈련') : '50문제+ 심화 훈련'; }
    var op = $('#rec-btn-open-prep');
    if (op) op.disabled = !(fc && store.prep && store.prep[fc.qid]);
    // v14: 내 1분 음성 답변 기록 (localStorage voice attempts)
    var vlog = $('#rec-voice-log');
    if (vlog) {
      clear(vlog);
      var atts = voiceAttempts();
      if (!atts.length) {
        vlog.appendChild(ce('p', 'rec-draft__empty', '아직 1분 음성 답변 기록이 없어요. 홈에서 1분 음성 답변을 시작하면 점수·키워드 적중·말 빠르기가 여기에 쌓입니다.'));
      } else {
        var ul = ce('ul', 'rec-vlist');
        atts.slice(0, 6).forEach(function (a) {
          var li = ce('li', 'rec-vrow');
          var top = ce('div', 'rec-vrow__top');
          top.appendChild(ce('b', 'rec-vrow__score', String(a.score) + '점'));
          top.appendChild(ce('span', 'rec-vrow__co', a.brandName + (a.level ? ' · 꼬리질문' : '')));
          var dd = new Date(a.at);
          top.appendChild(ce('span', 'rec-vrow__when', pad2(dd.getMonth() + 1) + '.' + pad2(dd.getDate()) + ' ' + pad2(dd.getHours()) + ':' + pad2(dd.getMinutes())));
          li.appendChild(top);
          li.appendChild(ce('p', 'rec-vrow__meta', '키워드 ' + a.hits + '/4 · 말 빠르기 ' + a.spm + '자/분 · 군더더기 ' + a.fillerCount + '회 · 빈말 ' + a.clicheCount + '개 · ' + a.sec + '초 활용'));
          ul.appendChild(li);
        });
        vlog.appendChild(ul);
      }
    }
    var recGr = $('#rec-gr-link');
    if (recGr && fc && fc.brand && fc.brand.gr_url) recGr.setAttribute('href', fc.brand.gr_url);
    if (fc) {
      withFocusRecord(fc, function () {
        var m = cheatsheetModel();
        var csHost = $('#rec-cheatsheet-host');
        if (csHost) { clear(csHost); csHost.appendChild(prefixIds(buildCheatsheetNode(m), 'recp-')); }
        var psHost = $('#rec-print-sheet');
        if (psHost) { clear(psHost); psHost.appendChild(prefixIds(buildPrintSheet(m), 'recp-')); }
      });
    }
  }
  function initEinkTabs() {
    if (!VIEWS.home) return;
    $$('.tabbar__btn[data-view]').forEach(function (b) {
      b.addEventListener('click', function () { showTabview(b.getAttribute('data-view')); });
    });
    var sub = $('#hero-dday-btn'), dateEl = $('#dday-quick-date');
    if (sub && dateEl) {
      sub.addEventListener('click', function () {
        dateEl.hidden = !dateEl.hidden;
        sub.setAttribute('aria-expanded', dateEl.hidden ? 'false' : 'true');
        if (!dateEl.hidden) { try { dateEl.focus(); } catch (e) {} }
      });
    }
    if (dateEl) {
      dateEl.addEventListener('change', function () {
        setGlobalExamDate(dateEl.value);
        if (dateEl.value) dateEl.hidden = true;
        var sb = $('#hero-dday-btn'); if (sb) sb.setAttribute('aria-expanded', 'false');
      });
      dateEl.addEventListener('input', function () {
        if (/^\d{4}-\d{2}-\d{2}$/.test(dateEl.value)) setGlobalExamDate(dateEl.value);
      });
    }
    // v15: 「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 opens the side-by-side briefing for the focus company
    var rStart = $('#btn-rival-start');
    if (rStart) rStart.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      openRivalBrief(fc.cat, fc.brand);
    });
    // v14: 1분 음성 답변 시작 (+ 키보드 60초 / 예시 1클릭 미리보기, 같은 타이머·채점기)
    var vStart = $('#btn-voice-start');
    if (vStart) vStart.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      startVoiceSession(fc.cat, fc.brand, { mode: 'voice' });
    });
    var tStart = $('#btn-type-start');
    if (tStart) tStart.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      startVoiceSession(fc.cat, fc.brand, { mode: 'type' });
    });
    var dStart = $('#btn-demo-grade');
    if (dStart) dStart.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      startVoiceSession(fc.cat, fc.brand, { mode: 'demo' });
    });
    var bChange = $('#btn-change-company');
    if (bChange) bChange.addEventListener('click', function () { showTabview('companies'); });
    // 회사 directory: live search + topic pills + tap → 3-turn training
    var search = $('#company-search'), list = $('#company-list'), empty = $('#company-empty');
    var pills = $$('#topic-pills .filterpill');
    var curTopic = 'all';
    function applyCompanyFilter() {
      if (!list) return;
      var q = (search && search.value ? search.value : '').trim().toLowerCase();
      var shown = 0;
      $$('.company-line', list).forEach(function (line) {
        var r = line.querySelector('.company-row');
        if (!r) return;
        var okT = curTopic === 'all' || r.getAttribute('data-topic') === curTopic;
        var okQ = !q || (r.getAttribute('data-name') || '').indexOf(q) >= 0;
        var ok = okT && okQ;
        line.hidden = !ok;
        r.hidden = !ok;
        if (ok) shown += 1;
      });
      if (empty) empty.hidden = shown > 0;
    }
    if (search) search.addEventListener('input', applyCompanyFilter);
    pills.forEach(function (p) {
      p.addEventListener('click', function () {
        curTopic = p.getAttribute('data-topic') || 'all';
        pills.forEach(function (x) {
          var on = x === p;
          x.classList.toggle('is-active', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        applyCompanyFilter();
      });
    });
    if (list) $$('.company-row', list).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var catKey = btn.getAttribute('data-category');
        var eid = btn.getAttribute('data-entity-id');
        var cid = btn.getAttribute('data-company-id');
        var cat = findCat(catKey);
        if (cat) {
          var brand = null;
          for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].id === eid) brand = cat.pool[i];
          if (brand) { startInterview(cat, brand); return; }
        }
        var hit = cid ? resolveCompany(cid) : null;
        if (hit) { startInterview(hit.cat, hit.brand); return; }
        showCompanyLoadingPanel(cid || eid);
        resolveCompanyFromSnapshot(cid || eid).then(function (h) {
          if (h) { setPickerState(null); startInterview(h.cat, h.brand); }
          else showCompanyNotFoundPanel(cid || eid);
        });
      });
    });
    // v14: resolve any of the 144 brands (embedded 4 topics first, then cached snapshot.json) → 60s voice session
    function startVoiceById(btn) {
      var catKey = btn.getAttribute('data-category');
      var eid = btn.getAttribute('data-entity-id');
      var cid = btn.getAttribute('data-company-id');
      var cat = findCat(catKey);
      if (cat) {
        for (var i = 0; i < cat.pool.length; i++) {
          if (cat.pool[i].id === eid || cat.pool[i].slug === cid) { startVoiceSession(cat, cat.pool[i], { mode: 'voice' }); return; }
        }
      }
      var hit = cid ? resolveCompany(cid) : null;
      if (hit) { startVoiceSession(hit.cat, hit.brand, { mode: 'voice' }); return; }
      resolveCompanyFromSnapshot(cid || eid).then(function (h) {
        if (h) startVoiceSession(h.cat, h.brand, { mode: 'voice' });
        else toast('회사 정보를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
      });
    }
    // v14: company-voice button per row → straight into that company's 60s voice session
    $$('.company-voice', list).forEach(function (btn) {
      btn.addEventListener('click', function (ev) {
        ev.stopPropagation();
        startVoiceById(btn);
      });
    });
    // v14: discovery cards → 「이 수치로 1분 답변 연습하기」
    $$('.disc-voice-link').forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (btn.id === 'disc-pm-voice') {
          var fcpm = focusCompany();
          if (fcpm) startVoiceSession(fcpm.cat, fcpm.brand, { mode: 'voice' });
          return;
        }
        startVoiceById(btn);
      });
    });
    var bVoice = $('#rec-btn-voice');
    if (bVoice) bVoice.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      startVoiceSession(fc.cat, fc.brand, { mode: 'voice' });
    });
    // 내 기록 hub actions
    var bIcs = $('#rec-btn-ics');
    if (bIcs) bIcs.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      var exam = STORE_OK ? (globalExamDate() || defaultExamDate()) : defaultExamDate();
      try {
        var built = buildMilestonesIcs(fc.cat, fc.brand, exam);
        downloadTextFile(built.filename, built.text, 'text/calendar;charset=utf-8');
        var msg = $('#rec-ics-msg');
        if (msg) msg.textContent = '면접 D-day 복습 4단계 .ics를 저장했어요 (' + built.exam + ' 기준 · D-7 · D-3 · D-1 · 당일 · 4개 일정).';
        toast('복습 4단계 .ics 저장됨');
      } catch (e) {
        var msg2 = $('#rec-ics-msg');
        if (msg2) msg2.textContent = '캘린더 파일을 만들지 못했어요.';
      }
    });
    var bReview = $('#rec-btn-review');
    if (bReview) bReview.addEventListener('click', function () { startReviewFromStore(); });
    var bOpenPrep = $('#rec-btn-open-prep');
    if (bOpenPrep) bOpenPrep.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      if (store.prep && store.prep[fc.qid]) openPrep(fc.qid);
      else toast('저장한 면접 패스가 없어요');
    });
    var bDrill = $('#rec-btn-drill');
    if (bDrill) bDrill.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      startDrill(fc.cat, fc.brand, { returnTo: 'home' });
    });
    var bCheat = $('#rec-btn-cheatsheet');
    if (bCheat) bCheat.addEventListener('click', function () {
      renderRecords();
      var msg = $('#rec-kit-msg');
      if (msg) msg.textContent = 'A4 흑백 1장 치트시트만 인쇄돼요. 인쇄 대화상자에서 「PDF로 저장」도 가능해요.';
      document.body.classList.add('records-print');
      function cleanup() { document.body.classList.remove('records-print'); window.removeEventListener('afterprint', cleanup); }
      window.addEventListener('afterprint', cleanup);
      try { window.print(); } catch (e) { cleanup(); }
      setTimeout(cleanup, 1200);
    });
    var bPng = $('#rec-btn-png');
    if (bPng) bPng.addEventListener('click', function () {
      var fc = focusCompany(); if (!fc) return;
      var msg = $('#rec-kit-msg');
      withFocusRecord(fc, function () {
        savePng();
      });
      if (msg) msg.textContent = '면접 패스 카드 PNG를 저장했어요 (1080×1350 · E-ink monochrome).';
    });
  }

  // ==========================================================================
  // v14: 「면접 패스 — 1분 음성 압박 면접관」
  //   Home CTA → 60s voice pressure session (Web Speech API ko-KR interim) →
  //   instant local speech & GenRank fact-check report → next-action loop.
  //   Zero API calls: every number comes from the embedded snapshot.json.
  // ==========================================================================
  var VOICE_SECONDS = 60;
  var VOICE_FILLERS = ['음', '어', '그', '약간', '좀', '그냥', '이제', '뭐지', '진짜', '되게'];
  var VOICE_CLICHES = [
    { label: '열심히 하겠습니다', re: /열심히\s*하겠(습니다|어요|다|음)/ },
    { label: '최선을 다하겠습니다', re: /최선을\s*다하겠(습니다|어요|다|음)/ },
    { label: '성실하게', re: /성실(하게|한\s*자세|히)/ },
    { label: '배우는 자세', re: /배우는\s*자세/ },
    { label: '기여하고 싶습니다', re: /기여하고\s*싶(습니다|어요|다|음)/ },
    { label: '누구보다', re: /누구보다/ },
    { label: '책임감 있게', re: /책임감\s*있게/ },
    { label: '어떤 일이든', re: /어떤\s*일이든/ },
    { label: '열정을 가지고', re: /열정을?\s*(가지고|갖고)/ }
  ];
  var VOICE_DOMAIN_TOKENS = {
    'orgs-companies': ['기업', '회사', '대기업', '취업'],
    'products-electronics-phones': ['스마트폰', '폰', '태블릿', '모바일'],
    'software-ai-assistants': ['AI', '챗봇', '어시스턴트', '인공지능'],
    'activities-learning': ['학습', '공부', '자격증', '스킬'],
    'software-entertainment-live': ['라이브', '스트리밍', '방송'],
    'content-gaming-esports': ['e스포츠', '게임', '팀'],
    'content-gaming-mobile': ['모바일', '게임'],
    'software-entertainment-videostreaming': ['영상', '스트리밍', 'OTT', '동영상'],
    'services-restaurant-brands': ['외식', '프랜차이즈', '음식', '레스토랑'],
    'places-cafes': ['카페', '베이커리', '커피'],
    'products-food-coffee': ['커피', '카페'],
    'services-food': ['배달', '밀키트', '음식'],
    'services-travel-airlines': ['항공사', '항공', '여행'],
    'places-travel-attractions': ['관광', '명소', '여행'],
    'services-fitness-gyms': ['헬스장', '운동', '피트니스', '헬스'],
    'services-financial-banks': ['은행', '뱅킹', '금융'],
    'services-telecom-mobile': ['통신사', '통신', '이동통신'],
    'software-ecommerce-shopping': ['쇼핑', '오픈마켓', '이커머스']
  };
  var VOICE_BRAND_ALIASES = {
    'Samsung Electronics': ['삼성전자', '삼성'], 'SK하이닉스': ['하이닉스'], 'LG유플러스': ['유플러스'],
    'Google Gemini': ['제미나이', '제미니'], 'ChatGPT': ['챗지피티', '챗GPT'], 'SK텔레콤': ['SKT'],
    'KB국민은행': ['국민은행'], 'YouTube Live': ['유튜브'], 'Genshin Impact': ['원신'],
    'Honkai: Star Rail': ['붕괴 스타레일', '스타레일'], 'Singapore Airlines': ['싱가포르 항공'],
    'Qatar Airways': ['카타르 항공'], 'Korean Air': ['대한항공'], 'N서울타워': ['남산타워'],
    'Microsoft Copilot (Microsoft 365용)': ['코파일럿', 'Microsoft Copilot'], 'Perplexity AI': ['퍼플렉시티']
  };

  var voiceState = {
    active: false, finished: false, mode: 'voice', demoUsed: false, cat: null, brand: null, profile: null,
    qid: '', level: 0, question: '', evidence: '', grUrl: '', rival: false, rivalInfo: null,
    startedAt: 0, deadline: 0, elapsedMs: 0, timerId: null,
    recognition: null, recActive: false, recRestarts: 0, finalText: '', interimText: '', hadError: false,
    audioCtx: null, stream: null, meterRaf: null, analyser: null,
    report: null, bubble: ''
  };
  var lastVoiceReport = null;
  var lastRivalReport = null;
  function voiceModePrefix() {
    if (voiceState.rival) return '맞대결' + (voiceState.level > 0 ? ' 꼬리질문' : '');
    return voiceState.level > 0 ? '꼬리질문' : '질문';
  }

  function voiceAttempts() {
    return (STORE_OK && store.voice && Array.isArray(store.voice.attempts)) ? store.voice.attempts : [];
  }
  function avgKeywordHitText() {
    var a = voiceAttempts();
    if (!a.length) return '0%';
    var sum = 0, n = 0;
    a.forEach(function (x) { if (typeof x.hits === 'number') { sum += x.hits; n += 1; } });
    if (!n) return '0%';
    return Math.round((sum / (n * 4)) * 100) + '%';
  }
  function homeEvidence(cat, brand) {
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || null;
    var chg = (mom && mom.change_pct !== null && mom.change_pct !== undefined) ? ((mom.change_pct >= 0 ? '+' : '') + fmt1(mom.change_pct) + '%') : '—';
    var lockBit = lk.has ? ('‘' + lk.rivalName + '’와 묶임 ' + lk.pctTxt + '%') : '경쟁사 동반 언급 기록 없음';
    return '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + lockBit + ' · 최근 4주 ' + chg + ' ' + (mom && mom.label ? mom.label : '');
  }
  function voiceCompact(s) { return String(s === undefined || s === null ? '' : s).toLowerCase().replace(/\s+/g, ''); }
  function voiceNameTokens(name) {
    var out = [];
    function add(s) { var c = voiceCompact(s); if (c && out.indexOf(c) === -1) out.push(c); }
    add(name);
    add(String(name || '').replace(/\([^)]*\)/g, '').trim());
    (VOICE_BRAND_ALIASES[name] || []).forEach(add);
    return out;
  }
  function voiceDomainInfo(cat, profile) {
    var tokens = [];
    function add(s) { var c = voiceCompact(s); if (c && c.length >= 2 && tokens.indexOf(c) === -1) tokens.push(c); }
    if (profile && profile.keywords) profile.keywords.forEach(add);
    if (profile && profile.sector) String(profile.sector).split(/[·,/]/).forEach(function (x) { add(x.trim()); });
    (VOICE_DOMAIN_TOKENS[cat.key] || []).forEach(add);
    String(cat.name || '').split(/\s*및\s*|\s+/).forEach(add);
    if (!tokens.length) add(cat.name);
    var label = (profile && profile.keywords && profile.keywords.length) ? profile.keywords.join(' · ') : cat.name;
    return { tokens: tokens, label: label };
  }

  function buildVoiceKeywordModel(cat, brand, profile) {
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || {};
    var compToks = voiceNameTokens(brand.name);
    var rivalToks = lk.has ? voiceNameTokens(lk.rivalName) : [];
    if (!lk.has) {
      (cat.pool || []).forEach(function (b) { if (b.id !== brand.id) voiceNameTokens(b.name).forEach(function (t) { if (rivalToks.indexOf(t) === -1) rivalToks.push(t); }); });
    }
    var dom = voiceDomainInfo(cat, profile);
    var scoreTxt = fmt1(brand.score);
    var metricToks = [];
    function addTok(list, s) { var c = voiceCompact(s); if (c && list.indexOf(c) === -1) list.push(c); }
    addTok(metricToks, brand.rank + '위');
    addTok(metricToks, scoreTxt + '점');
    addTok(metricToks, scoreTxt);
    addTok(metricToks, String(Math.floor(brand.score)) + '점');
    if (lk.has) { addTok(metricToks, lk.pctTxt + '%'); addTok(metricToks, lk.pctTxt); addTok(metricToks, '묶임'); }
    if (mom.label) addTok(metricToks, mom.label);
    if (mom.change_pct !== null && mom.change_pct !== undefined) {
      addTok(metricToks, (mom.change_pct >= 0 ? '+' : '') + mom.change_pct + '%');
      addTok(metricToks, Math.abs(mom.change_pct) + '%');
    }
    var chg = (mom.change_pct !== null && mom.change_pct !== undefined) ? ((mom.change_pct >= 0 ? '+' : '') + fmt1(mom.change_pct) + '%') : '—';
    return [
      { key: 'company', label: '회사명', weight: 10, tokens: compToks, shown: brand.name,
        evidence: '이번 주 ' + brand.rank + '위 · ' + scoreTxt + '점 · AI ' + (brand.ai_surfaces || 0) + '/' + (brand.ai_surfaces_total || 6) + '곳 언급',
        link: brand.gr_url },
      { key: 'rival', label: lk.has ? '경쟁사 비교' : '같은 주제 경쟁사', weight: 20, tokens: rivalToks,
        shown: lk.has ? lk.rivalName : '같은 주제 8곳 경쟁사 이름',
        evidence: lk.has ? ('‘' + lk.rivalName + '’와 함께 언급 ' + lk.shared + '답변 · 묶임 지수 ' + lk.pctTxt + '%') : '동반 언급 1위 기록 없음 · 같은 주제 8곳 비교',
        link: lk.has ? ((brand.co_top && brand.co_top.gr_url) || brand.gr_url) : cat.gr_url },
      { key: 'domain', label: '주제·도메인 키워드', weight: 15, tokens: dom.tokens, shown: dom.label,
        evidence: cat.name + ' 주제 · ' + (profile ? profile.sector : '측정 주 ' + cat.week_start),
        link: cat.gr_url },
      { key: 'metric', label: '실측 지표', weight: 15, tokens: metricToks,
        shown: brand.rank + '위 · ' + scoreTxt + '점' + (lk.has ? ' · 묶임 ' + lk.pctTxt + '%' : ''),
        evidence: '이번 주 ' + brand.rank + '위 · ' + scoreTxt + '점 · 최근 4주 ' + chg + ' ' + (mom.label || ''),
        link: brand.gr_url }
    ];
  }

  function voiceDataLine(cat, brand) {
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || {};
    var chg = (mom.change_pct !== null && mom.change_pct !== undefined) ? ((mom.change_pct >= 0 ? '+' : '') + fmt1(mom.change_pct) + '%') : '—';
    var bits = ['이번 주 ' + brand.rank + '위', fmt1(brand.score) + '점'];
    if (lk.has) bits.push('‘' + lk.rivalName + '’와 함께 언급 ' + lk.shared + '답변 · 묶임 ' + lk.pctTxt + '%');
    else bits.push('동반 언급 1위 기록 없음');
    bits.push('최근 4주 ' + chg + ' ' + (mom.label || ''));
    return bits.join(' · ');
  }
  function buildVoiceQuestion(cat, brand, profile) {
    var lk = rivalLockInfo(cat, brand);
    var rival = lk.rivalName || '같은 주제 경쟁사';
    if (!lk.has) {
      return '‘' + brand.name + '’는 이번 주 ' + dirShortOf(cat) + ' ' + brand.rank + '위(' + fmt1(brand.score) + '점)입니다. ' +
        '이 주제에서 특정 경쟁사와 붙지 않고 단독으로 언급되는 회사예요. ‘' + brand.name + '’의 역할과 강점을 근거와 함께 60초 안에 설명해 보세요.';
    }
    var v = fnv1a(brand.id + ':voice') % 3;
    if (v === 0) {
      return '‘' + brand.name + '’ ' + brand.rank + '위. 가장 자주 함께 언급되는 경쟁사는 ‘' + rival + '’(' + lk.shared + '답변 · 묶임 ' + lk.pctTxt + '%)입니다. ' +
        '‘' + rival + '’와 비교해 ‘' + brand.name + '’만의 차별점 하나와 그 근거를 60초 안에 말해 보세요.';
    }
    if (v === 1) {
      return '면접관: “‘' + brand.name + '’를 한 문장으로 소개하고, ‘' + rival + '’와 무엇이 다른지 말해 보세요.” ' +
        'GenRank 4주 그래프에서 두 회사는 ' + lk.union + '답변 중 ' + lk.shared + '답변에 함께 등장했습니다. 이 수치를 근거로 60초 안에 답하세요.';
    }
    return '‘' + brand.name + '’는 이번 주 ' + dirShortOf(cat) + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점입니다. ' +
      '‘' + rival + '’와의 묶임 지수는 ' + lk.pctTxt + '%예요. 지금 바로 60초 자기소개에 이 수치와 차별점을 넣어 말해 보세요.';
  }

  function buildSampleAnswer(cat, brand, profile) {
    var lk = rivalLockInfo(cat, brand);
    var dom = voiceDomainInfo(cat, profile);
    var domWord = (profile && profile.keywords && profile.keywords.length) ? profile.keywords[0]
      : ((VOICE_DOMAIN_TOKENS[cat.key] && VOICE_DOMAIN_TOKENS[cat.key][0]) || cat.name);
    var rival = lk.has ? lk.rivalName : '같은 주제의 다른 회사';
    return brand.name + '는 ' + domWord + '을 중심으로 하는 회사라고 생각합니다. 음, ' +
      (lk.has ? ('‘' + rival + '’처럼 넓게 가는 것과 달리 ' + brand.name + '는 ' + domWord + '에 집중한다는 점이 차별점이고, ')
        : (cat.name + ' 주제 안에서 독립적인 위치에 있고, ')) +
      '면접에서도 이 차이를 말씀드리겠습니다. 입사하면 열심히 하겠습니다.';
  }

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
  function detectCliches(text) {
    var t = String(text || '');
    var out = [];
    VOICE_CLICHES.forEach(function (c) { if (c.re.test(t) && out.indexOf(c.label) === -1) out.push(c.label); });
    return out;
  }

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

  function buildFollowupQuestion(cat, brand, profile, report) {
    var r = report || lastVoiceReport || { missing: [], cliches: [], fillers: [], fillerCount: 0, followupLevel: 0 };
    var lk = rivalLockInfo(cat, brand);
    var rival = lk.rivalName || '같은 주제 경쟁사';
    var miss = r.missing || [];
    var mom = brand.momentum || {};
    var chg = (mom.change_pct !== null && mom.change_pct !== undefined) ? ((mom.change_pct >= 0 ? '+' : '') + fmt1(mom.change_pct) + '%') : '—';
    if (miss.indexOf('rival') !== -1) {
      return {
        question: '방금 답변에 경쟁사 이름이 없었어요. 가장 자주 함께 언급된 ‘' + rival + '’(' + (lk.has ? (lk.shared + '답변 · 묶임 ' + lk.pctTxt + '%') : '기록 없음') + ')와 ‘' + brand.name + '’의 차이를 딱 하나만, 15초 안에 말해 보세요.',
        evidence: lk.has ? ('‘' + rival + '’와 함께 언급 ' + lk.shared + '답변 · 묶임 지수 ' + lk.pctTxt + '%') : '같은 주제 8곳 비교',
        grUrl: lk.has ? ((brand.co_top && brand.co_top.gr_url) || brand.gr_url) : cat.gr_url
      };
    }
    if (miss.indexOf('metric') !== -1) {
      return {
        question: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이라는 수치를 빼고 말했어요. 이 숫자를 근거로 “왜 ‘' + brand.name + '’가 이 순위인지” 15초로 설명해 보세요.',
        evidence: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · 최근 4주 ' + chg + ' ' + (mom.label || ''),
        grUrl: brand.gr_url
      };
    }
    if (miss.indexOf('domain') !== -1) {
      var dom = voiceDomainInfo(cat, profile);
      return {
        question: '‘' + dom.label + '’ 같은 이 주제 핵심 단어 없이 말했어요. ‘' + brand.name + '’가 이 주제에서 왜 자주 언급되는지 한 가지만 근거로 말해 보세요.',
        evidence: cat.name + ' 주제 · 측정 주 ' + cat.week_start,
        grUrl: cat.gr_url
      };
    }
    if (miss.indexOf('company') !== -1) {
      return {
        question: '방금 답변에 회사 이름이 없었어요. “저는 ‘' + brand.name + '’에 지원한 이유가 ___입니다”로 시작해 15초 안에 한 문장으로 말해 보세요.',
        evidence: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점', grUrl: brand.gr_url
      };
    }
    if (r.cliches && r.cliches.length) {
      return {
        question: '‘' + r.cliches[0] + '’ 대신, ‘' + brand.name + '’의 ' + (lk.has ? ('‘' + rival + '’ 대비 묶임 지수 ' + lk.pctTxt + '%') : (brand.rank + '위 · ' + fmt1(brand.score) + '점')) + ' 수치를 넣어 같은 질문을 15초 안에 다시 말해 보세요.',
        evidence: voiceDataLine(cat, brand), grUrl: brand.gr_url
      };
    }
    if ((r.fillerCount || 0) >= 3) {
      return {
        question: '군더더기 ‘' + (r.fillers && r.fillers[0] ? r.fillers[0].word : '음') + '’ 없이, 같은 답변을 15초 안에 한 번 더 또렷하게 말해 보세요.',
        evidence: voiceDataLine(cat, brand), grUrl: brand.gr_url
      };
    }
    var variant = ((r.followupLevel || 0) + 1) % 2;
    if (variant === 0) {
      return {
        question: '그 차별화를 지원 직무에서 어떻게 쓸지 ‘10초 · 하나만’ 더 말해 보세요. ‘' + brand.name + '’의 ' + (profile && profile.keywords && profile.keywords.length ? profile.keywords[0] : '강점') + '과 연결하면 좋아요.',
        evidence: voiceDataLine(cat, brand), grUrl: brand.gr_url
      };
    }
    return {
      question: '면접관: “마지막으로 ‘' + brand.name + '’ ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이라는 오늘의 GenRank 실측을 한 문장으로 요약해 보세요.”',
      evidence: voiceDataLine(cat, brand), grUrl: brand.gr_url
    };
  }

  function buildImprovedDraft(cat, brand, profile) {
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || {};
    var chg = (mom.change_pct !== null && mom.change_pct !== undefined) ? ((mom.change_pct >= 0 ? '+' : '') + fmt1(mom.change_pct) + '%') : '';
    var dom = voiceDomainInfo(cat, profile);
    var s1 = brand.name + '는 ' + dirShortOf(cat) + ' 주제에서 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이고, 최근 4주 ' + (chg || '기록 없음') + ' ' + (mom.label || '') + ' 흐름입니다.';
    var s2 = lk.has
      ? ('특히 ‘' + lk.rivalName + '’와 함께 언급된 답변이 ' + lk.shared + '건(묶임 지수 ' + lk.pctTxt + '%)으로 가장 많아 두 회사는 자주 비교되므로, 저는 ' + dom.label + ' 관점에서 차이를 한 문장으로 말하겠습니다.')
      : ('이번 주에는 특정 경쟁사와의 동반 언급 1위가 없을 만큼 ' + cat.name + ' 주제에서 독립적으로 언급되고 있어, 저는 ' + dom.label + ' 관점에서 이 회사의 역할을 말하겠습니다.');
    var s3 = (profile && profile.keywords && profile.keywords.length)
      ? ('입사 후에는 ' + profile.keywords.slice(0, 2).join('·') + ' 같은 ' + (profile.sector || dom.label) + ' 역량으로 ' + brand.name + '의 강점을 바로 업무에 연결하겠습니다.')
      : ('입사 후에는 ' + dom.label + ' 이해를 바탕으로 ' + brand.name + '의 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 근거를 실제 업무에 연결하겠습니다.');
    return [s1, s2, s3];
  }

  // ---------------------------------------------------- voice session runtime
  function voiceCurrentText() {
    if (voiceState.mode === 'type') {
      var ta = $('#voice-textarea');
      if (ta && !ta.hidden) return ta.value || '';
    }
    return (voiceState.finalText || '') + (voiceState.interimText || '');
  }
  function voiceRenderTranscript() {
    var tr = $('#voice-transcript');
    if (!tr) return;
    clear(tr);
    if (voiceState.mode !== 'voice') return;
    if (voiceState.finalText || voiceState.interimText) {
      tr.appendChild(ce('span', 'vtranscript__final', voiceState.finalText || ''));
      tr.appendChild(ce('span', 'vtranscript__interim', voiceState.interimText || ''));
    } else {
      tr.appendChild(ce('span', 'vtranscript__hint', '마이크에 대고 말하면 여기에 실시간으로 받아쓰여요.'));
    }
  }
  function voiceUpdateStats() {
    var t = voiceCurrentText().trim();
    var chars = t.replace(/\s/g, '').length;
    var wc = t ? t.split(/\s+/).filter(Boolean).length : 0;
    var remain = Math.max(0, voiceState.deadline - Date.now()) / 1000;
    var el = $('#voice-stats');
    if (el) el.textContent = chars + '자 · ' + wc + '어절 · ' + remain.toFixed(1) + '초 남음';
  }
  function voiceShowError(code, msg, btnLabel, offerMicRetry) {
    var box = $('#voice-error');
    if (!box) return;
    clear(box);
    box.hidden = false;
    box.setAttribute('data-code', code || '');
    box.appendChild(ce('p', 'voice-error__msg', msg));
    var row = ce('div', 'voice-error__row');
    if (btnLabel) {
      var sw = ce('button', 'btn btn--sm', btnLabel);
      sw.type = 'button'; sw.id = 'voice-error-switch';
      sw.addEventListener('click', function () { switchVoiceToType('user'); });
      row.appendChild(sw);
    }
    if (offerMicRetry && (window.SpeechRecognition || window.webkitSpeechRecognition)) {
      var rm = ce('button', 'btn btn--sm', '마이크 다시 켜기');
      rm.type = 'button'; rm.id = 'voice-error-mic';
      rm.addEventListener('click', function () {
        if (!voiceState.active || voiceState.finished) return;
        var ta = $('#voice-textarea'); if (ta) ta.hidden = true;
        var tr = $('#voice-transcript'); if (tr) tr.hidden = false;
        var mic = $('#voice-mic'); if (mic) mic.hidden = false;
        voiceState.mode = 'voice'; voiceState.hadError = false; voiceState.recRestarts = 0;
        voiceState.finalText = (ta && ta.value) ? ta.value : voiceState.finalText;
        voiceState.interimText = '';
        var tag = $('#voice-mode-tag'); if (tag) tag.textContent = voiceModePrefix() + ' · 음성 모드 · 60초';
        clear(box); box.hidden = true;
        voiceStartMeter();
        if (!voiceStartRecognition()) switchVoiceToType('unsupported');
        voiceRenderTranscript();
      });
      row.appendChild(rm);
    }
    if (row.childNodes.length) box.appendChild(row);
  }
  function hideVoiceError() {
    var box = $('#voice-error');
    if (!box) return;
    box.hidden = true;
    clear(box);
  }
  function stopVoiceTimer() { if (voiceState.timerId) { clearInterval(voiceState.timerId); voiceState.timerId = null; } }
  function stopVoiceRecognition() {
    if (voiceState.recognition) {
      var rec = voiceState.recognition;
      voiceState.recActive = false;
      voiceState.recognition = null;
      try { rec.onend = null; rec.onresult = null; rec.onerror = null; rec.stop(); } catch (e) {}
    }
    voiceState.recActive = false;
  }
  function stopVoiceMeter() {
    if (voiceState.meterRaf) { try { cancelAnimationFrame(voiceState.meterRaf); } catch (e) {} voiceState.meterRaf = null; }
    if (voiceState.stream) { try { voiceState.stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {} voiceState.stream = null; }
    if (voiceState.audioCtx) { try { voiceState.audioCtx.close(); } catch (e) {} voiceState.audioCtx = null; }
    voiceState.analyser = null;
    var lvl = $('#voice-mic-level'); if (lvl) lvl.style.width = '0%';
  }
  function voiceStartMeter() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
    try {
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        if (!voiceState.active || voiceState.finished || voiceState.mode !== 'voice') {
          try { stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {}
          return;
        }
        voiceState.stream = stream;
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        var ctx = new AC();
        voiceState.audioCtx = ctx;
        var src = ctx.createMediaStreamSource(stream);
        var an = ctx.createAnalyser(); an.fftSize = 256;
        voiceState.analyser = an; src.connect(an);
        var buf = new Uint8Array(an.frequencyBinCount);
        function loop() {
          if (!voiceState.active || voiceState.finished || voiceState.mode !== 'voice') return;
          try {
            an.getByteFrequencyData(buf);
            var sum = 0;
            for (var i = 0; i < buf.length; i++) sum += buf[i];
            var pct = Math.max(0, Math.min(100, Math.round(sum / buf.length / 80 * 100)));
            var lvl = $('#voice-mic-level');
            if (lvl) lvl.style.width = pct + '%';
          } catch (e) {}
          voiceState.meterRaf = window.requestAnimationFrame(loop);
        }
        loop();
      }, function () { /* getUserMedia denied — SpeechRecognition error handler explains */ });
    } catch (e) {}
  }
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
  function voiceTick() {
    if (!voiceState.active || voiceState.finished) return;
    var now = Date.now();
    var remainMs = Math.max(0, voiceState.deadline - now);
    voiceState.elapsedMs = Math.min(VOICE_SECONDS * 1000, VOICE_SECONDS * 1000 - remainMs);
    var sec = remainMs / 1000;
    var cEl = $('#voice-count'); if (cEl) cEl.textContent = sec.toFixed(1);
    var pct = Math.min(100, (voiceState.elapsedMs / (VOICE_SECONDS * 1000)) * 100);
    var fill = $('#voice-bar-fill'); if (fill) fill.style.width = pct.toFixed(1) + '%';
    var bar = $('#voice-bar'); if (bar) bar.setAttribute('aria-valuenow', String(Math.round(voiceState.elapsedMs / 1000)));
    voiceUpdateStats();
    if (remainMs <= 0) finishVoiceSession('timeout');
  }
  function voiceStartTimer() {
    stopVoiceTimer();
    voiceTick();
    voiceState.timerId = setInterval(voiceTick, 100);
  }
  function voiceSkipTo(remainSec) {
    if (!voiceState.active || voiceState.finished) return false;
    var sec = Math.max(0, Number(remainSec) || 0);
    voiceState.startedAt = Date.now() - (VOICE_SECONDS - sec) * 1000;
    voiceState.deadline = Date.now() + sec * 1000;
    voiceTick();
    return true;
  }
  function voiceBackHome() {
    if (voiceState.active && !voiceState.finished) {
      stopVoiceTimer(); stopVoiceRecognition(); stopVoiceMeter();
      voiceState.active = false; voiceState.finished = true;
    }
    showOnly('home');
    showTabview(stateTab && stateTab !== 'home' ? stateTab : 'home');
    renderEinkHome();
  }
  function voiceSetActMsg(text, warn) {
    var m = $('#vf-msg');
    if (!m) return;
    m.textContent = text || '';
    m.className = 'rec-msg' + (warn ? ' is-warn' : '');
  }

  function startVoiceSession(cat, brand, opts) {
    opts = opts || {};
    if (!voiceEl || !vreportEl || !cat || !brand) return;
    stopVoiceTimer(); stopVoiceRecognition(); stopVoiceMeter(); hideVoiceError();
    var profile = findProfile(cat, brand);
    var level = Number(opts.followup) || 0;
    var isRival = !!opts.rival;
    var q;
    if (isRival && level === 0) q = buildRivalQuestion(cat, brand, profile);
    else if (level > 0) q = buildFollowupQuestion(cat, brand, profile, opts.report || lastVoiceReport || null);
    else q = { question: buildVoiceQuestion(cat, brand, profile), evidence: voiceDataLine(cat, brand), grUrl: brand.gr_url };
    voiceState.active = true; voiceState.finished = false; voiceState.demoUsed = false;
    voiceState.rival = isRival; voiceState.rivalInfo = isRival ? rivalFor(cat, brand) : null;
    voiceState.cat = cat; voiceState.brand = brand; voiceState.profile = profile;
    voiceState.qid = qidFor(cat, brand); voiceState.level = level;
    voiceState.question = q.question; voiceState.evidence = q.evidence || voiceDataLine(cat, brand);
    voiceState.grUrl = q.grUrl || brand.gr_url;
    voiceState.mode = opts.mode || 'voice';
    voiceState.finalText = ''; voiceState.interimText = ''; voiceState.hadError = false; voiceState.recRestarts = 0;
    voiceState.report = null;
    if (STORE_OK) {
      if (!store.activity) store.activity = { days: {}, lastPct: null, lastAt: null, examDate: '', focus: null };
      store.activity.focus = { catKey: cat.key, brandId: brand.id, at: Date.now() };
      if (!store.voice) store.voice = { attempts: [], last: null };
      markActivityDay();
      persist();
    }
    var qEl = $('#voice-question'); if (qEl) qEl.textContent = voiceState.question;
    var dEl = $('#voice-data'); if (dEl) dEl.textContent = voiceState.evidence;
    var vgr = $('#voice-gr-link'); if (vgr) vgr.setAttribute('href', voiceState.grUrl);
    var rfacts = $('#voice-rival-facts');
    if (rfacts) {
      if (isRival) { rfacts.hidden = false; rfacts.textContent = buildRivalFactsLine(cat, brand); }
      else { rfacts.hidden = true; rfacts.textContent = ''; }
    }
    var eyl = $('#voice-eyebrow-label'); if (eyl) eyl.textContent = isRival ? '경쟁사 맞대결 질문' : '압박 질문';
    var tag = $('#voice-mode-tag'); if (tag) tag.textContent = voiceModePrefix() + ' · 음성 모드 · 60초';
    var cEl = $('#voice-count'); if (cEl) cEl.textContent = '60.0';
    var fill = $('#voice-bar-fill'); if (fill) fill.style.width = '0%';
    var bar = $('#voice-bar'); if (bar) bar.setAttribute('aria-valuenow', '0');
    var mic = $('#voice-mic'); if (mic) mic.hidden = false;
    var micSt = $('#voice-mic-status'); if (micSt) micSt.textContent = '마이크 대기';
    var tr = $('#voice-transcript'); if (tr) tr.hidden = false;
    var ta = $('#voice-textarea'); if (ta) { ta.value = ''; ta.hidden = true; }
    voiceRenderTranscript();
    voiceUpdateStats();
    showOnly('voice');
    scrollTop();
    if (voiceState.mode === 'demo') {
      voiceState.demoUsed = true;
      voiceState.mode = 'type';
      var sample = isRival ? buildRivalSampleAnswer(cat, brand, profile) : buildSampleAnswer(cat, brand, profile);
      voiceState.finalText = sample;
      if (ta) ta.value = sample;
      voiceState.startedAt = Date.now() - 25000;
      voiceState.deadline = Date.now();
      finishVoiceSession('demo');
      return;
    }
    voiceState.startedAt = Date.now();
    voiceState.deadline = Date.now() + VOICE_SECONDS * 1000;
    if (voiceState.mode === 'type') {
      switchVoiceToType('user');
    } else {
      var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        switchVoiceToType('unsupported');
      } else {
        voiceStartMeter();
        if (!voiceStartRecognition()) switchVoiceToType('unsupported');
      }
    }
    voiceStartTimer();
  }

  function finishVoiceSession(reason) {
    if (!voiceState.active || voiceState.finished) return;
    var manual = reason === 'manual' || reason === 'sample';
    if (manual) {
      var check = voiceCurrentText().trim();
      if (!check) {
        voiceShowError('empty', '아직 답변이 비어 있어요. 한 문장이라도 말하거나 입력한 뒤 채점해 주세요. ‘예시 답변 넣어 보기’로 바로 체험할 수도 있어요.', '', false);
        return;
      }
    }
    var modeNow = voiceState.mode;
    var wasDemo = voiceState.demoUsed;
    voiceState.finished = true; voiceState.active = false;
    stopVoiceTimer(); stopVoiceRecognition(); stopVoiceMeter();
    var text = voiceCurrentText().trim();
    var elapsed;
    if (reason === 'demo' || reason === 'sample') elapsed = 25000;
    else if (reason === 'timeout') elapsed = VOICE_SECONDS * 1000;
    else elapsed = Math.max(1000, Math.min(VOICE_SECONDS * 1000, Date.now() - voiceState.startedAt));
    var sec = Math.max(1, Math.min(VOICE_SECONDS, elapsed / 1000));
    var isRival = !!voiceState.rival;
    var rep = isRival
      ? analyzeRivalSpeech(voiceState.cat, voiceState.brand, voiceState.profile, text, sec)
      : analyzeSpeech(voiceState.cat, voiceState.brand, voiceState.profile, text, sec);
    rep.followupLevel = voiceState.level;
    rep.question = voiceState.question;
    rep.mode = (wasDemo || reason === 'demo') ? 'demo' : (modeNow === 'type' ? 'type' : 'voice');
    rep.at = new Date().toISOString();
    var qkey = isRival ? ('rival:' + voiceState.brand.id + ':' + voiceState.level) : (voiceState.qid + ':' + voiceState.level);
    var prev = null;
    var list = isRival ? rivalAttempts() : voiceAttempts();
    for (var i = 0; i < list.length; i++) { if (list[i].qkey === qkey) { prev = list[i]; break; } }
    rep.prevScore = prev ? prev.score : null;
    rep.delta = prev ? rep.score - prev.score : null;
    rep.qkey = qkey;
    if (STORE_OK) {
      if (isRival) {
        recordRivalAttempt(rep);
      } else {
        if (!store.voice) store.voice = { attempts: [], last: null };
        store.voice.attempts.unshift({
          id: 'v' + Date.now() + Math.floor(Math.random() * 1000), qkey: qkey, qid: voiceState.qid,
          catKey: voiceState.cat.key, brandId: voiceState.brand.id, brandName: voiceState.brand.name,
          level: voiceState.level, question: voiceState.question, score: rep.score, hits: rep.hitCount,
          kwPts: rep.kwPts, spm: rep.spm, spmLabel: rep.spmLabel, sec: rep.sec, chars: rep.chars,
          fillerCount: rep.fillerCount, clicheCount: rep.clicheCount, mode: rep.mode, at: rep.at
        });
        if (store.voice.attempts.length > 60) store.voice.attempts.length = 60;
        store.voice.last = { catKey: voiceState.cat.key, brandId: voiceState.brand.id, qid: voiceState.qid, at: Date.now() };
      }
      if (store.activity) store.activity.focus = { catKey: voiceState.cat.key, brandId: voiceState.brand.id, at: Date.now() };
      markActivityDay();
      persist();
    }
    voiceState.report = rep;
    if (isRival) {
      lastRivalReport = rep;
      renderRivalReport(rep);
    } else {
      lastVoiceReport = rep;
      renderVoiceReport(rep);
    }
    renderEinkHome();
    scrollTop();
  }

  function renderVoiceReport(rep) {
    if (!vreportEl) return;
    var cat = rep.cat, brand = rep.brand, profile = rep.profile;
    showOnly('vreport');
    var t = $('#vf-title'); if (t) t.textContent = brand.name;
    var meta = $('#vf-meta');
    if (meta) meta.textContent = cat.name + ' · 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + (rep.mode === 'voice' ? '음성 답변' : rep.mode === 'demo' ? '예시 답변' : '타이핑 답변');
    var sc = $('#vf-score'); if (sc) sc.textContent = String(rep.score);
    var vd = $('#vf-verdict'); if (vd) vd.textContent = rep.verdict + (rep.followupLevel > 0 ? ' · 꼬리질문' : '');
    var dl = $('#vf-delta');
    if (dl) {
      if (rep.prevScore === null || rep.prevScore === undefined) {
        dl.textContent = '첫 시도 · 같은 질문 60초 다시 도전하면 변화를 보여 드려요';
        dl.className = 'vscore__delta';
      } else {
        var d = rep.score - rep.prevScore;
        dl.textContent = '이전 시도 대비 ' + (d > 0 ? '+' : '') + d + '점 (' + rep.prevScore + ' → ' + rep.score + ')';
        dl.className = 'vscore__delta' + (d > 0 ? ' is-up' : d < 0 ? ' is-down' : '');
      }
    }
    var ul = $('#vf-kw-list');
    if (ul) {
      clear(ul);
      rep.kws.forEach(function (k) {
        var li = ce('li', 'kw ' + (k.hit ? 'is-hit' : 'is-miss'));
        li.setAttribute('data-kw', k.key);
        li.appendChild(ce('span', 'kw__mark', k.hit ? '말함 ✓' : '빠짐 ✗'));
        var body = ce('span', 'kw__body');
        body.appendChild(ce('b', 'kw__label', k.label));
        body.appendChild(ce('span', 'kw__shown', k.shown));
        body.appendChild(ce('span', 'kw__ev', k.evidence));
        li.appendChild(body);
        var a = ce('a', 'kw__link', 'GenRank 원본 ↗');
        a.href = k.link || brand.gr_url; a.target = '_blank'; a.rel = 'noopener';
        a.setAttribute('aria-label', brand.name + ' ' + k.label + ' GenRank 원본 보기 (새 탭)');
        li.appendChild(a);
        ul.appendChild(li);
      });
    }
    var hb = $('#vf-habits-body');
    if (hb) {
      clear(hb);
      function habit(title, value, tag, note, cls) {
        var d = ce('div', 'vhabit' + (cls ? ' ' + cls : ''));
        d.appendChild(ce('span', 'vhabit__label', title));
        d.appendChild(ce('b', 'vhabit__val', value));
        if (tag) d.appendChild(ce('span', 'vhabit__tag', tag));
        if (note) d.appendChild(ce('p', 'vhabit__note', note));
        return d;
      }
      var spmNote = rep.chars < 10 ? '답변이 너무 짧아 말 빠르기를 계산하기 어려워요'
        : (rep.spmLabel === '안정적' ? '면접 권장 240–320자/분 안에 들어요' : '면접 권장은 240–320자/분이에요');
      hb.appendChild(habit('말 빠르기', rep.spm + '자/분', rep.spmLabel, spmNote, 'vhabit--spm'));
      hb.appendChild(habit('시간 활용', rep.sec + '초 / 60초', rep.timePts + '/10점', rep.sec >= 25 ? '60초 중 ' + rep.sec + '초를 말했어요' : '한 문장이라도 더 붙여 25초 이상 말해 보세요', 'vhabit--time'));
      var fnote = rep.fillerCount ? rep.fillers.map(function (f) { return '‘' + f.word + '’ ' + f.count + '회'; }).join(' · ') : '군더더기 없음 — 깔끔해요';
      hb.appendChild(habit('군더더기', rep.fillerCount + '회', rep.fillerCount >= 3 ? '줄이기' : '양호', fnote, 'vhabit--filler'));
      var cnote = rep.clicheCount ? rep.cliches.join(' · ') : '추상 빈말 없음 — 좋아요';
      hb.appendChild(habit('추상 빈말', rep.clicheCount + '개', rep.clicheCount ? '교체 필요' : '양호', cnote, 'vhabit--cliche'));
    }
    var ca = $('#vf-cliche-advice');
    if (ca) {
      clear(ca);
      if (rep.cliches.length) {
        ca.appendChild(ce('p', 'vcliche__title', '추상 빈말 → 이 회사 GenRank 실측으로 바꿔 말하세요'));
        var swapsUl = ce('ul', 'vcliche__list');
        var lk = rivalLockInfo(cat, brand);
        rep.cliches.forEach(function (cl) {
          var li = ce('li', 'vcliche__item');
          li.appendChild(ce('b', null, '‘' + cl + '’ → '));
          li.appendChild(document.createTextNode('“‘' + brand.name + '’는 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이고, ' + (lk.has ? '‘' + lk.rivalName + '’와 묶임 지수가 ' + lk.pctTxt + '%라서 ' : '') + voiceDomainInfo(cat, profile).label + ' 강점으로 차이를 만들겠습니다.”'));
          swapsUl.appendChild(li);
        });
        ca.appendChild(swapsUl);
      }
    }
    var fq = buildFollowupQuestion(cat, brand, profile, rep);
    var fqEl = $('#vf-followup-q'); if (fqEl) fqEl.textContent = fq.question;
    var fqEv = $('#vf-followup-ev');
    if (fqEv) {
      clear(fqEv);
      fqEv.appendChild(document.createTextNode('근거: ' + fq.evidence + ' '));
      var a = ce('a', 'gr-link', 'GenRank 원본 ↗');
      a.href = fq.grUrl || brand.gr_url; a.target = '_blank'; a.rel = 'noopener';
      fqEv.appendChild(a);
    }
    var draft = buildImprovedDraft(cat, brand, profile);
    var ol = $('#vf-draft-list');
    if (ol) { clear(ol); draft.forEach(function (s) { ol.appendChild(ce('li', null, s)); }); }
    rep.followup = fq;
    rep.draft = draft;
    var src = $('#vf-src-gr'); if (src) src.setAttribute('href', brand.gr_url || '');
    voiceSetActMsg('', false);
  }

  // ---- v14 shareable result card PNG (1080×1350) — E-ink monochrome
  function drawVoiceCard(canvas, rep) {
    var W = 1080, H = 1350;
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');
    try { ctx.textRendering = 'geometricPrecision'; } catch (e) {}
    var cat = rep.cat, brand = rep.brand;
    var BG = '#F4F2EC', CARD = '#FBF9F4', INK = '#1F1F1D', INK2 = '#52514C', MUTED = '#66655F', LINE = '#D5D2C9', TILE = '#E2E0D8', SOFT2 = '#ECEAE3';
    var pad = 78, right = W - pad, cw = right - pad;
    var MONO = '"JetBrains Mono","IBM Plex Mono","Noto Sans Mono CJK KR","SFMono-Regular",Consolas,monospace';
    ctx.fillStyle = BG; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = CARD; roundRect(ctx, 36, 36, W - 72, H - 72, 32); ctx.fill();
    ctx.strokeStyle = LINE; ctx.lineWidth = 2; roundRect(ctx, 36, 36, W - 72, H - 72, 32); ctx.stroke();
    ctx.textBaseline = 'alphabetic';
    function bold(text, x, y, size, fill, align, lw) {
      ctx.font = '800 ' + size + 'px ' + SANS; ctx.fillStyle = fill; ctx.textAlign = align || 'left';
      if (lw) { ctx.lineWidth = lw; ctx.strokeStyle = fill; ctx.lineJoin = 'round'; ctx.strokeText(text, x, y); }
      ctx.fillText(text, x, y);
    }
    function reg(text, x, y, size, fill, align, weight) {
      ctx.font = (weight || 400) + ' ' + size + 'px ' + SANS; ctx.fillStyle = fill; ctx.textAlign = align || 'left'; ctx.fillText(text, x, y);
    }
    function mono(text, x, y, size, fill, align, weight) {
      ctx.font = (weight || 600) + ' ' + size + 'px ' + MONO; ctx.fillStyle = fill; ctx.textAlign = align || 'left'; ctx.fillText(text, x, y);
    }
    function fitLabel(text, x, y, maxW, start, min, fill, weight, align) {
      var size = start, t = String(text);
      while (size > min) {
        ctx.font = weight + ' ' + size + 'px ' + SANS;
        if (ctx.measureText(t).width <= maxW) break;
        size -= 1;
      }
      ctx.font = weight + ' ' + size + 'px ' + SANS;
      if (ctx.measureText(t).width > maxW) {
        while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
        t = t.replace(/\s+$/, '') + '…';
      }
      ctx.fillStyle = fill; ctx.textAlign = align || 'left'; ctx.fillText(t, x, y);
    }
    function hair(y) { ctx.strokeStyle = LINE; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(right, y); ctx.stroke(); }
    function box(x, y, w, h, r, fill, stroke) {
      ctx.fillStyle = fill; roundRect(ctx, x, y, w, h, r); ctx.fill();
      if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 2; roundRect(ctx, x, y, w, h, r); ctx.stroke(); }
    }

    // header
    ctx.fillStyle = INK; roundRect(ctx, pad, 78, 14, 14, 5); ctx.fill();
    bold('면접 패스', pad + 26, 94, 30, INK, 'left', 0.5);
    mono('1-MIN VOICE', pad + 196, 92, 14, MUTED, 'left', 700);
    mono(serialNo(), right, 92, 15, MUTED, 'right', 600);
    hair(122);
    reg('1분 음성 압박 면접 · 즉시 채점', pad, 168, 17, INK2, 'left', 800);
    var nameSize = fitFont(ctx, brand.name, cw - 260, 50, 28, '800');
    bold(brand.name, pad, 228, nameSize, INK, 'left', 0.8);
    reg(cat.name + ' · 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start, pad, 258, 17, MUTED, 'left', 500);
    // score box
    box(right - 210, 154, 210, 104, 20, TILE, null);
    bold(String(rep.score), right - 135, 228, 64, INK, 'center', 0.8);
    reg('/ 100', right - 22, 228, 18, INK2, 'right', 700);
    reg(rep.verdict, right - 105, 176, 16, INK2, 'center', 700);
    hair(290);

    // keyword hits
    var y = 326;
    reg('GenRank 실측 키워드 적중표', pad, y, 20, INK, 'left', 800);
    reg('말함 ✓ / 빠짐 ✗', right, y, 15, MUTED, 'right', 600);
    y += 18;
    rep.kws.forEach(function (k) {
      box(pad, y, cw, 62, 14, k.hit ? TILE : BG, LINE);
      bold(k.hit ? '말함 ✓' : '빠짐 ✗', pad + 18, y + 38, 17, k.hit ? INK : MUTED, 'left', 0.3);
      fitLabel(k.label + ' · ' + k.shown, pad + 110, y + 28, cw - 128, 19, 12, INK, 800, 'left');
      fitLabel(k.evidence, pad + 110, y + 50, cw - 128, 14, 10, INK2, 500, 'left');
      y += 70;
    });
    y += 4; hair(y); y += 32;

    // habits
    reg('말하기 습관 분석', pad, y, 20, INK, 'left', 800); y += 18;
    var cells = [
      ['말 빠르기', rep.spm + '자/분', rep.spmLabel],
      ['시간 활용', rep.sec + '초 / 60초', rep.timePts + '/10점'],
      ['군더더기', rep.fillerCount + '회', rep.fillerCount ? rep.fillers.map(function (f) { return f.word; }).join(' ') : '없음'],
      ['추상 빈말', rep.clicheCount + '개', rep.clicheCount ? rep.cliches[0] : '없음']
    ];
    var cw4 = (cw - 3 * 10) / 4;
    cells.forEach(function (c, i) {
      var x = pad + i * (cw4 + 10);
      box(x, y, cw4, 96, 14, SOFT2, LINE);
      reg(c[0], x + 12, y + 26, 13, MUTED, 'left', 600);
      fitLabel(c[1], x + 12, y + 56, cw4 - 24, 21, 12, INK, 800, 'left');
      fitLabel(c[2], x + 12, y + 80, cw4 - 24, 14, 10, INK2, 600, 'left');
    });
    y += 128; hair(y); y += 34;

    // follow-up question
    reg('맞춤 압박 꼬리질문 1개', pad, y, 20, INK, 'left', 800); y += 26;
    var fq = rep.followup || buildFollowupQuestion(cat, brand, rep.profile, rep);
    var fqLines = wrapClamp(ctx, fq.question, cw - 32, 3);
    fqLines.forEach(function (ln, i) { reg(ln, pad, y + i * 27, 18, INK2, 'left', 500); });
    y += fqLines.length * 27 + 18; hair(y); y += 34;

    // 3-sentence draft
    reg('3문장 개선 답변 초안', pad, y, 20, INK, 'left', 800); y += 26;
    var draft = rep.draft || buildImprovedDraft(cat, brand, rep.profile);
    for (var di = 0; di < draft.length && y < 1230; di++) {
      var ls = wrapClamp(ctx, (di + 1) + '. ' + draft[di], cw, 2);
      ls.forEach(function (ln) { reg(ln, pad, y, 16, INK2, 'left', 500); y += 24; });
      y += 6;
    }
    hair(1262);
    mono('GENRANK.COM · SOURCE', pad, 1294, 13, MUTED, 'left', 700);
    mono('NO. 0249', right, 1294, 13, MUTED, 'right', 700);
    fitLabel('출처: GenRank.com · 측정 주 ' + cat.week_start + ' · 방법론 v' + (SNAP.methodologyVersion || '7.2') + ' · 원본 링크는 홈과 리포트에서 확인', pad, 1318, cw, 12, 10, MUTED, 400, 'left');
  }
  function saveVoiceCardPng(rep) {
    try {
      var canvas = document.createElement('canvas');
      drawVoiceCard(canvas, rep);
      var filename = 'interview-voice_' + (rep.profile ? rep.profile.id : (rep.cat.key + '-' + rep.brand.rank)) + '.png';
      function download(url, revoke) {
        var a = document.createElement('a'); a.href = url; a.download = filename;
        document.body.appendChild(a); a.click(); document.body.removeChild(a);
        if (revoke) setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
        voiceSetActMsg('결과 카드 PNG를 저장했어요 (1080×1350 · E-ink 모노크롬).', false);
        toast('결과 카드 PNG 저장됨');
      }
      if (canvas.toBlob) {
        canvas.toBlob(function (blob) {
          if (!blob) { voiceSetActMsg('이미지를 만들지 못했어요. 다시 시도해 주세요.', true); return; }
          download(URL.createObjectURL(blob), true);
        }, 'image/png');
      } else download(canvas.toDataURL('image/png'), false);
    } catch (e) {
      voiceSetActMsg('결과 카드를 그리지 못했어요. (' + (e && e.message ? e.message : 'canvas 오류') + ')', true);
    }
  }

  function initVoiceSession() {
    if (!voiceEl || !vreportEl) return;
    var bBack = $('#voice-back'); if (bBack) bBack.addEventListener('click', voiceBackHome);
    var bStop = $('#voice-stop'); if (bStop) bStop.addEventListener('click', function () { finishVoiceSession('manual'); });
    var bSample = $('#voice-sample');
    if (bSample) bSample.addEventListener('click', function () {
      if (!voiceState.active || voiceState.finished) return;
      var sample = voiceState.rival ? buildRivalSampleAnswer(voiceState.cat, voiceState.brand, voiceState.profile) : buildSampleAnswer(voiceState.cat, voiceState.brand, voiceState.profile);
      voiceState.finalText = sample; voiceState.interimText = '';
      var ta = $('#voice-textarea'); if (ta) ta.value = sample;
      voiceRenderTranscript(); voiceUpdateStats();
      finishVoiceSession('sample');
    });
    var ta = $('#voice-textarea'); if (ta) ta.addEventListener('input', voiceUpdateStats);
    var bRetry = $('#vf-btn-retry');
    if (bRetry) bRetry.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      startVoiceSession(r.cat, r.brand, { mode: 'voice', followup: r.followupLevel || 0, report: r });
    });
    var bFollow = $('#vf-btn-followup');
    if (bFollow) bFollow.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      startVoiceSession(r.cat, r.brand, { mode: 'voice', followup: (r.followupLevel || 0) + 1, report: r });
    });
    var bIcs = $('#vf-btn-ics');
    if (bIcs) bIcs.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      try {
        var exam = STORE_OK ? (globalExamDate() || defaultExamDate()) : defaultExamDate();
        var built = buildMilestonesIcs(r.cat, r.brand, exam);
        downloadTextFile(built.filename, built.text, 'text/calendar;charset=utf-8');
        voiceSetActMsg('복습 4단계 .ics를 저장했어요 (' + built.exam + ' 기준 · D-7 · D-3 · D-1 · 당일 · 4개 일정).', false);
        toast('복습 4단계 .ics 저장됨');
      } catch (e) { voiceSetActMsg('캘린더 파일을 만들지 못했어요.', true); }
    });
    var bPng = $('#vf-btn-png');
    if (bPng) bPng.addEventListener('click', function () { if (lastVoiceReport) saveVoiceCardPng(lastVoiceReport); });
    var bCopy = $('#vf-btn-copy');
    if (bCopy) bCopy.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      var txt = (r.draft || buildImprovedDraft(r.cat, r.brand, r.profile)).join(' ');
      copyText(txt, function () { voiceSetActMsg('개선 답변 3문장을 복사했어요.', false); toast('개선 답변 복사됨'); },
        function () { voiceSetActMsg('복사하지 못했어요. 초안을 길게 눌러 직접 복사해 주세요.', true); });
    });
    var bDrill = $('#vf-btn-drill');
    if (bDrill) bDrill.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      startDrill(r.cat, r.brand, { returnTo: 'home' });
    });
    var bTurns = $('#vf-btn-turns');
    if (bTurns) bTurns.addEventListener('click', function () {
      var r = lastVoiceReport; if (!r) return;
      startInterview(r.cat, r.brand);
    });
    var bHome = $('#vf-btn-home');
    if (bHome) bHome.addEventListener('click', function () {
      showOnly('home'); showTabview('home');
    });
  }

  // ==========================================================================
  // v15: 「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 1-minute pressure mode
  //   auto-match the most co-mentioned rival (co_top, else nearest mention-rate
  //   profile) → side-by-side real metrics table → 60s voice/typing answer →
  //   own-company keyword hits vs generic-answer penalty → follow-up +
  //   3-sentence differentiation draft + localStorage rival log & weak list.
  //   Zero API calls: every number comes from the snapshot.json in the page.
  // ==========================================================================
  var RIVAL_GENERIC = [
    { label: '업계 1위', re: /업계\s*(?:1위|최고|탑)/ },
    { label: '세계·국내 1위', re: /(?:세계|글로벌|국내)\s*(?:1위|최고|탑)/ },
    { label: '시장 1위', re: /시장\s*(?:1위|점유율\s*1위)/ },
    { label: '압도적·독보적', re: /압도적|독보적/ },
    { label: '대기업', re: /대기업/ },
    { label: '좋은 회사', re: /(?:좋은|유명한|최고의)\s*회사/ },
    { label: '복지가 좋다', re: /복지(?:가|도)?\s*(?:좋|최고)/ },
    { label: '안정적인 회사', re: /안정적인?\s*(?:회사|기업|직장)/ },
    { label: '성장하는 회사', re: /성장하는\s*(?:회사|기업)/ }
  ];
  var RIVAL_CONTRAST_RE = /말고|달리|반면|차이|차별|비해|대비|비교/;

  function surfaceRateMap(brand) {
    var m = {};
    (brand && brand.surfaces ? brand.surfaces : []).forEach(function (s) {
      if (s && s.model_id) m[s.model_id] = (s.trials ? s.mentions / s.trials : 0);
    });
    return m;
  }
  function rivalFor(cat, brand) {
    var ct = (brand && brand.co_top) ? brand.co_top : null;
    var pool = (cat && cat.pool) ? cat.pool : [];
    var rb = null;
    if (ct && ct.name) {
      for (var i = 0; i < pool.length; i++) { if (pool[i].name === ct.name) { rb = pool[i]; break; } }
    }
    var lock = (ct && ct.lock && typeof ct.lock.pct === 'number') ? ct.lock : null;
    if (rb) {
      return { name: ct.name || rb.name, brand: rb, hasLock: !!lock, lock: lock, fallback: false, grUrl: ct.gr_url || rb.gr_url || '' };
    }
    var mine = surfaceRateMap(brand);
    var best = null, bd = null;
    for (var j = 0; j < pool.length; j++) {
      var x = pool[j];
      if (!x || x.id === brand.id) continue;
      var r = surfaceRateMap(x);
      var keys = Object.keys(mine).filter(function (k) { return Object.prototype.hasOwnProperty.call(r, k); });
      if (!keys.length) continue;
      var d = 0;
      keys.forEach(function (k) { var df = mine[k] - r[k]; d += df * df; });
      if (bd === null || d < bd - 1e-12 || (Math.abs(d - bd) < 1e-12 && best && x.name < best.name)) { bd = d; best = x; }
    }
    return {
      name: best ? best.name : ((ct && ct.name) || '같은 주제 경쟁사'), brand: best, hasLock: false, lock: null, fallback: true,
      grUrl: best ? best.gr_url : ((ct && ct.gr_url) || (cat ? cat.gr_url : ''))
    };
  }
  function signedPct(v) { return (v >= 0 ? '+' : '') + fmt1(v) + '%'; }
  function topSurfaceOf(b) {
    var ts = (b && b.top_surface) ? b.top_surface : {};
    var t = ts.trials || 0;
    var rate = t ? (ts.mentions || 0) / t * 100 : 0;
    return { label: ts.label || '—', mentions: ts.mentions || 0, trials: t, rate: rate,
      text: (ts.label || '—') + ' ' + (ts.mentions || 0) + '/' + t + ' (' + rate.toFixed(1) + '%)' };
  }
  function rivalCompareRows(cat, brand) {
    var rv = rivalFor(cat, brand);
    var rb = rv.brand;
    var rows = [];
    var w = 'tie';
    if (rb) {
      if (brand.rank < rb.rank || (brand.rank === rb.rank && brand.score > rb.score)) w = 'mine';
      else if (brand.rank > rb.rank || (brand.rank === rb.rank && brand.score < rb.score)) w = 'rival';
    }
    rows.push({ key: 'index', label: '이번 주 순위·점수', mine: brand.rank + '위 · ' + fmt1(brand.score) + '점',
      theirs: rb ? (rb.rank + '위 · ' + fmt1(rb.score) + '점') : '—', winner: w, link: brand.gr_url });
    var m1 = brand.momentum || {};
    var m2 = (rb && rb.momentum) ? rb.momentum : {};
    var c1 = (m1.change_pct === null || m1.change_pct === undefined) ? null : m1.change_pct;
    var c2 = (m2.change_pct === null || m2.change_pct === undefined) ? null : m2.change_pct;
    w = 'tie';
    if (rb && c1 !== null && c2 !== null) w = c1 > c2 ? 'mine' : (c1 < c2 ? 'rival' : 'tie');
    rows.push({ key: 'momentum', label: '최근 4주 점수 흐름',
      mine: c1 !== null ? ((m1.label || '—') + ' ' + signedPct(c1)) : '기록 없음',
      theirs: (rb && c2 !== null) ? ((m2.label || '—') + ' ' + signedPct(c2)) : '—', winner: w, link: brand.gr_url });
    var t1 = topSurfaceOf(brand);
    var t2 = rb ? topSurfaceOf(rb) : { rate: -1, text: '—' };
    w = 'tie';
    if (rb) w = t1.rate > t2.rate ? 'mine' : (t1.rate < t2.rate ? 'rival' : 'tie');
    rows.push({ key: 'top_model', label: '강세 AI 모델 (최다 언급률)', mine: t1.text, theirs: t2.text, winner: w, link: brand.gr_url });
    var lk = rv.lock;
    if (lk && rb) {
      var solo1 = lk.self - lk.shared, solo2 = lk.rival - lk.shared;
      w = solo1 > solo2 ? 'mine' : (solo1 < solo2 ? 'rival' : 'tie');
      rows.push({ key: 'solo', label: '단독 언급 답변 (4주)', mine: solo1 + '답변 단독', theirs: solo2 + '답변 단독', winner: w, link: brand.gr_url });
      rows.push({ key: 'shared', label: '함께 언급 · 묶임 지수 (4주)',
        mine: lk.shared + '/' + lk.union + '답변 · ' + Number(lk.pct).toFixed(1) + '%',
        theirs: lk.shared + '/' + lk.union + '답변 · ' + Number(lk.pct).toFixed(1) + '%', winner: 'shared',
        link: (brand.co_top && brand.co_top.gr_url) || cat.gr_url });
    }
    var tr1 = brand.trials_total ? brand.mentions_total / brand.trials_total * 100 : 0;
    var tr2 = (rb && rb.trials_total) ? rb.mentions_total / rb.trials_total * 100 : -1;
    w = 'tie';
    if (rb) w = tr1 > tr2 ? 'mine' : (tr1 < tr2 ? 'rival' : 'tie');
    rows.push({ key: 'total', label: '6개 AI 전체 언급률',
      mine: brand.mentions_total + '/' + brand.trials_total + ' (' + tr1.toFixed(1) + '%)',
      theirs: rb ? (rb.mentions_total + '/' + rb.trials_total + ' (' + tr2.toFixed(1) + '%)') : '—', winner: w, link: brand.gr_url });
    return rows;
  }
  function rivalLinkNode(url, aria) {
    var a = ce('a', 'rcmp__link', 'GenRank 원본 ↗');
    a.href = url || ''; a.target = '_blank'; a.rel = 'noopener';
    a.setAttribute('aria-label', aria || 'GenRank 원본 보기 (새 탭)');
    return a;
  }
  function rivalTableDom(cat, brand) {
    var rv = rivalFor(cat, brand);
    var rb = rv.brand;
    var table = ce('table', 'rcmp');
    table.id = 'rival-table';
    table.setAttribute('aria-label', '경쟁사 실측 비교표');
    table.appendChild(ce('caption', 'rcmp__cap', '두 회사의 실측 차이 — 각 항목 오른쪽 GenRank 원본에서 바로 확인'));
    var thead = ce('thead');
    var hr = ce('tr');
    var th0 = ce('th', null, '항목'); th0.setAttribute('scope', 'col'); hr.appendChild(th0);
    var thM = ce('th', 'rcmp__mine', brand.name + ' '); thM.setAttribute('scope', 'col');
    thM.appendChild(rivalLinkNode(brand.gr_url, brand.name + ' GenRank 원본 보기 (새 탭)')); hr.appendChild(thM);
    var thR = ce('th', 'rcmp__rival', rv.name + ' '); thR.setAttribute('scope', 'col');
    thR.appendChild(rivalLinkNode(rb ? rb.gr_url : rv.grUrl, rv.name + ' GenRank 원본 보기 (새 탭)')); hr.appendChild(thR);
    var thS = ce('th', 'rcmp__src', '원본'); thS.setAttribute('scope', 'col'); hr.appendChild(thS);
    thead.appendChild(hr); table.appendChild(thead);
    var tbody = ce('tbody');
    rivalCompareRows(cat, brand).forEach(function (r) {
      var tr = ce('tr'); tr.setAttribute('data-row', r.key);
      var th = ce('th', null, r.label); th.setAttribute('scope', 'row');
      if (r.winner === 'tie') th.appendChild(ce('span', 'rcmp__tie', '동일'));
      if (r.winner === 'shared') th.appendChild(ce('span', 'rcmp__tie', '공통'));
      tr.appendChild(th);
      var tdM = ce('td', 'rcmp__mine', r.mine);
      if (r.winner === 'mine') tdM.appendChild(ce('span', 'rcmp__win', '우리 우위'));
      tr.appendChild(tdM);
      var tdR = ce('td', 'rcmp__rival', r.theirs);
      if (r.winner === 'rival') tdR.appendChild(ce('span', 'rcmp__win rcmp__win--rival', '경쟁사 우위'));
      tr.appendChild(tdR);
      var tdS = ce('td', 'rcmp__src'); tdS.appendChild(rivalLinkNode(r.link, r.label + ' GenRank 원본 보기 (새 탭)')); tr.appendChild(tdS);
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    var frag = ce('div', 'rcmp-wrap'); frag.appendChild(table);
    var lk = rv.lock;
    if (lk && rb) {
      frag.appendChild(ce('p', 'rcmp__formula', '묶임 지수 ' + Number(lk.pct).toFixed(1) + '% = 함께 언급 ' + lk.shared + ' ÷ 합집합 ' + lk.union +
        ' (' + lk.self + ' + ' + lk.rival + ' − ' + lk.shared + ') · 같은 주제 ' + lk.n + '곳 중앙값 ' + Number(lk.median).toFixed(1) + '% · 4주 창 ' +
        lk.window_from + '~' + lk.window_to + ' · ' + cat.name));
    } else if (rb) {
      frag.appendChild(ce('p', 'rcmp__formula', '동반 언급 1위 기록이 없어 같은 주제 8곳 중 6개 모델 언급률이 가장 비슷한 회사를 자동 매칭했습니다 · 출처: GenRank.com'));
    }
    return frag;
  }
  function rivalDataLine(cat, brand) {
    var rv = rivalFor(cat, brand);
    var mom = brand.momentum || {};
    var chg = (mom.change_pct === null || mom.change_pct === undefined) ? '—' : signedPct(mom.change_pct);
    if (rv.lock) {
      return '이번 주 ' + dirShortOf(cat) + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ‘' + rv.name + '’와 함께 언급 ' +
        rv.lock.shared + '답변(묶임 ' + Number(rv.lock.pct).toFixed(1) + '%) · 최근 4주 ' + chg + ' ' + (mom.label || '');
    }
    return '이번 주 ' + dirShortOf(cat) + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · 같은 주제 8곳 중 모델별 언급률이 가장 비슷한 ‘' + rv.name +
      '’를 자동 매칭 · 최근 4주 ' + chg + ' ' + (mom.label || '');
  }
  function buildRivalQuestion(cat, brand) {
    var rv = rivalFor(cat, brand);
    return {
      question: brand.name + ' 지원자님, ' + rv.name + ' 말고 꼭 ' + brand.name + '여야 하는 이유를 60초 안에 말씀해 보세요.',
      evidence: rivalDataLine(cat, brand), grUrl: brand.gr_url
    };
  }
  function buildRivalFactsLine(cat, brand) {
    var rv = rivalFor(cat, brand);
    var mom = brand.momentum || {};
    var ts = topSurfaceOf(brand);
    var chg = (mom.change_pct === null || mom.change_pct === undefined) ? '—' : signedPct(mom.change_pct);
    var bits = [brand.rank + '위 · ' + fmt1(brand.score) + '점', '최근 4주 ' + chg + ' ' + (mom.label || ''), ts.label + ' ' + ts.mentions + '/' + ts.trials + ' (' + ts.rate.toFixed(1) + '%)'];
    if (rv.lock) bits.push('단독 ' + (rv.lock.self - rv.lock.shared) + '답변 (묶임 ' + rv.lock.shared + '/' + rv.lock.union + '답변 · ' + Number(rv.lock.pct).toFixed(1) + '%)');
    return '기억할 내 회사 수치 — ' + bits.join(' · ');
  }

  function rivalKeywordModel(cat, brand) {
    var rv = rivalFor(cat, brand);
    var rb = rv.brand;
    var mom = brand.momentum || {};
    var ts = topSurfaceOf(brand);
    function toks(arr) {
      var out = [];
      function add(s) {
        if (s === null || s === undefined) return;
        var c = voiceCompact(s);
        if (c && out.indexOf(c) === -1) out.push(c);
      }
      arr.forEach(add);
      return out;
    }
    var scoreTxt = fmt1(brand.score);
    var indexToks = [brand.rank + '위', scoreTxt + '점', scoreTxt, String(Math.floor(brand.score)) + '점'];
    var momToks = [];
    if (mom.label) momToks.push(mom.label);
    if (mom.change_pct !== null && mom.change_pct !== undefined) {
      momToks.push(signedPct(mom.change_pct));
      momToks.push(fmt1(Math.abs(mom.change_pct)) + '%');
      momToks.push(fmt1(Math.abs(mom.change_pct)));
      momToks.push(String(mom.change_pct));
    }
    if (!momToks.length) momToks.push(dirShortOf(cat));
    var topToks = [ts.label, ts.mentions + '/' + ts.trials, ts.mentions + '번'];
    if (ts.trials) { topToks.push(ts.rate.toFixed(1) + '%'); topToks.push(ts.rate.toFixed(1)); }
    var soloToks;
    var soloShown, soloEv, soloLink;
    if (rv.lock) {
      var lk = rv.lock;
      var solo = lk.self - lk.shared;
      var soloR = lk.rival - lk.shared;
      soloToks = ['단독', solo + '답변', solo + '번', lk.shared + '답변', Number(lk.pct).toFixed(1) + '%', Number(lk.pct).toFixed(1), '묶임'];
      soloShown = '단독 ' + solo + '답변 · 묶임 ' + Number(lk.pct).toFixed(1) + '%';
      soloEv = '4주 ' + lk.union + '답변 중 함께 ' + lk.shared + ' · 단독 ' + solo + '답변 (‘' + rv.name + '’ 단독 ' + soloR + '답변)';
      soloLink = (brand.co_top && brand.co_top.gr_url) || brand.gr_url;
    } else {
      soloToks = ['차이', '차별', '비교', '경쟁', '강점'];
      soloShown = '동반 언급 기록 없음 · 같은 주제 비교';
      soloEv = '이번 주 같은 주제 8곳 중 모델별 언급률이 가장 비슷한 ‘' + rv.name + '’와 비교 · 동반 언급 1위 기록 없음';
      soloLink = brand.gr_url;
    }
    var theirMom = (rb && rb.momentum) ? ((rb.momentum.label || '') + ' ' + (rb.momentum.change_pct !== null && rb.momentum.change_pct !== undefined ? signedPct(rb.momentum.change_pct) : '')) : '';
    var theirTop = rb ? topSurfaceOf(rb) : null;
    return [
      { key: 'company', label: '회사명', weight: 8, tokens: voiceNameTokens(brand.name), shown: brand.name,
        evidence: '이번 주 ' + brand.rank + '위 · ' + scoreTxt + '점 · AI ' + (brand.ai_surfaces || 0) + '/' + (brand.ai_surfaces_total || 6) + '곳 언급', link: brand.gr_url },
      { key: 'index', label: '순위·점수', weight: 12, tokens: toks(indexToks), shown: brand.rank + '위 · ' + scoreTxt + '점',
        evidence: '이번 주 ' + brand.rank + '위 · ' + scoreTxt + '점' + (rb ? ' vs ‘' + rv.name + '’ ' + rb.rank + '위 · ' + fmt1(rb.score) + '점' : ''), link: brand.gr_url },
      { key: 'momentum', label: '4주 흐름', weight: 10, tokens: toks(momToks),
        shown: (mom.label || '—') + (mom.change_pct !== null && mom.change_pct !== undefined ? ' ' + signedPct(mom.change_pct) : ''),
        evidence: '최근 4주 ' + (mom.change_pct !== null && mom.change_pct !== undefined ? signedPct(mom.change_pct) : '—') + ' ' + (mom.label || '') + (rb ? ' vs ‘' + rv.name + '’ ' + theirMom : ''), link: brand.gr_url },
      { key: 'top_model', label: '강세 모델', weight: 10, tokens: toks(topToks), shown: ts.text,
        evidence: ts.text + (theirTop ? ' vs ‘' + rv.name + '’ ' + theirTop.text : ''), link: brand.gr_url },
      { key: 'solo', label: '단독 언급·묶임', weight: 15, tokens: toks(soloToks), shown: soloShown, evidence: soloEv, link: soloLink }
    ];
  }
  function detectRivalGeneric(text) {
    var t = String(text || '');
    var out = [];
    RIVAL_GENERIC.forEach(function (g) { if (g.re.test(t) && out.indexOf(g.label) === -1) out.push(g.label); });
    VOICE_CLICHES.forEach(function (c) { if (c.re.test(t) && out.indexOf(c.label) === -1) out.push(c.label); });
    return out;
  }
  // 맞대결 준비도 = clamp(0, 100,
  //   내 회사 고유 키워드 (최대 55 = 회사명 8 + 순위·점수 12 + 4주 흐름 10 + 강세 모델 10 + 단독 언급·묶임 15)
  // + 차별화 화법 (최대 20 = 비교 표현 10 + 근거 2종 이상 & 120자 10)
  // + 말하기 습관 (최대 25 = 말 빠르기 15 + 시간 활용 10)
  // − 뻔한 답변 감점 (최대 −20 = 상투 표현·추상 빈말 1개당 −5 최대 −15 + 경쟁사 실측만 인용 −5)
  // − 군더더기 (최대 −10 = min(10, 개수))
  // )
  function analyzeRivalSpeech(cat, brand, profile, text, spokenSec) {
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
    var kws = rivalKeywordModel(cat, brand).map(function (k) {
      var hit = false;
      for (var i = 0; i < k.tokens.length; i++) {
        if (k.tokens[i] && compact.indexOf(k.tokens[i]) !== -1) { hit = true; break; }
      }
      return { key: k.key, label: k.label, weight: k.weight, shown: k.shown, evidence: k.evidence, link: k.link, hit: hit };
    });
    var kwPts = 0, hitCount = 0, ownEvidenceHits = 0, missing = [];
    kws.forEach(function (k) {
      if (k.hit) { kwPts += k.weight; hitCount += 1; if (k.key !== 'company') ownEvidenceHits += 1; } else missing.push(k.key);
    });
    var contrast = RIVAL_CONTRAST_RE.test(raw);
    var contrastPts = contrast ? 10 : 0;
    var evidencePts = (ownEvidenceHits >= 2 && chars >= 120) ? 10 : 0;
    var timePts = Math.round(Math.min(1, sec / 25) * 10);
    var generic = detectRivalGeneric(raw);
    var genericPenalty = Math.min(15, generic.length * 5);
    var rv = rivalFor(cat, brand);
    var rivalToks = voiceNameTokens(rv.name);
    var rivalMentioned = false;
    for (var ri = 0; ri < rivalToks.length; ri++) { if (rivalToks[ri] && compact.indexOf(rivalToks[ri]) !== -1) { rivalMentioned = true; break; } }
    var rivalOnly = rivalMentioned && ownEvidenceHits === 0;
    var rivalOnlyPenalty = rivalOnly ? 5 : 0;
    var fillers = countFillers(raw);
    var fillerCount = fillers.reduce(function (s, f) { return s + f.count; }, 0);
    var fillerPenalty = Math.min(10, fillerCount);
    var score = Math.max(0, Math.min(100, kwPts + contrastPts + evidencePts + spmPts + timePts - genericPenalty - rivalOnlyPenalty - fillerPenalty));
    var verdict = score >= 85 ? '맞대결 압승' : score >= 70 ? '차별화 통함' : score >= 55 ? '한 가지 더 말하면 통함' : score >= 40 ? '근거 보강 필요' : '처음부터 다시';
    var wc = raw ? raw.split(/\s+/).filter(Boolean).length : 0;
    return {
      cat: cat, brand: brand, profile: profile, rival: rv, rivalName: rv.name, rivalBrand: rv.brand,
      rivalLock: rv.lock, text: raw, chars: chars, words: wc, sec: Math.round(sec),
      spm: spm, spmLabel: spmLabel, spmPts: spmPts, timePts: timePts, contrast: contrast, contrastPts: contrastPts,
      evidencePts: evidencePts, ownEvidenceHits: ownEvidenceHits, rivalMentioned: rivalMentioned, rivalOnly: rivalOnly,
      kws: kws, hitCount: hitCount, kwPts: kwPts, missing: missing,
      generic: generic, genericPenalty: genericPenalty, rivalOnlyPenalty: rivalOnlyPenalty,
      fillers: fillers, fillerCount: fillerCount, fillerPenalty: fillerPenalty,
      score: score, verdict: verdict, followupLevel: 0, prevScore: null, delta: null, at: new Date().toISOString()
    };
  }

  function buildRivalFollowup(cat, brand, profile, rep) {
    var r = rep || lastRivalReport || { missing: [], generic: [], fillerCount: 0 };
    var rv = rivalFor(cat, brand);
    var rb = rv.brand;
    var miss = r.missing || [];
    var mom = brand.momentum || {};
    var ts = topSurfaceOf(brand);
    if (miss.indexOf('solo') !== -1) {
      if (rv.lock) {
        var solo = rv.lock.self - rv.lock.shared;
        return { question: '방금 답변에 ‘' + rv.name + '’와의 차이를 보여 줄 실측이 없었어요. 단독 언급 ' + solo + '답변 · 묶임 ' + Number(rv.lock.pct).toFixed(1) + '%(함께 ' + rv.lock.shared + '/' + rv.lock.union + '답변)을 넣어 15초 안에 다시 말해 보세요.',
          evidence: '4주 ' + rv.lock.union + '답변 중 함께 ' + rv.lock.shared + '답변 · 단독 ' + solo + '답변 (‘' + rv.name + '’ 단독 ' + (rv.lock.rival - rv.lock.shared) + '답변)',
          grUrl: (brand.co_top && brand.co_top.gr_url) || brand.gr_url };
      }
      return { question: '이번 주 같은 주제 8곳 중 ‘' + rv.name + '’와 무엇이 다른지 한 문장으로, 15초 안에 말해 보세요.',
        evidence: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 vs ‘' + rv.name + '’ ' + (rb ? rb.rank + '위 · ' + fmt1(rb.score) + '점' : '—'), grUrl: brand.gr_url };
    }
    if (miss.indexOf('top_model') !== -1) {
      return { question: '이 회사가 가장 강한 AI 모델은 ‘' + ts.label + '’(' + ts.mentions + '/' + ts.trials + ' · ' + ts.rate.toFixed(1) + '%)입니다. 이 수치를 근거로 왜 여기가 원하는 지원자인지 15초 안에 말해 보세요.',
        evidence: '강세 모델 ' + ts.text, grUrl: brand.gr_url };
    }
    if (miss.indexOf('momentum') !== -1) {
      var chg = (mom.change_pct === null || mom.change_pct === undefined) ? '—' : signedPct(mom.change_pct);
      return { question: '최근 4주 ' + chg + ' ' + (mom.label || '') + ' 흐름을 빼고 말했어요. 이 흐름이 ‘' + rv.name + '’와 어떻게 다른지 15초로 말해 보세요.',
        evidence: '최근 4주 ' + chg + ' ' + (mom.label || '') + (rb && rb.momentum ? ' vs ‘' + rv.name + '’ ' + (rb.momentum.label || '') + ' ' + (rb.momentum.change_pct !== null && rb.momentum.change_pct !== undefined ? signedPct(rb.momentum.change_pct) : '') : ''), grUrl: brand.gr_url };
    }
    if (miss.indexOf('index') !== -1) {
      return { question: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이라는 수치를 빼고 말했어요. 이 숫자를 근거로 “왜 ‘' + rv.name + '’가 아니라 ‘' + brand.name + '’인지” 15초로 설명해 보세요.',
        evidence: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점' + (rb ? ' vs ‘' + rv.name + '’ ' + rb.rank + '위 · ' + fmt1(rb.score) + '점' : ''), grUrl: brand.gr_url };
    }
    if (miss.indexOf('company') !== -1) {
      return { question: '방금 답변에 회사 이름이 없었어요. “저는 ‘' + rv.name + '’ 말고 ‘' + brand.name + '’을 선택한 이유가 ___입니다”로 시작해 15초 안에 말해 보세요.',
        evidence: '이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점', grUrl: brand.gr_url };
    }
    if (!r.contrast) {
      return { question: '경쟁사와의 차이를 보여 주는 비교 표현(‘말고·달리·반면’)이 없었어요. ‘' + rv.name + '’와 달리 ‘' + brand.name + '’는 ___이다’ 한 문장을 15초 안에 말해 보세요.',
        evidence: rivalDataLine(cat, brand), grUrl: brand.gr_url };
    }
    if (r.generic && r.generic.length) {
      return { question: '‘' + r.generic[0] + '’는 경쟁사에도 그대로 통하는 표현이에요. 대신 ‘' + brand.name + '’의 ' + (rv.lock ? ('단독 ' + (rv.lock.self - rv.lock.shared) + '답변 · 묶임 ' + Number(rv.lock.pct).toFixed(1) + '%') : ts.text) + ' 수치로 15초 안에 바꿔 말해 보세요.',
        evidence: rivalDataLine(cat, brand), grUrl: brand.gr_url };
    }
    if ((r.fillerCount || 0) >= 3) {
      return { question: '군더더기 ‘' + (r.fillers && r.fillers[0] ? r.fillers[0].word : '음') + '’ 없이, 같은 차별화 답변을 15초 안에 한 번 더 또렷하게 말해 보세요.',
        evidence: rivalDataLine(cat, brand), grUrl: brand.gr_url };
    }
    return { question: '면접관: “‘' + brand.name + '’ ' + brand.rank + '위 · ' + fmt1(brand.score) + '점, ‘' + rv.name + '’와 달리 한 가지만 더 말해 보세요.”',
      evidence: rivalDataLine(cat, brand), grUrl: brand.gr_url };
  }
  function buildRivalDraft(cat, brand, profile) {
    var rv = rivalFor(cat, brand);
    var rb = rv.brand;
    var mom = brand.momentum || {};
    var ts = topSurfaceOf(brand);
    var chg = (mom.change_pct === null || mom.change_pct === undefined) ? '기록 없음' : signedPct(mom.change_pct);
    var s1 = brand.name + '는 ' + dirShortOf(cat) + ' 주제 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이고, 최근 4주 ' + chg + ' ' + (mom.label || '') + ' 흐름입니다.';
    var s2;
    if (rv.lock) {
      var solo = rv.lock.self - rv.lock.shared;
      var theirMom = rb && rb.momentum && rb.momentum.change_pct !== null && rb.momentum.change_pct !== undefined ? (rb.momentum.label || '') + ' ' + signedPct(rb.momentum.change_pct) : '';
      s2 = '‘' + rv.name + '’와 함께 언급된 답변이 ' + rv.lock.shared + '건(묶임 ' + Number(rv.lock.pct).toFixed(1) + '%)으로 가장 많지만, ‘' + rv.name + '’와 달리 ' + brand.name + '는 ' + ts.label + ' ' + ts.mentions + '/' + ts.trials + '(' + ts.rate.toFixed(1) + '%)에서 언급되고 단독 언급도 ' + solo + '답변' + (theirMom ? '입니다(' + rv.name + ' 흐름 ' + theirMom + ')' : '입니다') + '.';
    } else {
      s2 = '이번 주에는 특정 경쟁사와의 동반 언급 1위가 없지만, ‘' + rv.name + '’와 비슷한 언급률 중 ' + brand.name + '는 ' + ts.label + ' ' + ts.mentions + '/' + ts.trials + '(' + ts.rate.toFixed(1) + '%)에서 강하며 ' + dirShortOf(cat) + ' 주제 ' + brand.rank + '위입니다.';
    }
    var kw = (profile && profile.keywords && profile.keywords.length) ? profile.keywords.slice(0, 2).join('·') : ts.label;
    var s3 = '그래서 저는 ‘' + rv.name + '’가 아니라 ‘' + brand.name + '’의 ' + kw + ' 강점을 이번 주 실측 수치와 함께 업무에 바로 연결하겠습니다.';
    return [s1, s2, s3];
  }
  function buildRivalSampleAnswer(cat, brand, profile) {
    var rv = rivalFor(cat, brand);
    var mom = brand.momentum || {};
    var ts = topSurfaceOf(brand);
    var chg = (mom.change_pct === null || mom.change_pct === undefined) ? '' : signedPct(mom.change_pct);
    var soloBit = rv.lock ? (' 그리고 ‘' + rv.name + '’와 달리 ' + brand.name + '는 단독 언급 ' + (rv.lock.self - rv.lock.shared) + '답변(묶임 ' + Number(rv.lock.pct).toFixed(1) + '%)으로 차이가 납니다.') : '';
    return '저는 ' + rv.name + ' 말고 ' + brand.name + '여야 한다고 생각합니다. ' +
      brand.name + '는 이번 주 ' + dirShortOf(cat) + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이고, 최근 4주 ' + chg + ' ' + (mom.label || '') + ' 흐름입니다. ' +
      ts.label + '에서 ' + ts.mentions + '/' + ts.trials + ' (' + ts.rate.toFixed(1) + '%)로 언급됐습니다.' + soloBit;
  }

  function rivalAttempts() {
    return (STORE_OK && store.rival && Array.isArray(store.rival.attempts)) ? store.rival.attempts : [];
  }
  function rivalWeakList() {
    return (STORE_OK && store.rival && Array.isArray(store.rival.weak)) ? store.rival.weak : [];
  }
  function recordRivalAttempt(rep) {
    if (!STORE_OK) return;
    if (!store.rival) store.rival = { attempts: [], weak: [] };
    if (!Array.isArray(store.rival.attempts)) store.rival.attempts = [];
    if (!Array.isArray(store.rival.weak)) store.rival.weak = [];
    store.rival.attempts.unshift({
      id: 'r' + Date.now() + Math.floor(Math.random() * 1000), qkey: rep.qkey, catKey: rep.cat.key,
      brandId: rep.brand.id, brandName: rep.brand.name, rivalName: rep.rivalName,
      level: rep.followupLevel, question: rep.question, score: rep.score, hits: rep.hitCount,
      ownEvidenceHits: rep.ownEvidenceHits, genericCount: rep.generic.length, genericPenalty: rep.genericPenalty,
      rivalOnlyPenalty: rep.rivalOnlyPenalty, contrast: rep.contrast, spm: rep.spm, spmLabel: rep.spmLabel,
      sec: rep.sec, chars: rep.chars, fillerCount: rep.fillerCount, mode: rep.mode, at: rep.at
    });
    if (store.rival.attempts.length > 40) store.rival.attempts.length = 40;
    var weak = rep.score < 70 || rep.ownEvidenceHits < 2 || !rep.contrast;
    var wkey = rep.cat.key + ':' + rep.brand.id + ':' + (rep.followupLevel || 0);
    var found = -1;
    for (var i = 0; i < store.rival.weak.length; i++) { if (store.rival.weak[i].wkey === wkey) { found = i; break; } }
    if (weak) {
      var item = { wkey: wkey, catKey: rep.cat.key, brandId: rep.brand.id, brandName: rep.brand.name,
        rivalName: rep.rivalName, level: rep.followupLevel || 0, question: rep.question,
        lastScore: rep.score, bestScore: found >= 0 ? Math.max(store.rival.weak[found].bestScore || 0, rep.score) : rep.score,
        missing: rep.missing.slice(0, 4), at: Date.now() };
      if (found >= 0) store.rival.weak.splice(found, 1);
      store.rival.weak.unshift(item);
      if (store.rival.weak.length > 20) store.rival.weak.length = 20;
    } else if (found >= 0) {
      store.rival.weak.splice(found, 1);
    }
  }
  function rivalBestScore() {
    var best = 0;
    rivalAttempts().forEach(function (a) { if (typeof a.score === 'number' && a.score > best) best = a.score; });
    return best;
  }
  function renderRivalLog() {
    var sum = $('#rival-log-summary');
    if (!sum) return;
    var atts = rivalAttempts();
    var weak = rivalWeakList();
    if (!atts.length) {
      sum.textContent = '맞대결 기록 없음 — 첫 맞대결을 시작하면 연속 기록과 약점 질문이 여기에 쌓입니다.';
    } else {
      var days = {};
      atts.forEach(function (a) { var d = new Date(a.at); if (!isNaN(d.getTime())) { var k = String(d.getFullYear()) + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); days[k] = 1; } });
      sum.textContent = '맞대결 연습 ' + atts.length + '회 · 최고 ' + rivalBestScore() + '점 · 약점 질문 ' + weak.length + '개 · 기록한 날 ' + Object.keys(days).length + '일';
    }
    var ul = $('#rival-weak-list');
    if (!ul) return;
    clear(ul);
    weak.slice(0, 3).forEach(function (w) {
      var li = ce('li', 'rweak');
      li.appendChild(ce('span', 'rweak__name', w.brandName + ' vs ' + w.rivalName));
      li.appendChild(ce('span', 'rweak__meta', '마지막 ' + w.lastScore + '점 · 최고 ' + w.bestScore + '점' + (w.missing && w.missing.length ? ' · 빠진 근거 ' + w.missing.length + '개' : '')));
      var b = ce('button', 'linkbtn rweak__btn', '이 질문 다시 도전 →');
      b.type = 'button';
      b.addEventListener('click', function () { retryRivalWeak(w); });
      li.appendChild(b);
      ul.appendChild(li);
    });
  }
  function retryRivalWeak(w) {
    var cat = findCat(w.catKey);
    if (!cat) return;
    var brand = null;
    for (var i = 0; i < cat.pool.length; i++) { if (cat.pool[i].id === w.brandId) brand = cat.pool[i]; }
    if (!brand) return;
    showTabview('home');
    openRivalBrief(cat, brand);
  }

  function openRivalBrief(cat, brand) {
    if (!rivalEl || !cat || !brand) return;
    var rv = rivalFor(cat, brand);
    var q = buildRivalQuestion(cat, brand);
    var qEl = $('#rival-question'); if (qEl) qEl.textContent = q.question;
    var dEl = $('#rival-data'); if (dEl) dEl.textContent = q.evidence;
    var gl = $('#rival-gr-link'); if (gl) gl.setAttribute('href', brand.gr_url || '');
    var tag = $('#rival-mode-tag'); if (tag) tag.textContent = '경쟁사 맞대결 · ' + rv.name;
    var host = $('#rival-table-host');
    if (host) { clear(host); host.appendChild(rivalTableDom(cat, brand)); }
    rivalEl.setAttribute('data-cat', cat.key); rivalEl.setAttribute('data-brand', brand.id);
    lastRivalBrief = { cat: cat, brand: brand };
    showOnly('rival');
    scrollTop();
  }
  var lastRivalBrief = null;

  function renderRivalReport(rep) {
    if (!rivalReportEl) return;
    var cat = rep.cat, brand = rep.brand, profile = rep.profile;
    showOnly('rivalreport');
    var t = $('#rf-title'); if (t) t.textContent = brand.name + ' vs ' + rep.rivalName;
    var meta = $('#rf-meta');
    if (meta) meta.textContent = cat.name + ' · 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + (rep.mode === 'voice' ? '음성 답변' : rep.mode === 'demo' ? '예시 답변' : '타이핑 답변');
    var sc = $('#rf-score'); if (sc) sc.textContent = String(rep.score);
    var vd = $('#rf-verdict'); if (vd) vd.textContent = rep.verdict;
    var dl = $('#rf-delta');
    if (dl) {
      if (rep.prevScore === null || rep.prevScore === undefined) {
        dl.textContent = '첫 시도 · 같은 맞대결 60초 다시 도전하면 변화를 보여 드려요';
        dl.className = 'vscore__delta';
      } else {
        var d = rep.score - rep.prevScore;
        dl.textContent = '이전 시도 대비 ' + (d > 0 ? '+' : '') + d + '점 (' + rep.prevScore + ' → ' + rep.score + ')';
        dl.className = 'vscore__delta' + (d > 0 ? ' is-up' : d < 0 ? ' is-down' : '');
      }
    }
    var ul = $('#rf-kw-list');
    if (ul) {
      clear(ul);
      rep.kws.forEach(function (k) {
        var li = ce('li', 'kw ' + (k.hit ? 'is-hit' : 'is-miss'));
        li.setAttribute('data-kw', k.key);
        li.appendChild(ce('span', 'kw__mark', k.hit ? '말함 ✓' : '빠짐 ✗'));
        var body = ce('span', 'kw__body');
        body.appendChild(ce('b', 'kw__label', k.label + ' · ' + k.weight + '점'));
        body.appendChild(ce('span', 'kw__shown', k.shown));
        body.appendChild(ce('span', 'kw__ev', k.evidence));
        li.appendChild(body);
        var a = ce('a', 'kw__link', 'GenRank 원본 ↗');
        a.href = k.link || brand.gr_url; a.target = '_blank'; a.rel = 'noopener';
        a.setAttribute('aria-label', brand.name + ' ' + k.label + ' GenRank 원본 바로가기');
        li.appendChild(a);
        ul.appendChild(li);
      });
    }
    var gb = $('#rf-generic-body');
    if (gb) {
      clear(gb);
      var g = rep.generic || [];
      if (!g.length && !rep.rivalOnly) {
        gb.appendChild(ce('p', 'rgen__ok', '뻔한 답변 0개 — 경쟁사에도 통하는 상투 표현 없이 우리 회사 실측만 말했어요.'));
      } else {
        var gl = ce('ul', 'rgen__list');
        g.forEach(function (label) {
          var li = ce('li', 'rgen__item');
          li.appendChild(ce('b', 'rgen__phrase', '‘' + label + '’'));
          li.appendChild(ce('span', 'rgen__why', '경쟁사에도 그대로 통하는 표현 · −5점'));
          gl.appendChild(li);
        });
        if (rep.rivalOnly) {
          var li2 = ce('li', 'rgen__item');
          li2.appendChild(ce('b', 'rgen__phrase', '경쟁사 실측만 인용'));
          li2.appendChild(ce('span', 'rgen__why', '내 회사 고유 키워드 0개 · −5점'));
          gl.appendChild(li2);
        }
        gb.appendChild(gl);
        gb.appendChild(ce('p', 'rgen__sum', '뻔한 답변 감점 −' + (rep.genericPenalty + rep.rivalOnlyPenalty) + '점 (상투 표현 ' + g.length + '개 × 5, 최대 15 · 경쟁사만 인용 −5)'));
      }
    }
    var fq = buildRivalFollowup(cat, brand, profile, rep);
    var fqEl = $('#rf-followup-q'); if (fqEl) fqEl.textContent = fq.question;
    var fqEv = $('#rf-followup-ev');
    if (fqEv) {
      clear(fqEv);
      fqEv.appendChild(document.createTextNode('근거: ' + fq.evidence + ' '));
      var fa = ce('a', 'gr-link', 'GenRank 원본 ↗');
      fa.href = fq.grUrl || brand.gr_url; fa.target = '_blank'; fa.rel = 'noopener';
      fqEv.appendChild(fa);
    }
    var draft = buildRivalDraft(cat, brand, profile);
    var ol = $('#rf-draft-list');
    if (ol) { clear(ol); draft.forEach(function (s) { ol.appendChild(ce('li', null, s)); }); }
    rep.followup = fq; rep.draft = draft;
    var src = $('#rf-src-gr'); if (src) src.setAttribute('href', brand.gr_url || '');
    var msg = $('#rf-msg'); if (msg) { msg.textContent = ''; msg.className = 'rec-msg'; }
  }

  function initRivalSession() {
    if (!rivalEl || !rivalReportEl) return;
    var bBack = $('#rival-back');
    if (bBack) bBack.addEventListener('click', function () { showOnly('home'); showTabview('home'); });
    function briefOrFocus() {
      if (lastRivalBrief) return lastRivalBrief;
      var fc = focusCompany();
      return fc ? { cat: fc.cat, brand: fc.brand } : null;
    }
    var bVoice = $('#rival-start-voice');
    if (bVoice) bVoice.addEventListener('click', function () { var b = briefOrFocus(); if (b) startVoiceSession(b.cat, b.brand, { mode: 'voice', rival: true }); });
    var bType = $('#rival-start-type');
    if (bType) bType.addEventListener('click', function () { var b = briefOrFocus(); if (b) startVoiceSession(b.cat, b.brand, { mode: 'type', rival: true }); });
    var bDemo = $('#rival-demo');
    if (bDemo) bDemo.addEventListener('click', function () { var b = briefOrFocus(); if (b) startVoiceSession(b.cat, b.brand, { mode: 'demo', rival: true }); });
    var bRetry = $('#rf-btn-retry');
    if (bRetry) bRetry.addEventListener('click', function () {
      var r = lastRivalReport; if (!r) return;
      startVoiceSession(r.cat, r.brand, { mode: 'voice', rival: true });
    });
    var bVoice2 = $('#rf-btn-voice');
    if (bVoice2) bVoice2.addEventListener('click', function () {
      var r = lastRivalReport; if (!r) return;
      startVoiceSession(r.cat, r.brand, { mode: 'voice' });
    });
    var bCopy = $('#rf-btn-copy');
    if (bCopy) bCopy.addEventListener('click', function () {
      var r = lastRivalReport; if (!r) return;
      var txt = (r.draft || buildRivalDraft(r.cat, r.brand, r.profile)).join(' ');
      copyText(txt, function () { var m = $('#rf-msg'); if (m) m.textContent = '차별화 초안 3문장을 복사했어요.'; toast('차별화 초안 복사됨'); },
        function () { var m = $('#rf-msg'); if (m) m.textContent = '복사하지 못했어요. 초안을 길게 눌러 직접 복사해 주세요.'; });
    });
    var bWeak = $('#rf-btn-weak');
    if (bWeak) bWeak.addEventListener('click', function () {
      var r = lastRivalReport; if (!r) return;
      var m = $('#rf-msg');
      var wkey = r.cat.key + ':' + r.brand.id + ':' + (r.followupLevel || 0);
      var found = false;
      if (STORE_OK) { store.rival.weak.forEach(function (w) { if (w.wkey === wkey) found = true; }); }
      if (found) { if (m) m.textContent = '이미 약점 질문에 저장돼 있어요. 홈 아래 맞대결 기록에서 다시 도전할 수 있어요.'; }
      else {
        if (STORE_OK) {
          store.rival.weak.unshift({ wkey: wkey, catKey: r.cat.key, brandId: r.brand.id, brandName: r.brand.name, rivalName: r.rivalName,
            level: r.followupLevel || 0, question: r.question, lastScore: r.score, bestScore: r.score, missing: (r.missing || []).slice(0, 4), at: Date.now() });
          if (store.rival.weak.length > 20) store.rival.weak.length = 20;
          persist(); renderRivalLog();
        }
        if (m) m.textContent = '약점 질문에 저장했어요. 홈 아래 ‘맞대결 연습 기록 · 약점 질문’에서 바로 다시 도전할 수 있어요.';
      }
    });
    var bHome = $('#rf-btn-home');
    if (bHome) bHome.addEventListener('click', function () { showOnly('home'); showTabview('home'); });
  }

  if (window.__abd) {
    window.__abd.voice = {
      start: startVoiceSession, finish: finishVoiceSession, analyze: analyzeSpeech,
      keywords: buildVoiceKeywordModel, question: buildVoiceQuestion, followup: buildFollowupQuestion,
      draft: buildImprovedDraft, sample: buildSampleAnswer, skip: voiceSkipTo,
      toType: switchVoiceToType, fillers: countFillers, cliches: detectCliches, state: voiceState
    };
    window.__abd.rival = {
      forBrand: rivalFor, rows: rivalCompareRows, question: buildRivalQuestion, facts: buildRivalFactsLine,
      keywords: rivalKeywordModel, generic: detectRivalGeneric, analyze: analyzeRivalSpeech,
      followup: buildRivalFollowup, draft: buildRivalDraft, sample: buildRivalSampleAnswer,
      open: openRivalBrief, report: renderRivalReport, attempts: rivalAttempts, weak: rivalWeakList,
      state: voiceState
    };
  }

  // v12: mobile 390×844 sticky bottom progress / action pill (hidden on ≥600px by CSS)
  function renderMobileBar() {
    if (!mobilebarEl) return;
    clear(mobilebarEl);
    var onQuiz = !!(quizEl && !quizEl.hidden);
    var onResult = !!(resultEl && !resultEl.hidden);
    var show = false;
    if (onQuiz && state.turns && state.turns.length) {
      show = true;
      var total = activeTotal();
      var n = state.index + 1;
      mobilebarEl.appendChild(ce('span', 'mobilebar__step', (state.review ? '복습 ' : '턴 ') + n + ' / ' + total));
      var dots = ce('span', 'mobilebar__dots');
      dots.setAttribute('aria-hidden', 'true');
      for (var i = 0; i < total; i++) {
        dots.appendChild(ce('span', 'mbdot' + (i < state.index ? ' is-done' : '') + (i === state.index ? ' is-now' : '')));
      }
      mobilebarEl.appendChild(dots);
      var last = state.index === total - 1;
      var label = state.selected === null ? '답을 골라 주세요'
        : (last ? (state.review ? '복습 결과 보기' : '면접 패스 발급 →') : '다음 턴 →');
      var nb = ce('button', 'btn btn--primary mobilebar__btn', label);
      nb.type = 'button';
      nb.id = 'mobile-next';
      nb.disabled = state.selected === null;
      nb.addEventListener('click', function () { if (state.selected !== null) nextTurn(); });
      mobilebarEl.appendChild(nb);
    } else if (onResult && state.finished && state.brand && state.turns && state.turns.length) {
      show = true;
      var pct = syncPctOf(state.correctCount);
      if (activeAnswerCopy) {
        var cp = ce('button', 'btn btn--sm mobilebar__btn', '답변 복사');
        cp.type = 'button'; cp.id = 'mobile-copy-answer';
        cp.addEventListener('click', function () { if (activeAnswerCopy) activeAnswerCopy(); });
        mobilebarEl.appendChild(cp);
      }
      var pg = ce('button', 'btn btn--sm mobilebar__btn', '패스 PNG');
      pg.type = 'button'; pg.id = 'mobile-png';
      pg.addEventListener('click', function () { savePng(); });
      mobilebarEl.appendChild(pg);
      var ch = ce('button', 'btn btn--sm btn--primary mobilebar__btn', '도전장');
      ch.type = 'button'; ch.id = 'mobile-challenge';
      ch.addEventListener('click', function () { copyChallenge(pct, state.correctCount); });
      mobilebarEl.appendChild(ch);
    }
    mobilebarEl.hidden = !show;
    if (show) document.body.classList.add('has-mobilebar');
    else document.body.classList.remove('has-mobilebar');
  }

  // v13: 「내 면접 준비 D-day 바」 — the reason to come back tomorrow & every week,
  // right on the first screen: D-X · 기업 · 복습할 오답 N개 · 지난 방문 대비 준비도 +X%p ·
  // 연속 N일 준비 streak · D-7/D-3/D-1/당일 milestones + one-tap multi-event .ics.
  function ddayTarget() {
    var lp = latestPrepAny();
    if (lp) {
      var pc = findCat(lp.p.catKey);
      var pb = null;
      if (pc) { for (var i = 0; i < pc.pool.length; i++) if (pc.pool[i].id === lp.p.brandId) pb = pc.pool[i]; }
      if (!pb) { var hit0 = resolveCompany(lp.qid); if (hit0) { pc = hit0.cat; pb = hit0.brand; } }
      if (pc && pb) return { qid: lp.qid, cat: pc, brand: pb, examDate: lp.p.examDate || globalExamDate(), hasPrefs: true, at: lp.p.savedAt || 0 };
    }
    var la = latestAttemptAny();
    if (la) {
      var hit = resolveCompany(la.qid);
      if (hit) return { qid: la.qid, cat: hit.cat, brand: hit.brand, examDate: globalExamDate(), hasPrefs: false, at: Date.parse(la.att.at || '') || 0 };
    }
    var wk = Object.keys(store.wrong || {});
    for (var w = 0; w < wk.length; w++) {
      var rec = store.wrong[wk[w]];
      var hit2 = rec && rec.qid ? resolveCompany(rec.qid) : null;
      if (hit2) return { qid: rec.qid, cat: hit2.cat, brand: hit2.brand, examDate: globalExamDate(), hasPrefs: false };
    }
    return null;
  }
  function recommendedToday() {
    var ids = Object.keys(PROFILES || {});
    if (!ids.length) return null;
    ids.sort();
    var k = kstParts();
    var doy = Math.floor((Date.UTC(k.y, k.m, k.d) - Date.UTC(k.y, 0, 1)) / 86400000) + 1;
    var p = PROFILES[ids[doy % ids.length]];
    var cat = p ? findCat(p.category) : null;
    if (!cat) return null;
    var b = null;
    for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].name === p.name) b = cat.pool[i];
    if (!b) return null;
    return { qid: p.id, cat: cat, brand: b, profile: p };
  }
  function downloadTextFile(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var dlUrl = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = dlUrl; a.download = filename;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(dlUrl); }, 2000);
  }
  function deltaBaseline() {
    if (VISIT_BASELINE !== null) return VISIT_BASELINE;
    var la = latestAttemptAny();
    if (!la) return null;
    var list = store.attempts[la.qid] || [];
    if (list.length >= 2) {
      var prevAtt = list[list.length - 2];
      if (typeof prevAtt.syncPct === 'number') return prevAtt.syncPct;
    }
    return null;
  }
  function renderDdayBar() {
    if (!ddayBarEl) return;
    clear(ddayBarEl);
    var target = STORE_OK ? ddayTarget() : null;
    var wrongN = wrongCount();
    var hasContext = !!(target || wrongN > 0 || Object.keys(store.prep || {}).length || Object.keys(store.attempts || {}).length);

    var row = ce('div', 'ddaybar__row');
    var weekly = ce('p', 'ddaybar__weekly');
    weekly.id = 'week-badge';
    weekly.appendChild(ce('b', null, weekBadgeText()));
    weekly.appendChild(ce('span', null, '출처 GenRank · 측정 주 ' + SNAP.weekStart));
    row.appendChild(weekly);
    ddayBarEl.appendChild(row);

    if (hasContext) {
      var exam = (target && target.examDate) || globalExamDate() || '';
      var dd = ddayInfo(exam);
      var main = ce('div', 'ddaybar__main');
      main.id = 'ddaybar-returning';
      var lead = ce('div', 'ddaybar__lead');
      var dCls = dd.diff === null ? ' ddaybar__dday--none' : (dd.cls === 'dday--today' ? ' is-today' : (dd.cls === 'dday--past' ? ' is-past' : ''));
      var dEl = ce('span', 'ddaybar__dday' + dCls, dd.diff === null ? '면접일 미입력' : dd.text);
      dEl.id = 'ddaybar-dday';
      lead.appendChild(dEl);
      if (target && target.brand) {
        var co = ce('span', 'ddaybar__company', target.brand.name);
        co.id = 'ddaybar-company';
        lead.appendChild(co);
      }
      main.appendChild(lead);
      var stats = ce('div', 'ddaybar__stats');
      stats.id = 'ddaybar-stats';
      stats.appendChild(ce('span', 'dstat' + (wrongN > 0 ? '' : ' dstat--none'), wrongN > 0 ? ('복습할 오답 ' + wrongN + '개') : '복습할 오답 없음')).id = 'ddaybar-wrong';
      var cur = readinessNow();
      var base = deltaBaseline();
      var deltaEl = ce('span', 'dstat');
      deltaEl.id = 'ddaybar-delta';
      if (base !== null && cur !== null) {
        var delta = cur - base;
        deltaEl.className = 'dstat ' + (delta > 0 ? 'dstat--up' : delta < 0 ? 'dstat--down' : '');
        deltaEl.textContent = '지난 방문 대비 준비도 ' + (delta >= 0 ? '+' : '-') + Math.abs(delta) + '%p (' + base + '% → ' + cur + '%)';
      } else if (cur !== null) {
        deltaEl.className = 'dstat';
        deltaEl.textContent = '준비도 ' + cur + '% 첫 기록';
      } else {
        deltaEl.className = 'dstat dstat--none';
        deltaEl.textContent = '지난 방문 대비 준비도 —';
      }
      stats.appendChild(deltaEl);
      var st = streakDays();
      stats.appendChild(ce('span', 'dstat dstat--streak', st > 0 ? ('연속 ' + st + '일 준비 중') : '오늘 1일째 준비 시작')).id = 'ddaybar-streak';
      main.appendChild(stats);
      var acts = ce('div', 'ddaybar__actions');
      var rev = ce('button', 'btn btn--primary', '오늘의 1분 복습 시작 →');
      rev.type = 'button'; rev.id = 'btn-dday-review';
      rev.addEventListener('click', function () {
        if (wrongCount() > 0) { startReviewFromStore(); return; }
        if (target && store.prep[target.qid]) { openPrep(target.qid); return; }
        if (target) { startInterview(target.cat, target.brand); return; }
        startRandomInterview();
      });
      acts.appendChild(rev);
      if (target) {
        var icsBtn = ce('button', 'btn btn--sm', '3단계 복습 일정 .ics');
        icsBtn.type = 'button'; icsBtn.id = 'btn-dday-ics';
        icsBtn.setAttribute('aria-label', 'D-7, D-3, D-1 복습과 당일 일정을 .ics 캘린더에 한 번에 저장');
        icsBtn.addEventListener('click', function () {
          try {
            var examUse = globalExamDate() || target.examDate || chosenExamDate();
            var built = buildMilestonesIcs(target.cat, target.brand, examUse);
            downloadTextFile(built.filename, built.text, 'text/calendar;charset=utf-8');
            toast('3단계 복습 + 당일 일정 .ics 저장됨');
            var nEl = $('#ddaybar-ics-msg');
            if (nEl) nEl.textContent = '저장됨 · 4개 일정 (D-7 · D-3 · D-1 · 당일) · 면접일 ' + built.exam;
          } catch (e) { toast('캘린더 파일을 만들지 못했어요'); }
        });
        acts.appendChild(icsBtn);
      }
      var lab = ce('label', 'ddaybar__label', '면접일');
      lab.setAttribute('for', 'dday-quick-date');
      var inp = ce('input', 'ddaybar__date');
      inp.type = 'date'; inp.id = 'dday-quick-date';
      inp.setAttribute('aria-label', '면접일 선택 — D-day 자동 계산');
      inp.value = exam;
      inp.addEventListener('change', function () {
        if (target && target.hasPrefs && store.prep[target.qid]) {
          store.prep[target.qid].examDate = inp.value || '';
          if (STORE_OK) persist();
        }
        setGlobalExamDate(inp.value);
        toast(inp.value ? '면접일 저장 · ' + ddayInfo(inp.value).label : '면접일 지움');
      });
      acts.appendChild(lab);
      acts.appendChild(inp);
      main.appendChild(acts);
      var msg = ce('p', 'ddaybar__note', '');
      msg.id = 'ddaybar-ics-msg';
      main.appendChild(msg);
      ddayBarEl.appendChild(main);
      ddayBarEl.appendChild(milestonesDom(exam, 'dday'));
    } else {
      var exam0 = globalExamDate();
      var setup = ce('div', 'ddaybar__setup');
      setup.id = 'ddaybar-setup';
      var lab0 = ce('label', 'ddaybar__label', '면접일 선택');
      lab0.setAttribute('for', 'dday-quick-date');
      var inp0 = ce('input', 'ddaybar__date');
      inp0.type = 'date'; inp0.id = 'dday-quick-date';
      inp0.setAttribute('aria-label', '면접일 선택 — D-day 자동 계산');
      inp0.value = exam0;
      setup.appendChild(lab0);
      setup.appendChild(inp0);
      var rec = recommendedToday();
      var todayBox = ce('p', 'ddaybar__today');
      todayBox.id = 'dday-today';
      function paintToday(val) {
        clear(todayBox);
        var dd0 = ddayInfo(val);
        if (dd0.diff === null) {
          todayBox.appendChild(document.createTextNode('면접일을 고르면 D-day와 오늘 할 일 1개를 바로 추천해요.'));
          return;
        }
        todayBox.appendChild(ce('b', null, dd0.text + ' · 오늘 할 일 1개'));
        if (rec) {
          todayBox.appendChild(document.createTextNode(' → '));
          var tb = ce('button', 'btn btn--sm btn--primary', '‘' + rec.brand.name + '’ 1턴 훈련 →');
          tb.type = 'button'; tb.id = 'btn-dday-today';
          tb.addEventListener('click', function () { startInterview(rec.cat, rec.brand); });
          todayBox.appendChild(tb);
        } else {
          todayBox.appendChild(document.createTextNode(' → 오늘은 ‘3분 면접 패스’ 1개를 완주해 보세요.'));
        }
      }
      inp0.addEventListener('change', function () {
        setGlobalExamDate(inp0.value);
        if (inp0.value) toast('면접일 저장 · ' + ddayInfo(inp0.value).label);
      });
      setup.appendChild(todayBox);
      ddayBarEl.appendChild(setup);
      paintToday(exam0);
      ddayBarEl.appendChild(milestonesDom(exam0, 'dday'));
      var cta = ce('div', 'miles__cta');
      cta.appendChild(ce('span', 'miles__hint', '회사를 고르고 면접일을 저장하면 D-7 · D-3 · D-1 복습과 당일 일정을 .ics로 한 번에 받을 수 있어요.'));
      ddayBarEl.appendChild(cta);
    }
  }

  // v13: 2-axis 「포지션 매트릭스」 — x=경쟁사 묶임(0~100%), y=4주 변동폭, brand dot + category median dot
  function positionMatrixSvg(cat, brand) {
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || {};
    var rng = (typeof mom.range_pct === 'number') ? mom.range_pct : null;
    var lmed = typeof lk.median === 'number' ? lk.median : null;
    var ms = cat.momentum_stats || {};
    var rmed = typeof ms.range_median === 'number' ? ms.range_median : null;
    var rmax = typeof ms.range_max === 'number' ? ms.range_max : 20;
    var yMax = Math.max(20, Math.ceil(rmax * 1.15 / 10) * 10);
    var X0 = 54, X1 = 324, Y0 = 26, Y1 = 150;
    function px(p) { return Math.round((X0 + Math.max(0, Math.min(100, p)) / 100 * (X1 - X0)) * 10) / 10; }
    function py(r) { return Math.round((Y1 - Math.max(0, Math.min(yMax, r)) / yMax * (Y1 - Y0)) * 10) / 10; }
    var pctTxt = lk.has ? lk.pctTxt + '%' : '기록 없음';
    var rngTxt = rng === null ? '—' : fmt1(rng) + '%';
    var lmedTxt = lmed === null ? '—' : fmt1(lmed) + '%';
    var rmedTxt = rmed === null ? '—' : fmt1(rmed) + '%';
    var svg = svgNode('svg', {
      id: 'position-matrix-svg', class: 'pmsvg', viewBox: '0 0 340 214', role: 'img', focusable: 'false',
      'aria-label': '포지션 매트릭스 — ' + brand.name + ': 경쟁사 묶임 ' + pctTxt + ', 카테고리 중앙값 ' + lmedTxt + '; 4주 변동폭 ' + rngTxt + ', 카테고리 중앙값 ' + rmedTxt
    });
    function addText(cls, x, y, t, anchor) {
      var n = svgNode('text', { class: cls, x: x, y: y });
      if (anchor) n.setAttribute('text-anchor', anchor);
      n.textContent = t;
      svg.appendChild(n);
      return n;
    }
    function addLine(cls, x1, y1, x2, y2, dash) {
      var a = { class: cls, x1: x1, y1: y1, x2: x2, y2: y2 };
      if (dash) a['stroke-dasharray'] = dash;
      svg.appendChild(svgNode('line', a));
    }
    function titleIn(node, t) { node.appendChild(svgNode('title')).textContent = t; return node; }
    addText('pm__cap', X0, 14, '↑ 4주 변동폭 (안정 ↔ 변동) · 최대 ' + yMax + '%');
    addLine('pm__axis', X0, Y1, X1, Y1);
    addLine('pm__axis', X0, Y1, X0, Y0);
    addLine('pm__grid', px(50), Y0, px(50), Y1);
    var mx = lmed === null ? null : px(lmed);
    var my = rmed === null ? null : py(rmed);
    if (mx !== null) addLine('pm__guide', mx, Y0, mx, Y1, '3 3');
    if (my !== null) addLine('pm__guide', X0, my, X1, my, '3 3');
    if (mx !== null && my !== null) {
      svg.appendChild(titleIn(svgNode('circle', { class: 'pm__median', cx: mx, cy: my, r: 4.5 }),
        '카테고리 중앙값: 묶임 ' + lmedTxt + ' · 변동폭 ' + rmedTxt));
      addText('pm__label', mx + 7, my - 6, '중앙값 ' + lmedTxt + ' · ' + rmedTxt);
    }
    if (lk.has && rng !== null) {
      var bx = px(lk.pct), by = py(rng);
      var anchor = bx > 250 ? 'end' : 'start';
      var lx = anchor === 'end' ? bx - 9 : bx + 9;
      svg.appendChild(titleIn(svgNode('circle', { class: 'pm__brand', cx: bx, cy: by, r: 7 }),
        brand.name + ': 묶임 ' + lk.pctTxt + '% · 변동폭 ' + fmt1(rng) + '%'));
      addText('pm__label pm__label--brand', lx, by - 9, brand.name, anchor);
    } else if (rng !== null) {
      var bx2 = px(50), by2 = py(rng);
      svg.appendChild(titleIn(svgNode('circle', { class: 'pm__brand pm__brand--open', cx: bx2, cy: by2, r: 7 }),
        brand.name + ': 묶임 기록 없음 · 변동폭 ' + fmt1(rng) + '%'));
      addText('pm__label pm__label--brand', bx2 + 9, by2 - 9, brand.name + ' · 묶임 기록 없음', 'start');
    }
    addText('pm__cap', X0, 168, '← 경쟁사 묶임 낮음 · 독립 인지도형');
    addText('pm__cap', X1, 168, '비교 집중형 · 높음 →', 'end');
    addText('pm__cap pm__cap--strong', X0, 188, '가로 묶임 ' + pctTxt + ' · 세로 변동폭 ' + rngTxt + ' (중앙값 ' + rmedTxt + ')');
    addText('pm__cap', X0, 205, '점 = 이 회사 · ○ = 같은 주제 8곳 중앙값 · 4주 창 ' + ((lk.windowFrom || '2026-11-29') + '~' + (lk.windowTo || '2026-12-20')));
    return svg;
  }

  // v12: 「1분 답변 조립기」 interactive chip builder on the final 면접 패스
  function buildAnswerBuilder(cat, brand, p) {
    var lk = rivalLockInfo(cat, brand);
    var qid = companyQueryId();
    var sel = draftSelFor(qid);
    var opts = answerBuilderOptions(cat, brand, p, lk);
    var box = ce('section', 'abuilder');
    box.id = 'answer-builder';
    box.setAttribute('aria-label', '1분 자기소개 답변 조립기');
    box.appendChild(ce('p', 'abuilder__kicker', '1분 자기소개 답변 조립기 · ANSWER BUILDER'));
    box.appendChild(ce('h3', 'abuilder__title', '칩 3개를 고르면 1분 자기소개 초안 3문장이 바로 완성돼요'));

    var groups = [
      { key: 's', num: '①', label: '내가 강조할 강점', items: opts.strength },
      { key: 'd', num: '②', label: '차별화할 경쟁사 포인트', items: opts.diff },
      { key: 'r', num: '③', label: '지원 직무 키워드', items: opts.role }
    ];
    var draftEl = ce('div', 'abdraft');
    draftEl.id = 'answer-draft';
    draftEl.setAttribute('aria-live', 'polite');
    var msg = ce('p', 'abuilder__msg', '');
    msg.id = 'answer-draft-msg';
    msg.setAttribute('aria-live', 'polite');

    function paintDraft() {
      var sents = assembleAnswer(cat, brand, p, sel);
      clear(draftEl);
      sents.forEach(function (s, i) {
        var row = ce('p', 'abdraft__sent');
        row.appendChild(ce('span', 'abdraft__num', String(i + 1)));
        row.appendChild(ce('span', 'abdraft__txt', s));
        draftEl.appendChild(row);
      });
      activeAnswerCopy = function () {
        var txt = sents.join(' ');
        copyText(txt, function () {
          msg.textContent = '1분 답변 초안을 복사했어요 (3문장).';
          msg.className = 'abuilder__msg is-ok';
          toast('1분 답변 초안 복사됨');
        }, function () {
          msg.textContent = '복사하지 못했어요. 초안을 길게 눌러 직접 복사해 주세요.';
          msg.className = 'abuilder__msg is-warn';
        });
      };
      $$('.abchip', box).forEach(function (c) {
        var g = c.getAttribute('data-group');
        var idx = Number(c.getAttribute('data-idx'));
        var on = sel[g] === idx;
        c.classList.toggle('is-on', on);
        c.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }

    groups.forEach(function (g) {
      var wrap = ce('div', 'abuilder__group');
      wrap.setAttribute('data-group', g.key);
      wrap.appendChild(ce('p', 'abuilder__glabel', g.num + ' ' + g.label));
      var row = ce('div', 'abuilder__chips');
      g.items.forEach(function (t, i) {
        var b = ce('button', 'abchip');
        b.type = 'button';
        b.setAttribute('data-group', g.key);
        b.setAttribute('data-idx', String(i));
        b.textContent = t;
        b.addEventListener('click', function () {
          sel[g.key] = i;
          saveDraftSel(qid, sel);
          paintDraft();
        });
        row.appendChild(b);
      });
      wrap.appendChild(row);
      box.appendChild(wrap);
    });

    box.appendChild(ce('p', 'abuilder__draftlabel', '완성된 1분 자기소개 초안 · 3문장'));
    box.appendChild(draftEl);
    var foot = ce('div', 'abuilder__foot');
    var copyBtn = ce('button', 'btn btn--primary btn--sm abuilder__copy', '답변 복사');
    copyBtn.type = 'button';
    copyBtn.id = 'btn-answer-copy';
    copyBtn.addEventListener('click', function () { if (activeAnswerCopy) activeAnswerCopy(); });
    foot.appendChild(copyBtn);
    foot.appendChild(msg);
    box.appendChild(foot);
    paintDraft();
    return box;
  }

  function activeEntry() {
    if (state.review && state.review.length) {
      var e = state.review[state.index];
      return { cat: e.cat, brand: e.brand, profile: e.profile, turn: e.turn };
    }
    return { cat: state.cat, brand: state.brand, profile: state.profile, turn: state.turns[state.index] };
  }
  function activeTotal() { return state.review ? state.review.length : state.turns.length; }

  function startInterview(cat, brand) {
    setPickerState(null);
    clear(noticeEl);
    if (VIEWS.home) returnTab = stateTab || 'home';
    state.cat = cat;
    state.brand = brand;
    state.profile = findProfile(cat, brand);
    state.turns = buildInterview(cat, brand, state.profile).turns;
    state.index = 0;
    state.selected = null;
    state.answers = [];
    state.correctCount = 0;
    state.finished = false;
    state.review = null;
    state.wrongTurns = [];
    state.prevAttempt = null;
    state.restored = false;
    setCompanyQuery(companyQueryId());
    showOnly('quiz');
    renderTurn();
    scrollTop();
  }

  function renderTurn() {
    clear(quizEl);
    var entry = activeEntry();
    var turn = entry.turn;
    var n = state.index + 1;
    var total = activeTotal();

    // v12: ticket serial strip at the top of each training screen
    var ticket = ce('div', 'quiz__ticket');
    ticket.appendChild(ce('span', 'quiz__serial', serialNo()));
    ticket.appendChild(ce('span', 'quiz__ticketlabel', state.review ? '오답 복습 패스' : '면접 패스 · 3턴 훈련'));
    quizEl.appendChild(ticket);

    var head = ce('div', 'quiz__head');
    var coTxt = entry.brand.name + (state.review ? ' · 오답 복습' : ' · 3분 실전 훈련');
    head.appendChild(ce('span', 'quiz__co', coTxt));
    head.appendChild(ce('span', 'quiz__count', n + ' / ' + total));
    head.lastChild.id = 'quiz-count';
    quizEl.appendChild(head);

    var prog = ce('div', 'progress');
    prog.setAttribute('role', 'progressbar');
    prog.setAttribute('aria-valuemin', '1');
    prog.setAttribute('aria-valuemax', String(total));
    prog.setAttribute('aria-valuenow', String(n));
    prog.setAttribute('aria-label', '턴 ' + n + ' / ' + total);
    var fill = ce('span', 'progress__fill');
    fill.id = 'progress-fill';
    fill.style.width = Math.round((n / total) * 100) + '%';
    prog.appendChild(fill);
    quizEl.appendChild(prog);

    var asker = ce('div', 'asker');
    asker.id = 'quiz-asker';
    var av = ce('span', 'asker__avatar', state.review ? '복' : '면');
    av.setAttribute('aria-hidden', 'true');
    asker.appendChild(av);
    var askBody = ce('div', 'asker__body');
    var kick = ce('p', 'quiz__kicker', (state.review ? '오답 복습 · ' : '') + turn.kicker);
    kick.id = 'quiz-kicker';
    askBody.appendChild(kick);
    var hq = ce('h2', 'quiz__q', turn.question);
    hq.id = 'quiz-question';
    askBody.appendChild(hq);
    var ctx = ce('p', 'quiz__context', turn.context || '');
    ctx.id = 'quiz-context';
    askBody.appendChild(ctx);
    asker.appendChild(askBody);
    quizEl.appendChild(asker);

    var choicesEl = ce('div', 'choices');
    choicesEl.id = 'quiz-choices';
    choicesEl.setAttribute('role', 'group');
    choicesEl.setAttribute('aria-label', '면접관 질문 보기');
    var marks = ['A', 'B', 'C', 'D', 'E'];
    turn.choices.forEach(function (c, i) {
      var btn = ce('button', 'choice');
      btn.type = 'button';
      btn.setAttribute('data-choice-index', String(i));
      btn.appendChild(ce('span', 'choice__mark', marks[i] || String(i + 1)));
      btn.appendChild(ce('span', 'choice__text', c.text));
      btn.addEventListener('click', function () { answerTurn(i); });
      choicesEl.appendChild(btn);
    });
    quizEl.appendChild(choicesEl);

    var fb = ce('div', 'feedback');
    fb.id = 'quiz-feedback';
    fb.hidden = true;
    fb.setAttribute('aria-live', 'polite');
    var fbt = ce('p', 'feedback__title', '');
    fbt.id = 'feedback-title';
    var fbx = ce('p', 'feedback__text', '');
    fbx.id = 'feedback-text';
    var fbe = ce('div', 'feedback__extra');
    fbe.id = 'feedback-extra';
    fb.appendChild(fbt); fb.appendChild(fbx); fb.appendChild(fbe);
    quizEl.appendChild(fb);

    var acts = ce('div', 'quiz__actions');
    var next = ce('button', 'btn-cta', '다음 턴');
    next.type = 'button';
    next.id = 'btn-next';
    next.disabled = true;
    next.addEventListener('click', nextTurn);
    var quit = ce('button', 'btn-reset', '← 돌아가기');
    quit.type = 'button';
    quit.id = 'btn-quit';
    quit.addEventListener('click', goHome);
    acts.appendChild(next);
    acts.appendChild(quit);
    quizEl.appendChild(acts);

    var drillrow = ce('div', 'quiz__drillrow');
    drillrow.id = 'quiz-drillrow';
    var drillBtn = ce('button', 'btn btn--sm', '심화 50문제+ 연습 (선택) →');
    drillBtn.type = 'button';
    drillBtn.id = 'btn-open-drill';
    drillBtn.setAttribute('aria-label', '이 회사 심화 50문제 이상 연습 시작');
    drillBtn.addEventListener('click', function () {
      if (entry.cat && entry.brand) startDrill(entry.cat, entry.brand, { returnTo: 'quiz' });
    });
    drillrow.appendChild(drillBtn);
    quizEl.appendChild(drillrow);
    renderMobileBar();
  }

  function appendBiasBars(host, b) {
    var wrap = ce('div', 'biasbars');
    wrap.id = 'bias-bars';
    wrap.setAttribute('aria-label', 'AI ' + b.total + '곳 언급 횟수');
    var maxM = Math.max(1, b.maxM);
    b.sorted.forEach(function (s) {
      var row = ce('div', 'biasbar' + (s.label === b.high.label ? ' is-high' : '') + (s.label === b.low.label ? ' is-low' : ''));
      row.setAttribute('data-label', s.label);
      row.setAttribute('data-mentions', String(s.mentions));
      row.appendChild(ce('span', 'biasbar__name', s.label));
      var track = ce('span', 'biasbar__track');
      var fill = ce('span', 'biasbar__fill');
      fill.style.width = Math.round((s.mentions / maxM) * 100) + '%';
      track.appendChild(fill);
      row.appendChild(track);
      row.appendChild(ce('span', 'biasbar__val', s.mentions + '/' + s.trials));
      wrap.appendChild(row);
    });
    host.appendChild(wrap);
  }

  function appendEvidence(host, cells) {
    if (!cells || !cells.length) return;
    var wrap = ce('div', 'evidence');
    wrap.id = 'feedback-evidence';
    wrap.setAttribute('aria-label', 'GenRank 실측 근거');
    cells.forEach(function (c) {
      var cell = ce('div', 'evidence__cell');
      cell.appendChild(ce('span', 'evidence__k', c.k));
      cell.appendChild(ce('span', 'evidence__v', c.v));
      wrap.appendChild(cell);
    });
    host.appendChild(wrap);
  }

  function answerTurn(choiceIdx) {
    if (state.selected !== null) return;
    if (!state.turns.length && !(state.review && state.review.length)) return;
    var entry = activeEntry();
    var turn = entry.turn;
    var picked = turn.choices[choiceIdx];
    if (!picked) return;
    state.selected = choiceIdx;
    var correct = !!picked.correct;
    var correctText = '';
    turn.choices.forEach(function (c) { if (c.correct) correctText = c.text; });
    var ans = { correct: correct, seedId: turn.seedId, pickedText: picked.text, correctText: correctText, turnIndex: turn.index };
    state.answers.push(ans);
    if (correct) state.correctCount += 1;

    if (state.review) {
      var cur = state.review[state.index];
      if (correct) removeWrong(turn.seedId);
      else recordWrong(entry, turn, cur.turnIndex);
    } else {
      var qid = companyQueryId();
      if (correct) removeWrong(turn.seedId);
      else {
        recordWrong({ cat: entry.cat, brand: entry.brand, profile: entry.profile, qid: qid }, turn, state.index);
        var already = state.wrongTurns.some(function (w) { return w.seedId === turn.seedId; });
        if (!already) state.wrongTurns.push({ seedId: turn.seedId, turnIndex: state.index });
      }
    }

    $$('#quiz-choices .choice').forEach(function (btn, i) {
      btn.disabled = true;
      btn.classList.add('is-locked');
      if (turn.choices[i].correct) btn.classList.add('is-correct');
      if (i === choiceIdx && !correct) btn.classList.add('is-wrong');
    });

    var fb = $('#quiz-feedback');
    var ft = $('#feedback-title');
    var fx = $('#feedback-text');
    var fe = $('#feedback-extra');
    if (fb && ft && fx) {
      var rv = turn.reveal(correct);
      fb.hidden = false;
      fb.className = 'feedback feedback--' + (rv.tone === 'ok' ? 'ok' : 'bad');
      ft.textContent = rv.title;
      fx.textContent = rv.text;
      if (fe) {
        clear(fe);
        if (rv.bars) appendBiasBars(fe, rv.bars);
        if (rv.evidence) appendEvidence(fe, rv.evidence);
        if (rv.linkUrl) {
          var link = ce('a', 'feedback__link', rv.linkText || 'GenRank 원본 보기 ↗');
          link.id = 'feedback-gr-link';
          link.href = rv.linkUrl; link.target = '_blank'; link.rel = 'noopener';
          fe.appendChild(link);
        }
      }
    }
    var next = $('#btn-next');
    if (next) {
      next.disabled = false;
      next.textContent = state.index === activeTotal() - 1 ? (state.review ? '복습 결과 보기' : '면접 패스 발급 보기') : '다음 턴';
      try { next.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
    renderMobileBar();
  }

  function nextTurn() {
    if (state.selected === null) return;
    if (state.index < activeTotal() - 1) {
      state.index += 1;
      state.selected = null;
      renderTurn();
      scrollTop();
    } else if (state.review) {
      finishReview();
    } else {
      finishInterview();
    }
  }

  function latestAttempt(qid) {
    var list = store.attempts[qid] || [];
    return list.length ? list[list.length - 1] : null;
  }

  function finishInterview() {
    state.finished = true;
    state.review = null;
    var qid = companyQueryId();
    var flags = state.answers.map(function (a) { return !!a.correct; });
    var picks = state.turns.map(function (t, i) {
      var a = state.answers[i] || {};
      return { correct: !!a.correct, picked: a.pickedText || '', answer: a.correctText || t.answerText || '' };
    });
    var list = (store.attempts[qid] || []).slice();
    var prev = list.length ? list[list.length - 1] : null;
    state.prevAttempt = prev;
    var pct = syncPctOf(state.correctCount);
    var att = {
      at: new Date().toISOString(), weekStart: SNAP.weekStart, rank: state.brand.rank,
      score: state.brand.score, syncPct: pct, correct: state.correctCount, total: TOTAL_TURNS, flags: flags, picks: picks
    };
    list.push(att);
    if (list.length > 5) list = list.slice(list.length - 5);
    store.attempts[qid] = list;
    if (STORE_OK && store.activity) store.activity.focus = { catKey: state.cat.key, brandId: state.brand.id, at: Date.parse(att.at) || Date.now() };
    persist();
    touchVisit();
    showOnly('result');
    renderResult();
    renderPrepHub();
    scrollTop();
  }

  function finishReview() {
    state.finished = true;
    activeAnswerCopy = null;
    var total = state.review.length;
    var correctOnes = state.answers.filter(function (a) { return a.correct; }).length;
    showOnly('result');
    clear(resultEl);
    var remain = wrongCount();
    var head = ce('div', 'result__head');
    var badgeCls = 'scorebadge' + (correctOnes === total ? ' scorebadge--perfect' : correctOnes >= Math.ceil(total / 2) ? ' scorebadge--good' : '');
    var badge = ce('div', badgeCls, correctOnes + ' / ' + total);
    badge.id = 'result-score';
    badge.setAttribute('role', 'img');
    badge.setAttribute('aria-label', total + '턴 중 ' + correctOnes + '턴 정답');
    head.appendChild(badge);
    var hl = ce('div', 'result__headline');
    hl.appendChild(ce('p', 'result__kicker', '오답 복습 완료'));
    var h2 = ce('h2', 'result__co', '복습 결과');
    h2.id = 'result-company';
    hl.appendChild(h2);
    var cm = ce('p', 'result__comment', remain ? '아직 복습할 오답 ' + remain + '개가 남았어요.' : '복습할 오답을 모두 지웠어요!');
    cm.id = 'result-comment';
    hl.appendChild(cm);
    head.appendChild(hl);
    resultEl.appendChild(head);
    var sum = ce('p', 'result__note', total + '개 오답 중 ' + correctOnes + '개를 맞혔어요. 맞힌 턴은 복습 큐에서 지워지고, 틀린 턴은 남아 있어요.');
    sum.id = 'review-summary';
    resultEl.appendChild(sum);
    var acts = ce('div', 'result__actions');
    if (remain) {
      var more = ce('button', 'btn btn--primary', '남은 오답 ' + remain + '개 다시 복습');
      more.type = 'button'; more.id = 'btn-review-more';
      more.addEventListener('click', startReviewFromStore);
      acts.appendChild(more);
    }
    var homeBtn = ce('button', 'btn', '홈으로');
    homeBtn.type = 'button'; homeBtn.id = 'btn-review-home-go';
    homeBtn.addEventListener('click', goHome);
    acts.appendChild(homeBtn);
    resultEl.appendChild(acts);
    renderPrepHub();
    renderMobileBar();
    scrollTop();
  }

  function beginReview(entries) {
    state.review = entries;
    state.index = 0;
    state.selected = null;
    state.answers = [];
    state.correctCount = 0;
    state.finished = false;
    state.wrongTurns = [];
    state.prevAttempt = null;
    state.restored = false;
    state.cat = entries[0].cat;
    state.brand = entries[0].brand;
    state.profile = entries[0].profile;
    state.turns = buildInterview(entries[0].cat, entries[0].brand, entries[0].profile).turns;
    try { setCompanyQuery(null); } catch (e) { /* ignore */ }
    showOnly('quiz');
    renderTurn();
    scrollTop();
  }

  function wrongEntriesFromCurrent() {
    var out = [];
    var qid = companyQueryId();
    state.turns.forEach(function (turn, i) {
      var flagged = state.wrongTurns.some(function (w) { return w.seedId === turn.seedId; });
      if (flagged && store.wrong[turn.seedId]) {
        out.push({ cat: state.cat, brand: state.brand, profile: state.profile, qid: qid, turn: turn, turnIndex: i });
      }
    });
    return out;
  }

  function goHome() {
    if (PAGE && PAGE.mode === 'brand') { location.href = PAGE.homeHref || PAGE.categoryHref || '../../index.html'; return; }
    state.finished = false;
    state.review = null;
    state.cat = null; state.brand = null; state.profile = null; state.turns = [];
    state.wrongTurns = []; state.prevAttempt = null; state.restored = false;
    if (resultEl) clear(resultEl);
    if (drillEl) clear(drillEl);
    setPickerState(null);
    setCompanyQuery(null);
    showOnly('home');
    if (VIEWS.home) showTabview(returnTab || 'home');
    renderPrepHub();
    scrollTop();
  }
  function goHomeAction() {
    if (PAGE && (PAGE.mode === 'category' || PAGE.mode === 'brand') && PAGE.homeHref) { location.href = PAGE.homeHref; return; }
    goHome();
  }

  // ------------------------------------------------------ company resolution
  function resolveCompany(q) {
    if (PROFILES[q]) {
      var p = PROFILES[q];
      var cat = findCat(p.category);
      if (cat) {
        for (var i = 0; i < cat.pool.length; i++) {
          if (cat.pool[i].name === p.name) return { cat: cat, brand: cat.pool[i] };
        }
      }
    }
    for (var a = 0; a < CATS.length; a++) {
      var c = CATS[a];
      for (var b = 0; b < c.pool.length; b++) {
        var br = c.pool[b];
        if (br.slug === q || br.id === q || br.name === q) return { cat: c, brand: br };
      }
    }
    return null;
  }
  function resolveCompanyFromSnapshot(q) {
    return fetchJsonWithTimeout(PAGE.dataPath, FETCH_TIMEOUT_MS).then(function (snap) {
      if (!snap || !Array.isArray(snap.categories)) return null;
      for (var i = 0; i < snap.categories.length; i++) {
        var c = snap.categories[i];
        for (var j = 0; j < (c.pool || []).length; j++) {
          var br = c.pool[j];
          if (br.slug === q || br.id === q || br.name === q) {
            if (!findCat(c.key)) CATS.push(c);
            return { cat: c, brand: br };
          }
        }
      }
      return null;
    }, function () { return null; });
  }
  function resolveRef(ref) {
    var catKey = ref.catKey || '';
    var brandId = ref.brandId || '';
    var qid = ref.qid || '';
    var cat = findCat(catKey);
    if (cat) {
      for (var i = 0; i < cat.pool.length; i++) {
        if (cat.pool[i].id === brandId) return Promise.resolve({ cat: cat, brand: cat.pool[i], embedded: true });
      }
    }
    var hit = qid ? resolveCompany(qid) : null;
    if (hit) return Promise.resolve({ cat: hit.cat, brand: hit.brand, embedded: true });
    return fetchJsonWithTimeout(PAGE.dataPath, FETCH_TIMEOUT_MS).then(function (snap) {
      if (!snap || !Array.isArray(snap.categories)) return null;
      for (var a = 0; a < snap.categories.length; a++) {
        var c = snap.categories[a];
        if (catKey && c.key !== catKey) continue;
        for (var b = 0; b < (c.pool || []).length; b++) {
          var br = c.pool[b];
          if ((brandId && br.id === brandId) || (qid && (br.slug === qid || br.id === qid))) {
            if (!findCat(c.key)) CATS.push(c);
            return { cat: c, brand: br, embedded: !!findCat(c.key) };
          }
        }
      }
      return null;
    }, function () { return null; });
  }

  function openCompanyByQuery(q) {
    if (!q) return;
    var hit = resolveCompany(q);
    if (hit) { setPickerState(null); startInterview(hit.cat, hit.brand); return; }
    showCompanyLoadingPanel(q);
    resolveCompanyFromSnapshot(q).then(function (hit2) {
      if (hit2) { setPickerState(null); startInterview(hit2.cat, hit2.brand); return; }
      showCompanyNotFoundPanel(q);
    });
  }

  // -------------------------------------------------- review from wrong store
  function startReviewFromStore() {
    var keys = Object.keys(store.wrong || {});
    if (!keys.length) { renderPrepHub(); return; }
    var items = keys.map(function (k) { return store.wrong[k]; })
      .sort(function (a, b) { return (b.at || 0) - (a.at || 0); })
      .slice(0, 10);
    showNotice('loading', '복습할 오답을 준비하는 중이에요…', []);
    Promise.all(items.map(function (it) {
      return resolveRef({ qid: it.qid, catKey: it.catKey, brandId: it.brandId });
    })).then(function (res) {
      clear(noticeEl);
      var entries = [];
      res.forEach(function (r, i) {
        if (!r) return;
        var it = items[i];
        var prof = findProfile(r.cat, r.brand);
        var built = buildInterview(r.cat, r.brand, prof);
        var turn = null, ti = -1;
        for (var k = 0; k < built.turns.length; k++) {
          if (built.turns[k].seedId === it.seedId) { turn = built.turns[k]; ti = k; }
        }
        if (!turn) { ti = Math.min(it.turnIndex || 0, built.turns.length - 1); turn = built.turns[ti]; }
        if (!turn) return;
        entries.push({ cat: r.cat, brand: r.brand, profile: prof, qid: qidFor(r.cat, r.brand), turn: turn, turnIndex: ti });
      });
      if (!entries.length) {
        showNotice('warn', '복습할 오답을 찾지 못했어요. 오답이 갱신되어 비워졌을 수 있어요.', [
          { label: '다시 시도', onClick: startReviewFromStore },
          { label: '홈으로', onClick: goHomeAction }
        ]);
        return;
      }
      beginReview(entries);
    });
  }

  function openPrep(qid) {
    var prep = store.prep[qid];
    if (!prep) return;
    showNotice('loading', '저장한 준비함을 여는 중이에요…', []);
    resolveRef({ qid: qid, catKey: prep.catKey, brandId: prep.brandId }).then(function (r) {
      clear(noticeEl);
      if (!r) {
        showNotice('error', '저장한 회사 정보를 찾지 못했어요. 스냅샷이 바뀌었을 수 있어요.', [
          { label: '다시 시도', onClick: function () { openPrep(qid); } },
          { label: '홈으로', onClick: goHomeAction }
        ]);
        return;
      }
      var profile = findProfile(r.cat, r.brand);
      var list = store.attempts[qid] || store.attempts[qidFor(r.cat, r.brand)] || [];
      var att = list.length ? list[list.length - 1] : null;
      startRestored(r.cat, r.brand, profile, att, list);
    });
  }
  function openPrepQuiz(qid) {
    var prep = store.prep[qid];
    if (!prep) return;
    showNotice('loading', '저장한 회사 면접을 여는 중이에요…', []);
    resolveRef({ qid: qid, catKey: prep.catKey, brandId: prep.brandId }).then(function (r) {
      clear(noticeEl);
      if (!r) {
        showNotice('error', '저장한 회사 정보를 찾지 못했어요. 스냅샷이 바뀌었을 수 있어요.', [
          { label: '다시 시도', onClick: function () { openPrepQuiz(qid); } },
          { label: '홈으로', onClick: goHomeAction }
        ]);
        return;
      }
      startInterview(r.cat, r.brand);
    });
  }
  function startRestored(cat, brand, profile, att, list) {
    state.cat = cat;
    state.brand = brand;
    state.profile = profile || findProfile(cat, brand);
    state.turns = buildInterview(cat, brand, state.profile).turns;
    state.index = state.turns.length - 1;
    state.selected = null;
    var flags = (att && Array.isArray(att.flags)) ? att.flags : [true, true, true];
    state.answers = flags.map(function (c, i) {
      var pk = att && att.picks && att.picks[i] ? att.picks[i] : null;
      return {
        correct: !!c,
        seedId: state.turns[i] ? state.turns[i].seedId : '',
        pickedText: pk ? pk.picked : '',
        correctText: pk ? pk.answer : (state.turns[i] ? state.turns[i].answerText || '' : '')
      };
    });
    state.correctCount = (att && typeof att.correct === 'number') ? att.correct : flags.filter(Boolean).length;
    state.wrongTurns = [];
    if (att && Array.isArray(att.flags)) {
      state.turns.forEach(function (t, i) { if (!att.flags[i]) state.wrongTurns.push({ seedId: t.seedId, turnIndex: i }); });
    }
    state.prevAttempt = list && list.length > 1 ? list[list.length - 2] : null;
    state.restored = true;
    state.review = null;
    state.finished = true;
    setCompanyQuery(qidFor(cat, brand));
    showOnly('result');
    renderResult();
    renderPrepHub();
    scrollTop();
  }

  // -------------------------------------------------------------- result view
  function blockEl(label, tag) {
    var b = ce('div', 'block');
    var l = ce('p', 'block__label');
    l.appendChild(document.createTextNode(label));
    if (tag) l.appendChild(ce('span', 'block__tag', tag));
    b.appendChild(l);
    return b;
  }

  function receiptTurnRow(i, turn, ans) {
    var ok = !!(ans && ans.correct);
    var row = ce('div', 'rturn' + (ok ? ' is-ok' : ' is-bad'));
    row.id = 'receipt-turn-' + (i + 1);
    row.setAttribute('data-correct', ok ? '1' : '0');
    var mark = ce('span', 'rturn__mark', ok ? '✓' : '✗');
    mark.setAttribute('aria-hidden', 'true');
    row.appendChild(mark);
    row.appendChild(ce('span', 'rturn__label', turn.label));
    var body = ce('div', 'rturn__body');
    var picked = (ans && ans.pickedText) || '';
    var right = (ans && ans.correctText) || turn.answerText || '';
    var headTxt = ok ? ('내 선택: ' + picked) : ('내 선택: ' + picked + ' → 정답: ' + right);
    body.appendChild(ce('p', 'rturn__pick', headTxt));
    body.appendChild(ce('p', 'rturn__data', turn.brief(ok)));
    row.appendChild(body);
    return row;
  }

  function answerKeywords(cat, brand, profile) {
    var out = [];
    if (profile && profile.keywords && profile.keywords.length) {
      profile.keywords.forEach(function (k) { if (out.indexOf(k) === -1 && out.length < 3) out.push(k); });
    }
    if (out.length < 3 && profile && profile.sector) out.push(profile.sector);
    var ct = brand.co_top && brand.co_top.name ? brand.co_top.name : '';
    if (out.length < 3 && ct) out.push(ct);
    if (out.length < 3) out.push(cat.name);
    if (out.length < 3) out.push('이번 주 ' + brand.rank + '위');
    if (out.length < 3) out.push(fmt1(brand.score) + '점');
    if (out.length < 3) out.push(trendInfo(brand).word);
    return out.slice(0, 3);
  }
  function feedbackTips(cat, brand, p) {
    var tips = [];
    state.turns.forEach(function (turn, i) {
      var a = state.answers[i];
      if (!a || a.correct || !a.correctText) return;
      if (i === 0) tips.push('1턴 경쟁사 차별화 — 정답은 ‘' + a.correctText + '’. 실제 면접에서 자주 비교되는 경쟁사이니 1분 답변에 차별점을 넣어 보세요.');
      else if (i === 1) {
        if (p && p.q1) tips.push('2턴 핵심 사실 — 정답은 ‘' + a.correctText + '’. 핵심 사업 한 줄을 먼저 외워 두세요.');
        else tips.push('2턴 시장 관심도 — 정답은 ‘' + a.correctText + '’. 이번 주 순위·변동을 한 문장으로 말해 보세요.');
      } else {
        if (p && p.q4) tips.push('3턴 실전 답변 — 정답은 ‘' + a.correctText + '’. 답변을 소리 내어 1분 안에 말해 보세요.');
        else tips.push('3턴 면접 준비 — 정답은 ‘' + a.correctText + '’. 같은 카테고리에서 내 위치를 설명할 수 있어야 해요.');
      }
    });
    var tr = trendInfo(brand);
    tips.push('시장 관심도 한 줄: 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + tr.long + '.');
    tips.push('언급 지표 한 줄: AI ' + brand.ai_surfaces_total + '곳 중 ' + brand.ai_surfaces + '곳이 언급 (답변 ' + brand.mentions_total + '/' + brand.trials_total + '회).');
    if (p && p.summary) tips.push('핵심 사업 한 줄: ' + p.summary);
    return tips.slice(0, 4);
  }

  function renderResult() {
    clear(resultEl);
    var cat = state.cat, brand = state.brand, p = state.profile;
    var tr = trendInfo(brand);
    var rivals = coMentionsFor(cat, brand);
    var ins = dataInsight(cat, brand);
    var bias = biasInfo(brand);
    var qid = companyQueryId();
    var correct = state.correctCount;
    var pct = syncPctOf(correct);

    // ================= 1. 내 면접 패스 (v12 수험표) =================
    var rc = ce('section', 'receipt receipt--pass');
    rc.id = 'receipt-card';
    rc.setAttribute('aria-label', '내 면접 패스');

    var rcHead = ce('div', 'receipt__head');
    var rcTitleWrap = ce('div');
    rcTitleWrap.appendChild(ce('p', 'receipt__kicker', '면접 패스 · INTERVIEW PASS'));
    var h2 = ce('h2', 'receipt__co', brand.name);
    h2.id = 'result-company';
    rcTitleWrap.appendChild(h2);
    rcTitleWrap.appendChild(ce('p', 'receipt__meta',
      (p ? p.sector + ' · ' : '') + cat.name + ' · 측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version));
    rcHead.appendChild(rcTitleWrap);
    var rcNo = ce('p', 'receipt__no', serialNo());
    rcNo.id = 'result-serial';
    rcHead.appendChild(rcNo);
    rc.appendChild(rcHead);

    var rcScore = ce('div', 'receipt__score');
    var scoreMain = ce('div', 'receipt__sync');
    scoreMain.appendChild(ce('span', 'receipt__synclabel', '내 면접 준비도'));
    var syncBig = ce('p', 'receipt__syncval');
    syncBig.id = 'result-sync';
    syncBig.appendChild(ce('span', 'receipt__syncnum', pct + '%'));
    var syncTurns = ce('span', 'receipt__syncturns', correct + ' / ' + TOTAL_TURNS + ' 완료');
    syncTurns.id = 'result-turns';
    syncBig.appendChild(syncTurns);
    scoreMain.appendChild(syncBig);
    var cm = ce('p', 'receipt__comment', syncVerdict(correct));
    cm.id = 'result-comment';
    scoreMain.appendChild(cm);
    rcScore.appendChild(scoreMain);
    var stamp = ce('div', 'receipt__stamp' + (correct === 3 ? ' is-perfect' : ''), '');
    stamp.appendChild(ce('span', 'receipt__stamptop', correct === 3 ? 'ALL PASS' : 'PASS'));
    stamp.appendChild(ce('span', 'receipt__stampsub', correct + ' / ' + TOTAL_TURNS));
    stamp.setAttribute('aria-hidden', 'true');
    rcScore.appendChild(stamp);
    rc.appendChild(rcScore);

    var perf = ce('div', 'perf', '');
    perf.setAttribute('aria-hidden', 'true');
    rc.appendChild(perf);

    if (state.challenge) {
      var ch = state.challenge;
      var duelTxt;
      if (pct > ch.sync) duelTxt = '친구 ' + ch.sync + '% vs 나 ' + pct + '% — 내가 이겼어요!';
      else if (pct === ch.sync) duelTxt = '친구 ' + ch.sync + '% vs 나 ' + pct + '% — 동률이에요!';
      else duelTxt = '친구 ' + ch.sync + '% vs 나 ' + pct + '% — 친구가 앞서요. 다시 도전해 보세요!';
      var duel = ce('p', 'receipt__duel', '도전장 결과 · ' + duelTxt);
      duel.id = 'receipt-duel';
      rc.appendChild(duel);
    }

    // ---- v12 독자 계산 인사이트: 경쟁사 묶임 지수 + 4주 흐름 성향
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || null;
    var lockBox = ce('section', 'lockcard lockcard--' + lk.type);
    lockBox.id = 'lock-card';
    lockBox.setAttribute('data-lock-type', lk.type);
    lockBox.setAttribute('aria-label', '독자 계산 인사이트 — 경쟁사 묶임 지수와 4주 흐름 성향');
    var lockHead = ce('div', 'lockcard__head');
    lockHead.appendChild(ce('p', 'lockcard__kicker', '독자 계산 인사이트 · GenRank 4주 동반 언급 그래프'));
    var lbadge = ce('span', 'lockcard__badge lockcard__badge--' + lk.type, lk.typeLabel);
    lbadge.id = 'lock-type';
    lockHead.appendChild(lbadge);
    lockBox.appendChild(lockHead);
    if (lk.has) {
      var lrow = ce('div', 'lockcard__row');
      var lnum = ce('p', 'lockcard__num', lk.pctTxt + '%');
      lnum.id = 'lock-pct';
      lrow.appendChild(lnum);
      var lbody = ce('div', 'lockcard__body');
      lbody.appendChild(ce('p', 'lockcard__main', '‘' + lk.rivalName + '’와 함께 언급된 답변 비율'));
      var lform = ce('p', 'lockcard__formula', '함께 언급 ' + lk.shared + '답변 ÷ 합집합 ' + lk.union + '답변 (' + lk.self + ' + ' + lk.rival + ' − ' + lk.shared + ') = ' + lk.pctTxt + '% · 4주 창 ' + lk.windowFrom + '~' + lk.windowTo);
      lform.id = 'lock-formula';
      lbody.appendChild(lform);
      if (lk.median !== null) {
        var lmed = ce('p', 'lockcard__median', '카테고리 중앙값 ' + lk.median.toFixed(1) + '% 대비 ' + (lk.delta >= 0 ? '+' : '') + lk.delta.toFixed(1) + '%p · 이 주제 ' + lk.n + '곳 중 ' + (lk.tied ? '공동 ' : '') + lk.rank + '위');
        lmed.id = 'lock-median';
        lbody.appendChild(lmed);
      }
      lrow.appendChild(lbody);
      lockBox.appendChild(lrow);
      var ladv = ce('p', 'lockcard__advice', lk.advice);
      ladv.id = 'lock-advice';
      lockBox.appendChild(ladv);
    } else {
      var lmain = ce('p', 'lockcard__main', '이번 주 동반 언급 1위 기록이 없어 4주 동반 언급 그래프 지수를 계산할 수 없어요.');
      lmain.id = 'lock-formula';
      lockBox.appendChild(lmain);
      lockBox.appendChild(ce('p', 'lockcard__advice', lk.advice));
    }
    if (mom && mom.change_pct !== null && mom.change_pct !== undefined) {
      var mrow = ce('div', 'lockcard__momentum');
      mrow.id = 'momentum-line';
      mrow.appendChild(ce('span', 'lockcard__momchip', mom.label));
      mrow.appendChild(ce('span', 'lockcard__momtxt', '4주 흐름 · 점수 변화 ' + (mom.change_pct >= 0 ? '+' : '') + mom.change_pct + '% · 변동폭 ' + mom.range_pct + '% (' + mom.points + '개 측정 주)'));
      lockBox.appendChild(mrow);
    }
    rc.appendChild(lockBox);

    // ---- v13 포지션 매트릭스: 2축 시각 인사이트 (경쟁사 묶임 × 4주 흐름)
    var pmBox = ce('section', 'pmcard');
    pmBox.id = 'position-matrix';
    pmBox.setAttribute('aria-label', '포지션 매트릭스 — 경쟁사 묶임과 4주 흐름 2축 인사이트');
    pmBox.appendChild(ce('p', 'pmcard__kicker', '포지션 매트릭스 · 독자 계산 2축 인사이트'));
    var pmWrap = ce('div', 'pmwrap');
    pmWrap.appendChild(positionMatrixSvg(cat, brand));
    pmBox.appendChild(pmWrap);
    var pmMedTxt = (lk.median !== null && lk.median !== undefined) ? lk.median.toFixed(1) + '%' : '—';
    var pmRmedVal = (cat.momentum_stats && typeof cat.momentum_stats.range_median === 'number') ? cat.momentum_stats.range_median : null;
    var pmRmedTxt = pmRmedVal !== null ? pmRmedVal.toFixed(1) + '%' : '—';
    pmBox.appendChild(ce('p', 'pmcard__note', '가로축 = 경쟁사 묶임 지수(0~100%) · 세로축 = 4주 변동폭 · ○ = 같은 주제 중앙값(묶임 ' + pmMedTxt + ' · 변동폭 ' + pmRmedTxt + ')'));
    rc.appendChild(pmBox);

    // ---- v13 면접 D-day 복습 4단계 + 한 번에 .ics
    var mBox = ce('section', 'milesbox');
    mBox.id = 'result-miles-box';
    mBox.appendChild(ce('p', 'milesbox__kicker', '면접 D-day 복습 4단계'));
    mBox.appendChild(milestonesDom(chosenExamDate(), 'result'));
    var mCta = ce('div', 'miles__cta');
    var mBtn = ce('button', 'btn btn--sm btn--primary', '3단계 복습 일정 한 번에 .ics');
    mBtn.type = 'button'; mBtn.id = 'btn-ics-milestones';
    mBtn.setAttribute('aria-label', 'D-7, D-3, D-1 복습과 당일 일정을 .ics 캘린더에 한 번에 저장');
    mBtn.addEventListener('click', function () {
      try {
        var builtM = buildMilestonesIcs(cat, brand, chosenExamDate());
        downloadTextFile(builtM.filename, builtM.text, 'text/calendar;charset=utf-8');
        setActionMsg('면접 D-day 복습 4단계 .ics를 저장했어요 (' + builtM.exam + ' 기준 · D-7 · D-3 · D-1 · 당일 · 4개 일정).', 'ok');
        toast('복습 4단계 .ics 저장됨');
      } catch (e) {
        setActionMsg('캘린더 파일을 만들지 못했어요. (' + (e && e.message ? e.message : '오류') + ')', 'warn');
      }
    });
    mCta.appendChild(mBtn);
    mCta.appendChild(ce('span', 'miles__hint', 'D-7 경쟁사 차별화 · D-3 답변 조립기 다듬기 · D-1 50문제+ 취약 복습 · 당일 A4 1장 — 캘린더에 4개 일정으로 들어가요'));
    mBox.appendChild(mCta);
    rc.appendChild(mBox);

    var turnsWrap = ce('div', 'receipt__turns');
    turnsWrap.id = 'receipt-turns';
    state.turns.forEach(function (turn, i) {
      turnsWrap.appendChild(receiptTurnRow(i, turn, state.answers[i]));
    });
    rc.appendChild(turnsWrap);

    // ---- v12: 1분 답변 조립기 (interactive 3-chip → 3-sentence draft)
    var abHost = buildAnswerBuilder(cat, brand, p);
    rc.appendChild(abHost);

    var kwBlock = ce('div', 'receipt__row');
    kwBlock.id = 'receipt-keywords';
    kwBlock.appendChild(ce('p', 'receipt__rowlabel', '1분 답변 핵심 키워드 3개'));
    var kwChips = ce('div', 'chips receipt__chips');
    kwChips.id = 'receipt-keywords-list';
    answerKeywords(cat, brand, p).forEach(function (k) { kwChips.appendChild(ce('span', 'chip', k)); });
    kwBlock.appendChild(kwChips);
    rc.appendChild(kwBlock);

    var rivalBlock = ce('div', 'receipt__row');
    rivalBlock.id = 'receipt-rival';
    rivalBlock.appendChild(ce('p', 'receipt__rowlabel', '경쟁사 차별화 메모 — GenRank 실측'));
    var rivalTxt;
    if (ins.peer && ins.relation === 'co') {
      rivalTxt = '실제 면접에서 자주 함께 비교되는 경쟁사는 ' + ins.peer.name + '입니다 (동반 언급 답변 ' + ins.answers + '건). 이 회사와 차별점을 1분 답변에 넣어 보세요.';
    } else if (ins.peer) {
      rivalTxt = '이번 주 뚜렷한 동반 언급 경쟁사는 없지만, 같은 카테고리 순위 이웃은 ' + ins.peer.name + '(' + ins.peer.rank + '위)입니다. 이 회사와 차별점을 1분 답변에 넣어 보세요.';
    } else {
      rivalTxt = '이번 주 뚜렷한 동반 언급 경쟁사가 없어요. 핵심 사업 중심으로 차별점을 정리해 보세요.';
    }
    rivalBlock.appendChild(ce('p', 'receipt__rowbody', rivalTxt));
    if (ins.peer && ins.relation === 'co' && brand.co_top) {
      rivalBlock.appendChild(ce('p', 'receipt__rowsub',
        '동반 언급 답변 ' + ins.answers + '건 · surfaces ' + brand.co_top.surfaces + ' · questions ' + brand.co_top.questions +
        ' · 점수 차 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) ' + (ins.gap >= 0 ? '앞섬' : '뒤짐')));
    }
    if (p && p.q4 && p.q4.explain) {
      var rtip = ce('p', 'receipt__rowtip', '면접 답변 포인트: ' + p.q4.explain);
      rtip.id = 'receipt-rival-tip';
      rivalBlock.appendChild(rtip);
    }
    var rlinkP = ce('p', 'receipt__rowlink');
    var rLink = ce('a', null, 'GenRank 원본 ↗');
    rLink.id = 'receipt-rival-link';
    rLink.href = brand.gr_url; rLink.target = '_blank'; rLink.rel = 'noopener';
    rlinkP.appendChild(rLink);
    rlinkP.appendChild(document.createTextNode(' · 측정 주 ' + cat.week_start + ' · 출처: GenRank.com'));
    rivalBlock.appendChild(rlinkP);
    rc.appendChild(rivalBlock);

    var tipsBlock = ce('div', 'receipt__row');
    tipsBlock.id = 'receipt-tips';
    tipsBlock.appendChild(ce('p', 'receipt__rowlabel', '보완 포인트'));
    var tipsList = ce('ul', 'tipslist');
    feedbackTips(cat, brand, p).forEach(function (t) { tipsList.appendChild(ce('li', 'tipslist__item', t)); });
    tipsBlock.appendChild(tipsList);
    rc.appendChild(tipsBlock);

    // Top 3-cell GenRank 실측 요약 (v9에서 이어받은 3칸)
    var sum = ce('section', 'summary3');
    sum.id = 'result-summary';
    sum.setAttribute('aria-label', '이 회사에서 확인한 GenRank 실측 요약');
    var sumHead = ce('div', 'summary3__head');
    sumHead.appendChild(ce('p', 'summary3__title', '이 회사에서 확인한 GenRank 실측 요약'));
    sumHead.appendChild(ce('span', 'block__tag', 'GenRank 실측 · 측정 주 ' + cat.week_start));
    sum.appendChild(sumHead);
    var sumGrid = ce('div', 'summary3__grid');

    var sm1 = ce('div', 'sumcell');
    sm1.id = 'summary-rank';
    sm1.appendChild(ce('p', 'sumcell__label', '이번 주 순위·점수'));
    sm1.appendChild(ce('p', 'sumcell__main', brand.rank + '위 · ' + fmt1(brand.score) + '점'));
    sm1.appendChild(ce('p', 'sumcell__sub', surfsText(brand)));
    sumGrid.appendChild(sm1);

    var sm2 = ce('div', 'sumcell');
    sm2.id = 'summary-rival';
    sm2.appendChild(ce('p', 'sumcell__label', '1위 경쟁사 · 동반 언급'));
    if (ins.peer && ins.relation === 'co') {
      sm2.appendChild(ce('p', 'sumcell__main', ins.peer.name));
      sm2.appendChild(ce('p', 'sumcell__sub', '답변 ' + ins.answers + '개에서 함께 언급'));
    } else if (ins.peer) {
      sm2.appendChild(ce('p', 'sumcell__main', ins.peer.name));
      sm2.appendChild(ce('p', 'sumcell__sub', '동반 언급 없음 · 순위 이웃과 ' + ins.gapAbs + '점 차'));
    } else {
      sm2.appendChild(ce('p', 'sumcell__main', '—'));
      sm2.appendChild(ce('p', 'sumcell__sub', '뚜렷한 동반 언급 상대 없음'));
    }
    sumGrid.appendChild(sm2);

    var sm3 = ce('div', 'sumcell');
    sm3.id = 'summary-delta';
    sm3.appendChild(ce('p', 'sumcell__label', '지난주 대비 변동'));
    var sdCls = (ins.sd && ins.sd.delta > 0.05) ? ' is-up' : (ins.sd && ins.sd.delta < -0.05) ? ' is-down' : '';
    sm3.appendChild(ce('p', 'sumcell__main' + sdCls, ins.sd ? sdText(ins.sd) : '—'));
    sm3.appendChild(ce('p', 'sumcell__sub', tr.short));
    sumGrid.appendChild(sm3);
    sum.appendChild(sumGrid);
    rc.appendChild(sum);

    // ---- receipt action bar
    var acts = ce('div', 'receipt__actions');
    acts.id = 'receipt-actions';
    var bChallenge = ce('button', 'btn btn--primary', '친구에게 도전장 보내기');
    bChallenge.type = 'button'; bChallenge.id = 'btn-challenge';
    var bPng = ce('button', 'btn btn--primary', '면접 패스 PNG 저장');
    bPng.type = 'button'; bPng.id = 'btn-png';
    acts.appendChild(bChallenge);
    acts.appendChild(bPng);
    var acts2 = ce('div', 'receipt__actions receipt__actions--sub');
    acts2.id = 'receipt-actions-sub';
    var bIcs = ce('button', 'btn btn--sm', '면접 복습 일정 .ics');
    bIcs.type = 'button'; bIcs.id = 'btn-ics';
    bIcs.setAttribute('aria-label', '면접 D-day 복습 일정을 .ics 캘린더 파일로 저장');
    var bCopySheet = ce('button', 'btn btn--sm', '치트시트 복사');
    bCopySheet.type = 'button'; bCopySheet.id = 'btn-copy-cheatsheet';
    var bPrint = ce('button', 'btn btn--sm', 'A4 1장 치트시트 인쇄');
    bPrint.type = 'button'; bPrint.id = 'btn-print-cheatsheet';
    acts2.appendChild(bIcs); acts2.appendChild(bCopySheet); acts2.appendChild(bPrint);
    var wrongNow = state.wrongTurns.filter(function (w) { return !!store.wrong[w.seedId]; }).length;
    var bReview = ce('button', 'btn btn--sm' + (wrongNow > 0 ? ' btn--primary' : ' btn--ghost'), wrongNow > 0 ? '틀린 턴 ' + wrongNow + '개 다시 보기 →' : '틀린 턴 없음');
    bReview.type = 'button'; bReview.id = 'btn-review-wrong';
    if (wrongNow <= 0) bReview.disabled = true;
    bReview.addEventListener('click', function () {
      var entries = wrongEntriesFromCurrent();
      if (entries.length) beginReview(entries);
    });
    var bOther = ce('button', 'btn btn--sm', '다음 회사 3분 훈련 보기');
    bOther.type = 'button'; bOther.id = 'btn-other';
    var bAgain = ce('button', 'btn btn--sm btn--ghost', '다시 훈련 보기');
    bAgain.type = 'button'; bAgain.id = 'btn-again';
    var bDrill = ce('button', 'btn btn--sm', '선택형 심화 50문제+ → 최종 피드백');
    bDrill.type = 'button'; bDrill.id = 'btn-drill';
    bDrill.addEventListener('click', function () { startDrill(cat, brand, { returnTo: 'result' }); });
    acts2.appendChild(bReview); acts2.appendChild(bOther); acts2.appendChild(bAgain); acts2.appendChild(bDrill);
    rc.appendChild(acts);
    rc.appendChild(acts2);
    var msg = ce('p', 'result__msg', '');
    msg.id = 'result-msg';
    msg.setAttribute('aria-live', 'polite');
    rc.appendChild(msg);

    var linkP = ce('p', 'result__link');
    var link = ce('a', null, 'GenRank에서 ‘' + brand.name + '’ 원본 보기 ↗');
    link.id = 'result-gr-link';
    link.href = brand.gr_url; link.target = '_blank'; link.rel = 'noopener';
    linkP.appendChild(link);
    var brandHref = (PAGE && PAGE.brandPages && PAGE.brandPages[brand.id]) || '';
    if (brandHref) {
      linkP.appendChild(ce('span', 'result__linksep', ' · '));
      var pageLink = ce('a', null, '‘' + brand.name + '’ 전용 페이지 (이번 주 실측 요약) →');
      pageLink.id = 'result-brand-page';
      pageLink.href = brandHref;
      linkP.appendChild(pageLink);
    }
    rc.appendChild(linkP);
    resultEl.appendChild(rc);

    function setResultMsg(text, warn) {
      var el = $('#result-msg');
      if (!el) return;
      el.textContent = text || '';
      el.className = 'result__msg' + (warn ? ' is-warn' : '');
    }

    bChallenge.addEventListener('click', function () { copyChallenge(pct, correct); });
    bPng.addEventListener('click', function () { savePng(); });
    bOther.addEventListener('click', goHome);
    bAgain.addEventListener('click', function () { startInterview(state.cat, state.brand); });

    // ================= 2. 이 회사 훈련 근거 — 면접 포인트 =================
    var bIns = blockEl('이 회사 훈련 근거 — 면접 포인트', 'GenRank 실측');
    bIns.id = 'block-insight';
    var lineP = ce('p', 'insight__line', ins.line);
    lineP.id = 'insight-line';
    bIns.appendChild(lineP);

    var bars = ce('div', 'cmpbars');
    bars.id = 'insight-bars';
    ins.rows.slice(0, 3).forEach(function (r) {
      var row = ce('div', 'cmpbar' + (r.self ? ' is-self' : ''));
      row.setAttribute('data-score', fmt1(r.score));
      row.appendChild(ce('span', 'cmpbar__name', r.name + (r.self ? ' (내 지원)' : '')));
      var track = ce('span', 'cmpbar__track');
      var fl = ce('span', 'cmpbar__fill');
      fl.style.width = r.width + '%';
      track.appendChild(fl);
      row.appendChild(track);
      row.appendChild(ce('span', 'cmpbar__val', fmt1(r.score) + '점'));
      bars.appendChild(row);
    });
    bIns.appendChild(bars);

    var sp = ins.aiSpread, t4 = ins.trend4;
    if (sp || t4) {
      var cross = ce('div', 'crossgrid');
      cross.id = 'insight-cross';
      if (sp) {
        var cAi = ce('div', 'crosscard');
        cAi.id = 'insight-ai-spread';
        cAi.appendChild(ce('p', 'crosscard__label', 'AI ' + sp.total + '곳 언급 분포'));
        var aiMain = sp.spread === 0
          ? 'AI ' + sp.total + '곳 모두 ' + sp.max.mentions + '회 언급 (차이 0건)'
          : 'AI ' + sp.total + '곳 중 ' + sp.active + '곳은 적극 언급, ' + sp.low + '곳은 상대적으로 낮음 (격차 ' + sp.spread + '건)';
        var aiLine = ce('p', 'crosscard__main', aiMain);
        aiLine.id = 'ai-spread-line';
        cAi.appendChild(aiLine);
        var aiDetail = sp.spread === 0
          ? 'AI별 언급 횟수가 같아 차이가 없어요.'
          : '가장 많이 ' + sp.max.label + ' ' + sp.max.mentions + '회 · 가장 적게 ' + sp.min.label + ' ' + sp.min.mentions + '회';
        var aiSub = ce('p', 'crosscard__sub', aiDetail);
        aiSub.id = 'ai-spread-detail';
        cAi.appendChild(aiSub);
        cross.appendChild(cAi);
      }
      if (t4) {
        var cTr = ce('div', 'crosscard');
        cTr.id = 'insight-trend4';
        cTr.appendChild(ce('p', 'crosscard__label', '최근 4주 점수 추세'));
        var trMain = ce('p', 'crosscard__main');
        trMain.appendChild(ce('span', null, fmt1(t4.first.score) + ' → ' + fmt1(t4.last.score)));
        trMain.appendChild(ce('span', 'spark__delta' + (t4.delta > 0.05 ? ' is-up' : t4.delta < -0.05 ? ' is-down' : ''), ' · ' + delta4Text(t4.delta)));
        cTr.appendChild(trMain);
        var sparkWrap = ce('div', 'spark');
        sparkWrap.id = 'insight-spark';
        sparkWrap.appendChild(sparkSvg(t4.points));
        cTr.appendChild(sparkWrap);
        var weeks = ce('div', 'spark__weeks');
        weeks.id = 'spark-weeks';
        t4.points.forEach(function (pt) { weeks.appendChild(ce('span', null, mmdd(pt.week_start))); });
        cTr.appendChild(weeks);
        cross.appendChild(cTr);
      }
      bIns.appendChild(cross);
    }
    var ev = ce('div', 'insight__ev');
    ev.id = 'insight-evidence';
    var sdChip = ce('span', 'evchip');
    sdChip.id = 'insight-wow';
    sdChip.appendChild(document.createTextNode('지난주 대비 '));
    sdChip.appendChild(ce('b', null, ins.sd ? sdText(ins.sd) : '—'));
    ev.appendChild(sdChip);
    ev.appendChild(ce('span', 'evchip', '이번 주 ' + brand.rank + '위 · ' + tr.word));
    if (ins.peer) {
      if (ins.relation === 'co') ev.appendChild(ce('span', 'evchip', '‘' + ins.peer.name + '’ 답변 ' + ins.answers + '개 동반 언급'));
      else ev.appendChild(ce('span', 'evchip', '순위 이웃 ' + qj(ins.peer.name, '과', '와') + ' ' + ins.gapAbs + '점 차'));
      ev.appendChild(ce('span', 'evchip', 'AI ' + ins.both.total + '곳 중 ' + ins.both.both + '곳이 두 회사 모두 언급'));
    }
    bIns.appendChild(ev);
    bIns.appendChild(ce('p', 'insight__sub',
      'GenRank.com API v2 실측(측정 주 ' + cat.week_start + ')에서 자동 계산 · 기준: 점수(score), 동반 언급 답변 수, AI 6곳별 언급 횟수, 최근 4주 점수 추세 · 새 API 호출 없음'));
    resultEl.appendChild(bIns);

    // ================= 3. 핵심 사업·키워드 =================
    if (p) {
      var b1 = blockEl('핵심 사업·키워드', '공개 정보 기반');
      b1.id = 'block-core';
      b1.appendChild(ce('p', 'block__body', p.summary));
      var chips = ce('div', 'chips');
      (p.keywords || []).forEach(function (k) { chips.appendChild(ce('span', 'chip', k)); });
      chips.appendChild(ce('span', 'chip chip--ghost', p.sector));
      b1.appendChild(chips);
      resultEl.appendChild(b1);
    } else {
      var b1g = blockEl('GenRank 실측 요약', 'GenRank.com API 실측');
      b1g.id = 'block-core';
      var topSurf = brand.top_surface ? brand.top_surface.label + ' ' + brand.top_surface.mentions + '회' : '—';
      b1g.appendChild(ce('p', 'block__body',
        '이번 주 ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total +
        '회 · 가장 많이 언급한 AI는 ' + topSurf + '.'));
      var gchips = ce('div', 'chips');
      gchips.appendChild(ce('span', 'chip', '이번 주 ' + brand.rank + '위'));
      gchips.appendChild(ce('span', 'chip', fmt1(brand.score) + '점'));
      gchips.appendChild(ce('span', 'chip', tr.word));
      gchips.appendChild(ce('span', 'chip chip--ghost', cat.name));
      b1g.appendChild(gchips);
      resultEl.appendChild(b1g);
    }

    // ================= 4. 경쟁사 + AI 언급 현황 =================
    var grid = ce('div', 'result__grid');
    var b2 = blockEl('함께 언급되는 경쟁사', 'GenRank 실측');
    b2.id = 'block-rivals';
    if (rivals.length) {
      rivals.forEach(function (r) {
        var row = ce('p', 'rival-row');
        row.appendChild(ce('b', null, r.name));
        row.appendChild(ce('span', null, '답변 ' + r.answers + '개에서 함께 언급'));
        b2.appendChild(row);
      });
    } else {
      showEmptyRivalsBlock(b2);
    }
    grid.appendChild(b2);

    var b3 = blockEl('이번 주 GenRank 언급 현황', 'GenRank 실측');
    b3.id = 'block-ai';
    var stat = ce('p', 'statline');
    stat.appendChild(ce('b', 'statline__rank', brand.rank + '위'));
    stat.appendChild(ce('span', 'statline__score', fmt1(brand.score) + '점'));
    stat.appendChild(ce('span', 'trend trend--' + tr.kind, tr.word));
    b3.appendChild(stat);
    b3.appendChild(ce('p', 'block__sub',
      tr.long + ' · ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회'));
    grid.appendChild(b3);
    resultEl.appendChild(grid);

    // ================= 5. 내 면접 준비함 (save + D-day + checklist + memo) =================
    var bPrep = blockEl('내 면접 준비함', '이 브라우저에만 저장');
    bPrep.id = 'block-prep';
    var prep = store.prep[qid] || null;
    var bSave = ce('button', 'btn btn--sm' + (prep ? '' : ' btn--primary'), prep ? '내 준비함에 저장됨 ✓' : '내 준비함에 저장');
    bSave.type = 'button'; bSave.id = 'btn-save-prep';
    var pstat = ce('span', 'prep__status' + (prep ? ' is-saved' : ''),
      prep ? '저장됨 — 첫 화면 상단에서 이어서 볼 수 있어요.' : '저장하면 첫 화면 상단에서 이어서 볼 수 있어요.');
    pstat.id = 'prep-status';
    function ensurePrep() {
      if (!store.prep[qid]) {
        store.prep[qid] = {
          qid: qid, catKey: cat.key, brandId: brand.id, brandName: brand.name,
          savedAt: Date.now(), examDate: '', checklist: { core: false, rival: false, answer: false }
        };
      }
      return store.prep[qid];
    }
    function markSaved() {
      bSave.textContent = '내 준비함에 저장됨 ✓';
      bSave.classList.remove('btn--primary');
      pstat.textContent = '저장됨 — 첫 화면 상단에서 이어서 볼 수 있어요.';
      pstat.classList.add('is-saved');
    }
    var rowSave = ce('div', 'prep__row');
    rowSave.appendChild(bSave);
    rowSave.appendChild(pstat);
    bPrep.appendChild(rowSave);

    var rowDate = ce('div', 'prep__row');
    var dateLab = ce('label', 'prep__datelab', '면접 날짜');
    dateLab.setAttribute('for', 'prep-date');
    var dateInput = ce('input', 'prep__date');
    dateInput.type = 'date'; dateInput.id = 'prep-date';
    dateInput.value = (store.prep[qid] && store.prep[qid].examDate) || '';
    var dEl = ce('span', 'dday');
    dEl.id = 'prep-dday';
    function paintDday() {
      var dd = ddayInfo(dateInput.value);
      dEl.className = 'dday ' + (dd.diff === null ? 'dday--none' : dd.cls);
      dEl.textContent = dd.diff === null ? '날짜를 넣으면 D-day를 계산해요' : dd.label;
    }
    paintDday();
    function saveDate() {
      var pr = ensurePrep();
      pr.examDate = dateInput.value || '';
      if (STORE_OK) {
        if (!store.activity) store.activity = { days: {}, lastPct: null, lastAt: null, examDate: '' };
        store.activity.examDate = pr.examDate;
        markActivityDay();
      }
      var ok = persist();
      paintDday();
      markSaved();
      renderPrepHub();
      if (ok && pr.examDate) toast('면접 날짜를 저장했어요');
      else if (!ok) { pstat.textContent = '저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).'; pstat.classList.remove('is-saved'); }
    }
    dateInput.addEventListener('change', saveDate);
    dateInput.addEventListener('input', saveDate);
    rowDate.appendChild(dateLab);
    rowDate.appendChild(dateInput);
    rowDate.appendChild(dEl);
    bPrep.appendChild(rowDate);

    var cl = ce('div', 'prep__checklist');
    cl.id = 'prep-checklist';
    CHECKLIST.forEach(function (c) {
      var lab = ce('label', 'prep__check');
      var inp = ce('input');
      inp.type = 'checkbox';
      inp.id = 'prep-chk-' + c.key;
      inp.checked = !!(store.prep[qid] && store.prep[qid].checklist && store.prep[qid].checklist[c.key]);
      lab.appendChild(inp);
      lab.appendChild(ce('span', null, c.label));
      if (inp.checked) lab.classList.add('is-done');
      inp.addEventListener('change', function () {
        var pr = ensurePrep();
        if (!pr.checklist) pr.checklist = {};
        pr.checklist[c.key] = inp.checked;
        var ok = persist();
        lab.classList.toggle('is-done', inp.checked);
        paintProgress();
        markSaved();
        renderPrepHub();
        if (ok) toast(inp.checked ? c.label + ' 체크 완료' : c.label + ' 체크 해제');
        else { pstat.textContent = '저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).'; pstat.classList.remove('is-saved'); }
      });
      cl.appendChild(lab);
    });
    bPrep.appendChild(cl);
    var progEl = ce('p', 'prep__status', '');
    progEl.id = 'prep-progress';
    function paintProgress() {
      var done = CHECKLIST.filter(function (c) {
        return store.prep[qid] && store.prep[qid].checklist && store.prep[qid].checklist[c.key];
      }).length;
      progEl.textContent = '면접 준비 체크 ' + done + ' / ' + CHECKLIST.length + (done === CHECKLIST.length ? ' — 준비 완료!' : '');
    }
    paintProgress();
    bPrep.appendChild(progEl);

    var prev = state.prevAttempt;
    var prevTxt;
    if (prev) {
      var prevPct = (typeof prev.syncPct === 'number') ? prev.syncPct : (typeof prev.quizScore === 'number' ? Math.round(prev.quizScore / 4 * 100) : null);
      var diff = pct - prevPct;
      var cmp = diff === 0 ? '준비도 같음' : (diff > 0 ? '+' + diff + '%p' : diff + '%p');
      var rankChg = prev.rank === brand.rank ? (prev.rank + '위 유지') : (prev.rank + '위→' + brand.rank + '위 ' + (brand.rank < prev.rank ? '상승' : '하락'));
      var scChg = Math.abs(brand.score - prev.score) < 0.05 ? ('점수 유지 ' + fmt1(brand.score)) : ('점수 ' + fmt1(prev.score) + '→' + fmt1(brand.score));
      prevTxt = '지난 도전(측정 주 ' + prev.weekStart + '): 준비도 ' + prevPct + '% → 이번: ' + pct + '% (' + cmp + ') · ' + rankChg + ' · ' + scChg +
        (prev.weekStart !== SNAP.weekStart ? ' · 스냅샷 측정 주 ' + prev.weekStart + ' → ' + SNAP.weekStart : '');
    } else if (state.restored) {
      prevTxt = '저장된 결과를 다시 보고 있어요. 훈련을 다시 보면 변화가 여기에 쌓여요.';
    } else {
      prevTxt = '첫 도전 기록이에요. 이 결과가 이 브라우저에 저장돼 다음 도전 때 준비도·순위·점수 변화를 비교해 보여 줘요.';
    }
    var prevEl = ce('p', 'prep__prev', prevTxt);
    prevEl.id = 'prep-prev';
    bPrep.appendChild(prevEl);

    bSave.addEventListener('click', function () {
      ensurePrep();
      var ok = persist();
      if (ok) {
        markSaved();
        renderPrepHub();
        toast('내 면접 준비함에 저장했어요');
      } else {
        pstat.textContent = '저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).';
        pstat.classList.remove('is-saved');
      }
    });

    // ================= 6. 바로 이어서 할 일 + 1줄 메모 =================
    var bNext = blockEl('바로 이어서 할 일', '3가지');
    bNext.id = 'block-next';
    var nextList = ce('div', 'nextlist');
    var n1 = ce('div', 'nextitem' + (wrongNow === 0 ? ' nextitem--go' : ''));
    n1.id = 'next-wrong';
    n1.appendChild(ce('p', 'nextitem__title', '① 틀린 턴만 바로 다시 보기'));
    if (wrongNow > 0) {
      var bWrong = ce('button', 'btn btn--sm btn--primary', '틀린 턴 ' + wrongNow + '개 다시 보기 →');
      bWrong.type = 'button'; bWrong.id = 'btn-review-wrong-2';
      bWrong.addEventListener('click', function () {
        var entries = wrongEntriesFromCurrent();
        if (entries.length) beginReview(entries);
      });
      n1.appendChild(bWrong);
    } else {
      var emptyNote = ce('p', 'nextitem__note', '이번에 틀린 턴이 없어요. 바로 경쟁사 1턴으로 이동해 보세요 ↓');
      emptyNote.id = 'next-wrong-empty';
      n1.appendChild(emptyNote);
    }
    nextList.appendChild(n1);

    var challengeList = rivalChallengeList(cat, brand, rivals);
    var n2 = ce('div', 'nextitem' + (wrongNow === 0 ? ' nextitem--go' : ''));
    n2.id = 'next-rival';
    var t2 = ce('p', 'nextitem__title', '② 경쟁사 1턴에 바로 도전하기');
    t2.appendChild(ce('span', 'block__tag', rivals.length ? 'GenRank 실측 동반 언급' : 'GenRank 실측 순위 이웃'));
    n2.appendChild(t2);
    var btns2 = ce('div', 'nextitem__btns');
    challengeList.forEach(function (ch, i) {
      var isPrimary = wrongNow === 0 && i === 0;
      var label = (isPrimary ? '1턴 도전: ' : '') + ch.brand.name + ' 면접 →';
      var btn = ce('button', 'btn btn--sm rival-challenge' + (isPrimary ? ' btn--primary' : ''), label);
      btn.type = 'button';
      btn.id = 'btn-rival-' + i;
      btn.setAttribute('data-brand-id', ch.brand.id);
      btn.setAttribute('data-brand-slug', ch.brand.slug);
      btn.addEventListener('click', function () { startInterview(cat, ch.brand); });
      btns2.appendChild(btn);
    });
    n2.appendChild(btns2);
    nextList.appendChild(n2);

    var n3 = ce('div', 'nextitem');
    n3.id = 'next-memo';
    n3.appendChild(ce('p', 'nextitem__title', '③ 나만의 1줄 면접 답변 메모'));
    var ta = ce('textarea');
    ta.id = 'prep-note';
    ta.maxLength = 200;
    ta.rows = 2;
    ta.placeholder = '예: D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점을 답한다';
    ta.setAttribute('aria-label', '나만의 1줄 면접 답변 메모');
    var savedNote = (store.notes[qid] && store.notes[qid].text) || '';
    ta.value = savedNote;
    var nstat = ce('p', 'note-status', savedNote ? '저장됨 ✓ (이 브라우저에 유지)' : '입력하면 이 브라우저에 자동 저장돼요.');
    nstat.id = 'note-status';
    if (savedNote) nstat.classList.add('is-saved');
    var noteTimer = null;
    ta.addEventListener('input', function () {
      clearTimeout(noteTimer);
      noteTimer = setTimeout(function () {
        var val = ta.value.slice(0, 200);
        var text = val.trim();
        syncSheetMemo(text);
        if (text) store.notes[qid] = { text: val, at: Date.now() };
        else if (store.notes[qid]) delete store.notes[qid];
        var ok = persist();
        if (ok) {
          if (text) { nstat.textContent = '저장됨 ✓ ' + hhmm(); nstat.classList.add('is-saved'); toast('메모 저장됨'); }
          else { nstat.textContent = '메모를 비웠어요.'; nstat.classList.remove('is-saved'); }
        } else { nstat.textContent = '저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).'; nstat.classList.remove('is-saved'); }
      }, 240);
    });
    n3.appendChild(ta);
    n3.appendChild(nstat);
    nextList.appendChild(n3);
    bNext.appendChild(nextList);
    resultEl.appendChild(bPrep);
    resultEl.appendChild(bNext);

    // ================= 7. 면접 전날 실전 액션 (치트시트 · 인쇄) =================
    var m8 = cheatsheetModel();
    var bAct = blockEl('면접 전날 1장 치트시트', '.ics · 복사 · 1장 인쇄');
    bAct.id = 'block-action';
    var actNote = ce('p', 'action__note', examNoteText(m8));
    actNote.id = 'action-note';
    bAct.appendChild(actNote);
    bAct.appendChild(buildCheatsheetNode(m8));
    var actMsg = ce('p', 'action__msg', '');
    actMsg.id = 'action-msg';
    actMsg.setAttribute('aria-live', 'polite');
    bAct.appendChild(actMsg);
    resultEl.appendChild(bAct);

    function setActionMsg(text, kind) {
      var el = $('#action-msg');
      if (!el) return;
      el.textContent = text || '';
      el.className = 'action__msg' + (kind === 'ok' ? ' is-ok' : kind === 'warn' ? ' is-warn' : '');
    }
    function refreshRehearsal() {
      var m = cheatsheetModel();
      var an = $('#action-note');
      if (an) an.textContent = examNoteText(m);
      var cf = $('#cheatsheet-foot');
      if (cf) cf.textContent = '면접 날짜 ' + m.exam + ' (' + m.dday.label + ') · ' + m.url + ' · 출처: GenRank.com';
      var pf = $('#print-sheet-foot');
      if (pf) pf.textContent = '면접 날짜 ' + m.exam + ' (' + m.dday.label + ') · ' + m.url + ' · 출처: GenRank.com · 핵심 사업·연습 질문은 공개 정보 기반 참고용';
      var rm = $('#result-miles');
      if (rm && rm.parentNode) rm.parentNode.replaceChild(milestonesDom(m.exam, 'result'), rm);
    }
    dateInput.addEventListener('change', refreshRehearsal);
    dateInput.addEventListener('input', refreshRehearsal);

    bIcs.addEventListener('click', function () {
      try {
        var built = buildIcsText(cat, brand);
        var filename = 'interview-review_' + qid + '_' + built.exam + '.ics';
        var blob = new Blob([built.text], { type: 'text/calendar;charset=utf-8' });
        var dlUrl = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = dlUrl; a.download = filename;
        document.body.appendChild(a); a.click(); document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(dlUrl); }, 2000);
        setActionMsg('면접 복습 일정 .ics를 저장했어요 (' + built.exam + ' 07:30 KST · [면접 패스] ' + brand.name + ' 3분 훈련).', 'ok');
        toast('복습 일정 .ics 저장됨');
      } catch (e) {
        setActionMsg('캘린더 파일을 만들지 못했어요. (' + (e && e.message ? e.message : '오류') + ')', 'warn');
      }
    });
    bCopySheet.addEventListener('click', function () {
      var txt = cheatsheetText();
      copyText(txt, function () {
        setActionMsg('치트시트를 복사했어요 (' + txt.split('\n').length + '줄).', 'ok');
        toast('치트시트 복사됨');
      }, function () {
        setActionMsg('복사하지 못했어요. 1장 인쇄하기로 출력하거나 길게 눌러 복사해 주세요.', 'warn');
      });
    });
    bPrint.addEventListener('click', function () {
      refreshRehearsal();
      setActionMsg('A4 흑백 1장 치트시트만 인쇄돼요. 인쇄 대화상자에서 「PDF로 저장」도 가능해요.', 'ok');
      try { document.body.classList.remove('drill-print'); window.print(); } catch (e) { /* ignore */ }
    });

    // ================= 8. 투명 고지 + 상세 데이터 + 인쇄 시트 =================
    var note = ce('p', 'result__note',
      'AI 언급 순위·경쟁사·언급 지표는 GenRank.com API 실측(측정 주 ' + cat.week_start + ' · 방법론 v' + SNAP.methodologyVersion +
      ')이며, 핵심 사업·실전 질문은 공개 정보 기반 참고용입니다.');
    note.id = 'result-note';
    resultEl.appendChild(note);

    var det = ce('details', 'result__details');
    det.id = 'result-details';
    det.appendChild(ce('summary', null, '이 회사의 GenRank.com 데이터 자세히 보기'));
    var table = ce('table', 'datatable');
    var thead = ce('thead');
    var hr = ce('tr');
    ['이번 주 순위', '점수', '지난주', '변동', 'AI 언급', '함께 언급'].forEach(function (t) {
      hr.appendChild(ce('th', null, t));
    });
    thead.appendChild(hr); table.appendChild(thead);
    var tbody = ce('tbody');
    var row = ce('tr');
    row.appendChild(ce('td', 'num', brand.rank + '위'));
    row.appendChild(ce('td', 'num', fmt1(brand.score)));
    row.appendChild(ce('td', 'num', brand.previous_rank === null || brand.previous_rank === undefined ? '—' : brand.previous_rank + '위'));
    row.appendChild(ce('td', null, tr.word));
    row.appendChild(ce('td', null, brand.ai_surfaces + '/' + brand.ai_surfaces_total + '곳 · ' + brand.mentions_total + '/' + brand.trials_total + '회'));
    row.appendChild(ce('td', null, rivals.length ? rivals.map(function (r) { return r.name + ' (' + r.answers + ')'; }).join(', ') : '—'));
    tbody.appendChild(row);
    table.appendChild(tbody);
    det.appendChild(table);
    var qlist = ce('div', 'detailcard');
    qlist.appendChild(ce('h4', null, '이 카테고리에 AI가 받은 질문'));
    var ul = ce('ul');
    (cat.questions || []).forEach(function (q) {
      var li = ce('li');
      var a = ce('a', null, q.text + ' ↗');
      a.href = q.gr_url; a.target = '_blank'; a.rel = 'noopener';
      li.appendChild(a);
      ul.appendChild(li);
    });
    qlist.appendChild(ul);
    det.appendChild(qlist);
    det.appendChild(ce('p', 'disclaimer',
      '점수는 GenRank.com 주간 점수(score)를 그대로 옮긴 값입니다. AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 측정 주 ' +
      cat.week_start + ' · 방법론 v' + cat.methodology_version + '.'));
    resultEl.appendChild(det);
    resultEl.appendChild(buildPrintSheet(m8));
    renderMobileBar();
  }

  // ------------------------------------------------------- prep hub (home top)
  function renderPrepHub() {
    renderDdayBar();
    renderEinkHome();
    renderRecords();
    var hub = $('#prep-hub');
    if (!hub) return;
    clear(hub);
    hub.hidden = false;
    if (!STORE_OK) {
      var e0 = ce('div', 'prephub__empty');
      e0.appendChild(ce('span', 'prephub__label', '내 면접 준비함'));
      e0.appendChild(ce('span', 'prephub__hint', '이 브라우저에서는 저장 기능(localStorage)을 쓸 수 없어 비어 있어요.'));
      hub.appendChild(e0);
      return;
    }
    var ids = Object.keys(store.prep || {});
    var wrongN = wrongCount();
    if (!ids.length && !wrongN) {
      // v13: when nothing is saved the top 「D-day 바」 already carries the message — keep the screen quiet.
      hub.hidden = true;
      return;
    }
    var head = ce('div', 'prephub__head');
    head.appendChild(ce('span', 'prephub__label', '내 면접 준비함'));
    head.appendChild(ce('span', 'prephub__privacy', '이 브라우저에만 저장 · 서버 전송 없음'));
    hub.appendChild(head);

    ids.sort(function (a, b) { return ((store.prep[b] || {}).savedAt || 0) - ((store.prep[a] || {}).savedAt || 0); });
    ids.slice(0, 3).forEach(function (qid) {
      var p = store.prep[qid] || {};
      var row = ce('div', 'prepitem');
      row.setAttribute('data-qid', qid);
      var main = ce('div', 'prepitem__main');
      var nm = ce('p', 'prepitem__name');
      nm.appendChild(ce('span', null, p.brandName || qid));
      var dd = ddayInfo(p.examDate);
      var chip = ce('span', 'dday ' + (dd.diff === null ? 'dday--none' : dd.cls), dd.diff === null ? '면접일 미입력' : dd.label);
      chip.id = 'hub-dday-' + qid;
      nm.appendChild(chip);
      main.appendChild(nm);
      var done = CHECKLIST.filter(function (c) { return p.checklist && p.checklist[c.key]; }).length;
      var atts = store.attempts[qid] || [];
      var lastAtt = atts.length ? atts[atts.length - 1] : null;
      var metaParts = [];
      if (p.examDate) metaParts.push('면접일 ' + p.examDate);
      metaParts.push('체크 ' + done + '/' + CHECKLIST.length);
      if (lastAtt) {
        var ls = (typeof lastAtt.syncPct === 'number') ? lastAtt.syncPct + '%' : (lastAtt.quizScore + '/' + lastAtt.total);
        metaParts.push('지난 준비도 ' + ls + ' (' + mmdd(lastAtt.weekStart) + ')');
      }
      if (store.notes[qid] && store.notes[qid].text) metaParts.push('메모 있음');
      main.appendChild(ce('p', 'prepitem__meta', metaParts.join(' · ')));
      row.appendChild(main);
      var acts = ce('div', 'prepitem__acts');
      var openBtn = ce('button', 'btn btn--sm btn--primary', '이어서 준비');
      openBtn.type = 'button';
      openBtn.id = 'btn-prep-open-' + qid;
      openBtn.setAttribute('data-prep-open', qid);
      openBtn.addEventListener('click', function () { openPrep(qid); });
      acts.appendChild(openBtn);
      var quizBtn = ce('button', 'btn btn--sm', '3턴 다시 도전');
      quizBtn.type = 'button';
      quizBtn.id = 'btn-prep-quiz-' + qid;
      quizBtn.setAttribute('data-prep-quiz', qid);
      quizBtn.addEventListener('click', function () { openPrepQuiz(qid); });
      acts.appendChild(quizBtn);
      row.appendChild(acts);
      hub.appendChild(row);
    });
    if (ids.length > 3) hub.appendChild(ce('p', 'prephub__hint', '외 ' + (ids.length - 3) + '개 회사가 더 저장돼 있어요.'));

    if (wrongN > 0) {
      var rv = ce('div', 'prephub__review');
      var rb = ce('button', 'prephub__reviewbtn');
      rb.type = 'button'; rb.id = 'btn-review-home';
      rb.appendChild(document.createTextNode('복습할 오답 '));
      rb.appendChild(ce('b', null, wrongN + '개'));
      rb.appendChild(document.createTextNode(' →'));
      rb.addEventListener('click', startReviewFromStore);
      rv.appendChild(rb);
      rv.appendChild(ce('span', 'prephub__hint', '틀린 턴만 모아 다시 풀어요'));
      hub.appendChild(rv);
    }
  }

  // ------------------------------------------------------------------- challenge
  function baseSharePath() {
    var origin = location.origin;
    var path = location.pathname;
    if (/\/index\.html$/.test(path)) path = path.replace(/index\.html$/, '');
    if (!/\/$/.test(path)) path += '/';
    return origin + path;
  }
  function shareUrl() {
    if (PAGE && PAGE.mode === 'brand') return baseSharePath();
    return baseSharePath() + '?company=' + encodeURIComponent(companyQueryId());
  }
  function challengeUrl(pct, correct) {
    var slug = companyQueryId();
    var qs = '?challenge=' + encodeURIComponent(slug) + '&sync=' + encodeURIComponent(String(pct)) + '&turns=' + encodeURIComponent(String(correct));
    if (PAGE && PAGE.mode === 'brand') return baseSharePath() + qs;
    return baseSharePath() + '?company=' + encodeURIComponent(slug) + '&challenge=' + encodeURIComponent(slug) +
      '&sync=' + encodeURIComponent(String(pct)) + '&turns=' + encodeURIComponent(String(correct));
  }
  function copyText(text, ok, fail) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok, function () { fallbackCopy(text) ? ok() : fail(); });
    } else {
      fallbackCopy(text) ? ok() : fail();
    }
  }
  function fallbackCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }
  function copyChallenge(pct, correct) {
    var url = challengeUrl(pct, correct);
    var msgText = '친구에게 도전장 링크를 복사했어요: ' + url;
    copyText(url, function () {
      setResultMsg(msgText, false);
      toast('도전장 링크 복사됨');
    }, function () {
      setResultMsg('복사하지 못했어요. 이 주소를 직접 복사해 주세요: ' + url, true);
    });
  }
  function renderChallengeBanner() {
    if (!challengeEl) return;
    clear(challengeEl);
    var ch = state.challenge;
    if (!ch) return;
    var box = ce('div', 'challenge');
    box.id = 'challenge-banner';
    box.setAttribute('role', 'status');
    var tag = ce('span', 'challenge__tag', '도전장');
    box.appendChild(tag);
    var text = ce('p', 'challenge__text');
    var co = state.brand ? state.brand.name : '';
    text.appendChild(document.createTextNode('친구의 훈련 점수 '));
    text.appendChild(ce('b', null, ch.sync + '%'));
    text.appendChild(document.createTextNode(' (' + ch.turns + '/3 완료)'));
    if (co) text.appendChild(document.createTextNode(' · ' + co));
    text.appendChild(document.createTextNode(' — 같은 회사 3분 훈련에 도전해 보세요!'));
    box.appendChild(text);
    var close = ce('button', 'challenge__close', '닫기');
    close.type = 'button';
    close.id = 'challenge-close';
    close.addEventListener('click', function () { clear(challengeEl); });
    box.appendChild(close);
    challengeEl.appendChild(box);
  }

  // ------------------------------------------------------- .ics / cheatsheet
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function defaultExamDate() {
    var k = kstParts();
    var d = new Date(Date.UTC(k.y, k.m, k.d) + 86400000);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function chosenExamDate() {
    var el = $('#prep-date');
    var v = el && el.value ? String(el.value).trim() : '';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) v = (STORE_OK ? globalExamDate() : '') || '';
    return /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : defaultExamDate();
  }
  function brandPageUrl(cat, brand) {
    var baseUrl = (CONFIG && CONFIG.baseUrl) ? String(CONFIG.baseUrl) : (location.origin + '/');
    if (!/\/$/.test(baseUrl)) baseUrl += '/';
    var rel = (PAGE && PAGE.brandPages && PAGE.brandPages[brand.id]) || '';
    var parts = rel.split('?')[0].split('#')[0].split('/').filter(Boolean);
    var slug = parts.length ? parts[parts.length - 1] : (brand.slug || '');
    return baseUrl + 'c/' + cat.key + '/' + slug + '/';
  }
  function icsEscape(text) {
    return String(text === undefined || text === null ? '' : text)
      .replace(/\\/g, '\\\\')
      .replace(/\r\n|\r|\n/g, '\\n')
      .replace(/;/g, '\\;')
      .replace(/,/g, '\\,');
  }
  function utf8Len(ch) {
    var c = ch.codePointAt(0);
    if (c <= 0x7f) return 1;
    if (c <= 0x7ff) return 2;
    if (c <= 0xffff) return 3;
    return 4;
  }
  function foldIcsLine(line) {
    var out = [], cur = '', curBytes = 0, limit = 75;
    var chars = Array.from ? Array.from(String(line)) : String(line).split('');
    for (var i = 0; i < chars.length; i++) {
      var ch = chars[i];
      var b = utf8Len(ch);
      if (curBytes + b > limit && cur.length) {
        var prev = cur;
        if (prev.slice(-1) === '\\' && prev.length > 1) { prev = prev.slice(0, -1); cur = '\\'; curBytes = 1; }
        else { cur = ''; curBytes = 0; }
        out.push(prev);
        limit = 74;
      }
      cur += ch;
      curBytes += b;
    }
    out.push(cur);
    return out.map(function (seg, idx) { return (idx === 0 ? '' : ' ') + seg; }).join('\r\n');
  }
  function icsUtcStamp(date) {
    return date.getUTCFullYear() + pad2(date.getUTCMonth() + 1) + pad2(date.getUTCDate()) + 'T' +
      pad2(date.getUTCHours()) + pad2(date.getUTCMinutes()) + pad2(date.getUTCSeconds()) + 'Z';
  }
  function icsKstBlock(dateIso, hourKst, minKst, durationMin) {
    var y = +dateIso.slice(0, 4), m = +dateIso.slice(5, 7), d = +dateIso.slice(8, 10);
    var start = Date.UTC(y, m - 1, d, hourKst, minKst, 0) - 9 * 3600 * 1000;
    return { start: new Date(start), end: new Date(start + durationMin * 60000) };
  }
  function buildIcsText(cat, brand) {
    var tr = trendInfo(brand);
    var ins = dataInsight(cat, brand);
    var bias = biasInfo(brand);
    var exam = chosenExamDate();
    var when = icsKstBlock(exam, 7, 30, 30);
    var url = brandPageUrl(cat, brand);
    var rivalLine;
    if (ins.peer && ins.relation === 'co') {
      rivalLine = ins.peer.name + ' — 동반 언급 답변 ' + ins.answers + '건 · 점수 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) ' +
        (ins.gap >= 0 ? '앞섬' : '뒤짐');
    } else if (ins.peer) {
      rivalLine = '뚜렷한 동반 언급 상대 없음 · 순위 이웃 ' + ins.peer.name + '(' + ins.peer.rank + '위)와 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) 차';
    } else {
      rivalLine = '뚜렷한 동반 언급 상대 없음';
    }
    var mentionLine = bias ? mentionOneLiner(bias) : (brand.top_surface ? '가장 많이 언급한 AI는 ' + brand.top_surface.label + ' ' + brand.top_surface.mentions + '회' : 'AI별 언급 데이터 없음');
    var prof = state.profile;
    var coreLine = (prof && prof.summary) ? prof.summary : ins.line;
    var q4Line;
    if (prof && prof.q4) {
      q4Line = prof.q4.question.replace('{rival}', brand.co_top ? brand.co_top.name : prof.q4.rival) + ' — ' + prof.q4.choices[prof.q4.answer];
    } else {
      var higherN = (cat.pool || []).filter(function (b) { return b.id !== brand.id && b.rank < brand.rank && !isBanned(b.name); }).length;
      q4Line = '면접 준비 체크: 같은 카테고리 ' + (cat.pool || []).length + '곳 중 ' + brand.rank + '위 (상위 ' + higherN + '곳)';
    }
    var lkIcs = rivalLockInfo(cat, brand);
    var lockIcsLine = lkIcs.has
      ? lkIcs.pctTxt + '% (' + lkIcs.typeLabel + ') = 함께 언급 ' + lkIcs.shared + ' ÷ 합집합 ' + lkIcs.union + ' · ‘' + lkIcs.rivalName + '’ · 중앙값 대비 ' + (lkIcs.delta >= 0 ? '+' : '') + lkIcs.delta.toFixed(1) + '%p'
      : '기록 없음';
    var draftIcsLine = assembleAnswer(cat, brand, prof, draftSelFor(companyQueryId())).join(' ');
    var lines = [
      '[면접 패스] 3턴 실전 훈련 다시 보기 — 1턴 경쟁사 차별화 · 2턴 시장 관심도·핵심 사실 · 3턴 실전 질문 답변 · 1분 답변 조립기.',
      'GenRank 실측: 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + tr.long + ' (지난주 대비 ' + (ins.sd ? sdText(ins.sd) : '—') + ')',
      '경쟁사 묶임 지수: ' + lockIcsLine,
      '1턴 경쟁사(동반 언급): ' + rivalLine,
      '2턴 핵심 사실: ' + coreLine,
      '3턴 실전 답변: ' + q4Line,
      '언급 지표: ' + mentionLine,
      '1분 답변 초안: ' + draftIcsLine,
      '측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version + ' · 출처: GenRank.com',
    ];
    lines.push('회사 페이지: ' + url);
    lines.push('출처: GenRank.com');
    var crlf = '\r\n';
    var uid = 'interview-review-' + (state.profile ? state.profile.id : (cat.key + '-' + brand.id)) +
      '-' + exam.replace(/-/g, '') + '@ahnhyojune1234.github.io';
    var ics = [
      'BEGIN:VCALENDAR', 'VERSION:2.0',
      'PRODID:-//Interview Pass v13//KO',
      'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'BEGIN:VEVENT',
      'UID:' + uid,
      'DTSTAMP:' + icsUtcStamp(new Date()),
      'DTSTART:' + icsUtcStamp(when.start),
      'DTEND:' + icsUtcStamp(when.end),
      foldIcsLine('SUMMARY:' + icsEscape('[면접 패스] ' + brand.name + ' 3분 훈련')),
      foldIcsLine('DESCRIPTION:' + icsEscape(lines.join('\n'))),
      foldIcsLine('URL:' + icsEscape(url)),
      'SEQUENCE:0', 'STATUS:CONFIRMED', 'TRANSP:OPAQUE', 'END:VEVENT', 'END:VCALENDAR',
    ].join(crlf) + crlf;
    return { text: ics, exam: exam, when: when, url: url };
  }
  // v13: 3단계 복습(D-7 · D-3 · D-1) + 당일(A4 1장) 일정을 한 .ics 파일에 4 VEVENT로 담는다.
  // 기존 단일 일정 buildIcsText / #btn-ics 는 그대로 호환된다.
  function addDaysIso(dateIso, days) {
    var y = +dateIso.slice(0, 4), m = +dateIso.slice(5, 7), d = +dateIso.slice(8, 10);
    var t = new Date(Date.UTC(y, m - 1, d) + days * 86400000);
    return t.getUTCFullYear() + '-' + pad2(t.getUTCMonth() + 1) + '-' + pad2(t.getUTCDate());
  }
  function buildMilestonesIcs(cat, brand, examDate) {
    var exam = /^\d{4}-\d{2}-\d{2}$/.test(String(examDate || '')) ? examDate : chosenExamDate();
    var url = brandPageUrl(cat, brand);
    var mProf = (state.cat === cat && state.brand === brand && state.profile) ? state.profile : findProfile(cat, brand);
    var qid = mProf ? mProf.id : (brand.slug || brand.id);
    var rival = (brand.co_top && brand.co_top.name) ? brand.co_top.name : '경쟁사';
    var lk = rivalLockInfo(cat, brand);
    var draft = assembleAnswer(cat, brand, mProf, draftSelFor(qid)).join(' ');
    var plans = [
      { day: -7, hour: 19, min: 0, dur: 20, code: 'D-7', title: '경쟁사 차별화', desc: '1턴 경쟁사 차별화 답변 포인트 확인 + ‘' + rival + '’ 대비 차별점 한 문장 정리' },
      { day: -3, hour: 19, min: 0, dur: 20, code: 'D-3', title: '1분 답변 조립기 다듬기', desc: '1분 답변 조립기 3문장을 소리 내어 3번 말하고 칩 선택을 다듬기' },
      { day: -1, hour: 19, min: 0, dur: 40, code: 'D-1', title: '심화 50문제+ 취약 복습', desc: '심화 50문제+에서 틀린 취약 주제만 다시 풀고 예상 질문 3선 확인' },
      { day: 0, hour: 7, min: 30, dur: 20, code: '당일', title: 'A4 1장 치트시트', desc: '인쇄한 A4 1장 치트시트만 훑고 면접 입장' }
    ];
    var crlf = '\r\n';
    var stamp = icsUtcStamp(new Date());
    var evs = [];
    plans.forEach(function (pl) {
      var dateIso = addDaysIso(exam, pl.day);
      var when = icsKstBlock(dateIso, pl.hour, pl.min, pl.dur);
      var uid = 'interview-milestone-' + qid.replace(/[^a-zA-Z0-9_-]/g, '-') + '-' + pl.day + '-' + exam.replace(/-/g, '') + '@ahnhyojune1234.github.io';
      var lines = [
        '[면접 패스] ' + pl.code + ' ' + pl.title + ' — ' + brand.name,
        pl.desc,
        '기업: ' + brand.name + ' (' + cat.name + ' ' + brand.rank + '위 · 측정 주 ' + cat.week_start + ')',
        '경쟁사 묶임 지수: ' + (lk.has ? lk.pctTxt + '% (' + lk.typeLabel + ') · ‘' + lk.rivalName + '’' : '기록 없음'),
        '1분 답변 초안: ' + draft,
        '면접일: ' + exam + ' · 측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version + ' · 출처: GenRank.com',
        '회사 페이지: ' + url
      ];
      evs.push([
        'BEGIN:VEVENT',
        'UID:' + uid,
        'DTSTAMP:' + stamp,
        'DTSTART:' + icsUtcStamp(when.start),
        'DTEND:' + icsUtcStamp(when.end),
        foldIcsLine('SUMMARY:' + icsEscape('[면접 패스] ' + pl.code + ' ' + pl.title + ' — ' + brand.name)),
        foldIcsLine('DESCRIPTION:' + icsEscape(lines.join('\n'))),
        foldIcsLine('URL:' + icsEscape(url)),
        'SEQUENCE:0', 'STATUS:CONFIRMED', 'TRANSP:OPAQUE', 'END:VEVENT'
      ].join(crlf));
    });
    var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Interview Pass v13//KO', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
      .concat(evs).concat(['END:VCALENDAR']).join(crlf) + crlf;
    return { text: ics, exam: exam, count: plans.length, url: url, filename: 'interview-milestones_' + qid + '_' + exam + '.ics' };
  }
  function wrongTurnsOfAttempt() {
    var out = [];
    state.turns.forEach(function (turn, i) {
      var a = state.answers[i];
      if (!a || a.correct) return;
      var correct = a.correctText || '';
      if (!correct) { turn.choices.forEach(function (c) { if (c.correct) correct = c.text; }); }
      out.push({ question: turn.question, correct: correct });
    });
    return out;
  }
  function cheatsheetModel() {
    var cat = state.cat, brand = state.brand, p = state.profile;
    var tr = trendInfo(brand);
    var ins = dataInsight(cat, brand);
    var bias = biasInfo(brand);
    var exam = chosenExamDate();
    var dd = ddayInfo(exam);
    var qid = companyQueryId();
    var lk = rivalLockInfo(cat, brand);
    var draftTxt = currentAnswerDraft();
    var memo = '';
    var taEl = $('#prep-note');
    if (taEl) memo = taEl.value || '';
    else if (store.notes[qid] && store.notes[qid].text) memo = store.notes[qid].text;
    var peerTxt;
    if (ins.peer && ins.relation === 'co') {
      peerTxt = ins.peer.name + ' · 답변 ' + ins.answers + '개에서 함께 언급 · 점수 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) ' +
        (ins.gap >= 0 ? '앞섬' : '뒤짐') + ' · 이번 주 ' + ins.peer.rank + '위 ' + fmt1(ins.peer.score) + '점';
    } else if (ins.peer) {
      peerTxt = '뚜렷한 동반 언급 상대 없음 · 순위 이웃 ' + ins.peer.name + '(' + ins.peer.rank + '위)와 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) 차';
    } else {
      peerTxt = '뚜렷한 동반 언급 상대 없음';
    }
    return {
      cat: cat, brand: brand, profile: p, tr: tr, ins: ins, bias: bias, exam: exam, dday: dd,
      url: brandPageUrl(cat, brand), peerTxt: peerTxt, lock: lk, answerDraft: draftTxt,
      coreTxt: (p && p.summary) ? p.summary : ins.line,
      wrongs: wrongTurnsOfAttempt(), memo: memo
    };
  }
  function examNoteText(m) {
    var el = $('#prep-date');
    var hasDate = !!(el && /^\d{4}-\d{2}-\d{2}$/.test(String(el.value || '').trim()));
    return '일정 날짜: ' + m.exam + ' (' + m.dday.label + ')' +
      (hasDate ? ' · 면접 날짜 입력값 그대로' : ' · 면접 날짜를 입력하면 그 날로 바뀝니다 (미입력 시 내일)') +
      ' · 아침 07:30–08:00 KST 30분';
  }
  function cheatsheetText() {
    var m = cheatsheetModel();
    var L = [];
    L.push('[면접 패스 · 면접 전날 1장 치트시트] ' + m.brand.name);
    L.push('- 이번 주: ' + m.brand.rank + '위 · ' + fmt1(m.brand.score) + '점 · ' + m.tr.word + ' (' + m.tr.long + ') · 측정 주 ' + m.cat.week_start + ' · GenRank 실측');
    if (m.lock && m.lock.has) {
      L.push('- 경쟁사 묶임 지수: ' + m.lock.pctTxt + '% (' + m.lock.typeLabel + ') = ' + m.lock.shared + ' ÷ (' + m.lock.self + ' + ' + m.lock.rival + ' − ' + m.lock.shared + ') · ‘' + m.lock.rivalName + '’와 공동 언급 · 카테고리 중앙값 대비 ' + (m.lock.delta >= 0 ? '+' : '') + m.lock.delta.toFixed(1) + '%p');
    } else {
      L.push('- 경쟁사 묶임 지수: 기록 없음');
    }
    if (m.brand.momentum && m.brand.momentum.change_pct !== null && m.brand.momentum.change_pct !== undefined) {
      L.push('- 4주 흐름 성향: ' + momentumText(m.brand));
    }
    L.push('- 경쟁사: ' + m.peerTxt);
    L.push('- 핵심 1줄: ' + m.coreTxt);
    if (m.answerDraft) L.push('- 1분 답변 초안: ' + m.answerDraft);
    if (m.bias) {
      L.push('- 언급 지표: ' + mentionOneLiner(m.bias));
    } else if (m.ins.aiSpread) {
      var sp = m.ins.aiSpread;
      L.push('- AI ' + sp.total + '곳 언급 분포: 가장 많이 ' + sp.max.label + ' ' + sp.max.mentions + '회 · 가장 적게 ' + sp.min.label + ' ' + sp.min.mentions + '회');
    }
    var t4 = m.ins.trend4;
    if (t4) L.push('- 최근 4주 점수 추세: ' + fmt1(t4.first.score) + ' → ' + fmt1(t4.last.score) + '점 (' + delta4Text(t4.delta) + ')');
    if (m.wrongs.length) {
      L.push('- 오답 복습 (' + m.wrongs.length + '개):');
      m.wrongs.forEach(function (w, i) { L.push('  ' + (i + 1) + '. ' + w.question + ' / 정답: ' + w.correct); });
    } else {
      L.push('- 오답 복습: 없음 (3 / 3)');
    }
    L.push('- 내 답변 메모: ' + (m.memo.trim() ? m.memo.trim() : '(아직 비어 있음)'));
    L.push('- 면접 날짜: ' + m.exam + ' (' + m.dday.label + ')');
    L.push('- 회사 페이지: ' + m.url);
    L.push('출처: GenRank.com · 핵심 사업·실전 질문은 공개 정보 기반 참고용');
    return L.join('\n');
  }
  function buildCheatsheetNode(m) {
    var sheet = ce('div', 'cheatsheet');
    sheet.id = 'cheatsheet';
    var head = ce('div', 'cheatsheet__head');
    var hleft = ce('div');
    hleft.appendChild(ce('p', 'cheatsheet__kicker', '면접 패스 · 1장 치트시트'));
    hleft.appendChild(ce('p', 'cheatsheet__co', m.brand.name));
    head.appendChild(hleft);
    head.appendChild(ce('p', 'cheatsheet__meta', '이번 주 ' + m.brand.rank + '위 · ' + fmt1(m.brand.score) + '점 · ' + m.tr.word + ' · 측정 주 ' + m.cat.week_start));
    sheet.appendChild(head);
    function row(label, valNode) {
      var r = ce('div', 'cheatsheet__row');
      r.appendChild(ce('span', 'cheatsheet__label', label));
      var v = ce('div', 'cheatsheet__val');
      if (typeof valNode === 'string') v.textContent = valNode;
      else v.appendChild(valNode);
      r.appendChild(v);
      sheet.appendChild(r);
    }
    row('경쟁사', m.peerTxt);
    if (m.lock && m.lock.has) {
      row('묶임 지수', m.lock.pctTxt + '% (' + m.lock.typeLabel + ') · ‘' + m.lock.rivalName + '’와 공동 언급 ' + m.lock.shared + '답변 ÷ 합집합 ' + m.lock.union + '답변 · 중앙값 대비 ' + (m.lock.delta >= 0 ? '+' : '') + m.lock.delta.toFixed(1) + '%p');
    } else {
      row('묶임 지수', '기록 없음');
    }
    if (m.brand.momentum && m.brand.momentum.change_pct !== null && m.brand.momentum.change_pct !== undefined) {
      row('4주 흐름', momentumText(m.brand));
    }
    row('1분 답변', m.answerDraft || '—');
    row('핵심 1줄', m.coreTxt);
    if (m.bias) {
      row('언급 지표', mentionOneLiner(m.bias));
    }
    var wv = ce('div');
    if (m.wrongs.length) {
      var ol = ce('ol', 'cheatsheet__ol');
      m.wrongs.forEach(function (w) {
        var li = ce('li');
        li.appendChild(document.createTextNode(w.question + ' '));
        li.appendChild(ce('span', 'cheatsheet__ans', '정답: ' + w.correct));
        ol.appendChild(li);
      });
      wv.appendChild(ol);
    } else {
      wv.textContent = '틀린 턴 없음 (3 / 3).';
    }
    row('오답 복습', wv);
    var memoNode = ce('div', null, '');
    memoNode.id = 'cheatsheet-memo';
    memoNode.textContent = m.memo.trim() ? m.memo.trim() : '(아직 비어 있음 — 바로 위 ③에서 입력하면 여기와 인쇄본에 바로 반영돼요)';
    row('내 답변 메모', memoNode);
    var foot = ce('p', 'cheatsheet__foot', '');
    foot.id = 'cheatsheet-foot';
    foot.textContent = '면접 날짜 ' + m.exam + ' (' + m.dday.label + ') · ' + m.url + ' · 출처: GenRank.com';
    sheet.appendChild(foot);
    return sheet;
  }
  function buildPrintSheet(m) {
    var art = ce('article', 'print-sheet');
    art.id = 'print-sheet';
    var head = ce('header', 'print-sheet__head');
    head.appendChild(ce('p', 'print-sheet__kicker', '면접 패스 · 면접 전날 1장 치트시트'));
    head.appendChild(ce('h2', 'print-sheet__title', m.brand.name));
    head.appendChild(ce('p', 'print-sheet__meta', '이번 주 ' + m.brand.rank + '위 · ' + fmt1(m.brand.score) + '점 · ' + m.tr.word + ' · 측정 주 ' + m.cat.week_start + ' · GenRank 실측'));
    art.appendChild(head);
    var s1 = ce('section', 'print-sheet__sec');
    s1.id = 'print-sheet-rival';
    s1.appendChild(ce('h3', null, '경쟁사 차별화 · 언급 지표'));
    s1.appendChild(ce('p', null, m.peerTxt));
    if (m.bias) s1.appendChild(ce('p', null, '언급 지표: ' + mentionOneLiner(m.bias)));
    art.appendChild(s1);
    var s2 = ce('section', 'print-sheet__sec');
    s2.id = 'print-sheet-wrong';
    s2.appendChild(ce('h3', null, '오답 복습'));
    if (m.wrongs.length) {
      var ol = ce('ol', 'print-sheet__list');
      m.wrongs.forEach(function (w) {
        var li = ce('li');
        li.appendChild(document.createTextNode(w.question + ' '));
        li.appendChild(ce('span', 'print-sheet__ans', '정답: ' + w.correct));
        ol.appendChild(li);
      });
      s2.appendChild(ol);
    } else {
      s2.appendChild(ce('p', null, '이번 면접에서 틀린 턴이 없어요 (3 / 3).'));
    }
    art.appendChild(s2);
    var sAns = ce('section', 'print-sheet__sec');
    sAns.id = 'print-sheet-answer';
    sAns.appendChild(ce('h3', null, '1분 답변 초안 · 경쟁사 묶임 지수'));
    if (m.lock && m.lock.has) {
      sAns.appendChild(ce('p', null, '경쟁사 묶임 지수 ' + m.lock.pctTxt + '% (' + m.lock.typeLabel + ') · ‘' + m.lock.rivalName + '’와 공동 언급 ' + m.lock.shared + '답변 ÷ 합집합 ' + m.lock.union + '답변 · 카테고리 중앙값 대비 ' + (m.lock.delta >= 0 ? '+' : '') + m.lock.delta.toFixed(1) + '%p'));
    } else {
      sAns.appendChild(ce('p', null, '경쟁사 묶임 지수: 기록 없음'));
    }
    if (m.brand.momentum && m.brand.momentum.change_pct !== null && m.brand.momentum.change_pct !== undefined) {
      sAns.appendChild(ce('p', null, '4주 흐름 성향: ' + momentumText(m.brand)));
    }
    sAns.appendChild(ce('p', null, m.answerDraft || '—'));
    art.appendChild(sAns);
    var s3 = ce('section', 'print-sheet__sec');
    s3.id = 'print-sheet-memo-sec';
    s3.appendChild(ce('h3', null, '내 답변 메모'));
    var memo = ce('p', 'print-sheet__memo', '');
    memo.id = 'print-sheet-memo';
    memo.textContent = m.memo.trim() ? m.memo.trim() : '(메모 없음)';
    s3.appendChild(memo);
    art.appendChild(s3);
    var foot = ce('p', 'print-sheet__foot', '');
    foot.id = 'print-sheet-foot';
    foot.textContent = '면접 날짜 ' + m.exam + ' (' + m.dday.label + ') · ' + m.url + ' · 출처: GenRank.com · 핵심 사업·실전 질문은 공개 정보 기반 참고용';
    art.appendChild(foot);
    return art;
  }
  function syncSheetMemo(text) {
    var t = String(text || '').trim();
    var cm = $('#cheatsheet-memo');
    if (cm) cm.textContent = t ? t : '(아직 비어 있음 — 바로 위 ③에서 입력하면 여기와 인쇄본에 바로 반영돼요)';
    var pm = $('#print-sheet-memo');
    if (pm) pm.textContent = t ? t : '(메모 없음)';
  }
  var lastRandomKey = '';
  function startRandomInterview() {
    var tabs = PAYLOAD.tabs || {};
    var ids = [];
    ['company', 'tech'].forEach(function (k) { if (tabs[k] && tabs[k].ids) ids = ids.concat(tabs[k].ids); });
    var pool = [];
    ids.forEach(function (pid) {
      var p = PROFILES[pid];
      if (!p) return;
      var cat = findCat(p.category);
      if (!cat) return;
      for (var i = 0; i < cat.pool.length; i++) {
        if (cat.pool[i].name === p.name) pool.push({ cat: cat, brand: cat.pool[i], key: pid });
      }
    });
    if (!pool.length) {
      for (var c = 0; c < CATS.length && !pool.length; c++) {
        for (var b = 0; b < CATS[c].pool.length && !pool.length; b++) {
          if (!isBanned(CATS[c].pool[b].name)) pool.push({ cat: CATS[c], brand: CATS[c].pool[b], key: CATS[c].pool[b].id });
        }
      }
    }
    if (!pool.length) return;
    var pick = pool[Math.floor(Math.random() * pool.length)];
    if (pool.length > 1) {
      var guard = 0;
      while (pick.key === lastRandomKey && guard < 8) {
        pick = pool[Math.floor(Math.random() * pool.length)];
        guard += 1;
      }
    }
    lastRandomKey = pick.key;
    startInterview(pick.cat, pick.brand);
  }

  // ------------------------------------------------------- 1080x1350 receipt PNG
  var SANS = '"Pretendard","Noto Sans KR","Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif';
  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }
  function fitFont(ctx, text, maxWidth, start, min, weight) {
    var size = start;
    while (size > min) {
      ctx.font = weight + ' ' + size + 'px ' + SANS;
      if (ctx.measureText(text).width <= maxWidth) return size;
      size -= 1;
    }
    ctx.font = weight + ' ' + min + 'px ' + SANS;
    return min;
  }
  function wrapLines(ctx, text, maxWidth) {
    var words = String(text || '').split(/\s+/).filter(Boolean);
    var lines = [], cur = '';
    function flush() { if (cur) { lines.push(cur); cur = ''; } }
    words.forEach(function (w) {
      var test = cur ? cur + ' ' + w : w;
      if (ctx.measureText(test).width <= maxWidth) { cur = test; return; }
      if (cur) flush();
      if (ctx.measureText(w).width <= maxWidth) { cur = w; return; }
      var part = '';
      for (var i = 0; i < w.length; i++) {
        var t = part + w[i];
        if (ctx.measureText(t).width > maxWidth && part) { lines.push(part); part = w[i]; }
        else part = t;
      }
      cur = part;
    });
    flush();
    return lines;
  }
  function wrapClamp(ctx, text, maxWidth, maxLines) {
    var all = wrapLines(ctx, text, maxWidth);
    if (all.length <= maxLines) return all;
    var out = all.slice(0, maxLines);
    var last = out[maxLines - 1];
    while (last.length > 1 && ctx.measureText(last + '…').width > maxWidth) last = last.slice(0, -1);
    out[maxLines - 1] = last.replace(/[\s,.;:·]+$/, '') + '…';
    return out;
  }

  // v13: clean modern 1080×1350 card — cool canvas #F7F8FA, white elevated card,
  // one cobalt accent #2563EB, tabular numbers, no ticket perforation / rotated stamp.
  function drawReceiptCard(canvas) {
    var W = 1080, H = 1350;
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');
    try { ctx.textRendering = 'geometricPrecision'; } catch (e) {}

    var brand = state.brand, cat = state.cat, p = state.profile;
    var ins = dataInsight(cat, brand);
    var lk = rivalLockInfo(cat, brand);
    var mom = brand.momentum || null;
    var correct = state.correctCount;
    var pct = syncPctOf(correct);
    var kws = answerKeywords(cat, brand, p);
    var draft = assembleAnswer(cat, brand, p, draftSelFor(companyQueryId()));
    var tips = feedbackTips(cat, brand, p).slice(0, 2);

    // v13-e E-ink monochrome palette (warm paper · charcoal ink · hairline, zero blue)
    var BG = '#F4F2EC', CARD = '#FBF9F4', INK = '#1F1F1D', INK2 = '#52514C', MUTED = '#66655F',
        LINE = '#D5D2C9', SOFT = '#E2E0D8', SOFT2 = '#ECEAE3',
        BLUE = '#1F1F1D', BLUE_DARK = '#1F1F1D', BLUE_SOFT = '#E2E0D8', BLUE_LINE = '#D5D2C9',
        OK = '#1F1F1D', OK_SOFT = '#E2E0D8', BAD = '#1F1F1D', BAD_SOFT = '#E2E0D8';
    var pad = 78, right = W - pad, cw = right - pad;
    var MONO = '"JetBrains Mono","IBM Plex Mono","Noto Sans Mono CJK KR","SFMono-Regular",Consolas,monospace';

    // ---- cool neutral canvas + elevated white card (soft shadow + hairline border)
    ctx.fillStyle = BG; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = CARD; roundRect(ctx, 36, 36, W - 72, H - 72, 32); ctx.fill();
    ctx.strokeStyle = LINE; ctx.lineWidth = 2;
    roundRect(ctx, 36, 36, W - 72, H - 72, 32); ctx.stroke();
    ctx.textBaseline = 'alphabetic';

    function bold(text, x, y, size, fill, align, lw) {
      ctx.font = '800 ' + size + 'px ' + SANS;
      ctx.fillStyle = fill; ctx.textAlign = align || 'left';
      if (lw) { ctx.lineWidth = lw; ctx.strokeStyle = fill; ctx.lineJoin = 'round'; ctx.strokeText(text, x, y); }
      ctx.fillText(text, x, y);
    }
    function reg(text, x, y, size, fill, align, weight) {
      ctx.font = (weight || 400) + ' ' + size + 'px ' + SANS;
      ctx.fillStyle = fill; ctx.textAlign = align || 'left';
      ctx.fillText(text, x, y);
    }
    function mono(text, x, y, size, fill, align, weight) {
      ctx.font = (weight || 600) + ' ' + size + 'px ' + MONO;
      ctx.fillStyle = fill; ctx.textAlign = align || 'left';
      ctx.fillText(text, x, y);
    }
    function fitLabel(text, x, y, maxW, start, min, fill, weight, align, fontFamily) {
      var fam = fontFamily || SANS;
      var size = start, t = String(text);
      while (size > min) {
        ctx.font = weight + ' ' + size + 'px ' + fam;
        if (ctx.measureText(t).width <= maxW) break;
        size -= 1;
      }
      ctx.font = weight + ' ' + size + 'px ' + fam;
      if (ctx.measureText(t).width > maxW) {
        while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
        t = t.replace(/\s+$/, '') + '…';
      }
      ctx.fillStyle = fill; ctx.textAlign = align || 'left';
      ctx.fillText(t, x, y);
    }
    function hair(y) {
      ctx.strokeStyle = LINE; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(right, y); ctx.stroke();
    }
    function pill(text, x, y, bg, fg, size, weight, border) {
      ctx.font = (weight || 800) + ' ' + (size || 16) + 'px ' + SANS;
      var tw = ctx.measureText(text).width + 26;
      ctx.fillStyle = bg;
      roundRect(ctx, x, y, tw, 30, 15); ctx.fill();
      if (border) { ctx.strokeStyle = border; ctx.lineWidth = 1.5; roundRect(ctx, x, y, tw, 30, 15); ctx.stroke(); }
      ctx.fillStyle = fg; ctx.textAlign = 'left';
      ctx.fillText(text, x + 13, y + 21);
      return tw;
    }

    // ---- 1. header: blue dot + wordmark + serial
    ctx.fillStyle = BLUE; roundRect(ctx, pad, 78, 14, 14, 5); ctx.fill();
    bold('면접 패스', pad + 26, 94, 30, INK, 'left', 0.5);
    mono('INTERVIEW PASS', pad + 196, 92, 14, BLUE, 'left', 700);
    mono(serialNo(), right, 92, 15, MUTED, 'right', 600);
    hair(122);

    // ---- 2. company + clean status badge (not rotated)
    reg('면접 전날 3분 면접 패스', pad, 172, 17, BLUE_DARK, 'left', 800);
    var nameSize = fitFont(ctx, brand.name, cw - 230, 50, 28, '800');
    bold(brand.name, pad, 232, nameSize, INK, 'left', 0.8);
    reg((p ? p.sector + ' · ' : '') + cat.name + ' · 측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version,
      pad, 264, 17, MUTED, 'left', 500);
    // status badge
    var bx = right - 148, by = 154;
    ctx.fillStyle = correct === 3 ? BLUE_DARK : BLUE;
    roundRect(ctx, bx, by, 148, 82, 22); ctx.fill();
    bold(correct === 3 ? 'ALL PASS' : 'PASS', bx + 74, by + 38, correct === 3 ? 21 : 24, '#F4F2EC', 'center', 0.4);
    mono(correct + ' / ' + TOTAL_TURNS + ' 턴', bx + 74, by + 64, 15, '#F4F2EC', 'center', 600);
    hair(296);

    // ---- 3. readiness block (clean bg tile)
    var y = 296;
    ctx.fillStyle = BG; roundRect(ctx, pad, y + 20, cw, 130, 20); ctx.fill();
    ctx.strokeStyle = LINE; ctx.lineWidth = 1.6; roundRect(ctx, pad, y + 20, cw, 130, 20); ctx.stroke();
    reg('내 면접 준비도', pad + 22, y + 54, 17, MUTED, 'left', 600);
    bold(pct + '%', pad + 22, y + 120, 58, BLUE, 'left', 0.8);
    ctx.font = '800 58px ' + SANS;
    var pctW = ctx.measureText(pct + '%').width;
    bold(correct + ' / ' + TOTAL_TURNS + ' 완료', pad + 22 + pctW + 20, y + 104, 26, INK, 'left', 0.3);
    reg('GenRank 실측 · 출처 GenRank.com', right - 22, y + 58, 15, MUTED, 'right', 500);
    reg('실제 훈련으로 계산한 준비도 · 이 브라우저 저장', right - 22, y + 120, 14, MUTED, 'right', 400);
    var cmLines = wrapClamp(ctx, syncVerdict(correct), cw - 4, 2);
    cmLines.forEach(function (ln, i) { reg(ln, pad + 2, y + 178 + i * 25, 18, INK2, 'left', 500); });
    y = y + 178 + cmLines.length * 25 + 8;
    hair(y + 12);
    y += 34;

    // ---- 4. 경쟁사 묶임 지수 blue-tinted insight panel
    var boxTop = y;
    var boxH = lk.has ? 232 : 140;
    ctx.fillStyle = BLUE_SOFT; roundRect(ctx, pad, boxTop, cw, boxH, 20); ctx.fill();
    ctx.strokeStyle = BLUE_LINE; ctx.lineWidth = 1.6; roundRect(ctx, pad, boxTop, cw, boxH, 20); ctx.stroke();
    reg('독자 계산 인사이트 · 경쟁사 묶임 지수', pad + 22, boxTop + 34, 17, BLUE_DARK, 'left', 800);
    // badge (right)
    ctx.font = '800 15px ' + SANS;
    var tlabel = lk.typeLabel;
    var tw = ctx.measureText(tlabel).width + 26;
    ctx.fillStyle = lk.type === 'focus' ? BLUE : BLUE_SOFT;
    roundRect(ctx, right - 22 - tw, boxTop + 14, tw, 30, 15); ctx.fill();
    if (lk.type !== 'focus') { ctx.strokeStyle = BLUE; ctx.lineWidth = 1.5; roundRect(ctx, right - 22 - tw, boxTop + 14, tw, 30, 15); ctx.stroke(); }
    reg(tlabel, right - 22 - tw + 13, boxTop + 35, 15, (lk.type === 'focus' ? '#F4F2EC' : BLUE_DARK), 'left', 800);
    if (lk.has) {
      bold(lk.pctTxt + '%', pad + 22, boxTop + 108, 52, INK, 'left', 0.6);
      ctx.font = '800 52px ' + SANS;
      var lw2 = ctx.measureText(lk.pctTxt + '%').width;
      var tx = pad + 22 + lw2 + 22;
      fitLabel('‘' + lk.rivalName + '’와 함께 언급된 답변 비율', tx, boxTop + 76, right - tx - 20, 21, 15, INK, 800, 'left');
      mono(lk.shared + ' ÷ (' + lk.self + ' + ' + lk.rival + ' − ' + lk.shared + ') = ' + lk.union + '답변 중 ' + lk.shared + '답변', tx, boxTop + 104, 14, INK2, 'left', 600);
      if (lk.median !== null) {
        reg('카테고리 중앙값 ' + lk.median.toFixed(1) + '% 대비 ' + (lk.delta >= 0 ? '+' : '') + lk.delta.toFixed(1) + '%p · 이 주제 ' + lk.n + '곳 중 ' + (lk.tied ? '공동 ' : '') + lk.rank + '위',
          tx, boxTop + 128, 14, MUTED, 'left', 500);
      }
      if (mom && mom.change_pct !== null && mom.change_pct !== undefined) {
        var msign = mom.change_pct >= 0 ? '+' : '';
        mono(mom.label + ' · 4주 ' + msign + mom.change_pct + '% · 변동폭 ' + mom.range_pct + '%', right - 22, boxTop + 128, 14, BLUE_DARK, 'right', 700);
      }
      var advLines = wrapClamp(ctx, lk.advice, cw - 44, 2);
      advLines.forEach(function (ln, i) { reg(ln, pad + 22, boxTop + 178 + i * 25, 17, INK, 'left', 600); });
    } else {
      reg('이번 주 동반 언급 1위 기록이 없어 4주 동반 언급 그래프 지수를 계산할 수 없어요.', pad + 22, boxTop + 76, 18, INK, 'left', 600);
      var adv0 = wrapClamp(ctx, lk.advice, cw - 44, 2);
      adv0.forEach(function (ln, i) { reg(ln, pad + 22, boxTop + 108 + i * 24, 16, INK2, 'left', 500); });
    }
    y = boxTop + boxH + 26;

    // ---- 5. 1분 자기소개 초안 (3문장)
    reg('1분 자기소개 초안 · 3문장', pad + 2, y + 14, 19, BLUE_DARK, 'left', 800);
    reg('칩 선택 반영', right, y + 14, 14, MUTED, 'right', 500);
    y += 28;
    var ansTop = y;
    var ansPad = 22;
    var sentMaxW = cw - ansPad * 2 - 42;
    ctx.font = '600 22px ' + SANS;
    var blocks = draft.map(function (s) { return wrapClamp(ctx, s, sentMaxW, 2); });
    var lineH = 32, sentGap = 10;
    var ansH = ansPad * 2;
    blocks.forEach(function (b) { ansH += b.length * lineH + sentGap; });
    ctx.fillStyle = CARD; roundRect(ctx, pad, ansTop, cw, ansH, 20); ctx.fill();
    ctx.strokeStyle = BLUE_LINE; ctx.lineWidth = 1.8; roundRect(ctx, pad, ansTop, cw, ansH, 20); ctx.stroke();
    var yy = ansTop + ansPad + 22;
    blocks.forEach(function (b, i) {
      ctx.fillStyle = BLUE;
      ctx.beginPath(); ctx.arc(pad + ansPad + 11, yy - 7, 12, 0, Math.PI * 2); ctx.fill();
      bold(String(i + 1), pad + ansPad + 11, yy - 1, 15, '#F4F2EC', 'center', 0.2);
      b.forEach(function (ln, k) { reg(ln, pad + ansPad + 40, yy + k * lineH, 22, INK, 'left', 600); });
      yy += b.length * lineH + sentGap;
    });
    y = ansTop + ansH + 26;

    // ---- 6. 3-turn result + keyword chips + tips
    var turnTxt = state.turns.map(function (turn, i) {
      return (state.answers[i] && state.answers[i].correct ? '✓ ' : '✗ ') + turn.label;
    }).join('   ');
    fitLabel('3턴 결과  ' + turnTxt, pad + 2, y, cw, 17, 12, INK2, 700, 'left');
    y += 14;
    var kwW = (cw - 16) / 3;
    kws.forEach(function (k, i) {
      var kx = pad + i * (kwW + 8);
      ctx.fillStyle = SOFT; roundRect(ctx, kx, y, kwW, 40, 13); ctx.fill();
      ctx.strokeStyle = LINE; ctx.lineWidth = 1.4; roundRect(ctx, kx, y, kwW, 40, 13); ctx.stroke();
      fitLabel(k, kx + 13, y + 26, kwW - 26, 17, 11, INK, 800, 'left');
    });
    y += 54;
    ctx.font = '500 16px ' + SANS;
    var tipTxt = tips.map(function (t) { return '· ' + t; }).join('  ');
    var tipLines = wrapClamp(ctx, tipTxt, cw, 2);
    tipLines.forEach(function (ln, i) { reg(ln, pad + 2, y + 14 + i * 22, 16, MUTED, 'left', 500); });

    // ---- 7. fixed footer
    var fy = 1198;
    hair(fy);
    bold('출처: GenRank.com', pad, fy + 38, 21, INK, 'left', 0.4);
    reg('측정 주 ' + cat.week_start + ' · 제' + SNAP.edition + '주 · 방법론 v' + cat.methodology_version, right, fy + 36, 15, MUTED, 'right', 500);
    reg('AI 언급 순위·경쟁사·묶임 지수는 GenRank.com API v2 실측(4주 그래프 2026-11-29~2026-12-20), 핵심 사업·실전 질문은 공개 정보 기반 참고용입니다.',
      pad, fy + 66, 13, MUTED, 'left', 400);
    var shortUrl = (CONFIG.baseUrl || '').replace(/^https?:\/\//, '');
    var brandMode = PAGE.mode === 'brand' && PAGE.categoryKey && PAGE.brandSlug;
    if (brandMode) shortUrl += 'c/' + PAGE.categoryKey + '/' + PAGE.brandSlug + '/';
    else shortUrl += '?company=' + encodeURIComponent(companyQueryId());
    var chTxt = '친구 도전장 · ?challenge=' + companyQueryId() + '&sync=' + pct + '&turns=' + correct;
    fitLabel(shortUrl, pad, fy + 96, cw - 280, 15, 10, MUTED, 500, 'left');
    fitLabel(chTxt, right, fy + 96, 280, 14, 10, MUTED, 500, 'right');
  }

  function savePng() {
    try {
      var canvas = document.createElement('canvas');
      drawReceiptCard(canvas);
      var qid = state.profile ? state.profile.id : (state.cat.key + '-' + state.brand.rank);
      var filename = 'interview-pass_' + qid + '.png';
      function download(url, revoke) {
        var a = document.createElement('a');
        a.href = url; a.download = filename;
        document.body.appendChild(a); a.click(); document.body.removeChild(a);
        if (revoke) setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
        setResultMsg('면접 패스 PNG를 저장했어요 (1080×1350).', false);
      }
      if (canvas.toBlob) {
        canvas.toBlob(function (blob) {
          if (!blob) { setResultMsg('이미지를 만들지 못했어요. 다시 시도해 주세요.', true); return; }
          download(URL.createObjectURL(blob), true);
        }, 'image/png');
      } else {
        download(canvas.toDataURL('image/png'), false);
      }
    } catch (e) {
      setResultMsg('면접 패스를 그리지 못했어요. (' + (e && e.message ? e.message : 'canvas 오류') + ')', true);
    }
  }

  function setResultMsg(text, warn) {
    var m = $('#result-msg');
    if (!m) return;
    m.textContent = text || '';
    m.className = 'result__msg' + (warn ? ' is-warn' : '');
  }

  // ------------------------------------------------------ snapshot / week check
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

  function showNotice(kind, text, actions, extraCls) {
    if (!noticeEl) return null;
    clear(noticeEl);
    var box = ce('div', 'notice ' + (kind === 'error' ? 'notice--error' : kind === 'warn' ? 'notice--warn' : kind === 'loading' ? 'notice--loading' : '') + (extraCls ? ' ' + extraCls : ''));
    if (extraCls && extraCls.indexOf('notice--offline') !== -1) box.id = 'offline-banner';
    box.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    if (kind === 'loading') box.appendChild(ce('span', 'spinner'));
    box.appendChild(ce('span', 'notice__text', text));
    (actions || []).forEach(function (a) {
      if (a.href) {
        var link = ce('a', 'notice__action', a.label);
        link.href = a.href; link.target = '_blank'; link.rel = 'noopener';
        box.appendChild(link);
      } else {
        var btn = ce('button', 'notice__action', a.label);
        btn.type = 'button';
        btn.addEventListener('click', a.onClick);
        box.appendChild(btn);
      }
    });
    if (kind !== 'loading') {
      var x = ce('button', 'notice__close', '닫기');
      x.type = 'button';
      x.addEventListener('click', function () { clear(noticeEl); });
      box.appendChild(x);
    }
    noticeEl.appendChild(box);
    return box;
  }

  function weekStartOf() {
    var p = kstParts();
    var d = new Date(Date.UTC(p.y, p.m, p.d));
    d.setUTCDate(d.getUTCDate() - d.getUTCDay());
    return d.toISOString().slice(0, 10);
  }

  function checkSnapshot() {
    var settled = false;
    var loadingTimer = setTimeout(function () {
      if (!settled) showLoadingNotice();
    }, 140);
    fetchJsonWithTimeout(PAGE.dataPath, FETCH_TIMEOUT_MS).then(function (snap) {
      settled = true; clearTimeout(loadingTimer);
      if (!snap || snap.schema !== 'ai-blind-draft/snapshot/v1' || !Array.isArray(snap.categories) || !snap.week_start) {
        showSnapshotFormatErrorNotice();
        return;
      }
      if (snap.week_start > SNAP.weekStart) {
        showNotice('warn', '새 스냅샷이 준비됐습니다: 측정 주 ' + snap.week_start + ' (지금 화면은 ' + SNAP.weekStart + ' 기준).', [
          { label: '새 판 열기', onClick: function () { location.reload(); } }
        ]);
        return;
      }
      var clockWeek = weekStartOf();
      if (clockWeek > SNAP.weekStart) {
        var dismissed = null;
        try { dismissed = window.sessionStorage.getItem(NOTICE_DISMISS_KEY); } catch (e) {}
        if (dismissed === clockWeek) return;
        var box = showNotice('warn', '새 측정 주(' + clockWeek + ')가 시작됐습니다. 이 화면은 ' + SNAP.weekStart + ' 스냅샷 기준이며, 새 스냅샷은 주간 갱신으로 올라옵니다.', [
          { label: 'GenRank.com 최신 순위 보기 ↗', href: (CATS[0] && CATS[0].gr_url) || 'https://www.genrank.com/ko-kr' },
          { label: '다시 시도', onClick: checkSnapshot }
        ]);
        if (box) {
          try {
            var x = box.querySelector('.notice__close');
            if (x) x.addEventListener('click', function () { try { window.sessionStorage.setItem(NOTICE_DISMISS_KEY, clockWeek); } catch (e) {} });
          } catch (e) {}
        }
        return;
      }
      clear(noticeEl);
    }, function (err) {
      settled = true; clearTimeout(loadingTimer);
      showSnapshotFailureNotice((err && err.message) ? err.message : '알 수 없는 오류');
    });
  }

  // ---------------------------------------------------- picker state panels
  function pickerStateHost() { return homeEl || $('main'); }
  function setPickerState(opts) {
    var old = $('#picker-state');
    if (old) old.parentNode.removeChild(old);
    if (!opts) return;
    var host = pickerStateHost();
    var panel = ce('section', 'statepanel ' + (opts.kind === 'loading' ? 'statepanel--loading' : 'statepanel--error'));
    panel.id = 'picker-state';
    panel.setAttribute('role', opts.kind === 'loading' ? 'status' : 'alert');
    if (opts.kind === 'loading') {
      var sk = ce('div', 'skel');
      sk.appendChild(ce('span', 'skel__bar'));
      sk.appendChild(ce('span', 'skel__bar skel__bar--short'));
      panel.appendChild(sk);
      panel.appendChild(ce('div', 'statepanel__text', opts.title || '회사 정보를 찾는 중이에요…'));
    } else {
      var t = ce('div', 'statepanel__text');
      t.appendChild(ce('b', null, opts.title || '잠시 문제가 생겼어요.'));
      t.appendChild(document.createTextNode(' ' + (opts.text || '')));
      panel.appendChild(t);
      var btns = ce('div', 'statepanel__buttons');
      (opts.buttons || []).forEach(function (b) {
        var el;
        if (b.href) {
          el = ce('a', 'btn btn--sm' + (b.primary ? ' btn--primary' : ''), b.label);
          el.href = b.href;
        } else {
          el = ce('button', 'btn btn--sm' + (b.primary ? ' btn--primary' : ''), b.label);
          el.type = 'button';
          el.addEventListener('click', b.onClick);
        }
        if (b.id) el.id = b.id;
        btns.appendChild(el);
      });
      panel.appendChild(btns);
    }
    var hero = host.querySelector('.hero');
    var hub = host.querySelector('#prep-hub');
    var anchor = hub || null;
    if (anchor) host.insertBefore(panel, anchor);
    else host.insertBefore(panel, hero ? hero.nextSibling : host.firstChild);
  }

  // =====================================================================
  // 오류·빈 상태 전용 핸들러 (README 「오류·빈 상태 처리」 표와 1:1)
  // =====================================================================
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
  function showCompanyLoadingPanel(q) {
    setPickerState({ kind: 'loading', title: '‘' + q + '’ 회사를 찾는 중이에요…' });
  }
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
  function showSnapshotFailureNotice(message) {
    return showNotice('error', '최신 스냅샷 확인 실패 — ' + (message || '알 수 없는 오류') +
      ' 오프라인 상태예요. 화면에 들어 있는 ' + SNAP.weekStart + ' 데이터로 면접은 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ], 'notice--offline');
  }
  function showSnapshotFormatErrorNotice() {
    return showNotice('error', '스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. 이 화면은 들어 있는 ' + SNAP.weekStart + ' 데이터로 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ]);
  }
  function showEmptyRivalsBlock(block) {
    block.appendChild(ce('p', 'block__sub', '이번 주에는 뚜렷한 동반 언급 상대가 없어요.'));
  }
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

  function initPickers() {
    var rndBtn = $('#btn-random-quiz');
    if (rndBtn) rndBtn.addEventListener('click', startRandomInterview);
    $$('.tab[data-tab]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var key = btn.getAttribute('data-tab');
        $$('.tab[data-tab]').forEach(function (b) {
          var on = b === btn;
          b.classList.toggle('is-active', on);
          b.setAttribute('aria-selected', on ? 'true' : 'false');
        });
        ['company', 'tech'].forEach(function (k) {
          var panel = $('#panel-' + k);
          if (panel) panel.hidden = (k !== key);
        });
      });
    });
    $$('.pick').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var catKey = btn.getAttribute('data-category');
        var entityId = btn.getAttribute('data-entity-id');
        var cat = findCat(catKey);
        if (!cat) return;
        var brand = null;
        for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].id === entityId) brand = cat.pool[i];
        if (brand) startInterview(cat, brand);
      });
    });
    $$('.pick__drill').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var catKey = btn.getAttribute('data-category');
        var entityId = btn.getAttribute('data-entity-id');
        var cat = findCat(catKey);
        if (!cat) return;
        var brand = null;
        for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].id === entityId) brand = cat.pool[i];
        if (brand) startDrill(cat, brand, { returnTo: 'home' });
      });
    });
    // v13: discovery cards → straight into that brand's 3-minute training
    // (discovery brands can sit in any of the 18 categories; non-embedded ones resolve from the cached snapshot)
    $$('.disc-go').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var cat = findCat(btn.getAttribute('data-category'));
        var eid = btn.getAttribute('data-entity-id');
        if (cat) {
          var brand = null;
          for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].id === eid) brand = cat.pool[i];
          if (brand) { startInterview(cat, brand); return; }
        }
        var q = btn.getAttribute('data-company-id');
        if (!q) return;
        showCompanyLoadingPanel(q);
        resolveCompanyFromSnapshot(q).then(function (hit) {
          if (hit) { setPickerState(null); startInterview(hit.cat, hit.brand); }
          else showCompanyNotFoundPanel(q);
        });
      });
    });
  }

  // =====================================================================
  // v11 심화 50문제+ 연습 → 최종 모의면접 피드백 (선택 모드, 기본 3턴은 그대로)
  // =====================================================================
  function ensureDrillRecord(qid, cat, brand) {
    if (!store.drills) store.drills = {};
    var d = store.drills[qid];
    if (!d || typeof d !== 'object') {
      d = { qid: qid, catKey: cat.key, brandId: brand.id, brandName: brand.name, answers: {}, index: 0, at: Date.now(), completed: false };
      store.drills[qid] = d;
    }
    if (!d.answers || typeof d.answers !== 'object') d.answers = {};
    return d;
  }
  function drillCountAnswered(questions, answers) {
    var n = 0;
    questions.forEach(function (q) { if (answers[q.id]) n += 1; });
    return n;
  }
  function persistDrill() {
    var d = state.drill;
    if (!d) return false;
    var rec = ensureDrillRecord(d.qid, d.cat, d.brand);
    rec.answers = d.answers;
    rec.index = d.index;
    rec.at = Date.now();
    rec.completed = drillCountAnswered(d.data.questions, d.answers) >= d.data.questions.length;
    return persist();
  }
  function drillStats(d) {
    var byTopic = {};
    DRILL_TOPICS.forEach(function (t) { byTopic[t.key] = { key: t.key, label: t.label, total: 0, answered: 0, correct: 0, pct: null }; });
    var total = 0, answered = 0, correct = 0;
    d.data.questions.forEach(function (q) {
      var t = byTopic[q.topic];
      t.total += 1; total += 1;
      var a = d.answers[q.id];
      if (a) {
        t.answered += 1; answered += 1;
        if (a.correct) { t.correct += 1; correct += 1; }
      }
    });
    var list = DRILL_TOPICS.map(function (t) {
      var o = byTopic[t.key];
      if (o.answered > 0) o.pct = Math.round((o.correct / o.answered) * 100);
      return o;
    });
    var answeredTopics = list.filter(function (t) { return t.answered > 0; });
    var strongest = null, weakest = null;
    answeredTopics.forEach(function (t) {
      if (!strongest || t.pct > strongest.pct) strongest = t;
      if (!weakest || t.pct < weakest.pct) weakest = t;
    });
    return {
      topics: list, total: total, answered: answered, correct: correct,
      pct: answered ? Math.round((correct / answered) * 100) : 0,
      strongest: strongest, weakest: weakest
    };
  }
  function startDrill(cat, brand, opts) {
    opts = opts || {};
    var profile = findProfile(cat, brand);
    var qid = profile ? profile.id : brand.slug;
    var data = buildDrill(cat, brand, profile);
    if (!data.questions.length) { toast('심화 문제를 만들지 못했어요.'); return; }
    var rec = ensureDrillRecord(qid, cat, brand);
    var answers = {};
    if (!opts.fresh && rec.answers && typeof rec.answers === 'object') {
      var byId = {};
      data.questions.forEach(function (q) { byId[q.id] = q; });
      Object.keys(rec.answers).forEach(function (k) { if (byId[k]) answers[k] = rec.answers[k]; });
    }
    var list = data.questions.slice();
    var review = false;
    var index = 0;
    if (opts.onlyWrong) {
      list = data.questions.filter(function (q) { return answers[q.id] && !answers[q.id].correct; });
      if (!list.length) { toast('다시 볼 틀린 문제가 없어요.'); return; }
      review = true;
      index = 0;
    } else if (!opts.fresh) {
      var firstUn = -1;
      for (var i = 0; i < list.length; i++) { if (!answers[list[i].id]) { firstUn = i; break; } }
      index = firstUn === -1 ? 0 : firstUn;
    }
    state.drill = {
      cat: cat, brand: brand, profile: profile, qid: qid, data: data,
      list: list, index: index, selected: null, answers: answers,
      review: review, returnTo: opts.returnTo || 'home', mode: 'quiz',
      resumed: !opts.fresh && !opts.onlyWrong && Object.keys(answers).length > 0
    };
    persistDrill();
    showOnly('drill');
    if (opts.onlyWrong) renderDrillQuestion();
    else if (!opts.fresh && drillCountAnswered(data.questions, answers) >= data.questions.length) renderDrillFeedback();
    else renderDrillQuestion();
    scrollTop();
  }
  function setDrillMsg(text, warn) {
    var el = $('#drill-msg');
    if (!el) { if (text) toast(text); return; }
    el.textContent = text || '';
    el.className = 'result__msg' + (warn ? ' is-warn' : '');
  }
  function renderDrillQuestion() {
    var d = state.drill;
    if (!d || !drillEl) return;
    d.mode = 'quiz';
    clear(drillEl);
    var q = d.list[d.index];
    var total = d.list.length;
    var ans = d.review ? null : (d.answers[q.id] || null);
    var pickedIdx = null;
    if (ans) { q.choices.forEach(function (c, i) { if (c.text === ans.picked) pickedIdx = i; }); }
    d.selected = pickedIdx;

    var head = ce('div', 'quiz__head');
    head.appendChild(ce('span', 'quiz__co', d.brand.name + ' · 심화 50문제+'));
    var cnt = ce('span', 'quiz__count', (d.review ? '오답 재도전 · ' : '') + '문항 ' + (d.index + 1) + ' / ' + total);
    cnt.id = 'drill-count';
    head.appendChild(cnt);
    drillEl.appendChild(head);

    var answeredFull = drillCountAnswered(d.data.questions, d.answers);
    var totalFull = d.data.questions.length;
    var prog = ce('div', 'progress');
    prog.setAttribute('role', 'progressbar');
    prog.setAttribute('aria-valuemin', '1');
    prog.setAttribute('aria-valuemax', String(total));
    prog.setAttribute('aria-valuenow', String(d.index + 1));
    prog.setAttribute('aria-label', '심화 문항 ' + (d.index + 1) + ' / ' + total);
    var fill = ce('span', 'progress__fill');
    fill.id = 'drill-progress-fill';
    fill.style.width = Math.max(2, Math.round((answeredFull / totalFull) * 100)) + '%';
    prog.appendChild(fill);
    drillEl.appendChild(prog);

    var ptxt = ce('p', 'drill__progressnote',
      '전체 ' + totalFull + '문항 중 ' + answeredFull + '문항 완료' + (d.resumed ? ' · 저장된 진행을 이어서 하고 있어요' : ''));
    ptxt.id = 'drill-progress-note';
    drillEl.appendChild(ptxt);

    var topicsEl = ce('div', 'drilltopics');
    topicsEl.id = 'drill-topics';
    topicsEl.setAttribute('aria-label', '심화 주제 5개');
    DRILL_TOPICS.forEach(function (t) {
      var chip = ce('span', 'drilltopic' + (t.key === q.topic ? ' is-active' : ''), t.label);
      chip.setAttribute('data-topic', t.key);
      topicsEl.appendChild(chip);
    });
    drillEl.appendChild(topicsEl);

    var card = ce('div', 'dquestion');
    card.id = 'drill-card';
    var badgeRow = ce('div', 'dquestion__badges');
    badgeRow.appendChild(ce('span', 'drilltopic drilltopic--solid', q.topicLabel));
    var sb = ce('span', 'srcbadge ' + (q.source === 'profile' ? 'srcbadge--profile' : 'srcbadge--genrank'), drillSourceLabel(q));
    sb.id = 'drill-source-badge';
    badgeRow.appendChild(sb);
    card.appendChild(badgeRow);
    var hq = ce('h2', 'quiz__q', q.question);
    hq.id = 'drill-question';
    card.appendChild(hq);
    var ctx = ce('p', 'quiz__context', q.context || '');
    ctx.id = 'drill-context';
    card.appendChild(ctx);

    var choicesEl = ce('div', 'choices');
    choicesEl.id = 'drill-choices';
    choicesEl.setAttribute('role', 'group');
    choicesEl.setAttribute('aria-label', '심화 문항 보기');
    var marks = ['A', 'B', 'C', 'D', 'E'];
    q.choices.forEach(function (c, i) {
      var btn = ce('button', 'choice');
      btn.type = 'button';
      btn.setAttribute('data-choice-index', String(i));
      btn.appendChild(ce('span', 'choice__mark', marks[i] || String(i + 1)));
      btn.appendChild(ce('span', 'choice__text', c.text));
      btn.addEventListener('click', function () { answerDrill(i); });
      choicesEl.appendChild(btn);
    });
    card.appendChild(choicesEl);

    var fb = ce('div', 'feedback');
    fb.id = 'drill-feedback';
    fb.hidden = true;
    fb.setAttribute('aria-live', 'polite');
    var fbt = ce('p', 'feedback__title', '');
    fbt.id = 'drill-feedback-title';
    var fbx = ce('p', 'feedback__text', '');
    fbx.id = 'drill-feedback-text';
    fb.appendChild(fbt); fb.appendChild(fbx);
    card.appendChild(fb);
    drillEl.appendChild(card);

    var acts = ce('div', 'drill__actions');
    acts.id = 'drill-actions';
    var prev = ce('button', 'btn btn--sm', '← 이전');
    prev.type = 'button'; prev.id = 'drill-prev';
    prev.disabled = d.index === 0;
    prev.addEventListener('click', function () {
      if (d.index > 0) { d.index -= 1; d.selected = null; renderDrillQuestion(); scrollTop(); }
    });
    var next = ce('button', 'btn-cta', d.index === d.list.length - 1 ? (d.review ? '복습 피드백 보기' : '최종 피드백 보기') : '다음 문항');
    next.type = 'button'; next.id = 'drill-next';
    next.disabled = d.selected === null;
    next.addEventListener('click', nextDrill);
    var jumpWrap = ce('label', 'drill__jumpwrap', '문항 이동');
    jumpWrap.setAttribute('for', 'drill-jump');
    var jump = ce('select', 'drill__jump');
    jump.id = 'drill-jump';
    jump.setAttribute('aria-label', '문항 번호로 바로 이동');
    for (var ji = 0; ji < total; ji++) {
      var opt = ce('option', null, (ji + 1) + ' / ' + total);
      opt.value = String(ji);
      if (ji === d.index) opt.selected = true;
      jump.appendChild(opt);
    }
    jump.addEventListener('change', function () {
      var v = parseInt(jump.value, 10);
      if (isFinite(v) && v >= 0 && v < total) { d.index = v; d.selected = null; renderDrillQuestion(); scrollTop(); }
    });
    jumpWrap.appendChild(jump);
    var fbBtn = ce('button', 'btn btn--sm', '바로 최종 모의면접 피드백 보기 →');
    fbBtn.type = 'button'; fbBtn.id = 'btn-drill-feedback';
    fbBtn.addEventListener('click', openDrillFeedback);
    var quit = ce('button', 'btn btn--sm btn--ghost', '나가기 (진행 저장)');
    quit.type = 'button'; quit.id = 'btn-drill-quit';
    quit.addEventListener('click', exitDrill);
    acts.appendChild(prev);
    acts.appendChild(next);
    acts.appendChild(jumpWrap);
    acts.appendChild(fbBtn);
    acts.appendChild(quit);
    drillEl.appendChild(acts);

    var msg = ce('p', 'result__msg', '');
    msg.id = 'drill-msg';
    msg.setAttribute('aria-live', 'polite');
    drillEl.appendChild(msg);

    if (ans && pickedIdx !== null) {
      $$('#drill-choices .choice').forEach(function (btn, i) {
        btn.disabled = true;
        btn.classList.add('is-locked');
        if (q.choices[i].correct) btn.classList.add('is-correct');
        if (i === pickedIdx && !q.choices[i].correct) btn.classList.add('is-wrong');
      });
      if (fb && fbt && fbx) {
        fb.hidden = false;
        fb.className = 'feedback feedback--' + (ans.correct ? 'ok' : 'bad');
        fbt.textContent = ans.correct ? '정답이에요!' : '아쉬워요 — 정답은 ‘' + q.choices[q.answerIndex].text + '’';
        fbx.textContent = q.explain;
      }
    }
  }
  function answerDrill(idx) {
    var d = state.drill;
    if (!d || d.selected !== null) return;
    var q = d.list[d.index];
    var picked = q.choices[idx];
    if (!picked) return;
    d.selected = idx;
    var correct = !!picked.correct;
    d.answers[q.id] = { correct: correct, picked: picked.text, at: Date.now() };
    d.resumed = false;
    persistDrill();
    $$('#drill-choices .choice').forEach(function (btn, i) {
      btn.disabled = true;
      btn.classList.add('is-locked');
      if (q.choices[i].correct) btn.classList.add('is-correct');
      if (i === idx && !correct) btn.classList.add('is-wrong');
    });
    var fb = $('#drill-feedback');
    var ft = $('#drill-feedback-title');
    var fx = $('#drill-feedback-text');
    if (fb && ft && fx) {
      fb.hidden = false;
      fb.className = 'feedback feedback--' + (correct ? 'ok' : 'bad');
      ft.textContent = correct ? '정답이에요!' : '아쉬워요 — 정답은 ‘' + q.choices[q.answerIndex].text + '’';
      fx.textContent = q.explain;
    }
    var next = $('#drill-next');
    if (next) {
      next.disabled = false;
      next.textContent = d.index === d.list.length - 1 ? (d.review ? '복습 피드백 보기' : '최종 피드백 보기') : '다음 문항';
      try { next.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
    var answeredFull = drillCountAnswered(d.data.questions, d.answers);
    var pn = $('#drill-progress-note');
    if (pn) pn.textContent = '전체 ' + d.data.questions.length + '문항 중 ' + answeredFull + '문항 완료';
    var fill = $('#drill-progress-fill');
    if (fill) fill.style.width = Math.max(2, Math.round((answeredFull / d.data.questions.length) * 100)) + '%';
  }
  function nextDrill() {
    var d = state.drill;
    if (!d || d.selected === null) return;
    if (d.index < d.list.length - 1) {
      d.index += 1;
      d.selected = null;
      persistDrill();
      renderDrillQuestion();
      scrollTop();
    } else {
      openDrillFeedback();
    }
  }
  function openDrillFeedback() {
    var d = state.drill;
    if (!d) return;
    var st = drillStats(d);
    if (st.answered < DRILL_MIN_FEEDBACK) {
      setDrillMsg('최소 ' + DRILL_MIN_FEEDBACK + '문항에 답하면 최종 모의면접 피드백이 열려요 (현재 ' + st.answered + '/' + DRILL_MIN_FEEDBACK + ').', true);
      return;
    }
    renderDrillFeedback();
  }
  function exitDrill() {
    var d = state.drill;
    if (!d) { showOnly('home'); return; }
    persistDrill();
    var back = d.returnTo;
    state.drill = null;
    if (back === 'result' && state.cat && state.brand && state.finished && resultEl && resultEl.childNodes.length) {
      showOnly('result');
    } else if (back === 'quiz' && state.cat && state.brand && state.turns.length && !state.finished) {
      showOnly('quiz');
      renderTurn();
    } else {
      showOnly('home');
    }
    scrollTop();
  }
  function drillAnalysisLines(d, st) {
    var lines = [];
    var by = {};
    st.topics.forEach(function (t) { by[t.key] = t; });
    var bias = biasInfo(d.brand);
    if (by.bias.answered > 0 && by.bias.pct < 100 && bias) {
      if (bias.equal) {
        lines.push('언급 지표 문항 정답률이 ' + by.bias.pct + '%예요. AI ' + bias.total + '곳이 모두 ' + bias.maxM + '회씩 언급해 차이가 0 — 고르게 언급된다는 점을 먼저 기억해 두세요.');
      } else {
        lines.push('언급 지표 문항 정답률이 ' + by.bias.pct + '%예요. ‘' + bias.high.label + '’(' + bias.maxM + '/' + bias.trials + ') · ‘' + bias.low.label + '’(' + bias.minM + '/' + bias.trials + ') 차이(' + biasShortText(bias) + ')를 먼저 기억해 두세요.');
      }
    }
    if (by.rival.answered > 0 && by.rival.pct < 100) {
      if (d.brand.co_top && d.brand.co_top.name) {
        lines.push('동반 언급 문항 정답률이 ' + by.rival.pct + '%예요. ' + qj(d.brand.name, '은', '는') + ' ' + qj(d.brand.co_top.name, '과', '와') + ' 답변 ' + d.brand.co_top.answers + '개에서 함께 언급됐어요 — 면접에서 ‘' + d.brand.co_top.name + '’ 대비 차별점을 준비하세요.');
      } else {
        lines.push('동반 언급 문항 정답률이 ' + by.rival.pct + '%예요. 이번 주 ‘' + d.brand.name + '’의 동반 언급 1위 기록은 없고, 같은 카테고리 순위 이웃이 기준이에요.');
      }
    }
    if (by.compare.answered > 0 && by.compare.pct < 100) {
      var trC = trendInfo(d.brand);
      lines.push('카테고리 비교 정답률이 ' + by.compare.pct + '%예요. 이번 주 ' + qj(d.brand.name, '은', '는') + ' ' + d.cat.name + ' ' + d.brand.rank + '위 · ' + fmt1(d.brand.score) + '점 (' + trC.long + ')을 먼저 외워 두세요.');
    }
    if (by.weekly.answered > 0 && by.weekly.pct < 100) {
      var insW = dataInsight(d.cat, d.brand);
      var t4 = insW.trend4;
      var tail = t4 ? ('최근 4주 점수는 ' + fmt1(t4.first.score) + ' → ' + fmt1(t4.last.score) + '점 (' + delta4Text(t4.delta) + ')') : ('이번 주 ' + d.brand.rank + '위');
      lines.push('주간 흐름 정답률이 ' + by.weekly.pct + '%예요. 지난주 대비 ' + (insW.sd ? sdText(insW.sd) : '—') + ' · ' + tail + ' — 흐름을 한 문장으로 말해 보세요.');
    }
    if (by.core.answered > 0 && by.core.pct < 100) {
      if (d.profile && d.profile.summary) lines.push('면접 핵심 정답률이 ' + by.core.pct + '%예요. ' + d.profile.summary + ' 이 1줄을 먼저 외워 두세요.');
      else lines.push('면접 핵심 정답률이 ' + by.core.pct + '%예요. ' + dataInsight(d.cat, d.brand).line);
    }
    if (!lines.length) {
      lines.push('응답한 ' + st.answered + '문항을 모두 맞혔어요. 남은 ' + Math.max(0, st.total - st.answered) + '문항까지 풀면 이 회사 데이터를 면접 전날 그대로 말할 수 있어요.');
    }
    return lines.slice(0, 5);
  }
  function drillPredictedQuestions(d, st) {
    var out = [];
    var bias = biasInfo(d.brand);
    var tr = trendInfo(d.brand);
    var ins = dataInsight(d.cat, d.brand);
    function add(src, text) {
      if (out.length < 3 && text && !out.some(function (o) { return o.text === text; })) out.push({ source: src, text: text });
    }
    var first = st.weakest ? st.weakest.key : 'bias';
    var order = [first, 'bias', 'rival', 'weekly', 'compare', 'core'].filter(function (k, i, a) { return a.indexOf(k) === i; });
    order.forEach(function (k) {
      if (out.length >= 3) return;
      if (k === 'bias' && bias) {
        if (bias.equal) add('genrank', 'AI ' + bias.total + '곳이 ' + qj(d.brand.name, '을', '를') + ' 모두 ' + bias.maxM + '회씩 언급했어요. 이 데이터를 면접에서 시장 관심도 근거로 어떻게 말하면 좋을까요?');
        else if (bias.minM === 0) add('genrank', qj(bias.low.label, '은', '는') + ' ' + bias.trials + '번 중 0회, ' + qj(bias.high.label, '은', '는') + ' ' + bias.maxM + '회 언급했어요. 이 차이를 면접 답변에서 어떻게 설명하면 좋을까요?');
        else add('genrank', qj(bias.high.label, '이', '가') + ' ' + bias.maxM + '/' + bias.trials + '회, ‘' + bias.low.label + '’ ' + bias.minM + '/' + bias.trials + '회로 ' + qj(d.brand.name, '을', '를') + ' 언급했어요. 이 데이터를 1분 답변에 어떻게 넣으면 좋을까요?');
      } else if (k === 'rival') {
        if (d.brand.co_top && d.brand.co_top.name) add('genrank', qj(d.brand.name, '은', '는') + ' ' + qj(d.brand.co_top.name, '과', '와') + ' AI 답변 ' + d.brand.co_top.answers + '개에서 함께 언급됐어요. ‘' + d.brand.co_top.name + '’ 대비 ‘' + d.brand.name + '’만의 차별점은 무엇인가요?');
        else if (ins.peer) add('genrank', '이번 주 ' + qj(d.brand.name, '은', '는') + ' 같은 카테고리 순위 이웃 ‘' + ins.peer.name + '’(' + ins.peer.rank + '위)와 ' + ins.gapAbs + '점 차예요. ‘' + ins.peer.name + '’ 대비 차별점은 무엇인가요?');
      } else if (k === 'compare' || k === 'weekly') {
        add('genrank', '이번 주 ' + qj(d.brand.name, '은', '는') + ' ' + d.cat.name + ' ' + d.brand.rank + '위 · ' + fmt1(d.brand.score) + '점(' + tr.long + ')이에요. 다음 주에도 이 흐름이 이어질까요? 그 이유는요?');
      } else if (k === 'core') {
        if (d.profile && d.profile.q4) add('profile', d.profile.q4.question.replace('{rival}', d.brand.co_top ? d.brand.co_top.name : (d.profile.q4.rival || '경쟁사')));
        else add('genrank', '면접관이 “이번 주 AI 답변에서 ' + qj(d.brand.name, '은', '는') + ' 어떤 회사로 기억되나요?”라고 묻는다면 한 문장으로 답해 보세요.');
      }
    });
    if (out.length < 3 && d.profile && d.profile.q4) add('profile', d.profile.q4.question.replace('{rival}', d.brand.co_top ? d.brand.co_top.name : (d.profile.q4.rival || '경쟁사')));
    if (out.length < 3 && d.profile && d.profile.q1) add('profile', d.profile.q1.question);
    if (out.length < 3) add('genrank', '이번 주 ‘' + d.brand.name + '’의 AI 언급 순위와 지난주 대비 변동을 한 문장으로 말해 보세요.');
    return out.slice(0, 3);
  }
  function drillFeedbackText(d, st, analysis, predicted) {
    var L = [];
    L.push('[심화 50문제+ 최종 모의면접 피드백] ' + d.brand.name);
    L.push('- 완료: ' + st.answered + ' / ' + st.total + '문항 · 정답 ' + st.correct + '개 · 정답률 ' + st.pct + '%');
    st.topics.forEach(function (t) {
      L.push('- ' + t.label + ': ' + (t.answered ? (t.correct + '/' + t.answered + ' · ' + t.pct + '%') : '미응답'));
    });
    L.push('- 가장 강한 영역: ' + (st.strongest ? st.strongest.label + ' (' + st.strongest.pct + '%)' : '—') + ' · 가장 약한 영역: ' + (st.weakest ? st.weakest.label + ' (' + st.weakest.pct + '%)' : '—'));
    L.push('- 피드백:');
    analysis.forEach(function (a) { L.push('  · ' + a); });
    L.push('- 모의면접 예상 질문 3선:');
    predicted.forEach(function (q, i) { L.push('  ' + (i + 1) + '. [' + (q.source === 'profile' ? '공개 정보 기반' : 'GenRank 실측') + '] ' + q.text); });
    L.push('- 출처: GenRank.com API v2 실측 (측정 주 ' + d.cat.week_start + ') · 공개 정보 기반 참고 · 3턴 실전 훈련은 기본 모드에서');
    L.push('- 페이지: ' + brandPageUrl(d.cat, d.brand));
    return L.join('\n');
  }
  function buildDrillPrintSheet(d, st, analysis, predicted) {
    var art = ce('article', 'print-sheet');
    art.id = 'drill-print-sheet';
    var head = ce('header', 'print-sheet__head');
    head.appendChild(ce('p', 'print-sheet__kicker', '심화 50문제+ 최종 모의면접 피드백 · 면접 패스'));
    head.appendChild(ce('h2', 'print-sheet__title', d.brand.name));
    head.appendChild(ce('p', 'print-sheet__meta', st.answered + ' / ' + st.total + '문항 완료 · 정답 ' + st.correct + '개 · 정답률 ' + st.pct + '% · 측정 주 ' + d.cat.week_start));
    art.appendChild(head);
    var s1 = ce('section', 'print-sheet__sec');
    s1.appendChild(ce('h3', null, '주제별 정답률'));
    var ul = ce('ul');
    st.topics.forEach(function (t) {
      var li = ce('li', null, t.label + ': ' + (t.answered ? (t.correct + '/' + t.answered + ' (' + t.pct + '%)') : '미응답'));
      ul.appendChild(li);
    });
    s1.appendChild(ul);
    art.appendChild(s1);
    var s2 = ce('section', 'print-sheet__sec');
    s2.appendChild(ce('h3', null, '취약 패턴 기반 피드백'));
    var ul2 = ce('ul');
    analysis.forEach(function (a) { ul2.appendChild(ce('li', null, a)); });
    s2.appendChild(ul2);
    art.appendChild(s2);
    var s3 = ce('section', 'print-sheet__sec');
    s3.appendChild(ce('h3', null, '모의면접 예상 질문 3선'));
    var ol = ce('ol', 'print-sheet__list');
    predicted.forEach(function (q) {
      var li = ce('li', null, '[' + (q.source === 'profile' ? '공개 정보 기반' : 'GenRank 실측') + '] ' + q.text);
      ol.appendChild(li);
    });
    s3.appendChild(ol);
    art.appendChild(s3);
    var foot = ce('p', 'print-sheet__foot', '출처: GenRank.com API v2 실측 (측정 주 ' + d.cat.week_start + ' · 방법론 v' + d.cat.methodology_version + ') · 공개 정보 기반 참고 · ' + brandPageUrl(d.cat, d.brand));
    art.appendChild(foot);
    return art;
  }
  function renderDrillFeedback() {
    var d = state.drill;
    if (!d || !drillEl) return;
    d.mode = 'feedback';
    clear(drillEl);
    var st = drillStats(d);
    var analysis = drillAnalysisLines(d, st);
    var predicted = drillPredictedQuestions(d, st);

    var head = ce('div', 'quiz__head');
    head.appendChild(ce('span', 'quiz__co', d.brand.name + ' · 심화 50문제+ 피드백'));
    var cnt = ce('span', 'quiz__count', st.answered + ' / ' + st.total + ' 완료');
    cnt.id = 'drill-feedback-count';
    head.appendChild(cnt);
    drillEl.appendChild(head);

    var fhead = ce('div', 'drillfh');
    fhead.id = 'drill-feedback-view';
    var fl = ce('div');
    fl.appendChild(ce('p', 'result__kicker', '최종 모의면접 피드백'));
    var fc = ce('h2', 'result__co', d.brand.name);
    fc.id = 'drill-feedback-company';
    fl.appendChild(fc);
    var cov = ce('p', 'result__comment', st.answered + ' / ' + st.total + '문항 완료 · 정답 ' + st.correct + '개 · 정답률 ' + st.pct + '%' +
      (st.answered < st.total ? ' (일부 문항 기준 — 이어서 풀면 더 정확해져요)' : ' (전체 문항 완료)'));
    cov.id = 'drill-feedback-coverage';
    fl.appendChild(cov);
    fhead.appendChild(fl);
    var big = ce('div', 'drillfh__score' + (st.pct === 100 ? ' is-perfect' : st.pct >= 70 ? ' is-good' : ''), st.pct + '%');
    big.id = 'drill-feedback-score';
    big.setAttribute('role', 'img');
    big.setAttribute('aria-label', '심화 정답률 ' + st.pct + '%');
    fhead.appendChild(big);
    drillEl.appendChild(fhead);

    if (st.answered < st.total) {
      var note = ce('p', 'drill__progressnote', '현재 ' + st.answered + ' / ' + st.total + '문항 기준 피드백이에요 · 최소 ' + DRILL_MIN_FEEDBACK + '문항부터 열려요.');
      note.id = 'drill-feedback-note';
      drillEl.appendChild(note);
    }

    var tb = ce('div', 'topicbars');
    tb.id = 'drill-topic-bars';
    tb.setAttribute('aria-label', '주제별 정답률');
    st.topics.forEach(function (t) {
      var row = ce('div', 'topicbar'
        + (st.strongest && st.strongest.key === t.key && t.answered > 0 ? ' is-strong' : '')
        + (st.weakest && st.weakest.key === t.key && t.answered > 0 && st.weakest.pct < 100 ? ' is-weak' : ''));
      row.setAttribute('data-topic', t.key);
      row.setAttribute('data-pct', t.pct === null ? '' : String(t.pct));
      row.appendChild(ce('span', 'topicbar__name', t.label));
      var tr = ce('span', 'topicbar__track');
      var fl2 = ce('span', 'topicbar__fill');
      fl2.style.width = (t.pct || 0) + '%';
      tr.appendChild(fl2);
      row.appendChild(tr);
      row.appendChild(ce('span', 'topicbar__val', t.answered ? (t.correct + '/' + t.answered + ' · ' + t.pct + '%') : '미응답'));
      tb.appendChild(row);
    });
    drillEl.appendChild(tb);

    var sw = ce('p', 'drill__sw', '가장 강한 영역: ' + (st.strongest ? st.strongest.label + ' (' + st.strongest.pct + '%)' : '—') +
      ' · 가장 약한 영역: ' + (st.weakest ? st.weakest.label + ' (' + st.weakest.pct + '%)' : '—'));
    sw.id = 'drill-strongest-weakest';
    drillEl.appendChild(sw);

    var an = ce('section', 'drill__section');
    an.id = 'drill-analysis';
    an.appendChild(ce('p', 'block__label', '취약 패턴 기반 모의면접 피드백'));
    var anList = ce('ul', 'analysislist');
    analysis.forEach(function (line) {
      var li = ce('li', 'analysisline', line);
      anList.appendChild(li);
    });
    an.appendChild(anList);
    drillEl.appendChild(an);

    var pq = ce('section', 'drill__section');
    pq.id = 'drill-predicted';
    pq.appendChild(ce('p', 'block__label', '모의면접 예상 질문 3선'));
    var pqList = ce('ol', 'predlist');
    predicted.forEach(function (q) {
      var li = ce('li', 'predq');
      var badge = ce('span', 'srcbadge ' + (q.source === 'profile' ? 'srcbadge--profile' : 'srcbadge--genrank'), q.source === 'profile' ? '공개 정보 기반' : 'GenRank 실측');
      li.appendChild(badge);
      li.appendChild(document.createTextNode(' '));
      li.appendChild(ce('span', 'predq__text', q.text));
      pqList.appendChild(li);
    });
    pq.appendChild(pqList);
    drillEl.appendChild(pq);

    var acts = ce('div', 'drill__actions');
    acts.id = 'drill-feedback-actions';
    var bWrong = ce('button', 'btn btn--sm btn--primary', '틀린 문제만 다시');
    bWrong.type = 'button'; bWrong.id = 'btn-drill-retry-wrong';
    var wrongN = d.data.questions.filter(function (q) { return d.answers[q.id] && !d.answers[q.id].correct; }).length;
    if (!wrongN) bWrong.disabled = true;
    bWrong.addEventListener('click', function () { startDrill(d.cat, d.brand, { returnTo: d.returnTo, onlyWrong: true }); });
    acts.appendChild(bWrong);
    if (st.answered < st.total) {
      var bCont = ce('button', 'btn btn--sm btn--primary', '이어서 계속 풀기');
      bCont.type = 'button'; bCont.id = 'btn-drill-continue';
      bCont.addEventListener('click', function () {
        var firstUn = -1;
        for (var i = 0; i < d.list.length; i++) { if (!d.answers[d.list[i].id]) { firstUn = i; break; } }
        if (firstUn === -1) { toast('모든 문항에 답했어요'); return; }
        d.index = firstUn; d.selected = null; d.review = false;
        renderDrillQuestion(); scrollTop();
      });
      acts.appendChild(bCont);
    }
    var bBack = ce('button', 'btn btn--sm', '3턴 실전 훈련으로');
    bBack.type = 'button'; bBack.id = 'btn-drill-back3';
    bBack.addEventListener('click', function () {
      state.drill = null;
      if (state.finished && state.turns.length && resultEl && resultEl.childNodes.length) { showOnly('result'); scrollTop(); }
      else startInterview(d.cat, d.brand);
    });
    var bCopy = ce('button', 'btn btn--sm', '피드백 요약 복사');
    bCopy.type = 'button'; bCopy.id = 'btn-drill-copy';
    bCopy.addEventListener('click', function () {
      var txt = drillFeedbackText(d, st, analysis, predicted);
      copyText(txt, function () { setDrillMsg('피드백 요약을 복사했어요 (' + txt.split('\n').length + '줄).', false); toast('피드백 요약 복사됨'); },
        function () { setDrillMsg('복사하지 못했어요. 피드백 인쇄로 출력해 주세요.', true); });
    });
    var bPrint = ce('button', 'btn btn--sm', '피드백 인쇄');
    bPrint.type = 'button'; bPrint.id = 'btn-drill-print';
    bPrint.addEventListener('click', function () {
      try {
        document.body.classList.add('drill-print');
        window.print();
        setTimeout(function () { document.body.classList.remove('drill-print'); }, 800);
      } catch (e) { document.body.classList.remove('drill-print'); }
    });
    acts.appendChild(bBack);
    acts.appendChild(bCopy);
    acts.appendChild(bPrint);
    drillEl.appendChild(acts);

    var msg = ce('p', 'result__msg', '');
    msg.id = 'drill-msg';
    msg.setAttribute('aria-live', 'polite');
    drillEl.appendChild(msg);

    var note = ce('p', 'result__note',
      '심화 문항은 캐시된 GenRank.com API v2 실측(측정 주 ' + d.cat.week_start + ' · 방법론 v' + d.cat.methodology_version +
      ')과 공개 정보 기반 참고 자료로 자동 생성했어요. 새 API 호출은 없습니다.');
    note.id = 'drill-feedback-note2';
    drillEl.appendChild(note);
    drillEl.appendChild(buildDrillPrintSheet(d, st, analysis, predicted));
    scrollTop();
  }

  // ------------------------------------------------------------------- startup
  try {
    var params = new URLSearchParams(location.search);
    var chSlug = params.get('challenge');
    var qCompany = params.get('company');
    var chOpened = false;
    if (chSlug) {
      var chSync = parseInt(params.get('sync'), 10);
      var chTurns = parseInt(params.get('turns'), 10);
      if (!isFinite(chSync) || chSync < 0) chSync = 0;
      if (chSync > 100) chSync = 100;
      if (!isFinite(chTurns) || chTurns < 0) chTurns = Math.round(chSync / 100 * TOTAL_TURNS);
      if (chTurns > TOTAL_TURNS) chTurns = TOTAL_TURNS;
      state.challenge = { slug: chSlug, sync: chSync, turns: chTurns };
      // Resolve the challenged company (inside embedded CATS) so the banner can name it.
      var chHit = resolveCompany(chSlug);
      if (chHit) { state.cat = chHit.cat; state.brand = chHit.brand; }
    }

    initPickers();
    initEinkTabs();
    initVoiceSession();
    initRivalSession();
    touchVisit();
    renderPrepHub();
    if (!STORE_OK) showStorageDisabledPanel();

    if (PAGE.mode === 'brand') {
      var bcat = findCat(PAGE.categoryKey) || CATS[0];
      var bbrand = null;
      if (bcat) {
        for (var bi = 0; bi < bcat.pool.length; bi++) {
          if (bcat.pool[bi].id === PAGE.brandId || bcat.pool[bi].slug === PAGE.brandSlug) bbrand = bcat.pool[bi];
        }
      }
      if (bcat && bbrand) {
        startInterview(bcat, bbrand);
        renderChallengeBanner();
        var bDrillBtn = $('#btn-open-drill-brand');
        if (bDrillBtn) {
          bDrillBtn.addEventListener('click', function () { startDrill(bcat, bbrand, { returnTo: 'quiz' }); });
        }
      }
    } else if (qCompany) {
      openCompanyByQuery(qCompany.trim());
      renderChallengeBanner();
    } else if (state.challenge) {
      // challenge link without ?company= → open the challenged company directly
      renderChallengeBanner();
      var chHit2 = resolveCompany(state.challenge.slug);
      if (chHit2) { startInterview(chHit2.cat, chHit2.brand); chOpened = true; }
      else {
        resolveCompanyFromSnapshot(state.challenge.slug).then(function (hit3) {
          if (hit3) { startInterview(hit3.cat, hit3.brand); renderChallengeBanner(); }
        });
      }
    }

    checkSnapshot();
  } catch (err) {
    try {
      var mainEl = $('main') || document.body;
      var p = ce('section', 'statepanel statepanel--error');
      p.id = 'boot-state';
      p.setAttribute('role', 'alert');
      var t = ce('div', 'statepanel__text');
      t.appendChild(ce('b', null, '앱을 시작하지 못했어요.'));
      t.appendChild(document.createTextNode(' ' + (err && err.message ? err.message : '') + ' 새로고침하거나 홈으로 돌아가 주세요.'));
      p.appendChild(t);
      var btns = ce('div', 'statepanel__buttons');
      var retry = ce('button', 'btn btn--sm', '다시 시도');
      retry.type = 'button'; retry.addEventListener('click', function () { location.reload(); });
      var home = ce('a', 'btn btn--sm btn--primary', '홈으로');
      home.href = (PAGE && PAGE.homeHref) ? PAGE.homeHref : './index.html';
      btns.appendChild(retry); btns.appendChild(home);
      p.appendChild(btns);
      mainEl.insertBefore(p, mainEl.firstChild);
    } catch (e) { /* ignore */ }
  }
})();
