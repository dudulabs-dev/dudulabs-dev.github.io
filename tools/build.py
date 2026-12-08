#!/usr/bin/env python3
"""Builds the whole site from data/. No dependencies (Python 3.9+ standard library).

    python3 tools/build.py          # writes index.html, privacy.html, <slug>/index.html, <slug>/privacy.html

Sources
  data/apps.json                  every app on the site (order = home page order). One entry per app.
  data/apps/<slug>/page.json      detail page content: bands (themes) and FAQ
  data/apps/<slug>/privacy.html   privacy policy body (EN, <hr>, KO)
  data/site/privacy.html          studio privacy policy body; {{APP_POLICIES_EN/KO}} is filled from apps.json
  data/apps/_template/            copy this folder to start a new app

RULES (see DESIGN.md)
- Only list what is LIVE on the App Store on detail pages. Check first:
    curl -s "https://itunes.apple.com/lookup?id=<appstore_id>&country=kr"
- No location / residence wording. No emoji in site copy.
- URLs are /<slug>/ and /<slug>/privacy.html. Never rename a slug that is already on the App Store
  (support and privacy URLs are registered there).
"""
import datetime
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
CORE_BANDS = 3   # detail page: this many bands are shown in full, the rest fold into "More features"
FAQ_OPEN = 5     # detail page: this many questions are listed, the rest fold into "More questions"
HERO_LINES = 3   # home hero: at most this many lines


def phone_pair(img_en, img_ko, alt, cls="phone"):
    return (f'<div class="{cls}"><img lang="en" src="{img_en}" alt="{attr(alt["en"])}" loading="lazy" decoding="async">'
            f'<img lang="ko" src="{img_ko}" alt="{attr(alt["ko"])}" loading="lazy" decoding="async"></div>')


# ---------------------------------------------------------------- home
def days_until(spec):
    """Build-time fallback for the number home.js keeps current. "12-25" = next occurrence, "2027-03-01" = fixed."""
    t = datetime.date.today()
    p = [int(x) for x in spec.split("-")]
    if len(p) == 3:
        return (datetime.date(*p) - t).days
    d = datetime.date(t.year, p[0], p[1])
    if d < t:
        d = datetime.date(t.year + 1, p[0], p[1])
    return (d - t).days


def fill_line(text):
    """{days:12-25} -> a number of days the browser keeps current (assets/home.js)."""
    out = esc(text)
    while "{days:" in out:
        i = out.index("{days:")
        j = out.index("}", i)
        spec = out[i + 6:j]
        out = out[:i] + f'<span class="js-days" data-days="{spec}">{days_until(spec)}</span>' + out[j + 1:]
    return out


def hero(apps):
    """What the apps remember for me, one line each. Each line links to its app below."""
    # A line left empty in one language (e.g. a Korean-only app) is shown only in the other.
    lines = ""
    for l in ("en", "ko"):
        picks = [a for a in apps if a.get("hero_line", {}).get(l) and a.get("status", "live") == "live"][:HERO_LINES]
        lines += "".join(
            f'<li lang="{l}"><a href="#app-{a["slug"]}"><span class="say">{fill_line(a["hero_line"][l])}</span>'
            f'<span class="who">{esc(a["name"][l])}</span></a></li>' for a in picks)
    return f"""<section class="hero">
<div class="hero-in">
<ul class="lines">{lines}</ul>
<p class="hero-sub">{T("Small iPhone apps that remember these for you. Made, and used every day, by one person.", "이런 걸 대신 기억해 주는 아이폰 앱을 혼자 만들고, 매일 씁니다.")}</p>
</div>
</section>
"""


def featured_section(app):
    hs = app["hero_shot"]
    return f"""<section class="feat" id="app-{app["slug"]}">
<div class="feat-in">
<div class="feat-copy reveal">
<h2>{T(app["name"])}</h2>
<p class="why">{T(app["why"])}</p>
<p class="tag">{T(app["tagline"])}</p>
{get_links(app, "")}
</div>
<div class="feat-pic">{phone_pair(f'assets/features/{hs["name"]}-en.webp', f'assets/features/{hs["name"]}-ko.webp', hs["alt"])}</div>
</div>
</section>
"""


def card(app):
    """Every other app: the same card. Whole card links to the app page; status is one small word."""
    s = app.get("status", "live")
    sh = app["shot"]
    href = f'{app["slug"]}/' if app.get("detail", True) else store_url(app)
    status = f'<span class="state">{T(*STATUS_WORD[s])}</span>' if s in STATUS_WORD else ""
    return (f'<li class="card reveal" id="app-{app["slug"]}"><a href="{href}">'
            f'<span class="card-shot">{phone_pair(sh["en"], sh["ko"], {"en": "", "ko": ""}, "mini")}</span>'
            f'<span class="card-body"><span class="card-name">{T(app["name"])}{status}</span>'
            f'<span class="card-why">{T(app["why"])}</span>'
            f'<span class="card-more">{T("Learn more", "자세히 보기")}</span></span></a></li>')


def home(apps):
    featured = next((a for a in apps if a.get("featured")), apps[0])
    others = [a for a in apps if a is not featured]
    grid = ""
    if others:
        grid = (f'<section class="shelf"><div class="shelf-in">\n<h2>{T("More apps", "다른 앱")}</h2>\n'
                f'<ul class="cards">\n' + "\n".join(card(a) for a in others) + '\n</ul>\n</div></section>\n')
    maker = (f'<section class="maker"><p>{T("Something annoying in one of the apps? Tell me, I read every email.", "쓰다가 불편한 점이 있으면 알려 주세요. 메일은 전부 읽어요.")} '
             f'<a href="mailto:{EMAIL}">{EMAIL}</a></p></section>\n')
    names = ", ".join(a["name"]["en"] for a in apps)
    return (head("dudulabs", f"iPhone apps by one indie developer: {names}.", "", '\n<link rel="stylesheet" href="assets/home.css">')
            + '<body class="home">\n' + nav("") + "<main>\n" + hero(apps)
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
    hs = app["hero_shot"]
    s = app.get("status", "live")
    links = ""
    if s == "live":
        links += f'<a class="store" href="{store_url(app)}">{T("Download on the App Store", "App Store에서 받기")}</a>'
    elif s == "beta" and app.get("testflight_url"):
        links += f'<a class="store" href="{attr(app["testflight_url"])}">{T("Join the TestFlight beta", "TestFlight 베타 참여")}</a>'
    links += f'<a class="more" href="#support">{T("Support", "문의하기")}</a>'
    if s == "soon":
        links += f'<span class="soon">{T("Coming soon", "출시 예정")}</span>'
    return (f'<section class="dhero"><div class="wrap">'
            f'<div class="copy"><h1>{T(app["name"])}</h1><p class="why">{T(app["why"])}</p>'
            f'<p class="tag">{T(app["tagline"])}</p><div class="links">{links}</div></div>'
            f'<div class="pic">'
            f'<img lang="en" src="../assets/features/{hs["name"]}-en.webp" width="560" height="1216" alt="{attr(hs["alt"]["en"])}">'
            f'<img lang="ko" src="../assets/features/{hs["name"]}-ko.webp" width="560" height="1216" alt="{attr(hs["alt"]["ko"])}">'
            f'</div></div></section>\n')


def band(b, idx, flip=False):
    cls = "band" + (" parch" if idx % 2 else "") + (" pics" if b.get("img") else " noimg") + (" flip" if b.get("img") and flip else "")
    items = "".join(f'<div><dt>{T(i["title"])}</dt><dd>{T(i["text"])}</dd></div>' for i in b["items"])
    copy = f'<div class="copy"><h2>{T(b["title"])}</h2><p class="lead">{T(b["lead"])}</p><dl>{items}</dl></div>'
    pic = f'<div class="pic">{img_pair(b["img"])}</div>' if b.get("img") else ""
    return f'<section class="{cls}" id="{b["id"]}"><div class="wrap">{copy}{pic}</div></section>\n'


def section(idx, sid, title, body):
    return (f'<section class="band noimg small{" parch" if idx % 2 else ""}" id="{sid}"><div class="wrap">'
            f'<h2>{title}</h2><div class="fold">{body}</div></div></section>\n')


def more_features(bands):
    """Bands after the core ones: one line each (title + lead), the items open on tap. No screenshots."""
    out = ""
    for b in bands:
        items = "".join(f'<li><b>{T(i["title"])}</b> {T(i["text"])}</li>' for i in b["items"])
        out += (f'<details id="{b["id"]}"><summary><span>{T(b["title"])}<small>{T(b["lead"])}</small></span></summary>'
                f'<ul class="items">{items}</ul></details>')
    return out


def releases_fold(app):
    rs = app.get("releases", [])
    if not rs:
        return ""
    last = rs[0]
    rows = "".join(
        f'<li><span class="v">{esc(r["version"])}</span><span class="t">{T(r["en"], r["ko"])}</span><time>{fmt_date(r["date"])}</time></li>'
        for r in rs)
    return (f'<details class="rel"><summary><span>{T("Version history", "업데이트 기록")}'
            f'<small>{T("Latest", "최신")} {esc(last["version"])} · {fmt_date(last["date"])}</small></span></summary>'
            f'<ol>{rows}</ol></details>')


def faq_list(items):
    q = lambda f: f'<details><summary>{T(f["q"])}</summary><p>{T(f["a"])}</p></details>'
    out = "".join(q(f) for f in items[:FAQ_OPEN])
    rest = items[FAQ_OPEN:]
    if rest:
        n = len(rest)
        out += (f'<details class="more-q"><summary>{T(f"{n} more questions", f"질문 {n}개 더 보기")}</summary>'
                + "".join(q(f) for f in rest) + '</details>')
    return out


def support(idx, app):
    subj = app["name"]["en"].replace(" ", "%20") + "%20support"
    return (f'<section class="band noimg small support{" parch" if idx % 2 else ""}" id="support"><div class="wrap"><h2>{T("Support", "문의")}</h2>'
            f'<p>{T("Something not working? Email me with your iPhone model and iOS version.", "문제가 있으면 아이폰 모델과 iOS 버전을 같이 적어 메일 주세요.")}</p>'
            f'<p class="links left"><a href="mailto:{EMAIL}?subject={subj}">{EMAIL}</a>'
            f'<a class="more" href="privacy.html">{T("Privacy Policy", "개인정보처리방침")}</a></p></div></section>\n')


def detail(app):
    page = json.loads((DATA / "apps" / app["slug"] / "page.json").read_text(encoding="utf-8"))
    out = head(f'{app["name"]["en"]} — dudulabs', app["tagline"]["en"], "../") + '<body class="detail">\n' + nav("../") + "<main>\n" + detail_hero(app)
    bands = page.get("bands", [])
    core, rest = bands[:CORE_BANDS], bands[CORE_BANDS:]
    n_img = 0
    idx = 0  # hero is parchment, so the first band (even index) is canvas
    for b in core:
        out += band(b, idx, flip=bool(b.get("img")) and n_img % 2 == 1)
        n_img += 1 if b.get("img") else 0
        idx += 1
    folds = more_features(rest) + releases_fold(app)
    if folds:
        out += section(idx, "more", T("More features", "기능 더 보기") if rest else T("Updates", "업데이트"), folds)
        idx += 1
    if page.get("faq"):
        out += section(idx, "faq", T("Questions", "자주 묻는 질문"), faq_list(page["faq"]))
        idx += 1
    out += support(idx, app)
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
