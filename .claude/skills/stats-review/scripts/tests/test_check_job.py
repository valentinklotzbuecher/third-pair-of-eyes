import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest  # noqa: E402

import check_job  # noqa: E402
import jobfiles as jf  # noqa: E402
import new_job  # noqa: E402
from jobfixture import CHAIN_MAP, make_job, write  # noqa: E402


@pytest.fixture
def job(tmp_path):
    return make_job(tmp_path / "job")


def gate(root, stage="all", capsys=None):
    code = check_job.main(["--root", str(root), "--stage", stage])
    out = capsys.readouterr().out if capsys else ""
    return code, out


def edit(path, old, new):
    text = open(path, encoding="utf-8").read()
    assert old in text, old
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace(old, new))


def test_complete_job_passes(job, capsys):
    code, out = gate(job, capsys=capsys)
    assert code == 0, out
    assert "PASS" in out


def test_intake_without_a_date_warns(job, capsys):
    edit(os.path.join(job, "00_INTAKE.md"), "Intake date: 2026-01-10\n", "")
    code, out = gate(job, "intake", capsys)
    assert code == 0 and "records no `Intake date: <yyyy-mm-dd>`" in out


@pytest.mark.parametrize("line", [
    "Intake date: `2026-01-10`", "**Intake date:** 2026-01-10", "| Intake date | 2026-01-10 |",
    "- Intake date — 2026-01-10", "Run started: 2026-01-10"])
def test_intake_date_is_read_whatever_stands_around_it(job, capsys, line):
    """The gate and the audit read the line through one pattern (jobfiles)."""
    p = os.path.join(job, "00_INTAKE.md")
    edit(p, "Intake date: 2026-01-10", line)
    code, out = gate(job, "intake", capsys)
    assert code == 0 and "WARN" not in out, out
    assert str(jf.intake_date(open(p, encoding="utf-8").read())[0]) == "2026-01-10"


def test_intake_date_that_is_no_date_warns(job, capsys):
    edit(os.path.join(job, "00_INTAKE.md"), "Intake date: 2026-01-10", "Intake date: 2026-11-31")
    code, out = gate(job, "intake", capsys)
    assert code == 0 and "gives the intake date as 2026-11-31, which is not a date" in out


def test_header_only_ledger_fails(job, capsys):
    p = os.path.join(job, "analysis/document/sensitivity-claims.csv")
    write(p, "claim,location,cited_exhibit,scenarios_covered,classification,evidence\n")
    code, out = gate(job, "document", capsys)
    assert code == 1 and "D4" in out and "header-only" in out


def test_none_found_beside_rows_fails(job, capsys):
    p = os.path.join(job, "analysis/document/sensitivity-claims.csv")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("none,,,,NONE_FOUND,searched robust/similar\n")
    code, out = gate(job, "document", capsys)
    assert code == 1 and "NONE_FOUND appears beside" in out


def test_arithmetic_script_must_exist(job, capsys):
    edit(os.path.join(job, "analysis/document/arithmetic-checks.csv"),
         "work/scripts/arith.R", "work/scripts/missing.R")
    code, out = gate(job, "document", capsys)
    assert code == 1 and "missing.R" in out


def test_report_product_needs_sap_adherence(tmp_path, capsys):
    j = make_job(tmp_path / "job", ptype="report")
    code, out = gate(j, "document", capsys)
    assert code == 1 and "sap-adherence.csv is missing" in out


def test_spec_map_needs_file_line(job, capsys):
    edit(os.path.join(job, "analysis/code-and-data/spec-map.csv"),
         "example_SSE001.qmd:40", "the setup chunk")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "not file:line" in out


def test_synthetic_check_in_none_mode_fails(job, capsys):
    edit(os.path.join(job, "analysis/code-and-data/battery-manifest.csv"),
         "B1,N,recompute N,closed form,none", "B1,N,recompute N,closed form,synthetic")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "a `synthetic` check in a job whose data mode is `none`" in out


def test_synthetic_result_with_printed_value_fails(tmp_path, capsys):
    j = make_job(tmp_path / "job", mode="synthetic")
    edit(os.path.join(j, "analysis/code-and-data/results.csv"),
         "RES,B1,N,N,none,100", "RES,B1,N,N,synthetic,100")
    code, out = gate(j, "code-and-data", capsys)
    assert code == 1 and "synthetic runs are never compared" in out


MANIFEST = "analysis/code-and-data/battery-manifest.csv"
VARIANT_ROWS = (
    "B3,N,N at the registry's SD,closed form,none,work/logs/ss.log,NA,done,clean,"
    "verdict-bearing,single_change,,sd-range,\n"
    "B4,N,N at 15% dropout,closed form,none,work/logs/ss.log,NA,done,clean,"
    "verdict-bearing,single_change,,,\n"
    "B5,N,N at both,closed form,none,work/logs/ss.log,NA,done,clean,"
    "verdict-bearing,stacked,B3;B4,,\n")
VARIANT_RESULTS = "".join(
    f"RES,{i},N,N,none,,,{n},,,,,,closed form,NA,done,clean,verdict-bearing,work/logs/ss.log,\n"
    for i, n in (("B3", 118), ("B4", 106), ("B5", 126)))


def with_variants(job, rows=VARIANT_ROWS):
    for rel, more in ((MANIFEST, rows), ("analysis/code-and-data/results.csv", VARIANT_RESULTS)):
        path = os.path.join(job, rel)
        write(path, open(path, encoding="utf-8").read() + more)


def test_stack_beside_its_single_changes_passes(job, capsys):
    with_variants(job)
    code, out = gate(job, "code-and-data", capsys)
    assert code == 0, out
    assert "perturbation_group 'sd-range' has one row (B3)" in out


def test_manifest_needs_the_variant_columns(job, capsys):
    path = os.path.join(job, MANIFEST)
    text = open(path, encoding="utf-8").read()
    write(path, text.replace("variant_class,stacked_from,perturbation_group,", "")
                    .replace("baseline,,,", "").replace(",,,\n", "\n"))
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "lacks columns: variant_class, stacked_from, perturbation_group" in out


def test_variant_class_enum(job, capsys):
    edit(os.path.join(job, MANIFEST), "baseline,,,", "worst case,,,")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "variant_class = 'worst case'" in out and "or blank." in out


def test_na_reads_as_blank_in_the_variant_columns(job, capsys):
    """R writes a missing cell as NA."""
    edit(os.path.join(job, MANIFEST), "verdict-bearing,,,,\n", "verdict-bearing,NA,NA,NA,NA\n")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 0, out


def test_stack_needs_two_parents_in_the_manifest(job, capsys):
    with_variants(job, VARIANT_ROWS.replace("stacked,B3;B4,", "stacked,B3,"))
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "names at least two single-change rows" in out
    with_variants(job, "B6,N,N at all three,closed form,none,work/logs/ss.log,NA,done,clean,"
                       "verdict-bearing,stacked,B5;B9;B6,,\n")
    code, out = gate(job, "code-and-data", capsys)
    assert "stacked_from names B5, whose variant_class is stacked" in out
    assert "stacked_from names B9, which is not a row" in out
    assert "stacked_from names the row itself" in out


def test_stack_parents_each_make_one_change(job, capsys):
    """The baseline and an unclassed check change nothing; a correction may be one
    of a stack's changes."""
    with_variants(job, VARIANT_ROWS.replace("stacked,B3;B4,", "stacked,B1;B2;B4,"))
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1
    assert "stacked_from names B1, whose variant_class is baseline" in out
    assert "stacked_from names B2, whose variant_class is blank" in out
    edit(os.path.join(job, MANIFEST), "stacked,B1;B2;B4,", "stacked,B3;B4,")
    edit(os.path.join(job, MANIFEST), "verdict-bearing,single_change,,sd-range,",
         "verdict-bearing,correction,,,")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 0, out


def test_stack_that_ran_needs_its_single_changes_run(job, capsys):
    with_variants(job, VARIANT_ROWS.replace(
        "work/logs/ss.log,NA,done,clean,verdict-bearing,single_change,,,",
        "NA,NA,not_run,clean,verdict-bearing,single_change,,,"))
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "the stack ran but its single change B4 did not (state not_run)" in out


def test_stacked_from_only_on_a_stacked_row(job, capsys):
    with_variants(job, VARIANT_ROWS.replace("single_change,,sd-range,", "single_change,B1;B4,,"))
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "stacked_from on a row whose variant_class is single_change" in out


def test_done_row_needs_results_row(job, capsys):
    p = os.path.join(job, "analysis/code-and-data/results.csv")
    lines = open(p, encoding="utf-8").read().splitlines()
    write(p, lines[0] + "\n")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "no results.csv row" in out


def test_fired_module_with_stub_fails(job, capsys):
    write(os.path.join(job, "analysis/code-and-data/simulation-diagnostics-REPORT.md"),
          "Status: NOT_APPLICABLE — none\n")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "NOT_APPLICABLE stub" in out


def test_not_run_module_only_at_quick_depth(job, capsys):
    edit(os.path.join(job, "analysis/code-and-data/module-walk.md"),
         "| small-n-diagnostics | not applicable | no such feature |",
         "| small-n-diagnostics | not run — depth quick | quick |")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "only depth quick skips" in out
    j2 = make_job(os.path.join(os.path.dirname(job), "quick"), depth="quick")
    edit(os.path.join(j2, "analysis/code-and-data/module-walk.md"),
         "| small-n-diagnostics | not applicable | no such feature |",
         "| small-n-diagnostics | not run — depth quick | quick |")
    assert gate(j2, "code-and-data", capsys)[0] == 0


def test_assumption_effect_required(job, capsys):
    edit(os.path.join(job, "analysis/code-and-data/assumption-ledger.csv"),
         "UNANCHORED,+20 at 0.35", "UNANCHORED,")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "effect_on_N is empty" in out


def test_a_cited_source_out_of_reach_is_a_warrant_of_its_own(job, capsys):
    # cited, not obtainable: no finding, never SOURCED, and what rests on it is still shown
    p = os.path.join(job, "analysis/code-and-data/assumption-ledger.csv")
    edit(p, "none,no,UNANCHORED,+20 at 0.35",
         "internal report 2025,unverified-here: not provided,unverified-here,+20 at 0.35")
    assert gate(job, "code-and-data", capsys)[0] == 0
    edit(p, "unverified-here,+20 at 0.35", "unverified-here,")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "effect_on_N is empty" in out
    edit(p, "unverified-here,", "unread,+20 at 0.35")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "'unread'" in out


def test_statement_ledger_enums_and_ids(job, capsys):
    p = os.path.join(job, "analysis/statements/statement-ledger.csv")
    edit(p, "ST02,assumption", "S2,assumption")
    edit(p, "supporting,not established", "supporting,refuted")
    code, out = gate(job, "statements", capsys)
    assert code == 1
    assert "is not ST<number>" in out and "'refuted'" in out


def test_chain_map_required(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    os.remove(p)
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "S4" in out and "chain-map.md is missing" in out
    write(p, "Status: NOT_APPLICABLE — a randomisation list; no statement rests on another\n")
    code, out = gate(job, "statements", capsys)
    assert code == 0, out
    write(p, "Status: NOT_APPLICABLE\n")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "gives no reason" in out


def test_chain_map_sections_and_enums(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    edit(p, "## Joined-up assessment", "## Assessment")
    edit(p, "| tested | connects |", "| checked | fine |")
    edit(p, "| J2 | 1 → 2 |", "| J1 | 1 → 2 |")
    code, out = gate(job, "statements", capsys)
    assert code == 1
    for msg in ("no `## Joined-up assessment`", "Basis 'checked'", "Verdict 'fine'",
                "duplicate joint J1"):
        assert msg in out, msg


def test_tested_joint_needs_existing_evidence(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    edit(p, "| ST01 | work/logs/ss.log |", "| ST01 | the recomputation |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "names no path in the job tree" in out
    edit(p, "| ST01 | the recomputation |", "| ST01 | work/logs/absent.log |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "none of its evidence is a file in the job" in out
    edit(p, "| ST01 | work/logs/absent.log |", "| ST01 | work/logs/ |")     # a folder is no check
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "none of its evidence is a file in the job (work/logs)" in out


def test_chain_map_cells_may_hold_pipes(job, capsys):
    """R's pipe, a model formula, an absolute value: escaped or in a code span, a pipe
    belongs to its cell and shifts no column."""
    p = os.path.join(job, "analysis/statements/chain-map.md")
    for found in ("text: 0.40; code: `p0 <- dat \\|> pull(rate)`", "`abs(d) | flag`",
                  "`y ~ arm + (1 \\| centre)` in the code", "Pr(>\\|t\\|) = 0.03"):
        write(p, CHAIN_MAP.replace("0.40 in the text and in the code", found))
        code, out = gate(job, "statements", capsys)
        assert code == 0 and "WARN" not in out, (found, out)


def test_chain_map_stub_forms(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    for stub in ("**Status:** NOT_APPLICABLE — a listing; one link",
                 "`Status: NOT_APPLICABLE — a listing; one link`",
                 "Status: NOT_APPLICABLE: a listing; one link",
                 "\ufeffStatus: NOT_APPLICABLE — a listing; one link"):
        write(p, stub + "\n")
        code, out = gate(job, "statements", capsys)
        assert code == 0, (stub, out)
    for stub in ("Status: NOT_APPLICABLE\n\n---\n", "Status: NOT_APPLICABLE\n\n- a listing\n"):
        write(p, stub)                           # the reason stands on the line itself
        code, out = gate(job, "statements", capsys)
        assert code == 1 and "gives no reason" in out, stub


def test_chain_map_assessment_must_say_something(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    head, _ = CHAIN_MAP.split("## Joined-up assessment")
    for title in ("## Joined-up assessment", "## Joined-Up Assessment", "## Joined-up assessment ##"):
        write(p, head + title + "\n")
        code, out = gate(job, "statements", capsys)
        assert code == 1 and "the joined-up assessment is empty" in out, title
    write(p, "\ufeff" + CHAIN_MAP)               # a byte-order mark hides no heading
    assert gate(job, "statements", capsys)[0] == 0


def test_row_that_holds_on_an_untested_joint_warns(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    edit(p, "| descriptive | untested | ST02 |", "| descriptive | untested | ST01, ST02 |")
    code, out = gate(job, "statements", capsys)
    assert code == 0 and "WARN S4" in out
    assert "ST01 is settled on the untested joint J2" in out
    assert "ST02 is settled" not in out          # other evidence already removes that row


def test_diverging_joint_names_a_ledger_row(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    edit(p, "| descriptive | untested | ST02 |", "| descriptive | diverges | — |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "diverges but names no statement row" in out
    edit(p, "| descriptive | diverges | — |", "| descriptive | diverges | ST09 |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "ST09, which is not in the statement ledger" in out


def test_untested_joint_is_descriptive_and_primary_row_warns(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    edit(p, "| descriptive | untested | ST02 |", "| tested | untested | ST02 |")
    edit(p, "| tested | connects | ST01 |", "| tested | connects | — |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "untested on a tested basis" in out
    assert "WARN S4" in out and "primary row ST01 is on no joint" in out


def test_long_chain_map_fails_for_a_short_product(job, capsys):
    p = os.path.join(job, "analysis/statements/chain-map.md")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("word " * 600)
    short_product(job, 2)
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "a chain map for a short product" in out
    assert "words outside its tables" in out
    short_product(job, 40)
    code, out = gate(job, "statements", capsys)
    assert code == 0, out


def test_words_are_tokens_with_a_letter_or_a_digit():
    assert jf.word_count("| a | b |\n|---|---|\n| 80% — or 0.8 | → N |") == 6
    assert jf.word_count("") == 0 and jf.word_count(None) == 0


def test_words_option_prints_each_texts_count_and_limit(job, capsys):
    # a text is written to its limit and checked once, without running a gate
    short_product(job, 2)
    with open(os.path.join(job, "SYNTHESIS.md"), "a", encoding="utf-8") as fh:
        fh.write("\n" + "word " * 3200 + "\n")
    assert check_job.main(["--root", job, "--words", "SYNTHESIS.md",
                           "analysis/statements/chain-map.md", "00_ASSIGNMENT.md",
                           "missing.md"]) == 0
    out = capsys.readouterr().out
    assert re.search(r"SYNTHESIS\.md: \d+ words; a synthesis for a short product is at most "
                     r"about 3000, the gate fails above 3750: over, inside the tolerance", out)
    assert "chain-map.md:" in out and "words outside its tables" in out and ": within" in out
    assert "00_ASSIGNMENT.md:" in out and "no length limit applies" in out
    assert "missing.md: no such file" in out
    assert "PASS" not in out and "FAIL" not in out


def test_chain_map_length_leaves_the_joints_table_out(job, capsys):
    # a required table's rows (paths, IDs) are no prose: a long table never fails the limit
    p = os.path.join(job, "analysis/statements/chain-map.md")
    row = next(line for line in open(p, encoding="utf-8").read().splitlines()
               if line.startswith("| J1 "))
    edit(p, row, row.rstrip().rstrip("|") + ("path " * 600) + "|")
    short_product(job, 2)
    code, out = gate(job, "statements", capsys)
    assert code == 0, out


def test_question_rows_must_match(job, capsys):
    p = os.path.join(job, "analysis/statements/questions.csv")
    lines = open(p, encoding="utf-8").read().splitlines()
    write(p, "\n".join(lines[:2]) + "\n")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "1 rows for 2 assignment questions" in out


def test_challenge_required_at_standard_depth(job, capsys):
    os.remove(os.path.join(job, "review/challenge-REPORT.md"))
    code, out = gate(job, "challenge", capsys)
    assert code == 1 and "INTERIM" in out


def test_quick_depth_needs_no_challenge(tmp_path, capsys):
    j = make_job(tmp_path / "job", depth="quick")
    os.remove(os.path.join(j, "review/challenge-REPORT.md"))
    code, out = gate(j, "challenge", capsys)
    assert code == 0 and "WARN" in out


HEADER_COUNTS = ("0 error (0 not established, 0 narrower) · 1 reach (1 not established, "
                 "0 narrower) · 1 hold")
MOVED_COUNTS = ("0 error (0 not established, 0 narrower) · 2 reach (1 not established, "
                "1 narrower) · 0 hold")
HELD_ROW = "| primary | holds | none | 100 gives 80% | — | — | settled |"


def test_synthesis_counts_must_match_ledger(job, capsys):
    edit(os.path.join(job, "SYNTHESIS.md"), HEADER_COUNTS,
         "0 error (0 not established, 0 narrower) · 0 reach (0 not established, 0 narrower) "
         "· 2 hold")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "header counts" in out


def test_header_counts_error_and_reach_apart(job, capsys):
    """The same row counted under the other ground is a wrong header."""
    edit(os.path.join(job, "SYNTHESIS.md"), HEADER_COUNTS,
         "1 error (1 not established, 0 narrower) · 0 reach (0 not established, 0 narrower) "
         "· 1 hold")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "header counts" in out and "1 reach not established" in out


def test_header_totals_are_sums(job, capsys):
    edit(os.path.join(job, "SYNTHESIS.md"), HEADER_COUNTS,
         "0 error (0 not established, 0 narrower) · 2 reach (1 not established, 0 narrower) "
         "· 1 hold")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "not the sums" in out


def test_old_header_form_fails(job, capsys):
    edit(os.path.join(job, "SYNTHESIS.md"), HEADER_COUNTS,
         "1 not established / 0 narrower / 1 hold")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "<e> error" in out


def test_verdict_may_move_a_row_that_names_its_evidence(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, HEADER_COUNTS, MOVED_COUNTS)
    edit(p, HELD_ROW,
         "| primary | narrower | reach | 100 gives 80% at the stated rate "
         "| moved: work/logs/rate.log | — | settled |")
    code, out = gate(job, "verdict", capsys)
    assert code == 0, out


def test_moved_row_must_name_its_evidence(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, HEADER_COUNTS, MOVED_COUNTS)
    edit(p, HELD_ROW,
         "| primary | narrower | reach | 100 gives 80% at the stated rate | — | — | settled |")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "ST01 moves from 'holds', ground 'none', to 'narrower', ground 'reach'" in out


def test_a_move_of_ground_alone_names_its_evidence(job, capsys):
    """The header's first number counts errors: a reach turned into one is a move."""
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, HEADER_COUNTS, "1 error (1 not established, 0 narrower) · 0 reach (0 not "
                           "established, 0 narrower) · 1 hold")
    edit(p, "| not established | reach | none | the rate's source |",
         "| not established | error | none | the rate's source |")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "ST02 moves from 'not established', ground 'reach', to " \
                         "'not established', ground 'error'" in out
    edit(p, "| the rate's source | pilot data |", "| the cited registry gives 0.31 "
         "(work/logs/source.log) | pilot data |")
    assert gate(job, "verdict", capsys)[0] == 0


def test_synthesis_cells_may_hold_pipes_and_every_row_is_whole(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, '"100 participants give 80% power"', '"100 participants give 80% power, Pr(>\\|t\\|) '
                                                 'below 0.05"')
    code, out = gate(job, "verdict", capsys)
    assert code == 0, out
    edit(p, "| not established | reach | none | the rate's source | pilot data | settled |",
         "| not established |")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "the row of ST02 has 4 cells for 9 columns" in out


def test_finding_fields_may_be_list_items_or_bold(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, "bears on: the control rate (ST02)\nwhere: text\nevidence: ",
         "- **bears on:** the control rate (ST02)\n- **where**: text\n- **evidence:** ")
    assert gate(job, "verdict", capsys)[0] == 0
    edit(p, "- **where**: text", "- **where**: in the summary")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "where = 'in the summary'" in out


def test_synthesis_table_needs_ground(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, "| Holds | Ground | Kernel |", "| Holds | Basis | Kernel |")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "no Ground column" in out


def test_ground_is_none_exactly_when_a_row_holds(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    edit(p, HELD_ROW, "| primary | holds | reach | 100 gives 80% | — | — | settled |")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "Ground is `none` exactly when the row holds" in out
    led = os.path.join(job, "analysis/statements/statement-ledger.csv")
    edit(led, "supporting,not established,reach,", "supporting,not established,none,")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "ground is `none` exactly when the row holds" in out


def test_ledger_ground_enum_and_report_table(job, capsys):
    led = os.path.join(job, "analysis/statements/statement-ledger.csv")
    edit(led, "supporting,not established,reach,", "supporting,not established,doubt,")
    edit(os.path.join(job, "review/statements-REPORT.md"),
         "| Statement | Centrality | Holds | Ground |", "| Statement | Centrality | Holds | Why |")
    code, out = gate(job, "statements", capsys)
    assert code == 1 and "'doubt'" in out and "Centrality, Holds and Ground" in out


def test_synthesis_sections_in_order(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    text = open(p, encoding="utf-8").read()
    text = text.replace("## Limits of this review\n\nNone.\n\n", "")
    text = text.replace("## Status", "## Limits of this review\n\nNone.\n\n## Status")
    write(p, text)
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "out of order" in out


def test_finding_needs_where_and_fix(job, capsys):
    edit(os.path.join(job, "SYNTHESIS.md"), "where: text", "where: the caption")
    edit(os.path.join(job, "SYNTHESIS.md"), "fix: cite the source of 0.40.", "")
    code, out = gate(job, "verdict", capsys)
    assert code == 1
    assert "lacks `fix:`" in out and "expected text, code" in out


def test_synthesis_must_carry_every_ledger_row(job, capsys):
    p = os.path.join(job, "SYNTHESIS.md")
    text = open(p, encoding="utf-8").read()
    write(p, re.sub(r"(?m)^\| \"control rate.*\n", "", text))
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "lacks rows: ST02" in out


def test_intake_records_required(job, capsys):
    os.remove(os.path.join(job, "00_INTAKE.md"))
    os.remove(os.path.join(job, "PROGRESS.md"))
    code, out = gate(job, "document", capsys)
    assert code == 1
    assert "00_INTAKE.md is missing" in out and "PROGRESS.md is missing" in out


def test_intake_numbers_questions(job, capsys):
    edit(os.path.join(job, "00_INTAKE.md"), "Q2. Should", "2. Should")
    code, out = gate(job, "intake", capsys)
    assert code == 1 and "question Q2" in out


def test_heading_marks_inside_a_code_fence_end_no_section(job, capsys):
    """Printed R output starts with `## `: a finding after it is still checked."""
    p = os.path.join(job, "review/document-REPORT.md")
    edit(p, "## Leads for later stages", "```\n## n = 96.9\n```\n\n### D2. A second finding\n"
                                         "where: text\n\n## Leads for later stages")
    code, out = gate(job, "document", capsys)
    assert code == 1 and "finding `D2. A second finding` lacks `bears on:`" in out


def test_report_sections_and_finding_fields(job, capsys):
    p = os.path.join(job, "review/document-REPORT.md")
    edit(p, "## Scope assumptions\n\nNone.\n\n", "")
    edit(p, "bears on: the control rate (ST02)\n", "")
    edit(p, "fix: cite it.\n", "")
    code, out = gate(job, "document", capsys)
    assert code == 1
    assert "no `## Scope assumptions` section" in out
    assert "lacks `bears on:`" in out
    assert "WARN" in out and "lacks `fix:`" in out


def test_within_band_needs_tolerance(job, capsys):
    p = os.path.join(job, "analysis/document/arithmetic-checks.csv")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("A2,Table 5,power,81%,MC,80.6%,simulation,work/scripts/arith.R,within-band,,\n")
    code, out = gate(job, "document", capsys)
    assert code == 1 and "within-band without the band" in out
    edit(p, "within-band,,", "within-band,1.2 points (Monte Carlo error),")
    code, out = gate(job, "document", capsys)
    assert code == 0, out


def test_consistency_unverified_here_accepted(job, capsys):
    edit(os.path.join(job, "analysis/document/consistency-matrix.csv"), ",consistent,", ",unverified-here,")
    code, out = gate(job, "document", capsys)
    assert code == 0, out


def test_fired_module_report_needs_sections(job, capsys):
    write(os.path.join(job, "analysis/code-and-data/simulation-diagnostics-REPORT.md"),
          "# Simulation\n\n## Status\n\nCOMPLETE\n\n## Findings\n\nNone.\n")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "simulation-diagnostics-REPORT.md has no `## Coverage`" in out


def test_module_walk_reads_the_decision_cell_only(job, capsys):
    # "not run here" and "plan/analysis" in the evidence text do not change the decision
    code, out = gate(job, "code-and-data", capsys)
    assert code == 0, out


def test_module_walk_list_format_and_unknown_decision(job, capsys):
    p = os.path.join(job, "analysis/code-and-data/module-walk.md")
    edit(p, "| bayesian-diagnostics | not applicable | no such feature |",
         "- bayesian-diagnostics: not applicable — no priors")
    assert gate(job, "code-and-data", capsys)[0] == 0
    edit(p, "| observational-diagnostics | not applicable |", "| observational-diagnostics | maybe |")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "decision for observational-diagnostics is 'maybe'" in out


def test_module_walk_missing_row(job, capsys):
    p = os.path.join(job, "analysis/code-and-data/module-walk.md")
    edit(p, "| prediction-model-diagnostics | not applicable | no such feature |\n", "")
    code, out = gate(job, "code-and-data", capsys)
    assert code == 1 and "no row for prediction-model-diagnostics" in out


def short_product(root, pages=2):
    write(os.path.join(root, "review/intake-scan.json"),
          json.dumps({"pdfs": [{"path": "01_product/example.pdf", "pages": str(pages)}]}))


def test_size_class_from_intake_scan(job):
    assert jf.size_class(job) in ("short", "long")
    short_product(job, 2)
    assert jf.size_class(job) == "short"
    short_product(job, 25)
    assert jf.size_class(job) == "long"
    os.remove(os.path.join(job, "review/intake-scan.json"))
    assert jf.size_class(job) == "long"


def test_long_report_fails_only_for_a_short_product(job, capsys):
    p = os.path.join(job, "review/document-REPORT.md")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write("\n" + "word " * 2000 + "\n")
    short_product(job, 2)
    code, out = gate(job, "document", capsys)
    assert code == 1 and "a stage report for a short product" in out
    short_product(job, 40)
    code, out = gate(job, "document", capsys)
    assert "a stage report for a" not in out


def test_long_synthesis_fails_for_a_short_product(job, capsys):
    short_product(job, 2)
    with open(os.path.join(job, "SYNTHESIS.md"), "a", encoding="utf-8") as fh:
        fh.write("\n" + "word " * 4000 + "\n")
    code, out = gate(job, "verdict", capsys)
    assert code == 1 and "V2" in out and "a synthesis for a short product" in out


def test_new_job_writes_the_job_gitignore_once(tmp_path, capsys):
    j = tmp_path / "review" / "2026-11-12_quick"
    assert new_job.main([str(j)]) == 0
    text = open(j / ".gitignore", encoding="utf-8").read()
    for line in ("01_product/", "02_governing/", "04_data/", "lit/", "work/pages/", "*.sas7bdat"):
        assert line in text.split("\n")
    write(str(j / ".gitignore"), "custom\n")
    assert new_job.main([str(j)]) == 0
    assert open(j / ".gitignore", encoding="utf-8").read() == "custom\n"


def test_shared_mode_job_keeps_work_files_out_of_commits(tmp_path, capsys):
    j = make_job(tmp_path / "job", mode="shared", clearance="approved by the PI, 2026-11-01")
    template = open(os.path.join(os.path.dirname(check_job.__file__), "..", "assets",
                                 "job-gitignore"), encoding="utf-8").read()
    write(os.path.join(j, ".gitignore"), template)
    code, out = gate(j, "intake", capsys)
    assert "I2" in out and "work/logs/" in out
    write(os.path.join(j, ".gitignore"), template.replace("# work/", "work/"))
    code, out = gate(j, "intake", capsys)
    assert "I2" not in out


def test_of_the_working_copy_only_diffs_are_committed(tmp_path):
    # the working copy holds copies of the product's files, whatever their type, and what
    # the product's code writes there; the product's own .gitignore travels with the copy
    import shutil
    import subprocess
    if not shutil.which("git"):
        pytest.skip("git is not installed")
    j = tmp_path / "review" / "2026-11-12_quick"
    assert new_job.main([str(j)]) == 0
    for rel in ("work/pkg/R/model.R", "work/pkg/report.qmd", "work/pkg/notes.md",
                "work/pkg/output/table.csv", "work/pkg/variant_a/a.diff", "work/pkg/b.diff",
                "work/results/table.csv", "work/logs/run.log", "01_product/report.qmd"):
        write(str(j / rel), "x\n")
    write(str(j / "work/pkg/.gitignore"), "output/\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    out = subprocess.run(["git", "-C", str(tmp_path), "add", "-n", "."], check=True,
                         stdout=subprocess.PIPE, universal_newlines=True).stdout
    added = {ln.split("'")[1].split("2026-11-12_quick/", 1)[1] for ln in out.splitlines()}
    assert {"work/pkg/variant_a/a.diff", "work/pkg/b.diff", "work/results/table.csv",
            "work/logs/run.log", ".gitignore"} <= added
    assert not [a for a in added if a.startswith(("work/pkg/", "01_product/"))
                and not a.endswith(".diff")], added
