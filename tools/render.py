r"""data/cv.json -> cv.tex.

The document body is identical across styles; a style is purely a preamble
that defines \cvhead, \cventry, \cvpaper, \courseline and the cvbullets env.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from latex import esc, fill, daterange, sortkey  # noqa: E402

import styles  # noqa: E402


def contact(p):
    bits = []
    if p.get("email"):
        bits.append(r"\href{mailto:%s}{%s}" % (p["email"], esc(p["email"])))
    if p.get("email_school"):
        bits.append(r"\href{mailto:%s}{%s}" % (p["email_school"], esc(p["email_school"])))
    if p.get("site"):
        bits.append(r"\href{https://%s}{%s}" % (p["site"], esc(p["site"])))
    if p.get("github"):
        bits.append(r"\href{https://github.com/%s}{github.com/%s}" % (p["github"], esc(p["github"])))
    if p.get("phone"):
        bits.append(esc(p["phone"]))
    return r"\contactsep{}".join(bits)


def bullets(items):
    if not items:
        return ""
    lines = [r"\begin{cvbullets}"]
    lines += [r"  \item %s" % esc(b) for b in items]
    lines.append(r"\end{cvbullets}")
    return "\n".join(lines)


def plain(text):
    """Resume text goes through a parser, so no em/en dashes in the copy."""
    return str(text or "").replace(" \u2014 ", ", ").replace(" \u2013 ", ", ")


def entry(dates, title, subtitle, location):
    return r"\cventry{%s}{%s}{%s}{%s}" % (dates, title, subtitle, location)


def education(rows, sep="--"):
    out = []
    for e in sorted(rows, key=sortkey, reverse=True):
        dates = esc(e["dates"]) if e.get("dates") else daterange(e.get("start"), e.get("end"), sep=sep)
        if e.get("expected"):
            # "Expected" qualifies the end date, not the whole span
            has_range = bool((e.get("start") and e.get("end")) or (e.get("dates") and sep in str(e.get("dates"))))
            dates = dates + " (expected)" if has_range else "Expected " + dates
        out.append(entry(
            dates,
            fill(e.get("institution"), "institution"),
            fill(e.get("degree"), "degree"),
            esc(e.get("location", "")),
        ))
        out.append(bullets(e.get("details")))
    return out


def research(rows, sep="--", advisor_last=False):
    """advisor_last puts the advisor after the dates, for the one-line ATS layout:
    mid-line it reads as though the location belonged to the advisor."""
    out = []
    for r in sorted(rows, key=sortkey, reverse=True):
        sub = fill(r.get("org"), "organization")
        dates = esc(r["dates"]) if r.get("dates") else daterange(r.get("start"), r.get("end"), sep=sep)
        if r.get("advisor") and advisor_last:
            dates += r" \textbar{} Advisor: %s" % esc(r["advisor"])
        elif r.get("advisor"):
            sub += r" \; \emph{advisor:} %s" % esc(r["advisor"])
        out.append(entry(
            dates,
            fill(r.get("role"), "role"),
            sub,
            esc(r.get("location", "")),
        ))
        out.append(bullets(r.get("highlights")))
    return out


def papers(rows, self_name):
    out = []
    rows = [p for p in rows if (p.get("title") or "").strip()]
    for p in sorted(rows, key=lambda p: str(p.get("year", "")), reverse=True):
        authors = ", ".join(
            r"\textbf{%s}" % esc(a) if a == self_name else esc(a)
            for a in p.get("authors", [])
        )
        venue = ", ".join(x for x in [esc(p.get("venue", "")), esc(str(p.get("year", "")))] if x)
        links = r"\contactsep{}".join(
            r"\href{%s}{%s}" % (url, esc(name))
            for name, url in (p.get("links") or {}).items() if url
        )
        out.append(r"\cvpaper{%s}{%s}{%s}{%s}" % (
            fill(p.get("title"), "title"), authors, venue, links))
    return out


def projects(rows):
    out = []
    rows = [pr for pr in rows if (pr.get("name") or "").strip()]
    for pr in sorted(rows, key=lambda p: str(p.get("year", "")), reverse=True):
        name = fill(pr.get("name"), "name")
        if pr.get("url"):
            name = r"\href{%s}{%s}" % (pr["url"], name)
        meta = "\\contactsep{}".join(x for x in [esc(pr.get("tech", "")), esc(str(pr.get("year", "")))] if x)
        out.append(entry(meta, name, esc(pr.get("blurb", "")), ""))
    return out


def simple(rows, key="text"):
    """awards / talks / teaching: {text, detail, year}."""
    out = []
    for row in sorted(rows, key=lambda r: str(r.get("year", "")), reverse=True):
        # one line per row: "Title, detail" with the year on the right
        title = fill(row.get(key), key)
        if row.get("detail"):
            title += r"\textnormal{, \emph{%s}}" % esc(row["detail"])
        out.append(entry(esc(str(row.get("year", ""))), title, "", ""))
    return out


def coursework(areas, resume_only=False):
    out = []
    for area in areas:
        courses = [c for c in area.get("courses", [])
                   if not resume_only or c.get("resume")]
        if not courses:
            continue
        listing = ", ".join(
            (r"\textbf{%s}" % esc(c["name"]) if c.get("grad") else esc(c["name"]))
            for c in courses
        )
        out.append(r"\courseline{%s}{%s}" % (esc(area.get("area", "")), listing))
    return out


def skills(rows):
    out = []
    for s in rows:
        if s.get("items"):
            out.append(r"\courseline{%s}{%s}" % (
                esc(s.get("area", "")), ", ".join(esc(i) for i in s["items"])))
    return out


def coursework_line(areas):
    """Resume form: every flagged course on one line, no per-area labels."""
    picked = [c for a in areas for c in a.get("courses", []) if c.get("resume")]
    grad = [r"\textbf{%s}" % esc(c["name"]) for c in picked if c.get("grad")]
    rest = [esc(c["name"]) for c in picked if not c.get("grad")]
    names = grad + rest
    return [r"\plainline{%s}" % ", ".join(names)] if names else []


def activity_line(rows):
    """Resume form: everything on one line, the way coursework is rendered."""
    if not rows:
        return []
    # semicolons: the entries themselves contain commas ("President, Math Club")
    names = "; ".join(esc(r.get("text", "")) for r in rows if r.get("text"))
    return [r"\plainline{%s}" % names]


def section(title, blocks):
    blocks = [b for b in blocks if b.strip()]
    if not blocks:
        return ""
    return "\n".join([r"\section{%s}" % esc(title)] + blocks) + "\n"


def document(style_name, head, sections):
    parts = [styles.STYLES[style_name]["preamble"], r"\begin{document}", head]
    parts += [section(title, blocks) for title, blocks in sections]
    parts.append(r"\end{document}")
    return "\n".join(b for b in parts if b.strip()) + "\n"


def keep(rows):
    """Entries tagged for the one-page resume."""
    return [r for r in rows if r.get("resume")]


def render_resume(data, style_name="ats"):
    p = data["profile"]
    # resume_brief entries appear as a title line only -- recent work gets the
    # bullets, older work still gets counted.
    research_rows = [dict(r, role=plain(r.get("role")),
                          highlights=[] if r.get("resume_brief") else r.get("highlights"))
                     for r in keep(data.get("research", []))]
    head = r"\cvhead{%s}{%s}" % (fill(p.get("name"), "name"), contact(p))
    summary = [esc(p["resume_summary"])] if p.get("resume_summary") else []
    return document(style_name, head, [
        ("Summary", summary),
        ("Education", education(keep(data.get("education", [])), sep=" - ")),
        # the arXiv id lives in the venue line here; a separate links line costs a row
        ("Preprints", papers([dict(pr, links={}) for pr in keep(data.get("papers", []))], p.get("name"))),
        ("Research Experience", research(research_rows, sep=" - ", advisor_last=True)),
        # no URLs on the resume: the repos are on the GitHub profile in the header
        ("Projects", projects([dict(pr, url="") for pr in keep(data.get("projects", []))])),
        ("Skills", skills(data.get("skills", []))),
        ("Relevant Coursework (graduate in bold)", coursework_line(data.get("coursework", []))),
        ("Activities", activity_line(keep(data.get("activities", [])))),
    ])


def render(data, style_name):
    p = data["profile"]
    head = r"\cvhead{%s}{%s}" % (fill(p.get("name"), "name"), contact(p))
    if p.get("research_interests"):
        head += r"\par\vspace{-2pt}\begin{center}\small\emph{Research interests:} %s\end{center}\vspace{-4pt}" % esc(p["research_interests"])
    return document(style_name, head, [
        ("Education", education(data.get("education", []))),
        ("Preprints and Publications", papers(data.get("papers", []), p.get("name"))),
        ("Research Experience", research(data.get("research", []))),
        ("Awards and Honors", simple(data.get("awards", []))),
        ("Talks", simple(data.get("talks", []))),
        ("Teaching", simple(data.get("teaching", []))),
        ("Service, Outreach and Activities", simple(data.get("activities", []))),
        ("Projects", projects(data.get("projects", []))),
        ("Coursework (graduate courses in bold) and Skills",
         coursework(data.get("coursework", []), resume_only=True) + skills(data.get("skills", []))),
    ])


if __name__ == "__main__":
    doc = sys.argv[1] if len(sys.argv) > 1 else "cv"
    style_name = sys.argv[2] if len(sys.argv) > 2 else ("ats" if doc == "resume" else "times")
    out_path = sys.argv[3] if len(sys.argv) > 3 else "-"
    with open("data/cv.json") as fh:
        data = json.load(fh)
    tex = render_resume(data, style_name) if doc == "resume" else render(data, style_name)
    if out_path == "-":
        sys.stdout.write(tex)
    else:
        with open(out_path, "w") as fh:
            fh.write(tex)
        print("wrote", out_path)
