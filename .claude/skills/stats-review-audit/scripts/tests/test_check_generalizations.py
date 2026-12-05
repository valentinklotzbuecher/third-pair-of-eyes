import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_generalizations as cg  # noqa: E402

SYNTHESIS = """\
# Synthesis — Example trial

Verification: OPEN · 0 error (0 not established, 0 narrower) · 1 reach (1 not established, 0 narrower) · 1 hold

## Status

COMPLETE. Every stage ran.

## What the product establishes and what it does not

The target of 100 participants holds. Every recomputation agrees with the print
(p. 3, Table 2). None of the three planning values names a source. The summary says
"all assumptions are conservative", which the review could not confirm. The estimate
describes all randomised participants and holds only if dropout stays below 15%.

## Statement ledger

| Statement | Holds |
|---|---|
| all scenarios | holds |

## Answers to the assignment questions

### Q1. Are all planning values sourced?

No.

basis: every row of the assumption ledger
status: answered

## Findings

### F1. All three sensitivity scenarios move in the same direction
bears on: the power statement
evidence: work/logs/sens.log

- The dropout allowance is never stated in the protocol.
- fix: none needed.

fix: state every assumption.

## Counts

All rows held.
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def make(tmp_path):
    j = str(tmp_path)
    write(f"{j}/SYNTHESIS.md", SYNTHESIS)
    write(f"{j}/analysis/code-and-data/results.csv", "spec_id\nB1\n")
    return j


def listed(j):
    with open(os.path.join(j, cg.OUT), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def dispose(j, values):
    rows = listed(j)
    for r in rows:
        for start, d in values.items():
            if r["sentence"].startswith(start):
                r["disposition"] = d
    with open(os.path.join(j, cg.OUT), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cg.OUT_HEADER)
        w.writeheader()
        w.writerows(rows)


def test_lists_sweeping_sentences_outside_quotes_tables_and_skipped_sections(tmp_path, capsys):
    j = make(tmp_path)
    assert cg.main(["--root", j, "--write"]) == 0
    got = [r["sentence"] for r in listed(j)]
    assert got == [
        "Every recomputation agrees with the print (p. 3, Table 2).",
        "None of the three planning values names a source.",
        "F1. All three sensitivity scenarios move in the same direction",
        "The dropout allowance is never stated in the protocol.",
    ]
    rows = {r["sentence"][:5]: r for r in listed(j)}
    assert rows["Every"]["line"] == "11" and rows["None "]["line"] == "12"
    assert rows["Every"]["section"] == "What the product establishes and what it does not"
    assert "4 sweeping sentence(s)" in capsys.readouterr().out


def test_each_sentence_needs_a_disposition_that_resolves(tmp_path, capsys):
    j = make(tmp_path)
    assert cg.main(["--root", j]) == 1
    assert "is not in work/audit/generalizations.csv (run --write)" in capsys.readouterr().out
    cg.main(["--root", j, "--write"])
    assert cg.main(["--root", j]) == 1
    assert "no disposition" in capsys.readouterr().out
    dispose(j, {"Every": "verified: analysis/code-and-data/results.csv#B1; missing.log",
                "None": "na:", "F1.": "checked", "The dropout": "na: a statement about one document"})
    assert cg.main(["--root", j]) == 1
    out = capsys.readouterr().out
    assert "path(s) not found: missing.log" in out and "na: needs a reason" in out
    assert "starts `verified:` or `na:`" in out
    dispose(j, {"Every": "verified: analysis/code-and-data/results.csv#B1",
                "None": "verified: analysis/code-and-data/results.csv:2",
                "F1.": "verified: analysis/code-and-data/results.csv"})
    assert cg.main(["--root", j]) == 0, capsys.readouterr().out


def test_write_keeps_dispositions_and_a_changed_sentence_is_new(tmp_path, capsys):
    j = make(tmp_path)
    cg.main(["--root", j, "--write"])
    dispose(j, {"Every": "verified: analysis/code-and-data/results.csv"})
    text = open(os.path.join(j, "SYNTHESIS.md"), encoding="utf-8").read()
    write(os.path.join(j, "SYNTHESIS.md"),
          text.replace("None of the three planning values", "None of the four planning values"))
    cg.main(["--root", j, "--write"])
    rows = {r["sentence"][:5]: r["disposition"] for r in listed(j)}
    assert rows["Every"] == "verified: analysis/code-and-data/results.csv" and rows["None "] == ""


def test_missing_synthesis_fails(tmp_path, capsys):
    assert cg.main(["--root", str(tmp_path)]) == 1
    assert "SYNTHESIS.md is missing" in capsys.readouterr().out
