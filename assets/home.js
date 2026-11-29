/* dudulabs home: live D-Day numbers, the widget try-it, and the Muscle Memory Today-tab demo. No libraries. */
(function () {
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var lang = function () { return document.documentElement.getAttribute('data-lang') || 'en'; };

  // ---------- dates: "12-25" = next occurrence, "2026-12-11" = fixed date
  function today() { var d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }
  function target(spec) {
    var t = today(), p = spec.split('-').map(Number);
    if (p.length === 3) return new Date(p[0], p[1] - 1, p[2]);
    var d = new Date(t.getFullYear(), p[0] - 1, p[1]);
    if (d < t) d = new Date(t.getFullYear() + 1, p[0] - 1, p[1]);
    return d;
  }
  function diff(d) { return Math.round((d - today()) / 864e5); }
  function dday(n) { return n > 0 ? 'D-' + n : n === 0 ? 'D-Day' : 'D+' + (-n); }
  function ymd(d) { return d.getFullYear() + '. ' + (d.getMonth() + 1) + '. ' + d.getDate() + '.'; }

  document.querySelectorAll('.js-dday').forEach(function (el) { el.textContent = dday(diff(target(el.dataset.dday))); });
  document.querySelectorAll('[data-date]').forEach(function (el) { el.textContent = ymd(target(el.dataset.date)); });

  // status bar clock = the visitor's real time
  var clock = document.querySelector('.home-screen .clock');
  function tick() { var d = new Date(); clock.textContent = d.getHours() + ':' + String(d.getMinutes()).padStart(2, '0'); }
  if (clock) { tick(); setInterval(tick, 20000); }

  // ---------- hero: numbers roll to their real value once
  function roll(el, to, decimals, from) {
    if (reduce) { el.textContent = to.toFixed(decimals); return; }
    var t0 = null, dur = 1400, done = false;
    function f(t) {
      if (done) return;
      if (!t0) t0 = t;
      var k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 4);
      el.textContent = (from + (to - from) * e).toFixed(decimals);
      if (k < 1) requestAnimationFrame(f);
    }
    requestAnimationFrame(f);
    // background tabs throttle rAF; make sure the real value always lands
    setTimeout(function () { done = true; el.textContent = to.toFixed(decimals); }, dur + 150);
  }
  var hd = document.querySelector('[data-dday-n]');
  if (hd) { var n = diff(target(hd.dataset.ddayN)); if (n === 0) hd.textContent = 'Day'; else roll(hd, n, 0, 365); }
  var hk = document.querySelector('[data-kg]');
  if (hk) roll(hk, parseFloat(hk.dataset.kg), 1, 20);

  // ---------- reveal on scroll + play the screen recording only while visible
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.15 }) : null;
  document.querySelectorAll('.reveal').forEach(function (el) { io ? io.observe(el) : el.classList.add('in'); });

  var vid = document.querySelector('.screen-rec video');
  if (vid && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (e.isIntersecting && lang() === 'ko' && !reduce) { vid.preload = 'auto'; var p = vid.play(); if (p) p.catch(function () {}); }
        else vid.pause();
      });
    }, { threshold: 0.3 }).observe(vid);
  }

  // ---------- widget try-it: name + date fill the empty "+" slot of the large widget
  var nameIn = document.getElementById('try-name'), dateIn = document.getElementById('try-date');
  var mineName = document.getElementById('mine-name'), mineD = document.getElementById('mine-d'), mine = document.getElementById('mine');
  var mineDate = document.getElementById('mine-date');
  function placeholder() { nameIn.placeholder = lang() === 'ko' ? '이름 (예: 시험)' : 'Name (e.g. Exam)'; }
  function renderMine(flash) {
    var nm = nameIn.value.trim(), dv = dateIn.value;
    var empty = !nm && !dv;
    mine.classList.toggle('empty', empty);
    if (empty) { mineName.textContent = ''; mineDate.textContent = ''; mineD.textContent = ''; return; }
    mineName.textContent = nm || (lang() === 'ko' ? '내 날짜' : 'My day');
    var d = dv ? target(dv) : null;
    mineDate.textContent = d ? ymd(d) : '';
    mineD.textContent = d ? dday(diff(d)) : 'D-?';
    if (flash && !reduce) { mine.classList.remove('flash'); void mine.offsetWidth; mine.classList.add('flash'); }
  }
  if (nameIn) {
    placeholder(); renderMine(false);
    nameIn.addEventListener('input', function () { renderMine(true); });
    dateIn.addEventListener('input', function () { renderMine(true); });
    document.addEventListener('langchange', function () { placeholder(); renderMine(false); });
  }

  // ---------- Muscle Memory Today tab demo
  // Same rule as the app (Progression.swift): next weight goes up by the learned step (2.5kg here)
  // only if every set at the working weight reached the target reps.
  var mm = document.getElementById('mm');
  if (!mm) return;
  var TARGET = 10, STEP = 2.5, LAST = { w: 67.5, r: 10 }, TOTAL = 4, REST = 90;
  var $ = function (id) { return document.getElementById(id); };
  var setsEl = $('mm-sets'), live = $('mm-live'), rest = $('mm-rest'), end = $('mm-end');
  var st, auto = true, timer = null, autoT = null, visible = false;

  function reset() {
    st = { sets: [{ w: 70, r: 10 }, { w: 70, r: 10 }], w: 70, r: 10 };
    clearInterval(timer); timer = null;
    rest.hidden = true; end.hidden = true; live.hidden = false;
    draw();
  }
  function fmt(w) { return (Math.round(w * 10) / 10).toString(); }
  function isPR(s) { return s.w > LAST.w || (s.w === LAST.w && s.r > LAST.r); }
  function draw() {
    setsEl.innerHTML = '';
    st.sets.forEach(function (s, i) {
      var li = document.createElement('li');
      var pr = isPR(s) && st.sets.findIndex(isPR) === i;
      li.innerHTML = '<span class="no">0' + (i + 1) + '</span><span class="v">' + fmt(s.w) + 'kg × ' + s.r +
        (lang() === 'ko' ? '회' : '') + '</span>' + (pr ? '<span class="pr"><span lang="en">New PR</span><span lang="ko">신기록</span></span>' : '');
      if (s.fresh) { li.className = 'fresh'; delete s.fresh; }
      setsEl.appendChild(li);
    });
    $('mm-done').textContent = st.sets.length;
    $('mm-w').textContent = fmt(st.w); $('mm-r').textContent = st.r;
    mm.querySelectorAll('.sn').forEach(function (e) { e.textContent = st.sets.length + 1; });
  }
  function nextWeight() {
    var c = {}; st.sets.forEach(function (s) { c[s.w] = (c[s.w] || 0) + 1; });
    var ww = st.sets[0].w;
    Object.keys(c).forEach(function (k) { if (c[k] > c[ww]) ww = parseFloat(k); });
    var hit = st.sets.filter(function (s) { return s.w === ww; }).every(function (s) { return s.r >= TARGET; });
    return { w: hit ? ww + STEP : ww, up: hit };
  }
  function finish() {
    if (timer) return;
    st.sets.push({ w: st.w, r: st.r, fresh: true });
    draw();
    if (st.sets.length >= TOTAL) {
      var nx = nextWeight();
      $('mm-next').textContent = fmt(nx.w);
      $('mm-why-up').hidden = !nx.up; $('mm-why-same').hidden = nx.up;
      live.hidden = true; end.hidden = false;
      if (auto) schedule(reset, 4200, true);
      return;
    }
    live.hidden = true; rest.hidden = false;
    var left = REST;
    var show = function () { $('mm-t').textContent = Math.floor(left / 60) + ':' + String(left % 60).padStart(2, '0'); };
    show();
    timer = setInterval(function () {
      left--; show();
      if (left <= 0) endRest();
    }, 100); // 10x faster than real time
  }
  function endRest() {
    clearInterval(timer); timer = null;
    rest.hidden = true; live.hidden = false;
    if (auto) schedule(finish, 1600);
  }
  function schedule(fn, ms, thenAuto) {
    clearTimeout(autoT);
    autoT = setTimeout(function () {
      if (!visible) { autoT = null; return; }
      fn(); if (thenAuto && auto) schedule(finish, 1800);
    }, ms);
  }
  function stopAuto() { auto = false; clearTimeout(autoT); mm.classList.add('manual'); }

  mm.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    stopAuto();
    if (b.dataset.k === 'w') st.w = Math.max(0, st.w + parseFloat(b.dataset.d));
    else if (b.dataset.k === 'r') st.r = Math.max(1, Math.min(30, st.r + parseInt(b.dataset.d, 10)));
    else if (b.id === 'mm-go') return finish();
    else if (b.id === 'mm-skip') return endRest();
    else if (b.id === 'mm-again') return reset();
    draw();
  });
  document.addEventListener('langchange', draw);

  reset();
  if ('IntersectionObserver' in window && !reduce) {
    new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        visible = e.isIntersecting;
        if (visible && auto && !autoT && !timer) schedule(finish, 1400);
      });
    }, { threshold: 0.5 }).observe(mm);
  }
})();
