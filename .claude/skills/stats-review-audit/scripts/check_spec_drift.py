#!/usr/bin/env python3
"""Spec drift: what the current stats-review suite requires that a run was never asked to do.

Adapted from the upstream research_skills audit-review script. The intake record is
read through the patterns the job gate uses (`jobfiles.py`), so a date the gate
accepts is a date this script can read.

Reads the run's suite version from `Suite version: <x>` and its start date from
`Intake date: <YYYY-MM-DD>` (or `Run started:`) in <job>/00_INTAKE.md (or --run-date
for a run that recorded no date), and the review skill's spec-changes.csv. Every
`added`, `changed` or `layout` row still in force (blank `removed`) that the run was
never given is pending: a row at a later version, or a row at the run's own version
dated on or after the day the run started. A version stays the same while it is
being worked on, so the date is what separates the rows a run had from those added
to the same version afterwards. A run that records a version and no date is taken to
have had every row of its own version; so is one whose recorded date is not a date
(a NOTE says so). A run older than the `baseline` row predates the requirement
history: it gets one full re-walk item per stage and per diagnostic module instead.

  --write   create or refresh <job>/spec-drift.csv (existing dispositions kept)
  (default) check it: every pending item present, each disposition either
            `done: <path>[; <path>...]` (each path is a file inside the job root, a
            `#anchor`, `:line` or `:line-line` suffix and backticks aside) or
            `na: <reason>`

Exit 0 on PASS, 1 on FAIL.
"""
import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "stats-review" / "scripts"))
import jobfiles as jf  # noqa: E402

ACTIVE = {"added", "changed", "layout"}  # `process` rows change how a run executes, not what it must produce
DOWNSTREAM_SCOPES = {"stats-consistency-review", "stats-review-audit", "stats-synthetic-data"}  # their own gates
STAGES = ("document", "code-and-data", "statements", "challenge", "verdict")
OUT_HEADER = ["id", "version", "date", "kind", "scope", "requirement", "disposition"]


def vtuple(v):
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def intake_text(root):
    intake = root / "00_INTAKE.md"
    return jf.read_text(intake) if intake.exists() else ""


def run_version(root):
    return jf.suite_version(intake_text(root))


def run_started(root):
    """(date, as written) from the intake record: the date is None when the record
    gives none, or when what it gives is not a date."""
    return jf.intake_date(intake_text(root))


def parse_date(text):
    """A YYYY-MM-DD date, or None."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", (text or "").strip()):
        return None
    try:
        return dt.date.fromisoformat(text.strip())
    except ValueError:
        return None


def load_changes(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pending_items(changes, review_dir, version, run_date):
    baseline = [r for r in changes if r["kind"] == "baseline"]
    if version is None and baseline and run_date < dt.date.fromisoformat(baseline[0]["date"]):
        b = baseline[0]
        scopes = [f"stats-review:{s}" for s in STAGES]
        mods = review_dir / "modules"
        if mods.is_dir():
            scopes += [f"module:{p.name}" for p in sorted(mods.iterdir())
                       if (p / "SKILL.md").exists()]
        return [{"id": f"W-{s}", "version": b["version"], "date": b["date"],
                 "kind": "rewalk", "scope": s,
                 "requirement": f"Run predates the requirement history ({b['date']}): "
                                f"walk the current {s} instructions in full against the run."}
                for s in scopes]
    if version is not None and run_date is not None:
        keep = lambda r: (vtuple(r["version"]) > vtuple(version)
                          or (vtuple(r["version"]) == vtuple(version)
                              and dt.date.fromisoformat(r["date"]) >= run_date))
    elif version is not None:
        keep = lambda r: vtuple(r["version"]) > vtuple(version)
    else:
        keep = lambda r: dt.date.fromisoformat(r["date"]) >= run_date
    return [{k: r[k] for k in OUT_HEADER[:-1]}
            for r in changes
            if r["kind"] in ACTIVE and not r.get("removed")
            and r.get("scope", "").strip() not in DOWNSTREAM_SCOPES and keep(r)]


def read_worklist(path):
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        return {(r.get("id") or "").strip(): r for r in csv.DictReader(f)}


def check_disposition(root, d):
    d = (d or "").strip()
    if d.startswith("na:"):
        return None if d[3:].strip() else "na: needs a reason"
    if d.startswith("done:"):
        paths = [p.strip() for p in d[5:].split(";") if p.strip()]
        if not paths:
            return "done: needs at least one artifact path"
        missing = [p for p in paths if not Path(jf.job_path(str(root), p) or "").is_file()]
        return f"done: not a file in the job: {', '.join(missing)}" if missing else None
    return "blank" if not d else f"disposition must start 'done:' or 'na:', got '{d[:40]}'"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True, help="job root")
    ap.add_argument("--review-skill",
                    default=str(Path(__file__).resolve().parents[2] / "stats-review"),
                    help="path to the stats-review skill (holds spec-changes.csv)")
    ap.add_argument("--run-date", help="YYYY-MM-DD the run started (only when "
                    "00_INTAKE.md records no intake date)")
    ap.add_argument("--write", action="store_true", help="create/refresh spec-drift.csv")
    a = ap.parse_args()
    root, review_dir = Path(a.root), Path(a.review_skill)
    changes = load_changes(review_dir / "spec-changes.csv")

    version = run_version(root)
    run_date, written = run_started(root)
    if written and run_date is None:
        print(f"NOTE: 00_INTAKE.md gives the intake date as {written}, which is not a date; "
              "it is not used.")
    if run_date is None and a.run_date:
        run_date = parse_date(a.run_date)
        if run_date is None:
            print(f"FAIL: --run-date {a.run_date!r} is not a date (YYYY-MM-DD)")
            return 1
    if version is None and run_date is None:
        print("FAIL: 00_INTAKE.md records no 'Suite version:'; pass --run-date "
              "(the date the run's stages were executed, from its logs or CHANGELOG)")
        return 1
    basis = ", started ".join(x for x in (f"suite version {version}" if version else "",
                                          str(run_date) if run_date else "") if x)
    if version and run_date is None:
        print(f"NOTE: 00_INTAKE.md records no intake date; every {version} row is taken as "
              f"given to the run (pass --run-date if rows were added to {version} after it "
              "started).")
    items = pending_items(changes, review_dir, version, run_date)

    out = root / "spec-drift.csv"
    existing = read_worklist(out)
    if a.write:
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_HEADER)
            w.writeheader()
            for it in items:
                w.writerow({**it, "disposition": existing.get(it["id"], {}).get("disposition", "")})
        print(f"wrote {out.name}: {len(items)} pending item(s) against {basis}")
        return 0

    if not out.exists():
        print(f"FAIL: no spec-drift.csv ({len(items)} pending item(s) against {basis}); "
              f"run with --write, then dispose of every row")
        return 1
    fails = []
    for it in items:
        row = existing.get(it["id"])
        if row is None:
            fails.append(f"{it['id']} ({it['scope']}): missing from spec-drift.csv; re-run --write")
            continue
        err = check_disposition(root, row.get("disposition"))
        if err:
            fails.append(f"{it['id']} ({it['scope']}): {err} — {it['requirement'][:90]}")
    for f in fails:
        print(f"FAIL: {f}")
    print(f"{'FAIL' if fails else 'PASS'}: {len(items)} pending item(s) against {basis}, "
          f"{len(items) - len(fails)} disposed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
