"""Step 4: run the clause finder on the sample PDF and score it.

    python -m src.evaluate            # one run
    python -m src.evaluate --runs 3   # three full runs + which findings were stable

This calls the real Claude API (one call per run) and needs RISK_CHECKER_API_KEY
(or, if that is not set, ANTHROPIC_API_KEY).
Unit tests never call it; they pass a fake client to `main`.

Scores, against data/answer_key.json:
  - risky clauses found (out of 8): a risky clause counts as found when an
    accepted finding (flagged or unsure) points at it with the right rule_id
  - fair clauses wrongly flagged (out of 4): any accepted finding on them
  - wrong rule matches: accepted findings on a risky clause with another rule_id
  - section accuracy and page accuracy, over findings matched to a key clause
  - other flags: accepted findings on clauses the answer key does not cover;
    the key does not say whether these are right or wrong

A finding is matched to a key clause when it has the same section, or when its
quote overlaps the key quote (one contains the other, or they share at least
OVERLAP_WORDS words in a row).

Files written to output/ (git-ignored): per-run findings, the log of rejected
findings with reasons, the raw AI reply, and a summary.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from src.classify import ClassifyError, classify, load_rules
from src.extract import extract_clauses, normalize
from src.verify import STATUS_UNSURE, verify

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "data" / "sample_subcontract.pdf"
RULES_PATH = ROOT / "data" / "rules.yaml"
KEY_PATH = ROOT / "data" / "answer_key.json"
OUTPUT_DIR = ROOT / "output"
OVERLAP_WORDS = 8


# ------------------------------------------------------------------ scoring

def quotes_overlap(a: str, b: str, min_words: int = OVERLAP_WORDS) -> bool:
    a, b = normalize(a), normalize(b)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    words = a.split()
    if len(words) < min_words:
        return False
    b_padded = f" {b} "
    return any(
        f" {' '.join(words[i:i + min_words])} " in b_padded
        for i in range(len(words) - min_words + 1)
    )


def match_key_clause(finding: dict, key_clauses: list[dict]) -> dict | None:
    for kc in key_clauses:
        if finding["section"] == kc["section"]:
            return kc
    for kc in key_clauses:
        if quotes_overlap(finding["quote"], kc["quote"]):
            return kc
    return None


def score(findings: list[dict], key_clauses: list[dict]) -> dict:
    """Compare accepted findings with the answer key. Pure function."""
    risky = [k for k in key_clauses if k["should_flag"]]
    fair = [k for k in key_clauses if not k["should_flag"]]

    matches: dict[str, list[dict]] = {k["clause_id"]: [] for k in key_clauses}
    other_flags: list[dict] = []
    section_ok = page_ok = matched = 0
    for f in findings:
        kc = match_key_clause(f, key_clauses)
        if kc is None:
            other_flags.append(f)
            continue
        matches[kc["clause_id"]].append(f)
        matched += 1
        section_ok += f["section"] == kc["section"]
        page_ok += f["page"] == kc["page"]

    found, found_unsure_only, missed, wrong_rule = [], [], [], []
    for kc in risky:
        fs = matches[kc["clause_id"]]
        right = [f for f in fs if f["rule_id"] == kc["rule_id"]]
        for f in fs:
            if f["rule_id"] != kc["rule_id"]:
                wrong_rule.append({
                    "clause_id": kc["clause_id"], "section": kc["section"],
                    "expected_rule": kc["rule_id"], "found_rule": f["rule_id"],
                })
        if right:
            found.append(kc["clause_id"])
            if all(f["status"] == STATUS_UNSURE for f in right):
                found_unsure_only.append(kc["clause_id"])
        else:
            missed.append(kc["clause_id"])

    fair_flagged = [kc["clause_id"] for kc in fair if matches[kc["clause_id"]]]
    fair_unsure_only = [
        kc["clause_id"] for kc in fair
        if matches[kc["clause_id"]] and all(f["status"] == STATUS_UNSURE for f in matches[kc["clause_id"]])
    ]
    return {
        "risky_total": len(risky),
        "risky_found": found,
        "risky_found_unsure_only": found_unsure_only,
        "risky_missed": missed,
        "fair_total": len(fair),
        "fair_flagged": fair_flagged,
        "fair_flagged_unsure_only": fair_unsure_only,
        "wrong_rule": wrong_rule,
        "matched_findings": matched,
        "section_correct": section_ok,
        "page_correct": page_ok,
        "other_flags": [{"section": f["section"], "rule_id": f["rule_id"], "status": f["status"]}
                        for f in other_flags],
    }


def finding_key(f: dict) -> tuple[str, str, str]:
    return (f["section"], f["rule_id"], f["status"])


def stability(runs: list[list[dict]]) -> dict:
    """Which (section, rule_id, status) findings appeared in every run."""
    counts: Counter[tuple] = Counter()
    for findings in runs:
        counts.update({finding_key(f) for f in findings})
    n = len(runs)
    same = sorted(k for k, c in counts.items() if c == n)
    varied = sorted((k, c) for k, c in counts.items() if c < n)
    return {"runs": n, "same_every_time": same, "varied": varied}


# ------------------------------------------------------------------ pipeline

def run_once(client=None, model: str | None = None, pdf_path=PDF_PATH, rules_path=RULES_PATH) -> dict:
    clauses = extract_clauses(pdf_path)
    rules = load_rules(rules_path)
    ai = classify([c.to_dict() for c in clauses], rules, client=client, model=model)
    checked = verify(ai.findings, clauses, rules)
    return {
        "meta": {
            "model_requested": ai.model_requested,
            "model_served": ai.model_served,
            "temperature": ai.temperature,
            "stop_reason": ai.stop_reason,
            "usage": ai.usage,
            "clauses_sent": len(clauses),
            "ai_findings": len(ai.findings),
        },
        "accepted": checked.accepted,
        "rejected": checked.rejected,
        "raw_ai_reply": ai.raw_text,
    }


def _ids(ids: list[str], key_by_id: dict) -> str:
    return ", ".join(f"{i} (sec {key_by_id[i]['section']})" for i in ids) or "none"


def format_report(run_no: int, total_runs: int, run: dict, s: dict, key_by_id: dict) -> str:
    m = run["meta"]
    lines = [
        f"Run {run_no} of {total_runs}  model: {m['model_served'] or m['model_requested']}"
        f"  temperature: {m['temperature']}",
        f"  AI findings: {m['ai_findings']}  accepted: {len(run['accepted'])}"
        f"  rejected by verify: {len(run['rejected'])}",
        f"  Risky clauses found:          {len(s['risky_found'])} / {s['risky_total']}"
        + (f"  ({len(s['risky_found_unsure_only'])} only as 'unsure')" if s["risky_found_unsure_only"] else ""),
        f"    missed: {_ids(s['risky_missed'], key_by_id)}",
        f"  Fair clauses wrongly flagged: {len(s['fair_flagged'])} / {s['fair_total']}"
        + (f"  ({len(s['fair_flagged_unsure_only'])} only as 'unsure')" if s["fair_flagged_unsure_only"] else ""),
        f"    which: {_ids(s['fair_flagged'], key_by_id)}",
        f"  Wrong rule matches:           {len(s['wrong_rule'])}",
    ]
    for w in s["wrong_rule"]:
        lines.append(f"    {w['clause_id']} sec {w['section']}: expected {w['expected_rule']}, got {w['found_rule']}")
    lines += [
        f"  Section accuracy:             {s['section_correct']} / {s['matched_findings']} matched findings",
        f"  Page accuracy:                {s['page_correct']} / {s['matched_findings']} matched findings",
        f"  Other flags (not in key):     {len(s['other_flags'])}",
    ]
    for o in s["other_flags"]:
        lines.append(f"    sec {o['section']}: {o['rule_id']} [{o['status']}]")
    for r in run["rejected"]:
        f = r["finding"]
        lines.append(f"  Rejected: sec {f.get('section')!s} {f.get('rule_id')!s}: {r['reason']}")
    return "\n".join(lines)


def format_stability(st: dict) -> str:
    lines = [f"Stability across {st['runs']} runs (section, rule, status)",
             f"  Same in every run: {len(st['same_every_time'])}"]
    lines += [f"    {sec} {rule} [{status}]" for sec, rule, status in st["same_every_time"]]
    lines.append(f"  Not the same every run: {len(st['varied'])}")
    lines += [f"    {sec} {rule} [{status}]  in {c} of {st['runs']} runs" for (sec, rule, status), c in st["varied"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None, client=None, output_dir: Path = OUTPUT_DIR) -> int:
    parser = argparse.ArgumentParser(description="Run the clause finder and score it against the answer key.")
    parser.add_argument("--runs", type=int, default=1, help="number of full runs (default 1)")
    parser.add_argument("--model", default=None, help="override CLAUDE_MODEL")
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    with open(KEY_PATH, encoding="utf-8") as f:
        key_clauses = json.load(f)["clauses"]
    key_by_id = {k["clause_id"]: k for k in key_clauses}
    output_dir.mkdir(parents=True, exist_ok=True)

    all_findings, summaries = [], []
    for i in range(1, args.runs + 1):
        try:
            run = run_once(client=client, model=args.model)
        except ClassifyError as exc:
            print(f"Run {i} failed: {exc}", file=sys.stderr)
            return 2
        s = score(run["accepted"], key_clauses)
        print(format_report(i, args.runs, run, s, key_by_id))
        print()
        (output_dir / f"run_{i}_findings.json").write_text(json.dumps(run["accepted"], indent=2))
        (output_dir / f"run_{i}_rejected.json").write_text(json.dumps(run["rejected"], indent=2))
        (output_dir / f"run_{i}_raw_ai_reply.json").write_text(run["raw_ai_reply"])
        all_findings.append(run["accepted"])
        summaries.append({"run": i, "meta": run["meta"], "score": s})

    summary: dict = {"runs": summaries}
    if args.runs > 1:
        st = stability(all_findings)
        print(format_stability(st))
        summary["stability"] = {
            "same_every_time": [list(k) for k in st["same_every_time"]],
            "varied": [{"finding": list(k), "runs_seen": c} for k, c in st["varied"]],
        }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nDetails written to {output_dir.relative_to(ROOT) if output_dir.is_relative_to(ROOT) else output_dir}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
