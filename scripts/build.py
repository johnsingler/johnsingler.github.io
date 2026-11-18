"""Build the website into public/ from site/ and data/.

data/pubs.json, data/students.json, and JRS_CV.pdf are copied here
automatically from the private CV repo (johnsingler/JRS_CV) whenever the CV
changes.  Don't edit them by hand: edit pubs.bib or records/students.yaml in
the CV repo instead.  Everything in site/ is edited here.

Run from the repo root:   python3 scripts/build.py
Then open public/index.html in a browser.
"""
import datetime
import html
import pathlib
import re
import json
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "public"

NAV = [("index.html", "Home"), ("publications.html", "Publications"),
       ("students.html", "Students"), ("teaching.html", "Teaching"), ("JRS_CV.pdf", "CV (PDF)")]

CATEGORIES = [  # keyword, label prefix, heading, anchor
    ("preprint", "P", "Preprints", "preprints"),
    ("journal", "J", "Journal articles", "journal"),
    ("conference", "C", "Refereed conference proceedings", "conference"),
    ("chapter", "B", "Book chapters", "chapters"),
    ("nonrefereed", "N", "Non-refereed conference proceedings", "nonrefereed"),
]


ACCENTS = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "v": "\u030c", "c": "\u0327"}


def tex2html(s):
    """Convert the small amount of LaTeX that appears in pubs.bib to HTML."""
    s = s.replace("``", "\u201c").replace("''", "\u201d").replace("---", "\u2014").replace("--", "\u2013")
    s = re.sub(r"\\textsuperscript\{\\dag\}", "\u2020", s)
    s = re.sub(r"\\([\"'`^~vc])\{?\\?([A-Za-z])\}?", lambda m: m.group(2) + ACCENTS[m.group(1)], s)
    s = re.sub(r"\$L_\\infty\$", "L<sub>\u221e</sub>", s)
    s = re.sub(r"\$\{\\rm HDG\}_k\$", "HDG<sub>k</sub>", s)
    s = s.replace("\\dots", "\u2026").replace("\\&", "&amp;").replace("\\%", "%").replace("~", "\u00a0")
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)          # drop any other commands
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    return s


def esc(s):
    s = html.escape(s, quote=False).replace("&amp;amp;", "&amp;")
    return s.replace("&lt;sub&gt;", "<sub>").replace("&lt;/sub&gt;", "</sub>")


def names(entry):
    authors = [a.strip() for a in entry.get("author", "").split(" and ") if a.strip()]
    adv = {int(p.split("=")[0]) for p in entry.get("author+an", "").split(";") if "advisee" in p}
    out = []
    for i, a in enumerate(authors, 1):
        family, _, given = a.partition(",")
        name = esc(tex2html(f"{given.strip()} {family.strip()}".strip()))
        if family.strip() == "Singler":
            name = f'<span class="me">{name}</span>'
        if i in adv:
            name += '<span class="adv" title="student advised by Singler">\u2020</span>'
        out.append(name)
    if len(out) <= 2:
        return " and ".join(out)
    return ", ".join(out[:-1]) + ", and " + out[-1]


def link(entry):
    if "doi" in entry:
        return "https://doi.org/" + entry["doi"]
    if "eprint" in entry:
        return "https://arxiv.org/abs/" + entry["eprint"]
    return None


def venue(entry):
    t, year = entry["type"], entry.get("year", "")
    pages = entry.get("pages", "").replace("--", "\u2013")
    if entry.get("eid"):
        pages = "Paper No.\u00a0" + entry["eid"]
    if t == "article":
        v = f'<em>{esc(tex2html(entry.get("journal", "")))}</em> {entry.get("volume", "")} ({year})'
    elif t == "inproceedings":
        v = f'<em>{esc(tex2html(entry.get("booktitle", "")))}</em>'
        if entry.get("series"):
            v += f', {esc(entry["series"])} {entry.get("volume", "")}'
            if entry.get("number"):
                v += f'({entry["number"]})'
        v += f" ({year})"
    elif t == "incollection":
        eds = names({"author": entry.get("editor", "")})
        v = (f'In <em>{esc(tex2html(entry.get("booktitle", "")))}</em>, edited by {eds}, '
             f'{esc(tex2html(entry.get("publisher", "")))}, {esc(entry.get("location", ""))} ({year})')
    elif t == "online":
        v = f'arXiv:{entry.get("eprint", "")} ({year})'
    else:
        v = f"({year})"
    if pages:
        v += ", " + pages
    v += "."
    for f in ("note", "addendum"):
        if entry.get(f):
            v += " " + tex2html(entry[f]).rstrip(".") + "."
    return v


def ids(entry):
    parts = []
    if entry.get("doi"):
        parts.append(f'<a href="https://doi.org/{esc(entry["doi"])}">DOI</a>')
    if entry.get("eprint"):
        parts.append(f'<a href="https://arxiv.org/abs/{esc(entry["eprint"])}">arXiv</a>')
    if entry.get("mrnumber"):
        parts.append(f'<a href="https://mathscinet.ams.org/mathscinet/article?mr={esc(entry["mrnumber"])}">MathSciNet</a>')
    return f'<span class="ids">{" ".join(parts)}</span>' if parts else ""


def item(entry, label):
    title = esc(tex2html(entry.get("title", "")))
    url = link(entry)
    if url:
        title = f'<a href="{esc(url)}">{title}</a>'
    return (f'<li><span class="label">{label}</span><div>'
            f'<span class="title">{title}</span>'
            f'<span class="authors">{names(entry)}</span>'
            f'<span class="venue">{venue(entry)}</span>{ids(entry)}</div></li>')


def ordered(entries, keyword):
    sel = [e for e in entries if e.get("keywords") == keyword]
    sel.sort(key=lambda e: (e.get("year", ""), e.get("sortkey", ""), e.get("title", "")), reverse=True)
    # same order as the CV: newest first; ties keep the original CV order
    return sel


def publications(entries):
    blocks, jump, counts = [], [], {}
    for kw, prefix, heading, anchor in CATEGORIES:
        sel = ordered(entries, kw)
        if not sel:
            continue
        counts[kw] = len(sel)
        n = len(sel)
        lis = "\n".join(item(e, f"{prefix}{n - i}") for i, e in enumerate(sel))
        blocks.append(f'<h2 id="{anchor}">{heading} <span class="count">({n})</span></h2>\n<ol class="pubs">\n{lis}\n</ol>')
        jump.append(f'<a href="#{anchor}">{heading}</a>')
    summary = (f'{counts.get("journal", 0)} journal articles, {counts.get("conference", 0)} refereed conference papers, '
               f'and {counts.get("chapter", 0)} book chapters.')
    return "\n".join(blocks), '<p class="filter"><span>Jump to:</span> ' + " ".join(jump) + "</p>", summary


def recent(entries, k=5):
    pool = ordered(entries, "preprint") + ordered(entries, "journal")
    pool.sort(key=lambda e: (e.get("year", ""), e.get("keywords") == "preprint", e.get("sortkey", "")), reverse=True)
    lis = []
    for e in pool[:k]:
        label = "Preprint" if e["keywords"] == "preprint" else e.get("year", "")
        lis.append(item(e, label))
    return '<ol class="pubs recent">\n' + "\n".join(lis) + "\n</ol>"


# ---------------------------------------------------------------- students
def students():
    d = json.loads((ROOT / "data/students.json").read_text())

    def advised(group):
        out = []
        for s in d.get(group, []):
            if str(s.get("year")) == "current":   # in-progress students are listed on the CV only
                continue
            year = f'{s["year"]}'
            line = f'<li><span class="who">{esc(s["name"])}</span> <span class="muted">({year})</span>'
            if s.get("thesis"):
                line += f'<br><em>{esc(s["thesis"])}</em>'
            if s.get("coadvisor"):
                line += f'<br><span class="small muted">Co-advised with {esc(s["coadvisor"])}</span>'
            out.append(line + "</li>")
        return '<ul class="people">\n' + "\n".join(out) + "\n</ul>"

    def compact(group):
        lis = [f'<li>{esc(s["name"])} <span class="muted small">({s["year"]}, {esc(s["dept"])})</span></li>'
               for s in d.get(group, [])]
        return '<ul class="compact">\n' + "\n".join(lis) + "\n</ul>"

    return "\n".join([
        "<h2>Ph.D. students</h2>", advised("phd_advisor"),
        "<h2>M.S. thesis students</h2>", advised("masters_advisor"),
        # Ph.D. committee service is listed on the CV only (not on the website)
        # M.S. committee service is listed on the CV only (not on the website)
        #"<h2>M.S. committee member</h2>", compact("masters_committee"),
    ])


# ---------------------------------------------------------------- assemble
def main():
    entries = json.loads((ROOT / "data/pubs.json").read_text())
    pubs_html, jump, summary = publications(entries)
    values = {
        "publications": pubs_html, "pubjump": jump, "pubsummary": summary,
        "recent": recent(entries), "students": students(),
    }
    layout = (SITE / "layout.html").read_text()
    updated = datetime.date.today().strftime("%B %Y")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(SITE / "style.css", OUT / "style.css")
    for extra in ("JRS_CV.pdf", "CNAME"):          # the CV, and a custom domain if one is ever added
        if (ROOT / extra).exists():
            shutil.copy(ROOT / extra, OUT / extra)
    (OUT / ".nojekyll").write_text("")
    for page in sorted((SITE / "pages").glob("*.html")):
        text = page.read_text()
        title = re.search(r"<!-- title: (.*?) -->", text).group(1)
        desc = re.search(r"<!-- description: (.*?) -->", text).group(1)
        body = re.sub(r"<!--.*?-->\n?", "", text, flags=re.S)
        for k, v in values.items():
            body = body.replace("{{" + k + "}}", v)
        cur = ' aria-current="page"'
        nav = "\n".join(
            f'        <li><a href="{href}"{cur if href == page.name else ""}>{label}</a></li>'
            for href, label in NAV)
        out = (layout.replace("{{title}}", html.escape(title)).replace("{{description}}", html.escape(desc))
               .replace("{{nav}}", nav).replace("{{content}}", body.strip()).replace("{{updated}}", updated))
        assert "{{" not in out, (page.name, re.findall(r"\{\{\w+\}\}", out))
        (OUT / page.name).write_text(out)
    print("wrote", ", ".join(p.name for p in sorted(OUT.iterdir())))


if __name__ == "__main__":
    main()
