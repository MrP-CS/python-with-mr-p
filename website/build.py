#!/usr/bin/env python3
"""Build the Mr P Computer Science website from data/ and static/ into dist/.

    python3 build.py

Needs only the Python standard library. Links between pages are relative, so the
address can change by editing base_url in data/site.json.
"""
import csv
import hashlib
import html
import io
import json
import pathlib
import re
import shutil
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parent
SITE = json.loads((ROOT / "data/site.json").read_text("utf-8"))
CAT = json.loads((ROOT / "data/catalogue.json").read_text("utf-8"))
SLUGS_FILE = ROOT / "data/slugs.json"
SLUGS = json.loads(SLUGS_FILE.read_text("utf-8")) if SLUGS_FILE.exists() else {}
BASE, PY, CHANNEL = SITE["base_url"], SITE["python_site"], SITE["channel_url"]

# id: (path, badge, round badge, name, short line for the home page)
COURSES = {
    "year-7": ("ks3/year-7/", "Y7", True, "Year 7 Computing", "Year 7"),
    "year-8": ("ks3/year-8/", "Y8", True, "Year 8 Computing", "Year 8"),
    "year-9": ("ks3/year-9/", "Y9", True, "Year 9 Computing", "Year 9"),
    "gcse-paper-1": ("gcse/paper-1/", "P1", False, "Paper 1: Computer systems", "Paper 1"),
    "gcse-paper-2": ("gcse/paper-2/", "P2", False,
                     "Paper 2: Computational thinking, algorithms and programming", "Paper 2"),
    "gcse-python": ("python/", "PY", False, "Python with Mr P: GCSE Programming", "Python"),
    "exam-technique": ("exam-technique/", "EX", False, "Exam Technique Masterclass", "Exam technique"),
}
KS3 = ["year-7", "year-8", "year-9"]
PAPERS = ["gcse-paper-1", "gcse-paper-2"]
NAV = [("ks3/", "KS3"), ("gcse/", "GCSE"), ("python/", "Python"), ("exam-technique/", "Exam technique"),
       ("revision/", "Revision"), ("teachers/", "Teachers"), ("videos/", "Find a video")]
OCR_PAGE = "https://www.ocr.org.uk/qualifications/gcse/computer-science-j277-from-2020/"

VIDEOS = [v for v in CAT["videos"] if v["format"] == "video"]
SHORTS = {v["id"]: v for v in CAT["videos"] if v["format"] == "short"}
PLAYLISTS = CAT["playlists"]
LESSONS = {c: sorted((v for v in VIDEOS if v["course"] == c and v["kind"] == "lesson"),
                     key=lambda v: v["sequence"]) for c in COURSES}
GUIDES = {v["course"]: v for v in VIDEOS if v["kind"] == "course_guide"}
INTROS = {(v["course"], v["topic"]): v for v in VIDEOS if v["kind"] == "topic_intro"}
REVISION = [v for v in VIDEOS if v["kind"] == "revision"]
TRAILER = next((v for v in VIDEOS if v["kind"] == "channel_trailer"), None)

e = html.escape
pages = {}  # path -> html


def slug(text, limit=60):
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[’']", "", text.lower())).strip("-")
    return s if len(s) <= limit else s[:limit + 1].rsplit("-", 1)[0]


def topics(course):
    if course in SITE["units"]:
        return SITE["units"][course]
    return sorted({v["topic"] for v in LESSONS[course]})


def topic_path(course, topic):
    return f"{COURSES[course][0]}{slug(topic)}/"


def topic_lessons(course, topic):
    return [v for v in LESSONS[course] if v["topic"] == topic]


def ordered(course):
    """Lessons in the order the site teaches them."""
    if course in KS3 or course in PAPERS:
        return [v for t in topics(course) for v in topic_lessons(course, t)]
    return LESSONS[course]


def path_of(v):
    """The page for a video. Once a lesson has an address it keeps it, even if it is retitled."""
    c = v["course"]
    if v["kind"] == "topic_intro":
        return topic_path(c, v["topic"])
    if v["kind"] not in ("lesson", "revision"):
        return COURSES[c][0] if c in COURSES else ""
    if v["id"] not in SLUGS:
        parent = "revision/" if v["kind"] == "revision" else topic_path(c, v["topic"]) if c in KS3 or c in PAPERS else COURSES[c][0]
        path, n = f"{parent}{slug(v['short_title'])}/", 2
        while path in SLUGS.values():
            path, n = f"{parent}{slug(v['short_title'])}-{n}/", n + 1
        SLUGS[v["id"]] = path
    return SLUGS[v["id"]]


def mins(sec):
    return f"{sec // 60} min {sec % 60:02d} s" if sec >= 60 else f"{sec} seconds"


def date(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def clip(text, n=155):
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def playlist_for(course, topic=None):
    """Match a playlist by the videos in it, because titles change on YouTube."""
    want = {v["id"] for v in (topic_lessons(course, topic) if topic else LESSONS[course])}

    def match(p):
        ids = set(p["video_ids"])
        return len(want & ids) / len(want | ids)
    best = max(PLAYLISTS, key=match)
    return best if match(best) > .5 else None


def playlist_link(course, topic=None, text="Open the full playlist on YouTube"):
    p = playlist_for(course, topic)
    return f'<a href="https://www.youtube.com/playlist?list={p["id"]}">{text}</a>' if p else ""


def seconds(stamp):
    total = 0
    for part in stamp.split(":"):
        total = total * 60 + int(part)
    return total


def video_ld(v, desc):
    return {"@context": "https://schema.org", "@type": "VideoObject", "name": v["short_title"], "description": desc,
            "thumbnailUrl": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", "uploadDate": v["published_at"],
            "duration": f"PT{v['duration_seconds'] // 60}M{v['duration_seconds'] % 60}S",
            "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['id']}",
            "inLanguage": "en-GB", "isAccessibleForFree": True,
            "creator": {"@type": "Organization", "name": "Mr P Computer Science", "url": CHANNEL}}


class Page:
    """One page. Paths passed to u() are site paths; it returns them relative to this page."""

    def __init__(self, path, title, desc, course=None, crumbs=(), image=None, ld=(), absolute=False):
        self.path, self.title, self.desc, self.course = path, title, desc, course
        self.crumbs, self.image, self.ld, self.absolute = list(crumbs), image, list(ld), absolute

    def u(self, target=""):
        if self.absolute:
            return BASE + target
        up = "../" * self.path.count("/")
        return (up + target) or "./"

    def thumb(self, v, lazy=True, w=640):
        return (f'<img src="{self.u("thumbs/" + v["id"] + ".webp")}" width="{w}" height="{w * 9 // 16}" alt=""'
                f'{" loading=lazy" if lazy else ""}>')

    def player(self, v):
        return (f'<div class="player" data-id="{v["id"]}" data-title="{e(v["short_title"])}">'
                f'<a href="https://www.youtube.com/watch?v={v["id"]}" tabindex="-1" aria-hidden="true">'
                f'{self.thumb(v, lazy=False)}</a></div>'
                f'<div class="under"><a class="btn" href="https://www.youtube.com/watch?v={v["id"]}">Watch on YouTube</a>'
                f'<span class="meta">{mins(v["duration_seconds"])}</span></div>'
                '<p class="note">Loading the video connects you to YouTube. If it stays blank, your school may block '
                'YouTube: ask your teacher, or watch it at home.</p>')

    def head(self, h1, lead="", extra="", badge=None):
        crumbs = "".join(f'<li><a href="{self.u(p)}">{e(n)}</a></li>' for p, n in self.crumbs)
        crumbs = f'<nav aria-label="Breadcrumb"><ol class="crumbs">{crumbs}</ol></nav>' if crumbs else ""
        b = f'<span class="badge" aria-hidden="true">{badge}</span>' if badge else ""
        lead = f'<p class="lead">{lead}</p>' if lead else ""
        extra = f'<div class="actions">{extra}</div>' if extra else ""
        return (f'<div class="wrap head">{crumbs}<div class="titled{" " + self.course if self.course else ""}">{b}'
                f'<div><h1>{e(h1)}</h1>{lead}{extra}</div></div></div>')

    def write(self, head, main):
        url = BASE + self.path
        img = f"https://i.ytimg.com/vi/{(self.image or TRAILER or VIDEOS[0])['id']}/maxresdefault.jpg"
        ld = list(self.ld)
        if self.crumbs:
            trail = self.crumbs + [(self.path, self.title.split(" | ")[0])]
            ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": n, "item": BASE + p} for i, (p, n) in enumerate(trail, 1)]})
        scripts = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
                          + "</script>\n" for x in ld)
        nav = "".join(
            f'<li><a href="{self.u(p)}"{" aria-current=" + ("page" if p == self.path else "true") if self.path.startswith(p) else ""}>{n}</a></li>'
            for p, n in NAV)
        robots = '<meta name="robots" content="noindex">\n' if self.path == "404.html" else (
            f'<link rel="canonical" href="{url}">\n')
        pages[self.path] = f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(self.title)}</title>
<meta name="description" content="{e(self.desc)}">
<meta name="referrer" content="strict-origin-when-cross-origin">
{robots}<meta property="og:site_name" content="Mr P Computer Science">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_GB">
<meta property="og:title" content="{e(self.title)}">
<meta property="og:description" content="{e(self.desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{self.u('favicon.png')}">
<link rel="preload" href="{self.u('fonts/inter-display-800.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{self.u('style.css')}?v={VERSION}">
{scripts}</head>
<body class="{self.course or 'general'}">
<a class="skip" href="#main">Skip to the main content</a>
<header class="top dark{'' if self.course else ' rainbow'}">
<div class="wrap bar"><a class="brand" href="{self.u()}"><img src="{self.u('logo.png')}" width="44" height="44" alt=""><span>Mr P Computer Science</span></a>
<nav aria-label="Main"><ul class="nav">{nav}</ul></nav></div>
{head}
</header>
<main id="main">
{main}
</main>
<footer class="foot dark rainbow"><div class="wrap">
<ul><li><a href="{CHANNEL}">Mr P Computer Science on YouTube</a></li><li><a href="{CHANNEL}?sub_confirmation=1">Subscribe, if you find the videos useful</a></li><li><a href="{self.u('about/')}">About</a></li><li><a href="{self.u('privacy/')}">Privacy</a></li></ul>
<p>Free computer science videos by a practising computer science teacher. This is an independent resource. It is not affiliated with or endorsed by OCR, Teach Computing, NCCE or any school or trust.</p>
</div></footer>
<script src="{self.u('site.js')}?v={VERSION}" defer></script>
</body>
</html>
"""


def rows(page, videos, level="h3"):
    out = []
    for v in videos:
        extras = []
        if (q := quiz(v)):
            extras.append(f'<li><a href="{e(q)}">Homework quiz<span class="vh"> for {e(v["short_title"])}</span></a></li>')
        extras.append(f'<li><span class="meta">{mins(v["duration_seconds"])}</span></li>')
        summary = f'<p class="meta">{e(v["summary"])}</p>' if v["summary"] else ""
        out.append(f'<li class="row"><a href="{page.u(path_of(v))}" tabindex="-1" aria-hidden="true">{page.thumb(v)}</a>'
                   f'<div><{level}><a href="{page.u(path_of(v))}">{e(v["short_title"])}</a></{level}>{summary}'
                   f'<ul class="links">{"".join(extras)}</ul></div></li>')
    return f'<ol class="rows">{"".join(out)}</ol>'


def quiz(v):
    return next((r["url"] for r in v["resources"] or [] if r["type"] == "quiz"), None)


def course_label(v):
    return COURSES[v["course"]][4]


def grid(page, videos):
    return '<ul class="grid">' + "".join(
        f'<li class="{v["course"]}"><a href="{page.u(path_of(v))}">{page.thumb(v)}<span>{e(v["short_title"])}</span></a>'
        f'<p class="meta"><span class="course-name">{course_label(v)}</span>, {mins(v["duration_seconds"])}</p></li>'
        for v in videos) + "</ul>"


def exam_videos(prefix=None, paper=None):
    """Exam technique videos tied to a topic by specification reference, or to a paper."""
    found = [v for v in LESSONS["exam-technique"]
             if prefix and any(r.startswith(prefix) for r in v["spec_refs"] or [])]
    return found or [v for v in LESSONS["exam-technique"] if paper and v["title"].startswith(f"Paper {paper}:")]


def unit_blurbs(course):
    """'Networks: how the internet really works' from the published course guide."""
    g = GUIDES.get(course)
    return dict(x.split(": ", 1) for x in (g["learning_objectives"] if g else []) if ": " in x)


def sentence(s):
    return s[:1].upper() + s[1:] + ("" if s.endswith((".", "?", "!")) else ".")


def home():
    n = len(VIDEOS)
    p = Page("", "Mr P Computer Science: free KS3 and GCSE videos",
             "Free computer science videos for Years 7 to 9 and OCR GCSE J277, in teaching order, with a Python course, "
             "exam technique and homework quizzes.", image=TRAILER,
             ld=[{"@context": "https://schema.org", "@type": "WebSite", "name": "Mr P Computer Science", "url": BASE,
                  "inLanguage": "en-GB"},
                 {"@context": "https://schema.org", "@type": "Organization", "name": "Mr P Computer Science", "url": BASE,
                  "logo": BASE + "logo.png", "sameAs": [CHANNEL]}])

    def tile(c, small):
        path, badge, rnd, _, short = COURSES[c]
        return (f'<li><a class="tile {c}" href="{p.u(path)}"><span class="badge{" round" if rnd else ""}" aria-hidden="true">'
                f'{badge}</span><span>{short}<small>{small}</small></span></a></li>')
    ks3 = "".join(tile(c, plural(len(LESSONS[c]), "lesson")) for c in KS3)
    gcse = "".join(tile(c, s) for c, s in zip(PAPERS + ["gcse-python"], (
        "Computer systems", "Algorithms and programming", "Learn to program")))
    byid = {v["id"]: v for v in VIDEOS}
    featured = [byid[i] for i in SITE["featured"] if i in byid]
    recent, seen = [], {}
    for v in sorted((v for v in VIDEOS if v["kind"] in ("lesson", "revision") and v not in featured),
                    key=lambda v: v["published_at"], reverse=True):
        if seen.get(v["course"], 0) < 2:
            seen[v["course"]] = seen.get(v["course"], 0) + 1
            recent.append(v)
    head = f"""<div class="wrap hero"><div><h1>Computer science, one short video at a time</h1>
<p class="lead">{n} free videos for Years 7 to 9 and OCR GCSE Computer Science (J277), made by a practising computer science teacher. No sign-up.</p></div>
<form class="search" action="{p.u('videos/')}" role="search"><label for="hq">Find a video</label><div><input id="hq" name="q" type="search" placeholder="Try binary, malware or loops"><button class="btn">Search</button></div></form></div>
<nav class="wrap finder" aria-label="Find your course by its colour">
<div class="group"><div><h2>KS3 Computing</h2><ul>{ks3}</ul></div></div>
<div class="group gcse"><div><h2>OCR GCSE Computer Science</h2><ul>{gcse}</ul></div></div></nav>"""
    main = f"""<section class="wrap sec"><h2>Good places to start</h2>{grid(p, featured)}</section>
<section class="wrap sec"><h2>What are you here for?</h2><div class="cols">
<div><h3>Revising for an exam</h3><p>Pick the topic you find hardest, then learn how the marks are won.</p><ul class="links"><li><a href="{p.u('revision/')}">Plan your revision</a></li><li><a href="{p.u('exam-technique/')}">Exam technique</a></li></ul></div>
<div><h3>Learning to program</h3><p>Build a real program in every episode, with starter code and a challenge sheet for each one.</p><ul class="links"><li><a href="{p.u('python/')}">Python with Mr P</a></li></ul></div>
<div><h3>Teaching a lesson</h3><p>Find the video for a lesson or a specification point, with a homework quiz for many of them.</p><ul class="links"><li><a href="{p.u('teachers/')}">For teachers</a></li><li><a href="{p.u('teachers/video-map/')}">Curriculum video map</a></li></ul></div>
</div></section>
<section class="wrap sec end"><h2>Recently published</h2>{grid(p, recent[:6])}</section>"""
    p.write(head, main)


def course_guide(p, course):
    g = GUIDES.get(course)
    return f'<section class="wrap sec"><h2>Start with the guide</h2><div class="watch"><div>{p.player(g)}</div></div></section>' if g else ""


def ks3_pages():
    p = Page("ks3/", "KS3 Computing videos for Years 7, 8 and 9 | Mr P Computer Science",
             f"{sum(len(LESSONS[c]) for c in KS3)} short KS3 Computing videos for Years 7, 8 and 9, grouped by unit and in lesson order. Free, with homework quizzes.",
             crumbs=[("", "Home")])
    secs = "".join(
        f'<section class="wrap sec {c}{" end" if c == KS3[-1] else ""}"><h2>{COURSES[c][3]}</h2><p><a href="{p.u(COURSES[c][0])}">See all {len(LESSONS[c])} {COURSES[c][4]} lessons</a></p>'
        f'{unit_list(p, c)}</section>' for c in KS3)
    p.write(p.head("KS3 Computing", "Short videos for every lesson in Years 7, 8 and 9, grouped by unit. Use them in class, for homework or to catch up."), secs)
    for c in KS3:
        course_and_topics(c, [("", "Home"), ("ks3/", "KS3")])


def unit_list(p, c):
    blurbs = unit_blurbs(c)
    out = []
    for t in topics(c):
        blurb = sentence(blurbs[t]) + " " if t in blurbs else ""
        out.append(f'<li><h3><a href="{p.u(topic_path(c, t))}">{e(t)}</a></h3>'
                   f'<p>{e(blurb)}{plural(len(topic_lessons(c, t)), "video")}.</p></li>')
    return f'<ul class="units">{"".join(out)}</ul>'


def whole_papers(p, course=None):
    vids = [v for v in REVISION if course in (None, v["course"])]
    return f'<section class="wrap sec"><h2>Revise a whole paper in one video</h2>{rows(p, vids)}</section>' if vids else ""


def course_and_topics(c, crumbs):
    path, badge, _, name, short = COURSES[c]
    ks3 = c in KS3
    n = len(LESSONS[c])
    word = "unit" if ks3 else "topic"
    title = f"{name} videos (KS3)" if ks3 else f"OCR GCSE Computer Science {short} videos (J277)"
    lead = (f"{plural(n, 'lesson')} in {plural(len(topics(c)), 'unit')}. Work through a unit in order, or jump to the lesson you need."
            if ks3 else f"{plural(n, 'short video')}, covering every specification point from {topics(c)[0][:3]} to {topics(c)[-1][:3]} of J277. Each one explains one idea and shows how it is tested.")
    p = Page(path, f"{title} | Mr P Computer Science",
             (f"{n} free {name} videos in lesson order: {', '.join(topics(c)[:5])} and more." if ks3 else
              f"{n} free videos for OCR J277 {name}, one idea each, in specification order."),
             course=c, crumbs=crumbs, image=GUIDES.get(c))
    paper = ""
    if not ks3:
        ex = exam_videos(paper=c[-1])
        extra = "Section A is worth 50 marks. Section B is worth 30 and asks you to write or refine programs, in OCR Exam Reference Language or a high-level language you know." if c[-1] == "2" else "Every question is mandatory."
        paper = whole_papers(p, c) + (f'<section class="wrap sec"><h2>What the exam looks like</h2><p>1 hour 30 minutes, 80 marks, half of the GCSE. You can’t use a calculator. {extra} '
                 f'<a href="{OCR_PAGE}">Check the details on OCR’s J277 page</a>.</p>{rows(p, ex)}</section>')
    p.write(p.head(name, lead, playlist_link(c), badge),
            f'<section class="wrap sec"><h2>Choose a {word}</h2>{unit_list(p, c)}</section>{paper}{course_guide(p, c)}<div class="end"></div>')
    for t in topics(c):
        topic_page(c, t, crumbs + [(path, short)])


def topic_page(c, t, crumbs):
    ks3 = c in KS3
    vids, short = topic_lessons(c, t), COURSES[c][4]
    path = topic_path(c, t)
    intro = INTROS.get((c, t))
    name = f"{short} {t}" if ks3 else t
    p = Page(path, f"{name} | {'KS3 Computing videos' if ks3 else 'OCR GCSE Computer Science J277'}",
             clip(f"{plural(len(vids), 'free video')} on {t if ks3 else t[4:].lower()} for "
                  f"{short + ' Computing' if ks3 else 'OCR GCSE Computer Science J277, topic ' + t[:3]}, in order: "
                  + "; ".join(v["short_title"] for v in vids[:3]) + " and more."),
             course=c, crumbs=crumbs, image=intro or vids[0])
    blurb = unit_blurbs(c).get(t)
    lead = (e(sentence(blurb)) + " " if blurb else "") + f"{plural(len(vids), 'short video')}, " + (
        "in lesson order." if ks3 else "in specification order, one idea in each.")
    main = ""
    if ks3:
        main += f'<section class="wrap stage"><h2>Lessons</h2>{rows(p, vids)}</section>'
    else:
        refs = sorted({v["spec_refs"][0] for v in vids})
        for r in refs:
            main += (f'<section class="wrap stage" id="s{r.replace(".", "-")}"><h2><span class="ref">J277 {r}</span>{e(SITE["spec_points"].get(r, t))}</h2>'
                     f'{rows(p, [v for v in vids if v["spec_refs"][0] == r])}</section>')
        ex = exam_videos(prefix=t[:3], paper=t[0])
        if ex:
            main += f'<section class="wrap stage"><h2>Exam technique for this topic</h2>{rows(p, ex)}</section>'
        if t[:3] in ("2.2", "2.3"):
            main += (f'<section class="wrap stage"><h2>Practise by building programs</h2><p style="margin-top:1rem">The Python course teaches these ideas in code, '
                     f'with starter files and a challenge sheet for each episode. <a href="{p.u("python/")}">Go to Python with Mr P</a></p></section>')
    if intro:
        main = f'<section class="wrap watch"><div>{p.player(intro)}</div><div><h2 style="margin-top:0">What you will learn</h2>{ul(intro["learning_objectives"])}</div></section>' + main
    ts = topics(c)
    i = ts.index(t)
    main += pager(p, (topic_path(c, ts[i - 1]), ts[i - 1]) if i else None,
                  (topic_path(c, ts[i + 1]), ts[i + 1]) if i + 1 < len(ts) else None, "unit" if ks3 else "topic")
    p.write(p.head(t, lead, playlist_link(c, t), COURSES[c][1]), main)


def ul(items):
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>" if items else ""


def pager(p, prev, nxt, word):
    a = f'<a href="{p.u(prev[0])}"><span>Previous {word}</span>{e(prev[1])}</a>' if prev else ""
    b = f'<a class="next" href="{p.u(nxt[0])}"><span>Next {word}</span>{e(nxt[1])}</a>' if nxt else ""
    return f'<div class="wrap end"><nav class="pager" aria-label="Previous and next {word}">{a}{b}</nav></div>'


def episode_files(n):
    f = f"{PY}ep{n:02d}/ep{n:02d}"
    return [(f"{f}_starter.py", "Starter code"), (f"{f}-challenge-sheet.pdf", "Challenge sheet (PDF)"),
            (f"{f}_debugging_example_FAULTY.py", "Debugging example"), (f"{f}-student-files.zip", "All three as one download (ZIP)")], [
            (f"{f}-teacher-guide.pdf", "Teacher guide (PDF)"), (f"{f}-solutions-explained.pdf", "Solutions explained (PDF)"),
            (f"{f}-teacher-files.zip", "Everything for this episode (ZIP)")]


def file_list(items):
    return '<ul class="plain">' + "".join(f'<li><a href="{u}">{t}</a></li>' for u, t in items) + "</ul>"


def watch_pages():
    for c in COURSES:
        seq = ordered(c)
        path, badge, _, name, short = COURSES[c]
        for v in seq + [r for r in REVISION if r["course"] == c]:
            crumbs = [("", "Home")]
            whole = v["kind"] == "revision"
            i = None if whole else seq.index(v)
            if whole:
                crumbs += [("revision/", "Revision")]
                where = f"{short} revision"
            elif c in KS3:
                crumbs += [("ks3/", "KS3"), (path, short), (topic_path(c, v["topic"]), v["topic"])]
                where = f"{short} {v['topic']}"
            elif c in PAPERS:
                crumbs += [("gcse/", "GCSE"), (path, short), (topic_path(c, v["topic"]), v["topic"])]
                where = f"OCR GCSE J277 {v['spec_refs'][0]}"
            else:
                crumbs += [(path, name.split(":")[0])]
                where = f"GCSE Python episode {v['lesson_number']}" if c == "gcse-python" else "OCR J277 exam technique"
            desc = clip(f"{v['summary']} {where}. Free video, {mins(v['duration_seconds'])}.") if v["summary"] else f"{v['short_title']}. {where}."
            p = Page(path_of(v), f"{v['short_title']} | {where}", desc, course=c, crumbs=crumbs, image=v,
                     ld=[video_ld(v, desc)])
            left = p.player(v)
            if v["summary"]:
                left += f'<p>{e(v["summary"])}</p>'
            if v["chapters"]:
                left += "<h2>In this video</h2><ol class=plain>" + "".join(
                    f'<li><a href="https://www.youtube.com/watch?v={v["id"]}&amp;t={seconds(ch["start"])}s"><span class="time">{ch["start"]}</span>{e(ch["title"])}</a></li>'
                    for ch in v["chapters"]) + "</ol>"
            right = ""
            if v["learning_objectives"]:
                right += f'<h2>{"What this video covers" if c in KS3 else "What you will learn"}</h2>{ul(v["learning_objectives"])}'
            if v["key_words"]:
                right += '<h2>Key words</h2><ul class="words">' + "".join(f"<li>{e(k)}</li>" for k in v["key_words"]) + "</ul>"
            if quiz(v):
                right += (f'<h2>Homework quiz</h2><p><a href="{e(quiz(v))}">Open the quiz on Blooket</a></p>'
                          '<p class="note">Teachers can copy it for their own class. Blooket is a separate website and may ask you to sign in.</p>')
            if c == "gcse-python":
                student, teacher = episode_files(v["lesson_number"])
                right += f"<h2>Files for this episode</h2>{file_list(student)}<h2>For teachers</h2>{file_list(teacher)}"
            shorts = [SHORTS[s] for s in v["related_short_ids"] or [] if s in SHORTS]
            if shorts:
                right += "<h2>In under a minute</h2><ul class=plain>" + "".join(
                    f'<li><a href="https://www.youtube.com/shorts/{s["id"]}">{e(re.sub(r"\s*#\w+", "", s["short_title"]))}</a> <span class="meta">YouTube Short</span></li>' for s in shorts) + "</ul>"
            ex = exam_videos(paper=c[-1]) if whole else exam_videos(prefix=v["spec_refs"][0]) if c in PAPERS else []
            if ex:
                right += "<h2>Exam technique</h2><ul class=plain>" + "".join(
                    f'<li><a href="{p.u(path_of(x))}">{e(x["short_title"])}</a></li>' for x in ex) + "</ul>"
            ocr = [r["url"] for r in v["resources"] or [] if r["type"] == "source"]
            if ocr and c == "exam-technique":
                right += "<h2>From OCR</h2><ul class=plain>" + "".join(
                    f'<li><a href="{e(u)}">{ocr_name(u)}</a></li>' for u in dict.fromkeys(ocr)) + "</ul>"
            pub = f'<p class="note">Published {date(v["published_at"])}.</p>'
            if whole:
                right += "<h2>Topic by topic</h2><ul class=plain>" + "".join(
                    f'<li><a href="{p.u(topic_path(c, t))}">{e(t)}</a></li>' for t in topics(c)) + "</ul>"
            around = (None, None) if whole else (seq[i - 1] if i else None, seq[i + 1] if i + 1 < len(seq) else None)
            nb = [(path_of(x), x["short_title"]) if x else None for x in around]
            p.write(p.head(v["short_title"], badge=badge),
                    f'<div class="wrap watch"><div>{left}{pub}</div><aside aria-label="About this video">{right}</aside></div>' + pager(p, *nb, "video"))


def ocr_name(url):
    """'753234-examiners-report-computer-systems.pdf' -> a readable, distinct name."""
    m = re.search(r"/(\d+)-([^/]+)\.pdf", url)
    return f"{sentence(m[2].replace('-', ' '))[:-1]} (OCR document {m[1]}, PDF)" if m else "OCR source document"


def gcse_page():
    p = Page("gcse/", "OCR GCSE Computer Science J277 videos | Mr P Computer Science",
             "Free videos for every point on the OCR GCSE Computer Science (J277) specification, plus a Python course and exam technique.",
             crumbs=[("", "Home")], image=GUIDES.get("gcse-paper-1"))
    secs = "".join(f'<section class="wrap sec {c}"><h2>{COURSES[c][3]}</h2><p><a href="{p.u(COURSES[c][0])}">See the whole of {COURSES[c][4]}</a></p>{unit_list(p, c)}</section>' for c in PAPERS)
    secs += f"""<section class="wrap sec end"><h2>Alongside the topics</h2><div class="cols">
<div class="gcse-python"><h3><a href="{p.u('python/')}">Python with Mr P</a></h3><p>Learn to program from the beginning, building something in every episode.</p></div>
<div class="exam-technique"><h3><a href="{p.u('exam-technique/')}">Exam Technique Masterclass</a></h3><p>{len(LESSONS['exam-technique'])} videos on how marks are won and lost.</p></div>
<div><h3><a href="{p.u('revision/')}">Revision</a></h3><p>How to put the videos together into a revision plan.</p></div></div></section>"""
    p.write(p.head("OCR GCSE Computer Science", "Videos for every point on the J277 specification, in order. Each one explains a single idea and shows how it is tested."), secs)


def python_page():
    c = "gcse-python"
    eps, total = LESSONS[c], SITE["python_episodes_planned"]
    p = Page("python/", "GCSE Python course for beginners | Python with Mr P",
             f"Learn Python for GCSE from scratch. {len(eps)} free video episodes so far, each with starter code, a challenge sheet and worked solutions.",
             course=c, crumbs=[("", "Home")], image=GUIDES.get(c) or eps[0])
    todo = "" if len(eps) >= total else (
        f'<p style="margin-top:1rem">Episodes {len(eps) + 1} to {total} are not published yet. Their files are ready on the <a href="{PY}">course files page</a>.</p>')
    main = f"""{course_guide(p, c)}
<section class="wrap sec"><h2>Episodes</h2>{rows(p, eps)}{todo}</section>
<section class="wrap sec end"><h2>Files for the whole course</h2><div class="cols two">
<div><h3>Students</h3><ul class="plain" style="padding:0"><li><a href="{PY}">Files for every episode</a></li><li><a href="{PY}series/setup-guide-python-and-thonny.pdf">Setup guide: Python and Thonny (PDF)</a></li><li><a href="{PY}downloads/python-with-mr-p-student-files.zip">All student files (ZIP)</a></li></ul></div>
<div><h3>Teachers</h3><ul class="plain" style="padding:0"><li><a href="{PY}series/course-plan.pdf">Course plan with J277 links (PDF)</a></li><li><a href="{PY}downloads/python-with-mr-p-teacher-files.zip">All teacher files (ZIP)</a></li></ul></div></div></section>"""
    p.write(p.head("Python with Mr P", "Learn to program from scratch. Watch an episode, build the program with me, then try the challenge sheet on your own.",
                   f'<a class="btn" href="{p.u(path_of(eps[0]))}">Start episode 1</a><a href="{PY}">Get the course files</a>' + playlist_link(c), "PY"), main)


def exam_page():
    c = "exam-technique"
    vids = LESSONS[c]
    p = Page("exam-technique/", "OCR J277 exam technique videos | Mr P Computer Science",
             f"{len(vids)} free videos on OCR GCSE Computer Science exam technique: command words, the 8-mark question, Section B code, trace tables and common mistakes.",
             course=c, crumbs=[("", "Home")], image=vids[0])
    main = f"""<section class="wrap sec"><h2>All {len(vids)} videos</h2>{rows(p, vids)}</section>
<section class="wrap sec end"><h2>Practise with the real thing</h2><p>OCR publishes past papers, mark schemes and examiners’ reports. <a href="{OCR_PAGE}">Find them from OCR’s J277 page</a>.</p></section>"""
    p.write(p.head("Exam Technique Masterclass", "You can know the content and still lose marks. These videos show how marks are won and lost on both papers.", playlist_link(c), "EX"), main)


def revision_page():
    p = Page("revision/", "OCR GCSE Computer Science J277 revision | Mr P Computer Science",
             "How to revise OCR GCSE Computer Science J277 with free short videos: check a topic, practise questions, then sharpen your exam technique.",
             crumbs=[("", "Home")])
    ex = {v["lesson_number"]: v for v in LESSONS["exam-technique"]}
    lists = "".join(f'<div class="{c}"><h3>{COURSES[c][3]}</h3><ul class="plain" style="padding:0">' + "".join(
        f'<li><a href="{p.u(topic_path(c, t))}">{e(t)}</a></li>' for t in topics(c)) + "</ul></div>" for c in PAPERS)
    last = [ex[n] for n in (11, 7, 5, 12) if n in ex]
    main = whole_papers(p) + f"""<section class="wrap sec"><h2>How to use the videos</h2><div class="cols">
<div><h3>Find the gap</h3><p>Choose a topic below. Before you press play, write down what you already know about it.</p></div>
<div><h3>Watch, then close it</h3><p>Watch one video, then explain the idea in your own words without looking. Go back to the part you missed.</p></div>
<div><h3>Answer a question</h3><p>Try an exam question on the same topic and mark it with the mark scheme. OCR publishes both on <a href="{OCR_PAGE}">its J277 page</a>.</p></div></div></section>
<section class="wrap sec"><h2>Topics</h2><div class="cols two">{lists}</div></section>
<section class="wrap sec end exam-technique"><h2>Close to the exam</h2>{rows(p, last)}<p style="margin-top:1rem"><a href="{p.u('exam-technique/')}">See every exam technique video</a></p></section>"""
    p.write(p.head("GCSE revision", "Short videos work best when you do something after each one. Here is a simple way to use them for OCR J277."), main)


def teacher_pages():
    quizzes = sum(1 for v in VIDEOS if quiz(v))
    p = Page("teachers/", "Computer science videos for teachers | Mr P Computer Science",
             "How to use Mr P Computer Science videos for lessons, homework and cover. Includes a curriculum video map for KS3 and OCR J277. Free, no sign-up.",
             crumbs=[("", "Home")])
    main = f"""<section class="wrap sec"><h2>Find the right video quickly</h2><div class="cols">
<div><h3><a href="{p.u('teachers/video-map/')}">Curriculum video map</a></h3><p>Every lesson video by unit or J277 specification point, on one page you can print or download as a spreadsheet.</p></div>
<div><h3><a href="{p.u('videos/')}">Find a video</a></h3><p>Search by topic, key word or specification reference, such as 1.2.4.</p></div>
<div><h3><a href="{PY}">Python course files</a></h3><p>Teacher guides, starter code, challenge sheets and explained solutions for all {SITE['python_episodes_planned']} episodes.</p></div></div></section>
<section class="wrap sec"><h2>Ways to use them</h2><div class="cols">
<div><h3>In the lesson</h3><p>Most videos are under four minutes, so one works as a starter or to explain a single idea. Pause before the answer and ask the class.</p></div>
<div><h3>For homework</h3><p>Set the page for one video. {quizzes} of them have a homework quiz on Blooket that you can copy for your own class.</p></div>
<div><h3>Catching up</h3><p>Send a student who missed a lesson to that unit’s page, where the videos are in lesson order.</p></div></div></section>
<section class="wrap sec"><h2>If computing isn’t your main subject</h2><p>Watch the video for the lesson before you teach it. Each one explains one idea in plain language, and most pages list the key words. For GCSE, the videos also show how the idea is tested.</p><p>If programming is new to you, <a href="{p.u('python/')}">Python with Mr P</a> starts from the beginning, and each episode has a teacher guide.</p></section>
<section class="wrap sec end"><h2>If your school blocks YouTube</h2><p>The pages, key words and course files on this site don’t need YouTube, but the videos do. If they don’t play, ask your network team to allow <strong>youtube.com</strong> and <strong>youtube-nocookie.com</strong> for staff, and check on a student account before you set one in class.</p></section>"""
    p.write(p.head("For teachers", "Use the videos in lessons, for homework or for cover. They are free, and nobody needs an account on this site."), main)

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(["Course", "Unit or topic", "J277 reference", "Lesson", "Video", "Length", "Page", "YouTube", "Homework quiz"])
    p = Page("teachers/video-map/", "Curriculum video map: KS3 and OCR J277 | Mr P Computer Science",
             "Every Mr P Computer Science lesson video mapped to its KS3 unit or OCR J277 specification point, with length and homework quiz.",
             crumbs=[("", "Home"), ("teachers/", "Teachers")])
    secs = ""
    for c in COURSES:
        gcse = c in PAPERS
        body = ""
        for v in ordered(c):
            ref = ", ".join(v["spec_refs"] or []) if c in PAPERS + ["gcse-python"] else ""
            first = ref if gcse else v["topic"] if c in KS3 else str(v["lesson_number"])
            q = quiz(v)
            body += (f'<tr><td>{e(first)}</td><td><a href="{p.u(path_of(v))}">{e(v["short_title"])}</a></td><td class="n">{mins(v["duration_seconds"])}</td>'
                     + (f'<td>{f"<a href={chr(34)}{e(q)}{chr(34)}>Quiz<span class=vh> for {e(v["short_title"])}</span></a>" if q else "None"}</td>' if c in KS3 or gcse else "") + "</tr>")
            w.writerow([COURSES[c][3], v["topic"], ref, v["lesson_number"], v["short_title"], mins(v["duration_seconds"]),
                        BASE + path_of(v), f"https://www.youtube.com/watch?v={v['id']}", q or ""])
        col = "J277 point" if gcse else "Unit" if c in KS3 else "Number"
        secs += (f'<section class="wrap sec {c}" id="{c}"><h2>{COURSES[c][3]}</h2><div class="scroll" tabindex="0" role="region" aria-label="{e(COURSES[c][3])} videos"><table><caption class="vh">{e(COURSES[c][3])} videos</caption>'
                 f'<thead><tr><th scope="col">{col}</th><th scope="col">Video</th><th scope="col">Length</th>{"<th scope=col>Homework quiz</th>" if c in KS3 or gcse else ""}</tr></thead><tbody>{body}</tbody></table></div></section>')
    pages["teachers/video-map/video-map.csv"] = "\ufeff" + buf.getvalue()
    jump = "".join(f'<a href="#{c}">{COURSES[c][4]}</a>' for c in COURSES)
    p.write(p.head("Curriculum video map", "Every lesson video, by unit or specification point.",
                   f'<a class="btn" href="{p.u("teachers/video-map/video-map.csv")}">Download as a spreadsheet (CSV)</a>{jump}'), secs + '<div class="end"></div>')


def videos_page():
    p = Page("videos/", "Find a video | Mr P Computer Science",
             "Search every Mr P Computer Science lesson by topic, key word or OCR J277 specification reference.", crumbs=[("", "Home")])
    opts = "".join(f'<option value="{c}">{COURSES[c][4]}</option>' for c in COURSES)
    out = ""
    for c in COURSES:
        items = ""
        for v in ordered(c) + [r for r in REVISION if r["course"] == c]:
            s = " ".join([v["short_title"], v["topic"] or "", COURSES[c][3], *(v["spec_refs"] or []), *(v["key_words"] or []),
                          *v["learning_objectives"], *(ch["title"] for ch in v["chapters"] or [])]).lower()
            where = v["topic"] if c in KS3 or c in PAPERS else f"{COURSES[c][4]} {v['lesson_number']}"
            items += (f'<li data-course="{c}" data-s="{e(s)}"><a href="{p.u(path_of(v))}">{e(v["short_title"])}</a>'
                      f'<span class="meta">{e(where)}</span></li>')
        out += f'<section class="wrap stage {c}" data-group><h2>{COURSES[c][3]}</h2><ul class="results">{items}</ul></section>'
    main = (f'<div class="wrap"><form class="filters" hidden role="search"><div><label for="q">Words or specification reference</label><input id="q" type="search" autocomplete="off"></div>'
            f'<div><label for="course">Course</label><select id="course"><option value="">All courses</option>{opts}</select></div></form>'
            f'<p id="count" role="status" class="meta" style="margin-top:1rem"></p></div>{out}<div class="end"></div>')
    p.write(p.head("Find a video", "Every lesson on the channel, by course."), main)


def about_and_privacy():
    p = Page("about/", "About Mr P Computer Science",
             "Who makes the Mr P Computer Science videos, what they cover and what they are for.", crumbs=[("", "Home")])
    v = f'<div>{p.player(TRAILER)}</div>' if TRAILER else ""
    p.write(p.head("About", "Free computer science videos, by a practising computer science teacher."),
            f"""<div class="wrap watch end">{v}<div>
<p>I make short videos that explain one idea at a time. They cover KS3 Computing, OCR GCSE Computer Science (J277) and learning to program in Python.</p>
<p>They are for students who are learning, catching up or revising, and for teachers who want something reliable to use in a lesson or set for homework, including teachers whose main subject isn’t computing.</p>
<p>Everything is free. This site is an index to the videos, so you can find the right one quickly.</p>
<p>This is my own independent work. It isn’t affiliated with or endorsed by OCR, Teach Computing, NCCE or any school or trust. Always check the current specification on <a href="{OCR_PAGE}">OCR’s website</a>.</p></div></div>""")
    p = Page("privacy/", "Privacy | Mr P Computer Science",
             "This site has no accounts, adverts, analytics or cookies of its own. YouTube is contacted only when you choose to load a video.", crumbs=[("", "Home")])
    p.write(p.head("Privacy"), """<div class="wrap sec end"><h2>What this site collects</h2><p>Nothing. There are no accounts, forms that send data, adverts, analytics or cookies set by this site. Search on the Find a video page happens in your browser.</p>
<h2>YouTube</h2><p style="margin-top:.8rem">Nothing is requested from YouTube until you choose to load a video or follow a link. The player uses YouTube’s privacy-enhanced address, youtube-nocookie.com. Once you load it, YouTube can receive information such as your IP address, under Google’s own privacy policy.</p>
<h2>Hosting and other links</h2><p style="margin-top:.8rem">The site is hosted by GitHub Pages, and GitHub may log visitors’ IP addresses for security. Links to OCR and Blooket go to separate websites with their own policies.</p></div>""")


def not_found():
    p = Page("404.html", "Page not found | Mr P Computer Science", "That page doesn’t exist.", absolute=True)
    p.write(p.head("That page isn’t here", "The address may have changed. Try searching for the topic instead.",
                   f'<a class="btn" href="{p.u("videos/")}">Find a video</a><a href="{p.u()}">Go to the home page</a>'), "")


def build(out):
    global VERSION
    VERSION = hashlib.sha256((ROOT / "static/style.css").read_bytes() + (ROOT / "static/site.js").read_bytes()).hexdigest()[:8]
    pages.clear()
    for fn in (home, ks3_pages, gcse_page, python_page, exam_page, revision_page, teacher_pages, videos_page,
               watch_pages, about_and_privacy, not_found):
        fn()
    for c in PAPERS:
        course_and_topics(c, [("", "Home"), ("gcse/", "GCSE")])
    SLUGS_FILE.write_text(json.dumps(SLUGS, indent=1) + "\n", "utf-8")
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "static", out)
    for path, text in pages.items():
        target = out / (path + "index.html" if path == "" or path.endswith("/") else path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, "utf-8", newline="")
    urls = "".join(f"<url><loc>{BASE}{p}</loc></url>\n" for p in sorted(pages) if p == "" or p.endswith("/"))
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     f"{urls}<url><loc>{PY}</loc></url>\n</urlset>\n", "utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", "utf-8")
    (out / ".nojekyll").touch()
    print(f"{sum(p == '' or p.endswith(('/', '.html')) for p in pages)} pages in {out}")


VERSION = ""
if __name__ == "__main__":
    build(ROOT / "dist")
