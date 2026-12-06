#!/usr/bin/env python3
"""Build the FlyBoston site.

Each file in _src/pages/ is one page: a few "key: value" header lines, a line with ---,
then the page body in HTML. This script wraps every page in the shared header and footer
and writes it to the repo root (index.html, real-estate/index.html, ...), plus sitemap.xml.

Shortcodes you can use in page bodies:
  [[img name|alt text]]            responsive photo from assets/img/<name>-800/1600.webp
  [[img name|alt text|eager]]      same, loaded immediately (use for the first photo on a page)
  [[gallery name|caption; name|caption; ...]]   grid of photos that open full size
  [[quote-form]]                   the quote request form
  [[cta]]                          the "Get a quote" band

Run:  python3 _src/build.py
"""
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
SITE = "https://flybostondrones.com"
PHONE = "(857) 245-5718"
PHONE_TEL = "+18572455718"
EMAIL = "contact@flybostondrones.com"
FORM_KEY = "1ebe8062-fb91-440e-bb55-5a2da17f30f4"  # Web3Forms public access key (safe to publish)
SIZES = json.loads((SRC / "image_sizes.json").read_text())

NAV = [
    ("/real-estate/", "Real Estate"),
    ("/construction/", "Construction"),
    ("/inspections/", "Roof &amp; Solar"),
    ("/portfolio/", "Portfolio"),
]

LOGO = (
    '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#306c8f"/>'
    '<g fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round">'
    '<path d="M11 11l10 10M21 11L11 21"/><circle cx="9" cy="9" r="3.2"/><circle cx="23" cy="9" r="3.2"/>'
    '<circle cx="9" cy="23" r="3.2"/><circle cx="23" cy="23" r="3.2"/></g>'
    '<rect x="13.5" y="13.5" width="5" height="5" rx="1.2" fill="#fff"/></svg>'
)


def dims(name, w):
    ow, oh = SIZES[name]
    w = min(w, ow)
    return w, round(oh * w / ow)


def img(name, alt, eager=False, cls=""):
    w, h = dims(name, 1600)
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    return (
        f'<img src="/assets/img/{name}-800.webp" srcset="/assets/img/{name}-800.webp 800w, '
        f'/assets/img/{name}-1600.webp 1600w" sizes="(max-width: 900px) 100vw, 50vw" '
        f'width="{w}" height="{h}" alt="{html.escape(alt)}" {loading} decoding="async"{c}>'
    )


def gallery(spec, tall=False):
    items = []
    for part in spec.split(";"):
        name, cap = [s.strip() for s in part.split("|", 1)]
        w, h = dims(name, 800)
        items.append(
            f'<figure style="margin:0"><a href="/assets/img/{name}-1600.webp" data-caption="{html.escape(cap)}">'
            f'<img src="/assets/img/{name}-800.webp" width="{w}" height="{h}" alt="{html.escape(cap)}" loading="lazy" decoding="async">'
            f"<figcaption>{html.escape(cap)}</figcaption></a></figure>"
        )
    cls = "gallery tall" if tall else "gallery"
    return f'<div class="{cls}">' + "".join(items) + "</div>"


QUOTE_FORM = f"""
<form id="quote-form" action="https://api.web3forms.com/submit" method="POST">
  <input type="hidden" name="access_key" value="{FORM_KEY}">
  <input type="hidden" name="subject" value="New FlyBoston quote request">
  <input type="hidden" name="from_name" value="flybostondrones.com">
  <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off">
  <div class="form-grid">
    <div><label for="f-name">Name</label><input id="f-name" name="name" autocomplete="name" required></div>
    <div><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
    <div><label for="f-phone">Phone <span class="optional">(optional)</span></label><input id="f-phone" name="phone" type="tel" autocomplete="tel"></div>
    <div><label for="f-type">What do you need?</label>
      <select id="f-type" name="project_type">
        <option>Real estate listing photos or video</option>
        <option>Commercial property photos or video</option>
        <option>Construction progress flights</option>
        <option>Roof, solar or facade inspection photos</option>
        <option>Something else</option>
      </select></div>
    <div class="full"><label for="f-address">Property address or area</label><input id="f-address" name="property_address" placeholder="123 Main St, Somerville"></div>
    <div class="full"><label for="f-when">When do you need it? <span class="optional">(optional)</span></label><input id="f-when" name="timing" placeholder="e.g. before the listing goes live on the 15th"></div>
    <div class="full"><label for="f-msg">Project details</label><textarea id="f-msg" name="message" placeholder="Photos, video or both? Anything specific you want captured?"></textarea></div>
  </div>
  <button type="submit" class="btn btn-primary" style="margin-top:20px">Send request</button>
  <p class="form-note">I reply to every request within one business day, usually the same day.</p>
</form>
<div id="form-ok" class="form-msg ok" role="status"><strong>Thanks, your request is in.</strong> I'll get back to you within one business day with a quote. If it's urgent, call or text <a href="tel:{PHONE_TEL}">{PHONE}</a>.</div>
<div id="form-err" class="form-msg err" role="alert">Something went wrong sending the form. Please call or text <a href="tel:{PHONE_TEL}">{PHONE}</a> instead.</div>
"""

CTA = f"""
<section class="cta-band"><div class="wrap">
  <div><h2>Have a property or project in mind?</h2><p>Send the address and what you need. You'll get a quote within one business day.</p></div>
  <div class="btn-row" style="margin:0"><a class="btn btn-primary" href="/contact/">Get a quote</a><a class="btn btn-ghost" href="tel:{PHONE_TEL}">Call {PHONE}</a></div>
</div></section>
"""


def expand(body):
    body = re.sub(r"\[\[img ([^|\]]+)\|([^|\]]+)\|eager\]\]", lambda m: img(m[1].strip(), m[2].strip(), eager=True), body)
    body = re.sub(r"\[\[img ([^|\]]+)\|([^|\]]+)\]\]", lambda m: img(m[1].strip(), m[2].strip()), body)
    body = re.sub(r"\[\[gallery-tall (.+?)\]\]", lambda m: gallery(m[1], tall=True), body, flags=re.S)
    body = re.sub(r"\[\[gallery (.+?)\]\]", lambda m: gallery(m[1]), body, flags=re.S)
    body = body.replace("[[quote-form]]", QUOTE_FORM).replace("[[cta]]", CTA)
    body = body.replace("{PHONE}", PHONE).replace("{PHONE_TEL}", PHONE_TEL).replace("{EMAIL}", EMAIL)
    return body


def hero(meta):
    name = meta.get("hero")
    if not name:
        return ""
    cls = "hero" if meta.get("hero_size") == "large" else "hero hero-sm"
    w, h = dims(name, 1600)
    buttons = (
        f'<div class="btn-row"><a class="btn btn-primary" href="/contact/">Get a quote</a>'
        f'<a class="btn btn-ghost" href="tel:{PHONE_TEL}">Call {PHONE}</a></div>'
    )
    return f"""
<section class="{cls}">
  <picture><img src="/assets/img/{name}-1600.webp" srcset="/assets/img/{name}-800.webp 800w, /assets/img/{name}-1600.webp 1600w" sizes="100vw" width="{w}" height="{h}" alt="{html.escape(meta.get('hero_alt', ''))}" fetchpriority="high"></picture>
  <div class="wrap">
    <div class="eyebrow">{meta.get('eyebrow', '')}</div>
    <h1>{meta['h1']}</h1>
    <p class="lede">{meta.get('lede', '')}</p>
    {buttons if meta.get('hero_buttons', 'yes') == 'yes' else ''}
  </div>
</section>"""


def page(meta, body, path):
    cur = ' aria-current="page"'
    nav = "".join(f'<a href="{href}"{cur if href == path else ""}>{label}</a>' for href, label in NAV)
    canonical = SITE + path
    schema = meta.get("schema", "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{meta['title']}</title>
<meta name="description" content="{html.escape(meta['description'])}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="FlyBoston">
<meta property="og:title" content="{html.escape(meta['title'])}">
<meta property="og:description" content="{html.escape(meta['description'])}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}/assets/img/og-image.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://api.fontshare.com" crossorigin>
<link rel="stylesheet" href="https://api.fontshare.com/v2/css?f[]=satoshi@400,500,700,900&amp;display=swap">
<link rel="stylesheet" href="/assets/site.css">
{schema}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="/">{LOGO}<span class="wordmark">Fly<b>Boston</b></span></a>
  <button class="menu-toggle" aria-controls="site-nav" aria-expanded="false" aria-label="Menu"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
  <nav class="nav" id="site-nav" aria-label="Main">{nav}<a class="phone" href="tel:{PHONE_TEL}">{PHONE}</a><a class="btn btn-primary" href="/contact/">Get a quote</a></nav>
</div></header>
<main id="main">
{hero(meta)}
{expand(body)}
</main>
<footer class="site-footer"><div class="wrap">
  <div class="footer-grid">
    <div><a class="brand" href="/">{LOGO}<span class="wordmark">Fly<b>Boston</b></span></a>
      <p>FAA Part 107 certified drone photography and video for real estate, construction and commercial properties across Greater Boston.</p></div>
    <div><h4>Services</h4><ul>
      <li><a href="/real-estate/">Real estate and commercial</a></li>
      <li><a href="/construction/">Construction progress</a></li>
      <li><a href="/inspections/">Roof and solar inspections</a></li>
      <li><a href="/portfolio/">Portfolio</a></li></ul></div>
    <div><h4>Contact</h4><ul>
      <li><a href="tel:{PHONE_TEL}">{PHONE}</a></li>
      <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
      <li><a href="/contact/">Request a quote</a></li>
      <li>Boston, Cambridge, Somerville and Greater Boston</li></ul></div>
  </div>
  <div class="footer-base">&copy; {date.today().year} FlyBoston. FAA Part 107 certified remote pilot.</div>
</div></footer>
<dialog class="lightbox" aria-label="Photo"><button aria-label="Close">&times;</button><img src="" alt=""><p></p></dialog>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


def parse(text):
    head, body = text.split("\n---\n", 1)
    meta, key = {}, None
    for line in head.splitlines():
        if re.match(r"^[a-z0-9_]+:", line):
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip()
        elif key and line.strip():
            meta[key] += "\n" + line  # continuation lines (used for schema JSON)
    return meta, body


def main():
    urls = []
    for f in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse(f.read_text())
        path = meta["path"]
        out = ROOT / ("404.html" if path == "/404" else (path.strip("/") + "/index.html" if path != "/" else "index.html"))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(meta, body, path))
        if path != "/404":
            urls.append(path)
        print("built", out.relative_to(ROOT))
    today = date.today().isoformat()
    sm = "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>" for u in sorted(urls))
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n'
    )
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print("built sitemap.xml, robots.txt")


if __name__ == "__main__":
    main()
