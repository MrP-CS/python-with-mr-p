#!/usr/bin/env python3
"""Copy the public fields of the channel catalogue into this repository.

    python3 tools/import_catalogue.py /path/to/catalogue.json
    python3 tools/import_catalogue.py /path/to/catalogue.json --refresh-thumbs

Only the fields listed here are copied, so nothing private can arrive by
accident. Learning objectives that were inferred, not published by Mr P, are
left out until a teacher has checked them. Missing thumbnails are downloaded
(needs Pillow); the site build itself needs only the standard library.
"""
import io
import json
import pathlib
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIDEO = ("id title short_title format kind course year_group papers spec_refs topic lesson_number sequence "
         "summary key_words chapters playlist_ids related_short_ids resources published_at duration_seconds").split()
PLAYLIST = "id title description video_ids".split()


def thumbnail(vid, refresh):
    out = ROOT / "static" / "thumbs" / f"{vid}.webp"
    if out.exists() and not refresh:
        return
    from PIL import Image
    for name in ("maxresdefault", "hqdefault"):
        try:
            raw = urllib.request.urlopen(f"https://i.ytimg.com/vi/{vid}/{name}.jpg", timeout=30).read()
            break
        except urllib.error.HTTPError:
            continue
    else:
        sys.exit(f"No thumbnail for {vid}")
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    crop = round(w * 9 / 16)  # hqdefault is 4:3 with black bars
    if crop < h:
        im = im.crop((0, (h - crop) // 2, w, (h + crop) // 2))
    out.parent.mkdir(exist_ok=True)
    im.resize((640, 360), Image.LANCZOS).save(out, "WEBP", quality=72, method=6)


def main(src, refresh=False):
    cat = json.loads(pathlib.Path(src).read_text("utf-8"))
    videos = []
    for v in cat["videos"]:
        if v["status"] != "public":
            continue
        row = {k: v.get(k) for k in VIDEO}
        published = v.get("learning_objectives_source") == "published_description"
        row["learning_objectives"] = v["learning_objectives"] if published else []
        # Shorts are only ever linked from their lesson, so keep them small.
        videos.append({k: row[k] for k in ("id", "title", "short_title", "format", "kind", "course")}
                      if v["format"] == "short" else row)
    data = {"generated_at": cat["generated_at"],
            "playlists": [{k: p[k] for k in PLAYLIST} for p in cat["playlists"]],
            "videos": videos}
    (ROOT / "data" / "catalogue.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    full = [v["id"] for v in videos if v["format"] == "video"]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda vid: thumbnail(vid, refresh), full))
    print(f"{len(videos)} public entries, {len(full)} full videos")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--refresh-thumbs"]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], "--refresh-thumbs" in sys.argv)
