#!/usr/bin/env python3
"""Builds the whole site from data/. No dependencies (Python 3.9+ standard library).

    python3 tools/build.py          # writes index.html, privacy.html, <slug>/index.html, <slug>/privacy.html

Sources
  data/apps.json                  every app on the site (order = home page order). One entry per app.
  data/apps/<slug>/page.json      detail page content: bands (themes) and FAQ
  data/apps/<slug>/privacy.html   privacy policy body (EN, <hr>, KO)
  data/apps/<slug>/home.html      optional: custom demo block for the featured app on the home page
  data/site/privacy.html          studio privacy policy body; {{APP_POLICIES_EN/KO}} is filled from apps.json
  data/apps/_template/            copy this folder to start a new app

RULES (see DESIGN.md)
- Only list what is LIVE on the App Store on detail pages. Check first:
    curl -s "https://itunes.apple.com/lookup?id=<appstore_id>&country=kr"
- No location / residence wording. No emoji in site copy.
- URLs are /<slug>/ and /<slug>/privacy.html. Never rename a slug that is already on the App Store
  (support and privacy URLs are registered there).
"""
import html
import json
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
DATA = SITE / "data"
EMAIL = "dudulabs.dev@gmail.com"
LANG_SCRIPT = ("<script>(function(){var s=localStorage.getItem('lang');var l=s||((navigator.language||'en').toLowerCase().indexOf('ko')===0?'ko':'en');"
               "document.documentElement.setAttribute('data-lang',l);window.toggleLang=function(){var n=document.documentElement.getAttribute('data-lang')==='ko'?'en':'ko';"
               "document.documentElement.setAttribute('data-lang',n);localStorage.setItem('lang',n);document.dispatchEvent(new Event('langchange'))}})()</script>")


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(s, quote=False)


def T(en, ko=None):
    """Bilingual text. T({'en':..,'ko':..}) or T(en, ko)."""
    if isinstance(en, dict):
        en, ko = en["en"], en["ko"]
    return f'<span lang="en">{esc(en)}</span><span lang="ko">{esc(ko)}</span>'


def attr(s):
    return html.escape(s, quote=True)


def store_url(app):
    return f'https://apps.apple.com/app/id{app["appstore_id"]}'


def fmt_date(d):
    return d.replace("-", ".")


# ---------------------------------------------------------------- shared chrome
def head(title, desc, root, extra_css="", robots=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{attr(desc)}">
{robots}<link rel="stylesheet" href="{root}style.css">{extra_css}
{LANG_SCRIPT}
</head>
"""


def nav(root):
    # One "Apps" entry instead of one link per app, so the bar never overflows as apps are added.
    return (f'<nav class="gnav"><div class="in">\n<a class="mark" href="{root}index.html">dudulabs</a>\n'
            f'<a class="app" href="{root}index.html#apps">{T("Apps", "앱")}</a>\n'
            f'<button onclick="toggleLang()">{T("한국어", "English")}</button>\n</div></nav>\n')


def foot(root):
    return (f'<footer><div class="in">\n<span>© 2026 dudulabs · duhyun jo</span>\n'
            f'<span><a href="{root}privacy.html">{T("Privacy Policy", "개인정보처리방침")}</a><span class="sep">|</span>'
            f'<a href="mailto:{EMAIL}">{EMAIL}</a></span>\n</div></footer>\n')


def get_links(app, root, more=True, big=False):
    """Primary action by status: live = App Store, beta = TestFlight, soon = one small line."""
    s = app.get("status", "live")
    out = ""
    if s == "live":
        out += f'<a class="store" href="{store_url(app)}">{T("Download on the App Store", "App Store에서 받기")}</a>'
    elif s == "beta" and app.get("testflight_url"):
        out += f'<a class="store" href="{attr(app["testflight_url"])}">{T("Join the TestFlight beta", "TestFlight 베타 참여")}</a>'
    if more and app.get("detail", True):
        out += f'<a class="more" href="{root}{app["slug"]}/">{T("Learn more", "자세히 보기")}</a>'
    if s == "soon":
        out += f'<span class="soon">{T("Coming soon", "출시 예정")}</span>'
    return f'<div class="links">{out}</div>'


STATUS_WORD = {"beta": ("Beta", "베타"), "soon": ("Coming soon", "출시 예정")}


# ---------------------------------------------------------------- home
def hero_numbers(apps):
    picks = [a for a in apps if a.get("hero_number")][:2]
    nums = ""
    for a in picks:
        h = a["hero_number"]
        if h["kind"] == "dday":
            big = f'D-<span class="n" data-dday-n="{h["date"]}">0</span>'
            sub = f'<span class="tick" data-tick="{h["date"]}"></span>'
        else:
            big = f'<span class="n" data-roll="{h["value"]}" data-decimals="{h.get("decimals", 0)}">0</span><small>{esc(h.get("unit", ""))}</small>'
            sub = ""
        nums += (f'<a class="num" href="#app-{a["slug"]}"><span class="big">{big}</span>'
                 f'<span class="what">{T(h["label"])}</span>{sub}'
                 f'<span class="from">{T("from " + a["name"]["en"], a["name"]["ko"] + "에서")}</span></a>\n')
    if len(picks) == 2:
        kicker = T("Two numbers I check every day.", "매일 들여다보는 숫자가 두 개 있어요.")
        sub = T("So I made an app for each. One person builds them, and uses them every day.", "그래서 앱을 하나씩 만들었어요. 혼자 만들고, 매일 씁니다.")
    else:
        kicker = T("A number I check every day.", "매일 들여다보는 숫자가 있어요.")
        sub = T("So I made an app for it. One person builds them, and uses them every day.", "그래서 앱으로 만들었어요. 혼자 만들고, 매일 씁니다.")
    live = [a for a in apps if a.get("status", "live") == "live"]
    updates = sum(1 for a in live for r in a.get("releases", []) if r["version"] not in ("1.0", "1.0.0"))
    count = T(f"{len(live)} apps on the App Store · {updates} updates since the first release",
              f"App Store에 앱 {len(live)}개 · 첫 출시 이후 업데이트 {updates}번")
    return f"""<section class="hero">
<p class="hero-kicker">{kicker}</p>
<div class="nums">
{nums}</div>
<p class="hero-sub">{sub}</p>
<p class="hero-count">{count}</p>
<a class="scroll-cue" href="#apps">{T("Where the numbers come from", "이 숫자들이 어디서 왔는지")}<i aria-hidden="true">↓</i></a>
</section>
"""


def headline(app):
    h = app.get("headline")
    if not h:
        return f'<h2>{T(app["tagline"])}</h2>', ""
    hn = app.get("hero_number", {})
    live = f'<span class="js-dday" data-dday="{hn["date"]}">D</span>' if hn.get("kind") == "dday" else ""
    parts = {k: esc(h[k]).replace("{hero}", live) for k in ("en", "ko")}
    return f'<h2><span lang="en">{parts["en"]}</span><span lang="ko">{parts["ko"]}</span></h2>', f'<p class="tag">{T(app["tagline"])}</p>'


def releases_block(app, n=5):
    rs = app.get("releases", [])
    if not rs:
        return ""
    rows = "".join(
        f'<li><span class="v">{esc(r["version"])}</span><span class="t">{T(r["en"], r["ko"])}</span><time>{fmt_date(r["date"])}</time></li>'
        for r in rs[:n])
    ups = sum(1 for r in rs if r["version"] not in ("1.0", "1.0.0"))
    title = T(f"{ups} updates since the first release", f"첫 출시 이후 업데이트 {ups}번") if ups else T("What's new", "새 소식")
    return f'<div class="rel"><h3>{title}</h3><ol>{rows}</ol></div>'


def featured_section(app):
    tone = app.get("tone", "parch")
    h2, tag = headline(app)
    custom = DATA / "apps" / app["slug"] / "home.html"
    if custom.exists():
        stage = custom.read_text(encoding="utf-8")
    else:
        hs = app["hero_shot"]
        stage = (f'<div class="stage"><figure class="phone-col"><div class="phone shot">'
                 f'<img lang="en" src="assets/features/{hs["name"]}-en.webp" alt="{attr(hs["alt"]["en"])}" loading="lazy">'
                 f'<img lang="ko" src="assets/features/{hs["name"]}-ko.webp" alt="{attr(hs["alt"]["ko"])}" loading="lazy"></div></figure>'
                 f'<figure class="phone-col"><div class="phone shot">'
                 f'<img lang="en" src="{app["shot"]["en"]}" alt="{attr(app["shot"]["alt"]["en"])}" loading="lazy">'
                 f'<img lang="ko" src="{app["shot"]["ko"]}" alt="{attr(app["shot"]["alt"]["ko"])}" loading="lazy"></div></figure></div>')
    return f"""<section class="act {tone}" id="app-{app["slug"]}">
<header class="act-head">
<p class="eyebrow">{T(app["name"])}</p>
<p class="why">{T(app["why"])}</p>
{h2}
{tag}
{get_links(app, "")}
</header>
<div class="reveal">
{stage}
</div>
{releases_block(app)}
</section>
"""


def card(app):
    s = app.get("status", "live")
    last = (app.get("releases") or [None])[0]
    meta = [T(app.get("platform", {"en": "iPhone", "ko": "iPhone"}))]
    if s in STATUS_WORD:
        meta.append(T(*STATUS_WORD[s]))
    elif last:
        meta.append(T(f'Updated {last["version"]} · {fmt_date(last["date"])}', f'업데이트 {last["version"]} · {fmt_date(last["date"])}'))
    sh = app["shot"]
    href = f'{app["slug"]}/' if app.get("detail", True) else store_url(app)
    return (f'<li class="card reveal" id="app-{app["slug"]}">'
            f'<a class="card-shot" href="{href}" tabindex="-1" aria-hidden="true">'
            f'<img lang="en" src="{sh["en"]}" alt="" loading="lazy" decoding="async"><img lang="ko" src="{sh["ko"]}" alt="" loading="lazy" decoding="async"></a>'
            f'<div class="card-body"><p class="card-meta">{" · ".join(meta)}</p>'
            f'<h3>{T(app["name"])}</h3><p class="card-why">{T(app["why"])}</p>{get_links(app, "")}</div></li>')


def home(apps):
    featured = next((a for a in apps if a.get("featured")), apps[0])
    others = [a for a in apps if a is not featured]
    grid = ""
    if others:
        title = T("More apps", "다른 앱") if len(others) > 1 else T("Also by dudulabs", "dudulabs의 다른 앱")
        grid = (f'<section class="more-apps"><div class="more-in">\n<h2 class="reveal">{title}</h2>\n'
                f'<ul class="cards n{min(len(others), 3)}">\n' + "\n".join(card(a) for a in others) + '\n</ul>\n</div></section>\n')
    maker = f"""<section class="maker">
<div class="maker-in reveal">
<h2>{T("Made by one person.", "한 사람이 만들어요.")}</h2>
<p class="lead">{T("I plan, build and test every app myself, on my own phone first, and keep updating the ones people use.", "기획도 개발도 테스트도 혼자, 제 폰에서 먼저 써 보고, 쓰는 분이 있는 앱은 계속 고쳐 나가요.")}</p>
<p class="ask">{T("Something annoying in one of the apps? Tell me. I read every email.", "쓰다가 불편한 점이 있으면 알려 주세요. 메일은 전부 읽어요.")}</p>
<div class="links left"><a class="pill" href="mailto:{EMAIL}">{T("Email me", "메일 보내기")}</a></div>
</div>
</section>
"""
    names = ", ".join(a["name"]["en"] for a in apps)
    return (head("dudulabs", f"iPhone apps by one indie developer: {names}.", "", '\n<link rel="stylesheet" href="assets/home.css">')
            + '<body class="home">\n' + nav("") + "<main>\n" + hero_numbers(apps)
            + '<div id="apps">\n' + featured_section(featured) + grid + "</div>\n" + maker
            + "</main>\n" + foot("") + '<script src="assets/home.js" defer></script>\n</body>\n</html>\n')


# ---------------------------------------------------------------- app detail page
def img_pair(img, prefix="../assets"):
    folder = img.get("folder", "features")
    lz = ' loading="lazy" decoding="async"'
    return "".join(
        f'<img lang="{l}" src="{prefix}/{folder}/{img["name"]}-{l}.webp" width="600" height="{img["h"]}" alt="{attr(img["alt"][l])}"{lz}>'
        for l in ("en", "ko"))


def detail_hero(app):
    icon = f'<img class="icon" src="../{app["icon"]}" alt="{attr(app["name"]["en"])} icon">' if app.get("icon") else ""
    hs = app["hero_shot"]
    return (f'<section class="tile {app.get("tone", "parch")} has-shots">{icon}'
            f'<h1>{T(app["name"])}</h1><p class="tag">{T(app["tagline"])}</p>'
            f'<div class="links"><a class="pill" href="mailto:{EMAIL}?subject={attr(app["name"]["en"]).replace(" ", "%20")}%20support">{T("Contact support", "문의하기")}</a>'
            f'<a class="more" href="privacy.html">{T("Privacy", "개인정보처리방침")}</a></div>'
            f'<div class="note">{get_links(app, "../", more=False)}</div>'
            f'<div class="shots-wrap"><div class="shots">'
            f'<img lang="en" src="../assets/features/{hs["name"]}-en.webp" width="560" height="1216" alt="{attr(hs["alt"]["en"])}" loading="lazy">'
            f'<img lang="ko" src="../assets/features/{hs["name"]}-ko.webp" width="560" height="1216" alt="{attr(hs["alt"]["ko"])}" loading="lazy">'
            f'</div></div></section>\n')


def band(b, idx, flip=False):
    cls = "band" + (" parch" if idx % 2 else "") + (" pics" if b.get("img") else " noimg") + (" flip" if b.get("img") and flip else "")
    items = "".join(f'<div><dt>{T(i["title"])}</dt><dd>{T(i["text"])}</dd></div>' for i in b["items"])
    copy = f'<div class="copy"><h2>{T(b["title"])}</h2><p class="lead">{T(b["lead"])}</p><dl>{items}</dl></div>'
    pic = f'<div class="pic">{img_pair(b["img"])}</div>' if b.get("img") else ""
    return f'<section class="{cls}" id="{b["id"]}"><div class="wrap">{copy}{pic}</div></section>\n'


def faq(items, idx):
    det = "".join(f'<details><summary>{T(f["q"])}</summary><p>{T(f["a"])}</p></details>' for f in items)
    return (f'<section class="band noimg small{" parch" if idx % 2 else ""}" id="faq"><div class="wrap"><h2>{T("Questions", "자주 묻는 질문")}</h2>'
            f'<div style="margin-top:18px">{det}</div></div></section>\n')


def support(idx, app):
    subj = app["name"]["en"].replace(" ", "%20") + "%20support"
    return (f'<section class="band noimg small{" parch" if idx % 2 else ""}" id="support"><div class="wrap"><h2>{T("Support", "지원")}</h2>'
            f'<p style="color:var(--muted);margin-top:18px">{T("Something not working? Email us with your iPhone model and iOS version.", "문제가 있으면 아이폰 모델과 iOS 버전을 같이 적어 메일 주세요.")}</p>'
            f'<p style="margin-top:12px"><a href="mailto:{EMAIL}?subject={subj}">{EMAIL}</a></p></div></section>\n')


def detail(app):
    page = json.loads((DATA / "apps" / app["slug"] / "page.json").read_text(encoding="utf-8"))
    out = head(f'{app["name"]["en"]} — dudulabs', app["tagline"]["en"], "../") + "<body>\n" + nav("../") + "<main>\n" + detail_hero(app)
    n_img = 0
    bands = page.get("bands", [])
    for i, b in enumerate(bands):
        out += band(b, i, flip=bool(b.get("img")) and n_img % 2 == 1)
        n_img += 1 if b.get("img") else 0
    if page.get("faq"):
        out += faq(page["faq"], len(bands))
    out += support(len(bands) + (1 if page.get("faq") else 0), app)
    return out + "</main>\n" + foot("../") + "</body>\n</html>\n"


def privacy_page(title, body, root):
    return head(title, title.replace(" — dudulabs", ""), root) + "<body>\n" + nav(root) + f'<main class="doc">{body}</main>\n' + foot(root) + "</body>\n</html>\n"


# ---------------------------------------------------------------- main
def main():
    apps = json.loads((DATA / "apps.json").read_text(encoding="utf-8"))["apps"]
    slugs = [a["slug"] for a in apps]
    assert len(slugs) == len(set(slugs)), "duplicate slug in data/apps.json"
    written = []

    def write(rel, text):
        p = SITE / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        written.append(rel)

    write("index.html", home(apps))
    for a in apps:
        d = DATA / "apps" / a["slug"]
        if a.get("detail", True) and (d / "page.json").exists():
            write(f'{a["slug"]}/index.html', detail(a))
        if (d / "privacy.html").exists():
            write(f'{a["slug"]}/privacy.html', privacy_page(f'{a["name"]["en"]} Privacy Policy — dudulabs', (d / "privacy.html").read_text(encoding="utf-8").strip(), "../"))

    lst = {l: "<ul>" + "".join(
        f'<li><a href="{a["slug"]}/privacy.html">{esc(a["name"][l])}</a> — {esc(a["privacy_summary"][l])}</li>'
        for a in apps if (DATA / "apps" / a["slug"] / "privacy.html").exists()) + "</ul>" for l in ("en", "ko")}
    body = (DATA / "site" / "privacy.html").read_text(encoding="utf-8").strip()
    body = body.replace("{{APP_POLICIES_EN}}", lst["en"]).replace("{{APP_POLICIES_KO}}", lst["ko"])
    write("privacy.html", privacy_page("Privacy Policy — dudulabs", body, ""))
    print("wrote", ", ".join(written))


if __name__ == "__main__":
    sys.exit(main())
