# Mr P Computer Science website

A static site that organises the videos on [Mr P Computer Science](https://www.youtube.com/@MrPCompSci) by course, unit and OCR J277 specification point. The Python with Mr P files stay where they are, in the `python-with-mr-p` repository, and this site links to them.

**Status: draft, not published.** It is planned for `https://mrp-cs.github.io/`, in its own repository called `MrP-CS.github.io`. Do not merge this folder into `main` of `python-with-mr-p`: GitHub Pages would publish the source files under the course's address.

## Update it

```
python3 tools/import_catalogue.py /path/to/catalogue.json   # new or changed videos (needs Pillow)
python3 build.py                                            # writes dist/
python3 tests/check.py --live                               # must pass before publishing
```

Add `--refresh-thumbs` to the first command after thumbnails change on YouTube.

| File | What it holds |
|---|---|
| `data/site.json` | Site address, featured videos, KS3 unit order, J277 headings |
| `data/catalogue.json` | Public video facts, written by the import. Don't edit it by hand |
| `data/slugs.json` | The address of each video's page. An address never changes once it is here, even if the video is retitled |
| `build.py` | Page templates |
| `static/` | Styles, script, fonts, logo and thumbnails |

## Rules it follows

- Nothing is requested from YouTube until a visitor loads a video. Playback starts with YouTube's own play button, never automatically.
- No analytics, cookies or accounts.
- Learning objectives that were inferred, not published by Mr P, are left out until he has checked them.
- Only resources that exist are listed.

## Undo a change

Revert the commit on `main`. The workflow in `.github/workflows/publish.yml` then publishes the previous version. It has not been run yet.

Fonts: Inter, SIL Open Font Licence. Independent resource, not affiliated with or endorsed by OCR.
