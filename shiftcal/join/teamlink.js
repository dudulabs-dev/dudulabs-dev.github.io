/* 내일근무 조 링크 읽기 (사이트용). 형식: 앱 레포 docs/share-link.md (v1).
 * 앱 구현(ShiftCore/ShareLink.swift)과 같은 규칙. 같은 벡터 파일(tools/shiftcal-link-vectors.json)로 node 테스트한다.
 * 프리셋 표는 앱 Presets.swift(2026-12-06)에서 옮김. 앱에서 프리셋을 바꾸면 여기도 같이 바꾼다. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.TeamLink = factory();
})(this, function () {
  'use strict';
  var HOST = 'dudulabs-dev.github.io';
  var MAX_URL = 2000, MAX_JSON = 1500;
  var ROLES = ['day', 'swing', 'night', 'duty', 'rest', 'off'];
  var BASE = {
    day: ['주', '주간', 'day'], swing: ['오', '오후', 'swing'], night: ['야', '야간', 'night'],
    duty: ['당', '당직', 'duty'], rest: ['비', '비번', 'rest'], off: ['휴', '휴무', 'off']
  };
  function rep(n, k) { var a = []; for (var x = 0; x < n; x++) a.push(k); return a; }
  var d = 'day', s = 'swing', n = 'night', u = 'duty', r = 'rest', o = 'off';
  var PRESETS = {
    '4x2-jybh': ['4조2교대', '주야비휴', 4, [d, n, r, o]],
    '4x2-2222': ['4조2교대', '주주휴휴야야휴휴', 4, [d, d, o, o, n, n, o, o]],
    '4x2-2204': ['4조2교대', '주주야야휴휴휴휴', 4, [d, d, n, n, o, o, o, o]],
    '4x3-6222': ['4조3교대', '6일 근무 2일 휴무', 4, [].concat(rep(6, d), rep(2, o), rep(6, s), rep(2, o), rep(6, n), rep(2, o))],
    '4x3-4112': ['4조3교대', '4일 근무 1일 휴무', 4, [].concat(rep(4, d), [o], rep(4, s), [o], rep(4, n), [o, o])],
    '4x3-2222': ['4조3교대', '주주오오야야휴휴', 4, [d, d, s, s, n, n, o, o]],
    '3x2-4242': ['3조2교대', '주4 휴2 야4 휴2', 3, [].concat(rep(4, d), rep(2, o), rep(4, n), rep(2, o))],
    '3x2-jjyybh': ['3조2교대', '주주야야비휴', 3, [d, d, n, n, r, o]],
    '3x2-police9': ['3조2교대', '주주주 야비 야비 야비', 3, [d, d, d, n, r, n, r, n, r]],
    '3x2-fire21': ['3조2교대', '소방 21주기', 3, [].concat(rep(5, d), [r, r], [n, r, n, r, n, r, u], [r, n, r, n, r, u, r])],
    '3x1-dbb': ['3조1교대', '당비비', 3, [u, r, r]],
    '2x1-dh': ['격일제', '당직 · 휴무', 2, [u, o]],
    '2x2-weekly': ['2조2교대', '1주 주간 · 1주 야간', 2, [].concat(rep(5, d), rep(2, o), rep(5, n), rep(2, o))],
    '3x3-weekly': ['3조3교대', '1주씩 주간 · 오후 · 야간', 3, [].concat(rep(5, d), rep(2, o), rep(5, s), rep(2, o), rep(5, n), rep(2, o))],
    '5x3-3222': ['5조3교대', '3일 근무 2일 휴무', 5, [].concat(rep(3, d), rep(2, o), rep(3, s), rep(2, o), rep(3, n), rep(2, o))]
  };

  function fail(reason) { return { ok: false, reason: reason }; }
  function isInt(x) { return typeof x === 'number' && isFinite(x) && Math.floor(x) === x; }
  function has(obj, k) { return Object.prototype.hasOwnProperty.call(obj, k); }
  function cp(str) { return Array.from(str).length; }

  // 근무 이름·약자 규칙. 통과하면 자른 글, 아니면 null.
  function text(v, min, max) {
    if (typeof v !== 'string') return null;
    if (/[\u0000-\u001F\u007F-\u009F\u2028\u2029<>]/.test(v) || v.indexOf('://') >= 0) return null;
    var t = v.trim(), c = cp(t);
    return (c >= min && c <= max) ? t : null;
  }

  // 날짜 → 일 번호(UTC)
  function ordinal(y, m, day) { return Math.round(Date.UTC(y, m - 1, day) / 86400000); }
  function parseDate(v) {
    if (typeof v !== 'string') return null;
    var mm = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v);
    if (!mm) return null;
    var y = +mm[1], mo = +mm[2], dd = +mm[3];
    var p = new Date(Date.UTC(y, mo - 1, dd));
    if (p.getUTCFullYear() !== y || p.getUTCMonth() !== mo - 1 || p.getUTCDate() !== dd) return null;
    var ord = ordinal(y, mo, dd);
    if (ord < ordinal(2020, 1, 1) || ord > ordinal(2040, 12, 31)) return null;
    return ord;
  }

  function b64urlBytes(sv) {
    if (!/^[A-Za-z0-9_-]*$/.test(sv) || sv.length % 4 === 1) return null;
    var std = sv.replace(/-/g, '+').replace(/_/g, '/');
    while (std.length % 4) std += '=';
    var bin;
    try {
      bin = typeof atob === 'function' ? atob(std) : Buffer.from(std, 'base64').toString('binary');
    } catch (e) { return null; }
    var out = new Uint8Array(bin.length);
    for (var x = 0; x < bin.length; x++) out[x] = bin.charCodeAt(x);
    return out;
  }

  /** 주소 전체를 읽는다. {ok:true, link} 또는 {ok:false, reason} (reason은 앱과 같은 코드). */
  function parse(href) {
    var url;
    try { url = new URL(href); } catch (e) { return fail('not-share-link'); }
    if (url.protocol !== 'https:' || url.hostname.toLowerCase() !== HOST || url.port || url.username || url.password) return fail('not-share-link');
    if (url.pathname !== '/shiftcal/join' && url.pathname !== '/shiftcal/join/') return fail('not-share-link');
    if (href.length > MAX_URL) return fail('too-long');
    var hi = href.indexOf('#');
    var frag = hi < 0 ? '' : href.slice(hi + 1);
    try { frag = decodeURIComponent(frag); } catch (e) { return fail('bad-payload'); }
    var vm = /^(\d+)\.([\s\S]*)$/.exec(frag);
    if (!vm) return fail('bad-payload');
    if (vm[1] !== '1') return fail('unsupported-version');
    var bytes = b64urlBytes(vm[2]);
    if (!bytes) return fail('bad-payload');
    var json;
    try { json = new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch (e) { return fail('bad-payload'); }
    if (bytes.length > MAX_JSON) return fail('too-long');
    var obj;
    try { obj = JSON.parse(json); } catch (e) { return fail('bad-json'); }
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return fail('bad-json');
    return fields(obj);
  }

  function fields(j) {
    var kinds, cycle, title, teamsFixed = null;
    var hasP = has(j, 'p'), hasC = has(j, 'c'), hasN = has(j, 'n');
    if (hasP && hasC) return fail('bad-field');
    if (hasN && !hasP) return fail('bad-field');
    if (hasP) {
      if (typeof j.p !== 'string' || !has(PRESETS, j.p)) return fail('bad-field');
      var pr = PRESETS[j.p];
      teamsFixed = pr[2];
      title = pr[0] + ' · ' + pr[1];
      var order = [];
      pr[3].forEach(function (role) { if (order.indexOf(role) < 0) order.push(role); });
      kinds = order.map(function (role) { return { symbol: BASE[role][0], name: BASE[role][1], role: role }; });
      cycle = pr[3].map(function (role) { return order.indexOf(role); });
      if (hasN) {
        if (!j.n || typeof j.n !== 'object' || Array.isArray(j.n)) return fail('bad-field');
        for (var key in j.n) {
          if (!has(j.n, key)) continue;
          var idx = order.indexOf(key);   // 프리셋 kind id = role 이름
          if (idx < 0) continue;
          var v = j.n[key];
          if (!Array.isArray(v) || v.length !== 2) return fail('bad-field');
          var sy = text(v[0], 1, 2), nm = text(v[1], 1, 8);
          if (sy === null || nm === null) return fail('bad-field');
          kinds[idx] = { symbol: sy, name: nm, role: kinds[idx].role };
        }
      }
    } else if (hasC) {
      var c = j.c;
      if (!c || typeof c !== 'object' || Array.isArray(c)) return fail('bad-field');
      if (!Array.isArray(c.k) || c.k.length < 1 || c.k.length > 7) return fail('bad-field');
      if (!Array.isArray(c.s) || c.s.length < 2 || c.s.length > 60) return fail('bad-field');
      var raw = [];
      for (var a = 0; a < c.k.length; a++) {
        var e = c.k[a];
        if (!Array.isArray(e) || e.length !== 3 || typeof e[2] !== 'string') return fail('bad-field');
        var sy2 = text(e[0], 1, 2), nm2 = text(e[1], 1, 8);
        if (sy2 === null || nm2 === null || ROLES.indexOf(e[2]) < 0) return fail('bad-field');
        raw.push({ symbol: sy2, name: nm2, role: e[2] });
      }
      // 같은 role·이름은 하나로(앞의 약자)
      kinds = []; var map = [];
      raw.forEach(function (k) {
        var f = -1;
        for (var q = 0; q < kinds.length; q++) if (kinds[q].role === k.role && kinds[q].name === k.name) { f = q; break; }
        if (f < 0) { kinds.push(k); f = kinds.length - 1; }
        map.push(f);
      });
      cycle = [];
      for (var b = 0; b < c.s.length; b++) {
        if (!isInt(c.s[b]) || c.s[b] < 0 || c.s[b] >= raw.length) return fail('bad-field');
        cycle.push(map[c.s[b]]);
      }
      var joined = cycle.map(function (x) { return kinds[x].symbol; }).join('');
      title = cp(joined) <= 12 ? joined : '직접 만든 패턴 · ' + cycle.length + '일 주기';
    } else {
      return fail('bad-field');
    }
    var L = cycle.length;
    var day = parseDate(j.d);
    if (day === null) return fail('bad-field');
    if (!isInt(j.i) || j.i < 0 || j.i >= L) return fail('bad-field');
    if (!isInt(j.t) || j.t < 1 || j.t > 9 || L % j.t !== 0) return fail('bad-field');
    if (teamsFixed !== null && j.t !== teamsFixed) return fail('bad-field');
    if (!isInt(j.m) || j.m < 1 || j.m > j.t) return fail('bad-field');
    return { ok: true, link: { title: title, kinds: kinds, cycle: cycle, anchor: day, index: j.i, teams: j.t, sender: j.m } };
  }

  /** team(1…t)의 그날 근무 {symbol,name,role}. day는 일 번호(ordinal). */
  function kindOn(link, team, day) {
    var L = link.cycle.length, t = link.teams, g = L / t;
    var base = (link.index + (((team - link.sender) % t + t) % t) * g) % L;
    var idx = ((base + (day - link.anchor)) % L + L) % L;
    return link.kinds[link.cycle[idx]];
  }

  return { parse: parse, kindOn: kindOn, ordinal: ordinal, PRESETS: PRESETS };
});
