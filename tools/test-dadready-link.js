// node tools/test-dadready-link.js — 앱과 같은 벡터(tools/dadready-link-vectors.json)로 아내 링크 읽기·만들기를 검사한다.
// 벡터 원본: 앱 레포 docs/share-link-vectors.json. 앱에서 바뀌면 이 파일로 복사해 온다.
var fs = require('fs');
var path = require('path');
var L = require(path.join(__dirname, '..', 'dadready', 'link', 'link.js'));
var v = JSON.parse(fs.readFileSync(path.join(__dirname, 'dadready-link-vectors.json'), 'utf8'));
var pass = 0, fail = 0;
v.valid.forEach(function (c) {
  var obj = JSON.parse(c.json);
  var made = L.make(obj, v.today);
  var parsed = L.parse(c.url, v.today);
  if (made.ok && made.url === c.url && parsed.ok && parsed.json === c.json) pass++;
  else { fail++; console.log('FAIL valid', c.json, made, parsed); }
});
v.reject.forEach(function (c) {
  var r = L.parse(c.text, v.today);
  if (!r.ok && r.reason === c.reason) pass++;
  else { fail++; console.log('FAIL reject', c.text, 'expected', c.reason, 'got', r); }
});
// 설치 권유 메시지: App Store 주소 필수, 날짜 링크는 있을 때만, 거주지·'광고' 말 없음
function check(name, ok) { if (ok) pass++; else { fail++; console.log('FAIL', name); } }
var bare = L.inviteMessage();
var withDate = L.inviteMessage(v.valid[0].url);
check('app store url', L.APP_STORE === 'https://apps.apple.com/kr/app/id6843658154');
check('bare has store', bare.indexOf(L.APP_STORE) >= 0 && bare.indexOf(L.BASE) < 0);
check('date link included', withDate.indexOf(L.APP_STORE) >= 0 && withDate.indexOf(v.valid[0].url) >= 0);
check('no banned words', !/광고|확실|100%|!/.test(withDate));
var hasApp = L.inviteMessage(v.valid[0].url, true);
check('has app: date only', hasApp.indexOf(v.valid[0].url) >= 0 && hasApp.indexOf(L.APP_STORE) < 0);
console.log(pass + '/' + (pass + fail) + ' passed');
process.exit(fail ? 1 : 0);
