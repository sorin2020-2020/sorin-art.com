#!/usr/bin/env python3
"""Builds sorin-art.com from _build/content.py.

Usage (from the repository root):
    python3 _build/build.py [RAW_CARGO_IMAGE_DIR]

Images
- Every processed image is recorded in _build/images.json, so rebuilding never
  needs the original files again.
- To add new photos, drop them in _build/media/<project-slug>/ (git-ignored) and
  reference them in content.py as "media/<project-slug>/<file>". The first build
  resizes them into assets/img/ and records them in images.json.
"""
import glob
import datetime, html, json, os, shutil, sys
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # repository root = published site
sys.path.insert(0, HERE)
from content import ARTIST, GROUPS, GROUP_NOTES, PROJECTS, ABOUT, GUIDE_SETS, GUIDE_LINES, GUIDE_START, HANDS_ON  # noqa: E402
try:
    from content import JEWELLERY  # noqa: E402
except ImportError:
    JEWELLERY = None

RAW = sys.argv[1] if len(sys.argv) > 1 else None
MANIFEST = os.path.join(HERE, "images.json")
Image.MAX_IMAGE_PIXELS = None
e = html.escape
DOMAIN = "sorin-art.com"
BASE = f"https://{DOMAIN}/"
import hashlib
def _hash(*paths):
    h = hashlib.md5()
    for p in paths:
        h.update(open(os.path.join(HERE, "static", p), "rb").read())
    return h.hexdigest()[:8]
ASSET_V = _hash("css/style.css", "js/main.js", "js/consent.js")

# ---------------------------------------------------------------- images
manifest = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
raw_files = {f.split(".")[0][:8]: f for f in os.listdir(RAW)} if RAW and os.path.isdir(RAW) else {}
os.makedirs(os.path.join(OUT, "assets/img"), exist_ok=True)


def _next_name(slug):
    n = 1
    while os.path.exists(os.path.join(OUT, f"assets/img/{slug}-{n:02d}-l.jpg")):
        n += 1
    return f"{slug}-{n:02d}"


def img(key, slug, idx=None):
    """Return {l, m, lw, lh, mw, mh} for an image key, processing it if needed."""
    m = manifest.get(key)
    if m and os.path.exists(os.path.join(OUT, m["l"])):
        return m
    if key.startswith("media/"):
        src = os.path.join(HERE, key)
    elif key in raw_files:
        src = os.path.join(RAW, raw_files[key])
    else:
        raise SystemExit(f"Image '{key}' is not in images.json and no source file was found.")
    im = ImageOps.exif_transpose(Image.open(src))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (236, 237, 239))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    im = im.convert("RGB")
    name = f"{slug}-{idx:02d}" if idx else _next_name(slug)
    out = {}
    for k, edge, q in (("l", 1800, 80), ("m", 900, 76)):
        c = im.copy()
        c.thumbnail((edge, edge), Image.LANCZOS)
        p = f"assets/img/{name}-{k}.jpg"
        c.save(os.path.join(OUT, p), "JPEG", quality=q, optimize=True, progressive=True)
        out[k] = p
        out[k + "w"], out[k + "h"] = c.size
    manifest[key] = out
    return out


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


# ---------------------------------------------------------------- the working ant (link to the studio machine monitor)
ANT_LINK = """<div class="ant-track"><a class="ant" href="monitor.html" aria-label="Studio machine monitor" title="studio machine">
<svg viewBox="0 0 40 24" width="52" height="31" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round">
<g class="legs-a"><path d="M14 13 L10 20"/><path d="M20 13 L20 21"/><path d="M26 13 L30 20"/></g>
<g class="legs-b"><path d="M14 13 L9 18"/><path d="M20 13 L22 21"/><path d="M26 13 L31 18"/></g>
<path d="M33 8 Q36 3 39 4"/><path d="M33 8 Q34 2 37 1"/></g>
<g fill="currentColor"><ellipse cx="10" cy="12" rx="6" ry="4"/><ellipse cx="20" cy="12" rx="3.2" ry="2.6"/><circle cx="29" cy="10" r="3.4"/>
<rect class="crumb" x="25" y="3" width="5" height="3" rx="1"/></g></svg></a></div>
"""


# ---------------------------------------------------------------- the dancing plant (link to the board of the AI reviewers)
PLANT_LINK = """<a class="plant" href="{r}board.html" aria-label="Review board: what the AI visitors think of the guides" title="what do the AI visitors say?">
<svg viewBox="0 0 60 84" width="60" height="84" aria-hidden="true"><path d="M20 66 H40 L37 82 H23 Z" fill="currentColor"/>
<g class="p1"><path d="M30 67 C28 60 28 56 30 50" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
<path class="leaf" d="M29 58 C20 60 13 55 10 47 C20 46 27 50 29 58 Z" fill="currentColor"/>
<g class="p2"><path d="M30 50 C32 44 32 40 30 34" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
<path class="leaf" d="M31 43 C40 45 47 40 50 32 C40 31 33 35 31 43 Z" fill="currentColor"/>
<g class="p3"><path d="M30 34 C28 29 28 25 30 19" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
<path class="leaf" d="M29 28 C22 29 16 25 14 18 C22 17 28 21 29 28 Z" fill="currentColor"/>
<path d="M30 20 C24 14 25 7 30 2 C35 7 36 14 30 20 Z" fill="currentColor"/></g></g></g></svg></a>
"""

# ---------------------------------------------------------------- html helpers
# ---------------------------------------------------------------- Google Analytics (GA4) tag, first thing in every <head>
GA_ID = "G-TPZ19922R6"
GA_TAG = f"""<!-- Google tag (gtag.js), loaded only after cookie consent (see assets/js/consent.js) -->
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  window.loadGA = function () {{
    if (window.gaLoaded) return; window.gaLoaded = true;
    var s = document.createElement('script'); s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id={GA_ID}';
    document.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', '{GA_ID}');
  }};
  try {{ if (localStorage.getItem('sa-consent') === 'granted') window.loadGA(); }} catch (e) {{}}
</script>
"""

def page(title, body, depth=0, desc=None, cls="", path="", image=None, extra_head="", ant=False, plant=False):
    r = "../" * depth
    desc = desc or f"{ARTIST['name']}, {ARTIST['tagline'][0].lower()}{ARTIST['tagline'][1:]}"
    full = title if title == ARTIST["name"] else f"{title} | {ARTIST['name']}"
    return f"""<!doctype html>
<html lang="en">
<head>
{GA_TAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{BASE}{image or OG_DEFAULT}">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{BASE}{path}">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{r}assets/fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/css/style.css?v={ASSET_V}">
{extra_head}</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <a class="site-name" href="{r}index.html">{e(ARTIST['name'])}</a>
  <nav aria-label="Main">
    <a href="{r}index.html#work">Work</a>
    {f'<a href="{r}jewellery.html">Jewellery</a>' if JEWELLERY else ''}
    <a href="{r}about.html">About</a>
    <a href="#contact">Contact</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer" id="contact">
  <p class="footer-lead">Commissions, exhibitions and collaborations</p>
  <p class="footer-mail"><a href="{r}contact.html">Send a message</a></p>
  <ul class="footer-links">
    <li><a href="{e(ARTIST['instagram'])}" rel="noopener" target="_blank">Instagram</a></li>
    <li>{e(ARTIST['location'])}</li>
    <li>&copy; <span data-year>2026</span> {e(ARTIST['name'])}</li>
    <li><button type="button" data-consent-open>Cookie settings</button></li>
  </ul>
{PLANT_LINK.replace('{r}', r) if plant else ''}{ANT_LINK if ant else ''}</footer>
<script src="{r}assets/js/main.js?v={ASSET_V}" defer></script>
<script src="{r}assets/js/consent.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


def yt_thumb(vid):
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"


def last_update(p):
    return max((u["date"] for u in p.get("log", [])), default=None)


def cover_html(p, depth, sizes="(min-width: 1100px) 30vw, (min-width: 640px) 45vw, 92vw"):
    r = "../" * depth
    if p.get("template") == "thesis":
        return f'<img src="{r}assets/thesis/f001.jpg" alt="" loading="lazy" decoding="async" class="is-sketch">'
    if p.get("cover"):
        m = img_meta[p["cover"]]
        return (f'<img src="{r}{m["m"]}" srcset="{r}{m["m"]} {m["mw"]}w, {r}{m["l"]} {m["lw"]}w" '
                f'sizes="{sizes}" width="{m["mw"]}" height="{m["mh"]}" alt="" loading="lazy" decoding="async">')
    return f'<img src="{yt_thumb(p["video"][0])}" alt="" loading="lazy" decoding="async" data-remote>'


def meta_line(p):
    upd = last_update(p)
    if upd:
        return f"{p['medium']}, updated {nice_date(upd)}"
    return ", ".join(x for x in (p["medium"], p["year"]) if x)


def card(p, depth=0):
    r = "../" * depth
    cls = "card"
    if not p.get("cover") and p.get("video"):
        cls += " card--film"
    if p.get("template") == "thesis":
        cls += " card--sketch"
    return f"""<li class="{cls}">
  <a href="{r}work/{p['slug']}.html">
    <span class="card-media">{cover_html(p, depth)}</span>
    <span class="card-title">{e(p['title'])}</span>
    {f'<span class="card-line">{e(GUIDE_LINES[p["slug"]])}</span>' if p["slug"] in GUIDE_LINES else ''}<span class="card-meta">{e(meta_line(p))}</span>
  </a>
</li>"""


def body_html(blocks):
    out = []
    for kind, val in blocks:
        if kind == "p":
            out.append(f"<p>{e(val)}</p>")
        elif kind == "h":
            out.append(f"<h2>{e(val)}</h2>")
        elif kind == "ol":
            out.append("<ol>" + "".join(f"<li>{e(x)}</li>" for x in val) + "</ol>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{e(x)}</li>" for x in val) + "</ul>")
        elif kind == "quote":
            text, who = val
            out.append(f"<blockquote><p>{e(text)}</p><footer>{e(who)}</footer></blockquote>")
    return "\n".join(out)


def video_html(p, depth):
    vid, start = p["video"]
    r = "../" * depth
    poster = img_meta[p["cover"]]["l"] if p.get("cover") else None
    poster_img = (f'<img src="{r}{poster}" alt="" loading="lazy">' if poster
                  else f'<img src="{yt_thumb(vid).replace("hqdefault", "maxresdefault")}" alt="" data-remote>')
    watch = f"https://www.youtube.com/watch?v={vid}" + (f"&t={start}s" if start else "")
    return f"""<figure class="video">
  <button class="video-play" type="button" data-video="{vid}" data-start="{start}" aria-label="Play video: {e(p['title'])}">
    {poster_img}
    <span class="video-icon" aria-hidden="true"></span>
  </button>
  <figcaption><a href="{watch}" target="_blank" rel="noopener">Watch on YouTube</a></figcaption>
</figure>"""


def facts_html(p):
    facts = []
    if p.get("year"):
        facts.append(("Year", e(p["year"])))
    facts.append(("Medium", e(p["medium"])))
    facts += [(k, e(v)) for k, v in p.get("meta", [])]
    if p.get("links"):
        facts.append(("Links", "<br>".join(
            f'<a href="{e(u)}"{"" if u.startswith("../") else " target=\"_blank\" rel=\"noopener\""}>{e(t)}</a>'
            for t, u in p["links"])))
    return "\n".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)


def film_html(p):
    """A film that is kept on this site: a player, and a button to download it."""
    f = p["film"]; m = img_meta[f["poster"]]
    return f"""<figure class="lead lead--clip"><video src="../{f['src']}" poster="../{m['l']}" width="{m['lw']}" height="{m['lh']}" controls playsinline preload="none"></video></figure>
<p class="film-get"><a class="book-button" href="../{f['src']}" download>{e(f['download'])} <span aria-hidden="true">↓</span></a></p>
<p class="book-note">{e(f['note'])}{' <a href="../' + e(f['srt']) + '" download>Download the subtitles (SRT)</a>' if f.get('srt') else ''}</p>"""


def book_html(p):
    """The cover of a guide as one large link, with the button attached to it."""
    b = p["book"]; m = img_meta[b["cover"]]
    return f"""<div class="book">
  <a class="book-open" href="{e(b['pdf'])}">
    <span class="book-button">Open the guide <span aria-hidden="true">→</span></span>
    <img src="../{m['l']}" width="{m['lw']}" height="{m['lh']}" alt="Cover of the guide {e(p['title'])}" fetchpriority="high">
  </a>
  <p class="book-note">{e(b['note'])}</p>
  {'<p class="book-note"><a href="'+e(b['zip'])+'">'+e(b['zip_text'])+'</a></p>' if b.get('zip') else ''}
</div>"""


def gallery_html(p, keys, title="Images"):
    items = []
    for n, h in enumerate(keys, 1):
        m = img_meta[h]
        items.append(f'<li><a href="../{m["l"]}" data-lightbox data-w="{m["lw"]}" data-h="{m["lh"]}">'
                     f'<img src="../{m["m"]}" width="{m["mw"]}" height="{m["mh"]}" alt="{e(p["title"])}, image {n} of {len(keys)}" loading="lazy" decoding="async"></a></li>')
    return f"""<section class="gallery" aria-label="{e(title)}">
  <h2 class="gallery-title">{e(title)} <span>{len(keys)}</span></h2>
  <ul class="gallery-grid">
{chr(10).join(items)}
  </ul>
</section>"""


def log_html(p):
    entries = sorted(p.get("log", []), key=lambda u: u["date"], reverse=True)
    if not entries:
        return ""
    rows = []
    for u in entries:
        pics = ""
        if u.get("images"):
            pics = '<ul class="log-images">' + "".join(
                f'<li><a href="../{img_meta[k]["l"]}" data-lightbox><img src="../{img_meta[k]["m"]}" width="{img_meta[k]["mw"]}" height="{img_meta[k]["mh"]}" alt="{e(p["title"])}, {e(nice_date(u["date"]))}" loading="lazy" decoding="async"></a></li>'
                for k in u["images"]) + "</ul>"
        for c in u.get("clips", []):
            pm = img_meta[c["poster"]]
            pics += (f'<figure class="log-clip"><video src="../{c["src"]}" poster="../{pm["l"]}" width="{pm["lw"]}" height="{pm["lh"]}" '
                     f'muted loop playsinline preload="metadata" data-autoplay-clip controls></video>'
                     f'<figcaption>{e(c["caption"])}</figcaption></figure>')
        title = f'<h3>{e(u["title"])}</h3>' if u.get("title") else ""
        text = "".join(f"<p>{e(t)}</p>" for t in ([u["text"]] if isinstance(u.get("text"), str) else u.get("text", [])))
        rows.append(f"""<li class="log-entry">
  <time datetime="{u['date']}">{e(nice_date(u['date']))}</time>
  <div class="log-body">{title}{text}{pics}</div>
</li>""")
    return f"""<section class="log" aria-labelledby="log-title">
  <h2 id="log-title" class="gallery-title">Progress log <span>{len(entries)}</span></h2>
  <ol class="log-list">
{chr(10).join(rows)}
  </ol>
</section>"""


# ---------------------------------------------------------------- collect images
img_meta = {}
for p in PROJECTS:
    keys = list(dict.fromkeys(p.get("gallery", "").split()))
    for extra in (p.get("cover"), (p.get("book") or {}).get("cover"), p.get("lead"), (p.get("clip") or {}).get("poster"), (p.get("next_version") or {}).get("poster")):
        if extra and extra not in keys:
            keys.append(extra)
    for i, k in enumerate(keys, 1):
        img_meta[k] = img(k, p["slug"], i if len(k) == 8 else None)
    for u in p.get("log", []):
        for k in u.get("images", []):
            img_meta[k] = img(k, p["slug"])
        for c in u.get("clips", []):
            img_meta[c["poster"]] = img(c["poster"], p["slug"])
    p["_gallery"] = list(dict.fromkeys(p.get("gallery", "").split()))
portrait = img(ABOUT["portrait"], "portrait", 1)
if JEWELLERY:
    for pc in JEWELLERY["pieces"]:
        for k in pc["images"]:
            img_meta[k] = img(k, "jewellery-" + pc["date"])
    for k in JEWELLERY["hero"]:
        img_meta[k] = img(k, "jewellery")
feat = PROJECTS[0]
OG_DEFAULT = img_meta[feat["lead"]]["l"]

# ---------------------------------------------------------------- clean generated files
for f in ("index.html", "about.html", "404.html", "jewellery.html", "monitor.html", "board.html", "contact.html"):
    if os.path.exists(os.path.join(OUT, f)):
        os.remove(os.path.join(OUT, f))
shutil.rmtree(os.path.join(OUT, "work"), ignore_errors=True)
os.makedirs(os.path.join(OUT, "work"))
for sub in ("css", "js", "fonts"):
    shutil.rmtree(os.path.join(OUT, "assets", sub), ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "static", sub), os.path.join(OUT, "assets", sub))
shutil.copy(os.path.join(HERE, "static", "favicon.svg"), os.path.join(OUT, "assets", "favicon.svg"))

group_names = dict(GROUPS)
hands = [p for p in PROJECTS if p["slug"] in HANDS_ON]              # guides that are not public yet, see content.py
PUBLIC = [p for p in PROJECTS if p["slug"] not in HANDS_ON]
order = [p for g, _ in GROUPS for p in PUBLIC if p["group"] == g]

# the hidden shelf: sorin-art.com/guides/handson
HAND_DIR = "guides/handson"
NOINDEX = '<meta name="robots" content="noindex, nofollow">\n'
for f in glob.glob(os.path.join(OUT, HAND_DIR, "*.html")):
    os.remove(f)
os.makedirs(os.path.join(OUT, HAND_DIR, "files"), exist_ok=True)
for p in PROJECTS:                                                  # the PDFs and ZIPs move together with their guide
    for k in ("pdf", "zip"):
        if p.get("book", {}).get(k):
            n = os.path.basename(p["book"][k])
            a, b_ = os.path.join(OUT, "assets/docs", n), os.path.join(OUT, HAND_DIR, "files", n)
            if p in hands and os.path.exists(a):
                shutil.move(a, b_)
            if p not in hands and os.path.exists(b_):
                shutil.move(b_, a)


def to_hands(html):
    """Move a page that was written for /work/ one folder deeper, to /guides/handson/."""
    html = html.replace("../index.html#guides", "@SHELF@").replace("../assets/docs/", "@FILES@").replace("../board.html", "@BOARD@")
    html = html.replace("../", "../../")
    return html.replace("@SHELF@", "index.html").replace("@FILES@", "files/").replace("@BOARD@", "board.html")


# ---------------------------------------------------------------- thesis page
def thesis_audio(t):
    """Listen player: chapters and lengths come from _build/<audio>.json, the files are in assets/audio/thesis/."""
    if not t.get("audio"):
        return ""
    chapters = json.load(open(os.path.join(HERE, t["audio"]), encoding="utf-8"))
    first = "../assets/audio/thesis/00-male.mp3"
    mins = lambda s: f"{int(s) // 60}:{int(s) % 60:02d}"
    items = "\n".join(
        f'<li><button type="button" data-chapter="{i:02d}"><span>{e(c["title"])}</span>'
        f'<span class="pg" data-male="{mins(c["male"])}" data-female="{mins(c["female"])}">{mins(c["male"])}</span></button></li>'
        for i, c in enumerate(chapters))
    total = round(sum(c["male"] for c in chapters) / 60)
    return f"""  <section class="listen" aria-labelledby="listen" data-listen data-src="../assets/audio/thesis/{{c}}-{{v}}.mp3">
    <h2 id="listen">Listen to the thesis</h2>
    <p>The complete text of version two, about {total} minutes, read by a synthetic voice. Footnotes, figures and the bibliography are only in the PDF.</p>
    <div class="listen-voices" role="group" aria-label="Voice">
      <button type="button" data-voice="male" aria-pressed="true">Male voice</button>
      <button type="button" data-voice="female" aria-pressed="false">Female voice</button>
    </div>
    <p class="listen-now" aria-live="polite">{e(chapters[0]["title"])}</p>
    <audio controls preload="none" src="{first}"></audio>
    <ol class="toc listen-list">
{items}
    </ol>
  </section>
"""


def thesis_page(p, prev_p, next_p):
    t = p["thesis"]
    n = t["frames"]
    contents = "\n".join(f"<li><span>{e(c)}</span><span class=\"pg\">{pg}</span></li>" for c, pg in t["contents"])
    changed = "\n".join(f"<li><h3>{e(h)}</h3><p>{e(b)}</p></li>" for h, b in t["changed"])
    return f"""<article class="project thesis">
<div class="project-head">
  <p class="crumb"><a href="../index.html#{p['group']}">{e(group_names[p['group']])}</a></p>
  <h1>{e(p['title'])}</h1>
  <p class="thesis-version">{e(t['version_label'])}</p>
  <p class="standfirst">{e(p['summary'])}</p>
</div>
<div class="thesis-grid">
  <figure class="flipbook" data-flipbook data-frames="{n}" data-src="../assets/thesis/f{{n}}.jpg" data-scroll-scrub>
    <div class="flipbook-stage" tabindex="0" role="img" aria-label="Flipbook: a young man walking through the Amsterdam rain slowly turns into a machine. Use the left and right arrow keys to turn the pages.">
      <img src="../assets/thesis/f001.jpg" width="512" height="768" alt="" draggable="false">
      <span class="flipbook-corner" aria-hidden="true"></span>
    </div>
    <figcaption>
      <div class="flipbook-controls">
        <button type="button" class="flip-play" aria-pressed="false">Flip the pages</button>
        <input type="range" class="flip-range" min="1" max="{n}" value="1" aria-label="Page of the flipbook">
        <output class="flip-count">1 / {n}</output>
      </div>
      <p>{e(t['flip_caption'])}</p>
    </figcaption>
  </figure>
  <div class="prose thesis-text">
{body_html(p['body'])}
    <h2>Where I changed my mind</h2>
    <ul class="changed">
{changed}
    </ul>
    <blockquote class="pull"><p>{e(t['pull_quote'])}</p></blockquote>
    <p class="thesis-download">{'<a class="button" href="#listen">Listen to the thesis</a> ' if t.get('audio') else ''}<a class="button" href="../assets/thesis/{t['pdf']}" download>Download the thesis (PDF, {t['pdf_size']})</a></p>
  </div>
</div>
<div class="project-body thesis-after">
{thesis_audio(t)}  <section class="contents" aria-labelledby="toc">
    <h2 id="toc">Contents</h2>
    <ol class="toc">
{contents}
    </ol>
  </section>
  <dl class="facts">
{facts_html(p)}
  </dl>
</div>
<nav class="pager" aria-label="More work">
  <a class="pager-prev" href="{prev_p['slug']}.html"><span>Previous</span>{e(prev_p['title'])}</a>
  <a class="pager-next" href="{next_p['slug']}.html"><span>Next</span>{e(next_p['title'])}</a>
</nav>
</article>"""


HAND_NOTE = "I have not read this guide completely, and no expert has checked it. Please do not use it for real work with electricity, fire, chemicals, machines or things you eat."
# ---------------------------------------------------------------- project pages
for i, p in enumerate(order + hands):
    hidden = p in hands
    ring = hands if hidden else order
    i = ring.index(p)
    prev_p, next_p = ring[i - 1], ring[(i + 1) % len(ring)]
    if p.get("template") == "thesis":
        html_out = thesis_page(p, prev_p, next_p)
        ogimg = "assets/thesis/f001.jpg"
    else:
        parts = [f"""<article class="project">
<div class="project-head">
  <p class="crumb"><a href="../index.html#{p['group']}">{'Hands-on guides' if hidden else e(group_names[p['group']])}</a></p>
  <h1>{e(p['title'])}</h1>
  <p class="standfirst">{e(p['summary'])}</p>
</div>"""]
        if hidden:
            parts.append(f'<p class="group-note"><strong>Not public yet.</strong> {e(HAND_NOTE)}</p>')
        if p.get("clip"):
            c = p["clip"]; pm = img_meta[c["poster"]]
            parts.append(f'''<figure class="lead lead--clip"><video src="../{c['src']}" poster="../{pm['l']}" width="{pm['lw']}" height="{pm['lh']}" muted loop playsinline preload="metadata" data-autoplay-clip controls></video><figcaption>{e(c['caption'])}</figcaption></figure>''')
        elif p.get("video"):
            parts.append(video_html(p, 1))
        elif p.get("film"):
            parts.append(film_html(p))
        elif p.get("book"):
            parts.append(book_html(p))
        else:
            lead = p.get("lead") or p.get("cover")
            m = img_meta[lead]
            parts.append(f'<figure class="lead"><img src="../{m["l"]}" width="{m["lw"]}" height="{m["lh"]}" alt="{e(p["title"])}" fetchpriority="high"></figure>')
        parts.append(f"""<div class="project-body">
  <div class="prose">
{body_html(p['body'])}
  </div>
  <dl class="facts">
{facts_html(p)}
  </dl>
</div>""")
        if p.get("next_version"):
            nv = p["next_version"]; pm = img_meta[nv["poster"]]
            parts.append(f"""<section class="next-version" aria-labelledby="nv-{p['slug']}">
  <h2 id="nv-{p['slug']}" class="gallery-title">{e(nv['title'])} <span>{e(nv['status'])}</span></h2>
  <figure class="lead lead--clip"><video src="../{nv['clip']}" poster="../{pm['l']}" width="{pm['lw']}" height="{pm['lh']}" muted loop playsinline preload="metadata" data-autoplay-clip controls></video><figcaption>{e(nv['caption'])}</figcaption></figure>
  <div class="prose nv-text">{''.join(f'<p>{e(t)}</p>' for t in nv['text'])}</div>
</section>""")
        parts.append(log_html(p))
        gal = p["_gallery"] if not (p.get("video") and p.get("cover") is None) else []
        if gal:
            parts.append(gallery_html(p, gal, "A look inside" if p.get("book") else "Images"))
        if p.get("book"):
            parts.append(f'<p class="group-note group-note--after">{e(GROUP_NOTES["guides"])}</p>')
            parts.append(f'<p class="book-again"><a class="book-button" href="{e(p["book"]["pdf"])}">Open the whole guide <span aria-hidden="true">→</span></a></p>')
        parts.append(f"""<nav class="pager" aria-label="More work">
  <a class="pager-prev" href="{prev_p['slug']}.html"><span>Previous</span>{e(prev_p['title'])}</a>
  <a class="pager-next" href="{next_p['slug']}.html"><span>Next</span>{e(next_p['title'])}</a>
</nav>
</article>""")
        html_out = "\n".join(x for x in parts if x)
        ogimg = img_meta[p.get("cover") or feat["lead"]]["l"]
    where = HAND_DIR if hidden else "work"
    doc = page(p["title"], html_out, depth=1, desc=f"{p['title']}: {p['summary']}",
               cls="is-project" + (" is-thesis" if p.get("template") == "thesis" else ""),
               path=f"{where}/{p['slug']}.html", image=ogimg, plant=bool(p.get("book")), extra_head=NOINDEX if hidden else "")
    with open(os.path.join(OUT, where, p["slug"] + ".html"), "w") as f:
        f.write(to_hands(doc) if hidden else doc)

# ---------------------------------------------------------------- index
fm = img_meta[feat["lead"]]
thesis = next((p for p in PROJECTS if p.get("template") == "thesis"), None)
groups_html = []
for g, label in GROUPS:
    items = [p for p in PUBLIC if p["group"] == g]
    if g == "in-progress":
        items.sort(key=lambda p: last_update(p) or "", reverse=True)
    if not items:
        continue
    if g == "guides":
        by = {p["slug"]: p for p in items}
        start = " ".join(f'<span>{e(q)} <a href="work/{s}.html">{e(n)}</a></span>' for q, s, n in GUIDE_START)
        sets = "".join(f"""<h3 class="guide-set">{e(n)}</h3>
  <ul class="cards">
{chr(10).join(card(by[s]) for s in l if s in by)}
  </ul>
""" for n, l in GUIDE_SETS if any(s in by for s in l))
        groups_html.append(f"""<section class="group" id="guides" aria-labelledby="h-guides">
  <h2 id="h-guides">{e(label)} <span class="count">{len(items)}</span></h2><p class="group-note">{e(GROUP_NOTES[g])}</p>
  <p class="guide-start"><strong>Where to begin?</strong> {start}</p>
  {sets}</section>""")
        continue
    groups_html.append(f"""<section class="group" id="{g}" aria-labelledby="h-{g}">
  <h2 id="h-{g}">{e(label)} <span class="count">{len(items)}</span></h2>{f'<p class="group-note">{e(GROUP_NOTES[g])}</p>' if g in GROUP_NOTES else ''}
  <ul class="cards">
{chr(10).join(card(p) for p in items)}
  </ul>
</section>""")
jump = "\n".join(f'<li><a href="#{g}">{e(l)}</a></li>' for g, l in GROUPS if any(p["group"] == g for p in PUBLIC))
thesis_band = ""
if thesis:
    thesis_band = f"""<a class="thesis-band" href="work/{thesis['slug']}.html">
  <span class="thesis-band-flip" data-flipbook data-frames="{thesis['thesis']['frames']}" data-src="assets/thesis/f{{n}}.jpg" data-autoplay>
    <img src="assets/thesis/f001.jpg" width="512" height="768" alt="" loading="lazy">
  </span>
  <span class="thesis-band-text">
    <span class="feature-kicker">{e(thesis['thesis']['version_label'])}</span>
    <span class="thesis-band-title">{e(thesis['title'])}</span>
    <span class="feature-sum">{e(thesis['thesis']['band_text'])}</span>
    <span class="thesis-band-link">Read the introduction</span>
  </span>
</a>"""
jewel_band = ""
if JEWELLERY:
    latest = sorted(JEWELLERY["pieces"], key=lambda x: x["date"], reverse=True)[0]
    strip = "".join(f'<li><img src="{img_meta[k]["m"]}" width="{img_meta[k]["mw"]}" height="{img_meta[k]["mh"]}" alt="" loading="lazy" decoding="async"></li>' for k in (JEWELLERY.get("strip") or latest["images"])[:5])
    jewel_band = f"""<a class="jewel-band" href="jewellery.html">
  <span class="jewel-band-text">
    <span class="feature-kicker">New every week</span>
    <span class="thesis-band-title">{e(JEWELLERY['title'])}</span>
    <span class="feature-sum">{e(JEWELLERY['standfirst'])}</span>
    <span class="thesis-band-link">See the pieces</span>
  </span>
  <ul class="jewel-strip" aria-hidden="true">{strip}</ul>
</a>"""
index_body = f"""<section class="hero">
  <h1 class="wordmark"><span>Sorin</span> <span>Angeleanu</span></h1>
  <div class="hero-foot">
    <p class="tagline">{e(ARTIST['tagline'])}</p>
    <p class="hero-aside">Based in {e(ARTIST['location'])}.<br>Graduated from the Royal Academy of Art, The Hague, 2024.</p>
  </div>
</section>
<a class="feature" href="work/{feat['slug']}.html">
  <span class="feature-media"><img src="{fm['l']}" width="{fm['lw']}" height="{fm['lh']}" alt="{e(feat['title'])}: a visitor's hand on the glowing membrane of the installation" fetchpriority="high"></span>
  <span class="feature-text">
    <span class="feature-kicker">Graduation work</span>
    <span class="feature-title">{e(feat['title'])}</span>
    <span class="feature-sum">{e(feat['summary'])}</span>
  </span>
</a>
{thesis_band}
{jewel_band}
<div class="work" id="work">
  <nav class="jump" aria-label="Work categories"><ul>{jump}</ul></nav>
{chr(10).join(groups_html)}
</div>"""
with open(os.path.join(OUT, "index.html"), "w") as f:
    f.write(page(ARTIST["name"], index_body, cls="is-home", path="", ant=True, plant=True))

# ---------------------------------------------------------------- jewellery
if JEWELLERY:
    J = JEWELLERY
    hero = "".join(f'<li><a href="{img_meta[k]["l"]}" data-lightbox><img src="{img_meta[k]["l"]}" width="{img_meta[k]["lw"]}" height="{img_meta[k]["lh"]}" alt="" decoding="async"></a></li>' for k in J["hero"])
    mats = "\n".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in J["materials"])
    pieces = []
    for pc in sorted(J["pieces"], key=lambda x: x["date"], reverse=True):
        pics = "".join(
            f'<li><a href="{img_meta[k]["l"]}" data-lightbox><img src="{img_meta[k]["m"]}" width="{img_meta[k]["mw"]}" height="{img_meta[k]["mh"]}" alt="{e(pc["title"])}, photo {i} of {len(pc["images"])}" loading="lazy" decoding="async"></a></li>'
            for i, k in enumerate(pc["images"], 1))
        mat = f'<p class="piece-materials">{e(pc["materials"])}</p>' if pc.get("materials") else ""
        pieces.append(f"""<article class="piece" id="piece-{pc['date']}">
  <header class="piece-head">
    <time datetime="{pc['date']}">{e(nice_date(pc['date']))}</time>
    <h3>{e(pc['title'])}</h3>
    <p>{e(pc['text'])}</p>{mat}
  </header>
  <ul class="gallery-grid">{pics}</ul>
</article>""")
    jbody = f"""<article class="jewellery">
<div class="project-head">
  <h1>{e(J['title'])}</h1>
  <p class="standfirst">{e(J['standfirst'])}</p>
</div>
<ul class="jewel-hero">{hero}</ul>
<div class="project-body">
  <div class="prose">{''.join(f'<p>{e(t)}</p>' for t in J['intro'])}
    <p><a class="button" href="contact.html?about=Technopunk%20jewellery">Ask about a piece</a></p>
  </div>
  <dl class="facts">{mats}</dl>
</div>
<section class="pieces" aria-labelledby="pieces-h">
  <h2 id="pieces-h" class="gallery-title">The pieces <span>{len(J['pieces'])}</span></h2>
  {''.join(pieces)}
</section>
</article>"""
    with open(os.path.join(OUT, "jewellery.html"), "w") as f:
        f.write(page(J["title"], jbody, desc=f"{J['title']} by {ARTIST['name']}: {J['standfirst']}",
                     cls="is-jewellery", path="jewellery.html", image=img_meta[J["hero"][0]]["l"]))

# ---------------------------------------------------------------- contact
if not ARTIST.get("form_key"):
    print("WARNING: ARTIST['form_key'] is empty, so the contact form cannot send. Do not publish.")
contact_body = f"""<article class="contact">
<div class="project-head">
  <h1>Send a message</h1>
  <p class="standfirst">For commissions, exhibitions, a piece of jewellery, or a question about a guide or a video.</p>
</div>
<form class="contact-form" id="contact-form" action="https://api.web3forms.com/submit" method="POST">
  <input type="hidden" name="access_key" value="{e(ARTIST.get('form_key', ''))}">
  <input type="hidden" name="subject" value="Message from sorin-art.com">
  <input type="hidden" name="from_name" value="sorin-art.com">
  <input type="checkbox" name="botcheck" class="contact-trap" tabindex="-1" autocomplete="off" aria-hidden="true">
  <label for="c-name">Your name</label>
  <input id="c-name" name="name" type="text" autocomplete="name" maxlength="100" required>
  <label for="c-email">Your email address</label>
  <input id="c-email" name="email" type="email" autocomplete="email" maxlength="200" required>
  <label for="c-message">Your message</label>
  <textarea id="c-message" name="message" rows="8" maxlength="4000" required></textarea>
  <button class="book-button" type="submit"><span data-label>Send</span> <span aria-hidden="true">→</span></button>
  <p class="contact-status" role="status" aria-live="polite"></p>
  <p class="contact-note">Your name, email address and message are sent to me by email through Web3Forms, and are used only to answer you. <a href="https://web3forms.com/privacy" rel="noopener" target="_blank">Privacy policy of Web3Forms</a></p>
</form>
</article>"""
with open(os.path.join(OUT, "contact.html"), "w") as f:
    f.write(page("Send a message", contact_body, desc=f"Send a message to {ARTIST['name']}.", cls="is-contact", path="contact.html"))

# ---------------------------------------------------------------- about
rows = lambda lst: "\n".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in lst)
about_body = f"""<article class="about">
  <h1>About</h1>
  <div class="about-grid">
    <figure class="portrait"><img src="{portrait['l']}" width="{portrait['lw']}" height="{portrait['lh']}" alt="Portrait of {e(ARTIST['name'])}"></figure>
    <div class="prose about-statement">
      {''.join(f'<p>{e(s)}</p>' for s in ABOUT['statement'])}
    </div>
  </div>
  <section class="cv">
    <h2>Selected work and experience</h2>
    <dl class="cv-list">{rows(ABOUT['selected'])}</dl>
    <h2>Education</h2>
    <dl class="cv-list">{rows(ABOUT['education'])}</dl>
    <h2>Skills and tools</h2>
    <dl class="cv-list cv-list--wide">{rows(ABOUT['skills'])}</dl>
  </section>
</article>"""
with open(os.path.join(OUT, "about.html"), "w") as f:
    f.write(page("About", about_body, desc=f"About {ARTIST['name']}, interactive media artist based in {ARTIST['location']}.",
                 cls="is-about", path="about.html", image=portrait["l"]))


# ---------------------------------------------------------------- review board (reached only through the dancing plant)
REV = json.load(open(os.path.join(HERE, "reviews.json")))
rev_titles = {p["slug"]: p["title"] for p in PROJECTS if p.get("book")}
rev_leaf = '<svg viewBox="0 0 12 12" width="13" height="13"><path d="M1 11 C0 4 5 1 11 1 C11 7 8 12 1 11 Z"/></svg>'
def rev_card(v, public):
    leaves = "".join(f'<span class="{"on" if i < v["stars"] else "off"}">{rev_leaf}</span>' for i in range(5))
    links = ", ".join(f'<a href="{"work/" + g if public else g if g in HANDS_ON else "../../work/" + g}.html">{e(rev_titles[g])}</a>' for g in v["guides"])
    return f"""<li class="note" data-guides="{' '.join(v['guides'])}">
  <h3>{e(v['who'])}</h3>
  <p class="note-leaves" role="img" aria-label="{v['stars']} of 5 leaves">{leaves}</p>
  <p class="note-text">{e(v['opinion'])}</p>
  <p class="note-wish"><span>Wish</span> {e(v['wish'])}</p>
  {f'<p class="note-done"><span>Repaired</span> {e(v["done"])}</p>' if v.get("done") else ''}<p class="note-guides">{links}</p>
</li>"""
def board(public):
    """public=True: only the opinions that are entirely about visible guides. False: all of them, for the hidden shelf."""
    notes = [v for v in REV["notes"] if not public or not set(v["guides"]) & set(HANDS_ON)]
    T = REV["public"] if public else REV
    seen = {g for v in notes for g in v["guides"]}
    rev_opts = "".join(f'<option value="{s}">{e(n)}</option>' for s, n in rev_titles.items() if s in seen)
    return f"""<section class="board">
  <h1>The review board</h1>
  <p class="board-warn"><strong>These visitors do not exist.</strong> {e(T['warning'])}</p>
  <div class="prose">{''.join(f'<p>{e(t)}</p>' for t in T['intro'])}</div>
  <h2 class="gallery-title">What they changed</h2>
  <ul class="board-fixes">{''.join(f'<li>{e(t)}</li>' for t in T['changed'])}</ul>
  <div class="board-bar"><h2 class="gallery-title">Opinions <span id="b-count">{len(notes)}</span></h2>
  <label>About <select id="b-pick"><option value="">all guides</option>{rev_opts}</select></label></div>
  <ul class="notes" id="b-notes">
{chr(10).join(rev_card(v, public) for v in notes)}
  </ul>
  <p class="board-back"><a href="{"index.html#guides" if public else "index.html"}">Back to the guides</a></p>
</section>
<script>
(function () {{
  var s = document.getElementById('b-pick'), c = document.getElementById('b-count'), n = document.querySelectorAll('#b-notes .note');
  s.addEventListener('change', function () {{
    var k = 0;
    n.forEach(function (x) {{ var ok = !s.value || x.dataset.guides.split(' ').indexOf(s.value) > -1; x.hidden = !ok; if (ok) k++; }});
    c.textContent = k;
  }});
}})();
</script>"""
with open(os.path.join(OUT, "board.html"), "w") as f:
    f.write(page("Review board", board(True), desc="Opinions about the guides, written by AI agents.", cls="is-board", path="board.html",
                 extra_head='<meta name="robots" content="noindex">\n'))
with open(os.path.join(OUT, HAND_DIR, "board.html"), "w") as f:
    f.write(page("Review board", board(False), depth=2, desc="Fifty opinions about the guides, written by AI agents.", cls="is-board",
                 path=f"{HAND_DIR}/board.html", extra_head=NOINDEX))

# ---------------------------------------------------------------- the hidden shelf (no page links to it)
hand_by = {p["slug"]: p for p in hands}
shelf = "".join(f"""<h2 class="guide-set">{e(n)}</h2>
  <ul class="cards">
{chr(10).join(card(hand_by[s]) for s in l if s in hand_by)}
  </ul>
""" for n, l in GUIDE_SETS if any(s in hand_by for s in l))
shelf = shelf.replace('href="work/', 'href="').replace("assets/", "../../assets/")
with open(os.path.join(OUT, HAND_DIR, "index.html"), "w") as f:
    f.write(page("Hands-on guides", f"""<section class="group" id="guides"><h1 style="margin:0 0 18px">Hands-on guides</h1>
  <p class="group-note"><strong>Not public yet.</strong> {e(HAND_NOTE.replace("this guide", "these guides").replace("checked it", "checked them").replace("use it", "use them"))}</p>
  {shelf}<p class="board-back"><a href="board.html">What fifty AI visitors think of the guides</a></p></section>""", depth=2,
                 path=f"{HAND_DIR}/", extra_head=NOINDEX))

# ---------------------------------------------------------------- studio machine monitor (reached only through the ant in the home footer)
GIST_ID = "2c0137b06cd1d59b5ce603fed916861e"   # set after the PC monitor has made its gist (Documents\\TremorGlove_Project\\cnc_monitor\\gist_id.txt)
mon_body = """<section class="monitor" aria-live="polite">
  <h1>Studio machine</h1>
  <p class="mon-lead">The CNC in the studio, as it reports itself. Updates about once a minute.</p>
  <p><span class="mon-state" id="m-state" data-s="OFFLINE">waiting</span></p>
  <dl class="mon-grid">
    <div><dt>Job</dt><dd id="m-file">-</dd></div>
    <div><dt>Progress</dt><dd id="m-prog">-</dd></div>
    <div><dt>Time elapsed / left</dt><dd id="m-time">-</dd></div>
    <div><dt>Work position (mm)</dt><dd id="m-work">-</dd></div>
    <div><dt>Machine position (mm)</dt><dd id="m-mach">-</dd></div>
    <div><dt>Last report</dt><dd id="m-upd">-</dd></div>
  </dl>
  <div class="mon-bar"><span id="m-bar"></span></div>
  <h2 class="mon-h">Recent events</h2>
  <ul class="mon-events" id="m-events"></ul>
  <p class="mon-note" id="m-note"></p>
</section>
<script>
(function () {
  var GIST = (new URLSearchParams(location.search).get("g")) || "%GIST%";
  var $ = function (id) { return document.getElementById(id); };
  function pos(c) { return c ? "X " + c.x.toFixed(2) + "   Y " + c.y.toFixed(2) + "   Z " + c.z.toFixed(2) : "-"; }
  function ago(t) { var s = Math.round((Date.now() - new Date(t)) / 1000); return s < 90 ? s + " s ago" : Math.round(s / 60) + " min ago"; }
  function show(d) {
    var stale = (Date.now() - new Date(d.updated)) > 5 * 60 * 1000;
    var st = stale ? "OFFLINE" : (d.state || "UNKNOWN");
    $("m-state").textContent = stale ? "offline" : st.toLowerCase();
    $("m-state").setAttribute("data-s", st);
    $("m-file").textContent = d.file || "-";
    $("m-prog").textContent = d.rows ? d.done + " / " + d.rows + " lines (" + d.percent + " %)" : "-";
    $("m-bar").style.width = (d.rows ? d.percent : 0) + "%";
    $("m-time").textContent = d.elapsed ? d.elapsed + " / " + d.remaining : "-";
    $("m-work").textContent = pos(d.work);
    $("m-mach").textContent = pos(d.machine);
    $("m-upd").textContent = new Date(d.updated).toLocaleString() + " (" + ago(d.updated) + ")";
    var ul = $("m-events"); ul.innerHTML = "";
    (d.events || []).slice().reverse().forEach(function (ev) {
      var li = document.createElement("li"), tm = document.createElement("time"), sp = document.createElement("span");
      tm.textContent = new Date(ev.t).toLocaleString(); sp.textContent = ev.text;
      li.appendChild(tm); li.appendChild(sp); ul.appendChild(li);
    });
    $("m-note").textContent = stale ? "No report for more than 5 minutes: the studio computer is off, asleep, or the monitor is not running." : "";
  }
  function load() {
    if (!GIST || GIST.charAt(0) === "%") { $("m-note").textContent = "The monitor is not connected yet."; return; }
    fetch("https://api.github.com/gists/" + GIST, { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (g) { show(JSON.parse(g.files["cnc_status.json"].content)); })
      .catch(function () { $("m-note").textContent = "Could not reach the status feed right now; trying again in a minute."; });
  }
  load(); setInterval(load, 75000);
})();
</script>""".replace("%GIST%", GIST_ID)
with open(os.path.join(OUT, "monitor.html"), "w") as f:
    f.write(page("Studio machine", mon_body, desc="Live status of the CNC machine in the studio.", cls="is-monitor",
                 path="monitor.html", extra_head="<meta name=\"robots\" content=\"noindex\">\n"))

# ---------------------------------------------------------------- 404
nf = """<section class="notfound"><h1>Page not found</h1><p>The page may have moved when the site was rebuilt.</p><p><a href="/index.html">Go to all work</a></p></section>"""
with open(os.path.join(OUT, "404.html"), "w") as f:
    f.write(page("Page not found", nf, path="404.html", extra_head="<meta name=\"robots\" content=\"noindex\">\n").replace('href="jewellery.html"', 'href="/jewellery.html"').replace('href="contact.html"', 'href="/contact.html"').replace('href="assets/', 'href="/assets/').replace('src="assets/', 'src="/assets/')
            .replace('href="index.html', 'href="/index.html').replace('href="about.html', 'href="/about.html'))

# ---------------------------------------------------------------- domain, seo, housekeeping
open(os.path.join(OUT, "CNAME"), "w").write(DOMAIN + "\n")
open(os.path.join(OUT, ".nojekyll"), "w").close()
shutil.copy(os.path.join(HERE, "static", "README.md"), os.path.join(OUT, "README.md"))
urls = ["", "about.html"] + (["jewellery.html"] if JEWELLERY else []) + [f"work/{p['slug']}.html" for p in order]
open(os.path.join(OUT, "sitemap.xml"), "w").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{BASE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
json.dump(manifest, open(MANIFEST, "w"), indent=1, sort_keys=True)
print("built", len(order), "pages,", len(manifest), "images in manifest")
