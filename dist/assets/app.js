/* AI 면접 퀴즈 · 면접 전날, 우리 회사 30초 퀴즈 (v4) — client quiz logic (vanilla JS, no dependencies)
 *
 * Flow: pick a company -> 4 questions (1 핵심 사업·특징 / 2 함께 언급되는 경쟁사 /
 * 3 최근 AI 언급 추세 / 4 면접 실전 포인트) -> 면접 전날 요약 카드 + 1080x1350 PNG.
 *
 * Honest data split (never blurred):
 *   - GenRank.com API v2 실측 (data/snapshot.json): 이번 주 순위·점수, 지난주 대비 변동,
 *     함께 언급되는 경쟁사(답변 수), AI 6곳 언급 수. -> Q2, Q3, 결과 카드 지표.
 *   - 공개 정보 기반 참고 (src/company_profiles.json): 핵심 사업·키워드 요약,
 *     Q1 핵심 사업 문제, Q4 모의 면접 연습 질문.
 *   - Any entity in any of the 18 categories without a curated profile gets
 *     honestly GenRank-derived Q1/Q2/Q4 (no invented company facts).
 *
 * Never renders cited source domains on the result cards, and never uses
 * misleading recommendation-frequency copy.
 */
(function () {
  'use strict';

  var TOTAL_Q = 4;
  var FETCH_TIMEOUT_MS = 6000;
  var NOTICE_DISMISS_KEY = 'ai-interview-quiz:notice-dismissed';
  var BANNED_WORDS = ['필립모리스', 'kt&g', 'bat', '담배'];
  var STEPS = ['핵심 사업·특징', '함께 언급되는 경쟁사', '최근 AI 언급 추세', '면접 실전 포인트'];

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
    return p.length === 3 ? parseInt(p[1], 10) + '.' + parseInt(p[2], 10) : String(ws || '');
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

  // ------------------------------------------------------------- page payload
  var raw = document.getElementById('abd-page-data');
  var PAYLOAD = null;
  try { PAYLOAD = raw ? JSON.parse(raw.textContent) : null; } catch (e) { PAYLOAD = null; }

  if (!PAYLOAD || !PAYLOAD.page || !Array.isArray(PAYLOAD.categories) || !PAYLOAD.categories.length) {
    var mainEl = $('main') || document.body;
    var err = ce('section', 'statepanel statepanel--error');
    err.setAttribute('role', 'alert');
    var errTxt = ce('div', 'statepanel__text');
    errTxt.appendChild(ce('b', null, '페이지 데이터를 읽지 못했어요.'));
    errTxt.appendChild(document.createTextNode(' 스냅샷 JSON이 비어 있거나 형식이 바뀌었습니다. 새로고침하거나 회사 고르기로 돌아가 주세요.'));
    err.appendChild(errTxt);
    mainEl.insertBefore(err, mainEl.firstChild);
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
    finished: false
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
  function companyQueryId() {
    return state.profile ? state.profile.id : (state.brand ? state.brand.slug : '');
  }
  function setCompanyQuery(qid) {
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

  function startQuiz(cat, brand) {
    state.cat = cat;
    state.brand = brand;
    state.profile = findProfile(cat, brand);
    state.questions = buildQuestions(cat, brand, state.profile);
    state.index = 0;
    state.selected = null;
    state.answers = [];
    state.score = 0;
    state.finished = false;
    setCompanyQuery(companyQueryId());
    showOnly('quiz');
    renderQuestion();
    scrollTop();
  }

  function renderQuestion() {
    clear(quizEl);
    var q = state.questions[state.index];
    var n = state.index + 1;

    var head = ce('div', 'quiz__head');
    head.appendChild(ce('span', 'quiz__co', state.brand.name));
    head.appendChild(ce('span', 'quiz__count', n + ' / ' + TOTAL_Q));
    head.lastChild.id = 'quiz-count';
    quizEl.appendChild(head);

    var prog = ce('div', 'progress');
    prog.setAttribute('role', 'progressbar');
    prog.setAttribute('aria-valuemin', '1');
    prog.setAttribute('aria-valuemax', String(TOTAL_Q));
    prog.setAttribute('aria-valuenow', String(n));
    prog.setAttribute('aria-label', '문제 ' + n + ' / ' + TOTAL_Q);
    var fill = ce('span', 'progress__fill');
    fill.id = 'progress-fill';
    fill.style.width = Math.round((n / TOTAL_Q) * 100) + '%';
    prog.appendChild(fill);
    quizEl.appendChild(prog);

    var kick = ce('p', 'quiz__kicker', n + '번 · ' + q.kicker);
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
    var quit = ce('button', 'btn-reset', '다른 회사 고르기');
    quit.type = 'button';
    quit.id = 'btn-quit';
    quit.addEventListener('click', goHome);
    acts.appendChild(next);
    acts.appendChild(quit);
    quizEl.appendChild(acts);
  }

  function answerQuestion(choiceIdx) {
    if (state.selected !== null || !state.questions.length) return;
    var q = state.questions[state.index];
    var picked = q.choices[choiceIdx];
    if (!picked) return;
    state.selected = choiceIdx;
    var correct = !!picked.correct;
    state.answers.push(correct);
    if (correct) state.score += 1;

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
      next.textContent = state.index === TOTAL_Q - 1 ? '결과 카드 보기' : '다음 문제';
      try { next.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
  }

  function nextQuestion() {
    if (state.selected === null) return;
    if (state.index < TOTAL_Q - 1) {
      state.index += 1;
      state.selected = null;
      renderQuestion();
      scrollTop();
    } else {
      finishQuiz();
    }
  }

  function finishQuiz() {
    state.finished = true;
    showOnly('result');
    renderResult();
    scrollTop();
  }

  function goHome() {
    state.finished = false;
    state.cat = null; state.brand = null; state.profile = null; state.questions = [];
    setCompanyQuery(null);
    showOnly('home');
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
      b2.appendChild(ce('p', 'block__sub', '이번 주에는 뚜렷한 동반 언급 상대가 없어요.'));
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

    // ---- 4. 모의 면접 연습 질문 1개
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
  }

  function setResultMsg(text, warn) {
    var m = $('#result-msg');
    if (!m) return;
    m.textContent = text || '';
    m.className = 'result__msg' + (warn ? ' is-warn' : '');
  }

  // ------------------------------------------------------------------- share
  function shareUrl() {
    var origin = location.origin;
    var path = location.pathname;
    if (/\/index\.html$/.test(path)) path = path.replace(/index\.html$/, '');
    if (!/\/$/.test(path)) path += '/';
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

  // ------------------------------------------------------- canvas summary card
  // 1080x1350 PNG, clean v4 style. One sans stack: Pretendard / Noto Sans KR /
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

  function drawShareCard(canvas) {
    var W = 1080, H = 1350;
    canvas.width = W; canvas.height = H;
    var ctx = canvas.getContext('2d');
    try { ctx.textRendering = 'geometricPrecision'; } catch (e) {}

    var brand = state.brand, cat = state.cat, p = state.profile;
    var tr = trendInfo(brand);
    var rivals = coMentionsFor(cat, brand);
    var oq = practiceQuestion();
    var score = state.score;

    var INK = '#111827', INK2 = '#374151', MUTED = '#6B7280', MUTED2 = '#9CA3AF',
        LINE = '#E5E7EB', SOFT = '#F9FAFB', ACCENT = '#E05A2B', WHITE = '#FFFFFF';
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
    function sectionLabel(text, tag, y) {
      bold(text, pad, y, 23, INK, 'left', 0.5);
      if (tag) reg(tag, right, y, 19, MUTED2, 'right', 500);
      ctx.strokeStyle = LINE; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(pad, y + 14); ctx.lineTo(right, y + 14); ctx.stroke();
      return y + 54;
    }

    // ---- header
    bold('AI 면접 퀴즈', pad, 86, 28, INK, 'left', 0.8);
    reg('출처 GenRank · ' + mmdd(SNAP.weekStart), right, 84, 22, MUTED, 'right', 500);

    // ---- score badge + kicker + company
    var bw = 150, bh = 62;
    ctx.fillStyle = score === TOTAL_Q ? ACCENT : score >= 3 ? INK : MUTED;
    roundRect(ctx, right - bw, 122, bw, bh, 18); ctx.fill();
    bold(score + ' / ' + TOTAL_Q, right - bw / 2, 122 + 41, 30, WHITE, 'center', 0);

    bold('면접 전날 요약 카드', pad, 152, 24, ACCENT, 'left', 0.5);
    var nameSize = fitFont(ctx, brand.name, cw - bw - 28, 66, 34, '800');
    bold(brand.name, pad, 226, nameSize, INK, 'left', 1.6);
    var sector = p ? p.sector : cat.name;
    reg(sector + ' · 이번 주 ' + brand.rank + '위 · ' + fmt1(brand.score) + '점', pad, 266, 24, MUTED, 'left', 500);

    var y = 330;

    // ---- 1. 핵심 사업·키워드 (or honest GenRank 실측 요약 for non-profiled entities)
    y = sectionLabel(p ? '핵심 사업·키워드' : 'GenRank 실측 요약', p ? '공개 정보 기반' : 'GenRank.com API 실측', y);
    ctx.font = '500 26px ' + SANS;
    var bodyText;
    var chips;
    if (p) {
      bodyText = p.summary;
      chips = (p.keywords || []).slice();
    } else {
      var topSurf = brand.top_surface ? brand.top_surface.label + ' ' + brand.top_surface.mentions + '회' : '—';
      bodyText = '이번 주 ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회 · 가장 많이 언급한 AI는 ' + topSurf + '.';
      chips = ['이번 주 ' + brand.rank + '위', fmt1(brand.score) + '점', tr.word];
    }
    var blines = wrapLines(ctx, bodyText, cw).slice(0, 2);
    blines.forEach(function (ln, i) {
      reg(ln, pad, y + i * 38, 26, INK2, 'left', 500);
    });
    y += blines.length * 38 + 10;
    // chips
    var cx = pad;
    ctx.font = '700 21px ' + SANS;
    chips.forEach(function (c) {
      var tw = ctx.measureText(c).width;
      var w = Math.min(tw + 32, cw);
      if (cx + w > right && cx > pad) { cx = pad; y += 48; }
      ctx.fillStyle = SOFT;
      roundRect(ctx, cx, y - 26, w, 40, 20); ctx.fill();
      ctx.strokeStyle = LINE; ctx.lineWidth = 2;
      roundRect(ctx, cx, y - 26, w, 40, 20); ctx.stroke();
      reg(c, cx + 16, y + 1, 21, INK2, 'left', 700);
      cx += w + 8;
    });
    y += 46;

    // ---- 2. 함께 언급되는 경쟁사
    y += 24;
    y = sectionLabel('함께 언급되는 경쟁사', 'GenRank 실측', y);
    if (rivals.length) {
      rivals.slice(0, 2).forEach(function (r) {
        var rsize = fitFont(ctx, r.name, cw - 300, 31, 22, '800');
        bold(r.name, pad, y, rsize, INK, 'left', 0.7);
        reg('답변 ' + r.answers + '개에서 함께 언급', right, y - 2, 22, MUTED, 'right', 500);
        y += 48;
      });
    } else {
      reg('이번 주에는 뚜렷한 동반 언급 상대가 없어요.', pad, y, 24, MUTED, 'left', 500);
      y += 44;
    }

    // ---- 3. 이번 주 AI 언급 현황
    y += 24;
    y = sectionLabel('이번 주 AI 언급 현황', 'GenRank 실측', y);
    var rankTxt = brand.rank + '위';
    bold(rankTxt, pad, y, 40, ACCENT, 'left', 0.8);
    ctx.font = '800 40px ' + SANS;
    var rankW = ctx.measureText(rankTxt).width;
    bold(' · ' + fmt1(brand.score) + '점 · ' + tr.word, pad + rankW, y, 34, INK, 'left', 0.7);
    y += 40;
    ctx.font = '500 23px ' + SANS;
    var detail = tr.long + ' · ' + surfsText(brand) + ' · 답변 ' + brand.mentions_total + '/' + brand.trials_total + '회';
    var dlines = wrapLines(ctx, detail, cw).slice(0, 2);
    dlines.forEach(function (ln, i) { reg(ln, pad, y + i * 32, 23, MUTED, 'left', 500); });
    y += dlines.length * 32;

    // ---- 4. 모의 면접 연습 질문
    y += 24;
    y = sectionLabel('모의 면접 연습 질문 1개', oq.source === 'profile' ? '공개 정보 기반 참고' : 'GenRank 실측', y);
    ctx.font = '700 27px ' + SANS;
    var qlines = wrapLines(ctx, oq.question, cw).slice(0, 3);
    qlines.forEach(function (ln, i) { reg(ln, pad, y + i * 40, 27, INK, 'left', 700); });
    y += qlines.length * 40 + 8;
    ctx.font = '600 24px ' + SANS;
    var alines = wrapLines(ctx, '추천 답변 키워드 · ' + oq.keywords, cw).slice(0, 2);
    alines.forEach(function (ln, i) { reg(ln, pad, y + i * 36, 24, ACCENT, 'left', 600); });
    y += alines.length * 36 + 6;
    ctx.font = '500 21px ' + SANS;
    var tlines = wrapLines(ctx, oq.tip, cw).slice(0, 2);
    tlines.forEach(function (ln, i) { reg(ln, pad, y + i * 30, 21, MUTED, 'left', 500); });

    // ---- footer (fixed bottom block)
    var fy = 1206;
    ctx.strokeStyle = LINE; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, fy); ctx.lineTo(right, fy); ctx.stroke();
    bold('출처: GenRank.com', pad, fy + 42, 26, INK, 'left', 0.8);
    reg('측정 주 ' + cat.week_start + ' · 제' + SNAP.edition + '주 · 방법론 v' + cat.methodology_version, right, fy + 40, 20, MUTED, 'right', 500);
    reg('AI 언급 순위·경쟁사는 GenRank.com API 실측, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.', pad, fy + 78, 19, MUTED, 'left', 400);
    var qid = companyQueryId();
    var shortUrl = (CONFIG.baseUrl || '').replace(/^https?:\/\//, '');
    if (PAGE.mode === 'category' || !state.profile) shortUrl += 'c/' + cat.key + '/';
    var encQid = encodeURIComponent(qid);
    if (encQid === qid && encQid.length <= 32) shortUrl += '?company=' + encQid;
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
    var box = ce('div', 'notice ' + (kind === 'error' ? 'notice--error' : kind === 'warn' ? 'notice--warn' : ''));
    box.setAttribute('role', kind === 'error' ? 'alert' : 'status');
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
    var x = ce('button', 'notice__close', '닫기');
    x.type = 'button';
    x.addEventListener('click', function () { clear(noticeEl); });
    box.appendChild(x);
    noticeEl.appendChild(box);
    return box;
  }

  function kstParts() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    return { y: d.getUTCFullYear(), m: d.getUTCMonth(), d: d.getUTCDate(), dow: d.getUTCDay() };
  }
  function weekStartOf() {
    var p = kstParts();
    var d = new Date(Date.UTC(p.y, p.m, p.d));
    d.setUTCDate(d.getUTCDate() - d.getUTCDay());
    return d.toISOString().slice(0, 10);
  }

  function checkSnapshot() {
    fetchJsonWithTimeout(PAGE.dataPath, FETCH_TIMEOUT_MS).then(function (snap) {
      if (!snap || snap.schema !== 'ai-blind-draft/snapshot/v1' || !Array.isArray(snap.categories) || !snap.week_start) {
        showNotice('error', '스냅샷 형식이 예상과 달라 최신 주를 확인하지 못했습니다. 이 화면은 들어 있는 ' + SNAP.weekStart + ' 데이터로 그대로 진행됩니다.', [
          { label: '다시 확인', onClick: checkSnapshot }
        ]);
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
          { label: '새 스냅샷 확인', onClick: checkSnapshot }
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
      var msg = (err && err.message) ? err.message : '알 수 없는 오류';
      showNotice('error', '최신 스냅샷 확인 실패 — ' + msg + ' 화면에 들어 있는 ' + SNAP.weekStart + ' 데이터로 퀴즈는 그대로 진행됩니다.', [
        { label: '다시 확인', onClick: checkSnapshot }
      ]);
    });
  }

  // ---------------------------------------------------- picker / company start
  function showPickerError(text) {
    var old = $('#picker-state');
    if (old) old.parentNode.removeChild(old);
    var host = homeEl || $('main');
    var panel = ce('section', 'statepanel statepanel--error');
    panel.id = 'picker-state';
    panel.setAttribute('role', 'alert');
    var t = ce('div', 'statepanel__text');
    t.appendChild(ce('b', null, '회사를 찾지 못했어요.'));
    t.appendChild(document.createTextNode(' ' + text));
    panel.appendChild(t);
    var btns = ce('div', 'statepanel__buttons');
    var home = ce('button', 'btn btn--sm', '회사 다시 고르기');
    home.type = 'button';
    home.addEventListener('click', goHome);
    btns.appendChild(home);
    panel.appendChild(btns);
    var hero = host.querySelector('.hero');
    host.insertBefore(panel, hero ? hero.nextSibling : host.firstChild);
  }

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

  function openCompanyByQuery(q) {
    if (!q) return;
    var hit = resolveCompany(q);
    if (hit) { startQuiz(hit.cat, hit.brand); return; }
    showPickerError('‘' + q + '’에 해당하는 회사를 이 화면에서 찾지 못했습니다.');
    resolveCompanyFromSnapshot(q).then(function (hit2) {
      if (hit2) {
        var st = $('#picker-state'); if (st) st.parentNode.removeChild(st);
        startQuiz(hit2.cat, hit2.brand);
      }
    });
  }

  function initPickers() {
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
  initPickers();

  var params = new URLSearchParams(location.search);
  var qCompany = params.get('company');
  if (qCompany) openCompanyByQuery(qCompany.trim());

  checkSnapshot();
})();
