// node tools/test-shiftcal-link.js — 앱과 같은 벡터(tools/shiftcal-link-vectors.json)로 조 링크 읽기를 검사한다.
// 벡터 원본: 앱 레포 docs/share-link-vectors.json. 앱에서 바뀌면 이 파일로 복사해 온다.
const path = require('path');
const T = require(path.join(__dirname, '..', 'shiftcal', 'join', 'teamlink.js'));
const V = require(path.join(__dirname, 'shiftcal-link-vectors.json'));
let pass = 0, failN = 0;
for (const v of V.vectors) {
  const r = T.parse(v.url);
  const errs = [];
  if (v.valid) {
    if (!r.ok) errs.push('expected valid, got ' + r.reason);
    else {
      if (v.title && r.link.title !== v.title) errs.push(`title ${r.link.title} != ${v.title}`);
      if (r.link.teams !== v.teams) errs.push('teams');
      if (r.link.sender !== v.senderTeam) errs.push('sender');
      for (const e of v.expected) for (const [iso, sym] of Object.entries(e.symbols)) {
        const [y, m, d] = iso.split('-').map(Number);
        const got = T.kindOn(r.link, e.team, T.ordinal(y, m, d)).symbol;
        if (got !== sym) errs.push(`team ${e.team} ${iso} ${got} != ${sym}`);
      }
    }
  } else if (r.ok) errs.push('expected reject ' + v.reason + ', got valid');
  else if (r.reason !== v.reason) errs.push(`reason ${r.reason} != ${v.reason}`);
  if (errs.length) { failN++; console.log('FAIL', v.name, errs.slice(0, 4).join('; ')); } else pass++;
}
// 링크에서 온 글이 HTML로 해석되지 않는지는 페이지가 textContent만 쓰는 것으로 지킨다(아래는 이름 규칙 확인).
console.log(`${pass} passed, ${failN} failed, ${V.vectors.length} vectors`);
process.exit(failN ? 1 : 0);
