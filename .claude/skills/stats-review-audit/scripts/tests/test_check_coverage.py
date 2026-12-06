import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_coverage  # noqa: E402

QMD = """---
title: x
---

```{r setup, include=FALSE}
library(stats)
```

```{r}
#| label: sim
res <- readRDS("dat/calc.rds")
```

```{r}
x <- 1
```
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def make(tmp, covered=True):
    j = str(tmp)
    write(f"{j}/01_product/p.qmd", QMD)
    write(f"{j}/review/extracts/01_product_p.txt",
          "Summary\nTable 1: Planning values\nAs shown in Table 2 and Figure 1.\n")
    write(f"{j}/review/intake-scan.json", json.dumps({"quarto_sources": [
        {"path": "01_product/p.qmd", "files_read": [{"line": 11, "call": "readRDS",
                                                     "target": "dat/calc.rds"}]}]}))
    write(f"{j}/analysis/document/arithmetic-checks.csv",
          "id,location,quantity\nA1,Table 1,N\n" + ("A2,Table 2 row 3,power\n" if covered else ""))
    write(f"{j}/analysis/code-and-data/spec-map.csv",
          "printed_ref,element,code_ref\nFigure 1,curve,p.qmd:9 (chunk sim)\n"
          + ("Table 1,setup,p.qmd:5 (chunk setup)\nsummary,x,p.qmd:15 (chunk@14)\n" if covered else ""))
    write(f"{j}/analysis/code-and-data/feasibility-matrix.csv",
          "exhibit,required_inputs,input_status,runs_under_data_mode\n"
          + ("Figure 1,dat/calc.rds,in job,yes\n" if covered else ""))
    write(f"{j}/review/document-REPORT.md", "## Status\n\n## Findings\n")
    return j


def rows(j):
    with open(os.path.join(j, "coverage.csv"), newline="", encoding="utf-8") as fh:
        return {(r["surface"], r["ref"]): r for r in csv.DictReader(fh)}


def test_full_coverage_passes(tmp_path, capsys):
    j = make(tmp_path)
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out
    r = rows(j)
    assert r[("printed", "Table 2")]["status"] == "OK"
    assert r[("chunk", "chunk@14")]["status"] == "OK"
    assert r[("file read", "dat/calc.rds")]["status"] == "OK"


def test_uncovered_items_fail(tmp_path, capsys):
    j = make(tmp_path, covered=False)
    assert check_coverage.main(["--root", j]) == 1
    out = capsys.readouterr().out
    assert "printed Table 2" in out and "chunk setup" in out and "chunk chunk@14" in out
    assert "file read dat/calc.rds" in out


def test_na_ruling_needs_reason(tmp_path, capsys):
    j = make(tmp_path, covered=False)
    write(f"{j}/coverage-na.csv", "ref,reason\nTable 2,\nsetup,library loading only\n"
          "chunk@14,trivial\ndat/calc.rds,checked in the simulation module report\n")
    assert check_coverage.main(["--root", j]) == 1
    out = capsys.readouterr().out
    assert "Table 2: coverage-na.csv gives no reason" in out
    assert "chunk setup" not in out.replace("Table 2", "")


def test_report_only_mention_warns(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt", "Table 1 Table 2 Figure 1 Table 3\n")
    write(f"{j}/review/document-REPORT.md", "## Status\n\nTable 3 was read.\n## Findings\n")
    assert check_coverage.main(["--root", j]) == 0
    assert "WARN printed Table 3" in capsys.readouterr().out


def test_bare_word_does_not_cover_a_chunk(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/analysis/code-and-data/spec-map.csv",
          "printed_ref,element,code_ref\nFigure 1,curve,p.qmd:9 (chunk sim)\n"
          "Table 1,the setup of the trial,somewhere\nsummary,x,p.qmd:15 (chunk@14)\n")
    assert check_coverage.main(["--root", j]) == 1
    assert "chunk setup" in capsys.readouterr().out


def test_file_line_inside_chunk_covers_it(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/analysis/code-and-data/spec-map.csv",
          "printed_ref,element,code_ref\nFigure 1,curve,p.qmd:10\n"
          "Table 1,alpha,p.qmd:6\nsummary,x,p.qmd:15\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out


MANIFEST_HEAD = "id,family,hypothesis,spec,data_mode,artifact,seed,state,validity,row_role,notes\n"


def test_logged_is_not_checked(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt", "Table 1 Table 2 Figure 1 Figure 2\n")
    man = f"{j}/analysis/code-and-data/battery-manifest.csv"
    write(man, MANIFEST_HEAD + "B7,curve,reproduce Figure 2,as printed,none,NA,NA,NOT_RUN,"
                               "clean,verdict-bearing,\n")
    assert check_coverage.main(["--root", j]) == 1
    assert "printed Figure 2: logged but never checked" in capsys.readouterr().out
    assert rows(j)[("printed", "Figure 2")]["status"] == "FAIL"
    # a second row that gives the figure a state resolves it, whatever the first says
    write(man, open(man, encoding="utf-8").read()
          + "B8,curve,read Figure 2 off the page,vector read,none,NA,NA,BLOCKED,clean,"
            "verdict-bearing,the figure is a bitmap\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out
    assert rows(j)[("printed", "Figure 2")]["status"] == "OK"


def test_a_row_without_a_state_neither_resolves_nor_fails(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt", "Table 1 Table 2 Figure 1 Figure 2\n")
    write(f"{j}/analysis/statements/driver-matrix.csv", "driver_id,statement\nDR1,Figure 2 shows it\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out
    write(f"{j}/analysis/statements/statement-ledger.csv",
          "row_id,statement,status\nST04,the curve in Figure 2 crosses 80%,INTERIM\n")
    assert check_coverage.main(["--root", j]) == 1
    assert "printed Figure 2: logged but never checked" in capsys.readouterr().out
    write(f"{j}/coverage-na.csv", "ref,reason\nFigure 2,decorative copy of Figure 1\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out


def test_a_statement_that_cites_a_figure_is_not_a_check_of_it(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt", "Table 1 Table 2 Figure 1 Figure 2\n")
    man = f"{j}/analysis/code-and-data/battery-manifest.csv"
    write(man, MANIFEST_HEAD + "B7,curve,reproduce Figure 2,as printed,none,NA,NA,NOT_RUN,"
                               "clean,verdict-bearing,\n")
    write(f"{j}/analysis/statements/statement-ledger.csv",
          "row_id,statement,status\nST04,the curve in Figure 2 crosses 80%,final\n")
    write(f"{j}/analysis/statements/questions.csv",
          "id,question,answer,status\nQ1,Is Figure 2 right?,yes,answered\n")
    assert check_coverage.main(["--root", j]) == 1
    assert "printed Figure 2: logged but never checked" in capsys.readouterr().out
    write(f"{j}/analysis/code-and-data/results.csv",
          "spec_id,quantity,value,result\nB7,Figure 2 crossing,81.2,reproduced\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out


def test_untested_reads_as_unexamined(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt", "Table 1 Table 2 Figure 1 Figure 2\n")
    write(f"{j}/analysis/code-and-data/spec-map.csv",
          open(f"{j}/analysis/code-and-data/spec-map.csv", encoding="utf-8").read().replace(
              "printed_ref,element,code_ref", "printed_ref,element,code_ref,classification")
          + "Figure 2,curve,p.qmd:9,untested\n")
    assert check_coverage.main(["--root", j]) == 1
    assert "printed Figure 2: logged but never checked" in capsys.readouterr().out


def test_a_numbered_table_keeps_every_part_of_its_number(tmp_path, capsys):
    j = make(tmp_path)
    write(f"{j}/review/extracts/01_product_p.txt",
          "Table 1 Table 2 Figure 1\nTable 14.2.1 Demographics\nTable 14.2.2 Baseline\n"
          "Table A.1 Codes\n")
    arith = f"{j}/analysis/document/arithmetic-checks.csv"
    write(arith, open(arith, encoding="utf-8").read()
          + "A3,Table 14.2.1 row 2,n\nA4,Table A1,codes\nA5,Table 14,total\n")
    assert check_coverage.main(["--root", j]) == 1
    out = capsys.readouterr().out
    assert "printed Table 14.2.2: named in no ledger or report" in out
    r = rows(j)
    assert r[("printed", "Table 14.2.1")]["status"] == "OK"
    assert r[("printed", "Table A1")]["status"] == "OK"
    assert ("printed", "Table 14") not in r


def test_rulings_saved_with_a_byte_order_mark_are_read(tmp_path, capsys):
    j = make(tmp_path, covered=False)
    with open(f"{j}/coverage-na.csv", "w", encoding="utf-8-sig") as fh:
        fh.write("ref,reason\nTable 2,an empty shell\nsetup,library loading only\n"
                 "chunk@14,trivial\ndat/calc.rds,in the simulation module report\n")
    assert check_coverage.main(["--root", j]) == 0, capsys.readouterr().out
