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
   its result from `results.csv`: what the review ran, built or could not run. Then
   the review's other ledgers under `analysis/` (arithmetic checks, consistency
   matrix, sensitivity statements, specification map and the like), each by path
   with its rows counted by result.
6. The variants the review built (`variant_class` correction, single_change, stacked,
   subset or external): each beside the baseline of its family, a stack beside its
   single changes, and every perturbation group with all its rows. A variant is set
   beside the baseline only where a quantity label stands once in the results of
   each and the numbers are finite.

The packet states facts and paths and rates nothing. Its header carries the counts,
from which challenge groups are sized, and a hash of the ledger as it stood. The job
gate reads the rows of section 1 and compares them with the ledger as it stands.

Usage:
    python3 build_challenge_packet.py [--root <job root>]
        [--rows ST01,ST02,... --group <label>] [--out <path>]

Without `--rows` the packet holds every ledger row and goes to
`work/challenge/evidence-under-test.md`. For one group of rows, `--rows` with
`--group <label>` writes `work/challenge/evidence-under-test-<label>.md` beside it;
the job gate reads every `work/challenge/evidence-under-test*.md`.

Exit 1 when the statement ledger is missing or has no rows, a requested row is not in
it, or `--rows` comes without `--group` or `--out`: there is nothing to challenge, a
packet without the ledger would look complete, and one group's rows would overwrite
the packet of all. Standard library only; it opens the review's own ledgers and
reports and no data file.
"""
import argparse
import csv
import hashlib
import io
import math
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

VARIANTS = ("correction", "single_change", "stacked", "subset", "external")
STATE_COLUMNS = ("result", "classification", "status", "state", "warrant")
LEDGER_DIRS = ("analysis/document", "analysis/code-and-data", "analysis/statements")
GATE_READS = re.compile(r"work/challenge/evidence-under-test[^/]*\.md")


def cell(row, col):
    """A CSV cell, stripped; NA reads as blank."""
    v = (row.get(col) or "").strip()
    return "" if v.upper() == "NA" else v


def number(text):
    """A finite number, or None: NaN and Inf compare with nothing."""
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def artifacts(text):
    return [a.strip() for a in re.split(r"[;,]", text) if a.strip()]


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join((c or "—").replace("|", "\\|").replace("\n", " ")
                                     for c in r) + " |")
    return out


def findings(text):
    """(line, heading, [field lines]) for each `### ` block under `## Findings`. A
    field line may be a list item or set in bold, as the job gate also accepts it."""
    return [(n, head, [ln for name, _, ln in jf.field_lines(lines) if name != "fix"])
            for n, head, lines in jf.finding_blocks(text)]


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
    results row names no `spec_id` (the whole artifact cell, then each file in it)."""

    def __init__(self, rows):
        self.by_spec, self.by_art = {}, {}
        for r in rows:
            if cell(r, "spec_id"):
                self.by_spec.setdefault(cell(r, "spec_id"), []).append(r)
            else:
                for a in dict.fromkeys([cell(r, "artifact"), *artifacts(cell(r, "artifact"))]):
                    if a:
                        self.by_art.setdefault(a, []).append(r)

    def of(self, m):
        if cell(m, "id") in self.by_spec:
            return self.by_spec[cell(m, "id")]
        for a in (cell(m, "artifact"), *artifacts(cell(m, "artifact"))):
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


def pairs(variant_rows, base_rows):
    """(variant result, baseline result) for each quantity label that stands once on
    both sides. A blank label, or one that several results share, pairs nothing: the
    packet would set a number beside another it cannot be compared with."""
    def by_quantity(rows):
        out = {}
        for r in rows:
            out.setdefault(cell(r, "quantity"), []).append(r)
        return out

    v, b = by_quantity(variant_rows), by_quantity(base_rows)
    return [(v[q][0], b[q][0]) for q in v
            if q and len(v[q]) == 1 and len(b.get(q, [])) == 1]


def other_ledgers(root, shown):
    """One line for each further csv ledger of the review: its path, its rows, and
    their count by result where it has a result column."""
    out = []
    for folder in LEDGER_DIRS:
        full = os.path.join(root, folder)
        for name in sorted(os.listdir(full)) if os.path.isdir(full) else []:
            rel = f"{folder}/{name}"
            if not name.endswith(".csv") or rel in shown:
                continue
            cols, rows = jf.load_csv(os.path.join(root, rel))
            line = f"- `{rel}`: {len(rows)} row{'s' if len(rows) != 1 else ''}"
            col = next((c for c in STATE_COLUMNS if c in (cols or [])), None)
            if col and rows:
                counts = {}
                for r in rows:
                    counts[cell(r, col) or "blank"] = counts.get(cell(r, col) or "blank", 0) + 1
                line += f"; {col}: " + ", ".join(
                    f"{n} {v}" for v, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
            out.append(line)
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
        for r, r0 in pairs(res.of(m), res.of(b) if b else []):
            facts += against_baseline(r, r0)
        if b and res.of(m) and not facts:
            facts = ["nothing set beside the baseline: no quantity label stands once in the "
                     "results of both, with finite numbers"]
        parents = [p.strip() for p in cell(m, "stacked_from").split(";") if p.strip()]
        rows.append((
            cell(m, "id"), cls, cell(m, "family"), cell(m, "spec"), cell(m, "state"),
            res.text(m),
            f"{cell(b, 'id')}: {res.text(b)}" if b else "no baseline row in this family",
            "; ".join(f"{p}: {res.text(by_id[p])}" if p in by_id else f"{p}: not in the manifest"
                      for p in parents),
            cell(m, "perturbation_group"), "; ".join(facts)))
    out = ["## 6. Variants the review built", ""]
    out += ["A manifest row without a class is in section 5 only: the review did not class "
            "it as a variant.", ""]
    if not rows:
        out += ["No manifest row is classed correction, single_change, stacked, subset or "
                "external.", ""]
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
        text = jf.read_text(path(QUESTIONS)).strip()
        nq = max(0, sum(1 for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)) - 1)
        parts += ["```csv", text, "```", ""]
    else:
        parts += ["(missing)", ""]

    parts += [f"## 3. Chain map (`{CHAIN_MAP}`)", ""]
    njoints = 0
    if not os.path.isfile(path(CHAIN_MAP)):
        parts += ["(missing)", ""]
    else:
        text = jf.read_text(path(CHAIN_MAP))
        stub = jf.NA_STUB.search(text)
        if stub and jf.md_section(text, "Joints") is None:
            parts += [f"Not applicable: {stub.group(0).strip()}", ""]
        else:
            joints = jf.section_text(text, "Joints")
            njoints = sum(1 for _, rows in jf.md_tables(joints) for _ in rows)
            parts += ["### Joints (verbatim)", "", joints or "(section missing)", "",
                      "### Joined-up assessment (verbatim)", "",
                      jf.section_text(text, "Joined-up assessment") or "(section missing)", ""]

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
        text = jf.read_text(path(rel))
        found = findings(text)
        if jf.na_stub(text) is not None and not found:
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
    ledgers = other_ledgers(root, {LEDGER, QUESTIONS, MANIFEST, RESULTS})
    if ledgers:
        parts += ["The review's other ledgers, by path, with their rows counted by result. "
                  "Open the ledger for the rows.", ""] + ledgers + [""]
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
    ap.add_argument("--group", default="", help="the group's label: its packet is "
                    "work/challenge/evidence-under-test-<label>.md")
    ap.add_argument("--out", default="", help="another path for the packet, relative to "
                    "the job root")
    a = ap.parse_args(argv)
    want = [r.strip() for r in a.rows.split(",") if r.strip()]
    label = re.sub(r"[^\w.-]+", "-", a.group.strip()).strip("-")
    if a.out:
        rel = a.out
    elif label:
        rel = f"{OUT[:-3]}-{label}.md"
    elif want:
        sys.exit("FAIL: --rows needs --group <label>: a group's packet goes to "
                 f"{OUT[:-3]}-<label>.md, beside the packet of every row, which --rows "
                 "alone would overwrite.")
    else:
        rel = OUT
    text, summary = build(a.root, want)
    out = os.path.join(a.root, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {rel}: {summary}")
    if not GATE_READS.fullmatch(rel.replace(os.sep, "/")):
        print("NOTE: the job gate reads work/challenge/evidence-under-test*.md and will not "
              "see this file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
