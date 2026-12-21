/* AI 면접 퀴즈 · 면접 전날, 우리 회사 30초 퀴즈 (v9) — client quiz logic (vanilla JS, no dependencies)
 *
 * Flow: pick a company -> 4 questions (1 핵심 사업·특징 / 2 함께 언급되는 경쟁사 /
 * 3 최근 AI 언급 추세 / 4 면접 실전 포인트) -> 면접 전날 요약 카드 + 1080x1350 PNG
 * -> 데이터로 찾은 면접 포인트 / 바로 이어서 할 일 / 내 면접 준비함(localStorage).
 *
 * v7 adds: each of the 144 brands has its own static page (dist/c/{cat}/{slug}/,
 * PAGE.mode === 'brand'). The page's SSR facts stay readable without JavaScript,
 * and with JavaScript on, the app resolves the brand from the embedded payload
 * and immediately opens its 4-question quiz. The clean brand URL is kept as the
 * share/PNG address (no ?company= query). The result screen links back to the
 * brand page and the home/category cards link to it via PAGE.brandPages.
 *
 * Honest data split (never blurred):
 *   - GenRank.com API v2 실측 (data/snapshot.json): 이번 주 순위·점수, 지난주 대비 변동,
 *     함께 언급되는 경쟁사(답변 수), AI 6곳 언급 수. -> Q2, Q3, 결과 카드 지표, 면접 포인트.
 *   - 공개 정보 기반 참고 (src/company_profiles.json): 핵심 사업·키워드 요약,
 *     Q1 핵심 사업 문제, Q4 모의 면접 연습 질문.
 *   - Any entity in any of the 18 categories without a curated profile gets
 *     honestly GenRank-derived Q1/Q2/Q4 (no invented company facts).
 *
 * v5 adds:
 *   - 「데이터로 찾은 면접 포인트」: score gap (pts + %), co-mention answers, AI 6곳 중
 *     동시 언급 수, 지난주 대비 변동, one-line interview point, inline comparison bars.
 *     Everything is computed from the cached snapshot; zero new API calls.
 *   - localStorage 「내 면접 준비함」: wrong-answer review queue, saved company with
 *     interview D-day + 3-item checklist, previous-attempt comparison, 1-line memo.
 *   - Result next steps: retry wrong answers / challenge co-mentioned rival / memo.
 *   - Friendly loading, error and localStorage-disabled states.
 *
 * v6 adds:
 *   - Cross-model insight inside 「데이터로 찾은 면접 포인트」: AI 6곳 언급 편차
 *     (brand.surfaces[] max/min + how many AIs are above/below the brand's own average)
 *     and a 4-week score trend inline SVG sparkline from brand.history[] (last 4 weeks).
 *     Both are omitted silently when the snapshot lacks the needed values.
 *   - First-visit revisit hint bar (틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics)
 *     in the empty prep hub; it gives way to the saved prep card after saving.
 *
 * v8 adds (real interview-eve actions, zero new API calls):
 *   - Home 「오늘 밤 3분 리허설 코스」 random button (#btn-random-quiz) that jumps
 *     straight into one featured company's 4-question quiz.
 *   - Result 「면접 전날 실전 액션」: RFC 5545 .ics review-calendar download built in
 *     the browser from real snapshot values + the D-day input (default tomorrow),
 *     a clean text cheatsheet copy, and a print-only A4 black-and-white 1-page
 *     cheatsheet (@media print) with company, rank, rival, wrong questions, memo.
 *
 * v9 adds (no new API calls):
 *   - Error/empty-state proof: four dedicated handlers, grouped in one section
 *     (오류·빈 상태 전용 핸들러) — showLoadingNotice / showCompanyLoadingPanel (로딩 중 안내),
 *     showCompanyNotFoundPanel (?company=unknown), showSnapshotFailureNotice +
 *     showSnapshotFormatErrorNotice (스냅샷 fetch 실패), showStorageDisabledPanel
 *     (localStorage 저장 불가), plus showEmptyRivalsBlock (동반 언급 0 빈 상태).
 *   - Result top 3-cell strip 「이 회사에서 확인한 GenRank 실측 요약」 (#result-summary):
 *     이번 주 순위·점수 / 1위 경쟁사 & 동반 언급 수 / 지난주 대비 변동 — all from
 *     dataInsight(cat, brand) so every number is the cached snapshot value.
 *   - First-visit prep hub hint shortened so the home first viewport shows the 6 company
 *     cards immediately (the 3-step rehearsal course stays cleanly below the grid).
 *
 * Never renders cited source domains on the result cards, and never uses
 * misleading recommendation-frequency copy.
 */
(function () {
  'use strict';

  var TOTAL_Q = 4;
  var FETCH_TIMEOUT_MS = 6000;
  var NOTICE_DISMISS_KEY = 'ai-interview-quiz:notice-dismissed';
  var STORE_KEY = 'ai-interview-quiz:v5:store';
  var BANNED_WORDS = ['필립모리스', 'kt&g', 'bat', '담배'];
  var STEPS = ['핵심 사업·특징', '함께 언급되는 경쟁사', '최근 AI 언급 추세', '면접 실전 포인트'];
  var CHECKLIST = [
    { key: 'core', label: '핵심 사업 암기' },
    { key: 'rival', label: '경쟁사 차별점 정리' },
    { key: 'answer', label: '모의 질문 답변 작성' }
  ];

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
    return false; // Latin/digit names read naturally with 와/를/가/는
  }
  function withParticle(word, vowelForm, consForm) {
    return word + (hasBatchim(word) ? consForm : vowelForm);
  }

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
  function pickDistractors(list, k, seedStr) {
    if (!list.length) return [];
    var order = shuffledOrder(list.length, seedStr);
    return order.slice(0, k).map(function (i) { return list[i]; });
  }
  function nearestFrom(list, target, k, seedStr) {
    var tie = {};
    list.forEach(function (v) { tie[v] = fnv1a(seedStr + ':' + v) % 101; });
    var arr = list.slice();
    arr.sort(function (a, b) {
      return Math.abs(a - target) - Math.abs(b - target) || tie[a] - tie[b];
    });
    return arr.slice(0, k);
  }
  function nearestRanks(brand, k, seedStr) {
    var others = [];
    for (var r = 1; r <= 8; r++) if (r !== brand.rank) others.push(r);
    return nearestFrom(others, brand.rank, k, seedStr);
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

  // -------------------------------------------- v5 data-derived interview insight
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
  // v6: AI 6곳 언급 편차 — how the brand's mentions spread across the 6 AI surfaces
  // (brand.surfaces[] is the cached matrix row for this brand). Returns null when <2 rows.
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
      total: list.length,
      active: active,
      low: list.length - active,
      spread: maxS.mentions - minS.mentions,
      max: maxS,
      min: minS,
      avg: avg,
      list: list
    };
  }
  // v6: last 4 measured weeks of brand.history[] with valid scores -> sparkline points.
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
  // How many of the AI surfaces (6) mention BOTH brands (from the cached matrix cells).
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
  // All values below are derived ONLY from the cached snapshot.json values.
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
        line = '‘' + brand.name + '’와 ‘' + peer.name + '’가 AI 답변 ' + answers +
          '개에서 함께 언급됐어요. 점수는 ' + gapAbs + '점(' + pctAbs + '%) 앞서요. 면접에서 ‘' + peer.name + '’ 대비 차별점을 준비하세요.';
      } else {
        line = '‘' + brand.name + '’와 ‘' + peer.name + '’가 AI 답변 ' + answers +
          '개에서 함께 언급됐어요. 점수는 ‘' + peer.name + '’가 ' + gapAbs + '점(' + pctAbs +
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
  // v6: inline 4-week sparkline (1-color coral SVG path, values straight from trend4Of).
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
      viewBox: '0 0 ' + g.W + ' ' + g.H,
      role: 'img',
      focusable: 'false',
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
  function emptyStore() { return { v: 5, wrong: {}, prep: {}, attempts: {}, notes: {} }; }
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
  function recordWrong(entry, q, qIndex) {
    if (!STORE_OK) return;
    store.wrong[q.seedId] = {
      seedId: q.seedId,
      qid: entry.qid || qidFor(entry.cat, entry.brand),
      catKey: entry.cat.key,
      brandId: entry.brand.id,
      brandName: entry.brand.name,
      qIndex: typeof qIndex === 'number' ? qIndex : 0,
      question: q.question,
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
    cat: null,
    brand: null,
    profile: null,
    questions: [],
    index: 0,
    selected: null,
    answers: [],
    score: 0,
    finished: false,
    review: null,
    wrongQ: [],
    prevAttempt: null,
    restored: false
  };

  var homeEl = $('#home-view') || $('#picker-wrap');
  var quizEl = $('#quiz-view');
  var resultEl = $('#result-view');
  var noticeEl = $('#notice-root');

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

  // -------------------------------------------------------- question builders
  function q1Profile(p, brand) {
    var q = p.q1;
    return {
      kicker: q.kicker || '핵심 사업·특징',
      question: q.question,
      choices: q.choices.slice(),
      answerIndex: q.answer,
      explain: q.explain,
      seedId: p.id + ':q1',
      source: 'profile'
    };
  }
  function q1Generic(cat, brand) {
    var wrong = nearestRanks(brand, 3, 'q1:' + cat.key + ':' + brand.id + ':near');
    return {
      kicker: 'GenRank 순위',
      question: '‘' + cat.name + '’ 카테고리에서 ' + brand.name + '의 이번 주 순위는?',
      choices: [brand.rank + '위'].concat(wrong.map(function (r) { return r + '위'; })),
      answerIndex: 0,
      explain: 'GenRank.com 측정 주 ' + cat.week_start + ' 기준 ' + brand.name + '의 순위는 ' + cat.name + ' ' + brand.rank + '위 · ' + fmt1(brand.score) + '점이에요.',
      seedId: cat.key + ':' + brand.id + ':q1',
      source: 'genrank'
    };
  }
  function coAnswerBetween(cat, brand, name) {
    var best = 0;
    (cat.co_pairs || []).forEach(function (e) {
      if ((e.a === brand.id && e.b_name === name) || (e.b === brand.id && e.a_name === name)) {
        if (e.answers > best) best = e.answers;
      }
    });
    return best;
  }
  function q2CoMention(cat, brand) {
    var rival = brand.co_top.name;
    var rivalAnswers = brand.co_top.answers || 0;
    // Hard distractors: the rivals most often co-mentioned with this brand in the
    // same GenRank category, then the closest ranked neighbors in that category.
    // A brand tied with (or above) co_top is left out so the answer stays unambiguous.
    var pool = cat.pool.filter(function (b) {
      if (b.name === brand.name || b.name === rival || isBanned(b.name)) return false;
      return coAnswerBetween(cat, brand, b.name) < rivalAnswers;
    });
    var seedBase = 'q2:' + cat.key + ':' + brand.id;
    var tie = {};
    pool.forEach(function (b) { tie[b.name] = fnv1a(seedBase + ':tie:' + b.id) % 101; });
    pool.sort(function (x, y) {
      return coAnswerBetween(cat, brand, y.name) - coAnswerBetween(cat, brand, x.name)
        || Math.abs(x.rank - brand.rank) - Math.abs(y.rank - brand.rank)
        || tie[x.name] - tie[y.name];
    });
    var wrong = pool.slice(0, 3).map(function (b) { return b.name; });
    return {
      kicker: '함께 언급되는 경쟁사',
      question: 'AI 검색에서 ' + withParticle(brand.name, '와', '과') + ' 가장 자주 함께 언급되는 경쟁사는?',
      choices: [rival].concat(wrong),
      answerIndex: 0,
      explain: 'GenRank.com 이번 주 데이터에서 ' + withParticle(brand.name, '와', '과') + ' ‘' + rival + '’' + (hasBatchim(rival) ? '이' : '가') +
        ' 답변 ' + brand.co_top.answers + '개에서 함께 언급됐어요.',
      seedId: cat.key + ':' + brand.id + ':q2',
      source: 'genrank'
    };
  }
  function q2Coverage(cat, brand) {
    var total = brand.ai_surfaces_total;
    var cur = brand.ai_surfaces;
    var opts = [];
    for (var n = 1; n <= total; n++) if (n !== cur) opts.push(n);
    var wrong = nearestFrom(opts, cur, 3, 'q2:' + cat.key + ':' + brand.id + ':near');
    return {
      kicker: 'AI 언급 범위',
      question: '이번 주 AI ' + total + '곳 중 ' + withParticle(brand.name, '를', '을') + ' 언급한 곳은 몇 곳일까요?',
      choices: [cur + '곳'].concat(wrong.map(function (n) { return n + '곳'; })),
      answerIndex: 0,
      explain: 'GenRank.com 이번 주 데이터에서 AI ' + total + '곳 중 ' + cur + '곳이 ' + withParticle(brand.name, '를', '을') +
        ' 언급했어요 (답변 ' + brand.mentions_total + '/' + brand.trials_total + '회).',
      seedId: cat.key + ':' + brand.id + ':q2',
      source: 'genrank'
    };
  }
  function q2(cat, brand) {
    return brand.co_top && brand.co_top.name ? q2CoMention(cat, brand) : q2Coverage(cat, brand);
  }
  // Q3: exact this-week rank + last-week movement (4 choices), from real GenRank data.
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
    var seedBase = cat.key + ':' + brand.id + ':q3';
    var rng = lcg(fnv1a(seedBase + ':move'));
    var R = brand.rank;
    var others = [];
    for (var r = 1; r <= 8; r++) if (r !== R) others.push(r);
    var tie = {};
    others.forEach(function (n) { tie[n] = fnv1a(seedBase + ':rank:' + n) % 101; });
    others.sort(function (a, b) {
      return Math.abs(a - R) - Math.abs(b - R) || tie[a] - tie[b];
    });
    var near = others.slice(0, 4);
    var order = shuffledOrder(near.length, seedBase + ':picks');
    var ranks = order.slice(0, 3).map(function (i) { return near[i]; }).sort(function (a, b) { return a - b; });
    // Never use the true movement word for a distractor; mix up/down/same (or all three for new).
    var avail = ['up', 'down', 'same'].filter(function (k) { return k !== trueKind; });
    var bag;
    if (avail.length >= 3) {
      bag = shuffledOrder(3, seedBase + ':kinds').map(function (i) { return avail[i]; });
    } else {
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
  function q3(cat, brand) {
    var tr = q3Trend(brand);
    var prev = tr.prev;
    var right = q3Label(brand.rank, tr.kind, tr.step);
    var wrong = q3WrongLabels(cat, brand, tr.kind);
    var explain = prev === null
      ? '지난주 순위 기록 없이 이번 주 ' + brand.rank + '위 신규 진입 · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.'
      : (tr.kind === 'same'
        ? '지난주 ' + prev + '위 → 이번 주 ' + brand.rank + '위 (지난주와 같은 ' + brand.rank + '위 유지) · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.'
        : '지난주 ' + prev + '위 → 이번 주 ' + brand.rank + '위 (' + tr.step + '계단 ' + (tr.kind === 'up' ? '상승' : '하락') +
          ') · GenRank.com 점수 ' + fmt1(brand.score) + '점 · 측정 주 ' + cat.week_start + '.');
    return {
      kicker: '최근 AI 언급 추세',
      question: '이번 주 ' + brand.name + '의 AI 언급 순위와 지난주 대비 변동을 가장 정확하게 고른 것은?',
      choices: [right].concat(wrong),
      answerIndex: 0,
      explain: explain,
      seedId: cat.key + ':' + brand.id + ':q3',
      source: 'genrank'
    };
  }
  function q4Profile(p, brand) {
    var q = p.q4;
    return {
      kicker: '면접 실전 포인트',
      question: q.question.replace('{rival}', brand.co_top.name),
      choices: q.choices.slice(),
      answerIndex: q.answer,
      explain: q.explain,
      seedId: p.id + ':q4',
      source: 'profile'
    };
  }
  function q4Generic(cat, brand) {
    var total = brand.ai_surfaces_total;
    var surfs = [];
    for (var n = 1; n <= total; n++) if (n !== brand.ai_surfaces) surfs.push(n);
    var wr = nearestRanks(brand, 3, 'q4r:' + cat.key + ':' + brand.id + ':near');
    var ws = nearestFrom(surfs, brand.ai_surfaces, 3, 'q4s:' + cat.key + ':' + brand.id + ':near');
    var choices = ['이번 주 ' + brand.rank + '위 · AI ' + total + '곳 중 ' + brand.ai_surfaces + '곳 언급'];
    for (var i = 0; i < 3; i++) {
      choices.push('이번 주 ' + wr[i] + '위 · AI ' + total + '곳 중 ' + ws[i % ws.length] + '곳 언급');
    }
    var tr = trendInfo(brand);
    return {
      kicker: '면접 실전 포인트',
      question: '면접에서 ‘' + cat.name + ' 분야에서 ' + brand.name + '의 최근 AI 언급 흐름’을 묻는다면, GenRank.com 실측과 맞는 말은?',
      choices: choices,
      answerIndex: 0,
      explain: 'GenRank.com 실측: ' + withParticle(brand.name, '는', '은') + ' 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' +
        surfsText(brand) + ' · ' + tr.long + '. 면접에서는 이 문장을 그대로 말하면 돼요.',
      seedId: cat.key + ':' + brand.id + ':q4',
      source: 'genrank'
    };
  }
  function q4(cat, brand, profile) {
    if (profile && profile.q4 && brand.co_top && brand.co_top.name === profile.q4.rival) {
      return q4Profile(profile, brand);
    }
    return q4Generic(cat, brand);
  }

  function buildQuestions(cat, brand, profile) {
    var qs = [
      profile ? q1Profile(profile, brand) : q1Generic(cat, brand),
      q2(cat, brand),
      q3(cat, brand),
      q4(cat, brand, profile)
    ];
    qs.forEach(function (q, qi) {
      var order = shuffledOrder(q.choices.length, 'shuffle:' + q.seedId + ':' + qi);
      var shuffled = order.map(function (i) { return { text: q.choices[i], correct: i === q.answerIndex }; });
      q.choices = shuffled;
      q.answerIndex = shuffled.map(function (c) { return c.correct; }).indexOf(true);
    });
    return qs;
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

  // ---------------------------------------------------------------- quiz view
  function showOnly(which) {
    if (homeEl) homeEl.hidden = which !== 'home';
    if (quizEl) quizEl.hidden = which !== 'quiz';
    if (resultEl) resultEl.hidden = which !== 'result';
  }
  function activeEntry() {
    if (state.review && state.review.length) {
      var e = state.review[state.index];
      return { cat: e.cat, brand: e.brand, profile: e.profile, q: e.q };
    }
    return { cat: state.cat, brand: state.brand, profile: state.profile, q: state.questions[state.index] };
  }
  function activeTotal() { return state.review ? state.review.length : state.questions.length; }

  function startQuiz(cat, brand) {
    setPickerState(null);
    clear(noticeEl);
    state.cat = cat;
    state.brand = brand;
    state.profile = findProfile(cat, brand);
    state.questions = buildQuestions(cat, brand, state.profile);
    state.index = 0;
    state.selected = null;
    state.answers = [];
    state.score = 0;
    state.finished = false;
    state.review = null;
    state.wrongQ = [];
    state.prevAttempt = null;
    state.restored = false;
    setCompanyQuery(companyQueryId());
    showOnly('quiz');
    renderQuestion();
    scrollTop();
  }

  function renderQuestion() {
    clear(quizEl);
    var entry = activeEntry();
    var q = entry.q;
    var n = state.index + 1;
    var total = activeTotal();

    var head = ce('div', 'quiz__head');
    var coTxt = entry.brand.name + (state.review ? ' · 오답 복습' : '');
    head.appendChild(ce('span', 'quiz__co', coTxt));
    head.appendChild(ce('span', 'quiz__count', n + ' / ' + total));
    head.lastChild.id = 'quiz-count';
    quizEl.appendChild(head);

    var prog = ce('div', 'progress');
    prog.setAttribute('role', 'progressbar');
    prog.setAttribute('aria-valuemin', '1');
    prog.setAttribute('aria-valuemax', String(total));
    prog.setAttribute('aria-valuenow', String(n));
    prog.setAttribute('aria-label', '문제 ' + n + ' / ' + total);
    var fill = ce('span', 'progress__fill');
    fill.id = 'progress-fill';
    fill.style.width = Math.round((n / total) * 100) + '%';
    prog.appendChild(fill);
    quizEl.appendChild(prog);

    var kick = ce('p', 'quiz__kicker', (state.review ? '오답 복습 · ' : n + '번 · ') + q.kicker);
    kick.id = 'quiz-kicker';
    quizEl.appendChild(kick);
    var hq = ce('h2', 'quiz__q', q.question);
    hq.id = 'quiz-question';
    quizEl.appendChild(hq);

    var choicesEl = ce('div', 'choices');
    choicesEl.id = 'quiz-choices';
    choicesEl.setAttribute('role', 'group');
    choicesEl.setAttribute('aria-label', '보기');
    var marks = ['A', 'B', 'C', 'D', 'E'];
    q.choices.forEach(function (c, i) {
      var btn = ce('button', 'choice');
      btn.type = 'button';
      btn.setAttribute('data-choice-index', String(i));
      btn.appendChild(ce('span', 'choice__mark', marks[i] || String(i + 1)));
      btn.appendChild(ce('span', 'choice__text', c.text));
      btn.addEventListener('click', function () { answerQuestion(i); });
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
    fb.appendChild(fbt); fb.appendChild(fbx);
    quizEl.appendChild(fb);

    var acts = ce('div', 'quiz__actions');
    var next = ce('button', 'btn-cta', '다음 문제');
    next.type = 'button';
    next.id = 'btn-next';
    next.disabled = true;
    next.addEventListener('click', nextQuestion);
    var quit = ce('button', 'btn-reset', state.review ? '복습 그만두기' : '다른 회사 고르기');
    quit.type = 'button';
    quit.id = 'btn-quit';
    quit.addEventListener('click', goHome);
    acts.appendChild(next);
    acts.appendChild(quit);
    quizEl.appendChild(acts);
  }

  function answerQuestion(choiceIdx) {
    if (state.selected !== null || !state.questions.length && !(state.review && state.review.length)) return;
    var entry = activeEntry();
    var q = entry.q;
    var picked = q.choices[choiceIdx];
    if (!picked) return;
    state.selected = choiceIdx;
    var correct = !!picked.correct;
    state.answers.push({ correct: correct, seedId: q.seedId });
    if (correct) state.score += 1;

    if (state.review) {
      var cur = state.review[state.index];
      if (correct) removeWrong(q.seedId);
      else recordWrong(entry, q, cur.qIndex);
    } else {
      var qid = companyQueryId();
      if (correct) removeWrong(q.seedId);
      else {
        recordWrong({ cat: entry.cat, brand: entry.brand, profile: entry.profile, qid: qid }, q, state.index);
        var already = state.wrongQ.some(function (w) { return w.seedId === q.seedId; });
        if (!already) state.wrongQ.push({ seedId: q.seedId, qIndex: state.index });
      }
    }

    $$('#quiz-choices .choice').forEach(function (btn, i) {
      btn.disabled = true;
      btn.classList.add('is-locked');
      if (q.choices[i].correct) btn.classList.add('is-correct');
      if (i === choiceIdx && !correct) btn.classList.add('is-wrong');
    });

    var fb = $('#quiz-feedback');
    var ft = $('#feedback-title');
    var fx = $('#feedback-text');
    if (fb && ft && fx) {
      fb.hidden = false;
      fb.className = 'feedback ' + (correct ? 'feedback--ok' : 'feedback--bad');
      ft.textContent = correct ? '정답이에요!' : '아쉬워요 — 정답은 ‘' + q.choices[q.answerIndex].text + '’';
      fx.textContent = q.explain;
    }
    var next = $('#btn-next');
    if (next) {
      next.disabled = false;
      next.textContent = state.index === activeTotal() - 1 ? (state.review ? '복습 결과 보기' : '결과 카드 보기') : '다음 문제';
      try { next.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
  }

  function nextQuestion() {
    if (state.selected === null) return;
    if (state.index < activeTotal() - 1) {
      state.index += 1;
      state.selected = null;
      renderQuestion();
      scrollTop();
    } else if (state.review) {
      finishReview();
    } else {
      finishQuiz();
    }
  }

  function latestAttempt(qid) {
    var list = store.attempts[qid] || [];
    return list.length ? list[list.length - 1] : null;
  }

  function finishQuiz() {
    state.finished = true;
    state.review = null;
    var qid = companyQueryId();
    var flags = state.answers.map(function (a) { return !!a.correct; });
    var list = (store.attempts[qid] || []).slice();
    var prev = list.length ? list[list.length - 1] : null;
    state.prevAttempt = prev;
    var att = {
      at: new Date().toISOString(), weekStart: SNAP.weekStart, rank: state.brand.rank,
      score: state.brand.score, quizScore: state.score, total: TOTAL_Q, flags: flags
    };
    list.push(att);
    if (list.length > 5) list = list.slice(list.length - 5);
    store.attempts[qid] = list;
    persist();
    showOnly('result');
    renderResult();
    renderPrepHub();
    scrollTop();
  }

  function finishReview() {
    state.finished = true;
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
    badge.setAttribute('aria-label', total + '문제 중 ' + correctOnes + '문제 정답');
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
    var sum = ce('p', 'result__note', total + '개 오답 중 ' + correctOnes + '개를 맞혔어요. 맞힌 문제는 복습 큐에서 지워지고, 틀린 문제는 남아 있어요.');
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
    scrollTop();
  }

  function beginReview(entries) {
    state.review = entries;
    state.index = 0;
    state.selected = null;
    state.answers = [];
    state.score = 0;
    state.finished = false;
    state.wrongQ = [];
    state.prevAttempt = null;
    state.restored = false;
    state.cat = entries[0].cat;
    state.brand = entries[0].brand;
    state.profile = entries[0].profile;
    state.questions = buildQuestions(entries[0].cat, entries[0].brand, entries[0].profile);
    try { setCompanyQuery(null); } catch (e) { /* ignore */ }
    showOnly('quiz');
    renderQuestion();
    scrollTop();
  }

  function wrongEntriesFromCurrent() {
    var out = [];
    var qid = companyQueryId();
    state.questions.forEach(function (q, i) {
      var flagged = state.wrongQ.some(function (w) { return w.seedId === q.seedId; });
      if (flagged && store.wrong[q.seedId]) {
        out.push({ cat: state.cat, brand: state.brand, profile: state.profile, qid: qid, q: q, qIndex: i });
      }
    });
    return out;
  }

  function goHome() {
    if (PAGE && PAGE.mode === 'brand') { location.href = PAGE.homeHref || PAGE.categoryHref || '../../index.html'; return; }
    state.finished = false;
    state.review = null;
    state.cat = null; state.brand = null; state.profile = null; state.questions = [];
    state.wrongQ = []; state.prevAttempt = null; state.restored = false;
    setPickerState(null);
    setCompanyQuery(null);
    showOnly('home');
    renderPrepHub();
    scrollTop();
  }
  function goHomeAction() {
    if (PAGE && (PAGE.mode === 'category' || PAGE.mode === 'brand') && PAGE.homeHref) { location.href = PAGE.homeHref; return; }
    goHome();
  }

  // ------------------------------------------------------ company resolution
  function resolveCompany(q) {
    // 1) curated profile id
    if (PROFILES[q]) {
      var p = PROFILES[q];
      var cat = findCat(p.category);
      if (cat) {
        for (var i = 0; i < cat.pool.length; i++) {
          if (cat.pool[i].name === p.name) return { cat: cat, brand: cat.pool[i] };
        }
      }
    }
    // 2) any entity in the categories embedded on this page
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

  // Resolve a stored reference (prep item / wrong item) to cat + brand.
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
    if (hit) { setPickerState(null); startQuiz(hit.cat, hit.brand); return; }
    // v9 ① 로딩 중 안내 → 스냅샷에서 회사를 찾는 동안 스켈레톤 패널
    showCompanyLoadingPanel(q);
    resolveCompanyFromSnapshot(q).then(function (hit2) {
      if (hit2) { setPickerState(null); startQuiz(hit2.cat, hit2.brand); return; }
      // v9 ② 없는 회사 주소 (?company=unknown) → 전용 오류 패널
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
        var qs = buildQuestions(r.cat, r.brand, prof);
        var q = null, qi = -1;
        for (var k = 0; k < qs.length; k++) {
          if (qs[k].seedId === it.seedId) { q = qs[k]; qi = k; }
        }
        if (!q) { qi = Math.min(it.qIndex || 0, qs.length - 1); q = qs[qi]; }
        if (!q) return;
        entries.push({ cat: r.cat, brand: r.brand, profile: prof, qid: qidFor(r.cat, r.brand), q: q, qIndex: qi });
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
    showNotice('loading', '저장한 회사 퀴즈를 여는 중이에요…', []);
    resolveRef({ qid: qid, catKey: prep.catKey, brandId: prep.brandId }).then(function (r) {
      clear(noticeEl);
      if (!r) {
        showNotice('error', '저장한 회사 정보를 찾지 못했어요. 스냅샷이 바뀌었을 수 있어요.', [
          { label: '다시 시도', onClick: function () { openPrepQuiz(qid); } },
          { label: '홈으로', onClick: goHomeAction }
        ]);
        return;
      }
      startQuiz(r.cat, r.brand);
    });
  }

  function startRestored(cat, brand, profile, att, list) {
    state.cat = cat;
    state.brand = brand;
    state.profile = profile || findProfile(cat, brand);
    state.questions = buildQuestions(cat, brand, state.profile);
    state.index = state.questions.length - 1;
    state.selected = null;
    state.answers = (att && Array.isArray(att.flags) ? att.flags : [true, true, true, true]).map(function (c) { return { correct: !!c }; });
    state.score = att ? att.quizScore : 0;
    state.wrongQ = [];
    if (att && Array.isArray(att.flags)) {
      state.questions.forEach(function (q, i) { if (!att.flags[i]) state.wrongQ.push({ seedId: q.seedId, qIndex: i }); });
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
  function scoreComment(score) {
    if (score === TOTAL_Q) return '완벽해요! 이 카드만 다시 보고 면접에 들어가요.';
    if (score >= TOTAL_Q - 1) return '좋아요! 틀린 1문제만 다시 눈에 익혀 두세요.';
    if (score >= 2) return '절반을 잡았어요. 아래 요약 카드를 한 번 더 읽어 보세요.';
    return '괜찮아요. 아래 요약 카드로 핵심만 다시 외워요.';
  }
  function blockEl(label, tag) {
    var b = ce('div', 'block');
    var l = ce('p', 'block__label');
    l.appendChild(document.createTextNode(label));
    if (tag) l.appendChild(ce('span', 'block__tag', tag));
    b.appendChild(l);
    return b;
  }
  function practiceQuestion() {
    var q = state.questions[TOTAL_Q - 1];
    var keywords = q.choices[q.answerIndex].text;
    return { question: q.question, keywords: keywords, tip: q.explain, source: q.source };
  }

  function renderResult() {
    clear(resultEl);
    var cat = state.cat, brand = state.brand, p = state.profile;
    var tr = trendInfo(brand);
    var rivals = coMentionsFor(cat, brand);
    var score = state.score;
    var oq = practiceQuestion();
    var ins = dataInsight(cat, brand);
    var qid = companyQueryId();

    // ---- head: score badge + company
    var head = ce('div', 'result__head');
    var badgeCls = 'scorebadge' + (score === TOTAL_Q ? ' scorebadge--perfect' : score >= 3 ? ' scorebadge--good' : '');
    var badge = ce('div', badgeCls, score + ' / ' + TOTAL_Q);
    badge.id = 'result-score';
    badge.setAttribute('role', 'img');
    badge.setAttribute('aria-label', '4문제 중 ' + score + '문제 정답');
    head.appendChild(badge);
    var hl = ce('div', 'result__headline');
    hl.appendChild(ce('p', 'result__kicker', '면접 전날 요약 카드'));
    var h2 = ce('h2', 'result__co', brand.name);
    h2.id = 'result-company';
    hl.appendChild(h2);
    var cm = ce('p', 'result__comment', scoreComment(score));
    cm.id = 'result-comment';
    hl.appendChild(cm);
    head.appendChild(hl);
    resultEl.appendChild(head);

    // ---- v9: 결과 최상단 「이 회사에서 확인한 GenRank 실측 요약」 3칸
    //  ① 이번 주 순위·점수  ② 1위 경쟁사 & 동반 언급 수  ③ 지난주 대비 변동
    //  세 칸 모두 dataInsight(cat, brand)가 캐시된 스냅샷에서 계산한 값만 쓴다(새 API 호출 0).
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
    resultEl.appendChild(sum);

    // ---- 1. 핵심 사업·키워드 (curated) or GenRank 실측 요약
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

    // ---- 2-3. 경쟁사 + AI 언급 현황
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
      // v9 ⑤ 빈 상태 — 동반 언급 상대 0곳
      showEmptyRivalsBlock(b2);
    }
    grid.appendChild(b2);

    var b3 = blockEl('이번 주 AI 언급 현황', 'GenRank 실측');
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

    // ---- 4. v5 데이터로 찾은 면접 포인트 (all numbers derived from cached snapshot)
    var bIns = blockEl('데이터로 찾은 면접 포인트', 'GenRank 실측');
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

    var ev = ce('div', 'insight__ev');
    ev.id = 'insight-evidence';
    var sdChip = ce('span', 'evchip');
    sdChip.id = 'insight-wow';
    sdChip.appendChild(document.createTextNode('지난주 대비 '));
    sdChip.appendChild(ce('b', null, ins.sd ? sdText(ins.sd) : '—'));
    ev.appendChild(sdChip);
    ev.appendChild(ce('span', 'evchip', '이번 주 ' + brand.rank + '위 · ' + tr.word));
    if (ins.peer) {
      if (ins.relation === 'co') {
        ev.appendChild(ce('span', 'evchip', '‘' + ins.peer.name + '’ 답변 ' + ins.answers + '개 동반 언급'));
      } else {
        ev.appendChild(ce('span', 'evchip', '순위 이웃 ‘' + ins.peer.name + '’와 ' + ins.gapAbs + '점 차'));
      }
      ev.appendChild(ce('span', 'evchip', 'AI ' + ins.both.total + '곳 중 ' + ins.both.both + '곳이 두 회사 모두 언급'));
    }
    if (ins.extra) {
      var exGap = Math.abs(brand.score - ins.extra.score).toFixed(1);
      ev.appendChild(ce('span', 'evchip', ins.extra.rank + '위 ‘' + ins.extra.name + '’와 ' + exGap + '점 차'));
    }
    // ---- v6 cross-model insight: AI 6곳 언급 편차 + 최근 4주 점수 추세 (inline SVG)
    var sp = ins.aiSpread, t4 = ins.trend4;
    if (sp || t4) {
      var cross = ce('div', 'crossgrid');
      cross.id = 'insight-cross';
      if (sp) {
        var cAi = ce('div', 'crosscard');
        cAi.id = 'insight-ai-spread';
        cAi.appendChild(ce('p', 'crosscard__label', 'AI ' + sp.total + '곳 언급 편차'));
        var aiMain = sp.spread === 0
          ? 'AI ' + sp.total + '곳 모두 ' + sp.max.mentions + '회 언급 (편차 0건)'
          : 'AI ' + sp.total + '곳 중 ' + sp.active + '곳은 적극 언급, ' + sp.low + '곳은 상대적으로 낮음 (편차 ' + sp.spread + '건)';
        var aiLine = ce('p', 'crosscard__main', aiMain);
        aiLine.id = 'ai-spread-line';
        cAi.appendChild(aiLine);
        var aiDetail = sp.spread === 0
          ? 'AI별 언급 횟수가 같아 편차가 없어요.'
          : '가장 많이 ' + sp.max.label + ' ' + sp.max.mentions + '회 · 가장 적게 ' + sp.min.label + ' ' + sp.min.mentions + '회';
        var aiSub = ce('p', 'crosscard__sub', aiDetail);
        aiSub.id = 'ai-spread-detail';
        cAi.appendChild(aiSub);
        if (sp.spread > 0) {
          cAi.appendChild(ce('p', 'crosscard__tip', '면접 전 공식 보도·기술 블로그 요약으로 낮은 AI 언급을 보완해 두세요.'));
        }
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
        t4.points.forEach(function (p) { weeks.appendChild(ce('span', null, mmdd(p.week_start))); });
        cTr.appendChild(weeks);
        cross.appendChild(cTr);
      }
      bIns.appendChild(cross);
    }
    bIns.appendChild(ev);
    bIns.appendChild(ce('p', 'insight__sub',
      'GenRank.com API v2 실측(측정 주 ' + cat.week_start + ')에서 자동 계산 · 기준: 점수(score), 동반 언급 답변 수, 최근 4주 AI별 언급 횟수 · 최근 4주 점수 추세 · 새 API 호출 없음'));
    resultEl.appendChild(bIns);

    // ---- 5. v5 바로 이어서 할 일 (3가지)
    var wrongNow = state.wrongQ.filter(function (w) { return !!store.wrong[w.seedId]; }).length;
    var bNext = blockEl('바로 이어서 할 일', '3가지');
    bNext.id = 'block-next';
    var nextList = ce('div', 'nextlist');

    // ① 틀린 문제만 다시 풀기 (or emphasize rival challenge when 0 wrong)
    var n1 = ce('div', 'nextitem' + (wrongNow === 0 ? ' nextitem--go' : ''));
    n1.id = 'next-wrong';
    n1.appendChild(ce('p', 'nextitem__title', '① 틀린 문제만 바로 다시 풀기'));
    if (wrongNow > 0) {
      var bWrong = ce('button', 'btn btn--sm btn--primary', '틀린 문제 ' + wrongNow + '개 다시 풀기 →');
      bWrong.type = 'button'; bWrong.id = 'btn-review-wrong';
      bWrong.addEventListener('click', function () {
        var entries = wrongEntriesFromCurrent();
        if (entries.length) beginReview(entries);
      });
      n1.appendChild(bWrong);
    } else {
      var emptyNote = ce('p', 'nextitem__note', '이번에 틀린 문제가 없어요. 바로 경쟁사 퀴즈로 이동해 보세요 ↓');
      emptyNote.id = 'next-wrong-empty';
      n1.appendChild(emptyNote);
    }
    nextList.appendChild(n1);

    // ② 경쟁사 바로 도전하기
    var challenge = rivalChallengeList(cat, brand, rivals);
    var n2 = ce('div', 'nextitem' + (wrongNow === 0 ? ' nextitem--go' : ''));
    n2.id = 'next-rival';
    var t2 = ce('p', 'nextitem__title', '② 경쟁사 바로 도전하기');
    t2.appendChild(ce('span', 'block__tag', rivals.length ? 'GenRank 실측 동반 언급' : 'GenRank 실측 순위 이웃'));
    n2.appendChild(t2);
    var btns2 = ce('div', 'nextitem__btns');
    challenge.forEach(function (ch, i) {
      var isPrimary = wrongNow === 0 && i === 0;
      var label = (isPrimary ? '경쟁사 퀴즈로 이동: ' : '') + ch.brand.name + ' 퀴즈 →';
      var btn = ce('button', 'btn btn--sm rival-challenge' + (isPrimary ? ' btn--primary' : ''), label);
      btn.type = 'button';
      btn.id = 'btn-rival-' + i;
      btn.setAttribute('data-brand-id', ch.brand.id);
      btn.setAttribute('data-brand-slug', ch.brand.slug);
      btn.addEventListener('click', function () { startQuiz(cat, ch.brand); });
      btns2.appendChild(btn);
    });
    n2.appendChild(btns2);
    nextList.appendChild(n2);

    // ③ 나만의 1줄 면접 답변 메모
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
          if (text) {
            nstat.textContent = '저장됨 ✓ ' + hhmm();
            nstat.classList.add('is-saved');
            toast('메모 저장됨');
          } else {
            nstat.textContent = '메모를 비웠어요.';
            nstat.classList.remove('is-saved');
          }
        } else {
          nstat.textContent = '저장하지 못했어요 (브라우저 저장소를 쓸 수 없어요).';
          nstat.classList.remove('is-saved');
        }
      }, 240);
    });
    n3.appendChild(ta);
    n3.appendChild(nstat);
    nextList.appendChild(n3);
    bNext.appendChild(nextList);
    resultEl.appendChild(bNext);

    // ---- 6. v5 내 면접 준비함 (save + D-day + checklist + previous record)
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
      var diff = score - prev.quizScore;
      var cmp = diff === 0 ? '점수 같음' : (diff > 0 ? '+' + diff + '문제' : diff + '문제');
      var rankChg = prev.rank === brand.rank ? (prev.rank + '위 유지') : (prev.rank + '위→' + brand.rank + '위 ' + (brand.rank < prev.rank ? '상승' : '하락'));
      var scChg = Math.abs(brand.score - prev.score) < 0.05 ? ('점수 유지 ' + fmt1(brand.score)) : ('점수 ' + fmt1(prev.score) + '→' + fmt1(brand.score));
      prevTxt = '지난 풀이(측정 주 ' + prev.weekStart + '): ' + prev.quizScore + '/' + prev.total + ' (' + prev.rank + '위 ' + fmt1(prev.score) + '점) → 이번: ' +
        score + '/' + TOTAL_Q + ' (' + cmp + ') · ' + rankChg + ' · ' + scChg +
        (prev.weekStart !== SNAP.weekStart ? ' · 스냅샷 측정 주 ' + prev.weekStart + ' → ' + SNAP.weekStart : '');
    } else if (state.restored) {
      prevTxt = '저장된 결과를 다시 보고 있어요. 퀴즈를 다시 풀면 변화가 여기에 쌓여요.';
    } else {
      prevTxt = '첫 풀이 기록이에요. 이 결과가 이 브라우저에 저장돼 다음 풀이 때 순위·점수·점수 변화를 비교해 보여 줘요.';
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
    resultEl.appendChild(bPrep);

    // ---- 6b. v8 면접 전날 실전 액션 (.ics 복습 일정 · 치트시트 복사 / 1장 인쇄)
    var m8 = cheatsheetModel();
    var bAct = blockEl('면접 전날 실전 액션', '.ics · 1장 치트시트');
    bAct.id = 'block-action';
    var actRow = ce('div', 'actionrow');
    var bIcs = ce('button', 'btn btn--sm btn--primary', '복습 일정 .ics 저장');
    bIcs.type = 'button'; bIcs.id = 'btn-ics';
    bIcs.setAttribute('aria-label', '면접 D-day 복습 일정을 .ics 캘린더 파일로 저장');
    var bCopySheet = ce('button', 'btn btn--sm', '치트시트 복사');
    bCopySheet.type = 'button'; bCopySheet.id = 'btn-copy-cheatsheet';
    var bPrint = ce('button', 'btn btn--sm', '1장 인쇄하기');
    bPrint.type = 'button'; bPrint.id = 'btn-print-cheatsheet';
    actRow.appendChild(bIcs); actRow.appendChild(bCopySheet); actRow.appendChild(bPrint);
    bAct.appendChild(actRow);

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
        setActionMsg('면접 복습 일정 .ics를 저장했어요 (' + built.exam + ' 07:30 KST · [면접 복습] ' + brand.name + ' 30초 리허설).', 'ok');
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
      try { window.print(); } catch (e) { /* ignore */ }
    });

    // ---- 7. 모의 면접 연습 질문 1개
    var b4 = blockEl('모의 면접 연습 질문 1개', oq.source === 'profile' ? '공개 정보 기반 참고' : 'GenRank 실측');
    b4.id = 'block-practice';
    var qtext = ce('p', 'practice__q', oq.question);
    qtext.id = 'result-practice-q';
    b4.appendChild(qtext);
    var ans = ce('p', 'practice__answer');
    ans.appendChild(ce('b', null, '추천 답변 키워드 '));
    ans.appendChild(ce('span', null, oq.keywords));
    b4.appendChild(ans);
    b4.appendChild(ce('p', 'practice__tip', oq.tip));
    var qcopy = ce('button', 'btn btn--sm', '질문 복사');
    qcopy.type = 'button';
    qcopy.id = 'btn-copy-q';
    qcopy.addEventListener('click', function () {
      copyText(oq.question + '\n추천 답변 키워드: ' + oq.keywords, function () {
        setResultMsg('연습 질문을 복사했어요.', false);
      }, function () {
        setResultMsg('복사하지 못했어요. 질문을 길게 눌러 복사해 주세요.', true);
      });
    });
    b4.appendChild(qcopy);
    resultEl.appendChild(b4);

    // ---- GenRank link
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
    resultEl.appendChild(linkP);

    // ---- actions
    var acts = ce('div', 'result__actions');
    var bPng = ce('button', 'btn btn--primary', '면접 카드 이미지 저장');
    bPng.type = 'button'; bPng.id = 'btn-png';
    var bCopy = ce('button', 'btn', '공유');
    bCopy.type = 'button'; bCopy.id = 'btn-copy';
    var bOther = ce('button', 'btn', '다른 회사 풀기');
    bOther.type = 'button'; bOther.id = 'btn-other';
    var bAgain = ce('button', 'btn btn--ghost', '다시 풀기');
    bAgain.type = 'button'; bAgain.id = 'btn-again';
    [bPng, bCopy, bOther, bAgain].forEach(function (b) { acts.appendChild(b); });
    resultEl.appendChild(acts);
    bPng.addEventListener('click', function () { savePng(); });
    bCopy.addEventListener('click', function () { copyShare(); });
    bOther.addEventListener('click', goHome);
    bAgain.addEventListener('click', function () { startQuiz(state.cat, state.brand); });

    var msg = ce('p', 'result__msg', '');
    msg.id = 'result-msg';
    msg.setAttribute('aria-live', 'polite');
    resultEl.appendChild(msg);

    // ---- transparent footer note (required wording)
    var note = ce('p', 'result__note',
      'AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 ' + SNAP.weekStart + ' · 방법론 v' + SNAP.methodologyVersion +
      ')이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.');
    note.id = 'result-note';
    resultEl.appendChild(note);

    // ---- details: raw GenRank data for this entity (no cited domains)
    var det = ce('details', 'result__details');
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
      '점수는 GenRank.com 주간 점수(score)를 그대로 옮긴 값입니다. AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다. 측정 주 ' +
      cat.week_start + ' · 방법론 v' + cat.methodology_version + '.'));
    resultEl.appendChild(det);
    resultEl.appendChild(buildPrintSheet(m8));
  }

  function setResultMsg(text, warn) {
    var m = $('#result-msg');
    if (!m) return;
    m.textContent = text || '';
    m.className = 'result__msg' + (warn ? ' is-warn' : '');
  }

  // ------------------------------------------------------- prep hub (home top)
  function renderPrepHub() {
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
      var e = ce('div', 'prephub__empty');
      e.id = 'prephub-empty';
      e.appendChild(ce('span', 'prephub__label', '내 면접 준비함'));
      // v9: shorter first-visit hint so the home first viewport reaches the company cards sooner.
      e.appendChild(ce('span', 'prephub__hint', '저장하면 면접 D-day·체크리스트·오답이 여기 모여요.'));
      // v6: slim first-visit hint bar — what comes back on the next visit.
      var revisit = ce('p', 'prephub__revisit', '틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics');
      revisit.id = 'prephub-revisit';
      e.appendChild(revisit);
      hub.appendChild(e);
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
      if (lastAtt) metaParts.push('지난 기록 ' + lastAtt.quizScore + '/' + lastAtt.total + ' (' + mmdd(lastAtt.weekStart) + ')');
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
      var quizBtn = ce('button', 'btn btn--sm', '퀴즈 다시 풀기');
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
      rv.appendChild(ce('span', 'prephub__hint', '틀린 문제만 모아 다시 풀어요'));
      hub.appendChild(rv);
    }
  }

  // ------------------------------------------------------------------- share
  function shareUrl() {
    var origin = location.origin;
    var path = location.pathname;
    if (/\/index\.html$/.test(path)) path = path.replace(/index\.html$/, '');
    if (!/\/$/.test(path)) path += '/';
    if (PAGE && PAGE.mode === 'brand') return origin + path;
    return origin + path + '?company=' + encodeURIComponent(companyQueryId());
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
  function copyShare() {
    var url = shareUrl();
    copyText(url, function () {
      setResultMsg('공유할 링크를 복사했어요: ' + url, false);
    }, function () {
      setResultMsg('복사하지 못했어요. 이 주소를 직접 복사해 주세요: ' + url, true);
    });
  }

  // ------------------------------------------------------- v8: .ics / cheatsheet
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function defaultExamDate() {
    // Tomorrow in KST (used when the D-day input is empty).
    var k = kstParts();
    var d = new Date(Date.UTC(k.y, k.m, k.d) + 86400000);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function chosenExamDate() {
    var el = $('#prep-date');
    var v = el && el.value ? String(el.value).trim() : '';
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
    // RFC 5545 §3.3.11 TEXT escaping: backslash, newline, semicolon, comma.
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
    // RFC 5545 §3.1: fold lines longer than 75 octets with CRLF + single space.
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
        limit = 74; // continuation line begins with a space (counts toward 75 octets)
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
    var start = Date.UTC(y, m - 1, d, hourKst, minKst, 0) - 9 * 3600 * 1000; // KST (UTC+9) -> UTC
    return { start: new Date(start), end: new Date(start + durationMin * 60000) };
  }
  function buildIcsText(cat, brand) {
    var tr = trendInfo(brand);
    var ins = dataInsight(cat, brand);
    var exam = chosenExamDate();
    var when = icsKstBlock(exam, 7, 30, 30); // 면접 당일 아침 07:30–08:00 KST (30분)
    var url = brandPageUrl(cat, brand);
    var rivalLine;
    if (ins.peer && ins.relation === 'co') {
      rivalLine = ins.peer.name + ' — 답변 ' + ins.answers + '개에서 함께 언급 · 점수 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) ' +
        (ins.gap >= 0 ? '앞섬' : '뒤짐');
    } else if (ins.peer) {
      rivalLine = '뚜렷한 동반 언급 상대 없음 · 순위 이웃 ' + ins.peer.name + '(' + ins.peer.rank + '위)와 ' + ins.gapAbs + '점(' + ins.pctAbs + '%) 차';
    } else {
      rivalLine = '뚜렷한 동반 언급 상대 없음';
    }
    var sdTxt = ins.sd ? sdText(ins.sd) : '—';
    var lines = [
      '[AI 면접 퀴즈] 면접 전날 3분 리허설 — 30초 안에 4문제를 다시 풀고 1장 치트시트를 확인하세요.',
      'GenRank 실측: 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점 · ' + tr.long + ' (지난주 대비 ' + sdTxt + ')',
      '함께 언급되는 경쟁사: ' + rivalLine,
      '측정 주 ' + cat.week_start + ' · 방법론 v' + cat.methodology_version + ' · 출처: GenRank.com',
    ];
    if (state.profile && state.profile.summary) {
      lines.push('핵심 1줄(공개 정보 기반): ' + state.profile.summary);
    } else {
      lines.push('면접 핵심 1줄(GenRank 실측): ' + ins.line);
    }
    lines.push('회사 페이지: ' + url);
    lines.push('출처: GenRank.com');
    var crlf = '\r\n';
    var uid = 'interview-review-' + (state.profile ? state.profile.id : (cat.key + '-' + brand.id)) +
      '-' + exam.replace(/-/g, '') + '@ahnhyojune1234.github.io';
    var ics = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//AI Interview Quiz//30s Interview Rehearsal v8//KO',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'BEGIN:VEVENT',
      'UID:' + uid,
      'DTSTAMP:' + icsUtcStamp(new Date()),
      'DTSTART:' + icsUtcStamp(when.start),
      'DTEND:' + icsUtcStamp(when.end),
      foldIcsLine('SUMMARY:' + icsEscape('[면접 복습] ' + brand.name + ' 30초 리허설')),
      foldIcsLine('DESCRIPTION:' + icsEscape(lines.join('\n'))),
      foldIcsLine('URL:' + icsEscape(url)),
      'SEQUENCE:0',
      'STATUS:CONFIRMED',
      'TRANSP:OPAQUE',
      'END:VEVENT',
      'END:VCALENDAR',
    ].join(crlf) + crlf;
    return { text: ics, exam: exam, when: when, url: url };
  }
  function wrongQuestionsOfAttempt() {
    var out = [];
    state.questions.forEach(function (q, i) {
      var a = state.answers[i];
      if (!a || a.correct) return;
      var correct = '';
      for (var k = 0; k < q.choices.length; k++) if (q.choices[k].correct) correct = q.choices[k].text;
      out.push({ question: q.question, correct: correct });
    });
    return out;
  }
  function cheatsheetModel() {
    var cat = state.cat, brand = state.brand, p = state.profile;
    var tr = trendInfo(brand);
    var ins = dataInsight(cat, brand);
    var exam = chosenExamDate();
    var dd = ddayInfo(exam);
    var qid = companyQueryId();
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
      cat: cat, brand: brand, profile: p, tr: tr, ins: ins, exam: exam, dday: dd,
      url: brandPageUrl(cat, brand),
      peerTxt: peerTxt,
      coreTxt: (p && p.summary) ? p.summary : ins.line,
      wrongs: wrongQuestionsOfAttempt(),
      memo: memo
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
    L.push('[면접 전날 1장 치트시트] ' + m.brand.name);
    L.push('- 이번 주: ' + m.brand.rank + '위 · ' + fmt1(m.brand.score) + '점 · ' + m.tr.word + ' (' + m.tr.long + ') · 측정 주 ' + m.cat.week_start + ' · GenRank 실측');
    L.push('- 경쟁사: ' + m.peerTxt);
    L.push('- 핵심 1줄: ' + m.coreTxt);
    var sp = m.ins.aiSpread;
    if (sp) {
      var spTxt = sp.spread === 0
        ? 'AI ' + sp.total + '곳 모두 ' + sp.max.mentions + '회 언급 (편차 0건)'
        : 'AI ' + sp.total + '곳 중 ' + sp.active + '곳 적극 언급 · ' + sp.low + '곳 상대적으로 낮음 (편차 ' + sp.spread + '건) · 가장 많이 ' + sp.max.label + ' ' + sp.max.mentions + '회 · 가장 적게 ' + sp.min.label + ' ' + sp.min.mentions + '회';
      L.push('- AI ' + sp.total + '곳 언급 편차: ' + spTxt);
    }
    var t4 = m.ins.trend4;
    if (t4) L.push('- 최근 4주 점수 추세: ' + fmt1(t4.first.score) + ' → ' + fmt1(t4.last.score) + '점 (' + delta4Text(t4.delta) + ')');
    if (m.wrongs.length) {
      L.push('- 오답 복습 질문 (' + m.wrongs.length + '개):');
      m.wrongs.forEach(function (w, i) { L.push('  ' + (i + 1) + '. ' + w.question + ' / 정답: ' + w.correct); });
    } else {
      L.push('- 오답 복습 질문: 없음 (4 / 4)');
    }
    L.push('- 내 답변 메모: ' + (m.memo.trim() ? m.memo.trim() : '(아직 비어 있음)'));
    L.push('- 면접 날짜: ' + m.exam + ' (' + m.dday.label + ')');
    L.push('- 회사 페이지: ' + m.url);
    L.push('출처: GenRank.com · 핵심 사업·연습 질문은 공개 정보 기반 참고용');
    return L.join('\n');
  }
  function buildCheatsheetNode(m) {
    var sheet = ce('div', 'cheatsheet');
    sheet.id = 'cheatsheet';
    var head = ce('div', 'cheatsheet__head');
    var hleft = ce('div');
    hleft.appendChild(ce('p', 'cheatsheet__kicker', '면접 전날 1장 치트시트'));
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
    row('핵심 1줄', m.coreTxt);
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
      wv.textContent = '틀린 문제 없음 (4 / 4).';
    }
    row('오답 복습 질문', wv);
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
    head.appendChild(ce('p', 'print-sheet__kicker', '면접 전날 1장 치트시트 · AI 면접 퀴즈'));
    head.appendChild(ce('h2', 'print-sheet__title', m.brand.name));
    head.appendChild(ce('p', 'print-sheet__meta', '이번 주 ' + m.brand.rank + '위 · ' + fmt1(m.brand.score) + '점 · ' + m.tr.word + ' · 측정 주 ' + m.cat.week_start + ' · GenRank 실측'));
    art.appendChild(head);
    var s1 = ce('section', 'print-sheet__sec');
    s1.id = 'print-sheet-rival';
    s1.appendChild(ce('h3', null, '경쟁사'));
    s1.appendChild(ce('p', null, m.peerTxt));
    art.appendChild(s1);
    var s2 = ce('section', 'print-sheet__sec');
    s2.id = 'print-sheet-wrong';
    s2.appendChild(ce('h3', null, '오답 복습 질문'));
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
      s2.appendChild(ce('p', null, '이번 풀이에서 틀린 문제가 없어요 (4 / 4).'));
    }
    art.appendChild(s2);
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
    foot.textContent = '면접 날짜 ' + m.exam + ' (' + m.dday.label + ') · ' + m.url + ' · 출처: GenRank.com · 핵심 사업·연습 질문은 공개 정보 기반 참고용';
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
  function startRandomQuiz() {
    // Pick one of the 18 featured companies and jump straight into its 4-question quiz.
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
    startQuiz(pick.cat, pick.brand);
  }

  // ------------------------------------------------------- canvas summary card
  // 1080x1350 PNG, clean v5 style. One sans stack: Pretendard / Noto Sans KR /
  // Noto Sans CJK KR (headless Chromium on Linux) / Apple SD Gothic Neo / Malgun.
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

  function drawShareCard(canvas) {
    var W = 1080, H = 1350;
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');
    try { ctx.textRendering = 'geometricPrecision'; } catch (e) {}

    var brand = state.brand, cat = state.cat, p = state.profile;
    var tr = trendInfo(brand);
    var rivals = coMentionsFor(cat, brand);
    var ins = dataInsight(cat, brand);
    var oq = practiceQuestion();
    var score = state.score;

    var INK = '#111827', INK2 = '#374151', MUTED = '#6B7280', MUTED2 = '#9CA3AF',
        LINE = '#E5E7EB', SOFT = '#F3F4F6', ACCENT = '#E05A2B', WHITE = '#FFFFFF', BAR = '#D1D5DB';
    var pad = 72, right = W - pad, cw = right - pad;

    ctx.fillStyle = WHITE;
    ctx.fillRect(0, 0, W, H);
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
    function fitLabel(text, x, y, maxW, start, min, fill, weight, align) {
      var size = fitFont(ctx, text, maxW, start, min, weight);
      var t = text;
      if (ctx.measureText(t).width > maxW) {
        while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
        t = t.replace(/\s+$/, '') + '…';
      }
      reg(t, x, y, size, fill, align || 'left', weight);
    }

    // ---- header
    bold('AI 면접 퀴즈', pad, 80, 27, INK, 'left', 0.8);
    reg('출처 GenRank · ' + mmdd(SNAP.weekStart), right, 78, 21, MUTED, 'right', 500);

    // ---- score badge + kicker + company
    var bw = 144, bh = 58, btop = 104;
    ctx.fillStyle = score === TOTAL_Q ? ACCENT : score >= 3 ? INK : MUTED;
    roundRect(ctx, right - bw, btop, bw, bh, 17); ctx.fill();
    bold(score + ' / ' + TOTAL_Q, right - bw / 2, btop + 38, 29, WHITE, 'center', 0);

    bold('면접 전날 요약 카드', pad, 134, 22, ACCENT, 'left', 0.5);
    var nameSize = fitFont(ctx, brand.name, cw - bw - 24, 60, 30, '800');
    bold(brand.name, pad, 200, nameSize, INK, 'left', 1.5);
    var sector = p ? p.sector : cat.name;
    reg(sector + ' · 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점', pad, 236, 22, MUTED, 'left', 500);

    var y = 258;
    function sectionLabel(text, tag) {
      bold(text, pad, y + 20, 22, INK, 'left', 0.5);
      if (tag) reg(tag, right, y + 20, 18, MUTED2, 'right', 500);
      ctx.strokeStyle = LINE; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(pad, y + 32); ctx.lineTo(right, y + 32); ctx.stroke();
      y += 50;
    }

    // ---- 1. 핵심 사업·키워드 (or honest GenRank 실측 요약 for non-profiled entities)
    sectionLabel(p ? '핵심 사업·키워드' : 'GenRank 실측 요약', p ? '공개 정보 기반' : 'GenRank.com API 실측');
    ctx.font = '500 25px ' + SANS;
    var bodyText, chips;
    if (p) {
      bodyText = p.summary;
      chips = (p.keywords || []).slice();
    } else {
      var topSurf = brand.top_surface ? brand.top_surface.label + ' ' + brand.top_surface.mentions + '회' : '—';
      bodyText = '이번 주 ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회 · 가장 많이 언급한 AI는 ' + topSurf + '.';
      chips = ['이번 주 ' + brand.rank + '위', fmt1(brand.score) + '점', tr.word];
    }
    var blines = wrapClamp(ctx, bodyText, cw, 2);
    blines.forEach(function (ln, i) { reg(ln, pad, y + 2 + i * 34, 25, INK2, 'left', 500); });
    y += blines.length * 34 + 10;
    var cx = pad;
    ctx.font = '700 20px ' + SANS;
    chips.forEach(function (c) {
      var tw = ctx.measureText(c).width;
      var w = Math.min(tw + 30, cw);
      if (cx + w > right && cx > pad) { cx = pad; y += 42; }
      ctx.fillStyle = SOFT;
      roundRect(ctx, cx, y - 22, w, 36, 18); ctx.fill();
      ctx.strokeStyle = LINE; ctx.lineWidth = 2;
      roundRect(ctx, cx, y - 22, w, 36, 18); ctx.stroke();
      reg(c, cx + 15, y + 2, 20, INK2, 'left', 700);
      cx += w + 8;
    });
    y += 38;

    // ---- 2. 함께 언급되는 경쟁사 (left) + 이번 주 AI 언급 현황 (right), two columns
    y += 12;
    var colL = 386;
    var midX = pad + colL + 26;
    bold('함께 언급되는 경쟁사', pad, y + 20, 22, INK, 'left', 0.5);
    reg('GenRank 실측', pad + colL, y + 20, 17, MUTED2, 'right', 500);
    bold('이번 주 AI 언급 현황', midX, y + 20, 22, INK, 'left', 0.5);
    reg('GenRank 실측', right, y + 20, 17, MUTED2, 'right', 500);
    ctx.strokeStyle = LINE; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, y + 32); ctx.lineTo(pad + colL, y + 32); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(midX, y + 32); ctx.lineTo(right, y + 32); ctx.stroke();
    y += 50;
    var y0 = y;
    var leftBottom = y0;
    if (rivals.length) {
      rivals.slice(0, 2).forEach(function (r) {
        fitLabel(r.name, pad, y, colL - 148, 27, 18, INK, '800', 'left');
        reg('답변 ' + r.answers + '개 동반', pad + colL, y - 1, 18, MUTED, 'right', 500);
        y += 40;
      });
      leftBottom = y - 8;
    } else {
      fitLabel('뚜렷한 동반 언급 상대가 없어요.', pad, y, colL, 22, 18, MUTED, '500', 'left');
      y += 40;
      leftBottom = y - 8;
    }
    var rx = midX;
    var rw = right - rx;
    var rankTxt = brand.rank + '위';
    bold(rankTxt, rx, y0, 36, ACCENT, 'left', 0.8);
    ctx.font = '800 36px ' + SANS;
    var rankW = ctx.measureText(rankTxt).width;
    bold(' · ' + fmt1(brand.score) + '점 · ' + tr.word, rx + rankW, y0, 29, INK, 'left', 0.7);
    var y2 = y0 + 34;
    ctx.font = '500 20px ' + SANS;
    var detail = tr.long + ' · ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회';
    var dlines = wrapClamp(ctx, detail, rw, 2);
    dlines.forEach(function (ln, i) { reg(ln, rx, y2 + i * 27, 20, MUTED, 'left', 500); });
    var rightBottom = y2 + (dlines.length - 1) * 27 + 8;
    y = Math.max(leftBottom, rightBottom) + 14;

    // ---- 3. 데이터로 찾은 면접 포인트 (v5): one-liner + comparison bars + evidence
    sectionLabel('데이터로 찾은 면접 포인트', 'GenRank 실측');
    ctx.font = '700 24px ' + SANS;
    var ilines = wrapClamp(ctx, ins.line, cw, 3);
    ilines.forEach(function (ln, i) { reg(ln, pad, y + 2 + i * 33, 24, INK, 'left', 700); });
    y += ilines.length * 33 + 10;

    var barLabelW = 260, barValW = 96;
    var barX = pad + barLabelW + 12;
    var barW = right - barValW - 12 - barX;
    ins.rows.slice(0, 3).forEach(function (r) {
      fitLabel(r.name, pad, y + 18, barLabelW, 20, 13, r.self ? INK : MUTED, r.self ? 800 : 600, 'left');
      ctx.fillStyle = SOFT;
      roundRect(ctx, barX, y + 4, barW, 14, 7); ctx.fill();
      ctx.fillStyle = r.self ? ACCENT : BAR;
      roundRect(ctx, barX, y + 4, Math.max(10, barW * r.width / 100), 14, 7); ctx.fill();
      reg(fmt1(r.score) + '점', right, y + 19, 21, INK, 'right', 700);
      y += 34;
    });

    var evParts = [];
    if (ins.sd) evParts.push('지난주 대비 점수 ' + sdText(ins.sd));
    evParts.push('순위 ' + brand.rank + '위 ' + tr.word);
    if (ins.peer) evParts.push('AI ' + ins.both.total + '곳 중 ' + ins.both.both + '곳 모두 언급');
    if (ins.peer && ins.relation === 'co') evParts.push('동반 언급 답변 ' + ins.answers + '개');
    if (ins.peer && ins.relation === 'near') evParts.push(ins.gapAbs + '점 차');
    ctx.font = '500 19px ' + SANS;
    var elines = wrapClamp(ctx, evParts.join(' · '), cw, 2);
    elines.forEach(function (ln, i) { reg(ln, pad, y + 14 + i * 26, 19, MUTED, 'left', 500); });
    y += 14 + (elines.length - 1) * 26 + 12;

    // ---- 4. 모의 면접 연습 질문
    y += 8;
    sectionLabel('모의 면접 연습 질문 1개', oq.source === 'profile' ? '공개 정보 기반 참고' : 'GenRank 실측');
    ctx.font = '700 25px ' + SANS;
    var qlines = wrapClamp(ctx, oq.question, cw, 2);
    qlines.forEach(function (ln, i) { reg(ln, pad, y + 2 + i * 33, 25, INK, 'left', 700); });
    y += qlines.length * 33 + 4;
    ctx.font = '600 22px ' + SANS;
    var alines = wrapClamp(ctx, '추천 답변 키워드 · ' + oq.keywords, cw, 2);
    alines.forEach(function (ln, i) { reg(ln, pad, y + 2 + i * 31, 22, ACCENT, 'left', 600); });
    y += alines.length * 31 + 4;
    ctx.font = '500 19px ' + SANS;
    var tipLines = wrapClamp(ctx, oq.tip, cw, y > 1030 ? 1 : 2);
    tipLines.forEach(function (ln, i) { reg(ln, pad, y + 2 + i * 27, 19, MUTED, 'left', 500); });
    y += tipLines.length * 27;

    // ---- footer (fixed bottom block)
    var fy = 1206;
    ctx.strokeStyle = LINE; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, fy); ctx.lineTo(right, fy); ctx.stroke();
    bold('출처: GenRank.com', pad, fy + 42, 26, INK, 'left', 0.8);
    reg('측정 주 ' + cat.week_start + ' · 제' + SNAP.edition + '주 · 방법론 v' + cat.methodology_version, right, fy + 40, 20, MUTED, 'right', 500);
    reg('AI 언급 순위·경쟁사는 GenRank.com API 실측, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.', pad, fy + 78, 19, MUTED, 'left', 400);
    var qid = companyQueryId();
    var shortUrl = (CONFIG.baseUrl || '').replace(/^https?:\/\//, '');
    var brandMode = PAGE.mode === 'brand' && PAGE.categoryKey && PAGE.brandSlug;
    if (brandMode) shortUrl += 'c/' + PAGE.categoryKey + '/' + PAGE.brandSlug + '/';
    else if (PAGE.mode === 'category' || !state.profile) shortUrl += 'c/' + cat.key + '/';
    var encQid = encodeURIComponent(qid);
    if (!brandMode && encQid === qid && encQid.length <= 32) shortUrl += '?company=' + encQid;
    ctx.font = '400 18px ' + SANS;
    var urlSize = fitFont(ctx, shortUrl, cw, 18, 12, '400');
    reg(shortUrl, pad, fy + 112, urlSize, MUTED2, 'left', 400);
  }

  function savePng() {
    try {
      var canvas = document.createElement('canvas');
      drawShareCard(canvas);
      var qid = state.profile ? state.profile.id : (state.cat.key + '-' + state.brand.rank);
      var filename = 'interview-card_' + qid + '.png';
      function download(url, revoke) {
        var a = document.createElement('a');
        a.href = url; a.download = filename;
        document.body.appendChild(a); a.click(); document.body.removeChild(a);
        if (revoke) setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
        setResultMsg('면접 카드 PNG를 저장했어요 (1080×1350).', false);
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
      setResultMsg('면접 카드를 그리지 못했어요. (' + (e && e.message ? e.message : 'canvas 오류') + ')', true);
    }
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

  function showNotice(kind, text, actions) {
    if (!noticeEl) return null;
    clear(noticeEl);
    var box = ce('div', 'notice ' + (kind === 'error' ? 'notice--error' : kind === 'warn' ? 'notice--warn' : kind === 'loading' ? 'notice--loading' : ''));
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
      // v9 ① 로딩 중 안내 — 140ms 넘게 걸리면 스피너 공지
      if (!settled) showLoadingNotice();
    }, 140);
    fetchJsonWithTimeout(PAGE.dataPath, FETCH_TIMEOUT_MS).then(function (snap) {
      settled = true; clearTimeout(loadingTimer);
      if (!snap || snap.schema !== 'ai-blind-draft/snapshot/v1' || !Array.isArray(snap.categories) || !snap.week_start) {
        // v9 ③ 스냅샷 형식 불일치 — 내장 데이터로 계속 진행 안내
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
      // v9 ③ 스냅샷 fetch 실패 — 내장 스냅샷으로 퀴즈는 그대로 진행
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
  // v9: 오류·빈 상태 전용 핸들러 (실제 코드 위치 — README 「오류·빈 상태 처리」 표와 1:1)
  //  ① 로딩 중 안내        showLoadingNotice()          → #notice-root .notice--loading (스피너)
  //                        showCompanyLoadingPanel(q)    → #picker-state.statepanel--loading (스켈레톤)
  //  ② 없는 회사 주소      showCompanyNotFoundPanel(q)  → #picker-state.statepanel--error (?company=unknown)
  //  ③ 스냅샷 fetch 실패   showSnapshotFailureNotice()  → #notice-root .notice--error (내장 데이터로 계속)
  //                        showSnapshotFormatErrorNotice() → #notice-root .notice--error (형식·JSON 오류)
  //  ④ localStorage 불가   showStorageDisabledPanel()   → #storage-state.statepanel--error
  //  ⑤ 빈 상태             showEmptyRivalsBlock(b)      → #block-rivals 동반 언급 0 한 줄 안내
  // =====================================================================
  function showLoadingNotice() {
    // ① 로딩 중 안내 — 스냅샷 확인이 140ms를 넘기면 스피너 공지를 띄운다.
    return showNotice('loading', '최신 스냅샷을 확인하는 중이에요…', []);
  }
  function showCompanyLoadingPanel(q) {
    // ① 로딩 중 안내 (딥링크) — 페이지에 없는 회사를 스냅샷에서 찾는 동안 스켈레톤 패널.
    setPickerState({ kind: 'loading', title: '‘' + q + '’ 회사를 찾는 중이에요…' });
  }
  function showCompanyNotFoundPanel(q) {
    // ② 없는 회사 주소 (?company=unknown) — 오류 패널 + [다시 시도] / [홈으로].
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
    // ③ 스냅샷 fetch 실패 — 페이지에 내장된 스냅샷으로 퀴즈는 그대로 진행된다.
    return showNotice('error', '최신 스냅샷 확인 실패 — ' + (message || '알 수 없는 오류') +
      ' 화면에 들어 있는 ' + SNAP.weekStart + ' 데이터로 퀴즈는 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ]);
  }
  function showSnapshotFormatErrorNotice() {
    // ③ 스냅샷 형식이 예상과 다를 때(또는 JSON 오류) — 같은 오류 공지로 안내.
    return showNotice('error', '스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. 이 화면은 들어 있는 ' + SNAP.weekStart + ' 데이터로 그대로 진행됩니다.', [
      { label: '다시 시도', onClick: checkSnapshot },
      { label: '홈으로', onClick: goHomeAction }
    ]);
  }
  function showEmptyRivalsBlock(block) {
    // ⑤ 빈 상태 — 동반 언급 상대가 없는 회사는 지어낸 경쟁사 없이 한 줄로 안내.
    block.appendChild(ce('p', 'block__sub', '이번 주에는 뚜렷한 동반 언급 상대가 없어요.'));
  }
  function showStorageDisabledPanel() {
    // ④ localStorage 저장 불가 — 오류 패널 + [다시 시도] / [홈으로]. 퀴즈·결과는 그대로 동작.
    var old = $('#storage-state');
    if (old) old.parentNode.removeChild(old);
    var host = pickerStateHost();
    var panel = ce('section', 'statepanel statepanel--error');
    panel.id = 'storage-state';
    panel.setAttribute('role', 'alert');
    var t = ce('div', 'statepanel__text');
    t.appendChild(ce('b', null, '저장 기능을 쓸 수 없어요.'));
    t.appendChild(document.createTextNode(' 이 브라우저에서는 localStorage가 꺼져 있어 오답 복습·내 면접 준비함·메모가 저장되지 않습니다. 퀴즈·결과 카드·PNG 저장은 그대로 쓸 수 있어요.'));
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
    if (rndBtn) rndBtn.addEventListener('click', startRandomQuiz);
    // Tabs (index only)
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
    // Pick buttons
    $$('.pick').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var catKey = btn.getAttribute('data-category');
        var entityId = btn.getAttribute('data-entity-id');
        var cat = findCat(catKey);
        if (!cat) return;
        var brand = null;
        for (var i = 0; i < cat.pool.length; i++) if (cat.pool[i].id === entityId) brand = cat.pool[i];
        if (brand) startQuiz(cat, brand);
      });
    });
  }

  // ------------------------------------------------------------------- startup
  try {
    initPickers();
    renderPrepHub();
    // v9 ④ localStorage 저장 불가 → 전용 오류 패널
    if (!STORE_OK) showStorageDisabledPanel();

    if (PAGE.mode === 'brand') {
      // v7: brand page — resolve this page's brand from the embedded category and
      // start its 4-question quiz immediately (the SSR facts stay for no-JS readers).
      var bcat = findCat(PAGE.categoryKey) || CATS[0];
      var bbrand = null;
      if (bcat) {
        for (var bi = 0; bi < bcat.pool.length; bi++) {
          if (bcat.pool[bi].id === PAGE.brandId || bcat.pool[bi].slug === PAGE.brandSlug) bbrand = bcat.pool[bi];
        }
      }
      if (bcat && bbrand) startQuiz(bcat, bbrand);
    } else {
      var params = new URLSearchParams(location.search);
      var qCompany = params.get('company');
      if (qCompany) openCompanyByQuery(qCompany.trim());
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
