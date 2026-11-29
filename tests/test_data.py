"""Checks on the M1 sample data: rules.yaml, the sample PDF and the answer key.

These tests read the generated files directly. They do not import the
generator, so they check the PDF independently of how it was made.
"""

import json
import re
from pathlib import Path

import pytest
import yaml
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "data" / "rules.yaml"
PDF_PATH = ROOT / "data" / "sample_subcontract.pdf"
DOCX_PATH = ROOT / "data" / "sample_subcontract.docx"
KEY_PATH = ROOT / "data" / "answer_key.json"

REQUIRED_RULE_FIELDS = {
    "id": str,
    "name": str,
    "plain_meaning": str,
    "why_it_hurts_the_sub": str,
    "default_severity": str,
    "signals": list,
    "fair_alternative": str,
    "fair_alternative_basis": str,
    "source_verified": bool,
    "verified_notes": str,
    "notes": str,
}
SEVERITIES = {"high", "medium", "low"}
NO_STATUTE_BASIS = "basis: general industry practice; no Nevada statute found"
RESIDENTIAL_ONLY_LABEL = "applies to residential construction only; sample project is commercial"
# Rules that cite no source because no Nevada statute was found.
RULES_WITHOUT_SOURCE = {
    "short_claim_notice", "change_order_only_signed", "termination_for_convenience", "broad_form_indemnity",
}
INDEMNITY_SOURCE_LABEL = "Industry practice; no Nevada statute found for commercial projects"
INDEMNITY_NRS_NOTE = "NRS 40.693 covers residential construction only; not a source for this commercial wording."
# Federal acquisition rules govern federal contracts only, not private Nevada subcontracts.
DISALLOWED_SOURCE_HOSTS = ("acquisition.gov", "ecfr.gov")
STATUTE_URL_PREFIX = "https://www.leg.state.nv.us/NRS/"
LEAD_LABEL = "lead only, not a source of law"
EXPECTED_FLAG = 8
EXPECTED_NO_FLAG = 4
REQUIRED_KEY_FIELDS = {"section", "page", "quote", "rule_id", "expected_severity", "should_flag"}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@pytest.fixture(scope="module")
def rules():
    with RULES_PATH.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict) and isinstance(data.get("rules"), list)
    return data["rules"]


@pytest.fixture(scope="module")
def key():
    with KEY_PATH.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def pdf_pages():
    reader = PdfReader(str(PDF_PATH))
    return [normalize(page.extract_text() or "") for page in reader.pages]


# ---------------------------------------------------------------- rules.yaml

def test_rules_yaml_loads_with_about_ten_rules(rules):
    assert 8 <= len(rules) <= 12


def test_every_rule_has_all_fields(rules):
    for rule in rules:
        for field, typ in REQUIRED_RULE_FIELDS.items():
            assert field in rule, f"rule {rule.get('id')} missing {field}"
            assert isinstance(rule[field], typ), f"rule {rule.get('id')} field {field} wrong type"
            if typ in (str, list):
                assert rule[field], f"rule {rule.get('id')} field {field} is empty"


def test_rule_ids_unique(rules):
    ids = [r["id"] for r in rules]
    assert len(ids) == len(set(ids))


def test_rule_severity_values(rules):
    for rule in rules:
        assert rule["default_severity"] in SEVERITIES, rule["id"]


# Only rules the project owner has signed off may be marked verified.
VERIFIED_RULES = {"no_damages_for_delay", "unconditional_lien_waiver_before_payment"}


def test_only_signed_off_rules_marked_verified(rules):
    for rule in rules:
        expected = rule["id"] in VERIFIED_RULES
        assert rule["source_verified"] is expected, rule["id"]


def _section_from_url(url):
    """'...#NRS108Sec2453' -> '108.2453'; '...#NRS040Sec693' -> '40.693'."""
    m = re.search(r"#NRS(\d+[A-Z]?)Sec(\d+)$", url)
    assert m, url
    return f"{m.group(1).lstrip('0')}.{m.group(2)}"


def test_verified_rules_cite_only_verified_sections(rules):
    # A verified rule may cite only sections named in its verified findings.
    for rule in rules:
        if not rule["source_verified"]:
            continue
        verified_text = rule["source_citation"] + " " + rule["verified_notes"]
        for url in [rule["source_url"]] + list(rule.get("additional_sources", [])):
            section = _section_from_url(url)
            assert f"NRS {section}" in verified_text, f"{rule['id']}: {section} not verified"


def test_lien_waiver_rule_does_not_cite_108_2453(rules):
    rule = {r["id"]: r for r in rules}["unconditional_lien_waiver_before_payment"]
    cited = [rule["source_url"]] + list(rule.get("additional_sources", []))
    assert not any("NRS108Sec2453" in url for url in cited)


def test_verified_rules_cite_a_statute(rules):
    for rule in rules:
        if rule["source_verified"]:
            assert rule["source_url"] is not None, rule["id"]
            assert rule["source_citation"], rule["id"]


def test_source_url_present_or_null_with_basis(rules):
    for rule in rules:
        assert "source_url" in rule, rule["id"]
        url = rule["source_url"]
        if url is None:
            assert NO_STATUTE_BASIS in rule["notes"], rule["id"]
            assert not rule.get("additional_sources"), rule["id"]
        else:
            assert isinstance(url, str) and url.startswith("https://"), rule["id"]
        for extra in rule.get("additional_sources", []):
            assert extra.startswith("https://"), rule["id"]


def test_source_url_is_nevada_statute_or_null(rules):
    for rule in rules:
        url = rule["source_url"]
        assert url is None or (
            isinstance(url, str) and url.startswith(STATUTE_URL_PREFIX)
        ), f"{rule['id']}: source_url must be a leg.state.nv.us statute or null, got {url!r}"
        for extra in rule.get("additional_sources", []):
            assert extra.startswith(STATUTE_URL_PREFIX), (
                f"{rule['id']}: additional source must be a leg.state.nv.us statute, got {extra!r}"
            )


def test_non_statute_links_in_notes_are_labelled_leads(rules):
    for rule in rules:
        links = re.findall(r"https?://\S+", rule["notes"])
        for link in links:
            if not link.startswith(STATUTE_URL_PREFIX):
                assert LEAD_LABEL in rule["notes"], f"{rule['id']}: unlabelled link {link}"
        non_statute = [l for l in links if not l.startswith(STATUTE_URL_PREFIX)]
        assert rule["notes"].count(LEAD_LABEL) >= len(non_statute), rule["id"]


def test_source_citation_matches_source_url(rules):
    for rule in rules:
        assert "source_citation" in rule, rule["id"]
        if rule["source_url"] is None:
            assert rule["source_citation"] is None, rule["id"]
        else:
            assert isinstance(rule["source_citation"], str), rule["id"]
            assert rule["source_citation"].startswith("NRS "), rule["id"]


def test_expected_citations(rules):
    by_id = {r["id"]: r for r in rules}
    expected = {
        "pay_if_paid": "NRS 624.628(3)(a)-(b)",
        "no_damages_for_delay": "NRS 624.628(3)(c)",
        "backcharge_without_notice": "NRS 624.624(3)",
        "venue_and_attorney_fees": "NRS 108.2453(2)(c)-(d)",
    }
    for rule_id, citation in expected.items():
        assert by_id[rule_id]["source_citation"] == citation, rule_id
    assert "624.624(2)(a)(1)" in by_id["retainage"]["source_citation"]
    assert "624.624(5)" in by_id["retainage"]["source_citation"]
    assert "108.2457(2)" in by_id["unconditional_lien_waiver_before_payment"]["source_citation"]
    assert "108.2457(5)(b)" in by_id["unconditional_lien_waiver_before_payment"]["source_citation"]


def test_nrs_624_609_not_cited(rules):
    for rule in rules:
        cited = [rule["source_url"] or ""] + list(rule.get("additional_sources", []))
        assert not any("NRS624Sec609" in url for url in cited), rule["id"]


def test_outdated_unreachable_header_removed():
    assert "could not be reached" not in RULES_PATH.read_text(encoding="utf-8")


def test_rules_without_nevada_statute_have_null_source(rules):
    by_id = {r["id"]: r for r in rules}
    for rule_id in RULES_WITHOUT_SOURCE:
        assert by_id[rule_id]["source_url"] is None, rule_id
        assert NO_STATUTE_BASIS in by_id[rule_id]["notes"], rule_id


def test_no_federal_acquisition_citations(rules):
    for rule in rules:
        cited = [rule["source_url"] or ""] + list(rule.get("additional_sources", []))
        text = " ".join(cited + [rule["notes"]])
        for host in DISALLOWED_SOURCE_HOSTS:
            assert host not in text, f"{rule['id']} cites {host}"


def test_indemnity_source_labelled_residential_only(rules):
    rule = {r["id"]: r for r in rules}["broad_form_indemnity"]
    if rule["source_url"] and "NRS-040" in rule["source_url"]:
        assert rule.get("source_scope") == RESIDENTIAL_ONLY_LABEL
        assert "residential construction only" in rule["notes"]
    assert "unconfirmed" in rule["notes"].lower()
    assert "checked by a person" in rule["notes"]


def test_indemnity_has_no_statute_source_and_nrs_40_693_only_in_notes(rules):
    rule = {r["id"]: r for r in rules}["broad_form_indemnity"]
    assert rule["source_url"] is None and rule["source_citation"] is None
    assert not rule.get("source_scope")
    assert rule["source_label"] == INDEMNITY_SOURCE_LABEL
    assert INDEMNITY_NRS_NOTE in normalize(rule["notes"])


def test_signals_are_nonempty_strings(rules):
    for rule in rules:
        assert all(isinstance(s, str) and s.strip() for s in rule["signals"]), rule["id"]


# ---------------------------------------------------------------- sample docs

def test_sample_files_exist():
    assert PDF_PATH.is_file()
    assert DOCX_PATH.is_file()


def test_pdf_is_10_to_15_pages(pdf_pages):
    assert 10 <= len(pdf_pages) <= 15


def test_pdf_has_real_page_numbers(pdf_pages):
    total = len(pdf_pages)
    for i, text in enumerate(pdf_pages, start=1):
        assert f"Page {i} of {total}" in text


def test_docx_contains_every_quote(key):
    from docx import Document

    doc = Document(str(DOCX_PATH))
    full = normalize(" ".join(p.text for p in doc.paragraphs))
    for clause in key["clauses"]:
        assert normalize(clause["quote"]) in full, clause["section"]


# ---------------------------------------------------------------- answer key

def test_answer_key_has_twelve_clauses_with_fields(key):
    assert len(key["clauses"]) == EXPECTED_FLAG + EXPECTED_NO_FLAG
    for clause in key["clauses"]:
        missing = REQUIRED_KEY_FIELDS - clause.keys()
        assert not missing, f"{clause.get('section')} missing {missing}"


def test_exactly_eight_flag_and_four_do_not_flag(key):
    flags = [c["should_flag"] for c in key["clauses"]]
    assert flags.count(True) == EXPECTED_FLAG
    assert flags.count(False) == EXPECTED_NO_FLAG


def test_decoys_are_in_key(key):
    by_section = {c["section"]: c for c in key["clauses"]}
    for section, phrase in (("3.5", "two (2) business days"), ("C-2", "forty-eight (48) hours'")):
        assert section in by_section, section
        assert by_section[section]["should_flag"] is False
        assert by_section[section]["rule_id"] is None
        assert phrase in by_section[section]["quote"]


def test_do_not_flag_clauses_have_null_rule(key):
    for clause in key["clauses"]:
        if clause["should_flag"]:
            assert clause["rule_id"] is not None
            assert clause["expected_severity"] in SEVERITIES
        else:
            assert clause["rule_id"] is None
            assert clause["expected_severity"] is None


def test_flagged_clauses_use_different_rules(key):
    ids = [c["rule_id"] for c in key["clauses"] if c["should_flag"]]
    assert len(ids) == len(set(ids)) == EXPECTED_FLAG


def test_every_key_rule_id_exists_in_rules(key, rules):
    rule_ids = {r["id"] for r in rules}
    for clause in key["clauses"]:
        if clause["rule_id"] is not None:
            assert clause["rule_id"] in rule_ids, clause["rule_id"]


def test_quote_appears_on_stated_page(key, pdf_pages):
    for clause in key["clauses"]:
        page = clause["page"]
        assert 1 <= page <= len(pdf_pages), clause["section"]
        quote = normalize(clause["quote"])
        assert quote in pdf_pages[page - 1], (
            f"Section {clause['section']}: quote not found on page {page}"
        )


def test_quote_appears_on_only_one_page(key, pdf_pages):
    for clause in key["clauses"]:
        quote = normalize(clause["quote"])
        hits = [i + 1 for i, text in enumerate(pdf_pages) if quote in text]
        assert hits == [clause["page"]], f"Section {clause['section']}: found on {hits}"


def test_section_number_on_stated_page(key, pdf_pages):
    for clause in key["clauses"]:
        pattern = re.escape(clause["section"]) + r"[ .]"
        assert re.search(pattern, pdf_pages[clause["page"] - 1]), clause["section"]
