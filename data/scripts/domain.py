"""Shared domain model for the synthetic lending-guideline corpus.

Everything here — investor names, rule values, bulletin text — is invented
for this project. It is not derived from, and should not be read as
representing, any real investor's actual published guidelines. Generation
is deterministic given a fixed seed so the corpus and the question set
(which references specific doc_ids and values) stay in sync across re-runs.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

INVESTORS = [
    "Meridian Capital",
    "Highland Trust Funding",
    "Cornerstone Investors Group",
    "Pinnacle Non-QM Partners",
    "Summit Lending Alliance",
]

AGENCY_BASELINE = "Agency Baseline"

INVESTOR_CODES = {
    "Meridian Capital": "MERC",
    "Highland Trust Funding": "HTF",
    "Cornerstone Investors Group": "CIG",
    "Pinnacle Non-QM Partners": "PNQP",
    "Summit Lending Alliance": "SLA",
    "Agency Baseline": "AGCY",
}

# Deliberately not generated, so questions about these become the
# "unanswerable" eval category instead of a real corpus gap being faked.
HELD_OUT_PAIRS = {
    ("Pinnacle Non-QM Partners", "condo_review_type"),
    ("Summit Lending Alliance", "cash_out_ltv_max"),
    ("Highland Trust Funding", "gift_funds_policy"),
    ("Cornerstone Investors Group", "non_occupant_coborrower_max_dti"),
}

TOPIC_META = {
    "dti_max": {
        "title": "Maximum Debt-to-Income Ratio",
        "kind": "pct",
        "range": (36, 50),
        "sentence": "the maximum qualifying debt-to-income (DTI) ratio is **{value}**, "
                    "inclusive of the proposed housing payment and all recurring monthly "
                    "obligations reported on the credit report.",
        "scope": "owner-occupied primary residence transactions",
    },
    "ltv_max_primary": {
        "title": "Maximum Loan-to-Value — Primary Residence",
        "kind": "pct",
        "range": (80, 97),
        "sentence": "the maximum loan-to-value (LTV) ratio permitted is **{value}**, based "
                    "on the lesser of the purchase price or appraised value.",
        "scope": "primary residence purchase and rate-term refinance transactions",
    },
    "ltv_max_second_home": {
        "title": "Maximum Loan-to-Value — Second Home",
        "kind": "pct",
        "range": (75, 90),
        "sentence": "the maximum loan-to-value (LTV) ratio permitted for a second home is "
                    "**{value}**.",
        "scope": "second home purchase and rate-term refinance transactions",
    },
    "credit_score_min": {
        "title": "Minimum Credit Score",
        "kind": "score",
        "range": (580, 700),
        "sentence": "the minimum representative credit score required is **{value}**.",
        "scope": "all occupancy types unless a program-specific overlay states otherwise",
    },
    "reserves_months": {
        "title": "Minimum Reserve Requirement",
        "kind": "months",
        "range": (0, 12),
        "sentence": "borrowers must document **{value}** of PITIA in post-closing liquid "
                    "reserves.",
        "scope": "primary residence transactions; investment properties require additional "
                 "reserves per the property-count overlay",
    },
    "cash_out_ltv_max": {
        "title": "Maximum LTV — Cash-Out Refinance",
        "kind": "pct",
        "range": (65, 85),
        "sentence": "the maximum loan-to-value (LTV) ratio for a cash-out refinance is "
                    "**{value}**.",
        "scope": "cash-out refinance transactions on primary residences",
    },
    "non_occupant_coborrower_max_dti": {
        "title": "Maximum DTI With Non-Occupant Co-Borrower",
        "kind": "pct",
        "range": (43, 55),
        "sentence": "when a non-occupant co-borrower is added to strengthen the "
                    "application, the combined qualifying DTI may not exceed **{value}**.",
        "scope": "primary residence purchase transactions with a documented non-occupant "
                 "co-borrower",
    },
    "self_employed_docs": {
        "title": "Self-Employed Income Documentation",
        "kind": "choice",
        "options": [
            "the most recent 12 months of business bank statements",
            "2 years of personal and business federal tax returns plus a year-to-date "
            "profit-and-loss statement",
            "24 months of personal bank statements with a CPA-prepared expense ratio letter",
        ],
        "sentence": "self-employed borrowers must document income using {value}.",
        "scope": "borrowers with 25% or greater ownership in a business",
    },
    "hardship_forbearance_docs": {
        "title": "Hardship Forbearance Documentation",
        "kind": "choice",
        "options": [
            "a signed hardship affidavit plus evidence of the qualifying event (e.g. job "
            "loss letter, medical bill, disaster declaration)",
            "a completed loss mitigation application (Form LM-1) with two months of income "
            "documentation",
            "a verbal attestation of hardship followed by written confirmation within 30 "
            "days",
        ],
        "sentence": "a forbearance request must be supported by {value}.",
        "scope": "borrowers requesting temporary payment relief on an existing serviced loan",
    },
    "condo_review_type": {
        "title": "Condominium Project Review Requirements",
        "kind": "choice",
        "options": [
            "a full project review, including budget, insurance, and litigation review, "
            "for all condo purchases",
            "a limited review for owner-occupied units in established projects with LTV at "
            "or below 75%",
            "a streamlined review relying on the condo questionnaire alone, with no "
            "litigation search required",
        ],
        "sentence": "condominium unit financing requires {value}.",
        "scope": "attached condominium projects",
    },
    "gift_funds_policy": {
        "title": "Gift Funds Policy",
        "kind": "choice",
        "options": [
            "a signed gift letter plus a 30-day donor bank statement trail showing the "
            "funds were sourced and transferred",
            "a signed gift letter only, with no donor bank statement required for gifts "
            "under $10,000",
            "a signed gift letter plus direct wire confirmation from the donor's account to "
            "escrow",
        ],
        "sentence": "gift funds used toward down payment or closing costs require {value}.",
        "scope": "primary residence and second home transactions",
    },
    "appraisal_transfer_policy": {
        "title": "Appraisal Transfer Policy",
        "kind": "choice",
        "options": [
            "appraisals are not transferable between lenders under any circumstance",
            "appraisals may be transferred with a signed transfer letter from the original "
            "lender and a compliance re-certification",
            "appraisals may be transferred only if the original appraiser is approved on "
            "the accepting investor's panel",
        ],
        "sentence": "{value}.",
        "scope": "purchase and refinance transactions where an appraisal was ordered by a "
                 "different originating lender",
    },
}

# Firm-wide bulletins with no investor/topic — pure retrieval noise, not
# targeted by any eval question, the way a real KB is mostly irrelevant to
# any single query.
FILLER_BULLETINS = [
    ("Flood Zone Determination Policy",
     "All properties located in a Special Flood Hazard Area (SFHA) per the FEMA flood "
     "determination require evidence of flood insurance coverage at closing, with "
     "coverage equal to the lesser of the loan amount or the maximum available under the "
     "National Flood Insurance Program."),
    ("Power of Attorney Requirements",
     "Use of a power of attorney (POA) at closing requires prior underwriting approval, a "
     "copy of the recorded POA, and telephone verification of the principal within 10 "
     "business days of closing."),
    ("Appraisal Independence Policy",
     "All appraisal orders must be placed through an approved appraisal management "
     "company. Direct contact between loan production staff and the assigned appraiser "
     "regarding value is prohibited."),
    ("Fraud Detection & Red Flags Bulletin",
     "Underwriters must run each file through the fraud-detection scoring tool prior to "
     "final approval and document resolution of any flags scoring above the "
     "moderate-risk threshold."),
    ("Loan Estimate Timing Requirements",
     "The Loan Estimate must be delivered or placed in the mail no later than the third "
     "business day after receipt of a complete application, as defined by the six "
     "required application data points."),
    ("Closing Disclosure Redisclosure Policy",
     "Changes in APR beyond the regulatory tolerance, changes in loan product, or the "
     "addition of a prepayment penalty require a corrected Closing Disclosure and a new "
     "three-business-day waiting period."),
    ("Escrow Account Setup Requirements",
     "Escrow accounts are established for taxes and insurance on all loans with an LTV "
     "greater than 80% at origination, and are optional at investor discretion for LTVs "
     "at or below 80%."),
    ("Trailing Documentation Policy",
     "Trailing documents (final title policy, recorded security instrument, and final "
     "HUD/CD) must be received within 120 days of closing; files missing trailing docs "
     "beyond 150 days are escalated to the post-closing exception queue."),
    ("Rate Lock Extension Policy",
     "Rate lock extensions beyond the original expiration are available in 7-day "
     "increments at the then-current extension fee, up to a maximum of 21 additional "
     "days."),
    ("Adverse Action Notice Requirements",
     "A written adverse action notice must be issued within 30 days of a credit decision "
     "denial, specifying the principal reasons for denial in accordance with "
     "Regulation B."),
]


@dataclass
class GeneratedDoc:
    doc_id: str
    title: str
    investor: str | None
    topic: str | None
    category: str  # "guideline" or "bulletin"
    version: int
    effective_date: str
    superseded_by: str | None
    supersedes: str | None
    numeric_value: float | None
    display_value: str
    body: str


def format_value(kind: str, raw: float) -> str:
    if kind == "pct":
        return f"{raw:.0f}%"
    if kind == "score":
        return f"{raw:.0f}"
    if kind == "months":
        n = int(raw)
        return f"{n} month{'s' if n != 1 else ''}"
    return str(raw)


def sample_topic_value(rng: random.Random, meta: dict):
    """Returns (raw_value, display_string). raw_value is an option index for
    'choice' topics rather than a comparable number."""
    if meta["kind"] == "choice":
        idx = rng.randrange(len(meta["options"]))
        return idx, meta["options"][idx]
    low, high = meta["range"]
    raw = rng.uniform(low, high)
    return raw, format_value(meta["kind"], raw)


def render_guideline_body(investor: str, meta: dict, display_value: str,
                           effective_date: str, doc_id: str, version: int,
                           superseded_note: str | None) -> str:
    sentence = meta["sentence"].format(value=display_value)
    header = (
        f"# {meta['title']} — {investor}\n\n"
        f"**Document ID:** {doc_id}  \n"
        f"**Investor:** {investor}  \n"
        f"**Effective Date:** {effective_date}  \n"
        f"**Version:** {version}\n\n"
    )
    body = (
        "## Policy\n\n"
        f"For loans purchased or serviced under {investor} guidelines, {sentence}\n\n"
        f"**Applies to:** {meta['scope']}.\n\n"
    )
    if superseded_note:
        body += f"> {superseded_note}\n\n"
    body += (
        "## Notes\n\n"
        "Exception requests outside this policy require documented compensating "
        "factors and sign-off from an underwriting manager. This guideline reflects "
        "investor overlay requirements and may be more restrictive than agency "
        "minimums.\n"
    )
    return header + body


def render_bulletin_body(title: str, text: str, effective_date: str, doc_id: str,
                          bulletin_no: int) -> str:
    header = (
        f"# {title}\n\n"
        f"**Document ID:** {doc_id}  \n"
        f"**Bulletin No.:** {bulletin_no}  \n"
        f"**Effective Date:** {effective_date}  \n"
        "**Applies to:** All investors and loan programs\n\n"
    )
    return header + f"## Policy\n\n{text}\n"
