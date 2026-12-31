"""Builds the website in docs/ from content/, pdfs/ and the links file.

    py build.py

Text is copied from the JSON exactly as written: it is never edited or
Unicode-normalized, only escaped for HTML.
"""

import hashlib
import html
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import quote

try:
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import PyPdfError
except ImportError:
    sys.exit("BUILD STOPPED: this needs pypdf, which joins the PDFs. To install it: py -m pip install pypdf")

import introduction

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
PDFS = ROOT / "pdfs"
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
LINKS_FILE = ROOT / "yafeh-shaah-achas-classes.json"
SOURCES_FILE = ROOT / "sefaria-links.json"

SITE_NAME = "Yafeh Sha'ah Achas"
PRINTED_IN = "Maamarei Admur HaEmtzai, Kuntreisim, pp. 241-256"
EMAIL = "roovyshapiro@gmail.com"
SITE = "https://roovyshapiro.github.io/maamer-yafeh-shaah-achas/"
REPO = "https://github.com/roovyshapiro/maamer-yafeh-shaah-achas"
# The form at formspree.io that emails the notes to EMAIL, for example "abcdwxyz". It is not a secret.
FORM_ID = "xkjbejyn"
LINKEDIN = "https://www.linkedin.com/in/roovyshapiro/"
FEEDBACK_TITLE = "Comments? Suggestions? Found a mistake?"
# A lightbulb.
REPORT_ICON = (
    '<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M9 17.5c0-2-.8-3-1.8-4.2a6.3 6.3 0 1 1 9.6 0c-1 1.2-1.8 2.2-1.8 4.2z"/>'
    '<path d="M9.7 20.2h4.6M10.8 22.6h2.4"/></svg>'
)
ORIGINAL_PDF = "Yafeh Shaah Achas - Original printed maamar.pdf"
# The introduction and every write-up in one file. The build makes it from the PDFs in pdfs/.
COMPLETE_PDF = "Yafeh Shaah Achas - Introduction and all classes.pdf"
# Its cover: a page with the notices, and on its back the list of classes.
COVER_PDF = "Yafeh Shaah Achas - Cover.pdf"
COVER_PAGES = 2
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
# These are on the welcome page and on the cover.
ABOUT_MAAMAR = "The Mishnah says that one hour of teshuvah and good deeds in this world is better than all the life of the World to Come (Avos 4:17). The Mitteler Rebbe, Rabbi DovBer, the second Rebbe of Chabad, opens this maamar with that line. To explain it, he reads Amalek and the seven nations of Canaan as forces inside a person. He asks what we are really looking for when we can't let go of something, and how that can heal."
DRAFT_NOTICE = "This is not an official production of TheYeshiva.net. Rabbi YY Jacobson has not yet reviewed it or authorized it to be shared publicly."

# Pages 251 to 254 of the printed maamar have two versions side by side. The first
# begins with Class 13. The second is in the Class 19 file, between these two markers.
FIRST_VERSION_CLASS = 13
SECOND_VERSION_CLASS = 19
SECOND_VERSION_MARK = "[Second version:]"
LAST_SECTION_MARK = "[The last section:]"
# These classes read the whole maamar again, so the maamar page leaves their text out.
REVIEW_CLASSES = {20, 21}

TOP_FIELDS = {
    "title_he", "title_en", "subtitle", "footer", "file_name", "intro",
    "passages", "recap_title", "recap", "next", "printed",
}
# Number of items in each block, counting the type itself.
BLOCK_SIZES = {"h": 2, "p": 2, "q": 2, "lead": 2, "box": 4, "chart": 2}
# How to turn a normal link into a player: the link's ID, then the player address.
PLAYERS = [
    ("youtube", "Watch here", r"(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)([\w-]{11})",
     "https://www.youtube-nocookie.com/embed/{}?autoplay=1"),
    ("spotify", "Listen here", r"open\.spotify\.com/episode/(\w+)",
     "https://open.spotify.com/embed/episode/{}"),
]
LINK_BUTTONS = [("theyeshiva", "TheYeshiva.net"), ("youtube", "YouTube"), ("spotify", "Spotify")]


class BuildError(Exception):
    """A problem in the content that the owner needs to see."""


# ---------- Reading and checking ----------

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BuildError(f"Cannot read {path.name}: {error}")


def check_fields(where, item, required, optional=()):
    missing = set(required) - set(item)
    unknown = set(item) - set(required) - set(optional)
    if missing:
        raise BuildError(f"{where}: missing {', '.join(sorted(missing))}")
    if unknown:
        raise BuildError(f"{where}: unknown field {', '.join(sorted(unknown))}")


def check_write_up(name, data):
    check_fields(name, data, TOP_FIELDS)
    for item in data["intro"]:
        if len(item) != 2:
            raise BuildError(f"{name}: an intro item is not [heading, text]")
    for number, passage in enumerate(data["passages"], 1):
        where = f"{name}, passage {number}"
        check_fields(where, passage, {"maamar", "explain"})
        for entry in passage["maamar"]:
            check_fields(where, entry, {"he", "en"}, {"source"})
        for block in passage["explain"]:
            kind = block[0]
            if kind not in BLOCK_SIZES:
                raise BuildError(f"{where}: unknown block type '{kind}'")
            if len(block) != BLOCK_SIZES[kind]:
                raise BuildError(f"{where}: a '{kind}' block has {len(block)} items, expected {BLOCK_SIZES[kind]}")
    if not (PDFS / data["file_name"]).is_file():
        raise BuildError(f"{name}: there is no PDF named '{data['file_name']}' in pdfs/")


def load_sources():
    """The Sefaria address of each source, from sefaria-links.json."""
    sources = read_json(SOURCES_FILE)
    for label, items in sources.items():
        for item in items:
            check_fields(f"{SOURCES_FILE.name}, '{label}'", item, {"text", "url"}, {"classes"})
            if not item["url"].startswith("https://www.sefaria.org/"):
                raise BuildError(f"{SOURCES_FILE.name}, '{label}': '{item['url']}' is not a Sefaria address")
    return sources


def page_sources(page, sources):
    """The Sefaria links for one page. "classes" is for a source that means a different place in each class."""
    name = page["file"].removeprefix("class-").removesuffix(".html")
    found = {}
    for passage in page["data"]["passages"]:
        labels = [entry["source"] for entry in passage["maamar"] if entry.get("source")]
        labels += [block[1] for block in passage["explain"] if block[0] == "box"]
        for label in labels:
            items = sources.get(label)
            here = [item for item in items or [] if name in item.get("classes", [name])]
            if items is None or (items and not here):
                print(f"{page['label']}: '{label}' is not in {SOURCES_FILE.name}, so it has no link")
            found[label] = here
    return found


def load_pages():
    """One page per write-up, plus one for each class that has no write-up."""
    if not (PDFS / ORIGINAL_PDF).is_file():
        raise BuildError(f"The scan of the printed maamar, '{ORIGINAL_PDF}', is not in pdfs/")
    if not (PDFS / introduction.PDF).is_file():
        raise BuildError(f"The PDF of the introduction, '{introduction.PDF}', is not in pdfs/")

    classes = {}
    for entry in read_json(LINKS_FILE)["classes"]:
        if entry["number"] in classes:
            raise BuildError(f"The links file has two entries for class {entry['number']}")
        classes[entry["number"]] = entry

    pages, covered = [], set()
    for path in CONTENT.glob("*.json"):
        match = re.fullmatch(r"class-(\d+(?:-\d+)*)-content\.json", path.name)
        if not match:
            raise BuildError(f"content/{path.name}: expected a name like class-7-content.json")
        numbers = [int(n) for n in match[1].split("-")]
        for number in numbers:
            if number not in classes:
                raise BuildError(f"{path.name}: class {number} is not in the links file")
            if number in covered:
                raise BuildError(f"{path.name}: class {number} already has a write-up in another file")
            covered.add(number)
        data = read_json(path)
        check_write_up(path.name, data)
        pages.append({"numbers": numbers, "data": data})

    pages += [{"numbers": [n], "data": None} for n in classes if n not in covered]
    pages.sort(key=lambda page: page["numbers"][0])
    sources = load_sources()
    for page in pages:
        numbers = page["numbers"]
        page["classes"] = [classes[n] for n in numbers]
        page["file"] = f"class-{'-'.join(map(str, numbers))}.html"
        page["label"] = ("Class " if len(numbers) == 1 else "Classes ") + " and ".join(map(str, numbers))
        page["sources"] = page_sources(page, sources) if page["data"] else {}
    return pages


# ---------- Turning text into HTML ----------

HEBREW_PHRASE = re.compile(r"[\u0590-\u05FF](?:[\u0590-\u05FF\s\"'.,()\[\]-]*[\u0590-\u05FF])?")


def text(value):
    """English text. Any Hebrew phrase inside it is marked as Hebrew."""
    return HEBREW_PHRASE.sub(
        lambda m: f'<span class="he" lang="he" dir="rtl">{m[0]}</span>',
        html.escape(value, quote=False),
    )


def hebrew(value, tag="p", extra=""):
    return f'<{tag} class="he{extra}" lang="he" dir="rtl">{html.escape(value, quote=False)}</{tag}>'


def link(page_file, label, attributes=""):
    return f'<a href="{page_file}"{attributes}>{label}</a>'


def source_html(label, sources):
    """A source line, with each part that is on Sefaria as a link. assets/sources.js adds the previews."""
    done, rest = "", label
    for item in sources.get(label, []):
        before, found, rest = rest.partition(item["text"])
        if not found:
            raise BuildError(f"{SOURCES_FILE.name}: '{item['text']}' is not in the source line '{label}'")
        done += text(before) + new_tab(item["url"], text(found), ' class="sefaria"')
    return done + text(rest)


def maamar_entry(entry, sources):
    source = f'\n<p class="source">{source_html(entry["source"], sources)}</p>' if entry.get("source") else ""
    return (
        f'<div class="pair">\n{hebrew(entry["he"])}\n'
        f'<div class="en"><p>{text(entry["en"])}</p>{source}</div>\n</div>'
    )


def chart(rows):
    head, *body = rows
    header = "".join(f'<th role="columnheader" scope="col">{text(cell)}</th>' for cell in head)
    lines = []
    for row in body:
        cells = f'<th role="rowheader" scope="row">{text(row[0])}</th>'
        for title, cell in zip(head[1:], row[1:], strict=True):
            cells += f'<td role="cell" data-label="{html.escape(title)}">{text(cell)}</td>'
        lines.append(f'<tr role="row">{cells}</tr>')
    return (
        f'<table role="table">\n<thead role="rowgroup"><tr role="row">{header}</tr></thead>\n'
        f'<tbody role="rowgroup">\n' + "\n".join(lines) + "\n</tbody>\n</table>"
    )


def block_html(block, sources):
    kind, *parts = block
    if kind == "h":
        return f"<h2>{text(parts[0])}</h2>"
    if kind == "q":
        return f"<h3>{text(parts[0])}</h3>"
    if kind == "p":
        return f"<p>{text(parts[0])}</p>"
    if kind == "lead":
        return f'<p class="lead">{text(parts[0])}</p>'
    if kind == "box":
        reference, he, en = parts
        return (
            f'<blockquote class="box">\n<p class="reference">{source_html(reference, sources)}</p>\n'
            f'<div class="pair">\n{hebrew(he)}\n<div class="en"><p>{text(en)}</p></div>\n</div>\n</blockquote>'
        )
    if kind == "chart":
        return chart(parts[0])
    raise BuildError(f"Unknown block type '{kind}'")


def passage_html(number, passage, sources):
    maamar = ""
    if passage["maamar"]:
        maamar = '<div class="maamar">\n' + "\n".join(maamar_entry(entry, sources) for entry in passage["maamar"]) + "\n</div>\n"
    explain = "\n".join(block_html(block, sources) for block in passage["explain"])
    return f'<section class="passage" id="p{number}">\n{maamar}<div class="explain">\n{explain}\n</div>\n</section>'


# ---------- Pages ----------

def long_date(value):
    day = date.fromisoformat(value)
    return f"{day:%B} {day.day}, {day.year}"


def new_tab(address, label, attributes=""):
    return (
        f'<a href="{html.escape(address)}" target="_blank" rel="noopener"{attributes}>'
        f'{label}<span class="hidden"> (opens in a new tab)</span></a>'
    )


def original(label, attributes=""):
    """A link to the scan of the printed maamar."""
    return new_tab(f"pdfs/{quote(ORIGINAL_PDF)}", label, attributes)


def player_buttons(entry):
    """Buttons that load a player when pressed. Nothing is loaded before that."""
    buttons = []
    for key, label, pattern, address in PLAYERS:
        url = (entry.get(key) or "").strip()
        found = re.search(pattern, url)
        if found:
            title = html.escape(f'{label}: Class {entry["number"]}, {entry["title"]}')
            buttons.append(
                f'<button type="button" class="button play" data-player="{address.format(found[1])}" '
                f'data-kind="{key}" data-title="{title}" aria-expanded="false">{label}</button>'
            )
        elif url:
            print(f'Note: class {entry["number"]} has no "{label}" button, because its {key} link is of a new kind: {url}')
    return f'<div class="players">\n{chr(10).join(buttons)}\n</div>\n' if buttons else ""


def recording(entry, show_number):
    number = f'<p class="class-number">Class {entry["number"]}</p>\n' if show_number else ""
    buttons = "\n".join(
        new_tab(entry[key], label, ' class="button"')
        for key, label in LINK_BUTTONS if (entry.get(key) or "").strip()
    )
    return (
        f'<div class="recording">\n{number}<p class="class-title">{text(entry["title"])}</p>\n'
        f'{player_buttons(entry)}<div class="links">\n{buttons}\n<time datetime="{entry["date"]}">{long_date(entry["date"])}</time>\n</div>\n</div>'
    )


def menu(pages, current):
    def item(page_file, label, titles):
        here = ' aria-current="page"' if page_file == current else ""
        lines = "".join(f'<span class="menu-title">{text(t)}</span>' for t in titles)
        return f'<li>{link(page_file, f"<span class=\"menu-label\">{label}</span>{lines}", here)}</li>'

    items = [item("index.html", "Welcome", ["About this project"])]
    items.append(item("introduction.html", "Introduction", ["An overview of the maamar"]))
    items.append(item("maamar.html", "The maamar", ["The full text"]))
    items += [item(p["file"], p["label"], [c["title"] for c in p["classes"]]) for p in pages]
    return "<ul>\n" + "\n".join(items) + "\n</ul>"


def feedback(title):
    """The feedback button and its popup. assets/feedback.js runs them."""
    subject = quote(f"Website feedback: {title.split(' | ')[0]}")
    return f"""<a class="report" id="report-button" href="mailto:{EMAIL}?subject={subject}" title="{FEEDBACK_TITLE}">{REPORT_ICON}<span class="hidden">{FEEDBACK_TITLE}</span></a>
<dialog id="report" aria-labelledby="report-title" data-email="{EMAIL}" data-service="{f"https://formspree.io/f/{FORM_ID}" if FORM_ID else ""}">
<form>
<h2 id="report-title">{FEEDBACK_TITLE}</h2>
<label for="report-note">Share an idea, a correction to the translation, a problem with the site, or anything else.</label>
<textarea id="report-note" rows="5" required></textarea>
<label for="report-reply">Your email, only if you would like a reply (optional)</label>
<input type="email" id="report-reply" autocomplete="email">
<div class="links">
<button class="button main" id="report-send">Send</button>
<button type="button" class="button" id="report-close">Close</button>
</div>
<details class="small">
<summary>What is sent with your note</summary>
<pre id="report-details"></pre>
<p>Notes are delivered by Formspree.</p>
</details>
<p id="report-status" role="status"></p>
</form>
</dialog>"""


def asset(name):
    """The address of a style or script. It changes with the file, so browsers never use an old copy."""
    return f"assets/{name}?v={hashlib.sha256((ASSETS / name).read_bytes()).hexdigest()[:8]}"


def layout(title, body, pages, current):
    previews = f'\n<script src="{asset("sources.js")}" type="module"></script>' if 'class="sefaria"' in body else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{html.escape(title, quote=False)}</title>
<link rel="preload" href="assets/fonts/FrankRuehlCLM-Medium.otf" as="font" type="font/otf" crossorigin>
<link rel="stylesheet" href="{asset("style.css")}">
<script src="{asset("menu.js")}" defer></script>
<script src="{asset("player.js")}" defer></script>
<script src="{asset("feedback.js")}" type="module"></script>{previews}
</head>
<body>
<a class="skip" href="#content">Skip to the text</a>
<header class="site-bar">
<a class="site-name" href="index.html">{SITE_NAME}</a>
<button type="button" id="menu-button" aria-expanded="false" aria-controls="menu">Menu</button>
</header>
<nav id="menu" aria-label="Classes">
{menu(pages, current)}
</nav>
<main id="content">
{body}
</main>
{feedback(title)}
</body>
</html>
"""


def class_page(index, pages):
    page = pages[index]
    data = page["data"]
    several = len(page["classes"]) > 1
    recordings = "\n".join(recording(entry, several) for entry in page["classes"])

    if data:
        heading = f'{hebrew(data["title_he"], extra=" title-he")}\n<h1>{text(data["title_en"])}</h1>\n<p class="subtitle">{text(data["subtitle"])}</p>'
        intro = "\n".join(f"<h2>{text(head)}</h2>\n<p>{text(body)}</p>" for head, body in data["intro"])
        passages = "\n".join(passage_html(n, p, page["sources"]) for n, p in enumerate(data["passages"], 1))
        recap = "\n".join(f"<li>{text(line)}</li>" for line in data["recap"])
        main = f"""<div class="intro">
{intro}
</div>
{passages}
<section class="recap">
<h2>{text(data["recap_title"])}</h2>
<ol>
{recap}
</ol>
<p class="continues">{text(data["next"])}</p>
</section>
<p class="download"><a class="button" href="pdfs/{quote(data["file_name"])}" download>Download this write-up as a PDF</a></p>"""
        footer = f'\n<footer>{text(data["footer"])}</footer>'
    else:
        heading = f'{hebrew(title_he(pages), extra=" title-he")}\n<h1>{SITE_NAME}: {page["label"]}</h1>'
        main = '<p class="unavailable">The write-up for this class is not available yet.</p>'
        footer = ""

    before = pages[index - 1] if index else {"file": "maamar.html", "label": "The maamar"}
    steps = [link(before["file"], f"<small>Previous</small>{before['label']}", ' class="previous"')]
    if index + 1 < len(pages):
        after = pages[index + 1]
        steps.append(link(after["file"], f"<small>Next</small>{after['label']}", ' class="following"'))

    body = f"""<header class="page-head">
{heading}
{recordings}
</header>
{main}
<nav class="steps" aria-label="Previous and next">
{chr(10).join(steps)}
</nav>{footer}"""
    title = f'{page["label"]}: {" / ".join(c["title"] for c in page["classes"])} | {SITE_NAME}'
    return layout(title, body, pages, page["file"])


def title_he(pages):
    return next(page["data"]["title_he"] for page in pages if page["data"])


def split_class_19(entries):
    """Separate the second version from the last section of the maamar."""
    starts = []
    for mark in (SECOND_VERSION_MARK, LAST_SECTION_MARK):
        found = [i for i, entry in enumerate(entries) if entry["en"].startswith(mark)]
        if len(found) != 1:
            raise BuildError(
                f"The Class {SECOND_VERSION_CLASS} file should have one maamar entry whose English "
                f"begins with '{mark}', but it has {len(found)}"
            )
        starts += found
    second, last = starts
    if second != 0 or last <= second:
        raise BuildError(
            f"In the Class {SECOND_VERSION_CLASS} file, '{SECOND_VERSION_MARK}' should be the first "
            f"maamar entry, and '{LAST_SECTION_MARK}' should come after it"
        )
    return entries[:last], entries[last:]


def maamar_page(pages):
    """The full maamar, joined in order from every write-up."""
    parts, second_version, second_page, first_page = [], None, None, None
    seen = set()
    for page in pages:
        if not page["data"]:
            continue
        entries = [entry for passage in page["data"]["passages"] for entry in passage["maamar"]]
        if REVIEW_CLASSES & set(page["numbers"]):
            for entry in entries:
                if entry["he"] not in seen:
                    raise BuildError(
                        f"{page['label']} is a review, but it has a maamar entry that is not in the "
                        f"earlier write-ups. Its English begins: {entry['en'][:60]}"
                    )
            continue
        seen.update(entry["he"] for entry in entries)
        anchor = page["file"].removesuffix(".html")
        note = ""
        if SECOND_VERSION_CLASS in page["numbers"]:
            second_version, entries = split_class_19(entries)
            second_page = page
        if FIRST_VERSION_CLASS in page["numbers"]:
            first_page = anchor
            note = (
                '<p class="version-note">From here to page 254, the printed maamar has two versions side by side. '
                'This is the first. <a href="#second-version">Go to the second version</a></p>\n'
            )
        parts.append(
            f'<section id="{anchor}">\n<h2 class="class-mark">{link(page["file"], page["label"])}</h2>\n'
            f'{note}{chr(10).join(maamar_entry(entry, page['sources']) for entry in entries)}\n</section>'
        )
    if second_version is None or first_page is None:
        raise BuildError(
            f"The maamar page needs the write-ups for Class {FIRST_VERSION_CLASS} and "
            f"Class {SECOND_VERSION_CLASS}, where the two versions are"
        )

    body = f"""<header class="page-head">
{hebrew(title_he(pages), extra=" title-he")}
<h1>{SITE_NAME}</h1>
<p class="subtitle">The full maamar of the Mitteler Rebbe</p>
<fieldset class="view">
<legend class="hidden">Show the maamar in</legend>
<input type="radio" name="view" id="view-both" checked><label for="view-both">Both</label>
<input type="radio" name="view" id="view-he"><label for="view-he">Hebrew</label>
<input type="radio" name="view" id="view-en"><label for="view-en">English</label>
</fieldset>
<p class="links original">{original("See the original printed pages (PDF)", ' class="button"')}</p>
</header>
<div class="full-text">
{chr(10).join(parts)}
<section id="second-version">
<h2>The second version</h2>
<p class="version-note">The maamar ends above. This is the other version of pages 251 to 254, learned in {link(second_page["file"], second_page["label"])}. <a href="#{first_page}">Go to where the first version begins</a></p>
{chr(10).join(maamar_entry(entry, second_page["sources"]) for entry in second_version)}
</section>
</div>
<nav class="steps" aria-label="Previous and next">
{link("index.html", "<small>Previous</small>Welcome", ' class="previous"')}
{link(pages[0]["file"], f"<small>Next</small>{pages[0]['label']}", ' class="following"')}
</nav>
<footer>{PRINTED_IN}</footer>"""
    return layout(f"{SITE_NAME}: the full maamar", body, pages, "maamar.html")


# A tag or a finished link, which are left alone, or a mention such as "Class 5" or "Classes 7 to 9, and 15".
CLASS_MENTION = re.compile(r"<a .*?</a>|<[^>]*>|\bClass(?:es)? \d+(?:(?:, and |, | and | to )\d+)*", re.DOTALL | re.IGNORECASE)


def link_classes(markup, page_of):
    """Link every class that is mentioned to its page. Classes on the same page share one link."""
    def links(match):
        if match[0].startswith("<"):
            return match[0]
        word, first, *rest = re.split(r"(\d+)", match[0])
        done, label, page_file = "", word + first, page_of(int(first))
        for joiner, number in zip(rest[::2], rest[1::2]):
            if page_of(int(number)) == page_file:
                label += joiner + number
            else:
                done += link(page_file, label) + joiner
                label, page_file = number, page_of(int(number))
        return done + link(page_file, label)

    return CLASS_MENTION.sub(links, markup)


def class_list(parts, page_of):
    """What each class covers, for the introduction."""
    done = []
    for part, color, rows in parts:
        done.append(f'<div class="part" style="--part: {color}">\n<h3>{text(part)}</h3>')
        for name, printed_on, title, summary, look in rows:
            numbers = re.findall(r"\d+", name)
            done.append(
                f'<div class="entry">\n<div class="number">{"-".join(numbers)}</div>\n<div>\n'
                f'<div class="entry-head"><strong>{link(page_of(int(numbers[0])), text(title))}</strong> '
                f'<span>{name}, {printed_on}</span></div>\n'
                f'<p>{text(summary)} <em>Look for: {text(look)}.</em></p>\n</div>\n</div>'
            )
        done.append("</div>")
    return "\n".join(done)


def introduction_block(block, page_of):
    kind, value = block
    if kind == "figure":
        return value(page_of)
    if kind == "maamar":
        return f'<div class="maamar">\n{maamar_entry(value, {})}\n</div>'
    if kind == "cards":
        cards = "\n".join(
            f'<div class="card">\n<p class="question">{text(question)}</p>\n<p>{text(answer)}</p>\n<p class="where">{where}</p>\n</div>'
            for question, answer, where in value
        )
        return f'<div class="cards">\n{cards}\n</div>'
    if kind == "classes":
        return class_list(value, page_of)
    if kind == "words":
        words = "\n".join(f"<div><dt>{text(word)}</dt><dd>{text(meaning)}</dd></div>" for word, meaning in value)
        return f'<dl class="words">\n{words}\n</dl>'
    if kind == "list":
        return "<ol>\n" + "\n".join(f"<li>{text(line)}</li>" for line in value) + "\n</ol>"
    return block_html(block, {})


def introduction_page(pages):
    files = {number: page["file"] for page in pages for number in page["numbers"]}

    def page_of(number):
        if number not in files:
            raise BuildError(f"The introduction mentions Class {number}, which is not in the links file")
        return files[number]

    sections = []
    for kind, *parts in introduction.BLOCKS:
        if kind == "h":
            heading, anchor = parts
            sections.append(f'<section id="{anchor}">\n<h2>{text(heading)}</h2>')
        else:
            sections[-1] += "\n" + introduction_block((kind, *parts), page_of)
    content = link_classes("\n</section>\n".join(sections) + "\n</section>", page_of)

    first = pages[0]
    body = f"""<header class="page-head">
{hebrew(title_he(pages), extra=" title-he")}
<h1>{text(introduction.TITLE)}</h1>
<p class="subtitle">{text(introduction.SUBTITLE)}</p>
</header>
<div class="introduction">
{introduction.arrowheads()}
{content}
</div>
<p class="download"><a class="button" href="pdfs/{quote(introduction.PDF)}" download>Download this introduction as a PDF</a></p>
<nav class="steps" aria-label="Next">
{link(first["file"], f"<small>Next</small>{first['label']}", ' class="following"')}
</nav>
<footer>{PRINTED_IN}</footer>"""
    return layout(introduction.TITLE, body, pages, "introduction.html")


def disclaimer(place, printed):
    """The AI disclaimer, for the welcome page and the cover of the PDF. place() makes the name of a website."""
    return (
        "The Hebrew text of the maamar, the nekudos, the English translation, the introduction and the class summaries "
        "were made with the help of AI. Sources were found through "
        f'{place("https://bereishes.com/", "bereishes.com")}, {place("https://chabad.ai/", "chabad.ai")}, '
        f'{place("https://www.sefaria.org/", "Sefaria")}, {place("https://www.chabad.org/", "chabad.org")} and '
        f'{place("https://chabadlibrary.org/", "chabadlibrary.org")}. There may be mistakes, so please check everything '
        f"here against {printed}, the sources and the classes themselves before relying on it or quoting it."
    )


def cover_html(pages, parts):
    """The cover of the PDF of everything, and on its back the list of what is in it."""
    count = sum(len(page["classes"]) for page in pages)
    reviews = " and ".join(map(str, sorted(REVIEW_CLASSES)))
    rows = "\n".join(
        f'<tr><th>{label}</th><td>{"<br>".join(text(title) for title in titles)}</td>'
        f'<td class="pages">{first}{f"-{last}" if last > first else ""}</td></tr>'
        for label, titles, _, first, last in parts
    )
    return f"""<title>{SITE_NAME}</title>
<style>
@font-face {{ font-family: EBG; src: url("fonts/EBGaramond.woff2"); font-weight: 400 800; }}
@font-face {{ font-family: EBG; src: url("fonts/EBGaramond-Italic.woff2"); font-weight: 400 800; font-style: italic; }}
@font-face {{ font-family: FRK; src: url("fonts/FrankRuehlCLM-Bold.otf"); font-weight: 700; }}
@page {{ size: letter; margin: 0.8in 0.85in 0.7in; }}
body {{ font: 12pt/1.36 EBG, serif; color: #1f1f1f; margin: 0; print-color-adjust: exact; }}
header {{ text-align: center; margin: 0.25in 0 0.3in; }}
.he {{ font: 700 46pt/1.3 FRK, serif; }}
h1 {{ font-size: 23pt; font-weight: 600; line-height: 1.2; margin: 0; }}
.subtitle {{ color: #595959; font-size: 13.5pt; font-style: italic; margin: 5pt 0 0; }}
h2 {{ font-size: 15pt; font-weight: 600; margin: 0 0 3pt; }}
p {{ margin: 0 0 7pt; }}
.address {{ font-weight: 600; white-space: nowrap; }}
.notice {{ background: #f3f0e8; border: 1.5pt solid #8b8574; margin: 13pt 0 0; padding: 9pt 13pt 4pt; }}
.contents {{ break-before: page; }}
table {{ border-collapse: collapse; width: 100%; font-size: 11.5pt; line-height: 1.25; margin-top: 8pt; }}
th, td {{ border-bottom: 0.5pt solid #d9d5ca; padding: 5pt 10pt 5pt 0; text-align: left; vertical-align: top; }}
thead th {{ border-bottom: 1pt solid #444; }}
th {{ font-weight: 600; white-space: nowrap; }}
.pages {{ padding-right: 0; text-align: right; white-space: nowrap; }}
</style>
<header>
<div class="he" lang="he" dir="rtl">{html.escape(title_he(pages))}</div>
<h1>{SITE_NAME}</h1>
<p class="subtitle">A maamar of the Mitteler Rebbe, learned with Rabbi YY Jacobson</p>
</header>
<h2>About this study guide</h2>
<p>{ABOUT_MAAMAR}</p>
<p>Rabbi YY Jacobson taught the maamar in a series of {count} classes on TheYeshiva.net in November and December 2026. He has said that he hopes it will become the basic manual for understanding pain, addiction and healing.</p>
<p>This guide begins with an introduction to the whole maamar. After it comes a write-up of each class, with the Hebrew text, an English translation, and an explanation summarized from the class. Classes {reviews} go through the whole maamar again.</p>
<p>To watch or listen to the classes, or to send a correction, go to:<br><strong class="address">{SITE.removeprefix("https://").rstrip("/")}</strong></p>
<section class="notice">
<h2>AI DISCLAIMER</h2>
<p>{disclaimer(lambda address, name: name, "the original printed maamar")}</p>
</section>
<section class="notice">
<h2>Draft for review</h2>
<p>{DRAFT_NOTICE}</p>
</section>
<section class="contents">
<h2>What is in this file</h2>
<p>The number at the bottom of each page starts again with every class. The numbers here count from the cover, so you can use them to print only one part.</p>
<table>
<thead><tr><th>Part</th><th>Title</th><th class="pages">Pages</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</section>"""


def cover_pdf(content):
    """The cover as a PDF, kept in pdfs/. It is made again, with Chrome or Edge, only when its text changes."""
    path = PDFS / COVER_PDF
    version = hashlib.sha256(content.encode()).hexdigest()
    if path.is_file() and (PdfReader(path).metadata or {}).get("/Version") == version:
        return path
    browser = next((b for b in BROWSERS if Path(b).is_file()), None)
    if not browser:
        raise BuildError("The cover of the PDF of everything has changed, and making it again needs Chrome or Edge")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source, printed = Path(folder, "cover.html"), Path(folder, "cover.pdf")
        source.write_text(
            f'<!DOCTYPE html>\n<html lang="en">\n<meta charset="utf-8">\n<base href="{ASSETS.as_uri()}/">\n{content}\n</html>',
            encoding="utf-8",
        )
        try:
            subprocess.run(
                [browser, "--headless=new", "--disable-gpu", f"--user-data-dir={Path(folder, 'browser')}",
                 "--no-pdf-header-footer", f"--print-to-pdf={printed}", source.as_uri()],
                capture_output=True, timeout=60, check=True,
            )
            cover = PdfWriter(clone_from=printed)
        except (OSError, subprocess.SubprocessError, PyPdfError) as error:
            raise BuildError(f"Could not make the cover of the PDF of everything: {error}")
    if len(cover.pages) != COVER_PAGES:
        raise BuildError(f"The cover of the PDF of everything has {len(cover.pages)} pages, but it should fit on {COVER_PAGES}")
    cover.add_metadata({"/Title": f"{SITE_NAME}: cover", "/Version": version})
    cover.write(path)
    return path


def complete_pdf(pages):
    """The cover, the introduction and every write-up in one file, with a bookmark for each. Returns it and its page count."""
    files = [("Introduction", ["An overview of the maamar"], introduction.PDF)]
    files += [(p["label"], [c["title"] for c in p["classes"]], p["data"]["file_name"]) for p in pages if p["data"]]
    parts, first = [], COVER_PAGES + 1
    for label, titles, name in files:
        try:
            last = first + len(PdfReader(PDFS / name).pages) - 1
        except (OSError, PyPdfError) as error:
            raise BuildError(f"Cannot add '{name}' to the PDF of everything: {error}")
        parts.append((label, titles, name, first, last))
        first = last + 1

    joined = PdfWriter()
    joined.append(cover_pdf(cover_html(pages, parts)), outline_item="Cover", import_outline=False)
    for label, titles, name, *_ in parts:
        joined.append(PDFS / name, outline_item=f'{label}: {" / ".join(titles)}')
    joined.compress_identical_objects()
    joined.add_metadata({"/Title": f"{SITE_NAME}: introduction and all classes"})
    file = io.BytesIO()
    joined.write(file)
    return file.getvalue(), len(joined.pages)


def welcome_page(pages, complete, page_count):
    first = pages[0]
    body = f"""<header class="page-head">
{hebrew(title_he(pages), extra=" title-he")}
<h1>{SITE_NAME}</h1>
<p class="subtitle">A maamar of the Mitteler Rebbe, learned with Rabbi YY Jacobson</p>
<div class="links start">
{link(first["file"], f"Start with {first['label']}", ' class="button main"')}
{link("introduction.html", "Read the introduction", ' class="button"')}
{link("maamar.html", "Read the full maamar", ' class="button"')}
</div>
</header>
<div class="welcome">
<section class="notice">
<h2>AI DISCLAIMER</h2>
<p>{disclaimer(new_tab, original("the original printed maamar"))}</p>
</section>
<section class="notice">
<h2>Draft for review</h2>
<p>{DRAFT_NOTICE}</p>
</section>
<h2>The maamar</h2>
<p>{ABOUT_MAAMAR}</p>
<h2>The classes</h2>
<p>Rabbi YY Jacobson taught the maamar in a series of classes on {new_tab("https://www.theyeshiva.net/", "TheYeshiva.net")} in November and December 2026. The last two, {link("class-20.html", "Class 20")} and {link("class-21.html", "Class 21")}, go through the whole maamar again. This site goes along with them, so that you can learn the text itself, review a class, or catch up on one you missed.</p>
<h2>What is here</h2>
<ul>
<li><strong>{link("introduction.html", "An introduction")}</strong> to the whole maamar, with a map of it and a short description of every class.</li>
<li><strong>{link("maamar.html", "The full maamar")}</strong>, in Hebrew with nekudos and in English. You can show both, or only one.</li>
<li><strong>{original("The original printed maamar")}</strong>, a scan of the 16 pages from Maamarei Admur HaEmtzai, Kuntreisim, to check the text against.</li>
<li><strong>A page for each class.</strong> Each passage of the maamar is followed by its explanation, summarized from the class, with the sources quoted. You can also watch or listen to the class there, and download the write-up as a PDF to print.</li>
</ul>
<p>Every class is listed in the menu.</p>
<h2>Print everything</h2>
<p>The introduction and every class write-up are also in one long PDF, in order, with a cover page and a list of the classes, to print and use as a study guide.</p>
<p><a class="button" href="pdfs/{quote(COMPLETE_PDF)}" download>Download everything as one PDF</a> <span class="file-size">{page_count} pages, {len(complete) / 1_000_000:.1f} MB</span></p>
</div>
<footer class="contact">
<p class="found">{FEEDBACK_TITLE} On any page, press {REPORT_ICON} at the right side of the screen.</p>
<p class="links">
{new_tab(REPO, "This project on GitHub")}
{new_tab(LINKEDIN, "LinkedIn")}
<a class="mail" href="mailto:{EMAIL}"><svg viewBox="0 0 24 18" width="24" height="18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true"><rect x="1" y="1" width="22" height="16" rx="2"/><path d="m2 3 10 7.5L22 3"/></svg><span class="hidden">Send an email to {EMAIL}</span></a>
</p>
</footer>"""
    return layout(f"{SITE_NAME}: a maamar of the Mitteler Rebbe", body, pages, "index.html")


# ---------- Writing the site ----------

def write_site(pages):
    # Make every page first, so that a problem leaves the old site as it was.
    complete, page_count = complete_pdf(pages)
    output = {"introduction.html": introduction_page(pages), "index.html": welcome_page(pages, complete, page_count), "maamar.html": maamar_page(pages)}
    output |= {page["file"]: class_page(i, pages) for i, page in enumerate(pages)}

    # .nojekyll tells GitHub Pages to serve the files as they are. It also marks
    # docs/ as ours, so a folder made by someone else is never wiped.
    marker = DOCS / ".nojekyll"
    if DOCS.exists() and any(DOCS.iterdir()):
        if not marker.exists():
            raise BuildError("docs/ has files that this script did not make. Move them first.")
        shutil.rmtree(DOCS)
    (DOCS / "pdfs").mkdir(parents=True, exist_ok=True)
    marker.touch()
    shutil.copytree(ASSETS, DOCS / "assets")

    for name, content in output.items():
        (DOCS / name).write_text(content, encoding="utf-8", newline="\n")
    for page in pages:
        if page["data"]:
            name = page["data"]["file_name"]
            shutil.copyfile(PDFS / name, DOCS / "pdfs" / name)
    for name in (introduction.PDF, ORIGINAL_PDF):
        shutil.copyfile(PDFS / name, DOCS / "pdfs" / name)
    (DOCS / "pdfs" / COMPLETE_PDF).write_bytes(complete)
    without = [page["label"] for page in pages if not page["data"]]
    print(f"Built {len(output)} pages in docs/. No write-up yet: {', '.join(without) or 'none'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        write_site(load_pages())
    except BuildError as error:
        sys.exit(f"BUILD STOPPED: {error}")
