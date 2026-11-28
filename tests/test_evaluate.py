"""Evaluation maths and the --runs option, with fake AI replies."""

import json
from pathlib import Path

from src import evaluate as ev
from src.verify import STATUS_FLAGGED, STATUS_UNSURE
from tests.conftest import FakeClient

ROOT = Path(__file__).resolve().parent.parent
KEY = json.loads((ROOT / "data" / "answer_key.json").read_text(encoding="utf-8"))["clauses"]

MINI_KEY = [
    {"clause_id": "R1", "section": "1.1", "page": 1, "quote": "alpha beta gamma delta epsilon zeta eta theta",
     "rule_id": "rule_a", "should_flag": True},
    {"clause_id": "R2", "section": "2.1", "page": 2, "quote": "risky two text here", "rule_id": "rule_b",
     "should_flag": True},
    {"clause_id": "R3", "section": "3.1", "page": 3, "quote": "risky three", "rule_id": "rule_c",
     "should_flag": True},
    {"clause_id": "F1", "section": "4.1", "page": 4, "quote": "fair one", "rule_id": None, "should_flag": False},
    {"clause_id": "F2", "section": "5.1", "page": 5, "quote": "fair two", "rule_id": None, "should_flag": False},
]


def f(section, rule_id, page, quote="q", status=STATUS_FLAGGED):
    return {"section": section, "rule_id": rule_id, "page": page, "quote": quote, "status": status}


def test_perfect_score():
    s = ev.score([f("1.1", "rule_a", 1), f("2.1", "rule_b", 2), f("3.1", "rule_c", 3)], MINI_KEY)
    assert (len(s["risky_found"]), s["risky_total"]) == (3, 3)
    assert (len(s["fair_flagged"]), s["fair_total"]) == (0, 2)
    assert s["wrong_rule"] == [] and s["other_flags"] == []
    assert s["section_correct"] == s["page_correct"] == s["matched_findings"] == 3


def test_mixed_score():
    findings = [
        f("1.1", "rule_a", 1),
        f("2.1", "rule_x", 2),                       # wrong rule -> R2 not found
        f("3.1", "rule_c", 9, status=STATUS_UNSURE),  # found, only unsure, wrong page
        f("4.1", "rule_a", 4),                       # fair clause wrongly flagged
        f("9.9", "rule_a", 7, quote="nothing like the key"),  # not in key
    ]
    s = ev.score(findings, MINI_KEY)
    assert s["risky_found"] == ["R1", "R3"]
    assert s["risky_found_unsure_only"] == ["R3"]
    assert s["risky_missed"] == ["R2"]
    assert s["wrong_rule"] == [{"clause_id": "R2", "section": "2.1", "expected_rule": "rule_b", "found_rule": "rule_x"}]
    assert s["fair_flagged"] == ["F1"]
    assert s["matched_findings"] == 4
    assert s["page_correct"] == 3
    assert s["section_correct"] == 4
    assert s["other_flags"] == [{"section": "9.9", "rule_id": "rule_a", "status": STATUS_FLAGGED}]


def test_match_by_quote_counts_against_section_accuracy():
    # Right clause by text, but labelled with the wrong section.
    s = ev.score([f("7.7", "rule_a", 1, quote="xx alpha beta gamma delta epsilon zeta eta theta yy")], MINI_KEY)
    assert s["risky_found"] == ["R1"]
    assert (s["section_correct"], s["matched_findings"]) == (0, 1)


def test_quotes_overlap():
    assert ev.quotes_overlap("a b c", "x a b c y")
    assert ev.quotes_overlap("one two three four five six seven eight nine", "zero one two three four five six seven eight")
    # Only 7 shared words in a row, and neither contains the other.
    assert not ev.quotes_overlap("one two three four five six seven nope", "zero one two three four five six seven x")
    assert not ev.quotes_overlap("", "anything")


def test_stability():
    a, b, c = f("1.1", "rule_a", 1), f("2.1", "rule_b", 2), f("3.1", "rule_c", 3)
    c_unsure = f("3.1", "rule_c", 3, status=STATUS_UNSURE)
    st = ev.stability([[a, b, c], [a, b, c_unsure], [a, c]])
    assert st["same_every_time"] == [("1.1", "rule_a", STATUS_FLAGGED)]
    assert (("2.1", "rule_b", STATUS_FLAGGED), 2) in st["varied"]
    assert (("3.1", "rule_c", STATUS_FLAGGED), 2) in st["varied"]
    assert (("3.1", "rule_c", STATUS_UNSURE), 1) in st["varied"]


def test_fake_reply_scores_on_real_answer_key(fake_findings):
    from src.classify import load_rules
    from src.extract import extract_clauses
    from src.verify import verify

    clauses = extract_clauses(ROOT / "data" / "sample_subcontract.pdf")
    accepted = verify(fake_findings, clauses, load_rules(ROOT / "data" / "rules.yaml")).accepted
    s = ev.score(accepted, KEY)
    assert sorted(s["risky_found"]) == ["C02", "C03", "C04", "C05", "C06", "C09"]
    assert s["risky_found_unsure_only"] == ["C05"]
    assert sorted(s["risky_missed"]) == ["C08", "C11"]
    assert s["fair_flagged"] == ["C12"]
    assert [w["clause_id"] for w in s["wrong_rule"]] == ["C11"]
    assert s["matched_findings"] == s["section_correct"] == s["page_correct"] == 8
    assert [o["section"] for o in s["other_flags"]] == ["15.2"]


def test_main_runs_three_times_and_reports_stability(tmp_path, capsys, fake_reply_text):
    data = json.loads(fake_reply_text)
    second = json.dumps({"findings": [x for x in data["findings"] if x["section"] != "C-2"]})
    client = FakeClient([fake_reply_text, second, fake_reply_text])
    assert ev.main(["--runs", "3"], client=client, output_dir=tmp_path) == 0
    assert len(client.calls) == 3
    out = capsys.readouterr().out
    assert "Run 3 of 3" in out
    assert "Risky clauses found:          6 / 8" in out
    assert "Fair clauses wrongly flagged: 1 / 4" in out
    assert "Stability across 3 runs" in out
    assert "C-2 short_claim_notice [flagged]  in 2 of 3 runs" in out
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert len(summary["runs"]) == 3
    rejected = json.loads((tmp_path / "run_1_rejected.json").read_text())
    assert len(rejected) == 4 and all(r["reason"] for r in rejected)


def test_main_without_key_fails_cleanly(tmp_path, capsys):
    assert ev.main([], output_dir=tmp_path) == 2
    assert "neither RISK_CHECKER_API_KEY nor ANTHROPIC_API_KEY is set" in capsys.readouterr().err
