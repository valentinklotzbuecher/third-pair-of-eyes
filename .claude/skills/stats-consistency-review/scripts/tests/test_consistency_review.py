import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import annotate_source  # noqa: E402
import check_dispositions  # noqa: E402
import check_issue_coverage  # noqa: E402
import issues as iss  # noqa: E402
import render_review  # noqa: E402

SYNTHESIS = """\
# Synthesis — Example trial (ex26Test1, rev. 100)

Verification: OPEN · 1 error (0 not established, 1 narrower) · 1 reach (1 not established, 0 narrower) · 1 hold

## Status

COMPLETE.

## What the product establishes and what it does not

Bottom line.

## Cross-cutting findings

None.

## Statement ledger

| Statement (location) | Kind | Centrality | Holds | Ground | Kernel | Not established | Strongest defence | Status |
|---|---|---|---|---|---|---|---|---|
| "N = 100 gives 80% power" (Summary, p. 1; ST01) | calculation | primary | holds | none | x | — | — | settled |
| "dropout 10% gives 100" (p. 3; ST02) | calculation | primary | narrower | error | 94 needed | formula | — | settled |
| "control rate 0.40" (p. 2; ST03) | assumption | supporting | not established | reach | none | source | — | settled |

## Recomputation table

None.

## Answers to the assignment questions

### Q1. Is N driven by the effect?

Yes.

basis: ST01
status: answered

### Q2. What about competing risks?

The documents do not say.

basis: none
status: cannot be answered from the materials

## Data and reproducibility

None.

## Findings

### F1. The control rate has no source
bears on: the control rate (ST03)
where: text
evidence: x

Body.

fix: cite it.

### F2. Dropout formula multiplies instead of dividing
bears on: the randomised N (ST02)
where: text and code
evidence: y

Body.

fix: divide.

### F3. A caption shows 0.58
bears on: the planning values (ST01)
where: text
evidence: z

Body.

fix: correct the caption.

## Limits of this review

Data not shared.

## Counts

None.
"""

ISSUES = """\
---
product: Example trial SSE (ex26Test1, rev. 100)
statistical-product: example_SSE001.pdf
status: COMPLETE
depth: standard
data-mode: none
date: 2026-10-27
---

## Assignment

- Name of the statistical product: example_SSE001.pdf
- Important issues for reviewer:
  1. Is N driven by the effect?
  2. What about competing risks?
- Other documents this document depends on:
  - Study protocol v1

## General comments

The sample size is reproduced; the control rate needs a source.

## Issues

### 1. The control-group rate has no source
severity: Major
change: text
clarification: no
category: Sample size
evidence: established
location: Table 3, p. 2
anchor: 01_product/example.qmd:12
sources: SYNTHESIS.md

The rate of 0.40 is stated without a source.

Fix: cite the source.

### 2. The dropout allowance multiplies instead of dividing
severity: Major
change: text and code
clarification: no
category: Sample size
evidence: established
location: Statistical comparison framework, p. 3
anchor: 01_product/example.qmd:5
sources: SYNTHESIS.md

84 × 1.10 = 92.4; 84 / 0.90 = 93.3.

### 3. A figure caption shows 0.58
severity: Minor
change: text
clarification: no
category: Numerical consistency
evidence: established
location: Figure 1 caption, p. 4
sources: SYNTHESIS.md

The caption says 0.58; the text and code use 0.57.

## Answers to the assignment

### Q1. Is N driven by the effect?

Yes: the effect moves N most.

status: answered

### Q2. What about competing risks?

The documents do not say how deaths are handled.

status: cannot be answered from the materials

## Not checked

- Patient data were not shared.
"""

COVERAGE = """\
`ST02` → issue 2 ("dropout allowance")
`ST03` → issue 1 ("control-group rate")
`F1` → issue 1 ("control-group rate")
`F2` → issue 2 ("dropout allowance")
`F3` → issue 3 ("figure caption")
"""

QMD = """---
title: x
---

Text line five.

```{r}
#| label: sim
x <- 1
y <- 2
z <- 3
res <- 4
```
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def make(tmp, issues=ISSUES, coverage=COVERAGE):
    j = str(tmp)
    write(f"{j}/SYNTHESIS.md", SYNTHESIS)
    write(f"{j}/ISSUES.md", issues)
    write(f"{j}/ISSUES.coverage.md", coverage)
    write(f"{j}/01_product/example.qmd", QMD)
    return j


def test_parse_issues(tmp_path):
    j = make(tmp_path)
    led = iss.read_issues(f"{j}/ISSUES.md")
    assert [i["number"] for i in led["issues"]] == [1, 2, 3]
    assert led["issues"][1]["fields"]["change"] == "text and code"
    assert led["issues"][0]["body"].startswith("The rate of 0.40")
    assert led["answers"][1]["status"] == "cannot be answered from the materials"
    assert "Name of the statistical product" in led["sections"]["assignment"]


def test_parse_synthesis(tmp_path):
    j = make(tmp_path)
    syn = iss.read_synthesis(f"{j}/SYNTHESIS.md")
    assert {r["id"]: r["holds"] for r in syn["rows"]} == {
        "ST01": "holds", "ST02": "narrower", "ST03": "not established"}
    assert {r["id"]: r["ground"] for r in syn["rows"]} == {
        "ST01": "none", "ST02": "error", "ST03": "reach"}
    assert syn["header"].startswith("Verification: OPEN · 1 error")
    assert syn["blocks"]["F2"]["where"] == "text and code"
    assert syn["blocks"]["F1"]["statements"] == ["ST03"]
    assert [q["q"] for q in syn["questions"]] == [1, 2]


def test_decision_boxes(tmp_path):
    j = make(tmp_path)
    led = iss.read_issues(f"{j}/ISSUES.md")
    ticks = [t for t, _ in iss.decision(led["issues"], led["answers"])]
    # minor text (issue 3), major text (1, 2), no minor code, major code (2), clarification (Q2)
    assert ticks == [True, True, False, True, True]


def test_default_severity():
    assert iss.default_severity([{"holds": "not established", "centrality": "supporting"}]) == "Major"
    assert iss.default_severity([{"holds": "narrower", "centrality": "primary"}]) == "Major"
    assert iss.default_severity([{"holds": "narrower", "centrality": "supporting"}]) == "Minor"
    assert iss.default_severity([]) == "Minor"


def test_coverage_passes(tmp_path, capsys):
    j = make(tmp_path)
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0, capsys.readouterr().out


def test_coverage_line_counts_in_words_that_agree(tmp_path, capsys):
    j = make(tmp_path)
    check_issue_coverage.main([f"{j}/ISSUES.md"])
    assert "PASS: 5 declared findings, 3 issues, 2 questions; " in capsys.readouterr().out
    # one question: the synthesis and the ledger lose the second
    write(f"{j}/SYNTHESIS.md", SYNTHESIS.replace(
        "### Q2. What about competing risks?\n\nThe documents do not say.\n\n"
        "basis: none\nstatus: cannot be answered from the materials\n\n", ""))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0
    assert "3 issues, 1 question; " in capsys.readouterr().out


def test_coverage_missing_disposition_fails(tmp_path, capsys):
    j = make(tmp_path, coverage=COVERAGE.replace('`F3` → issue 3 ("figure caption")\n', ""))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    assert "`F3` has no disposition" in capsys.readouterr().out


def test_primary_row_cannot_go_to_not_checked(tmp_path, capsys):
    cov = COVERAGE.replace('`ST02` → issue 2 ("dropout allowance")', "`ST02` → not checked")
    j = make(tmp_path, coverage=cov)
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    assert "must map to an issue" in capsys.readouterr().out


def test_severity_departure_needs_reason(tmp_path, capsys):
    j = make(tmp_path, issues=ISSUES.replace("severity: Major\nchange: text\n",
                                             "severity: Minor\nchange: text\n", 1))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    out = capsys.readouterr().out
    assert "departs from the default Major without severity-reason" in out
    j2 = make(tmp_path / "b", issues=ISSUES.replace(
        "severity: Major\nchange: text\n",
        "severity: Minor\nseverity-reason: the source exists, only the citation is missing\nchange: text\n", 1))
    assert check_issue_coverage.main([f"{j2}/ISSUES.md"]) == 0


def test_change_must_cover_where(tmp_path, capsys):
    j = make(tmp_path, issues=ISSUES.replace("change: text and code", "change: text"))
    check_issue_coverage.main([f"{j}/ISSUES.md"])
    assert "does not cover where = code, text" in capsys.readouterr().out


def test_bad_vocabulary_fails(tmp_path, capsys):
    j = make(tmp_path, issues=ISSUES.replace("category: Numerical consistency", "category: Typos"))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    assert "category = 'Typos'" in capsys.readouterr().out


def test_render_preview_and_form(tmp_path, capsys):
    j = make(tmp_path)
    assert render_review.main([f"{j}/ISSUES.md", "--org"]) == 0
    md = open(f"{j}/CONSISTENCY_REVIEW.md", encoding="utf-8").read()
    assert "> **Preview, not final:**" in md
    assert "- [x] Statistical product needs minor changes in the text" in md
    assert "- [ ] Statistical product needs minor changes in the R programming" in md
    assert "- [x] Clarifications required" in md
    major = md.split("### Major issues")[1].split("### Minor issues")[0]
    assert "The control-group rate has no source" in major and "figure caption" not in major
    assert "[text and R code]" in major
    org = open(f"{j}/CONSISTENCY_REVIEW.org", encoding="utf-8").read()
    assert org.startswith("*** CONSISTENCY REVIEW\nPreview, not final: ")
    assert "\n**** Assignment\n" in org
    assert "***** Answer to issues listed in 'Assignment'" in org
    assert "- [X] Statistical product needs major changes in the text" in org
    page = open(f"{j}/CONSISTENCY_REVIEW.html", encoding="utf-8").read()
    assert page.startswith("<!doctype html>") and "&#9746;" in page or "checkbox" in page


def test_finalize_refuses_without_gate_records(tmp_path, capsys):
    j = make(tmp_path)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    out = capsys.readouterr().out
    assert "ISSUES.facts.md has no gate record" in out
    assert not os.path.exists(f"{j}/CONSISTENCY_REVIEW.md")


def gates(j, verify=True):
    """Record the fact and coverage gates, and the verify pass, on this ledger revision."""
    sha = iss.sha256_file(f"{j}/ISSUES.md")
    line = f"gate: fresh-context — 2026-10-27 — sha256:{sha[:12]}\n"
    write(f"{j}/ISSUES.facts.md", line)
    with open(f"{j}/ISSUES.coverage.md", "a", encoding="utf-8") as fh:
        fh.write(line)
    if verify:
        write(f"{j}/work/digest/verify-pass.md", "The boxes follow from the issues.\n\n" + line)


def test_finalize_with_gate_records(tmp_path, capsys):
    j = make(tmp_path)
    gates(j)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 0, capsys.readouterr().out
    md = open(f"{j}/CONSISTENCY_REVIEW.md", encoding="utf-8").read()
    assert "Preview" not in md and "final=yes" in md


def test_finalize_needs_the_verify_pass_on_this_revision(tmp_path, capsys):
    j = make(tmp_path)
    gates(j, verify=False)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "the verify pass has not read a preview of this ledger revision" in capsys.readouterr().out
    assert render_review.main([f"{j}/ISSUES.md"]) == 0          # the preview still renders
    assert "verify pass has not read" in open(f"{j}/CONSISTENCY_REVIEW.md", encoding="utf-8").read()
    gates(j)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 0, capsys.readouterr().out
    # a ledger edited after the pass is a new revision
    with open(f"{j}/ISSUES.md", "a", encoding="utf-8") as fh:
        fh.write("- The registry entry was not in the job.\n")
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "verify pass has not read" in capsys.readouterr().out


def test_render_reports_what_would_print_wrongly(tmp_path, capsys):
    bad = ISSUES.replace("The caption says 0.58; the text and code use 0.57.",
                         "The caption says **0.58; the text and code use `0.57`.\n\n"
                         "sources: work/logs/caption.log")
    bad = bad.replace("- Patient data were not shared.",
                      "- Patient data were not shared, see [the assignment](00 ASSIGNMENT.md).")
    j = make(tmp_path, issues=bad)
    assert render_review.main([f"{j}/ISSUES.md"]) == 0
    out = capsys.readouterr().out
    assert ("RENDER Minor 1: the line `sources:` reads as an internal field of the ledger "
            "and would print") in out
    assert "RENDER Minor 1: an unclosed bold marker prints as `**`" in out
    assert "RENDER the section on what was not checked: a broken link prints as `](`" in out
    assert "unclosed code span" not in out          # the code span is closed
    assert "3 things would print wrongly" in open(f"{j}/CONSISTENCY_REVIEW.md",
                                                  encoding="utf-8").read()
    gates(j)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "REFUSED 3 things would print wrongly" in capsys.readouterr().out


def test_a_clean_ledger_reports_nothing(tmp_path, capsys):
    j = make(tmp_path)
    assert render_review.render_problems(iss.read_issues(f"{j}/ISSUES.md")) == []


def test_a_folder_of_the_job_in_the_forms_text_is_reported(tmp_path, capsys):
    # the reader holds the form, not the job: a document is named, a code line is
    # `file.qmd:line`, and a folder of the product's own source is no folder of the job
    bad = ISSUES.replace("  - Study protocol v1",
                         "  - Study protocol v1\n  - Cited sources: not provided (lit/ is empty)")
    bad = bad.replace("The caption says 0.58; the text and code use 0.57.",
                      "The caption says 0.58; the text and code use 0.57 (work/logs/caption.log, "
                      "`01_product/example.qmd:12`), and the code reads `analysis/derived.rds`.")
    bad = bad.replace("- Patient data were not shared.",
                      "- Patient data were not shared, so review/document-REPORT.md lists the "
                      "tables read in print only.")
    j = make(tmp_path, issues=bad)
    got = render_review.render_problems(iss.read_issues(f"{j}/ISSUES.md"))
    assert [g.split(" is a folder of the job")[0] for g in got] == [
        "the Assignment: `lit/`", "Minor 1: `work/logs/`", "Minor 1: `01_product/`",
        "the section on what was not checked: `review/document-REPORT.md`"], got
    gates(j)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "REFUSED 4 things would print wrongly" in capsys.readouterr().out


def test_finalize_refuses_full_depth_without_handoff(tmp_path, capsys):
    j = make(tmp_path, issues=ISSUES.replace("depth: standard", "depth: full"))
    gates(j)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "HANDOFF.manifest.json" in capsys.readouterr().out


def test_simple_markdown_converter():
    page = render_review.simple_md("# T\n\n- [x] done\n- [ ] open\n\n1. **A** (p. 2)\n\n   Body `x`.\n\n> note\n")
    assert "<h1>T</h1>" in page and "&#9746; done" in page and "&#9744; open" in page
    assert "<ol><li><strong>A</strong> (p. 2)<p>Body <code>x</code>.</p></li></ol>" in page
    assert "<blockquote>" in page


def test_annotate_source(tmp_path, capsys):
    j = make(tmp_path)
    assert annotate_source.main([f"{j}/ISSUES.md"]) == 0
    out = open(f"{j}/work/annotated/example.REVIEW.qmd", encoding="utf-8").read().split("\n")
    assert out[3].startswith("<!-- REVIEW: annotated copy")
    i5 = out.index("Text line five.")
    assert out[i5 - 1] == "<!-- REVIEW (Major 2): The dropout allowance multiplies instead of dividing -->"
    i12 = out.index("res <- 4")
    assert out[i12 - 1] == "# REVIEW (Major 1): The control-group rate has no source"
    assert open(f"{j}/01_product/example.qmd", encoding="utf-8").read() == QMD


def test_form_labels_number_within_severity():
    issues = [{"fields": {"severity": s}} for s in ("Major", "Minor", "Major", "minor")]
    assert iss.form_labels(issues) == ["Major 1", "Minor 1", "Major 2", "Minor 2"]


def test_form_length_limit_for_a_short_product(tmp_path, capsys):
    j = make(tmp_path)
    os.makedirs(f"{j}/review", exist_ok=True)
    with open(f"{j}/review/intake-scan.json", "w", encoding="utf-8") as fh:
        json.dump({"pdfs": [{"path": "01_product/example.pdf", "pages": "2"}]}, fh)
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0, capsys.readouterr().out
    text = open(f"{j}/ISSUES.md", encoding="utf-8").read()
    text = text.replace("## Answers to the assignment", "Padding " + "word " * 1400 + "\n\n## Answers to the assignment", 1)
    with open(f"{j}/ISSUES.md", "w", encoding="utf-8") as fh:
        fh.write(text)
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    assert "the form for a short product" in capsys.readouterr().out


def test_simple_md_wrapped_number_is_not_a_list():
    # a body line that wraps to begin with "147)" continues the paragraph (only a list
    # starting at 1 may interrupt one), so the reference is kept and no list starts
    page = render_review.simple_md("1. **Dropout** (p. 2)\n\n   Randomising 66 per group (qmd:76,\n"
                                   "   147) leaves 52.8 evaluable.\n\n   Fix: divide by 0.8.\n")
    assert "(qmd:76, 147) leaves 52.8 evaluable." in page
    assert 'start="147"' not in page and page.count("<ol") == 1
    top = render_review.simple_md("Text that ends (see\n12) for detail.\n\n1. a list\n")
    assert "<p>Text that ends (see 12) for detail.</p>" in top and "<ol><li>a list</li></ol>" in top


def test_simple_md_bullet_continuation_stays_in_its_sentence():
    page = render_review.simple_md("- The cited sources were not\n  provided, so they were not checked.\n"
                                   "- Second limit.\n")
    assert page == "<ul><li>The cited sources were not provided, so they were not checked.</li>" \
                   "<li>Second limit.</li></ul>"
    nested = render_review.simple_md("1. Item text\n   - sub one\n   - sub two\n2. Next item\n")
    assert nested == "<ol><li>Item text<ul><li>sub one</li><li>sub two</li></ul></li><li>Next item</li></ol>"


def test_evidence_appendix_links_only_committable_files(tmp_path, capsys):
    srcs = ("SYNTHESIS.md; work/logs/a.log L12; 01_product/example.qmd; work/pkg/x.qmd; "
            "work/pkg/variants/v1.diff; work/missing.log; 04_data/d.csv; work/pages/p2.png; "
            "work/pkg/output/table.csv; work/pkg/R/model.R")
    j = make(tmp_path, issues=ISSUES.replace("sources: SYNTHESIS.md", f"sources: {srcs}", 1))
    for rel in ("work/logs/a.log", "work/pkg/x.qmd", "work/pkg/variants/v1.diff", "04_data/d.csv",
                "work/pages/p2.png", "work/pkg/output/table.csv", "work/pkg/R/model.R"):
        write(f"{j}/{rel}", "x")
    assert render_review.main([f"{j}/ISSUES.md", "--org"]) == 0
    md = open(f"{j}/CONSISTENCY_REVIEW.md", encoding="utf-8").read()
    ev = md.split("## Evidence behind each issue", 1)[1].split("---", 1)[0]
    assert "[work/logs/a.log](work/logs/a.log)" in ev and "[SYNTHESIS.md](SYNTHESIS.md)" in ev
    assert "work/pkg/variants/v1.diff" in ev
    # of the working copy only a variant's diff is committed, so only that is linked
    for never in ("01_product", "work/pkg/x.qmd", "work/missing.log", "04_data", "work/pages",
                  "work/pkg/output", "work/pkg/R"):
        assert never not in ev
    notes = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("NOTE ")]
    assert len(notes) == 3 and all("work/results/" in n for n in notes), notes
    assert any("work/pkg/output/table.csv lies in the working copy" in n for n in notes)
    assert '<a href="work/logs/a.log">' in open(f"{j}/CONSISTENCY_REVIEW.html", encoding="utf-8").read()
    assert "[[file:work/logs/a.log][work/logs/a.log]]" in open(f"{j}/CONSISTENCY_REVIEW.org", encoding="utf-8").read()


def test_render_writes_reviewer_note_and_dispositions_once(tmp_path):
    j = make(tmp_path)
    assert render_review.main([f"{j}/ISSUES.md"]) == 0
    note = open(f"{j}/REVIEWER.md", encoding="utf-8").read()
    assert "DISPOSITIONS.md" in note and "work/annotated/" in note
    # without an anchor no annotated copy is written, and the note names none
    bare = tmp_path / "bare"
    make(bare, issues=re.sub(r"(?m)^anchor:.*\n", "", ISSUES))
    assert render_review.main([f"{bare}/ISSUES.md"]) == 0
    note = open(f"{bare}/REVIEWER.md", encoding="utf-8").read()
    assert "work/annotated/" not in note and "- **Check a claim**" in note
    led = iss.read_issues(f"{j}/ISSUES.md")
    disp = open(f"{j}/DISPOSITIONS.md", encoding="utf-8").read()
    for lab, i in zip(iss.form_labels(led["issues"]), led["issues"]):
        assert f"- {lab}: undecided\n  {i['title']}" in disp
    write(f"{j}/DISPOSITIONS.md", disp.replace("undecided", "kept"))
    assert render_review.main([f"{j}/ISSUES.md"]) == 0
    assert "undecided" not in open(f"{j}/DISPOSITIONS.md", encoding="utf-8").read()


def test_build_line_never_prints_and_the_org_form_is_marked(tmp_path):
    # with mistune installed raw HTML is escaped: the form's own comment must stay one
    j = make(tmp_path)
    assert render_review.main([f"{j}/ISSUES.md", "--org"]) == 0
    page = open(f"{j}/CONSISTENCY_REVIEW.html", encoding="utf-8").read()
    assert "&lt;!--" not in page and "<!-- stats-consistency-review build:" in page
    assert render_review.md_to_html("x\n\n<!-- stats-consistency-review build: a=b -->\n") \
        .rstrip().endswith("<!-- stats-consistency-review build: a=b -->")
    org = open(f"{j}/CONSISTENCY_REVIEW.org", encoding="utf-8").read()
    sha = iss.sha256_file(f"{j}/ISSUES.md")
    assert org.startswith("*** CONSISTENCY REVIEW\nPreview, not final: ")
    assert org.rstrip().split("\n")[-1] == \
        f"# stats-consistency-review build: ledger=ISSUES.md sha256={sha} final=no"
    led = iss.read_issues(f"{j}/ISSUES.md")
    final = render_review.build_org(led, j, final=True)
    assert final.startswith("*** CONSISTENCY REVIEW\n**** Assignment") and "Preview" not in final
    assert final.rstrip().endswith("final=yes")


def test_dispositions_follow_the_ledger_until_the_reviewer_writes(tmp_path):
    # a preview's file must not go stale when a later revision renames or adds an issue
    j = make(tmp_path)
    assert render_review.main([f"{j}/ISSUES.md"]) == 0
    renamed = ISSUES.replace("### 3. A figure caption shows 0.58", "### 3. Figure 1 states 0.58")
    write(f"{j}/ISSUES.md", renamed)
    assert render_review.main([f"{j}/ISSUES.md"]) == 0
    disp = open(f"{j}/DISPOSITIONS.md", encoding="utf-8").read()
    assert "Figure 1 states 0.58" in disp and "A figure caption" not in disp
    for touched in (disp.replace("reviewer:", "reviewer: A. Reviewer"),
                    disp.replace("- Minor 1: undecided", "- Minor 1: dropped — a slip"),
                    disp + "\nMy own note.\n", "custom\n"):
        write(f"{j}/DISPOSITIONS.md", touched)
        write(f"{j}/ISSUES.md", ISSUES)
        assert render_review.main([f"{j}/ISSUES.md"]) == 0
        assert open(f"{j}/DISPOSITIONS.md", encoding="utf-8").read() == touched


def test_lists_with_form_labels_follow_the_forms_order(tmp_path):
    # ledger order Major, Minor, Major: the form prints Major 1, Major 2, Minor 1
    swapped = ISSUES.replace("### 3. A figure caption shows 0.58\nseverity: Minor",
                             "### 3. A figure caption shows 0.58\nseverity: Major")
    swapped = swapped.replace("### 2. The dropout allowance multiplies instead of dividing\n"
                              "severity: Major",
                              "### 2. The dropout allowance multiplies instead of dividing\n"
                              "severity: Minor")
    j = make(tmp_path, issues=swapped)
    led = iss.read_issues(f"{j}/ISSUES.md")
    assert [lab for lab, _ in iss.form_order(led["issues"])] == ["Major 1", "Major 2", "Minor 1"]
    assert render_review.main([f"{j}/ISSUES.md", "--org"]) == 0
    disp = open(f"{j}/DISPOSITIONS.md", encoding="utf-8").read()
    assert disp.index("- Major 2:") < disp.index("- Minor 1:")
    ev = open(f"{j}/CONSISTENCY_REVIEW.md", encoding="utf-8").read().split(
        "## Evidence behind each issue", 1)[1]
    assert ev.index("**Major 2.**") < ev.index("**Minor 1.**")


def test_form_length_counts_the_reviews_own_text_only(tmp_path, capsys):
    # paths and labels in field lines, and the assignment's questions, are no prose
    j = make(tmp_path)
    os.makedirs(f"{j}/review", exist_ok=True)
    with open(f"{j}/review/intake-scan.json", "w", encoding="utf-8") as fh:
        json.dump({"pdfs": [{"path": "01_product/example.pdf", "pages": "2"}]}, fh)
    base = iss.form_words(iss.read_issues(f"{j}/ISSUES.md"))
    long_fields = ISSUES.replace("sources: SYNTHESIS.md",
                                 "sources: " + "; ".join(f"work/logs/l{k}.log L{k}"
                                                         for k in range(700)), 1)
    long_fields = long_fields.replace("### Q1. Is N driven by the effect?",
                                      "### Q1. Is N driven by the effect" + " or so" * 300 + "?")
    write(f"{j}/ISSUES.md", long_fields)
    assert iss.form_words(iss.read_issues(f"{j}/ISSUES.md")) == base

    def words(s):                       # a word carries a letter or a digit
        return sum(1 for t in s.split() if re.search(r"\w", t))

    assert base == words("The sample size is reproduced; the control rate needs a source.") \
        + sum(words(i["title"] + " " + i["body"])
              for i in iss.read_issues(f"{j}/ISSUES.md")["issues"]) \
        + words("Yes: the effect moves N most. The documents do not say how deaths are handled.")

    # the coverage gate prints that count on its last line
    write(f"{j}/ISSUES.md", ISSUES)
    capsys.readouterr()
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert base > len(iss.read_issues(f"{j}/ISSUES.md")["issues"])
    assert f"form {base} words of about 1000" in last, last


def test_general_comments_open_the_form_and_stay_short(tmp_path, capsys):
    # the opening is the bottom line and two sentences more: a long one fails the
    # coverage gate, one full of numbers is warned about
    j = make(tmp_path)
    os.makedirs(f"{j}/review", exist_ok=True)
    with open(f"{j}/review/intake-scan.json", "w", encoding="utf-8") as fh:
        json.dump({"pdfs": [{"path": "01_product/example.pdf", "pages": "2"}]}, fh)
    opening = "The sample size is reproduced; the control rate needs a source."
    assert iss.general_counts(iss.read_issues(f"{j}/ISSUES.md")) == (11, 0)

    write(f"{j}/ISSUES.md", ISSUES.replace(opening, opening + " It also needs a reason." * 24))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    out = capsys.readouterr().out
    assert "the general comments run to 131 words" in out and "at most about 100" in out

    write(f"{j}/ISSUES.md", ISSUES.replace(opening, opening + " It also needs a reason." * 22))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0      # 121: inside the tolerance
    assert "general comments 121 of about 100" in capsys.readouterr().out

    many = " The rates are 0.40, 0.58, 0.57, 84, 1.10, 92.4%, 0.90, 93.3, 12, 7 and 3.5."
    write(f"{j}/ISSUES.md", ISSUES.replace(opening, opening + many))
    assert iss.general_counts(iss.read_issues(f"{j}/ISSUES.md"))[1] == 11
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0
    assert "WARN the general comments hold 11 numbers" in capsys.readouterr().out

    # a long product has more room
    with open(f"{j}/review/intake-scan.json", "w", encoding="utf-8") as fh:
        json.dump({"pdfs": [{"path": "01_product/example.pdf", "pages": "40"}]}, fh)
    write(f"{j}/ISSUES.md", ISSUES.replace(opening, opening + " It also needs a reason." * 24))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0
    assert "general comments 131 of about 150" in capsys.readouterr().out


def test_fact_gate_lists_sources_before_the_reviews_own_text(tmp_path):
    # the judgment pass reads each number against its source; the review's own files
    # repeat every number of the ledger and come last, or are named as the only place
    import subprocess
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_example.txt", "a rate of 0.40 in Table 3\n")
    write(f"{j}/work/logs/ss.log", "rate 0.40\ncaption 0.58 text 0.57\n")
    write(f"{j}/PROGRESS.md", "0.40 0.58 0.57 84 1.10 92.4 0.90 93.3\n")
    # what the render writes from the ledger repeats its titles and is no place to find one
    write(f"{j}/DISPOSITIONS.md", "# Dispositions: x\n- Major 1: undecided (a rate of 92.4)\n")
    write(f"{j}/REVIEWER.md", "Start here. 92.4\n")
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "check_facts.py"),
                        f"{j}/ISSUES.md", "--no-manifest"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    assert p.returncode == 0, p.stdout
    first = {}
    for line in p.stdout.split("\n"):
        m = re.match(r"^\s+(\S+) ~ (\S+?):\d+:", line)
        if m:
            first.setdefault(m.group(1), m.group(2))
    assert first["0.40"] == "review/extracts/01_product_example.txt"
    assert first["0.58"] == "work/logs/ss.log"
    assert first["92.4"] == "PROGRESS.md"
    assert "92.4 ~ found only in the review's own text" in p.stdout
    assert "0.40 ~ found only in the review's own text" not in p.stdout
    assert "DISPOSITIONS.md" not in p.stdout and "REVIEWER.md" not in p.stdout


def test_register_gate_passes_once_the_manual_pass_is_recorded(tmp_path):
    # without a passage scanner the engine can only exit INCOMPLETE; the recorded manual
    # pass on this revision is what passes the gate
    import subprocess
    j = make(tmp_path)
    script = os.path.join(os.path.dirname(HERE), "check_style.py")
    env = {k: v for k, v in os.environ.items() if k != "PASSAGE_SCANNER"}

    def run():
        p = subprocess.run([sys.executable, script, f"{j}/ISSUES.md"], env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True)
        return p.returncode, p.stdout

    code, out = run()
    assert code == 1 and "INCOMPLETE: the register layer never ran" in out, out
    assert "no manual pass is recorded" in out and "ISSUES.keeps.md" in out, out
    assert out.rstrip().endswith("FAIL: the register gate"), out
    sha = iss.sha256_file(f"{j}/ISSUES.md")
    write(f"{j}/ISSUES.keeps.md", "gate: manual pass — 2026-12-06 — sha256:000000000000\n")
    assert run()[0] == 1                                  # a record of another revision
    write(f"{j}/ISSUES.keeps.md", f"gate: manual pass — 2026-12-06 — sha256:{sha[:12]}\n")
    code, out = run()
    assert code == 0 and "manual pass is recorded" in out, out
    assert out.rstrip().endswith("PASS: the register gate"), out
    write(f"{j}/ISSUES.md", ISSUES.replace("The rate of 0.40 is stated without a source.",
                                           "The printed rate of 0.40 verifies exactly."))
    sha = iss.sha256_file(f"{j}/ISSUES.md")
    write(f"{j}/ISSUES.keeps.md", f"gate: manual pass — 2026-12-06 — sha256:{sha[:12]}\n")
    code, out = run()
    assert code == 1 and "LEDGER TELLS" in out, out      # a tell still fails the gate
    assert out.rstrip().endswith("FAIL: the register gate"), out


def test_failures_only_rule_names_its_word_and_reads_a_count_as_a_count(tmp_path):
    # a count of simulation replicates claims no replication, a comma inside a number
    # splits no clause, and a flag names the word that matched
    import check_style
    j = make(tmp_path)

    def flags(text):
        write(f"{j}/ISSUES.md", ISSUES.replace("The rate of 0.40 is stated without a source.",
                                               text))
        return check_style.verif_flags(f"{j}/ISSUES.md")

    assert flags("The power is 71% in 2,000 replicates of the simulation.") == []
    assert flags("Each of the simulation replicates draws 84 per group.") == []
    out = flags("The code replicates the printed rate of 0.40.")
    assert len(out) == 1 and out[0][1].startswith("'replicates' in: The code"), out
    out = flags("In 2,000 simulated trials the printed power reproduces exactly.")
    assert len(out) == 1 and out[0][1].startswith("'reproduces' in: In 2,000 simulated"), out
    assert flags("The printed power could not be reproduced from the code.") == []


def test_check_dispositions(tmp_path, capsys):
    j = make(tmp_path)
    render_review.main([f"{j}/ISSUES.md"])
    p = f"{j}/DISPOSITIONS.md"
    template = open(p, encoding="utf-8").read()
    assert check_dispositions.main([p]) == 1 and "still undecided" in capsys.readouterr().out
    labels = iss.form_labels(iss.read_issues(f"{j}/ISSUES.md")["issues"])
    filled = template
    for lab, dec in zip(labels, ("kept", "edited — reworded the fix", "dropped — not a fault")):
        filled = filled.replace(f"- {lab}: undecided", f"- {lab}: {dec}")
    write(p, filled)
    capsys.readouterr()
    assert check_dispositions.main([p, "--json"]) == 0
    summary = json.loads(capsys.readouterr().out.splitlines()[0])
    assert (summary["kept"], summary["edited"], summary["dropped"], summary["complete"]) == (1, 1, 1, True)
    write(p, filled.replace("edited — reworded the fix", "edited"))
    assert check_dispositions.main([p]) == 1 and "needs a reason" in capsys.readouterr().out
    write(p, filled.replace(f"- {labels[0]}: kept\n  ", f"- {labels[0]}: kept\n  Another title "))
    assert check_dispositions.main([p]) == 1 and "the issues changed" in capsys.readouterr().out
    write(p, filled + "- Major 9: kept\n")
    assert check_dispositions.main([p]) == 1 and "Major 9 is not an issue" in capsys.readouterr().out


def problems(tmp_path, issues):
    j = make(tmp_path, issues=issues)
    return render_review.render_problems(iss.read_issues(f"{j}/ISSUES.md"))


def test_an_internal_field_is_found_whatever_its_case_or_markup(tmp_path):
    bad = ISSUES.replace("The caption says 0.58; the text and code use 0.57.",
                         "The caption says 0.58; the text and code use 0.57.\n\n"
                         "Severity: Minor\n- **Sources**: work/logs/caption.log")
    got = problems(tmp_path, bad)
    assert any("Minor 1: the line `Severity:` reads as an internal field" in g for g in got)
    assert any("Minor 1: the line `- **Sources**:` reads as an internal field" in g for g in got)
    assert len(got) == 2


def test_a_title_and_a_question_are_checked_as_the_form_prints_them(tmp_path):
    bad = ISSUES.replace("### 3. A figure caption shows 0.58",
                         "### 3. A figure caption marks 0.58 with *")
    bad = bad.replace("### Q2. What about competing risks?",
                      "### Q2. Is the arm*visit term specified?")
    bad = bad.replace("location: Figure 1 caption, p. 4", "location: Figure 1 caption, `p. 4")
    got = problems(tmp_path, bad)
    assert any(g.startswith("Minor 1: the title does not print as written inside the form's "
                            "bold type") for g in got)
    assert any(g.startswith("question 2: the question does not print as written inside the "
                            "form's italic type") for g in got)
    assert any(g.startswith("Minor 1: an unclosed code span prints as") for g in got)
    # written as the messages say, all three print
    good = bad.replace("with *", "with `*`").replace("arm*visit", "arm\\*visit")
    good = good.replace("`p. 4", "p. 4")
    assert problems(tmp_path / "good", good) == []
    j = str(tmp_path / "good")
    render_review.main([f"{j}/ISSUES.md"])
    page = open(f"{j}/CONSISTENCY_REVIEW.html", encoding="utf-8").read()
    assert "<em>Is the arm*visit term specified?</em>" in page
    assert "<strong>A figure caption marks 0.58 with <code>*</code></strong>" in page


def test_an_asterisk_between_words_is_reported_outside_code(tmp_path):
    body = "The caption says 0.58; the text and code use 0.57."
    bad = ISSUES.replace(body, "The model holds arm*visit and site*visit, and 2*SE is used.")
    got = problems(tmp_path, bad)
    assert sorted(g.split("`")[1] for g in got) == ["2*SE", "arm*visit", "site*visit"]
    assert all(g.startswith("Minor 1: the asterisk in") for g in got)
    for n, fine in enumerate((
            "The model holds `arm*visit` and `site*visit`.",
            "The model holds arm\\*visit and site\\*visit.",
            "The analysis is **pre**specified and the *p*-value is 0.03.",
            "The values 0.004** and 0.03* carry stars (\\* p < 0.05, \\*\\* p < 0.01).")):
        assert problems(tmp_path / str(n), ISSUES.replace(body, fine)) == [], fine


def test_built_in_converter_keeps_stars_and_code(tmp_path):
    page = render_review.simple_md("The values 0.004** and 0.03** differ; * p < 0.05 and * p < 0.01.")
    assert "<strong>" not in page and "<em>" not in page
    assert "0.004** and 0.03** differ; * p &lt; 0.05 and * p &lt; 0.01." in page
    page = render_review.simple_md("Call `f(**kwargs)` and `g(**more)`; a literal \\* stays.")
    assert "<code>f(**kwargs)</code> and <code>g(**more)</code>; a literal * stays." in page
    page = render_review.simple_md("**Bold with *italics* inside** and `x < y`.")
    assert "<strong>Bold with <em>italics</em> inside</strong> and <code>x &lt; y</code>." in page
    page = render_review.simple_md("| a | b |\n|---|---|\n| `x \\|> f()` | Pr(>\\|t\\|) |\n")
    assert "<td><code>x \\|> f()</code></td><td>Pr(&gt;|t|)</td>" in page or \
        "<td><code>x |&gt; f()</code></td><td>Pr(&gt;|t|)</td>" in page


def test_finalize_refuses_on_an_open_finding_bearing_erratum(tmp_path, capsys):
    j = make(tmp_path)
    gates(j)
    errata = ("# Errata\n\n### E1. The recomputation log names the wrong seed\n"
              "status: closed\nfinding-bearing: no\n\n"
              "### E2. The power in the synthesis differs from the log\n"
              "- **status:** open\n- **finding-bearing:** yes\n")
    write(f"{j}/ERRATA.md", errata)
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    out = capsys.readouterr().out
    assert "REFUSED ERRATA.md: E2 is open and finding-bearing" in out and "E1" not in out
    assert render_review.main([f"{j}/ISSUES.md"]) == 0              # the preview still renders
    assert "E2 is open and finding-bearing" in open(f"{j}/CONSISTENCY_REVIEW.md",
                                                    encoding="utf-8").read()
    capsys.readouterr()
    # an item whose status cannot be read counts as open
    write(f"{j}/ERRATA.md", errata.replace("- **status:** open\n", ""))
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 1
    assert "E2 gives no `status: open | closed`" in capsys.readouterr().out
    # open and not finding-bearing, or closed: the form is final
    write(f"{j}/ERRATA.md", errata.replace("- **finding-bearing:** yes", "finding-bearing: no"))
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 0, capsys.readouterr().out
    write(f"{j}/ERRATA.md", errata.replace("- **status:** open", "status: closed"))
    assert render_review.main([f"{j}/ISSUES.md", "--finalize"]) == 0, capsys.readouterr().out


def test_gate_record_may_carry_more_of_the_hash(tmp_path):
    j = make(tmp_path)
    sha = iss.sha256_file(f"{j}/ISSUES.md")
    for line, ok in ((f"gate: operator — 2026-10-27 — sha256:{sha}", True),
                     (f"- **gate:** fresh-context — 2026-10-27 — sha256:`{sha[:16]}`", True),
                     (f"gate: operator — 2026-10-27 — sha256:{sha[:11]}", False),
                     (f"gate: operator — 2026-10-27 — sha256:{'0' * 64}", False)):
        write(f"{j}/work/digest/verify-pass.md", "Read.\n\n" + line + "\n")
        assert iss.gate_record_ok(f"{j}/work/digest/verify-pass.md", sha) is ok, line


def test_table_cells_are_split_as_the_job_gate_splits_them():
    sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "stats-review", "scripts"))
    import jobfiles
    for row in ("| ST01 | text: 0.40; code: `p0 <- dat \\|> pull(rate)` | holds |",
                "| a | Pr(>\\|t\\|) = 0.03 | c |", "| a | `abs(d) | flag` | c |", "| a | b | |",
                "a | b", "| lone ` tick | b |", "|||", "| a |"):
        assert iss.table_cells(row) == jobfiles.md_cells(row), row


def test_synthesis_is_read_with_pipes_in_cells_and_marked_up_fields(tmp_path):
    j = make(tmp_path)
    text = SYNTHESIS.replace('"N = 100 gives 80% power"', '"N = 100 gives 80% power, Pr(>\\|t\\|) < 0.05"')
    text = text.replace("bears on: the randomised N (ST02)\nwhere: text and code",
                        "- **bears on:** the randomised N (ST02)\n- **where**: text and code")
    text = text.replace("basis: ST01\nstatus: answered", "basis: ST01\n**status:** answered")
    with open(f"{j}/SYNTHESIS.md", "w", encoding="utf-8-sig") as fh:
        fh.write(text)
    syn = iss.read_synthesis(f"{j}/SYNTHESIS.md")
    assert {r["id"]: (r["holds"], r["ground"]) for r in syn["rows"]}["ST01"] == ("holds", "none")
    assert syn["blocks"]["F2"]["where"] == "text and code"
    assert syn["blocks"]["F2"]["statements"] == ["ST02"]
    assert syn["questions"][0]["status"] == "answered"


def test_a_heading_mark_in_quoted_output_opens_no_issue(tmp_path):
    quoted = ("The log prints the wrong arm:\n\n~~~\n### arm B\n## n = 50\n~~~\n\n"
              "The caption says 0.58; the text and code use 0.57.")
    j = make(tmp_path, issues=ISSUES.replace("The caption says 0.58; the text and code use 0.57.",
                                             quoted))
    led = iss.read_issues(f"{j}/ISSUES.md")
    assert [i["number"] for i in led["issues"]] == [1, 2, 3]
    assert "### arm B" in led["issues"][2]["body"] and len(led["answers"]) == 2


def test_a_number_in_the_intake_scan_is_no_source(tmp_path):
    # the scan lists hashes and sizes; a number of the ledger found only there is not found
    import subprocess
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_example.txt", "a rate of 0.40 in Table 3\n")
    write(f"{j}/work/logs/ss.log", "caption 0.58 text 0.57 84 1.10 0.90 93.3\n")
    write(f"{j}/review/intake-scan.json", '{"sha256": "ab92.4cd", "size": 92.4}\n')
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "check_facts.py"),
                        f"{j}/ISSUES.md", "--no-manifest"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    assert p.returncode != 0 and "92.4" in p.stdout and "intake-scan" not in p.stdout, p.stdout
    write(f"{j}/work/logs/ss.log", "caption 0.58 text 0.57 84 1.10 0.90 93.3 92.4\n")
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "check_facts.py"),
                        f"{j}/ISSUES.md", "--no-manifest"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    assert p.returncode == 0, p.stdout


def test_the_fix_that_ends_an_issue_never_flags(tmp_path):
    # a fix tells the author what to do; what stands before it is still read
    import check_style
    j = make(tmp_path)

    def flags(text):
        write(f"{j}/ISSUES.md", ISSUES.replace("The rate of 0.40 is stated without a source.",
                                               text))
        return check_style.verif_flags(f"{j}/ISSUES.md")

    assert flags("The rate of 0.40 has no source. Fix: reproduce the rate from the cited\n"
                 "trial and verify it against the registry entry.") == []
    out = flags("The printed power reproduces exactly. Fix: recover the seed.")
    assert len(out) == 1 and out[0][1].startswith("'reproduces' in: The printed power"), out


def test_coverage_gate_says_what_the_openings_count_implies(tmp_path, capsys):
    opening = "The sample size is reproduced; the control rate needs a source."
    j = make(tmp_path, issues=ISSUES.replace(opening, opening + " Two further issues leave it "
                                             "as it is."))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 0
    assert ("COUNT the general comments count 2 further of 3 issues, so they name 1"
            in capsys.readouterr().out)
    write(f"{j}/ISSUES.md", ISSUES.replace(opening, opening + " Four further issues remain."))
    assert check_issue_coverage.main([f"{j}/ISSUES.md"]) == 1
    assert "count 4 further issues; the form lists 3" in capsys.readouterr().out
