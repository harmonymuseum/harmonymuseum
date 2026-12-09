"""Build docs/brand-guide.html: a one-file brand sheet (colors, type, logo, the museum's facts)
that can be emailed or opened by anyone. Fonts and logo are embedded, so it needs nothing else.

Everything in it is read from the site itself: colors from assets/tokens.css, the facts from
data/site.js. Run again after either changes:   python3 tools/make_brand_sheet.py
docs/ is not published on harmonymuseum.org (_config.yml).
"""
import base64, datetime, html, json, os, re, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
esc = html.escape


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


site = json.loads(subprocess.run(
    ["node", "-e", "const w={};global.window=w;require('./data/site.js');process.stdout.write(JSON.stringify(w.SITE))"],
    capture_output=True, text=True, timeout=20, check=True, encoding="utf-8").stdout)
tokens = dict(re.findall(r"--([a-z-]+):(#[0-9A-Fa-f]{6})", open("assets/tokens.css", encoding="utf-8").read()))

# name, token, what the website uses it for (taken from the pages' own CSS)
CORE = [
    ("Madder", "madder", "Harmonist red. The one main button in each block, the closure banner, text links."),
    ("Ink", "ink", "Body text and headings. The dark bar across the top of every page."),
    ("Indigo", "indigo", "Dark panels and the frames behind photographs."),
    ("Gold", "gold", "The Society's golden rose. Fine rules, focus outlines, Harmonist-era pins on the walking-tour map."),
    ("Sage", "sage", "A quiet accent. Mennonite-era pins on the walking-tour map."),
    ("Paper", "paper", "Warm background bands. Text on red and on dark panels."),
    ("White", "white", "The page background. A warm off-white, never pure white."),
]
SUPPORT = [
    ("Madder, hover", "madder-hover"), ("Ink, deep", "ink-deep"), ("Indigo, deep", "indigo-deep"),
    ("Slate", "slate"), ("Gold, lit", "gold-lit"), ("Gold, deep", "gold-deep"),
    ("Sage, deep", "sage-deep"), ("Paper, deep", "paper-deep"), ("Field", "field"),
]
PAIRS = [("ink", "white"), ("ink", "paper"), ("paper", "madder"), ("paper", "indigo"), ("paper", "ink"),
         ("gold-lit", "ink"), ("madder", "white"), ("white", "sage"), ("gold", "white")]
missing = [t for _, t, *_ in CORE + SUPPORT if t not in tokens]
assert not missing, f"assets/tokens.css no longer defines: {missing}"


def rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def lum(hx):
    c = [v / 255 for v in rgb(hx)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    hi, lo = sorted((lum(tokens[a]), lum(tokens[b])), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def swatch(name, tok, role=""):
    hx = tokens[tok].upper()
    fg = "#141A24" if lum(hx) > 0.3 else "#F6F3EA"
    r = f"<p>{esc(role)}</p>" if role else ""
    return (f'<button class="sw" type="button" data-hex="{hx}" title="Copy {hx}">'
            f'<span class="chip" style="background:{hx};color:{fg}"><span class="done">Copied</span></span>'
            f'<span class="meta"><b>{esc(name)}</b><code>{hx}</code>'
            f'<small>RGB {", ".join(map(str, rgb(hx)))}</small>{r}</span></button>')


def pair(fg, bg):
    c = contrast(fg, bg)
    verdict = "Any text" if c >= 4.5 else "Large headings only" if c >= 3 else "Decoration only, not text"
    cls = "ok" if c >= 4.5 else "mid" if c >= 3 else "no"
    return (f'<div class="pair"><div class="demo" style="background:{tokens[bg]};color:{tokens[fg]}">Harmony Museum</div>'
            f'<div class="pm"><b>{fg.replace("-", " ").capitalize()} on {bg.replace("-", " ")}</b>'
            f'<span class="{cls}">{c:.1f} : 1 · {verdict}</span></div></div>')


C, H, G = site["contact"], site["hours"], site["giving"]
admission = "".join(f"<tr><td>{esc(a)}</td><td>{esc(p)}</td></tr>" for a, p in site["admission"])
facts = [
    ("Public name", "Harmony Museum"),
    ("The nonprofit", "Historic Harmony, Inc."),
    ("Address", C["address"]),
    ("Phone", C["phone"]),
    ("Email", C["email"]),
    ("Website", "harmonymuseum.org"),
    ("Instagram", "@" + C["instagram"]),
    ("Hours", f'{H["days"]}, {H["hoursShort"]}'),
    ("Guided tours", " and ".join(H["tourTimes"])),
    ("Checks payable to", re.split(r",\s*(?=\d)", G["checksTo"])[0]),
]
facts_html = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in facts)
today = datetime.date.today().strftime("%B %d, %Y").replace(" 0", " ")

FONTS = "".join(
    f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};src:url(data:font/woff2;base64,{b64('assets/fonts/' + f)}) format('woff2')}}"
    for fam, w, f in [("Bodoni Moda", "400 600", "BodoniModa-normal-latin.woff2"),
                      ("Newsreader", "300 500", "Newsreader-normal-latin.woff2"),
                      ("Archivo Narrow", "400 600", "ArchivoNarrow-normal-latin.woff2")])
LOGO = "data:image/webp;base64," + b64("assets/img/aa-logo.webp")
VARS = ";".join(f"--{k}:{v}" for k, v in tokens.items())

PAGE = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Harmony Museum brand sheet</title>
<style>
{FONTS}
:root{{{VARS};--rule:rgba(20,26,36,.14)}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--white);color:var(--ink);font-family:"Newsreader",Georgia,serif;font-size:18px;line-height:1.6;font-weight:300;-webkit-font-smoothing:antialiased}}
h1,h2,h3{{font-family:"Bodoni Moda",Didot,serif;font-variation-settings:"opsz" 20;font-weight:600;line-height:1.05;letter-spacing:-.01em;margin:0;text-wrap:balance}}
h3{{font-variation-settings:"opsz" 12}}
p{{margin:0 0 .8em;max-width:64ch}}
.lbl{{font-family:"Archivo Narrow",sans-serif;text-transform:uppercase;letter-spacing:.18em;font-size:11px;font-weight:600}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 28px}}
header{{background:var(--ink);color:var(--paper);padding:56px 0 48px}}
header .lbl{{color:var(--gold-lit)}}
header h1{{font-size:clamp(40px,7vw,68px);margin:14px 0 18px}}
header p{{opacity:.82;max-width:56ch}}
section{{padding:56px 0;border-bottom:1px solid var(--rule)}}
section>.wrap>.lbl{{color:var(--madder)}}
h2{{font-size:clamp(28px,4vw,38px);margin:8px 0 14px}}
.lede{{margin-bottom:28px}}
code{{font-family:ui-monospace,Consolas,monospace;font-size:14px;font-variant-numeric:tabular-nums}}

.swatches{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:18px}}
.swatches.small{{grid-template-columns:repeat(auto-fill,minmax(150px,1fr));margin-top:34px}}
.sw{{all:unset;display:block;cursor:pointer;border:1px solid var(--rule);background:var(--field)}}
.sw:focus-visible{{outline:2px solid var(--gold);outline-offset:3px}}
.chip{{display:flex;align-items:flex-end;justify-content:flex-end;height:112px;padding:10px 12px}}
.small .chip{{height:60px}}
.done{{font-family:"Archivo Narrow",sans-serif;text-transform:uppercase;letter-spacing:.14em;font-size:11px;font-weight:600;opacity:0;transition:opacity .15s}}
.sw.copied .done{{opacity:1}}
.meta{{display:block;padding:12px 14px 14px}}
.meta b{{display:block;font-family:"Bodoni Moda",Didot,serif;font-variation-settings:"opsz" 12;font-weight:600;font-size:21px;line-height:1.2}}
.small .meta b{{font-size:16px}}
.meta code{{display:block;margin-top:2px}}
.meta small{{display:block;font-family:"Archivo Narrow",sans-serif;font-size:13px;opacity:.65}}
.meta p{{font-size:15px;line-height:1.45;margin:8px 0 0}}

.pairs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.pair{{border:1px solid var(--rule);background:var(--field)}}
.demo{{padding:22px 18px;font-family:"Bodoni Moda",Didot,serif;font-variation-settings:"opsz" 12;font-weight:600;font-size:24px}}
.pm{{padding:10px 14px 12px;font-family:"Archivo Narrow",sans-serif;font-size:14px;display:flex;flex-direction:column;gap:2px}}
.pm b{{font-weight:600}}
.pm .ok{{color:var(--sage-deep)}} .pm .mid{{color:var(--gold-deep)}} .pm .no{{color:var(--madder)}}

.type{{display:grid;grid-template-columns:200px 1fr;gap:10px 32px;padding:26px 0;border-top:1px solid var(--rule)}}
.type:first-of-type{{border-top:0;padding-top:0}}
.type .who b{{display:block;font-family:"Archivo Narrow",sans-serif;font-weight:600;font-size:17px}}
.type .who span{{display:block;font-size:15px;opacity:.7;line-height:1.4}}
.spec-h{{font-family:"Bodoni Moda",Didot,serif;font-variation-settings:"opsz" 20;font-weight:600;font-size:clamp(34px,5.4vw,54px);line-height:1.05;letter-spacing:-.01em}}
.spec-b{{font-size:19px;max-width:58ch}}
.spec-l{{font-family:"Archivo Narrow",sans-serif;text-transform:uppercase;letter-spacing:.18em;font-size:13px;font-weight:600}}

.logos{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px;margin-bottom:22px}}
.logos div{{padding:38px 28px;border:1px solid var(--rule);display:flex;align-items:center;justify-content:center}}
.logos img{{max-width:100%;height:auto;display:block}}

.btns{{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:6px 0 22px}}
.btn{{font-family:"Archivo Narrow",sans-serif;text-transform:uppercase;letter-spacing:.14em;font-size:11.5px;font-weight:600;background:var(--madder);color:var(--paper);padding:12px 20px;display:inline-block}}
.btn.ghost{{background:transparent;color:var(--ink);border:1px solid var(--rule)}}

.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:36px}}
table{{border-collapse:collapse;width:100%;font-size:17px}}
td{{padding:9px 0;border-bottom:1px solid var(--rule);vertical-align:top}}
td:first-child{{font-family:"Archivo Narrow",sans-serif;text-transform:uppercase;letter-spacing:.12em;font-size:11.5px;font-weight:600;opacity:.7;width:42%;padding-right:14px;padding-top:13px}}
.adm td:last-child{{text-align:right;font-variant-numeric:tabular-nums}}
.adm td:first-child{{width:auto}}
.note{{font-size:16px;opacity:.8;margin-top:14px}}
ul.rules{{margin:0;padding:0;list-style:none;max-width:70ch}}
ul.rules li{{padding:13px 0;border-bottom:1px solid var(--rule)}}
ul.rules b{{font-weight:500}}
footer{{padding:30px 0 50px;font-family:"Archivo Narrow",sans-serif;font-size:14px;opacity:.7}}
@media(max-width:640px){{.type{{grid-template-columns:1fr}}section{{padding:42px 0}}}}
@media print{{header{{background:none;color:var(--ink)}}header .lbl{{color:var(--madder)}}section{{break-inside:avoid;padding:28px 0}}.sw,.pair{{break-inside:avoid}}*{{print-color-adjust:exact;-webkit-print-color-adjust:exact}}}}
</style>
</head>
<body>
<header><div class="wrap">
  <span class="lbl">Historic Harmony, Inc. · Brand sheet</span>
  <h1>Harmony Museum</h1>
  <p>The colors, type and wording the website uses, in one page. Use the same ones for flyers, signs, social posts and slides so everything from the museum looks like it came from the museum.</p>
</div></header>

<section><div class="wrap">
  <span class="lbl">Color</span>
  <h2>Seven colors do the work</h2>
  <p class="lede">Click any color to copy its code. Paste the code into Canva, Word or PowerPoint wherever it asks for a custom color.</p>
  <div class="swatches">{"".join(swatch(*c) for c in CORE)}</div>
  <div class="swatches small">{"".join(swatch(*c) for c in SUPPORT)}</div>
  <p class="note">The smaller set are darker and lighter versions of the seven, for hover states, borders and form fields. Reach for the seven first.</p>
</div></section>

<section><div class="wrap">
  <span class="lbl">Color pairs</span>
  <h2>Which colors can carry words</h2>
  <p class="lede">The number is the contrast between the two colors. Small text needs 4.5 or more to be readable by everyone; big headings need 3.</p>
  <div class="pairs">{"".join(pair(*p) for p in PAIRS)}</div>
</div></section>

<section><div class="wrap">
  <span class="lbl">Type</span>
  <h2>Three typefaces, one job each</h2>
  <p class="lede">All three are free from Google Fonts and are already in Canva and Google Docs under these names.</p>
  <div class="type"><div class="who"><b>Bodoni Moda</b><span>Headings. Semibold (600), set tight. If it isn't available: Didot.</span></div>
    <div class="spec-h">Built in 1809. Still standing.</div></div>
  <div class="type"><div class="who"><b>Newsreader</b><span>Everything you read. Light (300) on screen, Regular (400) in print. If it isn't available: Georgia.</span></div>
    <div class="spec-b">{esc(H["note"])}</div></div>
  <div class="type"><div class="who"><b>Archivo Narrow</b><span>Small labels, buttons and dates. Semibold (600), capitals, widely spaced. Never for paragraphs.</span></div>
    <div class="spec-l">{esc(H["days"])} · {esc(H["hoursShort"])}</div></div>
</div></section>

<section><div class="wrap">
  <span class="lbl">Logo and buttons</span>
  <h2>The mark</h2>
  <div class="logos">
    <div style="background:var(--white)"><img src="{LOGO}" alt="Harmony Museum logo on the website's off-white"></div>
    <div style="background:var(--paper)"><img src="{LOGO}" alt="Harmony Museum logo on paper"></div>
  </div>
  <p>This is the logo file the website uses. It is a grey mark made for light backgrounds: place it on White or Paper. The site files hold no light version for dark backgrounds, so on a dark panel set the name in Bodoni Moda instead.</p>
  <h3 style="font-size:24px;margin:30px 0 12px">Buttons</h3>
  <div class="btns"><span class="btn">Plan a visit</span><span class="btn ghost">Walking tour</span></div>
  <p>One solid red button per block, for the one thing you most want people to do. Anything else nearby is an outlined button or a plain link.</p>
</div></section>

<section><div class="wrap">
  <span class="lbl">The facts</span>
  <h2>Copy these exactly</h2>
  <p class="lede">Taken from the website's own data file on {today}. If a flyer and the website disagree, the website is right, and search engines repeat whichever one they find.</p>
  <div class="cols">
    <table>{facts_html}</table>
    <div><table class="adm">{admission}</table>
      <p class="note">Admission at the door.</p></div>
  </div>
</div></section>

<section><div class="wrap">
  <span class="lbl">Wording</span>
  <h2>How the museum says things</h2>
  <ul class="rules">
    <li><b>Say both halves of the hours.</b> {esc(H["note"])}</li>
    <li><b>Tours are reserved by phone.</b> Write “Plan a visit” or “Call to reserve”, with {esc(C["phone"])}. Don't write “book online” or “buy tickets online” for tours. Events can have tickets.</li>
    <li><b>American English.</b> Request, check, rent, mail.</li>
    <li><b>Facts come from the museum.</b> Prices, hours, dates and names are never guessed. If it isn't confirmed, leave it out.</li>
    <li><b>Volunteers and docents aren't named</b> in public material without the museum's say-so.</li>
  </ul>
</div></section>

<footer><div class="wrap">Harmony Museum brand sheet · made {today} from the website's colors (assets/tokens.css) and facts (data/site.js).</div></footer>
<script>
document.querySelectorAll(".sw").forEach(function (b) {{
  b.addEventListener("click", function () {{
    var hex = b.getAttribute("data-hex");
    function ok() {{ b.classList.add("copied"); setTimeout(function () {{ b.classList.remove("copied"); }}, 1200); }}
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(hex).then(ok, function () {{}});
  }});
}});
</script>
</body>
</html>
"""
os.makedirs("docs", exist_ok=True)
open("docs/brand-guide.html", "w", encoding="utf-8", newline="\n").write(PAGE)
print(f"docs/brand-guide.html written ({len(PAGE) // 1024} KB)")
for fg, bg in PAIRS:
    print(f"  {fg:9s} on {bg:7s} {contrast(fg, bg):5.1f}")
