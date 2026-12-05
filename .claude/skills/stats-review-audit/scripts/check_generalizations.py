#!/usr/bin/env python3
"""check_generalizations.py — every sweeping sentence in SYNTHESIS.md is confirmed case by case.

A synthesis that says "every recomputation agrees", "none of the planning values has a
source" or "all scenarios keep the target" claims something about a set of cases. The
reader takes such a sentence on trust, so the audit opens the table, ledger or log
beside it and confirms each case. This script lists the sentences and checks that each
has a disposition. Adapted from the upstream research_skills audit-review script,
without its signed-table check.

Listed: each sentence and finding heading of SYNTHESIS.md that uses "every", "all",
"none", "only", "always", "never", "uniformly", "consistently", "exclusively",
"entirely", "without exception", "in no case", or "the same way" / "the same
direction", outside quotations, tables, code, field lines (`bears on:`, `evidence:`,
`fix:` and the like), the question headings, and the sections Status, Statement
ledger, Recomputation table and Counts. Phrases that name a population or a condition
("all randomised participants", "all-cause", "only if", "not only") are not listed.

  --write   create or refresh work/audit/generalizations.csv, keeping the dispositions
            of unchanged sentences
  (default) check it: every listed sentence is there with a disposition, either
            `verified: <path>[; <path>...]` (the table, ledger or log that confirms
            every case; each path exists under the job root, a `#anchor` or `:line`
            suffix aside) or `na: <reason>` (the sentence claims nothing about a set
            of cases)

Exit 0 on PASS, 1 on FAIL. Standard library only.
"""
import argparse
import csv
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True

OUT = "work/audit/generalizations.csv"
OUT_HEADER = ["id", "line", "section", "sentence", "disposition"]
SKIP_SECTIONS = ("status", "statement ledger", "recomputation table", "counts")
FIELD_LINE = re.compile(r"^\s*(bears on|where|evidence|basis|status|fix)\s*:", re.I)
QUESTION_HEADING = re.compile(r"^#{2,6}\s+Q\d+\b")
QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|`[^`\n]*`')
IDIOM = re.compile(
    r"\bnot\s+only\b"
    r"|\bonly\s+(?:if|when|where|after|before|for|on|by|with|through|because|once|as|in|at|to)\b"
    r"|\b(?:at|not|above|after)\s+all\b|\ball\s+else\b|\ball-cause\b"
    r"|\ball\s+(?:randomi[sz]ed|enrolled|included|eligible|evaluable|treated|screened)\b"
    r"|\ball\s+(?:participants|patients|subjects|clusters|centres|sites)\s+"
    r"(?:randomi[sz]ed|enrolled|included|treated|who|with)\b", re.I)
ABBREVIATION = re.compile(r"(?:\b(?:pp?|Fig|Tab|Eq|Sect|No|vs|cf|approx|resp|al)|e\.g|i\.e)\.$",
                          re.I)
SWEEPING = re.compile(
    r"\b(?:every|all|none|only|always|never|uniformly|consistently|exclusively|entirely)\b"
    r"|\bwithout\s+exception\b|\bin\s+no\s+case\b|\bthe\s+same\s+(?:way|direction)\b", re.I)


def is_sweeping(sentence):
    return bool(SWEEPING.search(IDIOM.sub(" ", QUOTED.sub(" ", sentence))))


def item_id(section, sentence):
    words = re.sub(r"[\W_]+", " ", sentence).strip().lower()
    return "G-" + hashlib.sha1(f"{section}\0{words}".encode("utf-8")).hexdigest()[:8]


def sentences(text):
    """Split a paragraph at sentence ends; "p. 3", "Fig. 2" and the like do not end one."""
    out = []
    for piece in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“`(*_])", text):
        if out and ABBREVIATION.search(out[-1]):
            out[-1] += " " + piece
        else:
            out.append(piece)
    return out


def items(text):
    """[{id, line, section, sentence}] for the sweeping sentences and finding headings."""
    out, seen = [], set()
    section, skip, fence = "", False, False
    para = []                                   # (line number, text) of the open paragraph

    def flush():
        if not para:
            return
        joined = " ".join(t for _, t in para)
        pos = 0
        for sentence in sentences(joined):
            start = joined.find(sentence, pos)
            pos = start + len(sentence)
            # the line on which the sentence starts
            offset, line = 0, para[0][0]
            for n, t in para:
                if offset + len(t) >= start:
                    line = n
                    break
                offset += len(t) + 1
            add(line, sentence.strip())
        para.clear()

    def add(line, sentence):
        if sentence and is_sweeping(sentence):
            iid = item_id(section, sentence)
            if iid not in seen:
                seen.add(iid)
                out.append({"id": iid, "line": line, "section": section, "sentence": sentence})

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if line.lstrip().startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        heading = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", line)
        if heading:
            flush()
            if len(heading.group(1)) <= 2:
                section = heading.group(2).strip()
                skip = section.lower() in SKIP_SECTIONS
            elif not skip and not QUESTION_HEADING.match(line):
                add(n, heading.group(2).strip())
            continue
        if skip:
            continue
        bullet = re.match(r"^\s*(?:[-*+]|\d+\.)\s+", line)
        if bullet:
            flush()
            line = line[bullet.end():]
        if not line.strip() or line.lstrip().startswith(("|", ">")) or FIELD_LINE.match(line):
            flush()
            continue
        para.append((n, line.strip()))
    flush()
    return out


def read_dispositions(path):
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["id"]: (r.get("disposition") or "").strip() for r in csv.DictReader(fh)}


def disposition_error(root, d):
    if d.startswith("na:"):
        return None if d[3:].strip() else "na: needs a reason"
    if d.startswith("verified:"):
        paths = [p.strip() for p in d[len("verified:"):].split(";") if p.strip()]
        if not paths:
            return "verified: needs the path of the table, ledger or log that confirms every case"
        missing = [p for p in paths
                   if not os.path.exists(os.path.join(root, re.sub(r"(#.*|:\d+)$", "", p)))]
        return f"verified: path(s) not found: {', '.join(missing)}" if missing else None
    return "no disposition" if not d else \
        f"the disposition starts `verified:` or `na:`, not {d[:30]!r}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--synthesis", default="SYNTHESIS.md")
    ap.add_argument("--dispositions", default=OUT)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    src = os.path.join(a.root, a.synthesis)
    if not os.path.isfile(src):
        print(f"FAIL: {a.synthesis} is missing.")
        return 1
    found = items(open(src, encoding="utf-8").read())
    out = os.path.join(a.root, a.dispositions)
    kept = read_dispositions(out)
    if a.write:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=OUT_HEADER)
            w.writeheader()
            for it in found:
                w.writerow({**it, "disposition": kept.get(it["id"], "")})
        print(f"wrote {a.dispositions}: {len(found)} sweeping sentence(s) in {a.synthesis}, "
              f"{sum(1 for it in found if kept.get(it['id']))} already disposed")
        return 0
    fails = []
    for it in found:
        if it["id"] not in kept:
            fails.append(f"{a.synthesis}:{it['line']} is not in {a.dispositions} (run --write): "
                         f"{it['sentence'][:90]}")
            continue
        err = disposition_error(a.root, kept[it["id"]])
        if err:
            fails.append(f"{a.synthesis}:{it['line']} {err}: {it['sentence'][:90]}")
    for f in fails:
        print(f"FAIL: {f}")
    print(f"{'FAIL' if fails else 'PASS'}: {len(found)} sweeping sentence(s), "
          f"{len(found) - len(fails)} confirmed or ruled out")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
