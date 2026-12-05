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


def packet(job, *args):
    assert bcp.main(["--root", job, *args]) == 0
    return open(os.path.join(job, PACKET), encoding="utf-8").read()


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
    assert "No manifest row is classed single_change, stacked, subset or external." in text


def test_rows_selects_a_group_and_an_absent_row_fails(job):
    text = packet(job, "--rows", "ST02")
    assert "rows ST02" in text and "ST02,assumption" in text and "ST01,calculation" not in text
    with pytest.raises(SystemExit) as e:
        bcp.main(["--root", job, "--rows", "ST02,ST09"])
    assert "rows not in analysis/statements/statement-ledger.csv: ST09" in str(e.value)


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
           + row.format(id="B4", hyp="per-protocol set", spec="primary model", cls="subset", sf="",
                        pg="pp")
           + row.format(id="B5", hyp="centre as random", spec="mixed model", cls="single_change",
                        sf="", pg="")
           + row.format(id="B6", hyp="both", spec="mixed model in the set", cls="stacked",
                        sf="B4;B5", pg="")
           + row.format(id="B7", hyp="secondary endpoint in the per-protocol set", spec="secondary model",
                        cls="subset", sf="", pg="pp"))
    res = "RES,{id},effect,{q},none,,,{est},{se},{lo},{hi},,,model,NA,done,clean,verdict-bearing,work/logs/ss.log,\n"
    append(job, f"{ACD}/results.csv",
           res.format(id="B3", q="difference", est="5.0", se="1.50", lo="2.06", hi="7.94")
           + res.format(id="B4", q="difference", est="4.2", se="1.74", lo="0.79", hi="7.61")
           + res.format(id="B5", q="difference", est="4.9", se="1.55", lo="1.86", hi="7.94")
           + res.format(id="B6", q="difference", est="4.0", se="1.80", lo="0.47", hi="7.53")
           + res.format(id="B7", q="secondary difference", est="1.1", se="0.90", lo="-0.66", hi="2.86"))
    text = packet(job)
    assert "· 7 checks · 4 variants" in text
    b4 = next(line for line in text.splitlines() if line.startswith("| B4 | subset |"))
    assert "difference 4.2, interval 0.79 to 7.61" in b4
    assert "B3: difference 5.0, interval 2.06 to 7.94" in b4
    assert "estimate 0.84 of the baseline's; standard error 1.16 times the baseline's; " \
           "its interval covers the baseline estimate" in b4
    b6 = next(line for line in text.splitlines() if line.startswith("| B6 | stacked |"))
    assert "B4: difference 4.2, interval 0.79 to 7.61; B5: difference 4.9, interval 1.86 to 7.94" in b6
    b7 = next(line for line in text.splitlines() if line.startswith("| B7 | subset |"))
    assert "of the baseline's" not in b7      # another quantity: nothing is set beside it
    assert "Perturbation group `pp`, 2 rows:" in text
    assert "- B7 (done): secondary difference 1.1, interval -0.66 to 2.86" in text


def test_results_are_matched_by_id_before_artifact(job):
    append(job, f"{ACD}/battery-manifest.csv",
           "B3,N,N by simulation,simulation,none,work/logs/ss.log,1,not_run,clean,"
           "verdict-bearing,baseline,,,\n")
    text = packet(job)
    assert "| B3 | N | N by simulation | simulation | none | not_run | clean | verdict-bearing | " \
           "baseline | no results row |" in text


def gate(job, capsys):
    code = check_job.main(["--root", job, "--stage", "challenge"])
    return code, capsys.readouterr().out


def test_gate_needs_the_packet_and_every_ledger_row_in_it(job, capsys):
    assert gate(job, capsys)[0] == 0
    packet(job, "--rows", "ST01")
    code, out = gate(job, capsys)
    assert code == 1 and "X2 ledger rows in no challenge packet: ST02." in out
    packet(job, "--rows", "ST02", "--out", "work/challenge/evidence-under-test-b.md")
    assert gate(job, capsys)[0] == 0
    for name in ("evidence-under-test.md", "evidence-under-test-b.md"):
        os.remove(os.path.join(job, "work/challenge", name))
    code, out = gate(job, capsys)
    assert code == 1 and "X2 work/challenge/evidence-under-test.md is missing" in out


def test_gate_warns_when_the_ledger_changed_after_the_packet(job, capsys):
    append(job, "analysis/statements/statement-ledger.csv",
           "ST03,assumption,dropout 10%,p. 2,peripheral,holds,none,10%,,,no,settled,log\n")
    code, out = gate(job, capsys)
    assert code == 1 and "ledger rows in no challenge packet: ST03" in out
    assert "the statement ledger changed after the challenge packet was built" in out
