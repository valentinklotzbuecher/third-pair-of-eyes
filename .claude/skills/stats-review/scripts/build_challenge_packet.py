#!/usr/bin/env python3
"""build_challenge_packet.py — assemble the evidence under test for the challenge stage.

The challenge agent gets its evidence from a source that has not seen the work: this
script builds it from the files on disk, so that the coordinator, which has seen the
work, neither chooses nor summarises it. It writes
`work/challenge/evidence-under-test.md`:

1. The statement-ledger rows, verbatim (`analysis/statements/statement-ledger.csv`):
   every row, or the rows `--rows` names for one group.
2. The draft answers to the assignment questions, verbatim
   (`analysis/statements/questions.csv`).
3. The chain map (`analysis/statements/chain-map.md`): its Joints table and its
   joined-up assessment, verbatim, or its `NOT_APPLICABLE` line.
4. Every finding in the stage and module reports: each `### ` heading under
   `## Findings`, with its file and line and its `bears on:`, `where:` and `evidence:`
   lines. Reports read: the document, code-and-data and statements reports, and every
   module report that is not a `NOT_APPLICABLE` stub. The text stays in the reports.
5. Every check in the manifest (`analysis/code-and-data/battery-manifest.csv`) with
   its result from `results.csv`: what the review ran, built or could not run.
6. The variants the review built (`variant_class` single_change, stacked, subset or
   external): each beside the baseline of its family, a stack beside its single
   changes, and every perturbation group with all its rows.

The packet states facts and paths and rates nothing. Its header carries the counts,
from which challenge groups are sized, and a hash of the ledger, which the job gate
compares with the ledger as it stands.

Usage:
    python3 build_challenge_packet.py [--root <job root>] [--rows ST01,ST02,...]
        [--out work/challenge/evidence-under-test.md]

Exit 1 when the statement ledger is missing or has no rows, or a requested row is not
in it: there is nothing to challenge, and a packet without it would look complete.
Standard library only; it opens the review's own ledgers and reports and no data file.
"""
import argparse
import csv
import hashlib
import io
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobfiles as jf  # noqa: E402

LEDGER = "analysis/statements/statement-ledger.csv"
QUESTIONS = "analysis/statements/questions.csv"
CHAIN_MAP = "analysis/statements/chain-map.md"
STAGE_REPORTS = ("review/document-REPORT.md", "review/code-and-data-REPORT.md",
                 "review/statements-REPORT.md")
MODULE_DIR = "analysis/code-and-data"
MANIFEST = "analysis/code-and-data/battery-manifest.csv"
RESULTS = "analysis/code-and-data/results.csv"
OUT = "work/challenge/evidence-under-test.md"

NA_STUB = re.compile(r"(?m)^[ \t>#*_`]*Status[*_`]*[ \t]*:[ \t*_`]*NOT_APPLICABLE\b.*$")
FIELD = re.compile(r"^\s*(bears on|where|evidence)\s*:", re.I)
VARIANTS = ("single_change", "stacked", "subset", "external")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def cell(row, col):
    """A CSV cell, stripped; NA reads as blank."""
    v = (row.get(col) or "").strip()
    return "" if v.upper() == "NA" else v


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join((c or "—").replace("|", "\\|").replace("\n", " ")
                                     for c in r) + " |")
    return out


def section(text, title):
    """The body of the first level-2 section with this title, trimmed."""
    buf, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().lower() == title.lower()
        elif inside:
            buf.append(line)
    return "\n".join(buf).strip()


def findings(text):
    """(line, heading, [field lines]) for each `### ` block under `## Findings`."""
    out, inside, cur = [], False, None
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith("findings")
            cur = None
        elif inside and line.startswith("### "):
            cur = (n, line[4:].strip(), [])
            out.append(cur)
        elif inside and cur and FIELD.match(line):
            cur[2].append(line.strip())
    return out


def ledger_block(path, want):
    """(csv text of the wanted rows, ids kept, sha256 of the whole file)."""
    raw = open(path, "rb").read()
    text = raw.decode("utf-8-sig")
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    if len(rows) < 2:
        sys.exit(f"FAIL: {LEDGER} has no rows to challenge.")
    ids = [r[0].strip() for r in rows[1:]]
    absent = [w for w in want if w not in ids]
    if absent:
        sys.exit(f"FAIL: rows not in {LEDGER}: {', '.join(absent)}.")
    keep = [r for r in rows[1:] if not want or r[0].strip() in want]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(rows[0])
    w.writerows(keep)
    return buf.getvalue().rstrip("\n"), [r[0].strip() for r in keep], \
        hashlib.sha256(raw).hexdigest()[:12]


class Results:
    """results.csv rows by manifest row: by `spec_id`, else by artifact where the
    results row names no `spec_id`."""

    def __init__(self, rows):
        self.by_spec, self.by_art = {}, {}
        for r in rows:
            if cell(r, "spec_id"):
                self.by_spec.setdefault(cell(r, "spec_id"), []).append(r)
            elif cell(r, "artifact"):
                self.by_art.setdefault(cell(r, "artifact"), []).append(r)

    def of(self, m):
        if cell(m, "id") in self.by_spec:
            return self.by_spec[cell(m, "id")]
        for a in re.split(r"[;,]\s*", cell(m, "artifact")):
            if a in self.by_art:
                return self.by_art[a]
        return []

    def text(self, m):
        return "; ".join(result_text(r) for r in self.of(m)) or "no results row"


def result_text(r):
    parts = []
    if cell(r, "estimate"):
        parts.append(" ".join(x for x in (cell(r, "quantity"), cell(r, "estimate")) if x))
    if cell(r, "ci_low") and cell(r, "ci_high"):
        parts.append(f"interval {cell(r, 'ci_low')} to {cell(r, 'ci_high')}")
    elif cell(r, "std_error"):
        parts.append(f"SE {cell(r, 'std_error')}")
    if cell(r, "p_value"):
        parts.append(f"p {cell(r, 'p_value')}")
    if cell(r, "printed_value"):
        parts.append(f"printed {cell(r, 'printed_value')}")
    return ", ".join(parts) or cell(r, "notes") or "no number"


def against_baseline(variant, base):
    """Facts that set one variant result beside the baseline result of the same
    quantity: how much of the estimate is kept, how the standard error compares, and
    whether the variant's interval covers the baseline estimate. No rating."""
    out = []
    b1, b0 = number(cell(variant, "estimate")), number(cell(base, "estimate"))
    s1, s0 = number(cell(variant, "std_error")), number(cell(base, "std_error"))
    lo, hi = number(cell(variant, "ci_low")), number(cell(variant, "ci_high"))
    if b1 is not None and b0:
        out.append(f"estimate {b1 / b0:.2f} of the baseline's")
    if s1 is not None and s0:
        out.append(f"standard error {s1 / s0:.2f} times the baseline's")
    if None not in (lo, hi, b0):
        out.append("its interval covers the baseline estimate" if lo <= b0 <= hi
                   else "its interval excludes the baseline estimate")
    return out


def variant_section(man, res):
    by_id = {cell(m, "id"): m for m in man}
    base = {}
    for m in man:
        if cell(m, "variant_class").lower() == "baseline" and res.of(m):
            base.setdefault(cell(m, "family"), m)
    rows, groups = [], {}
    for m in man:
        if cell(m, "perturbation_group"):
            groups.setdefault(cell(m, "perturbation_group"), []).append(m)
        cls = cell(m, "variant_class").lower()
        if cls not in VARIANTS:
            continue
        b = base.get(cell(m, "family"))
        facts = []
        for r in res.of(m):
            for r0 in (res.of(b) if b else []):
                if cell(r, "quantity") == cell(r0, "quantity"):
                    facts += against_baseline(r, r0)
        parents = [p.strip() for p in cell(m, "stacked_from").split(";") if p.strip()]
        rows.append((
            cell(m, "id"), cls, cell(m, "family"), cell(m, "spec"), cell(m, "state"),
            res.text(m),
            f"{cell(b, 'id')}: {res.text(b)}" if b else "no baseline row in this family",
            "; ".join(f"{p}: {res.text(by_id[p])}" if p in by_id else f"{p}: not in the manifest"
                      for p in parents),
            cell(m, "perturbation_group"), "; ".join(facts)))
    out = ["## 6. Variants the review built", ""]
    if not rows:
        out += ["No manifest row is classed single_change, stacked, subset or external.", ""]
    else:
        out += table(("id", "class", "family", "spec", "state", "result", "baseline of the family",
                      "single changes of a stack", "group", "beside the baseline"), rows) + [""]
    for label, members in sorted(groups.items()):
        out += [f"Perturbation group `{label}`, {len(members)} "
                f"row{'s' if len(members) != 1 else ''}:", ""]
        out += [f"- {cell(m, 'id')} ({cell(m, 'state') or 'no state'}): {res.text(m)}"
                for m in members] + [""]
    return out, len(rows)


def build(root, want):
    def path(rel):
        return os.path.join(root, rel)

    if not os.path.isfile(path(LEDGER)):
        sys.exit(f"FAIL: {LEDGER} is missing: the statements stage writes it before the "
                 "challenge.")
    block, kept, digest = ledger_block(path(LEDGER), want)
    parts = [f"## 1. Statement-ledger rows, verbatim (`{LEDGER}`)"
             + (f", rows {', '.join(kept)}" if want else ""), "", "```csv", block, "```", ""]

    parts += [f"## 2. Draft answers to the assignment questions (`{QUESTIONS}`)", ""]
    nq = 0
    if os.path.isfile(path(QUESTIONS)):
        text = read(path(QUESTIONS)).lstrip("\ufeff").strip()
        nq = max(0, sum(1 for line in text.splitlines() if line.strip()) - 1)
        parts += ["```csv", text, "```", ""]
    else:
        parts += ["(missing)", ""]

    parts += [f"## 3. Chain map (`{CHAIN_MAP}`)", ""]
    njoints = 0
    if not os.path.isfile(path(CHAIN_MAP)):
        parts += ["(missing)", ""]
    else:
        text = read(path(CHAIN_MAP))
        stub = NA_STUB.search(text)
        if stub and not section(text, "Joints"):
            parts += [f"Not applicable: {stub.group(0).strip()}", ""]
        else:
            joints = section(text, "Joints")
            njoints = sum(1 for _, rows in jf.md_tables(joints) for _ in rows)
            parts += ["### Joints (verbatim)", "", joints or "(section missing)", "",
                      "### Joined-up assessment (verbatim)", "",
                      section(text, "Joined-up assessment") or "(section missing)", ""]

    parts += ["## 4. Findings in the stage and module reports", "",
              "Each line gives the report and the line of the finding's heading; the text "
              "is in the report.", ""]
    reports = list(STAGE_REPORTS)
    if os.path.isdir(path(MODULE_DIR)):
        reports += sorted(f"{MODULE_DIR}/{f}" for f in os.listdir(path(MODULE_DIR))
                          if f.endswith("-REPORT.md"))
    nfind = nrep = 0
    for rel in reports:
        if not os.path.isfile(path(rel)):
            parts += [f"### {rel}", "", "(missing)", ""]
            continue
        text = read(path(rel))
        found = findings(text)
        if NA_STUB.search(text) and not found:
            continue
        nrep += 1
        parts += [f"### {rel}", ""]
        if not found:
            parts += ["(no `### ` finding under `## Findings`)", ""]
            continue
        for n, head, fields in found:
            parts.append(f"- {rel}:{n} {head}")
            parts += [f"  - {f}" for f in fields]
            nfind += 1
        parts.append("")

    parts += [f"## 5. Checks the review ran (`{MANIFEST}`, with `{RESULTS}`)", ""]
    _, man = jf.load_csv(path(MANIFEST))
    _, rrows = jf.load_csv(path(RESULTS))
    res = Results(rrows)
    if man:
        parts += table(("id", "family", "hypothesis", "spec", "mode", "state", "validity",
                        "role", "class", "result", "artifact"),
                       [(cell(m, "id"), cell(m, "family"), cell(m, "hypothesis"),
                         cell(m, "spec"), cell(m, "data_mode"), cell(m, "state"),
                         cell(m, "validity"), cell(m, "row_role"), cell(m, "variant_class"),
                         res.text(m), cell(m, "artifact")) for m in man]) + [""]
    else:
        parts += ["(the manifest is missing or has no rows)", ""]
    vpart, nvar = variant_section(man, res)
    parts += vpart

    head = ["# Evidence under test", "",
            "Built by `build_challenge_packet.py` from the files on disk. It lists and "
            "points; it rates nothing. Open the reports, ledgers and artifacts it names.",
            "",
            f"Ledger: {LEDGER} sha256:{digest}",
            f"Counts: {len(kept)} ledger rows · {nq} draft answers · {njoints} joints · "
            f"{nfind} findings in {nrep} reports · {len(man)} checks · {nvar} variants", ""]
    summary = (f"{len(kept)} ledger rows, {nq} draft answers, {njoints} joints, {nfind} "
               f"findings, {len(man)} checks, {nvar} variants")
    return "\n".join(head + parts), summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--rows", default="", help="comma-separated ledger row IDs of one group")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    want = [r.strip() for r in a.rows.split(",") if r.strip()]
    text, summary = build(a.root, want)
    out = os.path.join(a.root, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {a.out}: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
