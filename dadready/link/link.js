// 아내 → 남편 날짜 링크. 앱(DadCore/PartnerLink.swift)과 같은 규칙. 형식: docs/share-link.md
// 바꾸면 docs/share-link-vectors.json 으로 두 쪽 테스트를 같이 돌린다: node site/dadready/link/test.js
(function (root) {
  var BASE = 'https://dudulabs-dev.github.io/dadready/link/';
  // App Store(ASC 앱 6843658154). 앱이 없으면 여기로.
  var APP_STORE = 'https://apps.apple.com/kr/app/id6843658154';
  var HOST = 'dudulabs-dev.github.io';
  var PATH = '/dadready/link';
  var MAX = 600;

  var MESSAGES = {
    notALink: '날짜 링크가 아니에요.', wrongHost: '날짜 링크가 아니에요.', noPayload: '날짜 링크가 아니에요.',
    tooLong: '링크가 잘렸거나 바뀌었어요.', badEncoding: '링크가 잘렸거나 바뀌었어요.', badJSON: '링크가 잘렸거나 바뀌었어요.',
    unknownKey: '링크가 잘렸거나 바뀌었어요.', badVersion: '앱을 업데이트해야 열 수 있는 링크예요.',
    badDate: '날짜를 다시 확인해 주세요.', badCycle: '주기는 21일에서 45일 사이로 넣어 주세요.',
    empty: '날짜를 넣어 주세요.', outOfRange: '날짜가 너무 멀어요. 다시 확인해 주세요.'
  };

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function todayISO() { var d = new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }

  function isoOK(s) {
    if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    var y = +s.slice(0, 4), m = +s.slice(5, 7), d = +s.slice(8, 10);
    var t = new Date(Date.UTC(y, m - 1, d));
    return t.getUTCFullYear() === y && t.getUTCMonth() === m - 1 && t.getUTCDate() === d;
  }
  function days(a, b) { // a - b
    var pa = a.split('-').map(Number), pb = b.split('-').map(Number);
    return Math.round((Date.UTC(pa[0], pa[1] - 1, pa[2]) - Date.UTC(pb[0], pb[1] - 1, pb[2])) / 86400000);
  }

  function b64url(str) {
    var bytes = (typeof TextEncoder !== 'undefined') ? new TextEncoder().encode(str) : Buffer.from(str, 'utf8');
    var bin = ''; for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    var b = (typeof btoa !== 'undefined') ? btoa(bin) : Buffer.from(bin, 'binary').toString('base64');
    return b.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function unb64url(s) {
    if (s.length % 4 === 1) return null;
    var b = s.replace(/-/g, '+').replace(/_/g, '/');
    while (b.length % 4) b += '=';
    try {
      var bin = (typeof atob !== 'undefined') ? atob(b) : Buffer.from(b, 'base64').toString('binary');
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
    } catch (e) { return null; }
  }

  // 앱과 같은 키 순서(l, c, e), 공백 없음
  function json(v) {
    var parts = [];
    if (v.l) parts.push('"l":"' + v.l + '"');
    if (v.c != null) parts.push('"c":' + v.c);
    if (v.e) parts.push('"e":"' + v.e + '"');
    return '{' + parts.join(',') + '}';
  }

  function check(v, today) {
    if (v.l == null && v.e == null) return 'empty';
    if (v.c != null && v.l == null) return 'empty';
    if (v.l != null && !isoOK(v.l)) return 'badDate';
    if (v.e != null && !isoOK(v.e)) return 'badDate';
    if (v.c != null && (typeof v.c !== 'number' || !isFinite(v.c) || Math.round(v.c) !== v.c || v.c < 21 || v.c > 45)) return 'badCycle';
    if (v.l != null && (days(v.l, today) > 0 || days(today, v.l) > 365)) return 'outOfRange';
    if (v.e != null && (days(v.e, today) > 300 || days(today, v.e) > 60)) return 'outOfRange';
    return null;
  }

  function make(input, today) {
    var v = {};
    if (input.l) v.l = input.l;
    if (input.l && input.c != null && input.c !== '') v.c = input.c;
    if (input.e) v.e = input.e;
    var bad = check(v, today);
    if (bad) return { ok: false, reason: bad };
    return { ok: true, url: BASE + '#1.' + b64url(json(v)), json: json(v) };
  }

  function parse(text, today) {
    var t = String(text).trim();
    if (t.length > 4000) return { ok: false, reason: 'tooLong' };
    var at = t.indexOf('https://');
    if (at < 0) return { ok: false, reason: 'notALink' };
    var cand = t.slice(at).split(/\s/)[0];
    if (cand.length > MAX) return { ok: false, reason: 'tooLong' };
    var u;
    try { u = new URL(cand); } catch (e) { return { ok: false, reason: 'notALink' }; }
    if (u.host !== HOST) return { ok: false, reason: 'wrongHost' };
    var p = u.pathname.replace(/\/$/, '');
    if (p !== PATH) return { ok: false, reason: 'wrongHost' };
    var frag = u.hash.slice(1);
    if (!frag) return { ok: false, reason: 'noPayload' };
    var dot = frag.indexOf('.');
    if (dot < 0) return { ok: false, reason: 'badEncoding' };
    var ver = frag.slice(0, dot);
    if (ver !== '1') return { ok: false, reason: /^\d+$/.test(ver) ? 'badVersion' : 'badEncoding' };
    var payload = frag.slice(dot + 1);
    if (!payload || !/^[A-Za-z0-9_-]+$/.test(payload)) return { ok: false, reason: 'badEncoding' };
    var str = unb64url(payload);
    if (str == null) return { ok: false, reason: 'badEncoding' };
    var obj;
    try { obj = JSON.parse(str); } catch (e) { return { ok: false, reason: 'badJSON' }; }
    if (obj === null || typeof obj !== 'object' || Array.isArray(obj)) return { ok: false, reason: 'badJSON' };
    var keys = Object.keys(obj);
    for (var i = 0; i < keys.length; i++) if (['l', 'c', 'e'].indexOf(keys[i]) < 0) return { ok: false, reason: 'unknownKey' };
    if (!keys.length) return { ok: false, reason: 'empty' };
    if ('l' in obj && !isoOK(obj.l)) return { ok: false, reason: 'badDate' };
    if ('e' in obj && !isoOK(obj.e)) return { ok: false, reason: 'badDate' };
    if ('c' in obj && (typeof obj.c !== 'number' || Math.round(obj.c) !== obj.c || obj.c < 21 || obj.c > 45)) return { ok: false, reason: 'badCycle' };
    var bad = check(obj, today);
    if (bad) return { ok: false, reason: bad };
    return { ok: true, value: obj, json: json(obj) };
  }

  // 아내가 남편에게 보낼 말: 앱 받기 권유 + App Store 주소 + (있으면) 날짜 링크.
  // 지원금·휴가 금액은 쓰지 않는다(제도가 바뀌면 낡은 말이 남음). 앱이 하는 일만.
  // hasApp: 남편이 이미 앱이 있음(앱에서 페이지를 보냄) → 날짜 링크만
  function inviteMessage(dateURL, hasApp) {
    if (hasApp) return '우리 날짜야. 누르면 앱에 들어가: ' + dateURL;
    var lines = [
      '이 앱 하나만 깔아 줘. 출산휴가·부모급여 같은 신청 마감을 D-숫자로 알려 줘. 놓치면 못 받는 돈도 있대.',
      '앱 받기: ' + APP_STORE
    ];
    if (dateURL) lines.push('깔고 나서 이 링크 누르면 우리 날짜가 들어가: ' + dateURL);
    return lines.join('\n');
  }

  var api = { BASE: BASE, APP_STORE: APP_STORE, MESSAGES: MESSAGES, make: make, parse: parse, todayISO: todayISO,
              json: json, inviteMessage: inviteMessage };
  if (typeof module !== 'undefined') module.exports = api; else root.DadLink = api;
})(this);
