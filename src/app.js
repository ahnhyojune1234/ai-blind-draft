/* 반씩 살기 v16 — client app (no framework, no server)
   - answers travel only inside the URL hash: #me=v1.<base64url>&b=v1.<base64url>
   - GenRank snapshot is fetched from data/snapshot.json with loading/slow/failed states
   - exports: room agreement PNG (canvas), duty roster .ics, 1-month review .ics, localStorage board */
(function () {
  'use strict';

  var STATE_EL = document.getElementById('bs-state');
  if (!STATE_EL) return;
  var STATE = JSON.parse(STATE_EL.textContent || '{}');
  var AREAS = STATE.areas || [];
  var PRESETS = STATE.presets || [];
  var BASELINE = STATE.baseline || { name: '나', answers: [] };
  var BAKED_RISK = STATE.risk || { by_area: {}, by_category: {}, n_surfaces: 6, surfaces: [] };
  var META = STATE.meta || {};
  var SNAP_URL = META.snapshotUrl || 'data/snapshot.json';
  var PLAN_SVG = STATE.planSvg || '';
  var INTRUSIONS = STATE.intrusions || [];
  var DEFAULT_FX = STATE.defaultFx || [];
  var QUICK = STATE.quickChoices || [];
  var COURT = STATE.court || { cases: [], situations: [], sides: [], week: '', avgR: 0, avgW: 0 };
  var COURT_CASE = {};
  for (var cci = 0; cci < COURT.cases.length; cci++) COURT_CASE[COURT.cases[cci].id] = COURT.cases[cci];

  var LS_BOARD = 'banssik.v16.board';
  var LS_COURT = 'banssik.v16.court';
  var LS_SIM = 'banssik.v16.sim';
  var LS_LAST = 'banssik.v16.last';
  var SS_ME = 'banssik.v16.me';

  var app = {
    stage: 'home',
    role: 'A',
    heroPreset: 'owl',
    step: 0,
    answers: [],
    me: null,
    you: null,
    quizContext: null,
    names: { a: '룸메', b: '나' },
    rules: {},
    budgets: {},
    resultKey: null,
    snapshot: null,
    snapStatus: 'loading',
    snapReason: null,
    error: null,
    board: null,
    boardEmpty: null,
    last: null,
    resetArmed: false,
    fx: {},
    quick: {},
    quickIdx: 0,
    simRestored: false,
    knockOpen: false,
    court: {
      caseId: (COURT.cases[0] || {}).id || 'food',
      side: 'A',
      situation: 'before',
      ledger: null,
      ledgerState: 'empty',
      ledgerResetArmed: false,
      showSaved: null,
      lastVerdict: null
    },
    _lastStage: null
  };

  var snapRequest = 0;
  var busy = false;

  var appEl = document.getElementById('app');
  var homeEl = document.getElementById('home-view');

  /* ------------------------------------------------------------ utils */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmtWon(n) {
    var num = Number(n);
    if (!isFinite(num)) num = 0;
    return Math.round(num).toLocaleString('ko-KR') + '원';
  }
  function fmtHours(d) {
    var h = Math.floor(d + 1e-9);
    var m = Math.round((d - h) * 60);
    return m ? h + '시간 ' + m + '분' : h + '시간';
  }
  function pad2(n) { return String(n).padStart(2, '0'); }
  function dateKo(d) { return d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일'; }

  /* ------------------------------------------------------------ tokens */
  function encToken(arr) {
    try {
      var b64 = btoa(JSON.stringify(arr)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
      return 'v1.' + b64;
    } catch (e) { return null; }
  }
  function decToken(tok) {
    if (typeof tok !== 'string' || tok.indexOf('v1.') !== 0) return null;
    var b64 = tok.slice(3).replace(/-/g, '+').replace(/_/g, '/');
    try {
      var pad = b64 + '==='.slice((b64.length + 3) % 4);
      var arr = JSON.parse(atob(pad));
      if (!Array.isArray(arr) || arr.length !== AREAS.length) return null;
      for (var i = 0; i < arr.length; i++) {
        if (!(Number.isInteger(arr[i]) && arr[i] >= 1 && arr[i] <= 4)) return null;
      }
      return arr.slice();
    } catch (e) { return null; }
  }

  /* ------------------------------------------------------------ hash router */
  function parseHash() {
    var raw = location.hash.replace(/^#/, '');
    if (!raw || raw === 'home') return { view: 'home' };
    if (raw === 'start') return { view: 'start' };
    if (raw === 'share') return { view: 'share' };
    if (raw === 'board') return { view: 'board' };
    if (raw.indexOf('demo=') === 0) return { view: 'demo', id: decodeURIComponent(raw.slice(5)) };
    if (/(^|&)(me|b)=/.test(raw)) {
      var p = new URLSearchParams(raw);
      return { view: 'link', me: p.get('me'), b: p.get('b'), hasMe: p.has('me'), hasB: p.has('b') };
    }
    return { view: 'anchor' };
  }

  function homeAnchorId() {
    var raw = location.hash.replace(/^#/, '');
    if (!raw || raw === 'home' || raw === 'start' || raw === 'share' || raw === 'board' || raw.indexOf('demo=') === 0) return '';
    if (raw.indexOf('=') >= 0 || raw.indexOf('&') >= 0) return '';
    return raw;
  }

  /* v17.0 — 하단 고정 탭바(홈 · 침범 · 합의 · 판결)와 데스크톱 상단 탭의 활성 상태 */
  function updateTabs() {
    var active = 'home';
    if (app.stage === 'quizA' || app.stage === 'quizB' || app.stage === 'share' || app.stage === 'shared-intro' || app.stage === 'result' || app.stage === 'board') active = 'agree';
    else if (app.stage === 'home') {
      var aid = homeAnchorId();
      if (aid === 'simulator' || aid === 'hero-demo') active = 'sim';
      else if (aid === 'court') active = 'court';
    }
    var tabs = document.querySelectorAll('[data-tab]');
    for (var i = 0; i < tabs.length; i++) {
      var on = tabs[i].getAttribute('data-tab') === active;
      tabs[i].classList.toggle('is-active', on);
      if (on) tabs[i].setAttribute('aria-current', 'page'); else tabs[i].removeAttribute('aria-current');
    }
    var tlinks = document.querySelectorAll('[data-tab-link]');
    for (var j = 0; j < tlinks.length; j++) {
      var on2 = tlinks[j].getAttribute('data-tab-link') === active;
      tlinks[j].classList.toggle('is-active', on2);
      if (on2) tlinks[j].setAttribute('aria-current', 'page'); else tlinks[j].removeAttribute('aria-current');
    }
  }

  function route() {
    var h = parseHash();
    if (h.view === 'home' || h.view === 'anchor') {
      app.stage = 'home'; render();
      updateTabs();
      if (h.view === 'home') {
        setTimeout(function () { try { window.scrollTo(0, 0); } catch (e0) { /* ignore */ } }, 0);
        return;
      }
      var aid = homeAnchorId();
      if (aid) {
        setTimeout(function () {
          var el = document.getElementById(aid);
          if (!el || !el.scrollIntoView) return;
          try { el.scrollIntoView({ behavior: 'instant', block: 'start' }); }
          catch (e1) { el.scrollIntoView(); }
        }, 0);
      }
      return;
    }
    if (h.view === 'start') { startQuiz('A'); return; }
    if (h.view === 'share') {
      var tok = null;
      try { tok = sessionStorage.getItem(SS_ME); } catch (e) { tok = null; }
      var me = tok ? decToken(tok) : null;
      if (!me) {
        showError('share-missing', '내 답을 찾을 수 없어요',
          '이 브라우저에 저장된 내 답이 없어요. 링크 화면을 새로 열었다면 질문 8개를 다시 골라야 해요(30초).',
          '아래 버튼으로 처음부터 다시 고르면 돼요.');
        return;
      }
      app.me = me; app.role = 'A'; app.stage = 'share'; render(); return;
    }
    if (h.view === 'board') { openBoard(); return; }
    if (h.view === 'demo') {
      var preset = null;
      for (var i = 0; i < PRESETS.length; i++) if (PRESETS[i].id === h.id) preset = PRESETS[i];
      if (!preset) {
        showError('demo-unknown', '샘플 룸메를 찾을 수 없어요',
          "'" + h.id + "' 이름의 샘플 룸메가 없어요. 아래 샘플 버튼 중 하나로 다시 체험해 주세요.",
          '샘플 룸메는 야행성 룸메, 깔끔주의 룸메, 배달파 룸메 3종이에요.');
        return;
      }
      startDemo(preset); return;
    }
    if (h.view === 'link') {
      var meAns = h.hasMe ? decToken(h.me) : null;
      if (h.hasB) {
        var youAns = decToken(h.b);
        if (!meAns || !youAns) {
          showError('link-invalid', '공유 링크를 읽을 수 없어요',
            '링크가 중간에 잘렸거나 오래된 형식이에요. 룸메에게 링크를 다시 받거나, 아래에서 새로 시작해 주세요.',
            '보낸 링크 전체를 그대로 복사해야 열려요.');
          return;
        }
        var key = h.me + '|' + h.b;
        app.me = meAns; app.you = youAns; app.role = 'B';
        if (app.resultKey !== key) {
          app.resultKey = key;
          initResultState();
          var savedBoard = readBoard();
          if (savedBoard && savedBoard.me && savedBoard.you &&
              savedBoard.me.join() === meAns.join() && savedBoard.you.join() === youAns.join()) {
            if (savedBoard.names) app.names = { a: savedBoard.names.a || '룸메', b: savedBoard.names.b || '나' };
            if (savedBoard.rules) {
              for (var rk in savedBoard.rules) {
                if (Object.prototype.hasOwnProperty.call(savedBoard.rules, rk) && savedBoard.rules[rk] != null) app.rules[rk] = savedBoard.rules[rk];
              }
            }
          } else if (app.quizContext === 'same-device') app.names = { a: '나', b: '룸메' };
          else app.names = { a: '룸메', b: '나' };
        }
        app.quizContext = null;
        app.stage = 'result'; render(); return;
      }
      if (!meAns) {
        showError('link-invalid', '공유 링크를 읽을 수 없어요',
          '링크가 중간에 잘렸거나 오래된 형식이에요. 룸메에게 링크를 다시 받거나, 아래에서 새로 시작해 주세요.',
          '보낸 링크 전체를 그대로 복사해야 열려요.');
        return;
      }
      app.me = meAns; app.role = 'B'; app.stage = 'shared-intro'; render(); return;
    }
    app.stage = 'home'; render();
  }

  /* ------------------------------------------------------------ quiz / demo */
  function startQuiz(role, ctx) {
    app.role = role;
    app.quizContext = ctx || null;
    app.answers = [];
    app.step = 0;
    app.stage = role === 'A' ? 'quizA' : 'quizB';
    render();
  }

  function initResultState() {
    app.rules = {};
    app.budgets = {};
    for (var i = 0; i < AREAS.length; i++) {
      var a = AREAS[i];
      app.rules[a.id] = 0;
      app.budgets[a.id] = a.budgetDefault || 20000;
    }
  }

  function startDemo(preset) {
    app.me = BASELINE.answers.slice();
    app.you = preset.answers.slice();
    app.role = 'B';
    app.resultKey = 'demo:' + preset.id;
    app.names = { a: BASELINE.name || '나', b: preset.name };
    initResultState();
    app.stage = 'result';
    render();
  }

  /* v17.0 — 1화면 1질문: 선택 카드는 즉시 하이라이트만 하고, 하단 [다음] 버튼으로 넘어간다. */
  function choose(idx) {
    if (busy) return;
    app.answers[app.step] = idx;
    render();
  }

  function quizNext() {
    if (app.answers[app.step] == null) return;
    if (app.step < AREAS.length - 1) { app.step += 1; render(); return; }
    finishQuiz();
  }

  function finishQuiz() {
    if (app.role === 'A') {
      app.me = app.answers.slice();
      try { sessionStorage.setItem(SS_ME, encToken(app.me)); } catch (e) { /* ignore */ }
      location.hash = '#share';
    } else {
      app.you = app.answers.slice();
      location.hash = '#me=' + encToken(app.me) + '&b=' + encToken(app.you);
    }
  }

  /* ------------------------------------------------------------ snapshot fetch */
  function loadSnapshot() {
    var req = ++snapRequest;
    app.snapStatus = 'loading';
    app.snapReason = null;
    if (app.stage === 'result') render();
    var slowTimer = setTimeout(function () {
      if (req !== snapRequest) return;
      if (app.snapStatus === 'loading') { app.snapStatus = 'slow'; refreshStatus(); }
    }, 1200);
    var ctrl = null;
    try { ctrl = new AbortController(); } catch (e) { ctrl = null; }
    var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 8000);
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

  function refreshStatus() {
    // re-render the result so the GenRank data status line stays in sync with snapStatus
    if (app.stage === 'result') render();
  }

  /* ------------------------------------------------------------ conflict math */
  function pairLine(area, ia, ib) {
    var sa = area.options[ia].short;
    var sb = area.options[ib].short;
    if (ia === ib) return area.title + " — 둘 다 '" + sa + "'로 같아요";
    if (area.id === 'sleep') {
      var d = Math.abs(area.options[ia].axis - area.options[ib].axis);
      return '취침 시간 ' + fmtHours(d) + " 차 — '" + sa + "' vs '" + sb + "'";
    }
    if (area.id === 'temp') {
      var dt = Math.round(Math.abs(area.options[ia].axis - area.options[ib].axis));
      return '희망 온도 ' + dt + '°C 차 — ' + sa + ' vs ' + sb;
    }
    return area.title + " — '" + sa + "' vs '" + sb + "'";
  }

  function computePair(aArr, bArr) {
    var items = [];
    for (var k = 0; k < AREAS.length; k++) {
      var area = AREAS[k];
      var ia = (aArr[k] || 1) - 1;
      var ib = (bArr[k] || 1) - 1;
      var axes = area.options.map(function (o) { return o.axis; });
      var mn = Math.min.apply(null, axes), mx = Math.max.apply(null, axes);
      var dist = mx === mn ? 0 : Math.round(Math.abs(axes[ia] - axes[ib]) / (mx - mn) * 100);
      var rw = riskOf(area.id);
      items.push({ area: area, idx: k, dist: dist, ia: ia, ib: ib, line: pairLine(area, ia, ib),
                   w: rw.w, r: rw.r, measured: rw.measured, weighted: dist * rw.w });
    }
    var wsum = 0, total = 0;
    for (var j = 0; j < items.length; j++) {
      wsum += items[j].w; total += items[j].weighted;
    }
    var score = Math.round(total / wsum);
    var weighted = function (it) { return it.weighted; };
    var sorted = items.slice().sort(function (x, y) { return (weighted(y) - weighted(x)) || (x.idx - y.idx); });
    // v16.7 — 가중치 미적용(단순 평균) 비교: 같은 답에서 w를 모두 1로 두고 점수·순위를 다시 계산
    var plainSum = 0;
    for (var pj = 0; pj < items.length; pj++) plainSum += items[pj].dist;
    var plainScore = Math.round(plainSum / items.length);
    var plainSorted = items.slice().sort(function (x, y) { return (y.dist - x.dist) || (x.idx - y.idx); });
    var band;
    if (score <= 15) band = '거의 똑같아요 — 규칙 없이도 잘 맞는 사이';
    else if (score <= 35) band = '조금만 맞추면 편한 사이';
    else if (score <= 60) band = '규칙이 필요한 사이';
    else band = '합의서가 꼭 필요한 사이';
    return { score: score, band: band, items: items, sorted: sorted, top: sorted.slice(0, 3), rest: sorted.slice(3),
             plainScore: plainScore, plainSorted: plainSorted, plainTop: plainSorted.slice(0, 3) };
  }

  function currentPair() {
    if (!app.me || !app.you) return null;
    return computePair(app.me, app.you);
  }

  /* ------------------------------------------------------------ v16.2 measured risk weights */
  function riskPack() {
    var r = app.snapshot && app.snapshot.risk;
    return (r && r.by_area) ? r : BAKED_RISK;
  }
  function riskOf(areaId) {
    var r = riskPack();
    if (r && r.by_area && r.by_area[areaId]) return r.by_area[areaId];
    return { r: 0, w: 0.5, measured: false, category: null };
  }
  function catRisk(catKey) {
    var r = riskPack();
    if (r && r.by_category && r.by_category[catKey]) return r.by_category[catKey];
    return null;
  }
  function nSurfaces() {
    var r = riskPack();
    return (r && r.n_surfaces) || 6;
  }
  function currentWeek() { return (app.snapshot && app.snapshot.week_start) || META.week || ''; }
  function nextWeek() { return (app.snapshot && app.snapshot.next_week) || META.nextWeek || ''; }

  /* ------------------------------------------------------------ home hero floor plan */
  function setHotZones(container, topItems) {
    if (!container) return;
    var hot = {};
    for (var i = 0; i < topItems.length; i++) hot[topItems[i].area.id] = true;
    var zones = container.querySelectorAll('[data-zone], [data-lzone]');
    for (var z = 0; z < zones.length; z++) {
      var id = zones[z].getAttribute('data-zone') || zones[z].getAttribute('data-lzone');
      if (hot[id]) zones[z].classList.add('is-hot');
      else zones[z].classList.remove('is-hot');
    }
  }

  function heroPresetById(id) {
    for (var i = 0; i < PRESETS.length; i++) if (PRESETS[i].id === id) return PRESETS[i];
    return null;
  }

  function summaryHtml(pair) {
    return pair.top.map(function (it) {
      var strong = it.dist >= 50;
      return '<li class="' + (strong ? 'is-strong' : 'is-mild') + '">' +
        '<span class="tag ' + (strong ? 'tag-hot' : 'tag-mute') + '">' + esc(it.area.nav) + '</span>' +
        '<span class="sum-line">' + esc(it.line) + '</span></li>';
    }).join('');
  }

  /* ------------------------------------------------------------ v16.3 10초 방 침범 시뮬레이터 */
  function intrusionById(id) {
    for (var i = 0; i < INTRUSIONS.length; i++) if (INTRUSIONS[i].id === id) return INTRUSIONS[i];
    return null;
  }

  function activeIntrusions() {
    var out = [];
    for (var i = 0; i < INTRUSIONS.length; i++) if (app.fx[INTRUSIONS[i].id]) out.push(INTRUSIONS[i]);
    return out;
  }

  function bandFor(score) {
    if (score <= 15) return '거의 똑같아요 — 규칙 없이도 잘 맞는 사이';
    if (score <= 35) return '조금만 맞추면 편한 사이';
    if (score <= 60) return '규칙이 필요한 사이';
    return '합의서가 꼭 필요한 사이';
  }

  function simChipText(chips, w) {
    var asum = 0, allOne = true, csum = 0, parts = [];
    for (var i = 0; i < chips.length; i++) {
      var m = chips[i].mult || 1;
      asum += chips[i].add; csum += chips[i].c;
      if (m !== 1) allOne = false;
      parts.push(chips[i].c + (m !== 1 ? '×' + m : ''));
    }
    if (allOne) return '침범 강도 ' + csum + ' × w ' + w.toFixed(3) + ' = ' + asum.toFixed(1);
    return '침범 강도 ' + parts.join(' + ') + ' × w ' + w.toFixed(3) + ' = ' + asum.toFixed(1);
  }

  function computeSim(pair) {
    var rows = [];
    var byId = {};
    for (var i = 0; i < pair.items.length; i++) {
      var it = pair.items[i];
      var r = { id: it.area.id, idx: i, area: it.area, nav: it.area.nav, hazard: it.weighted, dist: it.dist,
                w: it.w, line: it.line, summary: it.line, sense: '', chips: [] };
      rows.push(r); byId[r.id] = r;
    }
    var active = activeIntrusions();
    var extraW = 0, extraNum = 0;
    for (var k = 0; k < active.length; k++) {
      var ch = active[k];
      var row = byId[ch.area];
      if (!row) continue;
      var w = riskOf(ch.area).w;
      var mult = Number(app.fx[ch.id]) || 1;
      var add = ch.c * mult * w;
      row.hazard += add;
      row.chips.push({ id: ch.id, label: ch.label, c: ch.c, mult: mult, add: add, line: ch.line, tape: ch.tape || '', sense: ch.sense || '' });
      extraW += w; extraNum += add;
    }
    var wsum = 0, num = 0;
    for (var j = 0; j < pair.items.length; j++) { wsum += pair.items[j].w; num += pair.items[j].weighted; }
    wsum += extraW; num += extraNum;
    var score = Math.round(num / wsum);
    for (var m = 0; m < rows.length; m++) {
      var rr = rows[m];
      rr.strong = rr.chips.length > 0 || rr.dist >= 50;
      if (rr.chips.length) {
        var parts = [];
        for (var q = 0; q < rr.chips.length; q++) parts.push(rr.chips[q].line);
        rr.summary = parts.join(' / ') + ' · ' + simChipText(rr.chips, rr.w);
        // v16.6 — 도면 눈금 기준 체감 단위(추정 거리 · 방해 시간 가정 예시). GenRank 실측은 w뿐이에요.
        rr.sense = rr.chips.map(function (cc) { return cc.sense; }).filter(Boolean).join(' / ');
      }
    }
    var sorted = rows.slice().sort(function (x, y) { return (y.hazard - x.hazard) || (x.idx - y.idx); });
    var top = sorted.slice(0, 3);
    // v16.7 — 가중치 미적용(단순 평균) 비교: 침범 강도 c·mult 와 답 차이 d를 w 없이 같은 식으로 합산
    var plainSum = 0, plainDen = pair.items.length;
    var plainRows = [], plainById = {};
    for (var pr = 0; pr < rows.length; pr++) {
      var prow = { id: rows[pr].id, idx: rows[pr].idx, area: rows[pr].area, nav: rows[pr].nav, plain: rows[pr].dist };
      plainRows.push(prow); plainById[prow.id] = prow;
      plainSum += rows[pr].dist;
    }
    for (var pc = 0; pc < active.length; pc++) {
      var pch = active[pc];
      var pb = plainById[pch.area];
      if (!pb) continue;
      var pmult = Number(app.fx[pch.id]) || 1;
      pb.plain += pch.c * pmult;
      plainSum += pch.c * pmult;
      plainDen += 1;
    }
    var plainScore = Math.round(plainSum / plainDen);
    var plainTop = plainRows.slice().sort(function (x, y) { return (y.plain - x.plain) || (x.idx - y.idx); }).slice(0, 3);
    var hits = [];
    for (var h = 0; h < active.length; h++) if (active[h].hits) hits.push(active[h]);
    var tapeText = '';
    if (hits.length === 1) tapeText = hits[0].tape || '침대 1 충돌';
    else if (hits.length > 1) tapeText = '침대 1 충돌 ×' + hits.length;
    return { score: score, baseScore: pair.score, plainScore: plainScore, plainTop: plainTop,
             band: bandFor(score), rows: rows, top: top,
             hits: hits, hitCount: hits.length, active: active, tapeText: tapeText };
  }

  /* v16.7 — 가중치 미적용(단순 평균) vs 실측 가중 w 비교 문장 (홈 시뮬레이터 · 결과 화면 공용) */
  function heroDerivedHtml(sim) {
    var plainNames = sim.plainTop.map(function (r) { return r.nav; });
    var wNames = sim.top.map(function (r) { return r.nav; });
    var txt = '<strong>가중치 미적용(단순 평균)</strong> ' + sim.plainScore + '점 · ' + esc(plainNames.join(' · ')) +
      ' → <strong>실측 가중 w</strong> ' + sim.score + '점 · ' + esc(wNames.join(' · '));
    var moved = [];
    for (var i = 0; i < wNames.length; i++) {
      if (plainNames.indexOf(wNames[i]) !== i) moved.push(wNames[i] + ' ' + (i + 1) + '순위');
    }
    if (moved.length && plainNames.join('|') !== wNames.join('|')) txt += ' — 실측 가중에서 ' + esc(moved.join(', ')) + '로 바뀜';
    return txt;
  }

  function derivedCompare(pair) {
    var plainNames = pair.plainTop.map(function (it) { return it.area.nav; });
    var wNames = pair.top.map(function (it) { return it.area.nav; });
    var moves = [];
    for (var i = 0; i < pair.top.length; i++) {
      var plainPos = -1;
      for (var j = 0; j < pair.plainSorted.length; j++) if (pair.plainSorted[j].area.id === pair.top[i].area.id) plainPos = j;
      if (plainPos !== i) moves.push(pair.top[i].area.nav + ' ' + (plainPos + 1) + '위→' + (i + 1) + '위');
    }
    for (var k = 0; k < pair.plainTop.length; k++) {
      var wPos = -1;
      for (var m = 0; m < pair.sorted.length; m++) if (pair.sorted[m].area.id === pair.plainTop[k].area.id) wPos = m;
      if (wPos >= 3) moves.push(pair.plainTop[k].area.nav + ' ' + (k + 1) + '위→' + (wPos + 1) + '위');
    }
    var same = pair.plainScore === pair.score && plainNames.join('|') === wNames.join('|');
    return { plainNames: plainNames, wNames: wNames, moves: moves, same: same };
  }

  function derivedCompareHtml(pair) {
    var d = derivedCompare(pair);
    var line = '<p class="derived-line" id="derived-line"><strong>가중치 미적용(단순 평균)</strong> ' + pair.plainScore + '점 · 1~3순위 ' +
      esc(d.plainNames.join(' · ')) + ' → <strong>실측 가중 w</strong> ' + pair.score + '점 · 1~3순위 ' + esc(d.wNames.join(' · ')) + '</p>';
    var note = d.same
      ? '이 답에서는 단순 평균과 실측 가중의 점수·1~3순위가 같아요. (GenRank 실측 w ' + pair.top.map(function (t) { return t.w.toFixed(3); }).join(' · ') + ')'
      : '달라진 점: ' + esc(d.moves.join(', ')) + ' — GenRank 실측 w ' + pair.top.map(function (t) { return t.w.toFixed(3); }).join(' · ') + '에서 계산';
    return '<div class="derived-compare" id="derived-compare" data-plain-score="' + pair.plainScore + '" data-weighted-score="' + pair.score + '">' +
      line + '<p class="derived-note" id="derived-note">' + note + '</p></div>';
  }

  /* v17.0.1 — 결과 캐러셀 2번 슬라이드: GenRank 원본에 없는 교차 파생 역전(484조합)을 먼저 보여 주고 실측 w 원본 링크를 곁들인다 */
  function slide2ContrastHtml() {
    return '<p class="slide-contrast" id="slide2-contrast">GenRank.com 원본에는 카테고리별 주간 순위만 있지만, 이 앱은 6개 화면 분열·4주 변동·단독 언급을 <strong>r = (split + vol + solo) ÷ 3 × 100</strong>으로 교차해 <strong>w = 0.5 + r ÷ 100</strong>을 만들고 두 사람의 답 차이에 곱합니다. 65,535개 답 조합 중 <strong>484조합(0.7%)</strong>은 답 차이가 더 작은 수면이 실측 가중으로 1순위가 되는 역전입니다. <a href="#derived" data-goto-derived="1">484조합 검산 표</a></p>';
  }

  function slide2SourceHtml(pair) {
    var links = pair.top.map(function (t) {
      var ra = riskOf(t.area.id);
      var base = esc(t.area.nav) + ' w ' + t.w.toFixed(3);
      if (ra && ra.gr_url) {
        return base + ' <a class="num-src" href="' + esc(ra.gr_url) + '" target="_blank" rel="noopener" title="' + esc((ra.cat_name || 'GenRank.com') + ' GenRank.com 원본') + '">' + esc(ra.cat_name || 'GenRank.com') + ' 원본 <span aria-hidden="true">↗</span></a>';
      }
      return base;
    }).join(' · ');
    return '<p class="slide-src" id="slide2-src">이 답의 실측 가중 w: ' + links +
      ' — GenRank 실측은 가중치 w와 원천 지표(순위·지수·화면별 언급)에서 계산하고, 거리·시간은 표시용 도면 추정치예요.</p>';
  }

  function areaSourceLink(areaId) {
    // v16.5 — clickable GenRank.com original link right next to the measured weight number.
    var ra = riskOf(areaId);
    if (!ra || !ra.gr_url) return '';
    var nm = ra.cat_name || 'GenRank.com';
    return ' <a class="num-src sim-src" href="' + esc(ra.gr_url) + '" target="_blank" rel="noopener" title="' + esc(nm + ' GenRank.com 원본') + '">' + esc(nm) + ' 원본 <span aria-hidden="true">↗</span></a>';
  }

  function simSummaryHtml(top) {
    return top.map(function (r) {
      var strong = !!r.strong;
      // v16.6 — 도면 기준 추정 거리·가정 시간을 한 줄 아래에 따로 표기 (실측 w와 섞지 않음)
      var sense = r.sense ? '<span class="sense-unit">' + esc(r.sense) + '</span>' : '';
      return '<li class="' + (strong ? 'is-strong' : 'is-mild') + '">' +
        '<span class="tag ' + (strong ? 'tag-hot' : 'tag-mute') + '">' + esc(r.nav) + '</span>' +
        '<span class="sum-line">' + esc(r.summary) + areaSourceLink(r.area.id) + sense + '</span></li>';
    }).join('');
  }

  function heroClauseHtml(active) {
    if (!active.length) {
      return '<p class="small hero-clause-empty" id="hero-clause-empty">침범 칩을 누르면 그 상황에 맞는 추천 합의 조항이 여기에 바로 붙어요.</p>';
    }
    var items = active.map(function (c) {
      var mult = Number(app.fx[c.id]) || 1;
      return '<li><strong>' + esc(c.label) + (mult > 1 ? ' ×' + mult : '') + '</strong> ' + esc(c.clause) + '</li>';
    }).join('');
    return '<p class="hero-clause-kicker">추천 합의 조항 <span id="hero-clause-count">' + active.length + '개</span></p>' +
      '<ul class="hero-clause-list" id="hero-clause-list">' + items + '</ul>';
  }

  function updateHero() {
    var preset = heroPresetById(app.heroPreset);
    if (!preset) return;
    var pair = computePair(BASELINE.answers, preset.answers);
    var sim = computeSim(pair);
    var scoreEl = document.getElementById('hero-score');
    var bandEl = document.getElementById('hero-band');
    var sumEl = document.getElementById('hero-summary');
    var openEl = document.getElementById('agree-open');
    var noteEl = document.getElementById('hero-risk-note');
    var simNote = document.getElementById('hero-sim-note');
    var clauseEl = document.getElementById('hero-clause');
    if (scoreEl) scoreEl.textContent = String(sim.score);
    if (bandEl) bandEl.textContent = sim.band;
    if (sumEl) sumEl.innerHTML = simSummaryHtml(sim.top);
    if (openEl) openEl.setAttribute('href', '#demo=' + preset.id);
    if (noteEl) {
      var noteParts = sim.top.map(function (t) {
        var ra = riskOf(t.area.id);
        var txt = t.nav + ' w ' + t.w.toFixed(2);
        if (ra && ra.gr_url) {
          return '<a class="num-src" href="' + esc(ra.gr_url) + '" target="_blank" rel="noopener" title="' +
            esc((ra.cat_name || '') + ' GenRank.com 원본') + '">' + esc(txt) + ' <span aria-hidden="true">↗</span></a>';
        }
        return esc(txt);
      });
      noteEl.innerHTML = '이 샘플의 싸움 위험 1~3순위는 GenRank 실측 위험 가중치로 계산했어요 — ' +
        noteParts.join(' · ') + ' · 측정 주 ' + esc(META.week || '');
    }
    if (simNote) {
      simNote.innerHTML = '기본 <strong id="hero-base-score">' + sim.baseScore + '</strong> · 침범 <span id="hero-active-count">' +
        sim.active.length + '</span>개 켬 → <strong id="hero-sim-score">' + sim.score + '</strong> · 침대 1에 닿은 침범 <span id="hero-hit-bed">' +
        sim.hitCount + '</span>곳';
    }
    if (clauseEl) clauseEl.innerHTML = heroClauseHtml(sim.active);
    var heroDer = document.getElementById('hero-derived-compare');
    if (heroDer) heroDer.innerHTML = heroDerivedHtml(sim);
    setHotZones(document.getElementById('hero-plan'), sim.top);
    var plan = document.getElementById('hero-plan');
    if (plan) {
      var onIds = {};
      for (var a = 0; a < sim.active.length; a++) onIds[sim.active[a].id] = true;
      // v16.6 — 붉은색(is-hit)은 침대 1에 닿은 활성 침범(hits)의 파동·부채꼴·냄새에만. 나머지 활성 fx는 무채색.
      var hitIds = {};
      for (var hh = 0; hh < sim.hits.length; hh++) hitIds[sim.hits[hh].id] = true;
      var fxs = plan.querySelectorAll('[data-fx]');
      for (var f = 0; f < fxs.length; f++) {
        var fid = fxs[f].getAttribute('data-fx');
        var fon = !!onIds[fid];
        fxs[f].classList.toggle('is-on', fon);
        fxs[f].classList.toggle('is-hit', fon && !!hitIds[fid]);
      }
      var ftags = plan.querySelectorAll('[data-fx-tag]');
      for (var tg = 0; tg < ftags.length; tg++) {
        var tid = ftags[tg].getAttribute('data-fx-tag');
        var ton = !!onIds[tid];
        ftags[tg].classList.toggle('is-on', ton);
        ftags[tg].classList.toggle('is-hit', ton && !!hitIds[tid]);
      }
      var tape = document.getElementById('tape-bed1');
      var tapeText = document.getElementById('tape-bed1-text');
      if (tape) tape.classList.toggle('is-on', sim.hitCount > 0);
      if (tapeText) tapeText.textContent = sim.tapeText || '침대 1 충돌';
      var sleepZone = plan.querySelector('[data-zone="sleep"]');
      if (sleepZone) sleepZone.classList.toggle('is-invaded', sim.hitCount > 0);
      var sleepLabel = plan.querySelector('[data-lzone="sleep"]');
      if (sleepLabel) sleepLabel.classList.toggle('is-invaded', sim.hitCount > 0);
      var bedCap = plan.querySelector('.plan-cap-bed1');
      if (bedCap) bedCap.classList.toggle('is-off', sim.hitCount > 0);
    }
    var chips = document.querySelectorAll('[data-intrusion]');
    for (var b = 0; b < chips.length; b++) {
      var on = !!app.fx[chips[b].getAttribute('data-intrusion')];
      chips[b].classList.toggle('is-active', on);
      chips[b].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    var btns = document.querySelectorAll('[data-preset]');
    for (var p = 0; p < btns.length; p++) {
      var pon = btns[p].getAttribute('data-preset') === app.heroPreset;
      btns[p].classList.toggle('is-active', pon);
      btns[p].setAttribute('aria-pressed', pon ? 'true' : 'false');
    }
    var mScore = document.getElementById('mini-score');
    if (mScore) mScore.textContent = String(sim.score);
    var mPlan = document.getElementById('mini-plan');
    if (mPlan) mPlan.classList.toggle('is-invaded', sim.hitCount > 0);
    var mBtns = document.querySelectorAll('[data-mini-intrusion]');
    for (var mb = 0; mb < mBtns.length; mb++) {
      var mon = !!app.fx[mBtns[mb].getAttribute('data-mini-intrusion')];
      mBtns[mb].classList.toggle('is-active', mon);
      mBtns[mb].setAttribute('aria-pressed', mon ? 'true' : 'false');
    }
    renderQuick(sim);
  }

  function applyHeroPreset(id) {
    if (!heroPresetById(id)) return;
    app.heroPreset = id;
    updateHero();
  }

  /* ------------------------------------------------------------ v16.4 knock door · 4-direction quick select · revisit */
  function quickChoiceById(id) {
    for (var i = 0; i < QUICK.length; i++) if (QUICK[i].id === id) return QUICK[i];
    return null;
  }

  function currentSim() {
    var preset = heroPresetById(app.heroPreset) || PRESETS[0];
    if (!preset) return null;
    return computeSim(computePair(BASELINE.answers, preset.answers));
  }

  function simCount() {
    var n = 0;
    for (var k in app.fx) if (Object.prototype.hasOwnProperty.call(app.fx, k)) n++;
    return n;
  }

  function renderQuick(sim) {
    var card = document.getElementById('quick-card');
    if (!card || !INTRUSIONS.length) return;
    sim = sim || currentSim();
    if (app.quickIdx < 0 || app.quickIdx >= INTRUSIONS.length) app.quickIdx = 0;
    var cur = INTRUSIONS[app.quickIdx];
    var n = INTRUSIONS.length;
    var noEl = document.getElementById('quick-card-no');
    var labEl = document.getElementById('quick-card-label');
    var effEl = document.getElementById('quick-card-effect');
    var progEl = document.getElementById('quick-progress');
    if (noEl) noEl.textContent = '상황 ' + (app.quickIdx + 1) + ' / ' + n + ' · 기본 침범 강도 ' + cur.c;
    if (labEl) labEl.textContent = cur.label;
    if (effEl) effEl.textContent = cur.effect;
    if (progEl) progEl.textContent = '상황 ' + (app.quickIdx + 1) + ' / ' + n;
    var picked = app.quick[cur.id] || null;
    var dirBtns = document.querySelectorAll('[data-quick-choice]');
    for (var i = 0; i < dirBtns.length; i++) {
      var on = picked === dirBtns[i].getAttribute('data-quick-choice');
      dirBtns[i].classList.toggle('is-active', on);
      dirBtns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    var order = [];
    for (var k = 0; k < n; k++) {
      var q = INTRUSIONS[k];
      var cid = app.quick[q.id];
      if (!cid) continue;
      var cc = quickChoiceById(cid);
      if (cc) order.push(q.label + ' ' + cc.label);
    }
    var logEl = document.getElementById('quick-log');
    if (logEl) logEl.textContent = '고른 결과: ' + (order.length ? order.join(' · ') : '아직 없음');
    var stEl = document.getElementById('quick-status');
    if (stEl) {
      if (!order.length) stEl.textContent = '아직 고른 상황이 없어요. 위·왼쪽·오른쪽·아래 단추를 누르면 점수·평면도·합의 조항이 바로 바뀌어요.';
      else stEl.textContent = '지금 싸움 위험 지수 ' + (sim ? sim.score : '-') + ' / 100 · 고른 상황 ' + order.length + '개 · 추천 합의 조항 ' + (sim ? sim.active.length : 0) + '개 · 침대 1 경고 ' + (sim && sim.hitCount > 0 ? '켜짐' : '꺼짐');
    }
  }

  function applyQuickChoice(choiceId) {
    var c = quickChoiceById(choiceId);
    if (!c || !INTRUSIONS.length) return;
    var cur = INTRUSIONS[app.quickIdx];
    app.quick[cur.id] = choiceId;
    if (c.mult > 0) app.fx[cur.id] = c.mult; else delete app.fx[cur.id];
    app.simRestored = false;
    var n = INTRUSIONS.length;
    var next = -1;
    for (var step = 1; step <= n; step++) {
      var idx = (app.quickIdx + step) % n;
      if (!app.quick[INTRUSIONS[idx].id]) { next = idx; break; }
    }
    app.quickIdx = next >= 0 ? next : (app.quickIdx + 1) % n;
    updateHero();
    saveSim();
    renderRevisit();
  }

  function resetQuick() {
    app.quick = {};
    app.fx = {};
    for (var i = 0; i < DEFAULT_FX.length; i++) app.fx[DEFAULT_FX[i]] = 1;
    app.quickIdx = 0;
    app.simRestored = false;
    updateHero();
    saveSim();
    renderRevisit();
  }

  /* v16.7 — 마지막으로 저장된 점수·날짜(localStorage banssik.v16.last)로 재방문 때 변화 한 줄 비교 */
  function readLast() {
    var raw;
    try { raw = localStorage.getItem(LS_LAST); } catch (e) { return null; }
    if (!raw) return null;
    try {
      var l = JSON.parse(raw);
      if (!l || typeof l !== 'object') throw new Error('bad last');
      return l;
    } catch (e) {
      try { localStorage.removeItem(LS_LAST); } catch (e2) { /* ignore */ }
      return { __corrupt: true };
    }
  }

  function writeLast(kind, score, topNames) {
    var cur = app.last || {};
    var next = { v: 1 };
    for (var k in cur) if (Object.prototype.hasOwnProperty.call(cur, k) && k !== 'v' && k !== '__corrupt') next[k] = cur[k];
    next[kind + 'Score'] = score;
    next[kind + 'Top'] = topNames || [];
    next[kind + 'Date'] = new Date().toISOString();
    next[kind + 'Week'] = currentWeek();
    try { localStorage.setItem(LS_LAST, JSON.stringify(next)); } catch (e) { /* storage blocked: comparison line just stays hidden */ }
  }

  function saveSim() {
    var cur = currentSim();
    if (cur) writeLast('sim', cur.score, cur.top.map(function (t) { return t.nav; }));
    try {
      var keys = [], qkeys = [], k;
      for (k in app.fx) if (Object.prototype.hasOwnProperty.call(app.fx, k)) keys.push(k);
      for (k in app.quick) if (Object.prototype.hasOwnProperty.call(app.quick, k)) qkeys.push(k);
      if (!keys.length && !qkeys.length) { localStorage.removeItem(LS_SIM); return; }
      localStorage.setItem(LS_SIM, JSON.stringify({ v: 1, fx: app.fx, quick: app.quick, ts: new Date().toISOString() }));
    } catch (e) { /* storage blocked: the simulator still works */ }
  }

  function loadSim() {
    var raw;
    try { raw = localStorage.getItem(LS_SIM); } catch (e) { return null; }
    if (!raw) return null;
    try {
      var s = JSON.parse(raw);
      if (!s || typeof s !== 'object' || !s.fx || typeof s.fx !== 'object') throw new Error('bad sim');
      var fx = {}, quick = {}, k;
      for (k in s.fx) {
        if (!Object.prototype.hasOwnProperty.call(s.fx, k) || !intrusionById(k)) continue;
        var m = Number(s.fx[k]);
        if (m >= 1 && m <= 3) fx[k] = Math.round(m);
      }
      var sq = (s.quick && typeof s.quick === 'object') ? s.quick : {};
      for (k in sq) {
        if (!Object.prototype.hasOwnProperty.call(sq, k) || !intrusionById(k)) continue;
        if (quickChoiceById(sq[k])) quick[k] = sq[k];
      }
      return { fx: fx, quick: quick };
    } catch (e) {
      try { localStorage.removeItem(LS_SIM); } catch (e2) { /* ignore */ }
      return null;
    }
  }

  function renderRevisit() {
    var box = document.getElementById('revisit');
    if (!box) return;
    var parts = [];
    var cur = currentSim();
    var l = app.last;
    if (l && l.__corrupt) {
      parts.push('<p class="revisit-line" id="revisit-corrupt">지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요.</p>');
    }
    if (l && l.simScore != null && cur) {
      var sdiff = cur.score - l.simScore;
      var prevTop = (l.simTop && l.simTop.length) ? l.simTop[0] : '';
      var curTop = cur.top.length ? cur.top[0].nav : '';
      var when = '';
      try { when = l.simDate ? dateKo(new Date(l.simDate)) : ''; } catch (e) { when = ''; }
      var line = '지난번' + (when ? '(' + esc(when) + ')' : '') + ' <strong>' + l.simScore + '</strong> → 지금 <strong>' + cur.score + '</strong> (' +
        (sdiff > 0 ? '+' + sdiff : String(sdiff)) + ')';
      if (sdiff === 0 && prevTop === curTop) line += ' · 1순위 ' + esc(curTop) + ' 그대로';
      else if (prevTop && curTop && prevTop !== curTop) line += ' · 1순위 ' + esc(prevTop) + ' → ' + esc(curTop);
      else if (curTop) line += ' · 1순위 ' + esc(curTop) + (sdiff === 0 ? ' 그대로' : ' 유지');
      parts.push('<p class="revisit-line" id="revisit-delta"><strong>지난 방문 대비</strong> ' + line + '</p>');
    }
    if (app.simRestored) {
      var sim = currentSim();
      parts.push('<p class="revisit-line" id="revisit-sim"><strong>지난번 방 침범 선택 ' + simCount() + '개</strong>를 이 기기에서 그대로 불러왔어요 — 지금 싸움 위험 지수 <strong>' + (sim ? sim.score : '-') + '</strong>. <button type="button" class="link-btn" data-revisit-clear id="revisit-clear">처음 상태로</button></p>');
    }
    var b = readBoard();
    if (b && !b.__unavailable && b.names) {
      var saved = '';
      try { saved = dateKo(new Date(b.savedAt)); } catch (e) { saved = ''; }
      parts.push('<p class="revisit-line" id="revisit-board"><strong>지난번 합의서</strong> ' + esc(b.week || '') + (b.score != null ? ' 측정 주 · 싸움 위험 지수 ' + b.score : '') + ' · ' + esc((b.names.a || '룸메') + ' · ' + (b.names.b || '나')) + (saved ? ' · ' + esc(saved) + ' 저장' : '') + ' — <a href="#board">이번 달 체크판 열기</a> · <a href="' + esc(resultHashFromBoard(b)) + '">합의서 다시 보기</a></p>');
    }
    if (!parts.length) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    box.innerHTML = parts.join('');
  }

  function openKnock() {
    var knock = document.getElementById('knock');
    if (knock) knock.classList.add('is-open');
    app.knockOpen = true;
    var btn = document.getElementById('knock-btn');
    if (btn) btn.setAttribute('aria-expanded', 'true');
    var reduce = false;
    try { reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { reduce = false; }
    var go = function () {
      var demo = document.getElementById('hero-demo');
      if (!demo) return;
      try { demo.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); } catch (e) { try { demo.scrollIntoView(); } catch (e2) { /* ignore */ } }
      try { demo.focus({ preventScroll: true }); } catch (e3) { try { demo.focus(); } catch (e4) { /* ignore */ } }
    };
    if (reduce) go(); else setTimeout(go, 360);
  }

  function initQuickSwipe() {
    var card = document.getElementById('quick-card');
    if (!card) return;
    var sx = 0, sy = 0, active = false;
    card.addEventListener('touchstart', function (e) {
      if (!e.touches || e.touches.length !== 1) return;
      sx = e.touches[0].clientX; sy = e.touches[0].clientY; active = true;
    }, { passive: true });
    card.addEventListener('touchend', function (e) {
      if (!active || !e.changedTouches || !e.changedTouches.length) return;
      active = false;
      var dx = e.changedTouches[0].clientX - sx;
      var dy = e.changedTouches[0].clientY - sy;
      var ax = Math.abs(dx), ay = Math.abs(dy);
      if (Math.max(ax, ay) < 36) return;
      var dir = ax >= ay ? (dx > 0 ? 'right' : 'left') : (dy < 0 ? 'up' : 'down');
      for (var i = 0; i < QUICK.length; i++) {
        if (QUICK[i].dir === dir) { applyQuickChoice(QUICK[i].id); return; }
      }
    }, { passive: true });
  }

  function onHomeClick(e) {
    var el = e.target;
    if (!el || !el.closest) return;
    if (el.closest('#knock-btn')) { openKnock(); return; }
    var qb = el.closest('[data-quick-choice]');
    if (qb) { applyQuickChoice(qb.getAttribute('data-quick-choice')); return; }
    if (el.closest('[data-quick-reset]')) { resetQuick(); return; }
    if (el.closest('[data-revisit-clear]')) {
      app.fx = {};
      for (var di = 0; di < DEFAULT_FX.length; di++) app.fx[DEFAULT_FX[di]] = 1;
      app.quick = {}; app.quickIdx = 0; app.simRestored = false;
      try { localStorage.removeItem(LS_SIM); } catch (e0) { /* ignore */ }
      updateHero(); renderRevisit(); return;
    }
    var mini = el.closest('[data-mini-intrusion]');
    if (mini) {
      var mid = mini.getAttribute('data-mini-intrusion');
      if (app.fx[mid]) delete app.fx[mid]; else app.fx[mid] = 1;
      delete app.quick[mid];
      app.simRestored = false;
      updateHero();
      saveSim();
      renderRevisit();
      return;
    }
    var chip = el.closest('[data-intrusion]');
    if (chip) {
      var id = chip.getAttribute('data-intrusion');
      if (app.fx[id]) delete app.fx[id]; else app.fx[id] = 1;
      delete app.quick[id];
      app.simRestored = false;
      updateHero();
      saveSim();
      renderRevisit();
      return;
    }
    if (el.closest('[data-intrusion-reset]')) {
      app.fx = {}; app.quick = {}; app.quickIdx = 0; app.simRestored = false;
      updateHero(); saveSim(); renderRevisit(); return;
    }
    var preset = el.closest('[data-preset]');
    if (preset) { applyHeroPreset(preset.getAttribute('data-preset')); saveSim(); renderRevisit(); return; }
    var cc = el.closest('[data-court-case]');
    if (cc) { app.court.caseId = cc.getAttribute('data-court-case'); app.court.showSaved = null; app.court.ledgerResetArmed = false; renderCourt(); return; }
    var cs = el.closest('[data-court-side]');
    if (cs) { app.court.side = cs.getAttribute('data-court-side'); app.court.showSaved = null; app.court.ledgerResetArmed = false; renderCourt(); return; }
    var ct = el.closest('[data-court-situation]');
    if (ct) { app.court.situation = ct.getAttribute('data-court-situation'); app.court.showSaved = null; app.court.ledgerResetArmed = false; renderCourt(); return; }
    var act = el.closest('[data-action]');
    if (act) {
      var a = act.getAttribute('data-action');
      if (a === 'court-save') { saveCourtVerdict(); return; }
      if (a === 'court-ledger-reset') { courtLedgerReset(); return; }
      if (a === 'copy-court') { copyChatText('court'); return; }
      if (a === 'share-court') { shareChatText('court'); return; }
    }
  }

  function changeShort(b) {
    if (b.is_new || b.previous_rank == null) return '새 진입';
    var ch = b.rank_change || 0;
    if (ch > 0) return ch + '계단 상승';
    if (ch < 0) return (-ch) + '계단 하락';
    return '순위 유지';
  }

  /* ------------------------------------------------------------ render */
  function stageTag() {
    if (app.stage === 'quizA') return '내 답 고르기 · ' + (app.step + 1) + ' / ' + AREAS.length;
    if (app.stage === 'quizB') return '룸메 답 고르기 · ' + (app.step + 1) + ' / ' + AREAS.length;
    if (app.stage === 'shared-intro') return '룸메가 보낸 링크';
    if (app.stage === 'share') return '내 응답 링크';
    if (app.stage === 'result') return '충돌 진단과 방 규칙 합의서';
    if (app.stage === 'board') return '이번 달 체크판';
    if (app.stage === 'error') return '안내';
    return '';
  }

  function render() {
    try {
      if (document.body) document.body.classList.toggle('stage-app', app.stage !== 'home');
      if (app.stage === 'home' || !appEl || !homeEl) {
        if (homeEl) homeEl.hidden = false;
        if (appEl) { appEl.hidden = true; appEl.innerHTML = ''; }
        app._lastStage = 'home';
        updateTabs();
        return;
      }
      if (homeEl) homeEl.hidden = true;
      appEl.hidden = false;
      var inner = '';
      if (app.stage === 'quizA' || app.stage === 'quizB') inner = renderQuiz();
      else if (app.stage === 'shared-intro') inner = renderSharedIntro();
      else if (app.stage === 'share') inner = renderShare();
      else if (app.stage === 'result') inner = renderResult();
      else if (app.stage === 'board') inner = renderBoard();
      else if (app.stage === 'error') inner = renderError();
      appEl.innerHTML =
        '<div class="app-in">' +
        '<div class="stage-head"><a class="brand-mini" href="#home">← 첫 화면</a>' +
        '<span class="stage-tag">' + esc(stageTag()) + '</span></div>' +
        inner + '</div>';
      syncShareButtons();
      updateTabs();
      if (app._lastStage !== app.stage) {
        app._lastStage = app.stage;
        try { window.scrollTo(0, 0); } catch (e) { /* ignore */ }
      }
      if (app.stage === 'result') {
        var rpair = currentPair();
        if (rpair) setHotZones(document.getElementById('result-plan'), rpair.top);
        initCarousel();
        drawContract();
      }
    } catch (err) {
      try {
        appEl.hidden = false;
        appEl.innerHTML = '<div class="app-in"><div class="error-card" role="alert"><p class="code">app-error</p>' +
          '<h2>화면을 그리는 중 문제가 생겼어요</h2><p>첫 화면으로 돌아가 다시 시도해 주세요.</p>' +
          '<div class="error-actions"><a class="btn btn-primary" href="#home">첫 화면으로</a></div></div></div>';
      } catch (e2) { /* ignore */ }
    }
  }

  function renderQuiz() {
    var area = AREAS[app.step];
    var cur = app.answers[app.step];
    var n = AREAS.length;
    var pct = Math.round((app.step + 1) / n * 100);
    var opts = area.options.map(function (o, i) {
      var selected = cur === i + 1;
      return '<button type="button" class="opt' + (selected ? ' is-selected' : '') + '" data-action="pick" data-idx="' + (i + 1) + '" aria-pressed="' + (selected ? 'true' : 'false') + '">' +
        '<span class="opt-no">' + (i + 1) + '</span><span class="opt-text">' + esc(o.label) + '</span></button>';
    }).join('');
    var last = app.step === n - 1;
    var back = app.step > 0
      ? '<button type="button" class="btn btn-quiet" data-action="quiz-back" id="quiz-prev">이전</button>'
      : '<a class="btn btn-quiet" href="#home" id="quiz-home">첫 화면</a>';
    var nextLabel = last ? (app.role === 'A' ? '내 답 저장하고 링크 받기' : '결과 보기') : '다음';
    var next = '<button type="button" class="btn btn-primary" data-action="quiz-next" id="quiz-next"' + (cur == null ? ' disabled' : '') + '>' + nextLabel + '</button>';
    return '<section class="quiz" aria-label="생활 패턴 질문">' +
      '<div class="quiz-progress">' +
      '<span class="quiz-bar" id="quiz-bar" role="progressbar" aria-valuemin="1" aria-valuemax="' + n + '" aria-valuenow="' + (app.step + 1) + '" aria-label="설문 진행률"><span style="width:' + pct + '%"></span></span>' +
      '<span class="quiz-meta"><span class="quiz-step">' + (app.step + 1) + ' / ' + n + '</span><span class="quiz-nav">' + esc(area.nav) + '</span></span></div>' +
      '<h2 class="quiz-q">' + esc(area.question) + '</h2>' +
      '<p class="quiz-hint">' + esc(area.hint) + '</p>' +
      '<div class="quiz-options" role="group" aria-label="' + esc(area.question) + '">' + opts + '</div>' +
      '<p class="quiz-foot small">아래 [다음]을 누르면 다음 질문으로 넘어가요. 답은 링크에만 담겨요.</p>' +
      '</section>' +
      '<div class="cta-bar quiz-cta" id="quiz-cta">' + back + next + '</div>';
  }

  function renderSharedIntro() {
    return '<div class="panel" id="shared-intro">' +
      '<p class="kicker">룸메가 보낸 링크</p>' +
      '<h2>룸메의 답 8개가 도착했어요</h2>' +
      '<p>이제 내 답 8개만 고르면 두 사람의 충돌 진단, 타협 규칙, 방 규칙 합의서가 바로 나와요. 30초면 돼요.</p>' +
      '<p class="small">보낸 분의 답은 이 링크 안에만 담겨 있고, 서버에는 저장되지 않았어요.</p>' +
      '<div class="btn-row"><button type="button" class="btn btn-primary" data-action="start-b" id="start-b">내 답 고르기</button>' +
      '<a class="btn btn-quiet" href="#home">첫 화면으로</a></div>' +
      '</div>';
  }

  function shareLink() {
    var base = location.origin + location.pathname;
    return base + '#me=' + encToken(app.me);
  }

  function renderShare() {
    var link = shareLink();
    return '<div class="panel" id="share-panel">' +
      '<p class="kicker">내 답 저장 완료 · 8 / 8</p>' +
      '<h2>이제 이 링크를 룸메에게 보내세요</h2>' +
      '<p>룸메가 링크를 열고 자기 답 8개만 고르면, 두 사람의 충돌 진단과 방 규칙 합의서가 바로 나와요.</p>' +
      '<div class="share-link-row">' +
      '<input id="share-link" type="text" readonly aria-label="내 응답 링크" value="' + esc(link) + '">' +
      '<button type="button" class="btn btn-primary" data-action="copy-link" id="copy-link">링크 복사</button>' +
      '</div>' +
      '<p class="msg" id="copy-msg" role="status" aria-live="polite"></p>' +
      '<p class="small">링크에는 내가 고른 답 8개만 담겨요. 이름이나 비밀번호 같은 개인정보는 들어가지 않아요.</p>' +
      '</div>' +
      '<div class="panel">' +
      '<h3>같이 앉아서 이어서 하기</h3>' +
      '<p>룸메와 같은 기기에 앉아 있다면, 룸메 답을 이어서 고르고 바로 결과를 볼 수 있어요.</p>' +
      '<div class="btn-row"><button type="button" class="btn" data-action="same-device" id="same-device">룸메 답 이어서 고르기</button>' +
      '<a class="btn btn-quiet" href="#demo=owl">샘플 룸메로 결과 미리보기</a></div>' +
      '</div>';
  }

  function dataStatusHtml() {
    if (app.snapStatus === 'ok') return '';
    if (app.snapStatus === 'loading') {
      return '<div class="data-status" id="data-status" role="status">GenRank 실측 위험 가중치와 후보를 불러오는 중이에요… (불러오기 전에는 빌드에 들어 있는 ' + esc(META.week || '') + ' 측정 값으로 계산해요)</div>';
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
  }

  function categoryOf(area) {
    if (!area.category || !app.snapshot || !app.snapshot.categories) return null;
    for (var i = 0; i < app.snapshot.categories.length; i++) {
      if (app.snapshot.categories[i].key === area.category) return app.snapshot.categories[i];
    }
    return null;
  }

  function soloBrandOf(cat) {
    if (!cat) return null;
    for (var i = 0; i < cat.brands.length; i++) {
      if (cat.brands[i].coverage === 1) return cat.brands[i];
    }
    return null;
  }

  function candidatesHtml(area) {
    if (!area.category) {
      return '<p class="small">' + esc(area.noCategoryNote || '이 영역은 규칙과 반반 분담 계산으로 정리해요.') + '</p>';
    }
    if (app.snapStatus !== 'ok') {
      var note = app.snapStatus === 'failed'
        ? '지금은 GenRank 실측 후보 없이 규칙만 보여 드려요.'
        : 'GenRank 실측 후보를 불러오면 여기에 표시돼요.';
      return '<p class="small cand-note">' + esc(note) + '</p>';
    }
    var cat = categoryOf(area);
    if (!cat) return '<p class="small cand-note">이 영역의 실측 카테고리를 찾지 못했어요.</p>';
    if (!cat.brands || !cat.brands.length) {
      return '<p class="small cand-note">이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.</p>';
    }
    var rk = catRisk(cat.key) || {};
    var recRank = rk.recommend_rank;
    var ns = nSurfaces();
    var items = cat.brands.slice(0, 3).map(function (b) {
      var page = b.page ? esc(b.page) : '#';
      var cov = (b.coverage != null) ? b.coverage : ((rk.coverage && rk.coverage[b.rank] != null) ? rk.coverage[b.rank] : null);
      return '<li class="cand">' +
        '<span class="cand-rank">' + b.rank + '위</span>' +
        '<a class="cand-name" href="' + page + '">' + esc(b.name) + '</a>' +
        (b.rank === recRank ? '<span class="rec-tag">합의 1순위</span>' : '') +
        (cov != null ? '<span class="cov-badge">화면 ' + cov + '/' + ns + '곳 언급</span>' : '') +
        '<span class="cand-meta">' + esc(cat.name) + ' · ' + esc(cat.week_start) + ' 측정 · ' + esc(changeShort(b)) + '</span>' +
        '<span class="cand-links"><a class="src-link" href="' + esc(b.gr_url) + '" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></span>' +
        '</li>';
    }).join('');
    var solo = soloBrandOf(cat);
    var soloNote = solo
      ? '<p class="small solo-note">한 화면만 말한 브랜드: ' + esc(solo.name) + ' (' + solo.rank + '위) — ' + ns + '개 화면 중 1곳에서만 언급됐어요. <a class="src-link" href="' + esc(solo.gr_url) + '" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></p>'
      : '';
    return '<p class="cand-week">GenRank 실측 · ' + esc(cat.name) + ' · 측정 주 ' + esc(cat.week_start) + ' (제' + esc(app.snapshot.edition) + '주) · <a href="c/' + esc(cat.key) + '.html">카테고리 전체 보기</a></p>' +
      '<ul class="cand-list">' + items + '</ul>' + soloNote;
  }

  function budgetHtml(area) {
    var amount = app.budgets[area.id] != null ? app.budgets[area.id] : (area.budgetDefault || 20000);
    var half = Math.round(Number(amount) / 2);
    return '<div class="budget">' +
      '<label for="budget-' + esc(area.id) + '">공용 예산 (참고용)</label>' +
      '<input class="budget-input" id="budget-' + esc(area.id) + '" data-budget-area="' + esc(area.id) + '" type="number" inputmode="numeric" min="0" step="1000" value="' + esc(amount) + '">' +
      '<span class="budget-out" id="budget-out-' + esc(area.id) + '">반반 나누면 각 ' + fmtWon(half) + '</span>' +
      '<p class="budget-note">금액은 사용자가 직접 넣는 참고용 값이에요. GenRank 순위에는 가격 정보가 없어요.</p>' +
      '</div>';
  }

  function ruleOptionsHtml(area) {
    return '<div class="rule-options" role="radiogroup" aria-label="' + esc(area.title) + ' 타협 규칙">' +
      area.rules.map(function (r, i) {
        var checked = app.rules[area.id] === i;
        return '<label class="rule-opt"><input type="radio" name="rule-' + esc(area.id) + '" value="' + i + '" data-rule-area="' + esc(area.id) + '"' + (checked ? ' checked' : '') + '>' +
          '<span>' + esc(r) + '</span></label>';
      }).join('') + '</div>';
  }

  function riskLineHtml(area) {
    var rw = riskOf(area.id);
    var rk = area.category ? catRisk(area.category) : null;
    if (rk && rw.measured) {
      var cat = categoryOf(area);
      return '<p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> <strong>w ' + rw.w.toFixed(3) + '</strong> = 0.5 + ' + rw.r.toFixed(1) + '/100 ' +
        '<span class="risk-parts">화면 분열 ' + Number(rk.split).toFixed(1) + ' · 4주 변동 ' + Number(rk.vol).toFixed(1) + ' · 단독 언급 ' + Number(rk.solo).toFixed(1) +
        (cat ? ' · ' + esc(cat.name) + ' ' + esc(cat.week_start) + ' 측정' : '') + '</span></p>';
    }
    return '<p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> <strong>w ' + rw.w.toFixed(3) + '</strong> = 0.5 + ' + rw.r.toFixed(1) + '/100 ' +
      '<span class="risk-parts">연결된 측정 카테고리가 없어 6개 영역 평균 r을 써요.</span></p>';
  }

  function areaCardHtml(item, rankNo, isTop) {
    var area = item.area;
    var hazard = Math.round(item.weighted * 10) / 10;
    var rankCls = 'area-rank tag ' + (item.dist >= 50 ? 'tag-hot' : 'tag-mute');
    var badge = rankNo ? '위험 ' + rankNo + '순위 · ' + hazard : area.nav;
    var head = '<div class="area-head"><h3 class="area-title">' + esc(area.title) + '</h3>' +
      '<span class="' + rankCls + '">' + esc(badge) + '</span></div>';
    var candBlock = isTop
      ? '<p class="area-sub">우리 방 공용 구매·서비스 후보 — GenRank 실측 위험 가중치 기준</p><div class="candidates">' + candidatesHtml(area) + '</div>'
      : '';
    return '<section class="area-card' + (isTop ? ' is-top' : '') + '" data-area="' + esc(area.id) + '" id="area-' + esc(area.id) + '">' +
      head +
      '<p class="area-diff">' + esc(item.line) + '</p>' +
      '<p class="area-calc">답 차이 ' + item.dist + ' × 실측 위험 가중치 w ' + item.w.toFixed(3) + ' = 위험 점수 <strong>' + hazard.toFixed(1) + '</strong></p>' +
      riskLineHtml(area) +
      '<p class="area-sub">타협 규칙 선택</p>' + ruleOptionsHtml(area) + candBlock +
      budgetHtml(area) +
      '</section>';
  }

  function weekTrackerHtml(pair) {
    var week = currentWeek();
    var next = nextWeek();
    var html = '<div class="week-tracker" id="week-tracker">' +
      '<p class="small"><strong>주간 측정 주</strong> 이번 주 ' + esc(week) + ' 기준' +
      (next ? ' · 다음 측정 주 ' + esc(next) : '') +
      ' · 새 측정 주가 나오면 GenRank 실측 위험 가중치와 1순위 후보가 다시 계산돼요.</p>';
    var b = readBoard();
    if (b && !b.__unavailable && b.week && b.score != null && app.me && app.you &&
        b.me && b.you && b.me.join() === app.me.join() && b.you.join() === app.you.join()) {
      if (b.week !== week) {
        var diff = pair.score - b.score;
        var sign = diff > 0 ? '+' + diff : String(diff);
        html += '<p class="week-delta" id="week-delta">지난번 저장(' + esc(b.week) + ') 싸움 위험 지수 ' + b.score +
          ' → 지금(' + esc(week) + ') ' + pair.score + ' (' + sign + ')</p>';
      } else {
        html += '<p class="week-same" id="week-same">지난번 저장(' + esc(b.week) + ')과 같은 측정 주예요. 이번 주 싸움 위험 지수 ' + pair.score + '</p>';
      }
    }
    var l = app.last;
    if (l && l.resultScore != null) {
      var rd = pair.score - l.resultScore;
      var when = '';
      try { when = l.resultDate ? dateKo(new Date(l.resultDate)) : ''; } catch (e) { when = ''; }
      var prevTop = (l.resultTop && l.resultTop.length) ? l.resultTop[0] : '';
      var curTop = pair.top.length ? pair.top[0].area.nav : '';
      var deltaTxt = '지난번 합의서' + (when ? '(' + when + ')' : '') + ' 싸움 위험 지수 ' + l.resultScore + ' → 지금 ' + pair.score + ' (' +
        (rd > 0 ? '+' + rd : String(rd)) + ')';
      if (prevTop && curTop && prevTop !== curTop) deltaTxt += ' · 1순위 ' + prevTop + ' → ' + curTop;
      else if (curTop) deltaTxt += ' · 1순위 ' + curTop + (rd === 0 ? ' 그대로' : ' 유지');
      html += '<p class="week-delta last-delta" id="result-last-delta">' + esc(deltaTxt) + '</p>';
    }
    return html + '</div>';
  }

  /* v17.0 — 인스타그램 캐러셀: 가로 스냅 슬라이드 4장 + 탭/점 인디케이터 */
  function carSlides() {
    var track = document.getElementById('car-track');
    if (!track) return [];
    return track.querySelectorAll('.slide');
  }

  function carOffset(track, idx) {
    var slides = carSlides();
    if (!slides[idx] || !track) return 0;
    return slides[idx].getBoundingClientRect().left - track.getBoundingClientRect().left + track.scrollLeft;
  }

  function carSetActive(idx) {
    var tabs = document.querySelectorAll('[data-slide-to], [data-car-dot]');
    for (var i = 0; i < tabs.length; i++) {
      var el = tabs[i];
      var own = parseInt(el.getAttribute('data-slide-to') != null ? el.getAttribute('data-slide-to') : el.getAttribute('data-car-dot'), 10);
      var on = own === idx;
      el.classList.toggle('is-active', on);
      if (el.hasAttribute('aria-selected') || el.getAttribute('role') === 'tab') el.setAttribute('aria-selected', on ? 'true' : 'false');
      if (el.getAttribute('data-car-dot') != null) {
        if (on) el.setAttribute('aria-current', 'true'); else el.removeAttribute('aria-current');
      }
    }
    var live = document.getElementById('car-now');
    if (live) live.textContent = (idx + 1) + ' / 4';
    var track = document.getElementById('car-track');
    if (track) {
      var slides = track.querySelectorAll('.slide');
      if (slides[idx] && slides[idx].offsetHeight > 0) track.style.height = slides[idx].offsetHeight + 'px';
    }
  }

  function carGo(idx) {
    var track = document.getElementById('car-track');
    if (!track) return;
    if (idx < 0) idx = 0; if (idx > 3) idx = 3;
    var left = carOffset(track, idx);
    try { track.scrollTo({ left: left, behavior: 'smooth' }); } catch (e) { track.scrollLeft = left; }
    carSetActive(idx);
  }

  function initCarousel() {
    var track = document.getElementById('car-track');
    if (!track) return;
    carSetActive(0);
    track.addEventListener('scroll', function () {
      var slides = carSlides();
      var best = 0, bestD = Infinity;
      for (var i = 0; i < slides.length; i++) {
        var d = Math.abs(carOffset(track, i) - track.scrollLeft);
        if (d < bestD) { bestD = d; best = i; }
      }
      carSetActive(best);
    }, { passive: true });
    track.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      var slides = carSlides();
      var cur = 0, bestD = Infinity;
      for (var i = 0; i < slides.length; i++) {
        var d = Math.abs(carOffset(track, i) - track.scrollLeft);
        if (d < bestD) { bestD = d; cur = i; }
      }
      carGo(e.key === 'ArrowRight' ? Math.min(3, cur + 1) : Math.max(0, cur - 1));
      e.preventDefault();
    });
  }

  function renderResult() {
    var pair = currentPair();
    if (!pair) {
      return '<div class="error-card" role="alert"><p class="code">empty-result</p>' +
        '<h2>결과를 만들 답이 없어요</h2><p>두 사람의 답이 모두 있어야 결과를 만들 수 있어요.</p>' +
        '<div class="error-actions"><a class="btn btn-primary" href="#start">내 답 고르기 시작</a>' +
        '<a class="btn" href="#demo=owl">샘플 룸메로 체험하기</a></div></div>';
    }
    var topHtml = pair.top.map(function (it, i) { return areaCardHtml(it, i + 1, true); }).join('');
    var restHtml = pair.rest.map(function (it) { return areaCardHtml(it, null, false); }).join('');
    var summary = summaryHtml(pair);
    var verdictLine;
    if (pair.score === 0) verdictLine = '8가지가 모두 같아요. 그래도 규칙을 적어 두면 나중에 덜 부딪혀요.';
    else verdictLine = '가장 크게 부딪히는 곳은 ' + pair.top.map(function (it) { return it.area.nav; }).join(', ') + ' 3곳이에요. 아래에서 규칙을 골라 보세요.';
    var topPills = pair.top.map(function (it, i) {
      var hazard = Math.round(it.weighted * 10) / 10;
      return '<li class="res-top-pill"><span class="res-top-no">' + (i + 1) + '위</span>' +
        '<span class="res-top-name">' + esc(it.area.nav) + '</span>' +
        '<span class="res-top-score">' + hazard.toFixed(1) + '</span></li>';
    }).join('');
    var tabs = [
      ['요약·행동', '1) 요약·다음 행동'],
      ['단순 vs 가중', '2) 단순 평균 vs 실측 가중'],
      ['합의서', '3) 등기 합의서 미리보기'],
      ['주간 체크', '4) 주간 체크·재점검']
    ];
    var tabHtml = tabs.map(function (tb, i) {
      return '<button type="button" class="car-tab' + (i === 0 ? ' is-active' : '') + '" role="tab" id="car-tab-' + i + '"' +
        ' data-slide-to="' + i + '" aria-selected="' + (i === 0 ? 'true' : 'false') + '" aria-controls="slide-' + (i + 1) + '"' +
        ' aria-label="' + esc(tb[1]) + '">' + esc(tb[0]) + '</button>';
    }).join('');
    var dotsHtml = tabs.map(function (tb, i) {
      return '<button type="button" class="car-dot' + (i === 0 ? ' is-active' : '') + '" data-car-dot="' + i + '"' +
        ' aria-label="' + esc(tb[1] + ' 슬라이드로 이동') + '"' + (i === 0 ? ' aria-current="true"' : '') + '></button>';
    }).join('');

    return '<div class="result" id="result-view">' +
      '<div class="result-head">' +
      '<div class="result-title-row"><div><p class="kicker">2인 충돌 진단 · 싸움 위험 지수 · 방 규칙 합의서</p><h2>우리 방 규칙 합의서가 나왔어요</h2></div>' +
      '<span class="stamp-mark" aria-hidden="true">반씩</span></div>' +
      '</div>' +
      '<article class="res-card" id="res-card" aria-label="핵심 결과 요약 카드">' +
      '<header class="res-card-head"><span class="res-avatar" aria-hidden="true">반</span>' +
      '<div class="res-who"><p class="res-name">반씩 살기</p><p class="res-sub">측정 주 ' + esc(currentWeek()) + ' · 두 사람의 답 8개</p></div>' +
      '<span class="res-tag">합의서</span></header>' +
      '<div class="res-hero">' +
      '<div class="verdict"><div class="verdict-score"><span class="num" id="verdict-score">' + pair.score + '</span><span class="den"> / 100</span></div>' +
      '<div class="verdict-score-label">싸움 위험 지수</div>' +
      '<div class="verdict-band" id="verdict-band">' + esc(pair.band) + '</div></div>' +
      '<div class="res-plan-badge" id="result-plan" aria-label="부딪히는 3곳을 표시한 방 평면도">' + PLAN_SVG + '</div>' +
      '</div>' +
      '<ol class="res-top3" id="res-top3" aria-label="위험 1~3순위">' + topPills + '</ol>' +
      '<p class="verdict-line" id="verdict-line">' + esc(verdictLine) + '</p>' +
      '<p class="verdict-formula" id="verdict-formula">Σ(두 사람 답 차이 × GenRank 실측 위험 가중치 w) ÷ Σw · 측정 주 ' + esc(currentWeek()) + '</p>' +
      '<div class="names">' +
      '<label class="name-field" for="name-1">첫 번째 사람 (서명 1)<input id="name-1" type="text" maxlength="14" data-name="a" value="' + esc(app.names.a) + '"></label>' +
      '<label class="name-field" for="name-2">두 번째 사람 (서명 2)<input id="name-2" type="text" maxlength="14" data-name="b" value="' + esc(app.names.b) + '"></label>' +
      '</div>' +
      '</article>' +
      dataStatusHtml() +
      '<div class="carousel" id="result-carousel" aria-label="결과 상세 캐러셀">' +
      '<div class="car-tabs" role="tablist" aria-label="결과 상세 슬라이드 4장">' + tabHtml + '</div>' +
      '<div class="car-track" id="car-track" tabindex="0" aria-label="가로로 밀어 보세요 — 결과 상세 슬라이드 4장">' +
      '<section class="slide" id="slide-1" data-slide="0" role="tabpanel" aria-label="1) 요약·다음 행동">' +
      '<p class="slide-kicker">1 · 요약과 다음 행동</p>' +
      '<h3 class="summary-head">충돌 포인트 3줄 요약</h3>' +
      '<ol class="summary-list" id="conflict-summary">' + summary + '</ol>' +
      '<div class="next-steps" id="next-steps">' +
      '<p class="next-kicker">결과를 받은 다음 행동 3단계</p>' +
      '<ol class="next-list">' +
      '<li><strong>합의서 PNG 저장</strong> → 룸메에게 단톡·메시지로 보내 서명 이름을 같이 확인해요.</li>' +
      '<li><strong>당번·재점검 .ics 저장</strong> → 휴대폰 캘린더에 추가하면 8주 당번, 1개월 뒤 재점검, 밤 10시 55분 소등 전 체크가 알려 줘요.</li>' +
      '<li><strong>이번 달 체크판에 저장</strong> → 입주 후 매주 체크하고, 싸울 때는 <a href="#court">10초 갈등 판결소</a>에서 판결 영수증을 받아요.</li>' +
      '</ol>' +
      '<div class="chat-copy-row">' +
      '<button type="button" class="btn btn-primary" data-action="copy-chat" id="copy-chat-result">단톡방 문구 복사</button>' +
      '<button type="button" class="btn btn-quiet" data-action="share-chat" id="share-chat-result" data-share-when-supported hidden>공유 시트로 보내기</button>' +
      '</div>' +
      '<p class="copy-msg" id="copy-chat-msg" role="status" aria-live="polite"></p>' +
      '<textarea class="chat-fallback" id="chat-fallback" readonly hidden aria-label="단톡방 문구"></textarea>' +
      '<div class="weekly-row" id="weekly-row">' +
      '<button type="button" class="btn" data-action="save-ics-weekly" id="save-ics-weekly">주간 재점검 리마인더 .ics 저장</button>' +
      '<span class="small weekly-note">매주 월요일 08:00 반복 · RRULE:FREQ=WEEKLY · 새 측정 주는 월요일 03:00 KST 자동 갱신 구성(GENRANK_API_KEY 등록 후)</span>' +
      '</div>' +
      '</div>' +
      '</section>' +
      '<section class="slide" id="slide-2" data-slide="1" role="tabpanel" aria-label="2) 단순 평균 vs 실측 가중">' +
      '<p class="slide-kicker">2 · 단순 평균 vs 실측 가중 w</p>' +
      slide2ContrastHtml() +
      derivedCompareHtml(pair) +
      slide2SourceHtml(pair) +
      '<p class="small">가중치 미적용은 모든 w를 1로 두고 같은 식으로 다시 계산한 값이에요. 실측 가중은 GenRank.com 6개 화면의 4주 언급 표(matrix)와 5주 순위 추이(history)를 교차해 만든 w(0.5 + r/100)를 씁니다.</p>' +
      '</section>' +
      '<section class="slide" id="slide-3" data-slide="2" role="tabpanel" aria-label="3) 등기 합의서 미리보기">' +
      '<p class="slide-kicker">3 · 등기 합의서 미리보기</p>' +
      '<div class="contract-preview"><h2>합의서 미리보기</h2>' +
      '<canvas id="contract-canvas" width="1080" height="1500" aria-label="서명란 있는 방 규칙 합의서 미리보기"></canvas>' +
      '<p class="small">아래 [합의서 PNG 저장]을 누르면 이 이미지를 파일로 받아요. 서명란에 두 사람의 이름이 들어가요.</p></div>' +
      '</section>' +
      '<section class="slide" id="slide-4" data-slide="3" role="tabpanel" aria-label="4) 주간 체크·재점검">' +
      '<p class="slide-kicker">4 · 주간 체크와 재점검</p>' +
      weekTrackerHtml(pair) +
      '<div class="actions" id="result-actions">' +
      '<button type="button" class="btn" data-action="save-ics-duty" id="save-ics-duty">당번 캘린더 .ics 저장</button>' +
      '<button type="button" class="btn" data-action="save-ics-review" id="save-ics-review">1개월 뒤 재점검 .ics 저장</button>' +
      '<button type="button" class="btn" data-action="save-ics-lights" id="save-ics-lights">밤 10시 55분 소등 전 체크 .ics 저장</button>' +
      '<button type="button" class="btn" data-action="save-board" id="save-board">이번 달 체크판에 저장</button>' +
      '</div>' +
      '<p class="save-msg" id="save-msg" role="status" aria-live="polite"></p>' +
      '</section>' +
      '</div>' +
      '<div class="car-dots" role="group" aria-label="슬라이드 위치">' + dotsHtml + '<span class="car-now" id="car-now" aria-live="polite">1 / 4</span></div>' +
      '</div>' +
      '<div class="res-feed" id="res-feed">' +
      '<h3 class="feed-head">위험 1~3순위 — 타협 규칙 고르기</h3>' +
      topHtml +
      '<details class="more-areas"><summary>나머지 ' + pair.rest.length + '개 영역 규칙도 정하기</summary>' + restHtml + '</details>' +
      '</div>' +
      '<div class="cta-bar result-cta" id="result-cta"><button type="button" class="btn btn-primary" data-action="save-png" id="save-png">합의서 PNG 저장</button></div>' +
      '</div>';
  }

  function renderError() {
    var e = app.error || { code: 'error', title: '문제가 생겼어요', body: '잠시 후 다시 시도해 주세요.', hint: '' };
    return '<div class="error-card" id="error-card" role="alert">' +
      '<p class="code">' + esc(e.code) + '</p>' +
      '<h2>' + esc(e.title) + '</h2>' +
      '<p>' + esc(e.body) + '</p>' +
      (e.hint ? '<p class="small">' + esc(e.hint) + '</p>' : '') +
      '<div class="error-actions">' +
      '<a class="btn btn-primary" href="#start" id="err-restart">내 답 고르기 시작</a>' +
      '<a class="btn" href="#demo=owl" id="err-demo">샘플 룸메로 체험하기</a>' +
      '<a class="btn btn-quiet" href="#home" id="err-home">첫 화면으로</a>' +
      '</div></div>';
  }

  function showError(code, title, body, hint) {
    app.error = { code: code, title: title, body: body, hint: hint || '' };
    app.stage = 'error';
    render();
  }

  /* ------------------------------------------------------------ board */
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
    else { app.board = b; app.boardEmpty = null; }
    app.stage = 'board';
    render();
  }

  function monthWeeks(year, monthIdx) {
    // Monday-start weeks covering the month (monthIdx 0-11)
    var first = new Date(year, monthIdx, 1);
    var last = new Date(year, monthIdx + 1, 0);
    var dow = (first.getDay() + 6) % 7; // Mon=0
    var monday = new Date(year, monthIdx, 1 - dow);
    var weeks = [];
    while (monday <= last) {
      var start = monday < first ? first : new Date(monday);
      var sunday = new Date(monday.getTime() + 6 * 86400000);
      var end = sunday > last ? last : sunday;
      weeks.push({ start: start, end: end });
      monday = new Date(monday.getTime() + 7 * 86400000);
    }
    return weeks;
  }

  function renderBoard() {
    if (!app.board) {
      var msg;
      if (app.boardEmpty === 'unavailable') msg = '이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요.';
      else if (app.boardEmpty === 'corrupt') msg = '저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요.';
      else msg = '먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 누르면, 이번 달 주차별 청소·쓰레기·빨래·환기 체크판이 여기에 채워져요.';
      return '<div class="panel board-empty" id="board-empty">' +
        '<p class="kicker">이번 달 체크판</p>' +
        '<h2>아직 저장된 합의서가 없어요</h2>' +
        '<p>' + esc(msg) + '</p>' +
        '<div class="btn-row"><a class="btn btn-primary" href="#start">3분 합의서 만들기</a>' +
        '<a class="btn" href="#demo=owl">샘플로 체험하기</a></div></div>';
    }
    var b = app.board;
    var parts = String(b.month || '').split('-');
    var y = parseInt(parts[0], 10) || new Date().getFullYear();
    var mIdx = (parseInt(parts[1], 10) || (new Date().getMonth() + 1)) - 1;
    var weeks = monthWeeks(y, mIdx);
    var n1 = (b.names && b.names.a) || '룸메';
    var n2 = (b.names && b.names.b) || '나';
    var checks = b.checks || {};
    var ruleChecks = b.ruleChecks || {};

    var ruleRows = AREAS.map(function (a) {
      var ri = (b.rules && b.rules[a.id]) || 0;
      var text = a.rules[ri] || a.rules[0];
      var done = !!ruleChecks[a.id];
      return '<li class="board-rule' + (done ? ' is-done' : '') + '">' +
        '<input type="checkbox" id="br-' + esc(a.id) + '" data-board-rule="' + esc(a.id) + '"' + (done ? ' checked' : '') + '>' +
        '<span class="r"><strong>' + esc(a.nav) + '</strong> — ' + esc(text) + '</span></li>';
    }).join('');

    var taskDefs = [
      { key: 'clean', label: '청소' },
      { key: 'trash', label: '쓰레기' },
      { key: 'laundry', label: '빨래' },
      { key: 'air', label: '환기' }
    ];
    function whoFor(taskKey, wi) {
      if (taskKey === 'clean') return wi % 2 === 0 ? n1 : n2;
      if (taskKey === 'trash') return wi % 2 === 0 ? n2 : n1;
      if (taskKey === 'laundry') return wi % 2 === 0 ? n1 + ' · ' + n2 : '각자';
      return '함께';
    }
    var headRow = '<div class="week-row week-head"><span>주차</span>' +
      taskDefs.map(function (t) { return '<span class="task">' + t.label + '</span>'; }).join('') + '</div>';
    var rows = weeks.map(function (w, wi) {
      var label = (mIdx + 1) + '월 ' + (wi + 1) + '주차';
      var range = (w.start.getMonth() + 1) + '.' + w.start.getDate() + '–' + (w.end.getMonth() + 1) + '.' + w.end.getDate();
      var cells = taskDefs.map(function (t) {
        var key = 'w' + wi + '-' + t.key;
        var checked = !!checks[key];
        return '<div class="task' + (checked ? ' is-done' : '') + '">' +
          '<label><input type="checkbox" data-board-check="' + key + '" aria-label="' + esc(label + ' ' + t.label) + '"' + (checked ? ' checked' : '') + '>' +
          '<span class="who">' + esc(whoFor(t.key, wi)) + '</span></label></div>';
      }).join('');
      return '<div class="week-row" data-week="' + wi + '"><div class="week-label">' + label + '<small>' + range + '</small></div>' + cells + '</div>';
    }).join('');

    var savedDate = '';
    try { savedDate = dateKo(new Date(b.savedAt)); } catch (e) { savedDate = ''; }

    return '<div class="board" id="board-view">' +
      '<div class="board-head"><p class="kicker">이번 달 당번·규칙 체크판</p>' +
      '<div class="board-month" id="board-month">' + y + '년 ' + (mIdx + 1) + '월</div>' +
      '<p class="board-meta">' + esc(n1) + ' · ' + esc(n2) + (savedDate ? ' · ' + esc(savedDate) + ' 저장' : '') + '</p>' +
      '<p class="small board-week">합의서 측정 주 ' + esc(b.week || '—') + ' · 지금 이 사이트 측정 주 ' + esc(currentWeek()) + (b.score != null ? ' · 그때 싸움 위험 지수 ' + b.score : '') + '</p></div>' +
      '<section class="board-section"><h2>이번 달 규칙</h2>' +
      '<p class="small">지킨 규칙은 체크해 두세요. 체크한 내용은 이 기기에만 저장돼요.</p>' +
      '<ul class="board-rules">' + ruleRows + '</ul></section>' +
      '<section class="board-section"><h2>주차별 당번 체크</h2>' +
      '<p class="small">청소·쓰레기 당번은 주마다 번갈아요. 한 일은 그 주 칸에 체크하세요.</p>' +
      '<div class="board-weeks">' + headRow + rows + '</div></section>' +
      '<div class="board-actions">' +
      '<button type="button" class="btn" data-action="board-ics-duty" id="board-ics-duty">당번 .ics 다시 받기</button>' +
      '<button type="button" class="btn" data-action="board-ics-review" id="board-ics-review">재점검 .ics 받기</button>' +
      '<button type="button" class="btn" data-action="board-ics-lights" id="board-ics-lights">밤 10시 55분 소등 전 체크 .ics 받기</button>' +
      '<button type="button" class="btn" data-action="board-ics-weekly" id="board-ics-weekly">주간 재점검 리마인더 .ics 받기</button>' +
      '<a class="btn btn-primary" id="board-back-result" href="' + esc(resultHashFromBoard(b)) + '">합의서 다시 보기</a>' +
      '<button type="button" class="btn btn-quiet" data-action="board-reset" id="board-reset">' + (app.resetArmed ? '한 번 더 누르면 지워요' : '체크판 지우기') + '</button>' +
      '</div>' +
      '<p class="save-msg" id="board-msg" role="status" aria-live="polite"></p>' +
      '</div>';
  }

  function resultHashFromBoard(b) {
    return '#me=' + encToken(b.me) + '&b=' + encToken(b.you);
  }

  function saveBoardToStorage(patch) {
    try {
      if (patch) localStorage.setItem(LS_BOARD, JSON.stringify(app.board));
      return true;
    } catch (e) { return false; }
  }

  /* ------------------------------------------------------------ contract PNG (canvas) */
  var PAPER = '#FAF9F6', PAPER2 = '#F1EFE8', INK = '#181816', MUTED = '#5F5C55', HAIR = '#DDDAD2', STAMP = '#B03A2E', TEAL = '#1F5C58';
  var FONT_SERIF = '"Hahmlet", "Noto Serif KR", "Noto Serif CJK KR", "Nanum Myeongjo", "AppleMyungjo", Georgia, serif';
  var FONT_SANS = '"Pretendard", "Apple SD Gothic Neo", "Noto Sans KR", "Noto Sans CJK KR", "Malgun Gothic", sans-serif';

  function wrapCanvas(ctx, text, maxWidth) {
    var lines = [];
    var paras = String(text).split('\n');
    for (var p = 0; p < paras.length; p++) {
      var words = paras[p].split(' ');
      var cur = '';
      for (var i = 0; i < words.length; i++) {
        var trial = cur ? cur + ' ' + words[i] : words[i];
        if (ctx.measureText(trial).width <= maxWidth) { cur = trial; continue; }
        if (cur) lines.push(cur);
        cur = '';
        var word = words[i];
        // break very long word by characters
        var piece = '';
        for (var k = 0; k < word.length; k++) {
          if (ctx.measureText(piece + word[k]).width <= maxWidth) piece += word[k];
          else { if (piece) lines.push(piece); piece = word[k]; }
        }
        cur = piece;
      }
      lines.push(cur);
    }
    return lines.length ? lines : [''];
  }

  function paintContract(ctx, H) {
    var W = 1080, pad = 84;
    ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H);
    // v16.3 — fine registration-paper grid (등기·가계약서 감성)
    ctx.save();
    ctx.strokeStyle = '#F0EDE6'; ctx.lineWidth = 1;
    for (var gx = pad; gx <= W - pad; gx += 30) {
      ctx.beginPath(); ctx.moveTo(gx + 0.5, 92); ctx.lineTo(gx + 0.5, H - 40); ctx.stroke();
    }
    for (var gy = 92; gy <= H - 40; gy += 30) {
      ctx.beginPath(); ctx.moveTo(pad, gy + 0.5); ctx.lineTo(W - pad, gy + 0.5); ctx.stroke();
    }
    ctx.restore();

    var pair = currentPair();
    var score = pair ? pair.score : 0;
    var band = pair ? pair.band : '';
    var today = new Date();
    var n1 = (app.names.a || '룸메').trim() || '룸메';
    var n2 = (app.names.b || '나').trim() || '나';
    var week = (app.snapshot && app.snapshot.week_start) || META.week || '';
    var docNo = '제 v17.0.1-' + String(week).replace(/-/g, '') + '-' + score + '호';
    var y = 64;

    // top header row + thick ink rule + document number
    ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = INK; ctx.font = '700 27px ' + FONT_SANS; ctx.textAlign = 'left';
    ctx.fillText('반씩 살기', pad, y);
    ctx.fillStyle = MUTED; ctx.font = '23px ' + FONT_SANS; ctx.textAlign = 'right';
    ctx.fillText(dateKo(today) + ' · GenRank 실측 ' + week + ' 기준', W - pad, y);
    ctx.textAlign = 'left';
    ctx.strokeStyle = INK; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(pad, 86); ctx.lineTo(W - pad, 86); ctx.stroke();
    ctx.fillStyle = MUTED; ctx.font = '700 22px ' + FONT_SANS;
    ctx.fillText('문서 번호 ' + docNo + '  ·  쪽 1 / 1  ·  등기 방 규칙 합의서', pad, 126);
    y = 210;

    // title + red circular 반씩 seal (slightly rotated, 등기 도장)
    ctx.fillStyle = INK; ctx.font = '900 84px ' + FONT_SERIF; ctx.textAlign = 'left';
    ctx.fillText('방 규칙 합의서', pad, y);
    ctx.save();
    ctx.translate(W - pad - 62, y - 36);
    ctx.rotate(-0.14);
    ctx.strokeStyle = STAMP; ctx.lineWidth = 4.5;
    ctx.beginPath(); ctx.arc(0, 0, 54, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.arc(0, 0, 46, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = STAMP; ctx.font = '900 34px ' + FONT_SERIF; ctx.textAlign = 'center';
    ctx.fillText('반씩', 0, 12);
    ctx.restore();
    ctx.textAlign = 'left';
    y += 48;
    ctx.fillStyle = MUTED; ctx.font = '600 29px ' + FONT_SERIF;
    ctx.fillText('입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서', pad, y);
    y += 56;

    // intro paragraph
    ctx.fillStyle = INK; ctx.font = '27px ' + FONT_SANS;
    var intro = '아래 두 사람은 함께 사는 방에서 지킬 규칙을 다음과 같이 정하고, 서로 존중하며 지키기로 한다.';
    var introLines = wrapCanvas(ctx, intro, W - pad * 2);
    for (var i = 0; i < introLines.length; i++) { ctx.fillText(introLines[i], pad, y); y += 39; }
    y += 22;

    // verdict block — thick top rule, big Hahmlet score
    ctx.strokeStyle = INK; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
    y += 54;
    ctx.fillStyle = INK; ctx.font = '800 43px ' + FONT_SERIF;
    ctx.fillText('싸움 위험 지수 ' + score + ' / 100 · ' + band, pad, y);
    y += 44;
    ctx.fillStyle = MUTED; ctx.font = '25px ' + FONT_SANS;
    ctx.fillText('가장 크게 부딪히는 곳: ' + (pair ? pair.top.map(function (t) { return t.area.nav; }).join(', ') : '') + ' · GenRank 실측 ' + week + ' 기준', pad, y);
    y += 58;

    // conflict summary 3 lines — stamp-red numbered badges, weight by distance
    ctx.fillStyle = MUTED; ctx.font = '700 23px ' + FONT_SANS;
    ctx.fillText('충돌 포인트', pad, y); y += 42;
    if (pair) {
      for (var t = 0; t < pair.top.length; t++) {
        var hot = pair.top[t].dist >= 50;
        ctx.fillStyle = hot ? STAMP : PAPER2;
        ctx.fillRect(pad, y - 29, 30, 30);
        ctx.fillStyle = hot ? PAPER : MUTED;
        ctx.font = '700 20px ' + FONT_SANS; ctx.textAlign = 'center';
        ctx.fillText(String(t + 1), pad + 15, y - 8);
        ctx.textAlign = 'left';
        ctx.fillStyle = INK; ctx.font = (hot ? '700 ' : '') + '28px ' + FONT_SANS;
        var lines = wrapCanvas(ctx, pair.top[t].line, W - pad * 2 - 46);
        for (var l = 0; l < lines.length; l++) { ctx.fillText(lines[l], pad + 46, y); y += 39; }
        y += 10;
      }
    }
    y += 22;

    // agreed rules (all 8)
    ctx.strokeStyle = HAIR; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
    y += 48;
    ctx.fillStyle = MUTED; ctx.font = '700 23px ' + FONT_SANS;
    ctx.fillText('합의한 규칙', pad, y); y += 44;
    ctx.fillStyle = INK; ctx.font = '28px ' + FONT_SANS;
    for (var a = 0; a < AREAS.length; a++) {
      var area = AREAS[a];
      var rIdx = app.rules[area.id] || 0;
      var ruleText = (a + 1) + '. [' + area.nav + '] ' + area.rules[rIdx];
      var rl = wrapCanvas(ctx, ruleText, W - pad * 2 - 24);
      for (var m = 0; m < rl.length; m++) {
        ctx.fillText(rl[m], pad + (m === 0 ? 0 : 22), y);
        y += 39;
      }
      y += 12;
    }
    y += 16;

    // signatures
    ctx.strokeStyle = INK; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
    y += 46;
    ctx.fillStyle = MUTED; ctx.font = '700 23px ' + FONT_SANS;
    ctx.fillText('서명 — 위 내용을 함께 지키기로 한다.', pad, y); y += 28;
    var boxW = Math.floor((W - pad * 2 - 36) / 2), boxH = 176, by = y + 6;
    var names = [n1, n2];
    for (var s = 0; s < 2; s++) {
      var bx = pad + s * (boxW + 36);
      ctx.strokeStyle = INK; ctx.lineWidth = 2.5;
      ctx.strokeRect(bx, by, boxW, boxH);
      ctx.fillStyle = MUTED; ctx.font = '21px ' + FONT_SANS;
      ctx.fillText('서명자 ' + (s + 1), bx + 24, by + 40);
      ctx.fillStyle = INK; ctx.font = '800 42px ' + FONT_SERIF;
      ctx.fillText(names[s], bx + 24, by + 98);
      ctx.strokeStyle = MUTED; ctx.lineWidth = 2;
      ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(bx + 24, by + 144); ctx.lineTo(bx + boxW - 24, by + 144); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = MUTED; ctx.font = '21px ' + FONT_SANS;
      ctx.textAlign = 'right';
      ctx.fillText('서명', bx + boxW - 28, by + 134);
      // red circular stamp, slightly rotated
      ctx.save();
      ctx.translate(bx + boxW - 62, by + 62);
      ctx.rotate(-0.14);
      ctx.strokeStyle = STAMP; ctx.lineWidth = 3.5;
      ctx.beginPath(); ctx.arc(0, 0, 31, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = STAMP; ctx.font = '900 23px ' + FONT_SERIF; ctx.textAlign = 'center';
      ctx.fillText('반씩', 0, 8);
      ctx.restore();
      ctx.textAlign = 'left';
    }
    by += boxH;
    y = by + 40;

    // footer
    ctx.fillStyle = MUTED; ctx.font = '21px ' + FONT_SANS;
    ctx.fillText('반씩 살기 · 이 합의서는 이 기기에서만 만들어졌어요. 출처: GenRank.com (' + week + ' 측정 주)', pad, y);
    y += 30;
    return y + 56;
  }

  function drawContract() {
    var c = document.getElementById('contract-canvas');
    if (!c) return null;
    var ctx = c.getContext('2d');
    if (!ctx) return null;
    // measure pass on the existing canvas, then resize to content height and paint again
    c.width = 1080; c.height = 2400;
    var bottom = paintContract(ctx, 2400);
    var h = Math.max(1400, bottom);
    c.width = 1080; c.height = h;
    paintContract(ctx, h);
    return c;
  }

  function saveContractPng() {
    var c = drawContract();
    if (!c) { setSaveMsg('합의서 미리보기를 만들지 못했어요. 페이지를 새로고침한 뒤 다시 시도해 주세요.', true); return; }
    var name = '방규칙-합의서.png';
    if (c.toBlob) {
      c.toBlob(function (blob) {
        if (!blob) { saveContractPngDataUrl(c, name); return; }
        downloadBlob(blob, name);
        setSaveMsg('합의서 PNG를 저장했어요. 서명란에 두 사람의 이름이 들어 있어요.', false);
      }, 'image/png');
    } else {
      saveContractPngDataUrl(c, name);
    }
  }
  function saveContractPngDataUrl(c, name) {
    try {
      var a = document.createElement('a');
      a.href = c.toDataURL('image/png');
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setSaveMsg('합의서 PNG를 저장했어요.', false);
    } catch (e) {
      setSaveMsg('이 브라우저에서는 PNG 저장이 막혀 있어요. 합의서 미리보기를 길게 눌러 저장해 주세요.', true);
    }
  }
  function downloadBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = filename; a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { try { URL.revokeObjectURL(url); a.remove(); } catch (e) { /* ignore */ } }, 2000);
  }
  function setSaveMsg(text, warn) {
    var el = document.getElementById('save-msg') || document.getElementById('board-msg');
    if (!el) return;
    el.className = 'save-msg ' + (warn ? 'warn' : 'ok');
    el.innerHTML = text;
  }

  /* ------------------------------------------------------------ ICS export */
  function icsEsc(s) {
    return String(s == null ? '' : s)
      .replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
  }
  function foldIcs(line) {
    // RFC 5545: fold at 75 octets (UTF-8), continuation lines start with a space
    var enc = typeof TextEncoder !== 'undefined' ? new TextEncoder() : null;
    function octets(str) { return enc ? enc.encode(str).length : str.length; }
    var out = '', cur = '', curLen = 0, limit = 75;
    for (var i = 0; i < line.length; i++) {
      var ch = line[i];
      var cl = octets(ch);
      if (curLen + cl > limit) {
        out += cur + '\r\n ';
        cur = ''; curLen = 0; limit = 74;
      }
      cur += ch; curLen += cl;
    }
    return out + cur;
  }
  function icsLines(lines) { return lines.map(foldIcs).join('\r\n') + '\r\n'; }
  function icsStamp(d) {
    function p(n) { return (n < 10 ? '0' : '') + n; }
    return d.getUTCFullYear() + p(d.getUTCMonth() + 1) + p(d.getUTCDate()) + 'T' + p(d.getUTCHours()) + p(d.getUTCMinutes()) + p(d.getUTCSeconds()) + 'Z';
  }
  function icsLocal(d) {
    function p(n) { return (n < 10 ? '0' : '') + n; }
    return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + 'T' + p(d.getHours()) + p(d.getMinutes()) + '00';
  }
  function addDays(d, n) { return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n, d.getHours(), d.getMinutes()); }

  function buildDutyIcs(names, meArr, youArr) {
    var now = new Date();
    var start = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 20, 0, 0);
    var dow = (start.getDay() + 6) % 7; // Mon=0
    start = addDays(start, 7 - dow); // next Monday
    var n1 = names.a || '룸메', n2 = names.b || '나';
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//BanSsik//RoomAgreement//KO',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'X-WR-CALNAME:반씩 살기 — 청소·쓰레기 당번',
      'X-WR-TIMEZONE:Asia/Seoul',
      'BEGIN:VTIMEZONE',
      'TZID:Asia/Seoul',
      'BEGIN:STANDARD',
      'DTSTART:19700101T000000',
      'TZOFFSETFROM:+0900',
      'TZOFFSETTO:+0900',
      'TZNAME:KST',
      'END:STANDARD',
      'END:VTIMEZONE'
    ];
    for (var w = 0; w < 8; w++) {
      var mon = addDays(start, w * 7);
      var thu = addDays(mon, 3);
      var cleaner = w % 2 === 0 ? n1 : n2;
      var trash = w % 2 === 0 ? n2 : n1;
      var monEnd = new Date(mon.getTime() + 30 * 60000);
      var thuEnd = new Date(thu.getTime() + 20 * 60000);
      lines.push('BEGIN:VEVENT');
      lines.push('UID:banssik-v16-duty-w' + w + '-clean@ban-ssik');
      lines.push('DTSTAMP:' + icsStamp(now));
      lines.push('DTSTART;TZID=Asia/Seoul:' + icsLocal(mon));
      lines.push('DTEND;TZID=Asia/Seoul:' + icsLocal(monEnd));
      lines.push('SUMMARY:' + icsEsc('반씩 살기 — 청소 당번: ' + cleaner));
      lines.push('DESCRIPTION:' + icsEsc('방 규칙 합의서에 정한 주간 청소 당번이에요. ' + cleaner + ' 담당으로 15분 함께 치워요.'));
      lines.push('END:VEVENT');
      lines.push('BEGIN:VEVENT');
      lines.push('UID:banssik-v16-duty-w' + w + '-trash@ban-ssik');
      lines.push('DTSTAMP:' + icsStamp(now));
      lines.push('DTSTART;TZID=Asia/Seoul:' + icsLocal(thu));
      lines.push('DTEND;TZID=Asia/Seoul:' + icsLocal(thuEnd));
      lines.push('SUMMARY:' + icsEsc('반씩 살기 — 쓰레기 당번: ' + trash));
      lines.push('DESCRIPTION:' + icsEsc('방 규칙 합의서에 정한 쓰레기 당번이에요. ' + trash + ' 담당으로 분리수거까지 처리해요.'));
      lines.push('END:VEVENT');
    }
    lines.push('END:VCALENDAR');
    return icsLines(lines);
  }

  function buildReviewIcs(names, meArr, youArr) {
    var now = new Date();
    var d = new Date(now.getFullYear(), now.getMonth() + 1, now.getDate(), 20, 0, 0);
    var end = new Date(d.getTime() + 30 * 60000);
    var n1 = names.a || '룸메', n2 = names.b || '나';
    var link = location.origin + location.pathname + '#me=' + encToken(meArr) + '&b=' + encToken(youArr);
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//BanSsik//RoomAgreement//KO',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'X-WR-CALNAME:반씩 살기 — 1개월 뒤 재점검',
      'X-WR-TIMEZONE:Asia/Seoul',
      'BEGIN:VTIMEZONE',
      'TZID:Asia/Seoul',
      'BEGIN:STANDARD',
      'DTSTART:19700101T000000',
      'TZOFFSETFROM:+0900',
      'TZOFFSETTO:+0900',
      'TZNAME:KST',
      'END:STANDARD',
      'END:VTIMEZONE',
      'BEGIN:VEVENT',
      'UID:banssik-v16-review@ban-ssik',
      'DTSTAMP:' + icsStamp(now),
      'DTSTART;TZID=Asia/Seoul:' + icsLocal(d),
      'DTEND;TZID=Asia/Seoul:' + icsLocal(end),
      'SUMMARY:' + icsEsc('반씩 살기 — 1개월 뒤 방 규칙 재점검'),
      'DESCRIPTION:' + icsEsc('첫 합의서(' + n1 + ' · ' + n2 + ')를 쓴 지 한 달이 지났어요. 지금 규칙이 잘 지켜지는지 둘이 3분 동안 다시 점검해 보세요. ' + link),
      'END:VEVENT',
      'END:VCALENDAR'
    ];
    return icsLines(lines);
  }

  function saveDutyIcs(names, meArr, youArr) {
    var text = buildDutyIcs(names, meArr, youArr);
    downloadBlob(new Blob([text], { type: 'text/calendar;charset=utf-8' }), '반씩살기-청소-쓰레기-당번.ics');
    setSaveMsg('청소·쓰레기 당번 캘린더 파일(.ics)을 저장했어요. 휴대폰 캘린더에서 열면 8주 일정이 들어가요.', false);
  }
  function saveReviewIcs(names, meArr, youArr) {
    var text = buildReviewIcs(names, meArr, youArr);
    downloadBlob(new Blob([text], { type: 'text/calendar;charset=utf-8' }), '반씩살기-1개월-재점검.ics');
    setSaveMsg('1개월 뒤 재점검 알림(.ics)을 저장했어요. 달력에 추가하면 그날 다시 점검하자고 알려 줘요.', false);
  }

  /* v16.4 — 밤 10시 55분 소등 전 체크: 14일 저녁 22:55 알림 (.ics) */
  function buildLightsIcs(names) {
    var now = new Date();
    var d = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 22, 55, 0);
    if (d.getTime() <= now.getTime()) d = addDays(d, 1);
    var n1 = (names && names.a) || '룸메', n2 = (names && names.b) || '나';
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//BanSsik//RoomAgreement//KO',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'X-WR-CALNAME:반씩 살기 — 밤 10시 55분 소등 전 체크',
      'X-WR-TIMEZONE:Asia/Seoul',
      'BEGIN:VTIMEZONE',
      'TZID:Asia/Seoul',
      'BEGIN:STANDARD',
      'DTSTART:19700101T000000',
      'TZOFFSETFROM:+0900',
      'TZOFFSETTO:+0900',
      'TZNAME:KST',
      'END:STANDARD',
      'END:VTIMEZONE'
    ];
    for (var i = 0; i < 14; i++) {
      var day = addDays(d, i);
      var end = new Date(day.getTime() + 5 * 60000);
      lines.push('BEGIN:VEVENT');
      lines.push('UID:banssik-v16-lights-' + icsLocal(day).slice(0, 8) + '@ban-ssik');
      lines.push('DTSTAMP:' + icsStamp(now));
      lines.push('DTSTART;TZID=Asia/Seoul:' + icsLocal(day));
      lines.push('DTEND;TZID=Asia/Seoul:' + icsLocal(end));
      lines.push('SUMMARY:' + icsEsc('반씩 살기 — 밤 10시 55분 소등 전 체크'));
      lines.push('DESCRIPTION:' + icsEsc('소등 전 5분 체크(' + n1 + ' · ' + n2 + '): 스탠드·충전기 불빛 끄기, 이어폰 끼고 영상·게임 소리 줄이기, 알람은 진동으로. GenRank.com ' + currentWeek() + ' 측정 주 수면 용품 실측 위험 r 23.9(6개 카테고리 중 1위) 기준.'));
      lines.push('END:VEVENT');
    }
    lines.push('END:VCALENDAR');
    return icsLines(lines);
  }

  function saveLightsIcs(names) {
    var text = buildLightsIcs(names);
    downloadBlob(new Blob([text], { type: 'text/calendar;charset=utf-8' }), '반씩살기-밤-10시55분-소등-전-체크.ics');
    setSaveMsg('밤 10시 55분 소등 전 체크 캘린더 파일(.ics)을 저장했어요. 내일부터 14일 동안 밤 10시 55분에 알려 줘요.', false);
  }

  /* v16.7 — 매주 월요일 아침 반복되는 주간 재점검 리마인더 (.ics · RRULE:FREQ=WEEKLY;BYDAY=MO) */
  function nextMondayAt(h, m) {
    var now = new Date();
    var d = new Date(now.getFullYear(), now.getMonth(), now.getDate(), h, m, 0);
    var dow = (d.getDay() + 6) % 7; // Mon=0
    var add = (7 - dow) % 7;
    if (add === 0 && d.getTime() <= now.getTime()) add = 7;
    return addDays(d, add);
  }

  function buildWeeklyIcs(names, meArr, youArr) {
    var now = new Date();
    var start = nextMondayAt(8, 0);
    var end = new Date(start.getTime() + 10 * 60000);
    var n1 = (names && names.a) || '룸메', n2 = (names && names.b) || '나';
    var link = location.origin + location.pathname + '#me=' + encToken(meArr) + '&b=' + encToken(youArr);
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//BanSsik//RoomAgreement//KO',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'X-WR-CALNAME:반씩 살기 — 주간 재점검 리마인더',
      'X-WR-TIMEZONE:Asia/Seoul',
      'BEGIN:VTIMEZONE',
      'TZID:Asia/Seoul',
      'BEGIN:STANDARD',
      'DTSTART:19700101T000000',
      'TZOFFSETFROM:+0900',
      'TZOFFSETTO:+0900',
      'TZNAME:KST',
      'END:STANDARD',
      'END:VTIMEZONE',
      'BEGIN:VEVENT',
      'UID:banssik-v16-weekly@ban-ssik',
      'DTSTAMP:' + icsStamp(now),
      'DTSTART;TZID=Asia/Seoul:' + icsLocal(start),
      'DTEND;TZID=Asia/Seoul:' + icsLocal(end),
      'RRULE:FREQ=WEEKLY;BYDAY=MO',
      'SUMMARY:' + icsEsc('반씩 살기 — 주간 방 규칙 재점검 (' + n1 + ' · ' + n2 + ')'),
      'DESCRIPTION:' + icsEsc('매주 월요일 아침, 지난주 방 규칙을 10초만 다시 점검해요. GenRank.com 새 측정 주는 월요일 새벽에 완성되고, 이 사이트의 위험 가중치 r·w와 합의 1순위는 매주 월요일 03:00 KST 자동 갱신으로 다시 계산되도록 구성해 두었어요(GitHub Actions 시크릿 등록 후 자동 실행). 지난번 점수와 비교해 바뀐 점을 확인하세요. ' + link),
      'END:VEVENT',
      'END:VCALENDAR'
    ];
    return icsLines(lines);
  }

  function saveWeeklyIcs(names, meArr, youArr) {
    var text = buildWeeklyIcs(names, meArr, youArr);
    downloadBlob(new Blob([text], { type: 'text/calendar;charset=utf-8' }), '반씩살기-주간-재점검-리마인더.ics');
    setSaveMsg('매주 월요일 아침 주간 재점검 리마인더(.ics)를 저장했어요. 캘린더에 넣으면 매주 월요일 08:00에 반복돼요.', false);
  }

  /* ------------------------------------------------------------ board save */
  function saveBoard() {
    if (!app.me || !app.you) return;
    var now = new Date();
    var month = now.getFullYear() + '-' + pad2(now.getMonth() + 1);
    var curPair = currentPair();
    var board = {
      v: 1, month: month, savedAt: now.toISOString(),
      week: currentWeek(), score: curPair ? curPair.score : null,
      names: { a: app.names.a, b: app.names.b },
      rules: JSON.parse(JSON.stringify(app.rules)),
      me: app.me.slice(), you: app.you.slice(),
      checks: {}, ruleChecks: {}
    };
    var prev = readBoard();
    if (prev && prev.month === month && prev.me && prev.you && prev.me.join() === app.me.join() && prev.you.join() === app.you.join()) {
      board.checks = prev.checks || {}; board.ruleChecks = prev.ruleChecks || {};
    }
    try {
      localStorage.setItem(LS_BOARD, JSON.stringify(board));
      app.board = board;
      if (curPair) writeLast('result', curPair.score, curPair.top.map(function (t) { return t.area.nav; }));
      setSaveMsg('이번 달 체크판에 저장했어요. <a href="#board" id="open-board-link">이번 달 체크판 열기</a>', false);
    } catch (e) {
      setSaveMsg('이 브라우저에서는 기기 저장소를 쓸 수 없어 체크판을 저장하지 못했어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요.', true);
    }
  }

  /* ------------------------------------------------------------ v16.3 10초 갈등 판결소 + 판결 영수증 */
  function monthKey() { var d = new Date(); return d.getFullYear() + '-' + pad2(d.getMonth() + 1); }
  function todayStamp() { var d = new Date(); return String(d.getFullYear()) + pad2(d.getMonth() + 1) + pad2(d.getDate()); }

  function courtCase(id) { return COURT_CASE[id] || COURT.cases[0] || null; }

  function situationLabel(id) {
    for (var i = 0; i < COURT.situations.length; i++) if (COURT.situations[i].id === id) return COURT.situations[i].label;
    return id;
  }

  function courtVerdict(c, side, situation) {
    var claimant = side === 'A' ? '나(A)' : '룸메(B)';
    var other = side === 'A' ? '룸메(B)' : '나(A)';
    var r = c.r, w = c.w;
    var band = r >= 15 ? '높음' : (r >= 5 ? '중간' : '낮음');
    var yielder, wins, headline, note, key;
    if (situation === 'violated') {
      yielder = other; wins = true;
      headline = claimant + ' 손을 들어요 — 이미 합의를 어긴 쪽(' + other + ')이 오늘 양보해요.';
      note = '위반 1회를 장부에 남기고, 실측 r ' + r.toFixed(1) + '·w ' + w.toFixed(3) + ' 영역의 규칙 문장을 다시 적어요.';
      key = 'win';
    } else if (situation === 'second') {
      yielder = other; wins = true;
      headline = '이번 주 두 번째 반복 — ' + other + '가 오늘 양보하고 규칙을 숫자로 다시 못 박아요.';
      note = '실측 r ' + r.toFixed(1) + '·w ' + w.toFixed(3) + ' 기준으로 다음 행동을 고정해요.';
      key = 'win';
    } else if (band === '높음') {
      yielder = other; wins = true;
      headline = claimant + ' 손을 들어요 — 실측 위험 높음(r ' + r.toFixed(1) + ')이라 오늘 양보는 ' + other + ' 몫이에요.';
      note = '높은 실측 위험(r ' + r.toFixed(1) + ' · w ' + w.toFixed(3) + ')은 한 번 양보로 끝내지 말고 다음 회차는 반대로 못 박아요.';
      key = 'win';
    } else if (band === '중간') {
      yielder = claimant; wins = false;
      headline = '반씩 — 오늘은 ' + claimant + '가 먼저 접고, 다음 회차에 ' + other + '가 같은 만큼 양보해요.';
      note = '실측 위험 중간(r ' + r.toFixed(1) + ' · w ' + w.toFixed(3) + ') — 한쪽만 참지 않게 회차를 나눠요.';
      key = 'lose';
    } else {
      yielder = claimant; wins = false;
      headline = '실측 위험이 낮은 영역(r ' + r.toFixed(1) + ') — 싸움으로 키우지 말고 오늘은 ' + claimant + '가 한 번 접어요.';
      note = '낮은 실측 위험(w ' + w.toFixed(3) + ') — 새 규칙을 만들기보다 말 한 번으로 정리해요.';
      key = 'lose';
    }
    var action = c.actions[key].replace('{c}', claimant).replace('{o}', other);
    var nextPerson = wins ? claimant : other;
    return { caseId: c.id, side: side, situation: situation, claimant: claimant, other: other,
             yielder: yielder, nextPerson: nextPerson, wins: wins, band: band, r: r, w: w,
             headline: headline, note: note, action: action, nextKey: key,
             decision: '오늘 양보 · ' + yielder + ' / 다음 회차 · ' + nextPerson };
  }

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

  function loadCourtLedger() {
    var l = readCourtLedger();
    if (l && l.__unavailable) { app.court.ledger = null; app.court.ledgerState = 'unavailable'; return; }
    if (l === undefined) {
      try { localStorage.removeItem(LS_COURT); } catch (e) { /* ignore */ }
      app.court.ledger = null; app.court.ledgerState = 'corrupt'; return;
    }
    if (!l) { app.court.ledger = null; app.court.ledgerState = 'empty'; return; }
    if (l.month !== monthKey()) {
      app.court.ledger = { v: 1, month: monthKey(), total: 0, seq: 0, side: { A: 0, B: 0 } };
      app.court.ledgerState = 'ok'; return;
    }
    app.court.ledger = l; app.court.ledgerState = 'ok';
  }

  function ledgerCounts() {
    var l = app.court.ledger;
    if (l && l.month === monthKey()) return l;
    return { total: 0, seq: 0, side: { A: 0, B: 0 } };
  }

  function ledgerHtml() {
    var st = app.court.ledgerState;
    if (st === 'unavailable') {
      return '<p class="court-ledger-line"><strong>이번 달 판결 장부</strong></p>' +
        '<p class="small">이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요.</p>';
    }
    if (st === 'corrupt') {
      return '<p class="court-ledger-line"><strong>이번 달 판결 장부</strong></p>' +
        '<p class="small">저장된 판결 장부를 읽을 수 없어 새로 시작할게요. 판결을 내리면 여기에 이번 달 횟수가 쌓여요.</p>';
    }
    var l = ledgerCounts();
    var a = l.side.A || 0, b = l.side.B || 0;
    var bal;
    if (!l.total) bal = '아직 판결이 없어요. 사건을 고르고 [판결 확정 · 영수증 PNG 저장]을 누르면 이번 달 장부가 쌓여요.';
    else if (a === b) bal = '양보 균형: 반반 (' + a + ' : ' + b + ')';
    else if (a > b) bal = '양보 균형: 나(A)가 ' + (a - b) + '건 더 양보했어요 (' + a + ' : ' + b + ')';
    else bal = '양보 균형: 룸메(B)가 ' + (b - a) + '건 더 양보했어요 (' + a + ' : ' + b + ')';
    return '<p class="court-ledger-line"><strong>이번 달 판결 장부</strong> · ' + esc(l.month || monthKey()) + ' · 판결 ' + l.total + '건</p>' +
      '<p class="small">' + esc(bal) + '</p>';
  }

  function setCourtMsg(text, warn) {
    var el = document.getElementById('court-msg');
    if (!el) return;
    el.className = 'save-msg ' + (warn ? 'warn' : 'ok');
    el.textContent = text;
  }

  function renderCourt() {
    if (!COURT.cases.length) return;
    var c = courtCase(app.court.caseId);
    if (!c) return;
    app.court.caseId = c.id;
    var v = courtVerdict(c, app.court.side, app.court.situation);
    app.court.lastVerdict = v;
    loadCourtLedger();
    var lc = ledgerCounts();
    var selKey = c.id + '|' + app.court.side + '|' + app.court.situation;
    var saved = app.court.showSaved && app.court.showSaved.key === selKey ? app.court.showSaved : null;
    var seq = saved ? saved.seq : lc.total + 1;
    var monthTotal = saved ? saved.total : lc.total + 1;
    var docNo = todayStamp() + '-' + seq;
    var verdictEl = document.getElementById('court-verdict');
    if (verdictEl) {
      var facts = c.facts.map(function (f, i) {
        return '<li><span class="ev-tag">실측 ' + (i + 1) + '</span> ' + esc(f) + '</li>';
      }).join('');
      verdictEl.innerHTML =
        '<p class="court-docno" id="court-docno">문서 번호 · 제 ' + esc(docNo) + '호 ' +
        (saved ? '(이번 달 ' + saved.total + '번째 판결로 장부에 저장됨)' : '(다음 판결)') + '</p>' +
        '<p class="court-kicker">사건 · ' + esc(c.label) + ' · 주장 · ' + esc(v.claimant) + '가 더 양보하기 억울 · 상황 · ' + esc(situationLabel(app.court.situation)) + '</p>' +
        '<h3 class="court-headline" id="court-headline">' + esc(v.headline) + '</h3>' +
        '<p class="court-decision" id="court-decision"><span class="tag tag-teal">판결</span> ' + esc(v.decision) + '</p>' +
        '<p class="court-note" id="court-note">' + esc(v.note) + '</p>' +
        '<p class="court-step">GenRank 실측 근거 · 측정 주 ' + esc(c.week) + '</p>' +
        '<ul class="court-evidence" id="court-evidence">' + facts + '</ul>' +
        '<div class="court-next"><p class="court-step">다음 행동</p>' +
        '<p class="court-action" id="court-action">' + esc(v.action) + '</p>' +
        '<p class="court-clause" id="court-clause"><strong>추천 합의 조항</strong> ' + esc(c.rule) + '</p>' +
        '<p class="small court-source">출처: <a href="' + esc(c.catUrl) + '" target="_blank" rel="noopener">' + esc(c.catName) + ' · GenRank.com 원본 ↗</a></p></div>';
    }
    var ledEl = document.getElementById('court-ledger');
    if (ledEl) {
      ledEl.className = 'court-ledger' + (app.court.ledgerState === 'unavailable' || app.court.ledgerState === 'corrupt' ? ' is-warn' : '');
      ledEl.innerHTML = ledgerHtml();
    }
    var resetBtn = document.getElementById('court-ledger-reset');
    if (resetBtn) resetBtn.textContent = app.court.ledgerResetArmed ? '한 번 더 누르면 지워요' : '판결 장부 비우기';
    var btns = document.querySelectorAll('[data-court-case]');
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute('data-court-case') === c.id;
      btns[i].classList.toggle('is-active', on);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    btns = document.querySelectorAll('[data-court-side]');
    for (var j = 0; j < btns.length; j++) {
      var on2 = btns[j].getAttribute('data-court-side') === app.court.side;
      btns[j].classList.toggle('is-active', on2);
      btns[j].setAttribute('aria-pressed', on2 ? 'true' : 'false');
    }
    btns = document.querySelectorAll('[data-court-situation]');
    for (var k = 0; k < btns.length; k++) {
      var on3 = btns[k].getAttribute('data-court-situation') === app.court.situation;
      btns[k].classList.toggle('is-active', on3);
      btns[k].setAttribute('aria-pressed', on3 ? 'true' : 'false');
    }
    drawReceipt(c, v, docNo, monthTotal);
  }

  function receiptModes() {
    return [
      { y0: 272, fact: '25px ' + FONT_SANS, factLH: 37, factGap: 10, head: '800 37px ' + FONT_SERIF, headLH: 48,
        note: '24px ' + FONT_SANS, noteLH: 34, act: '800 28px ' + FONT_SANS, actLH: 40,
        clause: '24px ' + FONT_SANS, clauseLH: 34, decH: 42 },
      { y0: 262, fact: '23px ' + FONT_SANS, factLH: 33, factGap: 7, head: '800 34px ' + FONT_SERIF, headLH: 43,
        note: '22px ' + FONT_SANS, noteLH: 31, act: '800 26px ' + FONT_SANS, actLH: 37,
        clause: '22px ' + FONT_SANS, clauseLH: 31, decH: 39 },
      { y0: 254, fact: '21px ' + FONT_SANS, factLH: 30, factGap: 5, head: '800 31px ' + FONT_SERIF, headLH: 39,
        note: '21px ' + FONT_SANS, noteLH: 29, act: '800 24px ' + FONT_SANS, actLH: 34,
        clause: '21px ' + FONT_SANS, clauseLH: 29, decH: 36 }
    ];
  }

  function receiptMetrics(ctx, c, v, m) {
    var W = 1080, pad = 76;
    var fl = [];
    for (var i = 0; i < c.facts.length; i++) {
      ctx.font = m.fact;
      fl.push(wrapCanvas(ctx, (i + 1) + '. ' + c.facts[i], W - pad * 2 - 8));
    }
    ctx.font = m.head; var hl = wrapCanvas(ctx, v.headline, W - pad * 2 - 196);
    ctx.font = m.note; var nl = wrapCanvas(ctx, v.note, W - pad * 2 - 196);
    ctx.font = m.act; var act = wrapCanvas(ctx, v.action, W - pad * 2 - 56);
    ctx.font = m.clause; var cl = wrapCanvas(ctx, '추천 합의 조항 · ' + c.rule, W - pad * 2 - 56);
    var y = m.y0 + 48 + 44 + 50 + 44 + 40;
    var factsH = 0;
    for (var f = 0; f < fl.length; f++) factsH += fl[f].length * m.factLH + m.factGap;
    y += factsH + 14 + 52 + 52;
    y += hl.length * m.headLH + 10 + m.decH + nl.length * m.noteLH + 20;
    var boxH = 28 + 28 + 14 + act.length * m.actLH + 10 + cl.length * m.clauseLH + 14;
    return { fl: fl, hl: hl, nl: nl, act: act, cl: cl, boxH: boxH, bottom: y + boxH };
  }

  function paintReceipt(ctx, c, v, docNo, monthTotal) {
    var W = 1080, H = 1350, pad = 76;
    var modes = receiptModes();
    var m = modes[0], met = receiptMetrics(ctx, c, v, m);
    for (var mi = 1; mi < modes.length; mi++) {
      if (met.bottom <= H - 88) break;
      m = modes[mi]; met = receiptMetrics(ctx, c, v, m);
    }
    ctx.save();
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = PAPER; ctx.fillRect(0, 0, W, H);
    // torn top & bottom edges (transparent notches)
    ctx.save();
    ctx.globalCompositeOperation = 'destination-out';
    var notch = 36, depth = 11;
    for (var nx = -notch; nx < W + notch; nx += notch) {
      ctx.beginPath(); ctx.moveTo(nx, 0); ctx.lineTo(nx + notch / 2, depth); ctx.lineTo(nx + notch, 0); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(nx, H); ctx.lineTo(nx + notch / 2, H - depth); ctx.lineTo(nx + notch, H); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
    // faint ledger lines
    ctx.strokeStyle = '#EFECE5'; ctx.lineWidth = 1;
    for (var ly = 150; ly < H - 70; ly += 34) {
      ctx.beginPath(); ctx.moveTo(pad, ly); ctx.lineTo(W - pad, ly); ctx.stroke();
    }
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    // perforation line (절취선)
    ctx.strokeStyle = MUTED; ctx.lineWidth = 2; ctx.setLineDash([10, 8]);
    ctx.beginPath(); ctx.moveTo(pad, 98); ctx.lineTo(W - pad, 98); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = MUTED; ctx.font = '700 22px ' + FONT_SANS;
    ctx.fillText('반씩 살기 · 10초 갈등 판결소', pad, 62);
    ctx.textAlign = 'right';
    ctx.fillText('절취선', W - pad, 62);
    ctx.textAlign = 'left';
    // header
    ctx.fillStyle = INK; ctx.font = '900 62px ' + FONT_SERIF;
    ctx.fillText('방 규칙 판결 영수증', pad, 188);
    ctx.fillStyle = MUTED; ctx.font = '700 23px ' + FONT_SANS;
    ctx.textAlign = 'right';
    ctx.fillText('문서 번호 제 ' + docNo + '호', W - pad, 148);
    ctx.fillText(dateKo(new Date()) + ' · 이번 달 ' + monthTotal + '번째 판결', W - pad, 184);
    ctx.textAlign = 'left';
    ctx.strokeStyle = INK; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(pad, 212); ctx.lineTo(W - pad, 212); ctx.stroke();
    var y = m.y0;
    // 사건
    ctx.fillStyle = MUTED; ctx.font = '700 22px ' + FONT_SANS; ctx.fillText('사건', pad, y);
    y += 48;
    ctx.fillStyle = INK; ctx.font = '800 40px ' + FONT_SERIF;
    ctx.fillText(c.label + ' · ' + c.areaTitle, pad, y);
    y += 44;
    ctx.fillStyle = INK; ctx.font = '26px ' + FONT_SANS;
    ctx.fillText('주장 · ' + v.claimant + '가 더 양보하기 억울 · 상황 · ' + situationLabel(v.situation), pad, y);
    y += 50;
    ctx.strokeStyle = HAIR; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
    y += 44;
    // 실측 근거
    ctx.fillStyle = STAMP; ctx.font = '700 22px ' + FONT_SANS;
    ctx.fillText('GenRank 실측 근거 · 측정 주 ' + c.week, pad, y);
    y += 40;
    ctx.fillStyle = INK; ctx.font = m.fact;
    for (var i = 0; i < met.fl.length; i++) {
      for (var k = 0; k < met.fl[i].length; k++) { ctx.fillText(met.fl[i][k], pad, y); y += m.factLH; }
      y += m.factGap;
    }
    y += 14;
    ctx.strokeStyle = HAIR; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(pad, y); ctx.lineTo(W - pad, y); ctx.stroke();
    y += 52;
    // 판결
    ctx.fillStyle = MUTED; ctx.font = '700 22px ' + FONT_SANS; ctx.fillText('판결', pad, y);
    y += 52;
    var stampX = W - pad - 84, stampY = y + 30;
    ctx.fillStyle = INK; ctx.font = m.head;
    for (var h = 0; h < met.hl.length; h++) { ctx.fillText(met.hl[h], pad, y); y += m.headLH; }
    y += 10;
    ctx.fillStyle = INK; ctx.font = '800 29px ' + FONT_SANS;
    ctx.fillText(v.decision, pad, y);
    y += m.decH;
    ctx.fillStyle = MUTED; ctx.font = m.note;
    for (var n = 0; n < met.nl.length; n++) { ctx.fillText(met.nl[n], pad, y); y += m.noteLH; }
    // red circular stamp 「판결 확정」
    ctx.save();
    ctx.translate(stampX, stampY);
    ctx.rotate(-0.16);
    ctx.strokeStyle = STAMP; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(0, 0, 80, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(0, 0, 68, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = STAMP; ctx.font = '900 35px ' + FONT_SERIF; ctx.textAlign = 'center';
    ctx.fillText('판결 확정', 0, 13);
    ctx.restore();
    ctx.textAlign = 'left';
    y += 20;
    // 다음 행동 box
    var boxX = pad, boxW = W - pad * 2, boxPad = 28;
    var boxH = met.boxH;
    ctx.strokeStyle = INK; ctx.lineWidth = 3;
    ctx.strokeRect(boxX, y, boxW, boxH);
    var ty = y + boxPad + 22;
    ctx.fillStyle = STAMP; ctx.font = '700 22px ' + FONT_SANS; ctx.fillText('다음 행동', boxX + boxPad, ty);
    ty += 40;
    ctx.fillStyle = INK; ctx.font = m.act;
    for (var a2 = 0; a2 < met.act.length; a2++) { ctx.fillText(met.act[a2], boxX + boxPad, ty); ty += m.actLH; }
    ty += 10;
    ctx.fillStyle = MUTED; ctx.font = m.clause;
    for (var c2 = 0; c2 < met.cl.length; c2++) { ctx.fillText(met.cl[c2], boxX + boxPad, ty); ty += m.clauseLH; }
    y += boxH;
    // footer
    ctx.fillStyle = MUTED; ctx.font = '22px ' + FONT_SANS;
    ctx.fillText('출처: GenRank.com · 측정 주 ' + c.week + ' · 반씩 살기 갈등 판결소 #court', pad, H - 52);
    ctx.restore();
  }

  function drawReceipt(c, v, docNo, monthTotal) {
    var cv = document.getElementById('receipt-canvas');
    if (!cv) return null;
    var ctx = cv.getContext('2d');
    if (!ctx) return null;
    cv.width = 1080; cv.height = 1350;
    paintReceipt(ctx, c, v, docNo, monthTotal);
    return cv;
  }

  function saveCourtVerdict() {
    var c = courtCase(app.court.caseId);
    if (!c) return;
    var v = courtVerdict(c, app.court.side, app.court.situation);
    loadCourtLedger();
    var st = app.court.ledgerState;
    var l = (st === 'ok' && app.court.ledger) ? app.court.ledger : { v: 1, month: monthKey(), total: 0, seq: 0, side: { A: 0, B: 0 } };
    l.total += 1;
    l.seq = l.total;
    if (v.yielder === '나(A)') l.side.A += 1; else l.side.B += 1;
    l.savedAt = new Date().toISOString();
    var stored = true;
    try { localStorage.setItem(LS_COURT, JSON.stringify(l)); } catch (e) { stored = false; }
    if (stored) { app.court.ledger = l; app.court.ledgerState = 'ok'; }
    else { app.court.ledger = null; app.court.ledgerState = 'unavailable'; }
    var docNo = todayStamp() + '-' + l.seq;
    app.court.showSaved = { key: c.id + '|' + app.court.side + '|' + app.court.situation, seq: l.seq, total: l.total, docNo: docNo };
    app.court.lastVerdict = v;
    var cv = drawReceipt(c, v, docNo, l.total);
    var name = '방규칙-판결-영수증.png';
    if (!cv) {
      setCourtMsg('판결 영수증 미리보기를 만들지 못했어요. 페이지를 새로고침한 뒤 다시 시도해 주세요.', true);
      return;
    }
    var done = function (ok) {
      if (ok && stored) setCourtMsg('판결 영수증 PNG를 저장했어요. 이번 달 ' + l.total + '번째 판결로 장부에 남겼어요.', false);
      else if (ok && !stored) setCourtMsg('판결 영수증 PNG를 저장했어요. 이 브라우저에서는 판결 장부를 저장할 수 없어요.', true);
      else setCourtMsg('이 브라우저에서는 PNG 저장이 막혀 있어요. 영수증 미리보기를 길게 눌러 저장해 주세요.', true);
    };
    if (cv.toBlob) {
      cv.toBlob(function (blob) {
        if (!blob) { downloadReceiptDataUrl(cv, name, done); return; }
        downloadBlob(blob, name);
        done(true);
      }, 'image/png');
    } else {
      downloadReceiptDataUrl(cv, name, done);
    }
    renderCourt();
  }

  function downloadReceiptDataUrl(cv, name, done) {
    try {
      var a = document.createElement('a');
      a.href = cv.toDataURL('image/png');
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
      done(true);
    } catch (e) { done(false); }
  }

  function courtLedgerReset() {
    if (!app.court.ledgerResetArmed) {
      app.court.ledgerResetArmed = true;
      renderCourt();
      return;
    }
    app.court.ledgerResetArmed = false;
    try { localStorage.removeItem(LS_COURT); } catch (e) { /* ignore */ }
    app.court.ledger = null;
    app.court.ledgerState = 'empty';
    app.court.showSaved = null;
    renderCourt();
    setCourtMsg('판결 장부를 지웠어요.', false);
  }

  function initCourt() {
    if (!document.getElementById('court')) return;
    renderCourt();
  }

  /* ------------------------------------------------------------ events */
  function onClick(e) {
    var st = e.target.closest ? e.target.closest('[data-slide-to], [data-car-dot]') : null;
    if (st) {
      var sIdx = st.getAttribute('data-slide-to');
      if (sIdx == null) sIdx = st.getAttribute('data-car-dot');
      carGo(parseInt(sIdx, 10) || 0);
      return;
    }
    var t = e.target.closest ? e.target.closest('[data-action]') : null;
    if (!t) return;
    var act = t.getAttribute('data-action');
    if (act === 'pick') { choose(parseInt(t.getAttribute('data-idx'), 10)); return; }
    if (act === 'quiz-next') { quizNext(); return; }
    if (act === 'quiz-back') { if (app.step > 0) { app.step -= 1; render(); } return; }
    if (act === 'start-b') { startQuiz('B', app.quizContext || 'shared'); return; }
    if (act === 'same-device') { startQuiz('B', 'same-device'); return; }
    if (act === 'copy-link') { copyShareLink(); return; }
    if (act === 'copy-chat') { copyChatText('result'); return; }
    if (act === 'share-chat') { shareChatText('result'); return; }
    if (act === 'copy-court') { copyChatText('court'); return; }
    if (act === 'share-court') { shareChatText('court'); return; }
    if (act === 'retry-data') { loadSnapshot(); return; }
    if (act === 'save-png') { saveContractPng(); return; }
    if (act === 'save-ics-duty') { saveDutyIcs(app.names, app.me, app.you); return; }
    if (act === 'save-ics-review') { saveReviewIcs(app.names, app.me, app.you); return; }
    if (act === 'save-ics-lights') { saveLightsIcs(app.names); return; }
    if (act === 'save-ics-weekly') { saveWeeklyIcs(app.names, app.me, app.you); return; }
    if (act === 'save-board') { saveBoard(); return; }
    if (act === 'board-ics-duty') { if (app.board) saveDutyIcs(app.board.names, app.board.me, app.board.you); return; }
    if (act === 'board-ics-review') { if (app.board) saveReviewIcs(app.board.names, app.board.me, app.board.you); return; }
    if (act === 'board-ics-lights') { if (app.board) saveLightsIcs(app.board.names); return; }
    if (act === 'board-ics-weekly') { if (app.board) saveWeeklyIcs(app.board.names, app.board.me, app.board.you); return; }
    if (act === 'board-reset') {
      if (!app.resetArmed) { app.resetArmed = true; render(); return; }
      app.resetArmed = false;
      try { localStorage.removeItem(LS_BOARD); } catch (err) { /* ignore */ }
      app.board = null; app.boardEmpty = 'empty';
      render();
      setSaveMsg('체크판을 지웠어요.', false);
      return;
    }
  }

  function onChange(e) {
    var el = e.target;
    if (!el) return;
    if (el.name && el.name.indexOf('rule-') === 0 && el.type === 'radio') {
      var areaId = el.getAttribute('data-rule-area');
      app.rules[areaId] = parseInt(el.value, 10) || 0;
      drawContract();
      return;
    }
    if (el.getAttribute && el.getAttribute('data-board-rule')) {
      if (!app.board) return;
      var id = el.getAttribute('data-board-rule');
      app.board.ruleChecks = app.board.ruleChecks || {};
      app.board.ruleChecks[id] = el.checked;
      var li = el.closest ? el.closest('.board-rule') : null;
      if (li) li.classList.toggle('is-done', el.checked);
      saveBoardToStorage(true);
      return;
    }
    if (el.getAttribute && el.getAttribute('data-board-check')) {
      if (!app.board) return;
      var key = el.getAttribute('data-board-check');
      app.board.checks = app.board.checks || {};
      app.board.checks[key] = el.checked;
      var cell = el.closest ? el.closest('.task') : null;
      if (cell) cell.classList.toggle('is-done', el.checked);
      saveBoardToStorage(true);
      return;
    }
  }

  function onInput(e) {
    var el = e.target;
    if (!el) return;
    if (el.getAttribute && el.getAttribute('data-name')) {
      var which = el.getAttribute('data-name');
      app.names[which] = el.value;
      drawContract();
      return;
    }
    if (el.getAttribute && el.getAttribute('data-budget-area')) {
      var areaId = el.getAttribute('data-budget-area');
      var val = Number(el.value);
      var out = document.getElementById('budget-out-' + areaId);
      if (!isFinite(val) || val < 0 || el.value === '') {
        app.budgets[areaId] = 0;
        if (out) { out.textContent = '0원 이상 숫자를 넣어 주세요'; }
      } else {
        app.budgets[areaId] = val;
        if (out) out.textContent = '반반 나누면 각 ' + fmtWon(Math.round(val / 2));
      }
      return;
    }
  }

  function copyShareLink() {
    var link = shareLink();
    var msg = document.getElementById('copy-msg');
    var input = document.getElementById('share-link');
    function ok() { if (msg) { msg.className = 'msg ok'; msg.textContent = '복사했어요. 룸메에게 붙여넣어 보내세요.'; } }
    function fallback() {
      try {
        if (input) { input.focus(); input.select(); input.setSelectionRange(0, link.length); }
        var done = document.execCommand && document.execCommand('copy');
        if (done) { ok(); return; }
      } catch (e) { /* ignore */ }
      if (msg) { msg.className = 'msg warn'; msg.textContent = '자동 복사가 안 돼요. 위 주소를 길게 눌러 직접 복사해 주세요.'; }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(link).then(ok).catch(fallback);
    } else fallback();
  }

  /* ------------------------------------------------------------ v16.6 단톡방 문구 복사 · 공유 시트 */
  function recommendedBrandName(area) {
    if (!area || !area.category || !app.snapshot || !app.snapshot.categories) return '';
    var cat = categoryOf(area);
    var rk = catRisk(area.category);
    if (!cat || !rk || rk.recommend_rank == null) return '';
    for (var i = 0; i < cat.brands.length; i++) {
      if (cat.brands[i].rank === rk.recommend_rank) return cat.brands[i].name;
    }
    return '';
  }

  function resultChatText(pair) {
    var a = (app.names && app.names.a) || '룸메';
    var b = (app.names && app.names.b) || '나';
    var lines = [];
    lines.push('[반씩 살기 · 방 규칙 합의서]');
    lines.push('서명 1 ' + a + ' · 서명 2 ' + b);
    lines.push('싸움 위험 지수 ' + pair.score + ' / 100 · ' + pair.band);
    lines.push('부딪히는 3곳: ' + pair.top.map(function (it) { return it.area.nav; }).join(', '));
    var recs = [];
    for (var i = 0; i < pair.top.length; i++) {
      var rec = recommendedBrandName(pair.top[i].area);
      if (rec) recs.push(pair.top[i].area.nav + ' → ' + rec);
    }
    if (recs.length) lines.push('합의 1순위: ' + recs.join(' / '));
    lines.push('측정 주 ' + currentWeek() + ' · 출처: GenRank.com');
    if (location.hash && location.hash.indexOf('#') === 0 && location.hash.length > 1) {
      lines.push('합의서 보기: ' + location.origin + location.pathname + location.hash);
    }
    lines.push('합의서 PNG와 .ics를 같이 확인해 줘.');
    return lines.join('\n');
  }

  function courtChatText() {
    var c = courtCase(app.court.caseId);
    if (!c) return '';
    var v = courtVerdict(c, app.court.side, app.court.situation);
    var lines = [];
    lines.push('[반씩 살기 · 10초 갈등 판결소]');
    lines.push('사건: ' + c.label + ' · 주장: ' + v.claimant + '가 더 양보하기 억울 · 상황: ' + situationLabel(app.court.situation));
    lines.push('판결: ' + v.headline);
    lines.push('양보: ' + v.decision);
    lines.push('다음 행동: ' + v.action);
    lines.push('추천 합의 조항: ' + c.rule);
    if (c.facts && c.facts.length) lines.push('근거: ' + c.facts[0]);
    lines.push('출처: GenRank.com · 측정 주 ' + (c.week || currentWeek()));
    return lines.join('\n');
  }

  function setCopyMsg(elId, text, warn) {
    var el = document.getElementById(elId);
    if (!el) return;
    el.className = 'copy-msg ' + (warn ? 'warn' : 'ok');
    el.textContent = text;
  }

  function chatTextFor(kind) {
    if (kind === 'court') return courtChatText();
    var pair = currentPair();
    return pair ? resultChatText(pair) : '';
  }

  function copyChatText(kind) {
    var isCourt = kind === 'court';
    var text = chatTextFor(kind);
    if (!text) return;
    var msgId = isCourt ? 'court-copy-msg' : 'copy-chat-msg';
    var fbId = isCourt ? 'court-chat-fallback' : 'chat-fallback';
    var fb = document.getElementById(fbId);
    function ok() {
      var okText = isCourt
        ? '판결 요약을 복사했어요. 단톡방·스토리에 그대로 붙여넣으면 돼요. (' + text.length + '자)'
        : '단톡방 문구를 복사했어요. 카카오톡·문자에 그대로 붙여넣으면 돼요. (' + text.length + '자)';
      setCopyMsg(msgId, okText, false);
      if (fb) fb.hidden = true;
      syncShareButtons();
    }
    function fallback() {
      try {
        if (fb) { fb.value = text; fb.hidden = false; fb.focus(); fb.select(); try { fb.setSelectionRange(0, text.length); } catch (e0) { /* ignore */ } }
        var done = fb && document.execCommand && document.execCommand('copy');
        if (done) { ok(); return; }
      } catch (e) { /* ignore */ }
      setCopyMsg(msgId, '복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요.', true);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok).catch(fallback);
    } else fallback();
  }

  function shareChatText(kind) {
    if (typeof navigator.share !== 'function') return;
    var isCourt = kind === 'court';
    var text = chatTextFor(kind);
    if (!text) return;
    var msgId = isCourt ? 'court-copy-msg' : 'copy-chat-msg';
    try {
      var p = navigator.share({ title: '반씩 살기', text: text });
      if (p && p.then) {
        p.then(function () { setCopyMsg(msgId, '공유 시트로 보냈어요.', false); })
         .catch(function () { setCopyMsg(msgId, '공유 시트를 열지 못했어요. 문구 복사로 보내 주세요.', true); });
      }
    } catch (e) {
      setCopyMsg(msgId, '공유 시트를 열지 못했어요. 문구 복사로 보내 주세요.', true);
    }
  }

  function syncShareButtons() {
    var supported = typeof navigator.share === 'function';
    var btns = document.querySelectorAll('[data-share-when-supported]');
    for (var i = 0; i < btns.length; i++) btns[i].hidden = !supported;
  }

  /* ------------------------------------------------------------ boot */
  if (appEl) {
    appEl.addEventListener('click', onClick);
    appEl.addEventListener('change', onChange);
    appEl.addEventListener('input', onInput);
  }
  if (homeEl) homeEl.addEventListener('click', onHomeClick);
  window.addEventListener('hashchange', route);
  for (var fxi = 0; fxi < DEFAULT_FX.length; fxi++) app.fx[DEFAULT_FX[fxi]] = 1;
  app.last = readLast();
  var restoredSim = loadSim();
  if (restoredSim) {
    var rn = 0, rk;
    for (rk in restoredSim.fx) if (Object.prototype.hasOwnProperty.call(restoredSim.fx, rk)) rn++;
    for (rk in restoredSim.quick) if (Object.prototype.hasOwnProperty.call(restoredSim.quick, rk)) rn++;
    if (rn > 0) { app.fx = restoredSim.fx; app.quick = restoredSim.quick; app.simRestored = true; }
  }
  initQuickSwipe();
  syncShareButtons();
  route();
  applyHeroPreset(app.heroPreset);
  initCourt();
  renderRevisit();
  loadSnapshot();
})();
