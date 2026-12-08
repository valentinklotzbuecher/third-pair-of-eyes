"""jobfiles.py — shared readers for a stats-review job folder.

Standard library only. Imported by scan_job.py and check_job.py here, and by the
stats-review-audit and stats-consistency-review scripts (they add this folder to
sys.path). Nothing here opens a data file: the readers touch only the assignment,
intake, ledgers and reports the review itself writes, plus Quarto source text.
"""
import csv
import datetime
import json
import os
import re

PRODUCT_TYPES = ("sse", "protocol", "sap", "report", "manuscript", "other")
DATA_MODES = ("none", "synthetic", "shared")
DEPTHS = ("quick", "standard", "full")

# Extensions treated as data-like by the clearance guard (lower case, with dot).
DATA_EXTENSIONS = frozenset({
    ".csv", ".tsv", ".rds", ".rda", ".rdata", ".sav", ".zsav", ".por", ".dta",
    ".sas7bdat", ".sas7bcat", ".xpt", ".xlsx", ".xls", ".xlsm", ".ods",
    ".parquet", ".feather", ".arrow", ".sqlite", ".db", ".mdb", ".accdb",
    ".h5", ".hdf5", ".fst", ".qs", ".json", ".ndjson", ".jsonl",
})
# Directories that hold tooling or caches, never inputs under review.
INFRA_DIRS = frozenset({".git", ".svn", ".quarto", "_extensions", "renv",
                        "__pycache__", ".Rproj.user", "_freeze", "site_libs"})
# Folders the review itself writes.
REVIEW_DIRS = frozenset({"review", "analysis", "work"})
PACKET_DIRS = ("01_product", "02_governing", "03_previous", "04_data",
               "05_synthetic", "lit")

PLACEHOLDER = re.compile(r"^\s*<[^>]*>\s*$")
FIELD_LINE = re.compile(r"^\s*[-*]\s+([A-Za-z][A-Za-z ()/'-]*?)\s*:\s*(.*?)\s*$")


# Proportion. A product of at most SHORT_PAGES rendered pages is "short"; its review
# runs fewer agents and writes less. The limits are word targets the skills state; the
# gates fail only above TOLERANCE times a limit, so a slightly long report is not
# rewritten.
SHORT_PAGES = 10
TOLERANCE = 1.25
WORD_LIMITS = {
    "short": {"stage report": 1500, "module report": 600, "challenge report": 1500,
              "synthesis": 3000, "chain map": 400},
    "long": {"stage report": 4000, "module report": 2000, "challenge report": 4000,
             "synthesis": 8000, "chain map": 1000},
}


def product_pages(root):
    """Rendered pages of the product's PDFs (under 01_product/), from the intake scan;
    None when the scan or the page counts are missing."""
    try:
        with open(os.path.join(root, "review", "intake-scan.json"), encoding="utf-8") as fh:
            scan = json.load(fh)
    except (OSError, ValueError):
        return None
    pages = [int(str(r.get("pages", "")).strip()) for r in scan.get("pdfs", [])
             if str(r.get("path", "")).replace("\\", "/").startswith("01_product/")
             and str(r.get("pages", "")).strip().isdigit()]
    return sum(pages) if pages else None


def size_class(root):
    """`short` for a product of at most SHORT_PAGES rendered pages, else `long` (also
    when the page count is unknown, so an unknown size never tightens a limit)."""
    n = product_pages(root)
    return "short" if n is not None and n <= SHORT_PAGES else "long"


def word_count(text):
    """Words as every length limit counts them: whitespace-separated tokens that carry
    a letter or a digit (a table's pipes and rules, a dash or an arrow are no words)."""
    return sum(1 for t in re.findall(r"\S+", text or "") if re.search(r"\w", t))


def limit_kind(rel):
    """The length limit a text of the job falls under, by its path; None for a file that
    has none. The chain map's count leaves its tables out (`prose`)."""
    rel = rel.replace("\\", "/")
    name = os.path.basename(rel)
    if rel == "SYNTHESIS.md":
        return "synthesis"
    if name == "chain-map.md":
        return "chain map"
    if name.endswith("-REPORT.md") or "-REPORT-" in name:
        if rel.startswith("analysis/"):
            return "module report"
        return "challenge report" if name.startswith("challenge-REPORT") else "stage report"
    return None


def prose(text):
    """Markdown text without the lines of its pipe tables: what a word limit counts
    where the text must carry a table (a table's rows hold paths and IDs, not prose)."""
    return "\n".join(line for line in (text or "").splitlines()
                     if not line.strip().startswith("|"))


def is_placeholder(value):
    """True for an unfilled template value such as `<none | synthetic | shared>`."""
    return value is None or not value.strip() or bool(PLACEHOLDER.match(value))


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def norm_key(key):
    return re.sub(r"[^a-z0-9]+", "_", key.strip().lower()).strip("_")


def read_assignment(root):
    """Parse 00_ASSIGNMENT.md. Returns a dict with the `- Field: value` lines (keys
    normalised: `data_mode`, `product_type`, `documents`, …), `questions` (the
    numbered items under the questions heading), `dependencies` (bullets under the
    documents heading) and `path`. Returns None when the file is missing."""
    path = os.path.join(root, "00_ASSIGNMENT.md")
    if not os.path.exists(path):
        return None
    text = strip_comments(read_text(path))
    out = {"path": path, "questions": [], "dependencies": []}
    section = ""
    for line in text.splitlines():
        h = re.match(r"^\s*#{1,6}\s+(.*?)\s*$", line)
        if h:
            section = h.group(1).lower()
            continue
        if "issues for reviewer" in section or section.startswith("question"):
            q = re.match(r"^\s*(\d+)[.)]\s+(.*\S)\s*$", line)
            if q and not is_placeholder(q.group(2)):
                out["questions"].append(q.group(2))
            continue
        if "depends on" in section or "other documents" in section:
            b = re.match(r"^\s*[-*]\s+(.*\S)\s*$", line)
            if b and not re.search(r"<[^>]*>", b.group(1)):
                out["dependencies"].append(b.group(1))
            continue
        m = FIELD_LINE.match(line)
        if m:
            out[norm_key(m.group(1))] = m.group(2)
    return out


def field(assign, key, default=None):
    """A filled-in assignment field, lower-cased and stripped, or `default`."""
    if not assign:
        return default
    v = assign.get(key)
    if is_placeholder(v):
        return default
    return v.strip()


def data_mode(assign):
    v = field(assign, "data_mode")
    return v.lower() if v else None


def depth(assign):
    v = field(assign, "depth")
    return v.lower() if v and v.lower() in DEPTHS else "standard"


def product_type(assign):
    v = field(assign, "product_type")
    return v.lower() if v else None


def non_patient_files(assign):
    """Paths listed under `Non-patient files:` (comma or semicolon separated). A remark
    in parentheses is dropped before the list is split, so it may hold a comma."""
    v = field(assign, "non_patient_files")
    if not v or v.lower() in ("none", "n/a", "not applicable"):
        return []
    out = []
    for p in re.split(r"[;,]", re.sub(r"\([^()]*\)", "", v)):
        p = p.strip().strip("`")
        if p:
            out.append(p)
    return out


def load_csv(path):
    """(columns, rows) for a CSV the review wrote; rows are dicts. Missing → (None, [])."""
    if not os.path.exists(path):
        return None, []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        rows = [r for r in reader if any((v or "").strip() for v in r.values())]
        return [c.strip() for c in (reader.fieldnames or [])], rows


def read_text(path):
    """A text file of the job, without a byte-order mark; a byte that is not UTF-8
    reads as a replacement character instead of stopping a gate."""
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()


HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = ("```", "~~~")


def md_lines(text):
    """(line number, line, fenced) for every line of markdown text. A line inside a
    code fence, and the fence line itself, is fenced: a `## ` there is R output or a
    comment, never a heading."""
    fence = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(FENCE):
            fence = not fence
            yield n, line, True
        else:
            yield n, line, fence


def md_headings(text):
    """[(level, title, line number)] of the headings in markdown text."""
    out = []
    for n, line, fenced in md_lines(text):
        m = None if fenced else HEADING.match(line)
        if m:
            out.append((len(m.group(1)), m.group(2), n))
    return out


def md_sections(path):
    """[(level, title, start_line)] of the markdown headings in a file."""
    if not os.path.exists(path):
        return []
    return md_headings(read_text(path))


def md_section(text, title, level=2, prefix=False):
    """The body of the first section of that level titled `title` (case ignored;
    with `prefix`, a title that starts with it), as [(line number, line, fenced)]. It
    ends at the next heading of that level or above. None when there is no such
    section."""
    want = title.strip().lower()
    body, inside = [], False
    for n, line, fenced in md_lines(text):
        m = None if fenced else HEADING.match(line)
        if m and len(m.group(1)) <= level:
            if inside:
                break
            got = m.group(2).strip().lower()
            inside = len(m.group(1)) == level and (got.startswith(want) if prefix
                                                   else got == want)
        elif inside:
            body.append((n, line, fenced))
    return body if inside else None


def section_text(text, title, level=2):
    """The body of that section as text, trimmed; "" when it is missing or empty."""
    body = md_section(text, title, level)
    return "\n".join(line for _, line, _ in body or []).strip()


def finding_blocks(text):
    """[(line number, heading, [body lines])] for each `### ` block under the
    `## Findings` section of a report."""
    out, cur = [], None
    for n, line, fenced in md_section(text, "findings", prefix=True) or []:
        if not fenced and line.startswith("### "):
            cur = (n, line[4:].strip(), [])
            out.append(cur)
        elif cur:
            cur[2].append(line)
    return out


FIELD_LINE_OF_FINDING = re.compile(
    r"^\s*(?:[-*+]\s+)?[*_`]*(bears on|where|evidence|fix)[*_`]*\s*:[*_`\s]*(.*?)[*_`\s]*$",
    re.I)


def field_lines(lines):
    """[(name, value, line)] for the field lines of a finding block: `bears on:`,
    `where:`, `evidence:` and `fix:` at the start of a line, as a list item or set in
    bold too."""
    out = []
    for line in lines:
        m = FIELD_LINE_OF_FINDING.match(line)
        if m:
            out.append((m.group(1).lower(), m.group(2), line.strip()))
    return out


NA_STUB = re.compile(r"(?m)^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE\b(.*)$")


def na_stub(text):
    """The reason on a `Status: NOT_APPLICABLE — <reason>` line: "" when the line
    gives none, None when the text has no such line."""
    m = NA_STUB.search(text)
    if not m:
        return None
    return m.group(1).strip(" \t*_`").lstrip("—–-:").strip(" \t*_`")


SUITE_VERSION = re.compile(r"(?im)^\W*Suite version\W*?v?(\d+\.\d+(?:\.\d+)?)")
INTAKE_DATE = re.compile(r"(?im)^\W*(?:Intake date|Run started)\W*?(\d{4}-\d{2}-\d{2})")


def suite_version(text):
    """The `Suite version:` an intake record gives, or None. The gate and the audit
    read the line through this one pattern, whatever markup stands around the value."""
    m = SUITE_VERSION.search(text)
    return m.group(1) if m else None


def intake_date(text):
    """(date, as written) from the `Intake date:` (or `Run started:`) line of an
    intake record. Both None when there is no such line; the date None when what is
    written is not a date."""
    m = INTAKE_DATE.search(text)
    if not m:
        return None, None
    try:
        return datetime.date.fromisoformat(m.group(1)), m.group(1)
    except ValueError:
        return None, m.group(1)


PATH_SUFFIX = re.compile(r"(#.*|:\d+(?:\s*[-–]\s*\d+)?)$")


def job_path(root, named):
    """The absolute path of a file or folder a ledger names, when it lies inside the
    job root and exists; None for an empty name, the root itself, an absolute path, a
    path that climbs out of the job or one that is not there. Backticks and a
    `#anchor`, `:line` or `:line-line` suffix are not part of the name."""
    rel = PATH_SUFFIX.sub("", named.strip().strip("`").strip()).strip("`").strip()
    if not rel or os.path.isabs(rel):
        return None
    base = os.path.realpath(root)
    full = os.path.realpath(os.path.join(base, rel))
    if full == base or os.path.commonpath([base, full]) != base or not os.path.exists(full):
        return None
    return full


def md_cells(line):
    """The cells of one row of a pipe table. A pipe that is escaped (`\\|`) or stands
    inside a code span belongs to its cell, and `\\|` reads as `|`: R's pipe, a model
    formula or `Pr(>|t|)` in a cell does not shift the columns after it."""
    s = line.strip()
    cells, cur, i, n, ticks = [], [], 0, len(s), 0
    while i < n:
        ch = s[i]
        if ch == "\\" and s[i + 1:i + 2] == "|":
            cur.append("|")
            i += 2
        elif ch == "`":
            j = i
            while j < n and s[j] == "`":
                j += 1
            run = j - i
            if ticks == run:
                ticks = 0
            elif not ticks and re.search(r"(?<!`)`{%d}(?!`)" % run, s[j:]):
                ticks = run                         # a span opens only where one closes
            cur.append(s[i:j])
            i = j
        elif ch == "|" and not ticks:
            cells.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(ch)
            i += 1
    cells.append("".join(cur))
    if len(cells) > 1 and s.startswith("|"):
        cells = cells[1:]
    if len(cells) > 1 and not cells[-1].strip():
        cells = cells[:-1]
    return [c.strip() for c in cells]


def md_tables(text):
    """Every pipe table in markdown text as (header_cells, [row_cells])."""
    tables = []
    lines = text.splitlines()
    i = 0
    while i < len(lines) - 1:
        if lines[i].strip().startswith("|") and re.match(
                r"^\s*\|?\s*:?-{2,}", lines[i + 1].strip().lstrip("|")):
            header = md_cells(lines[i])
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append(md_cells(lines[j]))
                j += 1
            tables.append((header, rows))
            i = j
        else:
            i += 1
    return tables


BLOCK_SCALAR = ("|", ">", "|-", ">-", "|+", ">+")


def front_matter(text):
    """Very small YAML front-matter reader for Quarto sources: nested mappings by
    indentation, scalars, block scalars and `- item` lists (list items are kept as
    text). Enough for title, author, date and params; anything it cannot read is
    skipped, never guessed. An empty value reads as {} (unset)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    body = []
    for line in lines[1:]:
        if line.strip() in ("---", "..."):
            break
        body.append(line)
    root = {}
    stack = [(-1, root, None, None)]          # (indent, container, parent, key)
    block = None                               # (indent, container, key, parts)
    for raw in body:
        indent = len(raw) - len(raw.lstrip(" "))
        if block is not None:
            if not raw.strip() or indent > block[0]:
                block[3].append(raw.strip())
                continue
            block[1][block[2]] = " ".join(p for p in block[3] if p)
            block = None
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = raw.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        _, container, parent, pkey = stack[-1]
        if line == "-" or line.startswith("- "):
            if isinstance(container, dict) and not container and parent is not None:
                lst = []
                parent[pkey] = lst
                stack[-1] = (stack[-1][0], lst, parent, pkey)
                container = lst
            if isinstance(container, list):
                container.append(unquote(line[1:].strip()))
            continue
        m = re.match(r"^([^:]+?):(?:\s+(.*)|\s*)$", line)
        if not m or not isinstance(container, dict):
            continue
        key = m.group(1).strip().strip("'\"")
        value = (m.group(2) or "").strip()
        if value in BLOCK_SCALAR:
            block = (indent, container, key, [])
        elif value == "":
            child = {}
            container[key] = child
            stack.append((indent, child, container, key))
        else:
            container[key] = unquote(value)
    if block is not None:
        block[1][block[2]] = " ".join(p for p in block[3] if p)
    return root


def unquote(value):
    v = value.strip()
    v = re.sub(r"\s+#.*$", "", v) if not v.startswith(("'", '"')) else v
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v
