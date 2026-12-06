import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import pytest  # noqa: E402

import build_challenge_packet as bcp  # noqa: E402
import check_job  # noqa: E402
from jobfixture import make_job, write  # noqa: E402

PACKET = "work/challenge/evidence-under-test.md"
ACD = "analysis/code-and-data"


@pytest.fixture
def job(tmp_path):
    return make_job(tmp_path / "job")


def packet(job, *args, rel=PACKET):
    assert bcp.main(["--root", job, *args]) == 0
    return open(os.path.join(job, rel), encoding="utf-8").read()


def edit(job, rel, old, new):
    path = os.path.join(job, rel)
    text = open(path, encoding="utf-8").read()
    assert old in text, old
    write(path, text.replace(old, new))


def append(job, rel, text):
    path = os.path.join(job, rel)
    write(path, open(path, encoding="utf-8").read() + text)


def test_packet_holds_the_evidence_under_test(job, capsys):
    text = packet(job)
    assert "wrote work/challenge/evidence-under-test.md: 2 ledger rows, 2 draft answers, " \
           "2 joints, 5 findings, 2 checks, 0 variants" in capsys.readouterr().out
    # ledger rows and draft answers verbatim
    assert "ST01,calculation,100 participants give 80% power,p. 1,primary,holds,none," in text
    assert "ST02,assumption,control rate 0.40,p. 2,supporting,not established,reach," in text
    assert "Q2,Should non-proportional hazards be discussed?,No,ST01,answered,log" in text
    # the chain map's joints and assessment
    assert "| J2 | 1 → 2 | the control rate's population and time point |" in text
    assert "whether that rate describes this population" in text
    # findings by report and line, with their fields; stubs are left out
    assert "- review/document-REPORT.md:9 D1. The control rate has no source" in text
    assert "  - bears on: the control rate (ST02)" in text
    assert "  - evidence: work/logs/ss.log" in text
    assert f"### {ACD}/simulation-diagnostics-REPORT.md" in text
    assert "rct-diagnostics-REPORT.md" not in text
    # every check with its result
    assert "| B1 | N | recompute N | closed form | none | done | clean | verdict-bearing | " \
           "baseline | N 100, printed 100 | work/logs/ss.log |" in text
    assert "| B2 | report | printed table | needs data | none | data_not_shared | clean | " \
           "verdict-bearing | — | no results row | — |" in text
    assert "Counts: 2 ledger rows · 2 draft answers · 2 joints · 5 findings in 5 reports · " \
           "2 checks · 0 variants" in text
    assert "No manifest row is classed correction, single_change, stacked, subset or " \
           "external." in text
    # the review's other ledgers, by path, with their rows counted by result
    assert "- `analysis/document/arithmetic-checks.csv`: 1 row; result: 1 match" in text
    assert "- `analysis/document/sensitivity-claims.csv`: 1 row; classification: 1 SUPPORTED" in text
    assert f"- `{ACD}/assumption-ledger.csv`: 1 row; warrant: 1 UNANCHORED" in text
    assert f"- `{ACD}/feasibility-matrix.csv`: 1 row\n" in text
    assert "statement-ledger.csv`:" not in text and "battery-manifest.csv`:" not in text


def test_rows_selects_a_group_and_an_absent_row_fails(job, capsys):
    whole = packet(job)
    text = packet(job, "--rows", "ST02", "--group", "planning values",
                  rel="work/challenge/evidence-under-test-planning-values.md")
    assert "wrote work/challenge/evidence-under-test-planning-values.md" in capsys.readouterr().out
    assert "rows ST02" in text and "ST02,assumption" in text and "ST01,calculation" not in text
    assert packet(job) == whole                 # the packet of every row is left as it was
    with pytest.raises(SystemExit) as e:
        bcp.main(["--root", job, "--rows", "ST02,ST09", "--group", "b"])
    assert "rows not in analysis/statements/statement-ledger.csv: ST09" in str(e.value)


def test_rows_alone_would_overwrite_the_packet_of_every_row(job, capsys):
    with pytest.raises(SystemExit) as e:
        bcp.main(["--root", job, "--rows", "ST02"])
    assert "--rows needs --group <label>" in str(e.value)
    assert "ST01,calculation" in open(os.path.join(job, PACKET), encoding="utf-8").read()
    packet(job, "--rows", "ST02", "--out", "work/group-b.md", rel="work/group-b.md")
    assert "NOTE: the job gate reads work/challenge/evidence-under-test*.md" in capsys.readouterr().out


def test_no_ledger_no_packet(job):
    ledger = os.path.join(job, "analysis/statements/statement-ledger.csv")
    head = open(ledger, encoding="utf-8").read().splitlines()[0]
    write(ledger, head + "\n")
    with pytest.raises(SystemExit) as e:
        bcp.main(["--root", job])
    assert "has no rows to challenge" in str(e.value)
    os.remove(ledger)
    with pytest.raises(SystemExit) as e:
        bcp.main(["--root", job])
    assert "is missing" in str(e.value)


def test_chain_map_stub_is_named(job):
    write(os.path.join(job, "analysis/statements/chain-map.md"),
          "Status: NOT_APPLICABLE — a randomisation list; no statement rests on another\n")
    text = packet(job)
    assert "Not applicable: Status: NOT_APPLICABLE — a randomisation list" in text
    assert "· 0 joints ·" in text


def test_variants_stand_beside_baseline_parents_and_group(job):
    row = "{id},effect,{hyp},{spec},none,work/logs/ss.log,NA,done,clean,verdict-bearing,{cls},{sf},{pg},\n"
    append(job, f"{ACD}/battery-manifest.csv",
           row.format(id="B3", hyp="primary model", spec="as specified", cls="baseline", sf="", pg="")
           + row.format(id="B4", hyp="participants aged 65 or older", spec="primary model",
                        cls="subset", sf="", pg="age65")
           + row.format(id="B5", hyp="centre as random", spec="mixed model", cls="single_change",
                        sf="", pg="")
           + row.format(id="B6", hyp="both", spec="mixed model in the subgroup", cls="stacked",
                        sf="B4;B5", pg="")
           + row.format(id="B7", hyp="secondary endpoint in participants aged 65 or older",
                        spec="secondary model", cls="subset", sf="", pg="age65"))
    res = "RES,{id},effect,{q},none,,,{est},{se},{lo},{hi},,,model,NA,done,clean,verdict-bearing,work/logs/ss.log,\n"
    append(job, f"{ACD}/results.csv",
           res.format(id="B3", q="difference", est="5.0", se="1.50", lo="2.06", hi="7.94")
           + res.format(id="B4", q="difference", est="4.2", se="1.74", lo="0.79", hi="7.61")
           + res.format(id="B5", q="difference", est="4.9", se="1.55", lo="1.86", hi="7.94")
           + res.format(id="B6", q="difference", est="4.0", se="1.80", lo="0.47", hi="7.53")
           + res.format(id="B7", q="secondary difference", est="1.1", se="0.90", lo="-0.66", hi="2.86"))
    text = packet(job)
    assert "· 7 checks · 4 variants" in text
    assert "A manifest row without a class is in section 5 only" in text
    b4 = next(line for line in text.splitlines() if line.startswith("| B4 | subset |"))
    assert "difference 4.2, interval 0.79 to 7.61" in b4
    assert "B3: difference 5.0, interval 2.06 to 7.94" in b4
    assert "estimate 0.84 of the baseline's; standard error 1.16 times the baseline's; " \
           "its interval covers the baseline estimate" in b4
    b6 = next(line for line in text.splitlines() if line.startswith("| B6 | stacked |"))
    assert "B4: difference 4.2, interval 0.79 to 7.61; B5: difference 4.9, interval 1.86 to 7.94" in b6
    b7 = next(line for line in text.splitlines() if line.startswith("| B7 | subset |"))
    assert "of the baseline's" not in b7      # another quantity: nothing is set beside it
    assert "nothing set beside the baseline: no quantity label stands once" in b7
    assert "Perturbation group `age65`, 2 rows:" in text
    assert "- B7 (done): secondary difference 1.1, interval -0.66 to 2.86" in text


def test_results_are_matched_by_id_before_artifact(job):
    append(job, f"{ACD}/battery-manifest.csv",
           "B3,N,N by simulation,simulation,none,work/logs/ss.log,1,not_run,clean,"
           "verdict-bearing,baseline,,,\n")
    text = packet(job)
    assert "| B3 | N | N by simulation | simulation | none | not_run | clean | verdict-bearing | " \
           "baseline | no results row |" in text


def test_a_correction_stands_beside_the_baseline(job):
    """The one class that counts whatever its precision is the one the challenge is
    told to test: it is laid out like every other variant."""
    row = "{id},effect,{hyp},model,none,work/logs/ss.log,NA,done,clean,verdict-bearing,{cls},,,\n"
    append(job, f"{ACD}/battery-manifest.csv",
           row.format(id="B3", hyp="primary model", cls="baseline")
           + row.format(id="B4", hyp="units of the covariate put right", cls="correction")
           + row.format(id="B5", hyp="a check of the seed", cls=""))
    res = "RES,{id},effect,difference,none,,,{est},{se},,,,,model,NA,done,clean,verdict-bearing,work/logs/ss.log,\n"
    append(job, f"{ACD}/results.csv", res.format(id="B3", est="5.0", se="1.50")
           + res.format(id="B4", est="3.0", se="1.50") + res.format(id="B5", est="1", se=""))
    text = packet(job)
    assert "· 5 checks · 1 variants" in text
    b4 = next(line for line in text.splitlines() if line.startswith("| B4 | correction |"))
    assert "B3: difference 5.0, SE 1.50" in b4 and "estimate 0.60 of the baseline's" in b4
    # the row without a class is a check, listed in section 5, and no variant
    assert not any(line.startswith("| B5 |") for line in text.split("## 6.")[1].splitlines())


def test_numbers_that_cannot_be_compared_are_not_set_side_by_side(job):
    row = "{id},{fam},{hyp},model,none,work/logs/ss.log,NA,done,clean,verdict-bearing,{cls},,,\n"
    append(job, f"{ACD}/battery-manifest.csv",
           row.format(id="B3", fam="effect", hyp="primary model", cls="baseline")
           + row.format(id="B4", fam="effect", hyp="no interval", cls="single_change")
           + row.format(id="B5", fam="rate", hyp="planning rate", cls="baseline")
           + row.format(id="B6", fam="rate", hyp="N at another rate", cls="single_change")
           + row.format(id="B7", fam="power", hyp="power as planned", cls="baseline")
           + row.format(id="B8", fam="power", hyp="power at another SD", cls="single_change"))
    res = "RES,{id},{fam},{q},none,,,{est},{se},{lo},{hi},,,model,NA,done,clean,verdict-bearing,work/logs/ss.log,\n"
    append(job, f"{ACD}/results.csv",
           res.format(id="B3", fam="effect", q="difference", est="5.0", se="1.5", lo="2.1", hi="7.9")
           + res.format(id="B4", fam="effect", q="difference", est="4.0", se="NaN", lo="NaN", hi="NaN")
           + res.format(id="B5", fam="rate", q="", est="0.31", se="", lo="", hi="")
           + res.format(id="B6", fam="rate", q="", est="55", se="", lo="", hi="")
           + res.format(id="B7", fam="power", q="power", est="0.80", se="", lo="", hi="")
           + res.format(id="B7", fam="power", q="power", est="0.90", se="", lo="", hi="")
           + res.format(id="B8", fam="power", q="power", est="0.83", se="", lo="", hi="")
           + res.format(id="B8", fam="power", q="power", est="0.70", se="", lo="", hi=""))
    text = packet(job)
    line = {i: next(ln for ln in text.splitlines() if ln.startswith(f"| {i} | single_change |"))
            for i in ("B4", "B6", "B8")}
    assert line["B4"].endswith("| estimate 0.80 of the baseline's |")      # no NaN beside it
    for i in ("B6", "B8"):                       # a blank label; a label that stands twice
        assert "of the baseline's" not in line[i]
        assert "nothing set beside the baseline" in line[i]


def test_results_named_by_a_list_of_artifacts(job):
    append(job, f"{ACD}/battery-manifest.csv",
           "B3,N,N by a second method,closed form,none,work/scripts/arith.R; work/logs/n2.log,NA,"
           "done,clean,verdict-bearing,,,,\n")
    append(job, f"{ACD}/results.csv",
           "RES,,N,N,none,,,101,,,,,,closed form,NA,done,clean,verdict-bearing,"
           "work/scripts/arith.R; work/logs/n2.log,\n")
    text = packet(job)
    assert "| B3 | N | N by a second method | closed form | none | done | clean | " \
           "verdict-bearing | — | N 101 |" in text


def test_findings_after_quoted_r_output_and_marked_up_fields(job):
    """knitr prefixes printed output with `## `; inside a fence it is no heading."""
    path = "review/code-and-data-REPORT.md"
    edit(job, path, "## Leads for later stages", """```
## n = 96.9
### not a finding
```

### C2. The dropout inflation divides by the wrong term
- bears on: the randomised N (ST01)
- **where:** code
- **evidence**: work/logs/ss.log

## Leads for later stages""")
    text = packet(job)
    assert "6 findings in 5 reports" in text
    at = text.index("C2. The dropout inflation divides by the wrong term")
    block = text[at:at + 300]
    assert "  - - bears on: the randomised N (ST01)" in block
    assert "  - - **where:** code" in block and "  - - **evidence**: work/logs/ss.log" in block
    assert "not a finding" not in text
    assert check_job.main(["--root", job, "--stage", "code-and-data"]) == 0


def test_draft_answers_are_counted_as_rows(job):
    edit(job, "analysis/statements/questions.csv", "Q1,Is the sample size driven mainly by the "
         "treatment effect?,Yes,", 'Q1,Is the sample size driven mainly by the treatment effect?,'
         '"Yes.\n\nMostly by the effect.",')
    assert "· 2 draft answers ·" in packet(job)


def test_byte_order_mark_and_stub_forms(job):
    cm = os.path.join(job, "analysis/statements/chain-map.md")
    write(cm, "\ufeff" + open(cm, encoding="utf-8").read())
    text = packet(job)
    assert "· 2 joints ·" in text and "(section missing)" not in text
    for stub in ("**Status:** NOT_APPLICABLE — a listing\n",
                 "\ufeff`Status: NOT_APPLICABLE — a listing`\n"):
        write(cm, stub)
        assert "· 0 joints ·" in packet(job)
        assert check_job.main(["--root", job, "--stage", "statements"]) == 0


def gate(job, capsys):
    code = check_job.main(["--root", job, "--stage", "challenge"])
    return code, capsys.readouterr().out


def test_gate_needs_the_packet_and_every_ledger_row_in_it(job, capsys):
    assert gate(job, capsys)[0] == 0
    packet(job, "--rows", "ST01", "--out", PACKET)
    code, out = gate(job, capsys)
    assert code == 1 and "X2 ledger rows in no challenge packet: ST02." in out
    packet(job, "--rows", "ST02", "--group", "b", rel="work/challenge/evidence-under-test-b.md")
    assert gate(job, capsys)[0] == 0
    for name in ("evidence-under-test.md", "evidence-under-test-b.md"):
        os.remove(os.path.join(job, "work/challenge", name))
    code, out = gate(job, capsys)
    assert code == 1 and "X2 work/challenge/evidence-under-test.md is missing" in out


LEDGER = "analysis/statements/statement-ledger.csv"


def test_gate_fails_a_row_added_after_the_packet(job, capsys):
    append(job, LEDGER,
           "ST03,assumption,dropout 10%,p. 2,peripheral,holds,none,10%,,,no,settled,log\n")
    code, out = gate(job, capsys)
    assert code == 1 and "ledger rows in no challenge packet: ST03" in out
    assert "WARN" not in out                    # the rows that were challenged stand as they were


def test_gate_warns_for_a_row_that_changed_after_its_packet(job, capsys):
    """A fresh packet of another group does not hide the stale one."""
    packet(job, "--rows", "ST01", "--group", "a", rel="work/challenge/evidence-under-test-a.md")
    os.remove(os.path.join(job, PACKET))
    edit(job, LEDGER, "primary,holds,none,100 gives 80%", "primary,not established,error,nothing")
    packet(job, "--rows", "ST02", "--group", "b", rel="work/challenge/evidence-under-test-b.md")
    code, out = gate(job, capsys)
    assert code == 0, out
    assert "WARN X2 ledger rows changed after their challenge packet was built: ST01;" in out
    packet(job, "--rows", "ST01", "--group", "a", rel="work/challenge/evidence-under-test-a.md")
    assert "WARN" not in gate(job, capsys)[1]


def test_gate_reads_row_ids_from_the_packet_s_csv_block_only(job, capsys):
    edit(job, LEDGER, "ST02,assumption,control rate 0.40,p. 2,supporting,not established,reach,"
         "none,the source,", "ST02 ,assumption,control rate 0.40,p. 2,supporting,not established,"
         'reach,none,"the source\nST01, the target N, rests on it",')
    packet(job, "--rows", "ST02", "--out", PACKET)
    code, out = gate(job, capsys)
    assert code == 1 and "ledger rows in no challenge packet: ST01." in out
    packet(job)                                  # an ID written with a space after it is still found
    code, out = gate(job, capsys)
    assert code == 0 and "WARN" not in out, out
