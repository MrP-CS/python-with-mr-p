#!/usr/bin/env python3
"""Checks on the built site. Exit code 1 stops a deployment.

    python3 tests/check.py            offline checks on dist/
    python3 tests/check.py --live     also request the Python course files this site links to
"""
import concurrent.futures
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = json.loads((ROOT / "data/site.json").read_text("utf-8"))
CAT = json.loads((ROOT / "data/catalogue.json").read_text("utf-8"))
VOID = {"meta", "link", "img", "input", "br", "hr"}
problems = []


def bad(where, what):
    problems.append(f"{where}: {what}")


class Doc(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name, self.stack, self.ids, self.links, self.heads = name, [], [], [], []
        self.title = self.desc = self.canon = self.lang = None
        self.ld, self.text, self.unnamed, self.link = [], "", [], None
        self.feed((DIST / name).read_text("utf-8"))
        if self.stack:
            bad(name, f"unclosed {self.stack}")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.stack.append(tag)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "img" and "alt" not in a:
            bad(self.name, "image without alt")
        if tag == "meta" and a.get("name") == "description":
            self.desc = a["content"]
        if tag == "link" and a.get("rel") == "canonical":
            self.canon = a["href"]
        if re.fullmatch("h[1-6]", tag):
            self.heads.append(int(tag[1]))
        for k in ("href", "src", "action"):
            if k in a:
                self.links.append(a[k])
        if tag == "a":
            self.link = [a, ""]

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            bad(self.name, f"badly nested </{tag}>")
        if tag == "a" and self.link:
            a, text = self.link
            if not text.strip() and a.get("aria-hidden") != "true":
                bad(self.name, f"link without text: {a.get('href')}")
            self.link = None

    def handle_data(self, data):
        if self.link:
            self.link[1] += data
        top = self.stack[-1] if self.stack else ""
        if top == "title":
            self.title = data
        elif top == "script":
            self.ld.append(data)
        else:
            self.text += data


docs = {str(p.relative_to(DIST)): None for p in sorted(DIST.rglob("*.html"))}
for n in docs:
    docs[n] = Doc(n)

external = set()
for n, d in docs.items():
    base = SITE["base_url"] + n
    if d.lang != "en-GB":
        bad(n, "language not set")
    if d.heads.count(1) != 1:
        bad(n, "needs exactly one h1")
    if any(b - a > 1 for a, b in zip(d.heads, d.heads[1:])):
        bad(n, f"heading level skipped: {d.heads}")
    if len(d.ids) != len(set(d.ids)):
        bad(n, "duplicate id")
    if not d.title or not d.desc:
        bad(n, "missing title or description")
    if n != "404.html" and d.canon != SITE["base_url"] + n.removesuffix("index.html"):
        bad(n, f"wrong canonical {d.canon}")
    for block in d.ld:
        if block.strip():
            json.loads(block)
    for href in d.links:
        url, frag = urllib.parse.urldefrag(urllib.parse.urljoin(base, href))
        if url.startswith(SITE["python_site"]) or not url.startswith(SITE["base_url"]):
            external.add(url)
            continue
        rel = urllib.parse.urlsplit(url.removeprefix(SITE["base_url"])).path
        target = rel + "index.html" if rel == "" or rel.endswith("/") else rel
        if not (DIST / target).is_file():
            bad(n, f"broken link {href}")
        elif frag and frag not in docs[target].ids:
            bad(n, f"broken anchor {href}")

for field in ("title", "desc"):
    seen = {}
    for n, d in docs.items():
        if getattr(d, field) in seen:
            bad(n, f"same {field} as {seen[getattr(d, field)]}")
        seen[getattr(d, field)] = n

allowed = {"www.youtube.com", "www.ocr.org.uk", "dashboard.blooket.com", "mrp-cs.github.io"}
for u in external:
    if urllib.parse.urlsplit(u).netloc not in allowed:
        bad("external", f"unexpected site {u}")

# Every published full video is reachable, and nothing private has slipped in.
everything = "\n".join((DIST / n).read_text("utf-8") for n in docs)
for v in CAT["videos"]:
    if v["format"] == "video" and f'data-id="{v["id"]}"' not in everything:
        bad("catalogue", f"no page shows {v['id']} {v['title']}")
for n, d in docs.items():
    depth = n.count("/")
    if (n.startswith(("ks3/", "gcse/paper")) and depth in (2, 3) or n in ("python/index.html", "exam-technique/index.html")) \
            and not any("youtube.com/playlist" in x for x in d.links):
        bad(n, "no playlist link")
for word in ("view_count", "subscriber", "impressions", "watch hours", "Unity Schools", "@gmail", "analytics-"):
    if word.lower() in everything.lower():
        bad("private", f"found {word!r}")


# Colour contrast for the course palettes (WCAG 2.2 AA: 4.5 for text, 3 for the large badge letters).
def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


css = (ROOT / "static/style.css").read_text("utf-8")
for name, c, dark, light, text in re.findall(r"\.([\w-]+)\{--c:(#\w+);--d:(#\w+);--l:(#\w+);--t:(#\w+)\}", css):
    for what, a, b, need in (("badge", c, "#0B1124", 3), ("light on band", light, dark, 4.5),
                             ("text on page", text, "#F4F7F5", 4.5)):
        if ratio(a, b) < need:
            bad("contrast", f"{name} {what} {ratio(a, b):.2f}")
if ratio("#4B5568", "#F4F7F5") < 4.5:
    bad("contrast", "muted text")

if "--live" in sys.argv:
    def head(u):
        try:
            urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=30)
        except Exception as err:
            bad("live", f"{u} {err}")
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        list(pool.map(head, sorted(x for x in external if x.startswith(SITE["python_site"]))))

print(f"{len(docs)} pages, {len(external)} external links")
if problems:
    print("\n".join(problems[:60]))
    sys.exit(f"{len(problems)} problems")
print("All checks passed")
