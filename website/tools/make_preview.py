#!/usr/bin/env python3
"""Pack dist/ into a few files that work as one private, clickable preview page.

    python3 tools/make_preview.py OUTPUT_FOLDER

Everything is the real build, except that the YouTube player can't run inside the preview.
"""
import base64
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BANNER = ('<div class="pv" role="note">Draft preview, not live. The video player only runs on the real site. '
          '<button type="button" id="pv-back">Back</button></div>')
CSS = (".pv{background:#FFC83B;color:#111A2E;padding:.5rem 1rem;font:400 1rem/1.4 Inter,system-ui,sans-serif;display:flex;"
       "gap:1rem;align-items:center;justify-content:space-between}.pv button{font:600 1rem Inter,system-ui,sans-serif;background:#111A2E;"
       "color:#fff;border:0;border-radius:.5rem;padding:.5rem .9rem;cursor:pointer}.pv-msg{position:absolute;inset:0;display:grid;"
       "place-items:center;background:#0B1124;color:#fff;padding:1rem;text-align:center}")
JS = r"""{
const root = document.getElementById('site'), back = document.getElementById('pv-back');
const BASE = 'https://preview.invalid/', trail = [];
let pages, thumbs, here = '';
const files = Promise.all(['pages.json', 'thumbs.json'].map(f => fetch(f).then(r => r.json())))
  .then(([p, t]) => { pages = p; thumbs = t; pictures(); });
const urls = {};
function pictures() {
  root.querySelectorAll('img[data-src]').forEach(i => {
    const id = i.dataset.src;
    if (!urls[id] && thumbs[id]) urls[id] = URL.createObjectURL(new Blob([Uint8Array.from(atob(thumbs[id]), c => c.charCodeAt(0))], {type: 'image/webp'}));
    if (urls[id]) i.src = urls[id];
  });
}
function behave() { const s = document.createElement('script'); s.src = 'site.js?' + Date.now(); root.append(s); }
async function go(path, hash, y) {
  await files;
  const p = pages[path];
  if (!p) return;
  here = path;
  document.title = p.title;
  document.body.className = p.cls;
  root.innerHTML = p.html;
  pictures(); behave();
  const at = hash && document.getElementById(hash);
  if (at) at.scrollIntoView(); else scrollTo(0, y || 0);
}
document.addEventListener('click', ev => {
  const load = ev.target.closest('.load');
  if (load) {
    ev.stopPropagation();
    load.parentNode.innerHTML = '<div class="pv-msg">The YouTube player opens here on the real site. Use “Watch on YouTube” below for now.</div>';
    return;
  }
  const a = ev.target.closest('#site a[href]');
  if (!a) return;
  const u = new URL(a.getAttribute('href'), BASE + here);
  if (u.origin + '/' !== BASE) return;
  ev.preventDefault();
  const path = u.pathname.slice(1);
  if (path.endsWith('.csv')) { a.textContent = 'The spreadsheet downloads on the real site'; return; }
  if (path === here && u.hash) { document.getElementById(u.hash.slice(1))?.scrollIntoView(); return; }
  trail.push([here, scrollY]);
  go(path, u.hash.slice(1));
}, true);
document.addEventListener('submit', ev => {
  if (!ev.target.matches('.search')) return;
  ev.preventDefault();
  try { sessionStorage.setItem('q', ev.target.q.value); } catch (e) {}
  trail.push([here, scrollY]);
  go('videos/');
});
back.addEventListener('click', () => { const t = trail.pop(); if (t) go(t[0], '', t[1]); });
behave();
}"""


def body(path):
    text = (DIST / path / "index.html").read_text("utf-8")
    m = re.search(r'<body class="([^"]*)">\n(.*)<script src="[^"]*site\.js[^"]*" defer></script>\n</body>', text, re.S)
    page = re.sub(r'<img src="[^"]*thumbs/([\w-]+)\.webp"', r'<img data-src="\1"', m[2])
    page = re.sub(r'src="(?:\.\./)*logo\.png"', 'src="logo.png"', page)
    return {"title": re.search("<title>(.*?)</title>", text)[1], "cls": m[1], "html": page}


def main(out):
    out = pathlib.Path(out)
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    paths = [str(p.parent.relative_to(DIST)) for p in DIST.rglob("index.html")]
    pages = {("" if p == "." else p + "/"): body(p) for p in sorted(paths)}
    (out / "pages.json").write_text(json.dumps(pages, ensure_ascii=False), "utf-8")
    (out / "thumbs.json").write_text(json.dumps(
        {p.stem: base64.b64encode(p.read_bytes()).decode() for p in sorted((DIST / "thumbs").glob("*.webp"))}))
    for f in ("style.css", "site.js", "logo.png", *(f"fonts/{p.name}" for p in (DIST / "fonts").iterdir())):
        shutil.copy(DIST / f, out / f)
    h = pages[""]
    (out / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<title>Mr P Computer Science website draft</title>
<meta name="claude:search" content="A clickable draft of a computer science video website. It has pages for KS3, GCSE Paper 1 and Paper 2, Python, exam technique, revision and teachers, plus a video search. Dark navy headers with a colour for each course.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="style.css">
<style>{CSS}</style>
</head>
<body class="{h['cls']}">
{BANNER}
<div id="site">{h['html']}</div>
<script>
{JS}
</script>
</body>
</html>
""", "utf-8")
    print(f"{len(pages)} pages packed into {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
