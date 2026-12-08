#!/usr/bin/env python3
"""render_review.py — render the consistency-review ledger (ISSUES.md) in the
consistency-review form.

    python3 render_review.py ISSUES.md [--out-stem CONSISTENCY_REVIEW] [--org]
                                       [--finalize]

Writes <stem>.md (the form in Markdown), <stem>.html (self-contained, print-ready)
and, with --org, <stem>.org (the Emacs org layout of the review template). The Decision
boxes are computed from the issues, never written by hand:

  minor/major changes in the text   ← a Minor/Major issue with change text or text and code
  minor/major changes in the code   ← a Minor/Major issue with change code or text and code
  clarifications required           ← an issue with clarification: yes, or a question that
                                      cannot be answered from the materials

Without --finalize the output is a preview and says so at the top. --finalize
refuses (exit 1, nothing written) unless: the ledger's status is COMPLETE; the fact
gate and the coverage gate were ruled on this exact ledger revision
(ISSUES.facts.md and ISSUES.coverage.md carry `gate: … sha256:<first 12 or more>`);
the verify pass read the preview of this revision (work/digest/verify-pass.md carries
such a line too); the coverage gate passes now; nothing would print wrongly; no item
of ERRATA.md is open and finding-bearing (`status: open` without `finding-bearing:
no`; an `### E<n>.` item whose status cannot be read counts as open); and, when a
HANDOFF.manifest.json exists (required at depth full), every declared input still
has its recorded hash.

Every render reports what would print wrongly, read off each block as the form
prints it (an issue's title in bold with its location and tags, a question in
italics): an internal field of the ledger left in a body or a section; markup that
does not render (an unclosed bold marker or code span, a broken link, comment text);
a title or a question that the form's bold or italic type does not print as written;
an asterisk between letters or digits (`arm*visit`), which a Markdown reader may
take for italics (a literal asterisk is written `\\*` or set in a code span); and a
folder of the job named in the form's text, which the reader does not hold.

Markdown is converted with `mistune` when installed, else with a small built-in
converter that covers what this script writes. In the built-in converter emphasis
opens only before a non-space and after neither a letter, a digit nor an asterisk,
so significance stars after a number ("0.004**") print as written.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_rules  # noqa: E402
import issues as iss  # noqa: E402

SKILL_VERSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SKILL.md")


def suite_version():
    try:
        m = re.search(r'^\s*version:\s*"?([0-9][^"\s]*)"?', open(SKILL_VERSION_FILE).read(), re.M)
        return m.group(1) if m else "?"
    except OSError:
        return "?"


def indent(text, n=3):
    return "\n".join((" " * n + ln) if ln.strip() else "" for ln in text.split("\n"))


def issue_head(k, i):
    """The line that opens an issue in the form: number, title in bold, location, tags."""
    loc = i["fields"].get("location", "").strip()
    tag = []
    ch = i["fields"].get("change", "").strip().lower()
    if ch and ch != "none":
        tag.append({"text": "text", "code": "R code",
                    "text and code": "text and R code"}.get(ch, ch))
    if i["fields"].get("clarification", "").strip().lower() == "yes":
        tag.append("needs clarification")
    head = f"{k}. **{i['title']}**"
    if loc:
        head += f" ({loc})"
    if tag:
        head += f" [{', '.join(tag)}]"
    return head


def answer_head(a):
    """The line that opens an answer in the form: number, the question in italics."""
    return f"{a['q']}. *{a['question']}*"


def build_markdown(led, final, problems, root=None):
    meta, secs = led["meta"], led["sections"]
    product = meta.get("product") or meta.get("statistical-product") or "statistical product"
    out = [f"# Consistency review: {product}", ""]
    facts = [f"**Prepared:** {meta.get('date') or datetime.date.today().isoformat()}",
             f"**Review depth:** {meta.get('depth', 'standard')}",
             f"**Patient data:** {data_mode_words(meta.get('data-mode', 'none'))}"]
    out += [" · ".join(facts), ""]
    out += ["> Pre-human review prepared by an AI agent with the review skills "
            f"(v{suite_version()}). It prepares the consistency review by a second "
            "statistician and does not replace it.", ""]
    if not final:
        why = "; ".join(problems) if problems else "rendered without --finalize"
        out += [f"> **Preview, not final:** {why}.", ""]
    out += ["## Assignment", "", secs.get("assignment", "").strip() or "(not given)", ""]
    out += ["## Review", "", "### Decision", ""]
    for ticked, label in iss.decision(led["issues"], led["answers"]):
        out.append(f"- [{'x' if ticked else ' '}] {label}")
    out += ["", "### General comments", "", secs.get("general comments", "").strip(), ""]
    labels = iss.form_labels(led["issues"])
    for sev, title in (("Major", "Major issues"), ("Minor", "Minor issues")):
        out += [f"### {title}", ""]
        items = [(int(lab.split()[-1]), i) for lab, i in zip(labels, led["issues"])
                 if lab.split()[0] == sev]
        if not items:
            out += ["None identified.", ""]
        for k, i in items:
            out += [issue_head(k, i), "", indent(i["body"]), ""]
    out += ["### Answers to the issues listed in the assignment", ""]
    if not led["answers"]:
        out += ["No questions were listed.", ""]
    for a in sorted(led["answers"], key=lambda a: a["q"] or 0):
        out += [answer_head(a), "", indent(a["answer"]), ""]
    nc = secs.get("not checked", "").strip()
    if nc:
        out += ["### What this review could not check", "", nc, ""]
    ev = [(lab, iss.evidence(root, i)) for lab, i in iss.form_order(led["issues"])] \
        if root else []
    if any(files for _, files in ev):
        out += ["## Evidence behind each issue", "",
                "The scripts, logs and tables each issue rests on, relative to this folder.", ""]
        for lab, files in ev:
            if files:
                out.append(f"- **{lab}.** " + " · ".join(f"[{f}]({f})" for f in files))
        out.append("")
    out += ["---", "",
            f"<!-- stats-consistency-review build: ledger={os.path.basename(led['path'])} "
            f"sha256={led['sha256']} final={'yes' if final else 'no'} "
            f"generated={datetime.datetime.now().isoformat(timespec='seconds')} -->", ""]
    return "\n".join(out)


def data_mode_words(mode):
    return {"none": "none read by the AI agent",
            "synthetic": "none read; code run on synthetic data",
            "shared": "read under the recorded clearance"}.get((mode or "").strip().lower(), mode)


# ---- Markdown to HTML ------------------------------------------------------------------

CODE_SPAN = re.compile(r"`([^`\n]+)`")
BOLD = re.compile(r"(?<![\w*])\*\*(?=[^\s*])(.+?)(?<=[^\s*])\*\*")
ITALIC = re.compile(r"(?<![\w*])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![\w*])")
ESCAPED_STAR = "\x01"


def inline(s):
    """Code spans, bold, italics and links. A code span is set aside first, so nothing
    inside it is read as markup; `\\*` is a literal asterisk."""
    spans = []

    def keep(m):
        spans.append(m.group(1))
        return f"\x00{len(spans) - 1}\x00"

    s = CODE_SPAN.sub(keep, s).replace("\\*", ESCAPED_STAR)
    s = html.escape(s, quote=False)
    s = BOLD.sub(r"<strong>\1</strong>", s)
    s = ITALIC.sub(r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = s.replace(ESCAPED_STAR, "*")
    return re.sub(r"\x00(\d+)\x00",
                  lambda m: f"<code>{html.escape(spans[int(m.group(1))], quote=False)}</code>", s)


BUILD_LINE = re.compile(r"(?m)^<!-- stats-consistency-review build: .*? -->[ \t]*\n?")


def md_to_html(md):
    # The build line is the form's own comment and never prints. mistune escapes raw
    # HTML (as it must for a ledger's text), so it is set aside and appended as written.
    build = BUILD_LINE.findall(md)
    md = BUILD_LINE.sub("", md)
    try:
        import mistune  # type: ignore
        render = mistune.create_markdown(plugins=["table", "task_lists"])
        body = render(md)
    except Exception:  # noqa: BLE001 — fall back to the built-in converter
        body = simple_md(md)
    return body + "".join(b.strip() + "\n" for b in build)


def simple_md(md):
    """Headings, paragraphs, block quotes, rules, pipe tables, and nested ordered and
    unordered lists (with task boxes) — the subset this script writes."""
    lines = md.split("\n")
    out, i = [], 0

    ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")

    def next_nonblank(j):
        while j < len(lines) and not lines[j].strip():
            j += 1
        return j

    def ends_paragraph(ln, base=None):
        """Whether `ln` ends a running paragraph (CommonMark): a heading, quote or rule;
        an item of the enclosing list (indent at most `base`); or a list that may
        interrupt a paragraph: a bullet, or an ordered list starting at 1. A wrapped
        line such as "147) leaves ..." is continuation text, not a list."""
        if re.match(r"^\s*(#{1,6}\s|>|-{3,}\s*$)", ln):
            return True
        m = ITEM.match(ln)
        if m is None:
            return False
        if base is not None and len(m.group(1)) <= base:
            return True
        mark = m.group(2)
        return not mark[0].isdigit() or mark[:-1] == "1"

    def list_block(i, base):
        first = ITEM.match(lines[i])
        ordered = first.group(2)[0].isdigit()
        tag = "ol" if ordered else "ul"
        attrs = (f' start="{first.group(2)[:-1]}"'
                 if ordered and first.group(2)[:-1] not in ("1", "") else "")
        html_ = [f"<{tag}{attrs}>"]
        while i < len(lines):
            m = ITEM.match(lines[i])
            if m is None:
                if not lines[i].strip():
                    j = next_nonblank(i + 1)
                    mj = ITEM.match(lines[j]) if j < len(lines) else None
                    if mj and len(mj.group(1)) == base and mj.group(2)[0].isdigit() == ordered:
                        i = j
                        continue
                    if mj and len(mj.group(1)) > base:
                        i = j
                        continue
                break
            ind = len(m.group(1))
            if ind < base:
                break
            if ind > base:
                sub, i = list_block(i, ind)
                if html_[-1].endswith("</li>"):
                    html_[-1] = html_[-1][:-5] + sub + "</li>"
                else:
                    html_.append(f"<li>{sub}</li>")
                continue
            if m.group(2)[0].isdigit() != ordered:
                break
            first = [m.group(3)]
            i += 1
            # the item's first paragraph continues on the following lines
            while i < len(lines) and lines[i].strip() and not ends_paragraph(lines[i], base):
                first.append(lines[i].strip())
                i += 1
            item = " ".join(first)
            box = re.match(r"^\[([ xX])\]\s+(.*)$", item)
            if box:
                item = ("&#9746; " if box.group(1).lower() == "x" else "&#9744; ") + inline(box.group(2))
                cls = ' class="task"'
            else:
                item, cls = inline(item), ""
            paras, cur = [], []
            while i < len(lines):
                ln = lines[i]
                if not ln.strip():
                    j = next_nonblank(i + 1)
                    if j < len(lines) and re.match(r"^\s{%d,}\S" % (base + 2), lines[j]) \
                            and not ITEM.match(lines[j]):
                        if cur:
                            paras.append(" ".join(cur))
                            cur = []
                        i = j
                        continue
                    break
                if cur and not ends_paragraph(ln, base):
                    cur.append(ln.strip())
                    i += 1
                    continue
                if ITEM.match(ln):
                    break
                if len(ln) - len(ln.lstrip()) >= base + 2:
                    cur.append(ln.strip())
                    i += 1
                    continue
                break
            if cur:
                paras.append(" ".join(cur))
            body = "".join(f"<p>{inline(p)}</p>" for p in paras)
            html_.append(f"<li{cls}>{item}{body}</li>")
        html_.append(f"</{tag}>")
        return "".join(html_), i

    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("<!--"):
            out.append(ln)
            i += 1
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if h:
            n = len(h.group(1))
            out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
            i += 1
            continue
        if re.match(r"^-{3,}\s*$", ln):
            out.append("<hr>")
            i += 1
            continue
        if ln.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").rstrip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(buf))}</p></blockquote>")
            continue
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1].strip().lstrip("|")):
            hdr = iss.table_cells(ln)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(iss.table_cells(lines[i]))
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in hdr) +
                       "</tr></thead><tbody>" + "".join(
                           "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) +
                       "</tbody></table>")
            continue
        if ITEM.match(ln):
            block, i = list_block(i, len(ln) - len(ln.lstrip()))
            out.append(block)
            continue
        buf = [ln.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not ends_paragraph(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(buf))}</p>")
    return "\n".join(out)


CSS = """
:root { --ink:#2F393E; --muted:#5b676d; --accent:#00858C; --line:#d6dfe1; --bg:#ffffff;
        --soft:#eef6f5; }
@media (prefers-color-scheme: dark) { :root { --ink:#e6eceb; --muted:#a9b6b8; --accent:#5cc3c8;
        --line:#3a4448; --bg:#1b2124; --soft:#243035; } }
html { background: var(--bg); }
body { font: 15px/1.55 "Source Sans Pro", "Segoe UI", system-ui, sans-serif; color: var(--ink);
       background: var(--bg); max-width: 860px; margin: 2rem auto; padding: 0 16px;
       overflow-wrap: anywhere; }
h1 { font-size: 1.6rem; margin: 0 0 .4rem; color: var(--accent); }
h2 { font-size: 1.25rem; border-bottom: 2px solid var(--accent); padding-bottom: .2rem; margin-top: 2rem; }
h3 { font-size: 1.05rem; margin-top: 1.5rem; }
blockquote { margin: .8rem 0; padding: .5rem .9rem; background: var(--soft);
             border-left: 4px solid var(--accent); color: var(--muted); }
blockquote p { margin: 0; }
li { margin: .35rem 0; } li.task { list-style: none; margin-left: -1.2rem; }
li p { margin: .35rem 0; }
code { font-size: .92em; background: var(--soft); padding: 0 .25em; border-radius: 3px; }
table { border-collapse: collapse; margin: .8rem 0; } th, td { border: 1px solid var(--line); padding: .3rem .5rem; }
hr { border: 0; border-top: 1px solid var(--line); margin: 2rem 0 1rem; }
@media print { body { margin: 0; max-width: none; font-size: 11pt; } blockquote { break-inside: avoid; } }
"""


def build_html(md, title):
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>\n"
            f"{md_to_html(md)}\n</body></html>\n")


def org_inline(s):
    s = s.replace("\\*", ESCAPED_STAR)
    s = re.sub(r"\*\*([^*]+)\*\*", r"*\1*", s)
    s = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])", r"/\1/", s)
    return re.sub(r"`([^`]+)`", r"~\1~", s).replace(ESCAPED_STAR, "*")


def build_org(led, root=None, final=False, problems=()):
    """The review template's org layout: *** CONSISTENCY REVIEW, **** Assignment, …
    A preview says so under the heading; the build line closes the file as an org
    comment, so a final form opens exactly as the template does."""
    secs = led["sections"]
    out = ["*** CONSISTENCY REVIEW"]
    if not final:
        why = "; ".join(problems) if problems else "rendered without --finalize"
        out.append(f"Preview, not final: {why}.")
    out += ["**** Assignment"]
    out += [org_inline(ln) for ln in secs.get("assignment", "").strip().split("\n")]
    out += ["**** Review", "***** Decision"]
    for ticked, label in iss.decision(led["issues"], led["answers"]):
        out.append(f"- [{'X' if ticked else ' '}] {label}")
    out += ["***** General Comments"]
    out += [org_inline(ln) for ln in secs.get("general comments", "").strip().split("\n")]
    labels = iss.form_labels(led["issues"])
    for sev, title in (("Major", "Major Issues"), ("Minor", "Minor Issues")):
        out.append(f"***** {title}")
        for lab, i in zip(labels, led["issues"]):
            if lab.split()[0] != sev:
                continue
            loc = i["fields"].get("location", "").strip()
            out.append(f"{lab.split()[-1]}. *{org_inline(i['title'])}*" + (f" ({loc})" if loc else ""))
            out += ["  " + org_inline(ln) if ln.strip() else "" for ln in i["body"].split("\n")]
    out.append("***** Answer to issues listed in 'Assignment'")
    for a in sorted(led["answers"], key=lambda a: a["q"] or 0):
        out.append(f"- /{org_inline(a['question'])}/")
        out += ["  " + org_inline(ln) if ln.strip() else "" for ln in a["answer"].split("\n")]
    nc = secs.get("not checked", "").strip()
    if nc:
        out += ["***** Not checked by the AI review"] + [org_inline(ln) for ln in nc.split("\n")]
    if root:
        ev = [(lab, iss.evidence(root, i)) for lab, i in iss.form_order(led["issues"])]
        if any(files for _, files in ev):
            out.append("***** Evidence behind each issue")
            for lab, files in ev:
                if files:
                    out.append(f"- {lab}: " + " · ".join(f"[[file:{f}][{f}]]" for f in files))
    out.append(f"# stats-consistency-review build: ledger={os.path.basename(led['path'])} "
               f"sha256={led['sha256']} final={'yes' if final else 'no'}")
    return "\n".join(out) + "\n"


REVIEWER_NOTE = """\
# For the reviewer

This folder holds a draft of the consistency review of {product}, prepared by an AI agent
with the review skills (v{version}, depth {depth}; {status}). It prepares your review
and does not replace it: you decide what goes into the form, and you sign it.

- **Read** `CONSISTENCY_REVIEW.html` (or `.md`). Edit the form in `CONSISTENCY_REVIEW.org`,
  or copy what you keep into your review template.
{source}- **Check a claim** through the links under "Evidence behind each issue" at the end of
  the form: the scripts, logs and tables behind each number.
- **Record your decision** on every issue in `DISPOSITIONS.md` (kept, edited or dropped,
  with a reason), then have the file checked: ask Claude Code in this folder to "check my
  dispositions" (it runs `scripts/check_dispositions.py` of the stats-consistency-review
  skill on the file).
- **Ask questions** by opening Claude Code in this folder with the review skills
  available: "Walk me through Major 1", "Re-run the sample size with a correlation of
  0.6". It answers from the evidence, re-runs in `work/followup/`, records the decisions
  you state, and changes the form only when you ask.
"""


# Only where an issue carries an anchor: the annotate step then writes the copy.
REVIEWER_SOURCE = """\
- **In the source**, `work/annotated/` holds a copy of the `.qmd` with a `REVIEW` comment
  at each line an issue concerns; the comments carry the form's labels (Major 1, Minor 2).
"""

VERIFY_RECORD = "work/digest/verify-pass.md"
INTERNAL_FIELD = re.compile(
    r"(?im)^[ \t]*(?:[-*+][ \t]+)?[*_`]*(severity-reason|severity|change|clarification|category|"
    r"evidence|location|anchor|sources|status|basis)[*_`]*[ \t]*:")
SIG_STARS = re.compile(r"(?<=[0-9)%])\*{1,3}")
STRAY_MARKUP = (("**", "an unclosed bold marker"), ("`", "an unclosed code span"),
                ("](", "a broken link"), ("<!--", "comment text"))
FENCED = re.compile(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$")
LOOSE_STAR = re.compile(r"\w+\*+\w+")
# A folder of the job. The reader holds the form, not the job: the form names a
# document, and a code line as `file.qmd:line`. `analysis/`, `review/` and `work/`
# count only with a folder or file the job tree puts there, since a product's own
# source may have folders of those names.
JOB_PATH = re.compile(
    r"(?<![\w/.-])(?:0[1-5]_(?:product|governing|previous|data|synthetic)/|lit/|"
    r"work/(?:pkg|synthetic|scripts|logs|results|challenge|annotated|digest|followup)/|"
    r"analysis/(?:document|code-and-data|statements)/|"
    r"review/(?:extracts/|[\w-]+-REPORT\.md|intake-scan\.json))")


class PrintedText(HTMLParser):
    """The text of converted HTML, with or without what stands in code."""

    def __init__(self, code=True):
        super().__init__(convert_charrefs=True)
        self.code, self.depth, self.text = code, 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("code", "pre"):
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in ("code", "pre") and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if self.code or not self.depth:
            self.text.append(data)


def printed(md, code=True):
    """What a reader sees of a piece of Markdown."""
    parser = PrintedText(code)
    parser.feed(md_to_html(md))
    return "".join(parser.text)


def same_print(plain, wrapped):
    """Whether a text prints the same inside the form's bold or italic type as on its
    own, both set as the list item the form makes of it."""
    return " ".join(printed(f"1. {plain}").split()) == " ".join(printed(f"1. {wrapped}").split())


def loose_stars(raw):
    """Terms with an asterisk between letters or digits (`arm*visit`, `2*SE`) outside
    code and outside emphasis that closes: a Markdown reader may take two of them for
    the ends of an italic span."""
    text = CODE_SPAN.sub(" ", FENCED.sub(" ", raw)).replace("\\*", " ")
    text = ITALIC.sub(r"\1", BOLD.sub(r"\1", text))
    return sorted(set(LOOSE_STAR.findall(text)))


def render_problems(led):
    """What would print wrongly in the form: an internal ledger field left in a body or
    a section (a field line below the field block is body text to the reader); markup
    that does not render, read off each block as the form prints it, outside code; a
    title or a question the form's own type garbles; an asterisk between letters or
    digits; a folder of the job named in the Assignment or in the review's text."""
    problems = []
    labels = iss.form_labels(led["issues"])
    # (where, what the author wrote, the block as the form prints it)
    parts = []
    for lab, i in zip(labels, led["issues"]):
        k = lab.split()[-1]
        loc = i["fields"].get("location", "")
        parts.append((lab, i["title"] + "\n\n" + loc + "\n\n" + i["body"], i["body"],
                      issue_head(k, i) + "\n\n" + indent(i["body"])))
        if not same_print(i["title"], f"**{i['title']}**"):
            problems.append(f"{lab}: the title does not print as written inside the form's "
                            "bold type; write a literal asterisk as `\\*` or set the term "
                            "in a code span")
    for a in led["answers"]:
        where = f"the answer to question {a['q']}"
        parts.append((where, a["question"] + "\n\n" + a["answer"], a["answer"],
                      answer_head(a) + "\n\n" + indent(a["answer"])))
        if not same_print(a["question"], f"*{a['question']}*"):
            problems.append(f"question {a['q']}: the question does not print as written inside "
                            "the form's italic type; write a literal asterisk as `\\*` or "
                            "set the term in a code span")
    for name, key in (("the general comments", "general comments"),
                      ("the section on what was not checked", "not checked")):
        raw = led["sections"].get(key, "")
        parts.append((name, raw, raw, raw))
    for where, raw, body, built in parts:
        if not raw.strip():
            continue
        for m in INTERNAL_FIELD.finditer(body):
            problems.append(f"{where}: the line `{m.group(0).strip()}` reads as an internal "
                            "field of the ledger and would print; move it into the field "
                            "block under the heading, cut it, or reword the line")
        for term in loose_stars(raw):
            problems.append(f"{where}: the asterisk in `{term}` may print as italic type; set "
                            "the term in a code span or write the asterisk as `\\*`")
        # an asterisk written `\\*` is meant to print: it is no stray marker
        text = SIG_STARS.sub("", printed(built.replace("\\*", "\u2217"), code=False))
        for marker, what in STRAY_MARKUP:
            if marker in text:
                at = text.index(marker)
                context = text[max(0, at - 30):at + 30].replace("\n", " ")
                problems.append(f"{where}: {what} prints as `{marker}` (…{context}…)")
    # a line that reads as an internal field is reported above and does not print twice
    named = [("the Assignment", led["sections"].get("assignment", ""))]
    named += [(where, INTERNAL_FIELD.sub("\x00", raw)) for where, raw, _, _ in parts]
    for where, raw in named:
        seen = []
        for line in raw.split("\n"):
            if "\x00" in line:
                continue
            for m in JOB_PATH.finditer(line):
                if m.group(0) not in seen:
                    seen.append(m.group(0))
        for path in seen:
            problems.append(f"{where}: `{path}` is a folder of the job, which the reader "
                            "does not hold; name the document, give a code line as "
                            "`file.qmd:line`, or say in words what is missing")
    return problems


def errata_problems(root):
    """Items of ERRATA.md that block the final form: one that is open and not marked
    `finding-bearing: no`, and an `### E<n>.` item whose status cannot be read. A file
    without `### ` headings is read as one item."""
    path = os.path.join(root, "ERRATA.md")
    if not os.path.isfile(path):
        return []
    text = iss.read_text(path)
    chunks = re.split(r"(?m)^(?=### )", text) if re.search(r"(?m)^### ", text) else [text]
    out = []
    for chunk in chunks:
        head = re.match(r"### +(.*)", chunk)
        title = head.group(1).strip() if head else ""
        item = re.match(r"E\d+\b", title)
        status = corpus_rules.errata_field(chunk, "status")
        if status == "closed" or corpus_rules.errata_field(chunk, "finding-bearing") == "no":
            continue
        name = item.group(0) if item else (title[:60] or "an item without a heading")
        if status == "open":
            out.append(f"ERRATA.md: {name} is open and finding-bearing; the verdict stage "
                       "closes it before the form is final")
        elif item:
            out.append(f"ERRATA.md: {name} gives no `status: open | closed` and no "
                       "`finding-bearing: no`, so it counts as open")
    return out


def finalize_problems(led, root):
    problems = []
    if (led["meta"].get("status") or "").strip().upper() != "COMPLETE":
        problems.append(f"ledger status is {led['meta'].get('status') or 'missing'}, not COMPLETE")
    for name in ("ISSUES.facts.md", "ISSUES.coverage.md"):
        if not iss.gate_record_ok(os.path.join(root, name), led["sha256"]):
            problems.append(f"{name} has no gate record for this ledger revision "
                            f"(sha256:{led['sha256'][:12]})")
    if not iss.gate_record_ok(os.path.join(root, VERIFY_RECORD), led["sha256"]):
        problems.append(f"the verify pass has not read a preview of this ledger revision "
                        f"({VERIFY_RECORD} has to end with `gate: <context> — <date> — "
                        f"sha256:{led['sha256'][:12]}`)")
    import check_issue_coverage  # noqa: E402
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        cov = check_issue_coverage.main([led["path"]])
    if cov != 0:
        problems.append("the coverage gate fails (run check_issue_coverage.py)")
    problems += errata_problems(root)
    man = os.path.join(root, "HANDOFF.manifest.json")
    depth = (led["meta"].get("depth") or "").strip().lower()
    if os.path.exists(man):
        data = json.load(open(man, encoding="utf-8"))
        for p, rec in data.get("inputs", {}).items():
            full = os.path.join(root, p)
            if isinstance(rec, dict) and rec.get("sha256"):
                if not os.path.exists(full) or iss.sha256_file(full) != rec["sha256"]:
                    problems.append(f"accepted input {p} changed since the handoff")
    elif depth == "full":
        problems.append("depth full needs the audit's HANDOFF.manifest.json")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ledger")
    ap.add_argument("--out-stem", default="CONSISTENCY_REVIEW")
    ap.add_argument("--org", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    a = ap.parse_args(argv)
    ledger = os.path.abspath(a.ledger)
    root = os.path.dirname(ledger)
    led = iss.read_issues(ledger)
    wrong = render_problems(led)
    for w in wrong:
        print(f"RENDER {w}")
    for lab, i in iss.form_order(led["issues"]):
        for rel in iss.working_copy_sources(root, i):
            print(f"NOTE {lab}: {rel} lies in the working copy, which is not committed, so "
                  "the form does not link it; copy what the issue rests on to work/results/ "
                  "and name that path in `sources:`")
    problems = finalize_problems(led, root)
    if wrong:
        problems.append(f"{len(wrong)} thing{'s' if len(wrong) != 1 else ''} would print wrongly "
                        "(the RENDER lines of this script)")
    if a.finalize and problems:
        for p in problems:
            print(f"REFUSED {p}")
        print("FINALIZE REFUSED: nothing written.")
        return 1
    final = a.finalize and not problems
    md = build_markdown(led, final, problems, root)
    stem = os.path.join(root, a.out_stem)
    with open(stem + ".md", "w", encoding="utf-8") as fh:
        fh.write(md)
    title = "Consistency review: " + (led["meta"].get("product") or "statistical product")
    with open(stem + ".html", "w", encoding="utf-8") as fh:
        fh.write(build_html(md, title))
    written = [stem + ".md", stem + ".html"]
    if a.org:
        with open(stem + ".org", "w", encoding="utf-8") as fh:
            fh.write(build_org(led, root, final, problems))
        written.append(stem + ".org")
    disp = os.path.join(root, "DISPOSITIONS.md")
    if os.path.exists(disp) and not iss.dispositions_untouched(disp):
        print("DISPOSITIONS.md exists: left unchanged (the reviewer's decisions)")
    else:
        with open(disp, "w", encoding="utf-8") as fh:
            fh.write(iss.dispositions_template(led))
        written.append(disp)
    with open(os.path.join(root, "REVIEWER.md"), "w", encoding="utf-8") as fh:
        fh.write(REVIEWER_NOTE.format(
            product=led["meta"].get("product") or "the statistical product",
            version=suite_version(), depth=led["meta"].get("depth", "standard"),
            status="final" if final else "a preview, not final",
            source=REVIEWER_SOURCE if any(i["fields"].get("anchor", "").strip()
                                          for i in led["issues"]) else ""))
    written.append(os.path.join(root, "REVIEWER.md"))
    boxes = iss.decision(led["issues"], led["answers"])
    print("Decision: " + "; ".join(("[x] " if t else "[ ] ") + l.split(" (")[0] for t, l in boxes))
    for w in written:
        print(f"wrote {os.path.relpath(w, root)}")
    print("FINAL" if final else "PREVIEW" + (f" ({'; '.join(problems)})" if problems else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
