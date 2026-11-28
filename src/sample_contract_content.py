"""Content of the invented sample framing subcontract.

Everything here is fictional and written from scratch for software testing.
It is not based on, and does not copy, any real contract or form.

The document is a list of "blocks". Each block is a dict with a "kind":

    title      big centered title
    subtitle   smaller centered line
    banner     boxed warning line
    para       ordinary paragraph
    article    article heading, e.g. "ARTICLE 5 - PAYMENT"
    section    numbered section: number, heading, text (list of paragraphs)
    bullets    bulleted list
    table      simple table: header row + rows
    pagebreak  force a new page
    signature  signature block

A section (or a labelled paragraph with "number" and "heading") may carry
"plant": a dict describing a clause planted for the answer key (rule id or
None for a clause that must not be flagged, severity, should_flag, the exact
quote, which must appear verbatim in the text, and an optional comment).

Do-not-flag clauses are of two kinds: FAIR clauses on the same topic as a
rule, and DECOYS that share signal words with a rule (for example a short
"48 hours" deadline) but are not risky.
"""

GC = "Example General Contractor LLC"
SUB = "Sample Framing Co."
OWNER = "Placeholder Development Owner LLC"
PROJECT = "Sample Commons Office Building"

BANNER = (
    "FICTIONAL SAMPLE FOR SOFTWARE TESTING ONLY. All companies, people, "
    "places and terms are invented. This is not a real contract and not legal advice."
)

# ---------------------------------------------------------------------------
# Planted clauses: exact quotes (kept here so the builder can check them)
# ---------------------------------------------------------------------------

Q_PAY_IF_PAID = (
    "Receipt of payment by Contractor from Owner for the Subcontract Work is a "
    "condition precedent to any obligation of Contractor to pay Subcontractor, and "
    "Subcontractor expressly assumes the risk that Owner may never pay."
)
Q_RETAINAGE = (
    "Contractor will withhold retainage of ten percent (10%) from each progress "
    "payment, and all retainage will be held until sixty (60) days after final "
    "completion and acceptance of the entire Project by Owner, regardless of when "
    "the Subcontract Work is finished."
)
Q_LIEN_WAIVER = (
    "As a condition of receiving each progress payment, Subcontractor shall deliver "
    "to Contractor an unconditional waiver and release of all lien and payment bond "
    "rights through the end of the billing period, signed before that payment is made."
)
Q_BACKCHARGE = (
    "Contractor may, without prior notice to Subcontractor, perform any such work it "
    "deems necessary and deduct the cost of that work, plus a fifteen percent (15%) "
    "administrative fee, from any amount due to Subcontractor."
)
Q_NO_DAMAGES_DELAY = (
    "Subcontractor's sole and exclusive remedy for any delay, hindrance, disruption "
    "or acceleration, whatever the cause, shall be an extension of time, and "
    "Subcontractor waives any right to recover money damages for delay."
)
Q_FAIR_CHANGE_PAYMENT = (
    "If Contractor directs Subcontractor in writing to perform changed work before a "
    "Change Order is signed, Contractor shall pay Subcontractor for that work at the "
    "reasonable cost of labor, materials and equipment plus ten percent (10%) for "
    "overhead and profit, and any disagreement about price shall not delay payment "
    "of the undisputed amount."
)
Q_SHORT_NOTICE = (
    "Any claim for additional compensation or time must be submitted to Contractor "
    "in writing within forty-eight (48) hours after the event giving rise to the "
    "claim first occurs, and any claim not submitted within that time is waived."
)
Q_INDEMNITY = (
    "Subcontractor shall defend, indemnify and hold harmless Contractor, Owner and "
    "their officers, employees and agents from any and all claims, damages, losses "
    "and expenses arising out of or relating to the Project, including claims caused "
    "in whole or in part by the negligence of Contractor or Owner."
)
Q_FAIR_CURE_NOTICE = (
    "Before terminating this Subcontract for default, Contractor shall give "
    "Subcontractor written notice describing the default and allowing Subcontractor "
    "seven (7) days after receipt of the notice to begin curing it and to diligently "
    "continue the cure to completion."
)
Q_DECOY_DELIVERY_REPORT = (
    "Subcontractor shall receive, inspect, unload, store and protect those materials "
    "and shall report any shortage or damage to Contractor in writing within two (2) "
    "business days after delivery."
)
Q_DECOY_SATURDAY_NOTICE = (
    "Saturday work requires at least forty-eight (48) hours' advance request to "
    "Contractor's superintendent so that site access can be arranged."
)
Q_VENUE_FEES = (
    "Any lawsuit arising out of this Subcontract shall be filed only in the state "
    "courts located in Travis County, Texas, and Subcontractor shall pay all of "
    "Contractor's attorney's fees and costs in any dispute, regardless of which "
    "party prevails."
)


def plant(rule_id, severity, should_flag, quote, comment=None):
    out = {
        "rule_id": rule_id,
        "expected_severity": severity,
        "should_flag": should_flag,
        "quote": quote,
    }
    if comment:
        out["comment"] = comment
    return out


BLOCKS = [
    {"kind": "banner", "text": BANNER},
    {"kind": "title", "text": "FRAMING SUBCONTRACT AGREEMENT"},
    {"kind": "subtitle", "text": "Subcontract No. SAMPLE-2026-014"},
    {"kind": "subtitle", "text": f"Project: {PROJECT}, 300 Fictional Parkway, Las Vegas, Nevada"},
    {
        "kind": "para",
        "text": (
            f"This Framing Subcontract Agreement (this \"Subcontract\") is made as of "
            f"March 2, 2026 (the \"Effective Date\") between {GC}, a fictional Texas "
            f"limited liability company with its principal office at 100 Sample Plaza, "
            f"Austin, Texas and a branch office at 110 Sample Plaza, Las Vegas, Nevada "
            f"(\"Contractor\"), and {SUB}, a fictional Nevada corporation with its office "
            f"at 200 Example Lane, Henderson, Nevada (\"Subcontractor\"). Contractor and "
            f"Subcontractor are each a \"Party\" and together the \"Parties\"."
        ),
    },
    {"kind": "article", "text": "RECITALS"},
    {
        "kind": "para",
        "text": (
            f"A. {OWNER} (\"Owner\") has hired Contractor under a separate prime contract "
            f"(the \"Prime Contract\") to build the {PROJECT}, a three-story commercial "
            f"office building with a surface parking lot, at 300 Fictional Parkway, Las "
            f"Vegas, Nevada (the \"Project\")."
        ),
    },
    {
        "kind": "para",
        "text": (
            "B. Contractor wishes to hire Subcontractor to perform the rough framing and "
            "related carpentry for the Project, and Subcontractor is willing to perform "
            "that work on the terms of this Subcontract."
        ),
    },
    {
        "kind": "para",
        "text": (
            "C. Subcontractor states that it holds a Nevada contractor's license in good "
            "standing that covers the Subcontract Work (fictional license number "
            "SAMPLE-0000), and that it has the experience, personnel and equipment needed "
            "to perform the Subcontract Work."
        ),
    },
    {
        "kind": "para",
        "text": "NOW, THEREFORE, in exchange for the promises in this Subcontract, the Parties agree as follows.",
    },
    # ------------------------------------------------------------------ ART 1
    {"kind": "article", "text": "ARTICLE 1 - DEFINITIONS"},
    {
        "kind": "section", "number": "1.1", "heading": "Contract Documents",
        "text": [
            "\"Contract Documents\" means this Subcontract, its Exhibits, the drawings and "
            "specifications listed in Exhibit A, and any Change Orders issued after the "
            "Effective Date."
        ],
    },
    {
        "kind": "section", "number": "1.2", "heading": "Subcontract Work",
        "text": [
            "\"Subcontract Work\" means all labor, supervision, materials, tools, equipment, "
            "transportation and services required to complete the framing scope described "
            "in Article 3 and Exhibit A, including work that is reasonably inferable from the "
            "Contract Documents as necessary to produce the intended result."
        ],
    },
    {
        "kind": "section", "number": "1.3", "heading": "Change Order",
        "text": [
            "\"Change Order\" means a written document signed by both Parties after the "
            "Effective Date that changes the Subcontract Work, the Subcontract Price or the "
            "Subcontract Time."
        ],
    },
    {
        "kind": "section", "number": "1.4", "heading": "Subcontract Time",
        "text": [
            "\"Subcontract Time\" means the dates and durations for the Subcontract Work "
            "shown in Exhibit C, as those dates may be adjusted under this Subcontract."
        ],
    },
    {
        "kind": "section", "number": "1.5", "heading": "Substantial Completion",
        "text": [
            "\"Substantial Completion\" of the Subcontract Work means the stage at which the "
            "framing is complete enough, in accordance with the Contract Documents, that the "
            "following trades can proceed without interference, subject only to minor punch "
            "list items."
        ],
    },
    {
        "kind": "section", "number": "1.6", "heading": "Retainage",
        "text": [
            "\"Retainage\" means the portion of each progress payment that Contractor holds "
            "back and pays at a later time, as described in Article 5."
        ],
    },
    {
        "kind": "section", "number": "1.7", "heading": "Days",
        "text": [
            "Unless this Subcontract says otherwise, \"days\" means calendar days, and a "
            "deadline that falls on a Saturday, Sunday or legal holiday in Nevada moves to "
            "the next business day."
        ],
    },
    # ------------------------------------------------------------------ ART 2
    {"kind": "article", "text": "ARTICLE 2 - CONTRACT DOCUMENTS"},
    {
        "kind": "section", "number": "2.1", "heading": "Documents Forming the Subcontract",
        "text": [
            "The Contract Documents form the entire agreement between the Parties for the "
            "Subcontract Work. The Exhibits attached to this Subcontract are: Exhibit A "
            "(Scope of Work and Drawing List), Exhibit B (Schedule of Values), Exhibit C "
            "(Project Schedule Milestones) and Exhibit D (Insurance Requirements)."
        ],
    },
    {
        "kind": "section", "number": "2.2", "heading": "Order of Precedence",
        "text": [
            "If the Contract Documents conflict, the following order applies, with the first "
            "listed controlling: (a) Change Orders, latest first; (b) this Subcontract "
            "without its Exhibits; (c) Exhibit A; (d) the specifications; (e) the drawings; "
            "and (f) the remaining Exhibits. Larger-scale drawings control over smaller-scale "
            "drawings, and written dimensions control over scaled dimensions."
        ],
    },
    {
        "kind": "section", "number": "2.3", "heading": "Review of Documents",
        "text": [
            "Subcontractor has reviewed the Contract Documents and visited the Project site "
            "before signing this Subcontract. If Subcontractor finds an error, omission or "
            "inconsistency in the Contract Documents, it shall report it in writing to "
            "Contractor promptly and before performing the affected work. Subcontractor is "
            "not responsible for design errors that a reasonably careful framing contractor "
            "would not have discovered."
        ],
    },
    {
        "kind": "section", "number": "2.4", "heading": "Copies of Prime Contract Provisions",
        "text": [
            "Contractor has given Subcontractor copies of the general and supplementary "
            "conditions of the Prime Contract that relate to the Subcontract Work. Contractor "
            "will provide other parts of the Prime Contract, other than pricing information, "
            "on reasonable request."
        ],
    },
    # ------------------------------------------------------------------ ART 3
    {"kind": "article", "text": "ARTICLE 3 - SCOPE OF WORK"},
    {
        "kind": "section", "number": "3.1", "heading": "General Scope",
        "text": [
            "Subcontractor shall furnish all labor, supervision, materials, tools, equipment "
            "and services necessary to perform the rough framing, wood and light-gauge metal "
            "stud wall framing, floor and roof framing, sheathing, blocking and backing, and "
            "installation of hardware connectors for the Project, all as described in "
            "Exhibit A and the Contract Documents."
        ],
    },
    {
        "kind": "section", "number": "3.2", "heading": "Included Items",
        "text": [
            "Without limiting Section 3.1, the Subcontract Work includes the items listed "
            "below:"
        ],
    },
    {
        "kind": "bullets",
        "items": [
            "Layout of all framed walls from control lines and benchmarks provided by Contractor.",
            "Installation of sill plates, anchor bolts supplied by others, and sill gaskets.",
            "Exterior and interior bearing and non-bearing wall framing, including headers, "
            "posts, king and jack studs, and fire blocking.",
            "Floor framing for the second and third floors using engineered joists, rim board "
            "and subfloor sheathing glued and fastened per the drawings.",
            "Roof framing using pre-manufactured trusses, including setting, bracing and "
            "permanent truss bracing per the truss manufacturer's layout.",
            "Structural wall and roof sheathing and nailing per the shear wall schedule.",
            "Installation of all structural hold-downs, straps, hangers and connectors.",
            "Wood blocking and backing for cabinets, toilet accessories, handrails and "
            "wall-mounted equipment as shown on the drawings.",
            "Temporary bracing of framed elements until permanently braced.",
            "Daily cleanup of framing debris to the dumpsters provided by Contractor.",
        ],
    },
    {
        "kind": "section", "number": "3.3", "heading": "Excluded Items",
        "text": ["The Subcontract Work does not include the following items, which are by others:"],
    },
    {
        "kind": "bullets",
        "items": [
            "Concrete foundations, slabs, embedded anchor bolts and their layout.",
            "Structural steel, steel moment frames and steel stairs.",
            "Finish carpentry, doors, frames, hardware and millwork.",
            "Roofing, waterproofing, building wrap and flashing.",
            "Insulation, drywall and acoustical ceilings.",
            "Design of trusses (the truss supplier is responsible for truss design).",
            "Engineering, permits other than Subcontractor's own business licenses, and "
            "special inspections.",
        ],
    },
    {
        "kind": "section", "number": "3.4", "heading": "Field Measurements",
        "text": [
            "Subcontractor shall verify field dimensions and conditions before starting each "
            "area of work and shall report to Contractor any condition that prevents proper "
            "installation. Starting work in an area means Subcontractor accepts the "
            "underlying surfaces as suitable for its work, except for hidden defects that "
            "could not reasonably be seen."
        ],
    },
    {
        "kind": "section", "number": "3.5", "heading": "Materials Furnished by Others",
        "text": [
            "Contractor will furnish the pre-manufactured roof trusses and the engineered "
            "floor joists, delivered to the site. " + Q_DECOY_DELIVERY_REPORT
        ],
        "plant": plant(
            None, None, False, Q_DECOY_DELIVERY_REPORT,
            comment=("Decoy: a short deadline to report shortages or damage in deliveries "
                     "furnished by Contractor. It is a routine receiving check, not a "
                     "deadline that waives Subcontractor's claims for money or time."),
        ),
    },
    # ------------------------------------------------------------------ ART 4
    {"kind": "article", "text": "ARTICLE 4 - SUBCONTRACT PRICE"},
    {
        "kind": "section", "number": "4.1", "heading": "Subcontract Price",
        "text": [
            "Contractor shall pay Subcontractor for the complete performance of the "
            "Subcontract Work the fixed sum of One Million Two Hundred Eighty-Four Thousand "
            "Five Hundred Dollars ($1,284,500.00) (the \"Subcontract Price\"), subject to "
            "additions and deductions by Change Order."
        ],
    },
    {
        "kind": "section", "number": "4.2", "heading": "Schedule of Values",
        "text": [
            "The Subcontract Price is broken down in the Schedule of Values in Exhibit B. "
            "The Schedule of Values is used to measure progress for payment purposes and may "
            "be revised only with Contractor's written approval."
        ],
    },
    {
        "kind": "section", "number": "4.3", "heading": "Taxes",
        "text": [
            "The Subcontract Price includes all sales, use and similar taxes on materials "
            "and equipment furnished by Subcontractor, and all payroll taxes and benefits for "
            "Subcontractor's workers, in effect on the Effective Date."
        ],
    },
    # ------------------------------------------------------------------ ART 5
    {"kind": "article", "text": "ARTICLE 5 - PAYMENT"},
    {
        "kind": "section", "number": "5.1", "heading": "Applications for Payment",
        "text": [
            "On or before the twentieth (20th) day of each month, Subcontractor shall submit "
            "to Contractor an application for payment for Subcontract Work performed through "
            "the end of that month, using the line items in the Schedule of Values. Each "
            "application shall include the percentage complete for each line item, the "
            "value of approved Change Orders, and any supporting information Contractor "
            "reasonably requests, such as certified payroll where required."
        ],
    },
    {
        "kind": "section", "number": "5.2", "heading": "Review of Applications",
        "text": [
            "Contractor will review each application and will include the amount it "
            "approves in Contractor's own application to Owner for the same period. If "
            "Contractor approves less than the amount requested, Contractor will tell "
            "Subcontractor which line items were reduced."
        ],
    },
    {
        "kind": "section", "number": "5.3", "heading": "Time of Payment",
        "text": [
            "Contractor shall pay Subcontractor the approved amount of each application, "
            "less retainage, within seven (7) days after Contractor receives payment from "
            "Owner for that work. " + Q_PAY_IF_PAID
        ],
        "plant": plant("pay_if_paid", "high", True, Q_PAY_IF_PAID),
    },
    {
        "kind": "section", "number": "5.4", "heading": "Payment of Suppliers and Lower Tiers",
        "text": [
            "Subcontractor shall promptly pay its workers, suppliers and lower-tier "
            "subcontractors for labor and materials furnished for the Subcontract Work. On "
            "request, Subcontractor shall give Contractor a list of its suppliers and "
            "lower-tier subcontractors with the amounts paid to each."
        ],
    },
    {
        "kind": "section", "number": "5.5", "heading": "Retainage",
        "text": [
            Q_RETAINAGE + " Retainage does not earn interest for the benefit of "
            "Subcontractor unless the law requires otherwise."
        ],
        "plant": plant("retainage", "medium", True, Q_RETAINAGE),
    },
    {
        "kind": "section", "number": "5.6", "heading": "Final Payment",
        "text": [
            "After completing the Subcontract Work, including all punch list items, "
            "Subcontractor shall submit a final application for payment together with: (a) "
            "any warranties required by the Contract Documents; (b) a marked set of drawings "
            "showing field changes to framing; and (c) evidence reasonably satisfactory to "
            "Contractor that Subcontractor's workers, suppliers and lower-tier "
            "subcontractors have been paid. Final payment is subject to Sections 5.3 and 5.5."
        ],
    },
    {
        "kind": "section", "number": "5.7", "heading": "Lien Waivers",
        "text": [
            Q_LIEN_WAIVER + " Subcontractor shall also obtain matching waivers from each "
            "of its lower-tier subcontractors and suppliers whose invoices exceed five "
            "thousand dollars ($5,000)."
        ],
        "plant": plant("unconditional_lien_waiver_before_payment", "high", True, Q_LIEN_WAIVER),
    },
    {
        "kind": "section", "number": "5.8", "heading": "Payment Not Acceptance",
        "text": [
            "No payment, including final payment, means that Contractor has accepted "
            "defective or nonconforming work, and no payment waives any warranty."
        ],
    },
    # ------------------------------------------------------------------ ART 6
    {"kind": "article", "text": "ARTICLE 6 - SUBCONTRACTOR'S GENERAL OBLIGATIONS"},
    {
        "kind": "section", "number": "6.1", "heading": "Supervision",
        "text": [
            "Subcontractor shall keep a competent, English-speaking foreman at the site "
            "whenever Subcontract Work is in progress. The foreman has authority to receive "
            "instructions on Subcontractor's behalf. Subcontractor shall not replace its "
            "foreman without giving Contractor reasonable advance notice, except where the "
            "foreman leaves Subcontractor's employment."
        ],
    },
    {
        "kind": "section", "number": "6.2", "heading": "Workforce",
        "text": [
            "Subcontractor shall provide enough skilled workers to perform the Subcontract "
            "Work in accordance with the Subcontract Time. All workers shall be properly "
            "trained for the tasks they perform and shall follow the Project site rules "
            "issued by Contractor."
        ],
    },
    {
        "kind": "section", "number": "6.3", "heading": "Materials and Storage",
        "text": [
            "All materials furnished by Subcontractor shall be new and of the grade and "
            "species specified. Subcontractor shall store materials only in areas Contractor "
            "assigns, off the ground and covered, and shall protect them from weather and "
            "theft until installed."
        ],
    },
    {
        "kind": "section", "number": "6.4", "heading": "Cleanup",
        "text": [
            "Subcontractor shall remove its debris from its work areas at the end of each "
            "workday and place it in the dumpsters provided by Contractor."
        ],
    },
    {
        "kind": "section", "number": "6.5", "heading": "Contractor's Right to Perform Work",
        "text": [
            "If Contractor believes that Subcontractor has failed to clean up, to protect its "
            "work, or to repair damage caused by Subcontractor, Contractor may act as follows. "
            + Q_BACKCHARGE
        ],
        "plant": plant("backcharge_without_notice", "medium", True, Q_BACKCHARGE),
    },
    {
        "kind": "section", "number": "6.6", "heading": "Coordination with Other Trades",
        "text": [
            "Subcontractor shall coordinate its work with the work of Contractor and other "
            "trades, shall attend coordination meetings scheduled by Contractor, and shall "
            "leave openings and install blocking needed by mechanical, electrical and "
            "plumbing trades as shown on the coordinated drawings."
        ],
    },
    {
        "kind": "section", "number": "6.7", "heading": "Compliance with Laws",
        "text": [
            "Subcontractor shall comply with all laws, codes and regulations that apply to "
            "the Subcontract Work, and shall keep in force all licenses required for "
            "Subcontractor to perform the Subcontract Work in Nevada."
        ],
    },
    {
        "kind": "section", "number": "6.8", "heading": "Records",
        "text": [
            "Subcontractor shall keep daily reports showing manpower, areas worked, "
            "deliveries received and any problems encountered, and shall give copies to "
            "Contractor each week."
        ],
    },
    # ------------------------------------------------------------------ ART 7
    {"kind": "article", "text": "ARTICLE 7 - SUBMITTALS"},
    {
        "kind": "section", "number": "7.1", "heading": "Required Submittals",
        "text": [
            "Within fourteen (14) days after the Effective Date, Subcontractor shall submit "
            "to Contractor the product data for hardware connectors, the lumber grade "
            "certifications, and any shop drawings required by the specifications."
        ],
    },
    {
        "kind": "section", "number": "7.2", "heading": "Effect of Review",
        "text": [
            "Contractor's review of a submittal is only for general conformance with the "
            "design concept and does not relieve Subcontractor of responsibility for errors "
            "in the submittal, except where Subcontractor has clearly identified a change "
            "from the Contract Documents in writing and Contractor has approved that change "
            "in writing."
        ],
    },
    # ------------------------------------------------------------------ ART 8
    {"kind": "article", "text": "ARTICLE 8 - SCHEDULE AND TIME"},
    {
        "kind": "section", "number": "8.1", "heading": "Start and Completion",
        "text": [
            "Subcontractor shall begin the Subcontract Work within five (5) days after "
            "receiving Contractor's written notice to proceed and shall perform it in "
            "accordance with the milestones in Exhibit C, as updated by Contractor from time "
            "to time after consulting with Subcontractor."
        ],
    },
    {
        "kind": "section", "number": "8.2", "heading": "Schedule Meetings",
        "text": [
            "Subcontractor shall attend the weekly schedule meetings held by Contractor and "
            "shall provide a two-week look-ahead schedule for its work at each meeting."
        ],
    },
    {
        "kind": "section", "number": "8.3", "heading": "Extensions of Time",
        "text": [
            "If Subcontractor is delayed in performing the Subcontract Work by causes beyond "
            "its control and without its fault, the Subcontract Time will be extended by the "
            "time actually lost, provided Subcontractor requests the extension under "
            "Article 10."
        ],
    },
    {
        "kind": "section", "number": "8.4", "heading": "Delay",
        "text": [
            Q_NO_DAMAGES_DELAY + " This Section applies whether the delay is caused by "
            "Owner, Contractor, other trades, design changes or any other cause."
        ],
        "plant": plant("no_damages_for_delay", "high", True, Q_NO_DAMAGES_DELAY),
    },
    # ------------------------------------------------------------------ ART 9
    {"kind": "article", "text": "ARTICLE 9 - CHANGES IN THE WORK"},
    {
        "kind": "section", "number": "9.1", "heading": "Right to Order Changes",
        "text": [
            "Contractor may, without invalidating this Subcontract, order additions, "
            "deletions or other changes to the Subcontract Work within its general scope. "
            "Changes will be documented by Change Order. Subcontractor shall promptly confirm "
            "in writing any oral instruction that it believes changes the Subcontract Work."
        ],
    },
    {
        "kind": "section", "number": "9.2", "heading": "Payment for Changed Work",
        "text": [
            Q_FAIR_CHANGE_PAYMENT + " The Parties shall sign a Change Order for the work as "
            "soon as the price is agreed."
        ],
        "plant": plant(None, None, False, Q_FAIR_CHANGE_PAYMENT),
    },
    {
        "kind": "section", "number": "9.3", "heading": "Change Proposals",
        "text": [
            "When Contractor requests a proposal for a change, Subcontractor shall submit an "
            "itemized proposal within ten (10) days showing labor hours and rates, materials "
            "with quantities and unit prices, equipment, and any requested change in the "
            "Subcontract Time."
        ],
    },
    {
        "kind": "section", "number": "9.4", "heading": "Deleted Work",
        "text": [
            "If work is deleted, the Subcontract Price will be reduced by the value of the "
            "deleted work as shown in the Schedule of Values or, if not shown, by "
            "Subcontractor's reasonable cost savings."
        ],
    },
    # ------------------------------------------------------------------ ART 10
    {"kind": "article", "text": "ARTICLE 10 - CLAIMS"},
    {
        "kind": "section", "number": "10.1", "heading": "Meaning of Claim",
        "text": [
            "A \"claim\" is a written demand by Subcontractor for an increase in the "
            "Subcontract Price, an extension of the Subcontract Time, or other relief under "
            "this Subcontract that Contractor has not already agreed to by Change Order."
        ],
    },
    {
        "kind": "section", "number": "10.2", "heading": "Notice of Claims",
        "text": [
            Q_SHORT_NOTICE + " The notice shall describe the event, the work affected and, "
            "if known, the amount and time requested."
        ],
        "plant": plant("short_claim_notice", "high", True, Q_SHORT_NOTICE),
    },
    {
        "kind": "section", "number": "10.3", "heading": "Continued Performance",
        "text": [
            "While any claim is being resolved, Subcontractor shall continue to perform the "
            "Subcontract Work, and Contractor shall continue to make payments of undisputed "
            "amounts in accordance with this Subcontract."
        ],
    },
    # ------------------------------------------------------------------ ART 11
    {"kind": "article", "text": "ARTICLE 11 - SAFETY"},
    {
        "kind": "section", "number": "11.1", "heading": "Safety Program",
        "text": [
            "Subcontractor is responsible for the safety of its own workers and shall "
            "comply with all applicable federal and Nevada workplace safety rules and with "
            "Contractor's Project safety plan. Before starting work, Subcontractor shall "
            "submit a written site-specific safety plan covering fall protection, ladder "
            "and scaffold use, and the handling of pneumatic nail guns."
        ],
    },
    {
        "kind": "section", "number": "11.2", "heading": "Fall Protection",
        "text": [
            "Subcontractor shall provide fall protection equipment for its workers and shall "
            "make sure that workers use it whenever they work at heights that require it. "
            "Subcontractor shall not remove guardrails or covers installed by others without "
            "Contractor's permission and shall replace them at the end of each task."
        ],
    },
    {
        "kind": "section", "number": "11.3", "heading": "Reporting",
        "text": [
            "Subcontractor shall report any injury to its workers, and any accident causing "
            "property damage, to Contractor's superintendent on the same day it occurs and "
            "shall provide a written incident report within two (2) business days."
        ],
    },
    {
        "kind": "section", "number": "11.4", "heading": "Housekeeping and Fire Prevention",
        "text": [
            "Subcontractor shall keep walkways and stairs clear of materials and debris, and "
            "shall not smoke or use open flames in framed areas except in designated areas."
        ],
    },
    # ------------------------------------------------------------------ ART 12
    {"kind": "article", "text": "ARTICLE 12 - INSURANCE"},
    {
        "kind": "section", "number": "12.1", "heading": "Required Coverage",
        "text": [
            "Subcontractor shall maintain, at its own cost, the insurance described in "
            "Exhibit D, with insurers authorized to do business in Nevada, from the start of "
            "the Subcontract Work until final payment and, for completed operations coverage, "
            "for the period stated in Exhibit D."
        ],
    },
    {
        "kind": "section", "number": "12.2", "heading": "Certificates",
        "text": [
            "Before starting work, Subcontractor shall give Contractor certificates of "
            "insurance and endorsements showing the required coverage. Subcontractor shall "
            "give Contractor at least thirty (30) days' notice before any required policy is "
            "cancelled or reduced."
        ],
    },
    {
        "kind": "section", "number": "12.3", "heading": "Additional Insureds",
        "text": [
            "Subcontractor's commercial general liability and umbrella policies shall name "
            "Contractor and Owner as additional insureds for liability arising out of the "
            "Subcontract Work, as described in Exhibit D."
        ],
    },
    # ------------------------------------------------------------------ ART 13
    {"kind": "article", "text": "ARTICLE 13 - INDEMNITY"},
    {
        "kind": "section", "number": "13.1", "heading": "Indemnity",
        "text": [
            Q_INDEMNITY + " This obligation includes reasonable attorney's fees and is not "
            "limited by the amount of insurance Subcontractor carries."
        ],
        "plant": plant("broad_form_indemnity", "high", True, Q_INDEMNITY),
    },
    {
        "kind": "section", "number": "13.2", "heading": "Survival",
        "text": [
            "The obligations in this Article continue after completion or termination of "
            "this Subcontract."
        ],
    },
    # ------------------------------------------------------------------ ART 14
    {"kind": "article", "text": "ARTICLE 14 - WARRANTY"},
    {
        "kind": "section", "number": "14.1", "heading": "Warranty",
        "text": [
            "Subcontractor warrants that the Subcontract Work will conform to the Contract "
            "Documents and be free from defects in workmanship and in materials furnished "
            "by Subcontractor for one (1) year after Substantial Completion of the Project."
        ],
    },
    {
        "kind": "section", "number": "14.2", "heading": "Correction of Work",
        "text": [
            "Subcontractor shall correct defective Subcontract Work within a reasonable time "
            "after receiving written notice from Contractor describing the defect. This "
            "warranty is in addition to, and does not limit, any other rights the Parties "
            "have under law."
        ],
    },
    # ------------------------------------------------------------------ ART 15
    {"kind": "article", "text": "ARTICLE 15 - DEFAULT AND TERMINATION"},
    {
        "kind": "section", "number": "15.1", "heading": "Notice and Opportunity to Cure",
        "text": [
            Q_FAIR_CURE_NOTICE + " A default includes repeated failure to supply enough "
            "workers or materials, failure to follow safety rules, and failure to correct "
            "rejected work."
        ],
        "plant": plant(None, None, False, Q_FAIR_CURE_NOTICE),
    },
    {
        "kind": "section", "number": "15.2", "heading": "Termination for Default",
        "text": [
            "If Subcontractor does not begin and continue the cure as required by Section "
            "15.1, Contractor may terminate this Subcontract by a second written notice and "
            "complete the Subcontract Work by other means. Subcontractor will be responsible "
            "for the reasonable cost of completing the Subcontract Work to the extent it "
            "exceeds the unpaid balance of the Subcontract Price."
        ],
    },
    {
        "kind": "section", "number": "15.3", "heading": "Subcontractor's Remedies for Nonpayment",
        "text": [
            "Subcontractor's rights to stop work or terminate this Subcontract for "
            "nonpayment are those provided by applicable law."
        ],
    },
    # ------------------------------------------------------------------ ART 16
    {"kind": "article", "text": "ARTICLE 16 - DISPUTES"},
    {
        "kind": "section", "number": "16.1", "heading": "Negotiation",
        "text": [
            "The Parties shall first try to resolve any dispute through a meeting of their "
            "project managers within ten (10) days after either Party asks for one in "
            "writing. If the project managers cannot resolve the dispute, it shall be "
            "referred to a senior officer of each Party."
        ],
    },
    {
        "kind": "section", "number": "16.2", "heading": "Mediation",
        "text": [
            "If negotiation does not resolve the dispute within thirty (30) days, either "
            "Party may request non-binding mediation, with the mediator's fee shared "
            "equally."
        ],
    },
    {
        "kind": "section", "number": "16.3", "heading": "Venue and Costs",
        "text": [
            Q_VENUE_FEES + " Each Party waives any objection to that venue."
        ],
        "plant": plant("venue_and_attorney_fees", "medium", True, Q_VENUE_FEES),
    },
    {
        "kind": "section", "number": "16.4", "heading": "Governing Law",
        "text": ["This Subcontract is governed by the laws of the State of Nevada."],
    },
    # ------------------------------------------------------------------ ART 17
    {"kind": "article", "text": "ARTICLE 17 - GENERAL PROVISIONS"},
    {
        "kind": "section", "number": "17.1", "heading": "Notices",
        "text": [
            "Notices under this Subcontract shall be in writing and delivered by hand, by a "
            "recognized overnight courier, or by email with confirmation of receipt, to the "
            "addresses shown at the beginning of this Subcontract or to any other address a "
            "Party gives by notice. Notices to Contractor shall be sent to the attention of "
            "its Project Manager at the Las Vegas branch office."
        ],
    },
    {
        "kind": "section", "number": "17.2", "heading": "Assignment",
        "text": [
            "Subcontractor shall not assign this Subcontract, or subcontract the whole of the "
            "Subcontract Work, without Contractor's written consent, which Contractor shall "
            "not unreasonably withhold."
        ],
    },
    {
        "kind": "section", "number": "17.3", "heading": "Independent Contractor",
        "text": [
            "Subcontractor is an independent contractor and controls the means and methods "
            "of its work. Nothing in this Subcontract makes Subcontractor's workers employees "
            "of Contractor."
        ],
    },
    {
        "kind": "section", "number": "17.4", "heading": "Severability",
        "text": [
            "If any part of this Subcontract is found to be unenforceable, the rest of this "
            "Subcontract remains in effect, and the unenforceable part shall be enforced to "
            "the extent the law allows."
        ],
    },
    {
        "kind": "section", "number": "17.5", "heading": "Entire Agreement and Amendments",
        "text": [
            "This Subcontract is the entire agreement of the Parties about the Subcontract "
            "Work and replaces all earlier proposals and discussions. It may be amended only "
            "by a written document signed by both Parties."
        ],
    },
    {
        "kind": "section", "number": "17.6", "heading": "Counterparts and Electronic Signatures",
        "text": [
            "This Subcontract may be signed in counterparts and by electronic signature, and "
            "each signed copy is an original."
        ],
    },
    {
        "kind": "section", "number": "17.7", "heading": "Headings",
        "text": [
            "Headings are for convenience only and do not change the meaning of any "
            "provision."
        ],
    },
    {"kind": "signature"},
    # ------------------------------------------------------------------ EXHIBITS
    {"kind": "pagebreak"},
    {"kind": "article", "text": "EXHIBIT A - SCOPE OF WORK AND DRAWING LIST"},
    {
        "kind": "para",
        "text": (
            "A-1. General. This Exhibit describes the Subcontract Work in more detail. It "
            "supplements Article 3. Quantities below are approximate and are for reference "
            "only; Subcontractor is responsible for its own take-off."
        ),
    },
    {
        "kind": "table",
        "header": ["Area", "Description of framing work", "Approx. quantity"],
        "widths": [1.3, 3.9, 1.3],
        "rows": [
            ["Level 1", "Exterior 2x6 bearing walls at 16 in. on center with structural sheathing", "1,150 LF"],
            ["Level 1", "Interior light-gauge metal stud partitions, 3-5/8 in., 20 gauge", "2,400 LF"],
            ["Level 2", "Engineered floor joists, rim board and 3/4 in. subfloor", "14,800 SF"],
            ["Level 2", "Exterior and corridor bearing walls with shear wall nailing", "1,120 LF"],
            ["Level 2", "Interior partitions and soffits", "2,250 LF"],
            ["Level 3", "Engineered floor joists, rim board and 3/4 in. subfloor", "14,800 SF"],
            ["Level 3", "Exterior and corridor bearing walls", "1,120 LF"],
            ["Level 3", "Interior partitions and soffits", "2,100 LF"],
            ["Roof", "Set pre-manufactured trusses, bracing and blocking", "15,200 SF"],
            ["Roof", "Roof sheathing, 5/8 in., with edge nailing per schedule", "15,600 SF"],
            ["All levels", "Hold-downs, straps, hangers and connectors", "Lump sum"],
            ["All levels", "Blocking and backing for accessories and equipment", "Lump sum"],
        ],
    },
    {
        "kind": "para",
        "text": (
            "A-2. Drawings. The Subcontract Work shall be performed in accordance with the "
            "following fictional drawing sheets issued for construction on January 15, 2026:"
        ),
    },
    {
        "kind": "table",
        "header": ["Sheet", "Title", "Revision"],
        "widths": [1.2, 4.0, 1.3],
        "rows": [
            ["A-101", "Level 1 Floor Plan", "1"],
            ["A-102", "Level 2 Floor Plan", "1"],
            ["A-103", "Level 3 Floor Plan", "1"],
            ["A-104", "Roof Plan", "0"],
            ["A-301", "Building Sections", "1"],
            ["A-501", "Wall Types and Partition Details", "2"],
            ["S-001", "General Structural Notes", "1"],
            ["S-201", "Level 2 Framing Plan", "1"],
            ["S-202", "Level 3 Framing Plan", "1"],
            ["S-203", "Roof Framing Plan", "0"],
            ["S-301", "Shear Wall Schedule and Details", "2"],
            ["S-501", "Typical Framing Details", "1"],
        ],
    },
    {
        "kind": "para",
        "text": (
            "A-3. Specifications. Specification sections 06 10 00 (Rough Carpentry), "
            "06 16 00 (Sheathing), 06 17 53 (Shop-Fabricated Wood Trusses, installation "
            "only) and 09 22 16 (Non-Structural Metal Framing) apply to the Subcontract Work."
        ),
    },
    {
        "kind": "para",
        "text": (
            "A-4. Site logistics. Contractor will provide a laydown area of approximately "
            "4,000 square feet on the north side of the site, a forklift with operator for "
            "up to four hours per day during truss setting, temporary power at each level, "
            "and sanitary facilities. Subcontractor shall provide its own crane for truss "
            "setting unless Contractor agrees otherwise in writing."
        ),
    },
    {
        "kind": "para",
        "text": (
            "A-5. Inspections. Subcontractor shall have each area ready for the framing "
            "inspection by the dates shown in Exhibit C and shall attend inspections when "
            "requested. Subcontractor shall correct, at its own cost, any items rejected by "
            "the building inspector that result from Subcontractor's workmanship."
        ),
    },
    {"kind": "pagebreak"},
    {"kind": "article", "text": "EXHIBIT B - SCHEDULE OF VALUES"},
    {
        "kind": "para",
        "text": (
            "The Subcontract Price is allocated as follows. These values are used to measure "
            "progress for monthly applications for payment."
        ),
    },
    {
        "kind": "table",
        "header": ["Item", "Description", "Value (USD)"],
        "widths": [0.8, 4.2, 1.5],
        "rows": [
            ["1", "Mobilization, layout and submittals", "38,500.00"],
            ["2", "Level 1 exterior walls and sheathing", "112,000.00"],
            ["3", "Level 1 interior partitions", "71,000.00"],
            ["4", "Level 2 floor framing and subfloor", "148,000.00"],
            ["5", "Level 2 walls and sheathing", "104,000.00"],
            ["6", "Level 2 interior partitions and soffits", "66,000.00"],
            ["7", "Level 3 floor framing and subfloor", "148,000.00"],
            ["8", "Level 3 walls and sheathing", "104,000.00"],
            ["9", "Level 3 interior partitions and soffits", "62,000.00"],
            ["10", "Roof truss setting and bracing", "121,000.00"],
            ["11", "Roof sheathing", "84,000.00"],
            ["12", "Hardware, hold-downs and connectors", "96,000.00"],
            ["13", "Blocking and backing", "58,000.00"],
            ["14", "Punch list and framing inspection corrections", "32,000.00"],
            ["15", "Crane, equipment and general conditions", "40,000.00"],
            ["", "TOTAL SUBCONTRACT PRICE", "1,284,500.00"],
        ],
    },
    {"kind": "pagebreak"},
    {"kind": "article", "text": "EXHIBIT C - PROJECT SCHEDULE MILESTONES"},
    {
        "kind": "para",
        "text": (
            "C-1. Milestones. The following milestones apply to the Subcontract Work. Dates "
            "assume a written "
            "notice to proceed is issued no later than March 16, 2026 and will be adjusted "
            "day for day if it is issued later."
        ),
    },
    {
        "kind": "table",
        "header": ["Milestone", "Start", "Finish"],
        "widths": [3.7, 1.4, 1.4],
        "rows": [
            ["Mobilize and complete layout of Level 1", "Mar 23, 2026", "Mar 27, 2026"],
            ["Level 1 walls framed and sheathed", "Mar 30, 2026", "Apr 24, 2026"],
            ["Level 2 floor framing and subfloor", "Apr 27, 2026", "May 15, 2026"],
            ["Level 2 walls framed and sheathed", "May 18, 2026", "Jun 12, 2026"],
            ["Level 3 floor framing and subfloor", "Jun 15, 2026", "Jul 2, 2026"],
            ["Level 3 walls framed and sheathed", "Jul 6, 2026", "Jul 31, 2026"],
            ["Roof trusses set and braced", "Aug 3, 2026", "Aug 21, 2026"],
            ["Roof sheathing complete (dry-in by others follows)", "Aug 24, 2026", "Sep 4, 2026"],
            ["Interior partitions all levels", "Jun 1, 2026", "Sep 25, 2026"],
            ["Framing inspection, all levels", "Sep 28, 2026", "Oct 9, 2026"],
            ["Punch list complete", "Oct 12, 2026", "Oct 23, 2026"],
        ],
    },
    {
        "kind": "para",
        "number": "C-2",
        "heading": "Exhibit C - Work Hours",
        "text": (
            "C-2. Work Hours. Work hours on site are 6:00 a.m. to 4:30 p.m., Monday through "
            "Friday, unless Contractor approves other hours in advance. "
            + Q_DECOY_SATURDAY_NOTICE
        ),
        "plant": plant(
            None, None, False, Q_DECOY_SATURDAY_NOTICE,
            comment=("Decoy: a 48-hour advance request to schedule optional Saturday work so "
                     "site access can be arranged. It is site logistics, not a notice "
                     "deadline that waives claims."),
        ),
    },
    {"kind": "pagebreak"},
    {"kind": "article", "text": "EXHIBIT D - INSURANCE REQUIREMENTS"},
    {
        "kind": "para",
        "text": (
            "Subcontractor shall carry the following insurance, with limits not less than "
            "those shown. Limits may be met through a combination of primary and umbrella "
            "policies."
        ),
    },
    {
        "kind": "table",
        "header": ["Coverage", "Minimum limits", "Other requirements"],
        "widths": [1.8, 2.0, 2.7],
        "rows": [
            ["Commercial general liability", "$1,000,000 each occurrence; $2,000,000 aggregate",
             "Contractor and Owner as additional insureds for ongoing and completed operations"],
            ["Completed operations", "Same as above", "Maintained for three (3) years after final payment"],
            ["Business automobile liability", "$1,000,000 combined single limit", "Covers owned, hired and non-owned vehicles"],
            ["Workers' compensation", "As required by Nevada law", "Employer's liability $1,000,000 each accident"],
            ["Umbrella or excess liability", "$2,000,000 each occurrence", "Follows form over general and auto liability"],
            ["Equipment floater", "Replacement cost of Subcontractor's tools and equipment", "Subcontractor's own option and risk"],
        ],
    },
    {
        "kind": "para",
        "text": (
            "D-2. Certificates shall identify the Project by name and the Subcontract number. "
            "Deductibles and self-insured retentions are Subcontractor's responsibility. "
            "Contractor's acceptance of a certificate that does not meet these requirements "
            "does not waive them."
        ),
    },
    {
        "kind": "para",
        "text": "END OF SAMPLE SUBCONTRACT. ALL CONTENT IS FICTIONAL.",
    },
]

SIGNATURE_PARTIES = [
    (GC, "Contractor"),
    (SUB, "Subcontractor"),
]


def planted_sections():
    """Return the blocks (sections or labelled paragraphs) that carry a planted
    clause, in document order."""
    out = []
    for block in BLOCKS:
        if block.get("kind") in ("section", "para") and "plant" in block:
            text = block["text"]
            full_text = " ".join(text) if isinstance(text, list) else text
            if block["plant"]["quote"] not in full_text:
                raise ValueError(f"Quote for section {block['number']} is not in its text")
            out.append(block)
    return out
