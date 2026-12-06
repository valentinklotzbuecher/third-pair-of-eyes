#!/usr/bin/env python3
"""check_job.py — the stats-review gate: assert that a stage's artifacts exist and are
checkable facts.

    python3 check_job.py --root <job> [--stage intake|document|code-and-data|
                                       statements|challenge|verdict|all]

A stage is not COMPLETE until its gate passes. Standard library only; reads only the
review's own artifacts and 00_ASSIGNMENT.md, never a data file.

intake (also run by every later stage)
  I1  00_INTAKE.md exists, records `Suite version:`, the data mode and the depth, and
      numbers the assignment questions Q1, Q2, …; AGENTS.md and PROGRESS.md exist.
      They are written before any stage work. No `Intake date:`, or one that is
      not a date, WARNs.
  I2  In data mode shared, a job with a .gitignore keeps work/logs, work/results,
      work/challenge and work/pkg out of commits (the job's shared-mode block).
stage reports (every stage report and module report; each within its length
limit for the product's size class, failing above 1.25 times it)
  R1  `## Status`, `## Findings`, `## Leads for later stages`, `## Scope assumptions`
      and `## Coverage` sections; every `### <ID>. <title>` finding block carries
      `bears on:` and `evidence:` lines (missing `where:` or `fix:` WARN).
document
  D1  review/document-REPORT.md passes R1.
  D2  analysis/document/consistency-matrix.csv: required columns, at least one row,
      `status` in {consistent, differs, missing-in-product, missing-elsewhere,
      unverified-here, not-applicable}, `evidence` filled.
  D3  analysis/document/arithmetic-checks.csv: required columns, at least one row;
      `result` in {match, rounding, within-band, mismatch, NONE_FOUND}; a
      `within-band` row states its band in `tolerance`; every non-NONE_FOUND row
      names a `script` that exists; NONE_FOUND only as the single row.
  D4  analysis/document/sensitivity-claims.csv: `classification` in {SUPPORTED,
      QUALIFIED, CONTRADICTED, UNRESOLVED, NONE_FOUND}, `evidence` filled,
      NONE_FOUND only as the single row; a header-only file FAILs.
  D5  report and manuscript products: analysis/document/sap-adherence.csv with rows,
      `status` in {performed as specified, performed with deviation, omitted, post hoc}.
code-and-data
  C1  review/code-and-data-REPORT.md and every fired module's report pass R1.
  C2  analysis/code-and-data/spec-map.csv: rows; `status` in {identical, differs,
      not-implemented, no-code}; `identical`/`differs` rows carry a `code_ref`
      of the form file:line.
  C3  feasibility-matrix.csv and construction-ledger.md exist and are not empty.
  C4  battery-manifest.csv: columns, enums (`state`, `validity`, `row_role`,
      `data_mode`); `data_mode` never above the assignment's mode (`shared` rows need
      mode shared; `synthetic` rows need mode synthetic or shared); artifact-bearing
      states (done, NONREPRODUCED, PROXY) name an existing artifact. `variant_class`
      blank or in {baseline, correction, single_change, stacked, subset, external}; a
      `stacked` row names in `stacked_from` at least two other rows of the manifest,
      each classed `single_change`, `subset`, `external` or `correction`, and where
      it ran, each of them ran too; `stacked_from` only on `stacked` rows. A
      `perturbation_group` with one row WARNs.
  C5  results.csv: columns; every artifact-bearing manifest row has a results row
      (by spec_id = id, or by artifact); rows with data_mode `synthetic` carry no
      `printed_value` (a synthetic run is never compared with a printed number);
      NONREPRODUCED needs a printed value.
  C6  module-walk.md exists; every module it marks fired has a report under
      analysis/code-and-data/ that is not a NOT_APPLICABLE stub; every module marked
      not applicable has its stub. At depth `quick`, `not run — depth quick` rows are
      accepted.
  C7  sample-size-diagnostics fired → assumption-ledger.csv with rows, `warrant` in
      {SOURCED, DERIVED, CONTESTED, TRANSPORTED, UNANCHORED, CONVENIENCE,
      unverified-here},
      `effect_on_N` filled for every row not SOURCED.
statements
  S1  review/statements-REPORT.md passes R1 and has a table with `Centrality`,
      `Holds` and `Ground` columns.
  S2  analysis/statements/statement-ledger.csv: columns; unique `ST` IDs; enums for
      kind, centrality, holds, ground, status; ground is `none` exactly when holds =
      holds; kernel and evidence filled; not_established filled unless holds =
      holds; at least one primary row.
  S3  analysis/statements/questions.csv has one row per assignment question, `status`
      in {answered, partly answered, cannot be answered from the materials}.
  S4  analysis/statements/chain-map.md: the stub `Status: NOT_APPLICABLE — <reason>`,
      or the sections Status, Chain, Joints and Joined-up assessment within the
      map's length; a Joints table with unique `J` IDs, `Basis` in {tested,
      descriptive} and `Verdict` in {connects, diverges, untested}; a `tested` joint
      names a file that exists in the job tree; an `untested` joint is
      `descriptive`; a joint that diverges names a ledger row, and every row named
      exists. A primary ledger row on no joint WARNs, and so does a `settled` row
      that is not `not established` on an `untested` joint.
challenge (depth standard and full only)
  X1  review/challenge-REPORT*.md exists with sections (a) to (g).
  X2  work/challenge/evidence-under-test*.md, built by build_challenge_packet.py,
      exists, and every statement-ledger row stands in the csv block of a packet's
      first section. A row that changed after its packet was built WARNs.
verdict
  V2  SYNTHESIS.md within its length limit (see Proportion in ../SKILL.md).
  V1  SYNTHESIS.md: title, header line `Verification: <word> · <e> error (<n> not
      established, <n> narrower) · <r> reach (<n> not established, <n> narrower) ·
      <h> hold` matching the counts of its statement-ledger table by Ground and
      Holds; the required sections in order; the table carries every ledger ID,
      with valid Holds and Ground (`none` exactly on rows that hold) and a cell for
      every column; a row whose Holds or Ground differs from the statements stage's
      names a path to the evidence it turns on; every `### F`
      finding has `bears on:`, `where:` (text | code | text and code | unresolved),
      `evidence:` and `fix:`; one `### Q` block per question.

Exit 0 on PASS, 1 on FAIL. WARN lines do not change the exit code.
"""
import argparse
import csv
import glob
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobfiles as jf  # noqa: E402

AD = "analysis/document"
ACD = "analysis/code-and-data"
AST = "analysis/statements"

MODULES = ("sample-size-diagnostics", "simulation-diagnostics", "estimand-diagnostics",
           "rct-diagnostics", "missing-data-diagnostics", "time-to-event-diagnostics",
           "multiplicity-diagnostics", "regression-model-diagnostics",
           "observational-diagnostics", "prediction-model-diagnostics",
           "bayesian-diagnostics", "small-n-diagnostics")

ENUM = {
    "consistency_status": {"consistent", "differs", "missing-in-product",
                           "missing-elsewhere", "unverified-here", "not-applicable"},
    "arith_result": {"match", "rounding", "within-band", "mismatch", "none_found"},
    "sens_class": {"supported", "qualified", "contradicted", "unresolved", "none_found"},
    "sap_status": {"performed as specified", "performed with deviation", "omitted", "post hoc"},
    "spec_status": {"identical", "differs", "not-implemented", "no-code"},
    "state": {"done", "nonreproduced", "proxy", "blocked", "data_not_shared",
              "not_run", "not_applicable"},
    "validity": {"clean", "unvalidated", "invalid"},
    "row_role": {"verdict-bearing", "rebuttal", "harness"},
    "variant": {"baseline", "correction", "single_change", "stacked", "subset", "external"},
    "data_mode": {"none", "synthetic", "shared"},
    "warrant": {"sourced", "derived", "contested", "transported", "unanchored", "convenience",
                "unverified-here"},
    "kind": {"result", "calculation", "assumption", "specification", "interpretation"},
    "centrality": {"primary", "supporting", "peripheral"},
    "holds": {"holds", "narrower", "not established"},
    "ground": {"error", "reach", "none"},
    "basis": {"tested", "descriptive"},
    "joint": {"connects", "diverges", "untested"},
    "status": {"settled", "interim", "untested", "unverifiable", "unverified-here"},
    "q_status": {"answered", "partly answered", "cannot be answered from the materials"},
    "where": {"text", "code", "text and code", "unresolved"},
}
ARTIFACT_STATES = {"done", "nonreproduced", "proxy"}
STACK_PARENTS = {"single_change", "subset", "external", "correction"}
REPORT_SECTIONS = ("Status", "Findings", "Leads for later stages", "Scope assumptions",
                   "Coverage")
MODE_RANK = {"none": 0, "synthetic": 1, "shared": 2}

SYNTHESIS_SECTIONS = [
    "Status", "What the product establishes and what it does not", "Cross-cutting findings",
    "Statement ledger", "Recomputation table", "Answers to the assignment questions",
    "Data and reproducibility", "Findings", "Limits of this review", "Counts",
]
SHARED_IGNORE = ("work/logs/", "work/results/", "work/challenge/", "work/pkg/")
CHAIN_SECTIONS = ("Status", "Chain", "Joints", "Joined-up assessment")
JOB_PATH = re.compile(r"\b(?:review|work|analysis|lit|0\d_\w+)/[\w./-]*\w")
EVIDENCE_PATH = re.compile(r"\b(?:review|work|analysis|0\d_\w+)/[\w./-]+|\b[\w-]+/[\w./-]*\.\w{1,5}\b")
_SPLIT = r"\(\s*(\d+)\s+not established\s*,\s*(\d+)\s+narrower\s*\)"
HEADER = re.compile(r"^Verification:\s*(\w+)\s*·\s*(\d+)\s+errors?\s*" + _SPLIT +
                    r"\s*·\s*(\d+)\s+reach\s*" + _SPLIT + r"\s*·\s*(\d+)\s+holds?\s*$")
HEADER_FORM = ("`Verification: <word> · <e> error (<n> not established, <n> narrower) · "
               "<r> reach (<n> not established, <n> narrower) · <h> hold`")
COUNT_KEYS = (("error", "not established"), ("error", "narrower"),
              ("reach", "not established"), ("reach", "narrower"))


class Gate:
    def __init__(self, root):
        self.root = root
        self.fails, self.warns = [], []

    def fail(self, code, msg):
        self.fails.append(f"{code} {msg}")

    def warn(self, code, msg):
        self.warns.append(f"{code} {msg}")

    def path(self, rel):
        return os.path.join(self.root, rel)

    def exists(self, rel):
        return os.path.exists(self.path(rel))

    def csv(self, code, rel, required, min_rows=1):
        cols, rows = jf.load_csv(self.path(rel))
        if cols is None:
            self.fail(code, f"{rel} is missing.")
            return None
        missing = [c for c in required if c not in cols]
        if missing:
            self.fail(code, f"{rel} lacks columns: {', '.join(missing)}.")
            return None
        if len(rows) < min_rows:
            self.fail(code, f"{rel} has no rows: a header-only file cannot be told from a "
                            "skipped step.")
            return None
        return rows

    def enum(self, code, rel, rows, col, key, allow_blank=False):
        for i, r in enumerate(rows, 2):
            v = (r.get(col) or "").strip().lower()
            if allow_blank and v in ("", "na"):
                continue
            if v not in ENUM[key]:
                self.fail(code, f"{rel} line {i}: {col} = {r.get(col)!r}; expected one of "
                                f"{', '.join(sorted(ENUM[key]))}"
                                f"{', or blank' if allow_blank else ''}.")

    def report(self, code, rel, sections=REPORT_SECTIONS):
        if not self.exists(rel):
            self.fail(code, f"{rel} is missing.")
            return None
        text = jf.read_text(self.path(rel))
        titles = {t.strip().lower() for _, t, _ in jf.md_headings(text)}
        for s in sections:
            if s.lower() not in titles:
                self.fail(code, f"{rel} has no `## {s}` section.")
        self.finding_fields(code, rel, text)
        self.length(code, rel, text, "module report" if rel.startswith("analysis/")
                    else "stage report")
        return text

    def length(self, code, rel, text, kind, counted=""):
        """Proportion: a report or synthesis longer than TOLERANCE times its limit for
        the product's size class fails. `counted` names what the count leaves out."""
        size = jf.size_class(self.root)
        limit = jf.WORD_LIMITS[size][kind]
        n = jf.word_count(text)
        if n > limit * jf.TOLERANCE:
            self.fail(code, f"{rel} is {n} words{counted}; a {kind} for a {size} product is at most "
                            f"about {limit} (fails above {int(limit * jf.TOLERANCE)}). Cut "
                            "repetition and narrative, not checks or evidence paths.")

    def finding_fields(self, code, rel, text):
        """Every `### <ID>. <title>` block under `## Findings` names what it bears on
        and its evidence; `where:` and `fix:` are expected (WARN)."""
        for _, title, lines in jf.finding_blocks(text):
            if not re.match(r"[A-Z]{1,5}\d+\.", title):
                continue
            low = "\n".join(lines).lower()
            have = {name for name, _, _ in jf.field_lines(lines)}
            for key in ("bears on", "evidence"):
                if key not in have and f"{key}:" not in low:
                    self.fail(code, f"{rel}: finding `{title[:50]}` lacks `{key}:`.")
            for key in ("where", "fix"):
                if key not in have and f"{key}:" not in low:
                    self.warn(code, f"{rel}: finding `{title[:50]}` lacks `{key}:`.")


def check_intake(g, assign):
    rel = "00_INTAKE.md"
    if not g.exists(rel):
        g.fail("I1", "00_INTAKE.md is missing: write the intake records (from "
                     "assets/INTAKE-template.md) before any stage work.")
    else:
        text = jf.read_text(g.path(rel))
        if jf.suite_version(text) is None:
            g.fail("I1", "00_INTAKE.md does not record `Suite version:`.")
        started, written = jf.intake_date(text)
        if started is None:
            g.warn("I1", ("00_INTAKE.md records no `Intake date: <yyyy-mm-dd>`" if written is None
                          else f"00_INTAKE.md gives the intake date as {written}, which is not "
                               "a date") + "; a later audit cannot tell which requirements of "
                         "this version the run was given.")
        for key in ("data mode", "depth"):
            if key not in text.lower():
                g.fail("I1", f"00_INTAKE.md does not record the {key}.")
        nq = len((assign or {}).get("questions", []))
        for q in range(1, nq + 1):
            if not re.search(rf"\bQ{q}\b", text):
                g.fail("I1", f"00_INTAKE.md does not number the assignment question Q{q}.")
    for rel in ("AGENTS.md", "PROGRESS.md"):
        if not g.exists(rel) or os.path.getsize(g.path(rel)) == 0:
            g.fail("I1", f"{rel} is missing or empty.")
    if jf.data_mode(assign) == "shared" and g.exists(".gitignore"):
        active = {ln.strip() for ln in jf.read_text(g.path(".gitignore")).splitlines()
                  if ln.strip() and not ln.lstrip().startswith("#")}
        missing = [p for p in SHARED_IGNORE if p not in active]
        if missing:
            g.fail("I2", f".gitignore lets {', '.join(missing)} into commits: in data mode "
                         "shared the review's work files may hold values derived from patient "
                         "data. Activate the shared-mode block of the job's .gitignore.")


def none_found_rule(g, code, rel, rows, col):
    nf = [r for r in rows if (r.get(col) or "").strip().upper() == "NONE_FOUND"]
    if nf and len(rows) > 1:
        g.fail(code, f"{rel}: NONE_FOUND appears beside other rows.")
    return bool(nf)


def check_document(g, assign):
    g.report("D1", "review/document-REPORT.md")
    rel = f"{AD}/consistency-matrix.csv"
    rows = g.csv("D2", rel, ["element", "product", "status", "evidence"])
    if rows:
        g.enum("D2", rel, rows, "status", "consistency_status")
        for i, r in enumerate(rows, 2):
            if not (r.get("evidence") or "").strip():
                g.fail("D2", f"{rel} line {i}: evidence is empty.")
    rel = f"{AD}/arithmetic-checks.csv"
    rows = g.csv("D3", rel, ["id", "location", "printed", "recomputed", "script", "result"])
    if rows:
        g.enum("D3", rel, rows, "result", "arith_result")
        for i, r in enumerate(rows, 2):
            if (r.get("result") or "").strip().lower() == "within-band" and \
                    not (r.get("tolerance") or "").strip():
                g.fail("D3", f"{rel} line {i}: within-band without the band in `tolerance`.")
        if not none_found_rule(g, "D3", rel, rows, "result"):
            for i, r in enumerate(rows, 2):
                s = (r.get("script") or "").strip()
                if not s or not g.exists(s.split(":")[0]):
                    g.fail("D3", f"{rel} line {i}: script {s!r} does not exist under the job.")
    rel = f"{AD}/sensitivity-claims.csv"
    rows = g.csv("D4", rel, ["claim", "classification", "evidence"])
    if rows:
        g.enum("D4", rel, rows, "classification", "sens_class")
        none_found_rule(g, "D4", rel, rows, "classification")
        for i, r in enumerate(rows, 2):
            if not (r.get("evidence") or "").strip():
                g.fail("D4", f"{rel} line {i}: evidence is empty.")
    if jf.product_type(assign) in ("report", "manuscript"):
        rel = f"{AD}/sap-adherence.csv"
        rows = g.csv("D5", rel, ["analysis", "status"])
        if rows:
            g.enum("D5", rel, rows, "status", "sap_status")


def module_walk(g, depth):
    """{module: 'fired'|'not applicable'|'not run'} from module-walk.md: a table
    `| Module | Decision | Condition and evidence |` (or list items `- <module>:
    <decision> — <evidence>`), the decision read from its own cell, never from the
    evidence text."""
    rel = f"{ACD}/module-walk.md"
    if not g.exists(rel):
        g.fail("C6", f"{rel} is missing.")
        return {}
    text = jf.read_text(g.path(rel))
    decisions = {}
    for line in text.splitlines():
        cells = None
        if line.strip().startswith("|"):
            cells = [c.strip("`").strip() for c in jf.md_cells(line)]
        else:
            lm = re.match(r"^\s*[-*]\s+`?([a-z-]+)`?\s*:\s*(.+)$", line)
            if lm:
                cells = [lm.group(1), re.split(r"\s+[—–(-]\s*|\s*\(", lm.group(2), maxsplit=1)[0]]
        if not cells or len(cells) < 2 or cells[0] not in MODULES:
            continue
        d = re.sub(r"[\s_]+", " ", cells[1].strip().lower())
        if d.startswith("fired"):
            decisions[cells[0]] = "fired"
        elif d.startswith(("not applicable", "n/a")):
            decisions[cells[0]] = "not applicable"
        elif d.startswith("not run"):
            decisions[cells[0]] = "not run"
        else:
            decisions[cells[0]] = "unknown:" + cells[1][:40]
    out = {}
    for m in MODULES:
        state = decisions.get(m)
        if state is None:
            g.fail("C6", f"{rel} has no row for {m}: every module gets a row "
                         "`| <module> | <decision> | <evidence> |`.")
            continue
        if state.startswith("unknown:"):
            g.fail("C6", f"{rel}: decision for {m} is {state[8:]!r}; write `fired`, "
                         "`not applicable` or `not run — depth quick`.")
            continue
        if state == "not run" and depth != "quick":
            g.fail("C6", f"{m} is marked not run at depth {depth}: only depth quick skips "
                         "modules.")
        out[m] = state
    for m, state in out.items():
        rep = f"{ACD}/{m}-REPORT.md"
        if state == "fired":
            if not g.exists(rep) or os.path.getsize(g.path(rep)) == 0:
                g.fail("C6", f"{m} fired but {rep} is missing or empty.")
            elif is_stub(jf.read_text(g.path(rep))):
                g.fail("C6", f"{m} fired but its report is a NOT_APPLICABLE stub.")
            else:
                g.report("C1", rep)
        elif state == "not applicable" and not g.exists(rep):
            g.fail("C6", f"{m} is not applicable but has no stub at {rep} "
                         "(`Status: NOT_APPLICABLE — <reason>`).")
    return out


def is_stub(text):
    """A module report that is the stub: its `Status: NOT_APPLICABLE` line and no
    findings section. A full report may rule one result family not applicable."""
    return jf.na_stub(text) is not None and jf.md_section(text, "findings", prefix=True) is None


def cell(row, col):
    """A manifest cell, stripped; NA reads as blank."""
    v = (row.get(col) or "").strip()
    return "" if v.upper() == "NA" else v


def check_variants(g, rel, man):
    """C4: a variant with several changes is read only beside each of its single changes."""
    by_id = {cell(r, "id"): r for r in man}
    groups = {}
    for i, r in enumerate(man, 2):
        rid = cell(r, "id")
        cls = cell(r, "variant_class").lower()
        parents = [p.strip() for p in cell(r, "stacked_from").split(";") if p.strip()]
        if cell(r, "perturbation_group"):
            groups.setdefault(cell(r, "perturbation_group"), []).append(rid)
        if cls != "stacked":
            if parents:
                g.fail("C4", f"{rel} line {i}: stacked_from on a row whose variant_class is "
                             f"{cls or 'blank'}; only a `stacked` row names parents.")
            continue
        if len(set(parents) - {rid}) < 2:
            g.fail("C4", f"{rel} line {i}: a `stacked` row names at least two single-change "
                         "rows in stacked_from, separated by semicolons.")
        ran = cell(r, "state").lower() in ARTIFACT_STATES
        for p in parents:
            if p == rid:
                g.fail("C4", f"{rel} line {i}: stacked_from names the row itself.")
            elif p not in by_id:
                g.fail("C4", f"{rel} line {i}: stacked_from names {p}, which is not a row of "
                             "the manifest.")
            elif cell(by_id[p], "variant_class").lower() not in STACK_PARENTS:
                g.fail("C4", f"{rel} line {i}: stacked_from names {p}, whose variant_class is "
                             f"{cell(by_id[p], 'variant_class') or 'blank'}; a parent makes one "
                             "of the stack's changes alone (single_change, subset, external "
                             "or correction).")
            elif ran and cell(by_id[p], "state").lower() not in ARTIFACT_STATES:
                g.fail("C4", f"{rel} line {i}: the stack ran but its single change {p} did not "
                             f"(state {cell(by_id[p], 'state') or 'blank'}); a stack is read "
                             "only beside each of its single changes.")
    for label, ids in sorted(groups.items()):
        if len(ids) == 1:
            g.warn("C4", f"{rel}: perturbation_group {label!r} has one row ({ids[0]}); a group "
                         "holds every row that runs the same change.")


def check_code_and_data(g, assign):
    mode = jf.data_mode(assign) or "none"
    depth = jf.depth(assign)
    g.report("C1", "review/code-and-data-REPORT.md")
    rel = f"{ACD}/spec-map.csv"
    rows = g.csv("C2", rel, ["printed_ref", "element", "printed_value", "code_ref", "status"])
    if rows:
        g.enum("C2", rel, rows, "status", "spec_status")
        for i, r in enumerate(rows, 2):
            if (r.get("status") or "").strip().lower() in ("identical", "differs") and \
                    not re.search(r"\S+:\d+", r.get("code_ref") or ""):
                g.fail("C2", f"{rel} line {i}: code_ref {r.get('code_ref')!r} is not file:line.")
    for rel in (f"{ACD}/feasibility-matrix.csv", f"{ACD}/construction-ledger.md"):
        if not g.exists(rel) or os.path.getsize(g.path(rel)) == 0:
            g.fail("C3", f"{rel} is missing or empty.")
    rel = f"{ACD}/battery-manifest.csv"
    man = g.csv("C4", rel, ["id", "family", "hypothesis", "spec", "data_mode", "artifact",
                            "seed", "state", "validity", "row_role", "variant_class",
                            "stacked_from", "perturbation_group"])
    if man:
        for col, key in (("state", "state"), ("validity", "validity"),
                         ("row_role", "row_role"), ("data_mode", "data_mode")):
            g.enum("C4", rel, man, col, key)
        g.enum("C4", rel, man, "variant_class", "variant", allow_blank=True)
        check_variants(g, rel, man)
        for i, r in enumerate(man, 2):
            dm = (r.get("data_mode") or "").strip().lower()
            if dm in MODE_RANK and MODE_RANK[dm] > MODE_RANK.get(mode, 0):
                g.fail("C4", f"{rel} line {i}: a `{dm}` check in a job whose data mode is `{mode}`.")
            st = (r.get("state") or "").strip().lower()
            art = (r.get("artifact") or "").strip()
            if st in ARTIFACT_STATES:
                if not art or art.upper() == "NA":
                    g.fail("C4", f"{rel} line {i}: state {st} needs an artifact.")
                else:
                    for a in re.split(r"[;,]\s*", art):
                        if a and not g.exists(a):
                            g.fail("C4", f"{rel} line {i}: artifact {a} does not exist.")
            if not (r.get("seed") or "").strip():
                g.fail("C4", f"{rel} line {i}: seed is blank (write NA for deterministic checks).")
    rel = f"{ACD}/results.csv"
    res = g.csv("C5", rel, ["spec_id", "data_mode", "printed_value", "estimate", "state",
                            "artifact"], min_rows=0)
    if res is not None and man:
        ids = {(r.get("spec_id") or "").strip() for r in res}
        arts = {(r.get("artifact") or "").strip() for r in res}
        for r in man:
            if (r.get("state") or "").strip().lower() in ARTIFACT_STATES:
                if r["id"].strip() not in ids and (r.get("artifact") or "").strip() not in arts:
                    g.fail("C5", f"manifest row {r['id']} ({r['state']}) has no results.csv row.")
        for i, r in enumerate(res, 2):
            dm = (r.get("data_mode") or "").strip().lower()
            if dm == "synthetic" and (r.get("printed_value") or "").strip():
                g.fail("C5", f"{rel} line {i}: a synthetic-data result carries a printed value; "
                             "synthetic runs are never compared with printed numbers.")
            if (r.get("state") or "").strip().lower() == "nonreproduced" and \
                    not (r.get("printed_value") or "").strip():
                g.fail("C5", f"{rel} line {i}: NONREPRODUCED without the printed value.")
    walk = module_walk(g, depth)
    if walk.get("sample-size-diagnostics") == "fired":
        rel = f"{ACD}/assumption-ledger.csv"
        rows = g.csv("C7", rel, ["id", "assumption", "value", "source_cited", "warrant",
                                 "effect_on_N"])
        if rows:
            g.enum("C7", rel, rows, "warrant", "warrant")
            for i, r in enumerate(rows, 2):
                if (r.get("warrant") or "").strip().lower() != "sourced" and \
                        not (r.get("effect_on_N") or "").strip():
                    g.fail("C7", f"{rel} line {i}: effect_on_N is empty for a planning value "
                                 "that is not SOURCED.")


def ledger_rows(g, code="S2"):
    rel = f"{AST}/statement-ledger.csv"
    return rel, g.csv(code, rel, ["row_id", "kind", "statement", "location", "centrality",
                                  "holds", "ground", "kernel", "not_established",
                                  "strongest_defence", "status", "evidence"])


def ground_fits(holds, ground):
    """`none` exactly on a row that holds; `error` or `reach` on every other row."""
    return (ground == "none") == (holds == "holds")


def count_text(d):
    """The header's counts in words, for a message."""
    return ", ".join(f"{d[k]} {' '.join(k) if isinstance(k, tuple) else k}"
                     for k in (*COUNT_KEYS, "holds"))


def check_statements(g, assign):
    text = g.report("S1", "review/statements-REPORT.md")
    if text is not None:
        ok = any({"centrality", "holds", "ground"} <= {h.lower() for h in hdr}
                 for hdr, _ in jf.md_tables(text))
        if not ok:
            g.fail("S1", "review/statements-REPORT.md has no table with Centrality, Holds and "
                         "Ground columns.")
    rel, rows = ledger_rows(g)
    check_chain_map(g, rows)
    if rows:
        for col in ("kind", "centrality", "holds", "ground", "status"):
            g.enum("S2", rel, rows, col, col)
        seen = set()
        for i, r in enumerate(rows, 2):
            rid = (r.get("row_id") or "").strip()
            if not re.fullmatch(r"ST\d+", rid):
                g.fail("S2", f"{rel} line {i}: row_id {rid!r} is not ST<number>.")
            if rid in seen:
                g.fail("S2", f"{rel} line {i}: duplicate row_id {rid}.")
            seen.add(rid)
            for col in ("statement", "kernel", "evidence"):
                if not (r.get(col) or "").strip():
                    g.fail("S2", f"{rel} line {i}: {col} is empty.")
            holds = (r.get("holds") or "").strip().lower()
            ground = (r.get("ground") or "").strip().lower()
            if holds in ("narrower", "not established") and \
                    not (r.get("not_established") or "").strip():
                g.fail("S2", f"{rel} line {i}: holds is {r['holds']} but not_established is empty.")
            if holds in ENUM["holds"] and ground in ENUM["ground"] and \
                    not ground_fits(holds, ground):
                g.fail("S2", f"{rel} line {i}: holds is {r['holds']!r} and ground is "
                             f"{r['ground']!r}; ground is `none` exactly when the row holds, "
                             "otherwise `error` or `reach`.")
        if not any((r.get("centrality") or "").strip().lower() == "primary" for r in rows):
            g.fail("S2", f"{rel} has no primary row.")
    questions = (assign or {}).get("questions", [])
    rel = f"{AST}/questions.csv"
    qrows = g.csv("S3", rel, ["q_id", "question", "answer", "basis", "status"],
                  min_rows=0)
    if qrows is not None:
        if len(qrows) != len(questions):
            g.fail("S3", f"{rel} has {len(qrows)} rows for {len(questions)} assignment questions.")
        g.enum("S3", rel, qrows, "status", "q_status")


def check_chain_map(g, rows):
    """S4: the map of the product's links and joints, written before the ledger."""
    rel = f"{AST}/chain-map.md"
    text = jf.read_text(g.path(rel)) if g.exists(rel) else ""
    if not text.strip():
        g.fail("S4", f"{rel} is missing or empty: map the product's links and their joints "
                     "before the ledger (references/chain-map.md), or write the stub "
                     "`Status: NOT_APPLICABLE — <reason>`.")
        return
    reason = jf.na_stub(text)
    if reason is not None and jf.md_section(text, "Joints") is None:
        if not reason:
            g.fail("S4", f"{rel}: the NOT_APPLICABLE stub gives no reason.")
        return
    titles = {t.strip().lower() for lvl, t, _ in jf.md_headings(text) if lvl == 2}
    for s in CHAIN_SECTIONS:
        if s.lower() not in titles:
            g.fail("S4", f"{rel} has no `## {s}` section.")
    g.length("S4", rel, jf.prose(text), "chain map", " outside its tables")
    if "joined-up assessment" in titles and not jf.section_text(text, "Joined-up assessment"):
        g.fail("S4", f"{rel}: the joined-up assessment is empty.")
    need = ("joint", "basis", "verdict", "statements", "evidence")
    tabs = [(hdr, trows) for hdr, trows in jf.md_tables(text)
            if set(need) <= {h.lower() for h in hdr}]
    if not tabs:
        g.fail("S4", f"{rel} has no Joints table with Joint, Basis, Verdict, Statements and "
                     "Evidence columns.")
        return
    hdr, trows = tabs[0]
    col = {h.lower(): i for i, h in enumerate(hdr)}

    def cell(tr, k):
        return tr[col[k]].strip().strip("`") if col[k] < len(tr) else ""

    if not trows:
        g.fail("S4", f"{rel}: the Joints table has no rows; a product with no joint gets the "
                     "NOT_APPLICABLE stub.")
    known = {(r.get("row_id") or "").strip() for r in rows or []}
    # rows that an untested joint cannot leave settled: all but those other evidence removes
    rests = {(r.get("row_id") or "").strip() for r in rows or []
             if (r.get("status") or "").strip().lower() == "settled"
             and (r.get("holds") or "").strip().lower() != "not established"}
    seen, on_joint = set(), set()
    for tr in trows:
        jid = cell(tr, "joint")
        if not re.fullmatch(r"J\d+", jid):
            g.fail("S4", f"{rel}: joint ID {jid!r} is not J<number>.")
        elif jid in seen:
            g.fail("S4", f"{rel}: duplicate joint {jid}.")
        seen.add(jid)
        basis, verdict = cell(tr, "basis").lower(), cell(tr, "verdict").lower()
        if basis not in ENUM["basis"]:
            g.fail("S4", f"{rel}: {jid} has Basis {cell(tr, 'basis')!r}; expected tested or "
                         "descriptive.")
        if verdict not in ENUM["joint"]:
            g.fail("S4", f"{rel}: {jid} has Verdict {cell(tr, 'verdict')!r}; expected connects, "
                         "diverges or untested.")
        if verdict == "untested" and basis == "tested":
            g.fail("S4", f"{rel}: {jid} is untested on a tested basis; a joint no check "
                         "compared is descriptive.")
        if basis == "tested":
            paths = [x.rstrip(".") for x in JOB_PATH.findall(cell(tr, "evidence"))]
            if not paths:
                g.fail("S4", f"{rel}: {jid} is tested but its Evidence names no path in the "
                             "job tree.")
            elif not any(os.path.isfile(g.path(x)) for x in paths):
                g.fail("S4", f"{rel}: {jid} is tested but none of its evidence is a file in "
                             f"the job ({', '.join(paths)}).")
        sts = re.findall(r"\bST\d+\b", cell(tr, "statements"))
        on_joint.update(sts)
        if verdict == "untested":
            for st in sts:
                if st in rests:
                    g.warn("S4", f"{rel}: {st} is settled on the untested joint {jid}; a row "
                                 "that rests on a joint no check compared is interim, "
                                 "unverifiable or unverified-here.")
        if verdict == "diverges" and not sts:
            g.fail("S4", f"{rel}: {jid} diverges but names no statement row; a difference no "
                         "statement rests on is not a divergence.")
        if known:
            for s in sts:
                if s not in known:
                    g.fail("S4", f"{rel}: {jid} names {s}, which is not in the statement "
                                 "ledger.")
    for r in rows or []:
        rid = (r.get("row_id") or "").strip()
        if (r.get("centrality") or "").strip().lower() == "primary" and rid not in on_joint:
            g.warn("S4", f"{rel}: primary row {rid} is on no joint.")


def check_challenge(g, assign):
    if jf.depth(assign) == "quick":
        g.warn("X1", "depth quick: no challenge stage; the synthesis must say so.")
        return
    reports = sorted(glob.glob(g.path("review/challenge-REPORT*.md")))
    if not reports:
        g.fail("X1", "review/challenge-REPORT*.md is missing: without the challenge the run is "
                     "INTERIM.")
        return
    for p in reports:
        raw = jf.read_text(p)
        text = raw.lower()
        for part in ("(a)", "(b)", "(c)", "(d)", "(e)", "(f)", "(g)"):
            if part not in text:
                g.fail("X1", f"{os.path.relpath(p, g.root)} lacks part {part}.")
        g.length("X1", os.path.relpath(p, g.root), raw, "challenge report")
    packets = sorted(glob.glob(g.path("work/challenge/evidence-under-test*.md")))
    if not packets:
        g.fail("X2", "work/challenge/evidence-under-test.md is missing: build_challenge_packet.py "
                     "writes it before the challenge agent starts.")
        return
    carried = [packet_rows(jf.read_text(p)) for p in packets]
    ledger = g.path(f"{AST}/statement-ledger.csv")
    now = ledger_cells(jf.read_text(ledger)) if os.path.exists(ledger) else {}
    absent = [rid for rid in now if not any(rid in c for c in carried)]
    if absent:
        g.fail("X2", f"ledger rows in no challenge packet: {', '.join(absent)}.")
    changed = [rid for rid in now if rid not in absent
               and not any(c.get(rid) == now[rid] for c in carried)]
    if changed:
        g.warn("X2", f"ledger rows changed after their challenge packet was built: "
                     f"{', '.join(changed)}; what changed since was not challenged.")


def ledger_cells(text):
    """{row ID: cells} of a statement ledger given as csv text, white space collapsed in
    every cell, so that a row compares equal whatever its line ends."""
    rows = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    return {r[0].strip(): [" ".join(c.split()) for c in r] for r in rows[1:] if r[0].strip()}


def packet_rows(text):
    """The statement-ledger rows one challenge packet carries: the csv block of its
    first section, read as csv. A row ID that only appears in a cell's text, or in a
    packet no script built, carries nothing."""
    m = re.search(r"(?ms)^## 1\..*?^```csv[ \t]*\n(.*?)^```", text)
    return ledger_cells(m.group(1)) if m else {}


def check_verdict(g, assign):
    rel = "SYNTHESIS.md"
    if not g.exists(rel):
        g.fail("V1", "SYNTHESIS.md is missing.")
        return
    text = jf.read_text(g.path(rel))
    lines = text.splitlines()
    g.length("V2", rel, text, "synthesis")
    if not lines or not lines[0].startswith("# Synthesis"):
        g.fail("V1", "SYNTHESIS.md does not start with `# Synthesis — …`.")
    header = next((ln.strip() for ln in lines[1:6] if ln.strip()), "")
    hm = HEADER.match(header)
    _, rows = ledger_rows(g, code="V1")
    tables = jf.md_tables(text)
    led = [t for t in tables if any(h.lower().startswith("statement") for h in t[0])
           and any(h.lower() == "holds" for h in t[0])]
    # The verdict's own ledger: row ID -> (holds, ground, row text). The verdict may move
    # a row from the statements stage's rating; the header counts this table, not the CSV.
    table = {}
    if led:
        hdr, trows = led[0]
        low = [h.lower() for h in hdr]
        hi = low.index("holds")
        gi = low.index("ground") if "ground" in low else None
        if gi is None:
            g.fail("V1", "the statement-ledger table has no Ground column (error, reach or "
                         "none, after Holds).")
        for tr in trows:
            m = re.search(r"\b(ST\d+)\)?\s*$", tr[0]) or re.search(r"\b(ST\d+)\b", tr[0])
            if m:
                table[m.group(1)] = (
                    (tr[hi] if hi < len(tr) else "").strip().lower(),
                    (tr[gi] if gi is not None and gi < len(tr) else "").strip().lower(),
                    " | ".join(tr))
    if not hm:
        g.fail("V1", f"header line {header!r} is not {HEADER_FORM}.")
    elif table or rows:
        pairs = [(h, gr) for h, gr, _ in table.values()] if table else \
            [((r.get("holds") or "").strip().lower(), (r.get("ground") or "").strip().lower())
             for r in rows]
        counts = {k: pairs.count((k[1], k[0])) for k in COUNT_KEYS}
        counts["holds"] = sum(1 for h, _ in pairs if h == "holds")
        n = [int(x) for x in hm.group(2, 3, 4, 5, 6, 7, 8)]
        printed = dict(zip(COUNT_KEYS, (n[1], n[2], n[4], n[5])))
        printed["holds"] = n[6]
        if n[0] != n[1] + n[2] or n[3] != n[4] + n[5]:
            g.fail("V1", f"header line {header!r}: the error and reach totals are not the sums "
                         "of their not-established and narrower counts.")
        if printed != counts:
            g.fail("V1", f"header counts ({count_text(printed)}) differ from the "
                         f"statement-ledger table's ({count_text(counts)}).")
        if hm.group(1).upper() not in ("OPEN", "TRUSTWORTHY", "UNSOUND"):
            g.fail("V1", f"Verification word {hm.group(1)!r} is not OPEN, TRUSTWORTHY or UNSOUND.")
    staged = {r["row_id"].strip(): ((r.get("holds") or "").strip().lower(),
                                    (r.get("ground") or "").strip().lower()) for r in rows or []}
    for rid, (h, gr, rowtext) in sorted(table.items()):
        was_h, was_gr = staged.get(rid, ("", ""))
        moved = (was_h and h and h != was_h) or (was_gr and gr and gr != was_gr)
        if moved and not EVIDENCE_PATH.search(rowtext):
            g.fail("V1", f"statement-ledger table: {rid} moves from {was_h!r}, ground "
                         f"{was_gr!r}, to {h!r}, ground {gr!r}, without naming the evidence it "
                         "turns on (a path such as work/logs/<file>.log).")
    titles = [(lvl, t.strip()) for lvl, t, _ in jf.md_headings(text)]
    h2 = [t for lvl, t in titles if lvl == 2]
    pos = -1
    for s in SYNTHESIS_SECTIONS:
        if s not in h2:
            g.fail("V1", f"SYNTHESIS.md lacks `## {s}`.")
            continue
        if h2.index(s) < pos:
            g.fail("V1", f"`## {s}` is out of order.")
        pos = h2.index(s)
    if not led:
        g.fail("V1", "SYNTHESIS.md has no statement-ledger table with a Holds column.")
    elif rows:
        hdr, trows = led[0]
        low = [h.lower() for h in hdr]
        hi = low.index("holds")
        gi = low.index("ground") if "ground" in low else None
        ids = set()
        for tr in trows:
            m = re.search(r"\b(ST\d+)\)?\s*$", tr[0]) or re.search(r"\b(ST\d+)\b", tr[0])
            if m:
                ids.add(m.group(1))
            if len(tr) < len(hdr):
                g.fail("V1", f"statement-ledger table: the row of "
                             f"{m.group(1) if m else tr[0][:40]} has {len(tr)} cells for "
                             f"{len(hdr)} columns.")
                continue
            holds = tr[hi].strip().lower()
            if holds not in ENUM["holds"]:
                g.fail("V1", f"statement-ledger table: Holds {tr[hi]!r} is not holds, narrower "
                             "or not established.")
            if gi is not None:
                ground = tr[gi].strip().lower()
                if ground not in ENUM["ground"]:
                    g.fail("V1", f"statement-ledger table: Ground {tr[gi]!r} is not error, "
                                 "reach or none.")
                elif holds in ENUM["holds"] and not ground_fits(holds, ground):
                    g.fail("V1", f"statement-ledger table: {m.group(1) if m else tr[0][:40]} "
                                 f"has Holds {holds!r} with Ground {ground!r}; Ground is `none` "
                                 "exactly when the row holds.")
        missing = [r["row_id"] for r in rows if r["row_id"].strip() not in ids]
        if missing:
            g.fail("V1", f"statement-ledger table lacks rows: {', '.join(missing)}.")
    blocks = re.split(r"(?m)^### ", text)
    for b in blocks[1:]:
        title = b.splitlines()[0]
        if not re.match(r"F\d+\.", title):
            continue
        fields = {name: value for name, value, _ in reversed(jf.field_lines(b.splitlines()[1:]))}
        for key in ("bears on", "where", "evidence", "fix"):
            if key not in fields and f"{key}:" not in b.lower():
                g.fail("V1", f"finding `{title[:60]}` lacks `{key}:`.")
        if "where" in fields and fields["where"].lower() not in ENUM["where"]:
            g.fail("V1", f"finding `{title[:60]}`: where = {fields['where']!r}; expected text, "
                         "code, text and code, or unresolved.")
    nq = len((assign or {}).get("questions", []))
    qb = len(re.findall(r"(?m)^### Q\d+\.", text))
    if nq and qb != nq:
        g.fail("V1", f"SYNTHESIS.md answers {qb} questions; the assignment asks {nq}.")


STAGES = {
    "intake": check_intake,
    "document": check_document,
    "code-and-data": check_code_and_data,
    "statements": check_statements,
    "challenge": check_challenge,
    "verdict": check_verdict,
}


def words(root, files):
    """Print each text's word count as its gate takes it, with the limit for the
    product's size class: a text is written to its limit, then checked once."""
    size = jf.size_class(root)
    for f in files:
        full = f if os.path.isabs(f) else os.path.join(root, f)
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        if not os.path.isfile(full):
            print(f"{rel}: no such file")
            continue
        text = jf.read_text(full)
        kind = jf.limit_kind(rel)
        n = jf.word_count(jf.prose(text) if kind == "chain map" else text)
        if kind is None:
            print(f"{rel}: {n} words (no length limit applies to this file)")
            continue
        limit = jf.WORD_LIMITS[size][kind]
        state = "within" if n <= limit else \
            "over, inside the tolerance" if n <= limit * jf.TOLERANCE else "FAILS"
        print(f"{rel}: {n} words{' outside its tables' if kind == 'chain map' else ''}; "
              f"a {kind} for a {size} product is at most about {limit}, the gate fails "
              f"above {int(limit * jf.TOLERANCE)}: {state}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="stats-review stage gate")
    ap.add_argument("--root", default=".")
    ap.add_argument("--stage", default="all", choices=list(STAGES) + ["all"])
    ap.add_argument("--words", nargs="+", metavar="FILE",
                    help="print each text's length as its gate counts it, and its limit; "
                         "runs no gate")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    if a.words:
        return words(root, a.words)
    assign = jf.read_assignment(root)
    g = Gate(root)
    if assign is None:
        g.fail("A0", "00_ASSIGNMENT.md is missing.")
    stages = list(STAGES) if a.stage == "all" else \
        (["intake", a.stage] if a.stage != "intake" else ["intake"])
    for s in stages:
        STAGES[s](g, assign)
    for w in g.warns:
        print(f"WARN {w}")
    for f in g.fails:
        print(f"FAIL {f}")
    print("PASS" if not g.fails else f"FAIL ({len(g.fails)})")
    return 0 if not g.fails else 1


if __name__ == "__main__":
    sys.exit(main())
