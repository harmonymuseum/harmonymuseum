"""Write the structured data (schema.org JSON-LD) into the pages that carry it.

Search engines and AI answer tools read this block to learn the museum's hours, address,
phone and events. It is built from data/site.js by assets/schema.js, the same code the live
page runs, so it cannot say something different from the visible hours.

Run after changing hours, closures, contact details or events in data/site.js:
    python3 tools/apply_schema.py
tools/check.py fails when a page's copy is out of date. Idempotent.
"""
import json, os, re, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
BLOCK = re.compile(r'<script type="application/ld\+json" id="schema">.*?</script>\n?', re.S)
LOADER = '<script src="assets/schema.js?v=3"></script>'
SITE_JS = re.compile(r'(<script src="assets/site\.js[^"]*"></script>)')
NODE = ("const w={};global.window=w;require('./data/site.js');const s=require('./assets/schema.js');"
        "const o={};for(const p of s.pages){const d=s.build(w.SITE,p);o[p]=d?s.text(d):null}"
        "process.stdout.write(JSON.stringify(o))")


def built():
    """{page: the JSON-LD text for it, or None when the page has nothing to say}"""
    out = subprocess.run(["node", "-e", NODE], capture_output=True, text=True, timeout=20, check=True,
                         encoding="utf-8")
    return json.loads(out.stdout)


def stamp(write=True):
    """Return the pages whose structured data differs from data/site.js; rewrite them when write=True."""
    changed = []
    for page, text in built().items():
        s = open(page, encoding="utf-8").read()
        s2 = BLOCK.sub("", s)
        if text:
            s2 = s2.replace("</head>", f'<script type="application/ld+json" id="schema">\n{text}\n</script>\n</head>', 1)
            if "assets/schema.js?v=" not in s2:   # any version counts: bumping ?v= by hand must not add a second copy
                s2 = SITE_JS.sub(lambda m: m.group(1) + "\n" + LOADER, s2, count=1)
        if s2 != s:
            changed.append(page)
            if write:
                open(page, "w", encoding="utf-8", newline="\n").write(s2)
    return changed


if __name__ == "__main__":
    pages = stamp()
    print(f"structured data updated in {len(pages)} pages" + (": " + ", ".join(pages) if pages else ""))
