"""Step 3 (no AI): check every AI finding against the contract and the rules.

A finding is rejected (and logged with the reason) when:
  - its section is not a section the splitter found,
  - its rule_id is not in rules.yaml,
  - its quote is shorter than MIN_QUOTE_WORDS words, or
  - its quote does not appear word for word in that section's text
    (whitespace and curly/straight quote marks are ignored; nothing else is),
  - it repeats a section + rule pair already accepted.

For accepted findings:
  - severity is copied from rules.yaml (default_severity); anything the AI
    said about severity is ignored,
  - page is worked out from where the quote sits in the PDF, not from the AI,
  - confidence "low" (or a missing/unknown confidence) gives the status
    "unsure: have a person check"; "high" and "medium" give "flagged".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.extract import Clause, normalize

MIN_QUOTE_WORDS = 3
STATUS_FLAGGED = "flagged"
STATUS_UNSURE = "unsure: have a person check"
CONFIDENT = {"high", "medium"}


@dataclass
class VerifyResult:
    accepted: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)  # {"finding": ..., "reason": ...}


def verify(findings: list[dict], clauses: list[Clause], rules: list[dict]) -> VerifyResult:
    by_section = {c.section: c for c in clauses}
    rules_by_id = {r["id"]: r for r in rules}
    result = VerifyResult()
    seen: set[tuple[str, str]] = set()

    def reject(finding: dict, reason: str) -> None:
        result.rejected.append({"finding": finding, "reason": reason})

    for finding in findings:
        if not isinstance(finding, dict):
            reject({"raw": finding}, "finding is not a JSON object")
            continue
        section = str(finding.get("section", "")).strip()
        rule_id = str(finding.get("rule_id", "")).strip()
        quote = normalize(str(finding.get("quote", "")))

        clause = by_section.get(section)
        if clause is None:
            reject(finding, f"section {section!r} is not a section of this contract")
            continue
        rule = rules_by_id.get(rule_id)
        if rule is None:
            reject(finding, f"rule_id {rule_id!r} is not in rules.yaml")
            continue
        if len(quote.split()) < MIN_QUOTE_WORDS:
            reject(finding, f"quote has fewer than {MIN_QUOTE_WORDS} words")
            continue
        offset = clause.text.find(quote)
        if offset < 0:
            reject(finding, f"quote does not appear word for word in section {section}")
            continue
        if (section, rule_id) in seen:
            reject(finding, f"duplicate of an accepted finding for section {section} and rule {rule_id}")
            continue
        seen.add((section, rule_id))

        confidence = str(finding.get("confidence", "")).strip().lower()
        result.accepted.append({
            "section": section,
            "section_heading": clause.heading,
            "page": clause.page_at(offset),
            "rule_id": rule_id,
            "rule_name": rule.get("name"),
            "severity": rule["default_severity"],
            "quote": clause.text[offset:offset + len(quote)],
            "reason": str(finding.get("reason", "")).strip(),
            "confidence": confidence or None,
            "status": STATUS_FLAGGED if confidence in CONFIDENT else STATUS_UNSURE,
        })
    return result
