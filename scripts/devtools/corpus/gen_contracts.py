"""Deterministic PDF corpus generator for the W1 rebuild.

Writes labeled contract PDFs + GT v2 JSON into tests/corpus/pdf/. Ground
truth is built by re-reading each generated file through PdfDocument and
counting actual extractable occurrences — so GT can never drift from what
the PDF really contains. Re-running the script reproduces identical fixtures
(no randomness).

GT v2 format:
  {"spans": [{"text", "category", "occurrences": [{"page", "count"}]}],
   "negatives": ["...", ...]}

Run:  .venv/bin/python scripts/devtools/corpus/gen_contracts.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import fitz

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from redactor.pdf.document import PdfDocument  # noqa: E402
from redactor.pdf.locate import find_all_occurrences  # noqa: E402

OUT_DIR = REPO / "tests" / "corpus" / "pdf"

PAGE_W, PAGE_H = 612, 792  # US Letter, points
MARGIN = 72


@dataclass
class DocSpec:
    name: str
    header: str | None
    pages: list[str]  # body text per page
    spans: list[tuple[str, str]]  # (text, category)
    negatives: list[str]
    column_width: float = PAGE_W - 2 * MARGIN  # narrow for line-wrap fixtures


def write_pdf(spec: DocSpec, path: Path) -> None:
    doc = fitz.open()
    for body in spec.pages:
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        if spec.header:
            page.insert_text((MARGIN, 44), spec.header, fontsize=8, fontname="helv")
        rect = fitz.Rect(MARGIN, MARGIN, MARGIN + spec.column_width, PAGE_H - MARGIN)
        leftover = page.insert_textbox(rect, body, fontsize=11, fontname="helv")
        if leftover < 0:
            raise RuntimeError(
                f"{spec.name}: page text overflows textbox by {-leftover:.0f}pt — shorten the page"
            )
    doc.save(path)
    doc.close()


def build_gt(spec: DocSpec, pdf_path: Path) -> dict:
    spans_out = []
    with PdfDocument(pdf_path) as pdoc:
        for text, category in spec.spans:
            occurrences = find_all_occurrences(pdoc.text, text)
            if not occurrences:
                raise RuntimeError(f"{spec.name}: GT span {text!r} not extractable from PDF")
            per_page: Counter[int] = Counter()
            for start, end in occurrences:
                words = pdoc.words_in_range(start, end)
                per_page[words[0].page] += 1
            spans_out.append(
                {
                    "text": text,
                    "category": category,
                    "occurrences": [
                        {"page": p, "count": c} for p, c in sorted(per_page.items())
                    ],
                }
            )
        for neg in spec.negatives:
            if not find_all_occurrences(pdoc.text, neg):
                raise RuntimeError(f"{spec.name}: negative {neg!r} not present in PDF")
    return {"spans": spans_out, "negatives": spec.negatives}


# --------------------------------------------------------------------------
# Fixture content. Entity strings must not be substrings of each other.
# --------------------------------------------------------------------------


def msa_acme() -> DocSpec:
    org_a = "Acme Holdings LLC"
    org_b = "Birchwood Analytics Inc."
    p_a = "Margaret Ellison"
    p_b = "Theodore Vance"
    addr_a = "4821 Sycamore Avenue, Suite 300, Portland, Oregon 97204"
    email_a = "m.ellison@acmeholdings.example"
    phone_a = "(503) 555-0147"
    amount = "$1,250,000.00"
    fee = "$18,500.00"
    date_eff = "March 14, 2025"
    matter = "Matter No. ACM-2025-0042"
    return DocSpec(
        name="msa_acme",
        header=f"CONFIDENTIAL — {org_a}",
        pages=[
            f"MASTER SERVICES AGREEMENT\n\n"
            f"This Master Services Agreement (the \"Agreement\") is entered into as of "
            f"{date_eff} (the \"Effective Date\") by and between {org_a}, an Oregon limited "
            f"liability company with its principal place of business at {addr_a} "
            f"(\"Client\"), and {org_b}, a Delaware corporation (\"Provider\").\n\n"
            f"RECITALS\n\n"
            f"WHEREAS, Client desires to engage Provider to perform certain analytics and "
            f"advisory services; and WHEREAS, Provider has the requisite expertise and "
            f"agrees to perform such services on the terms set forth herein, the parties "
            f"agree as follows. This engagement is tracked internally under {matter}.",
            f"ARTICLE I — SERVICES\n\n"
            f"1.1 Scope. Provider shall perform the services described in each statement "
            f"of work executed by both parties. The primary contact for Client shall be "
            f"{p_a}, reachable at {email_a} or {phone_a}. The primary contact for Provider "
            f"shall be {p_b}.\n\n"
            f"1.2 Standard of Care. Provider shall perform all services in a professional "
            f"and workmanlike manner consistent with prevailing industry standards. "
            f"Provider shall not subcontract any portion of the services without the "
            f"prior written consent of {p_a}.",
            f"ARTICLE II — COMPENSATION\n\n"
            f"2.1 Fees. In consideration of the services, Client shall pay Provider total "
            f"fees not to exceed {amount} over the initial term, payable in monthly "
            f"installments of {fee} upon receipt of a conforming invoice.\n\n"
            f"2.2 Expenses. Reasonable, pre-approved out-of-pocket expenses are "
            f"reimbursable at cost. Invoices shall reference {matter} and be submitted to "
            f"accounts payable at {addr_a}.",
            f"ARTICLE III — TERM AND TERMINATION\n\n"
            f"3.1 Term. This Agreement commences on the Effective Date of {date_eff} and "
            f"continues for an initial term of twenty-four (24) months.\n\n"
            f"3.2 Termination for Convenience. Either party may terminate upon sixty (60) "
            f"days' prior written notice. Notices to Client shall be addressed to {p_a} at "
            f"{addr_a}.\n\n"
            f"3.3 Survival. Articles IV (Confidential Information), V (Indemnification) "
            f"and VI (Limitation of Liability) survive termination.",
            f"ARTICLE IV — CONFIDENTIAL INFORMATION\n\n"
            f"4.1 Definition. \"Confidential Information\" means all non-public information "
            f"disclosed by either party, whether oral or written.\n\n"
            f"4.2 Obligations. The receiving party shall protect Confidential Information "
            f"with no less than reasonable care. {org_b} shall ensure that {p_b} and all "
            f"personnel with access execute confidentiality undertakings at least as "
            f"protective as this Article IV.",
            f"IN WITNESS WHEREOF, the parties have executed this Agreement as of the "
            f"Effective Date.\n\n"
            f"{org_a}\n\nBy: /s/ {p_a}\nName: {p_a}\nTitle: Chief Operating Officer\n"
            f"Email: {email_a}\nPhone: {phone_a}\n\n"
            f"{org_b}\n\nBy: /s/ {p_b}\nName: {p_b}\nTitle: Managing Director\n"
            f"Reference: {matter}",
        ],
        spans=[
            (org_a, "org"),
            (org_b, "org"),
            (p_a, "person"),
            (p_b, "person"),
            (addr_a, "address"),
            (email_a, "email"),
            (phone_a, "phone"),
            (amount, "amount"),
            (fee, "amount"),
            (date_eff, "date"),
            (matter, "id"),
        ],
        negatives=[
            "MASTER SERVICES AGREEMENT",
            "Confidential Information",
            "Limitation of Liability",
            "statement of work",
            "twenty-four (24) months",
        ],
    )


def nda_two_party() -> DocSpec:
    org_a = "Caldera Robotics Corp."
    org_b = "Nimbus Ventures LP"
    p_a = "Priya Raghunathan"
    email_a = "praghunathan@caldera.example"
    email_b = "legal@nimbusventures.example"
    phone_b = "(212) 555-0186"
    date_eff = "August 2, 2025"
    return DocSpec(
        name="nda_two_party",
        header="MUTUAL NON-DISCLOSURE AGREEMENT",
        pages=[
            f"MUTUAL NON-DISCLOSURE AGREEMENT\n\n"
            f"This Mutual Non-Disclosure Agreement is made effective as of {date_eff} "
            f"between {org_a} and {org_b} (each a \"Party\").\n\n"
            f"1. Purpose. The Parties wish to explore a potential strategic investment "
            f"(the \"Purpose\") and may disclose Confidential Information to each other.\n\n"
            f"2. Definition. \"Confidential Information\" means any information disclosed "
            f"by one Party to the other, directly or indirectly, in writing, orally or by "
            f"inspection of tangible objects.",
            f"3. Exclusions. Confidential Information does not include information that "
            f"(a) is or becomes publicly known through no fault of the receiving Party; "
            f"(b) was rightfully known prior to disclosure; (c) is independently developed "
            f"without use of the disclosing Party's information.\n\n"
            f"4. Term. The obligations herein expire three (3) years from the date of "
            f"disclosure.\n\n"
            f"5. Notices. All notices under this Agreement shall be sent to {org_a}, "
            f"attention {p_a} ({email_a}), and to {org_b} at {email_b} or by phone at "
            f"{phone_b}.",
            f"IN WITNESS WHEREOF, the Parties have executed this Agreement as of "
            f"{date_eff}.\n\n"
            f"{org_a}\nBy: /s/ {p_a}\nName: {p_a}\nTitle: General Counsel\n\n"
            f"{org_b}\nBy: /s/ Authorized Signatory",
        ],
        spans=[
            (org_a, "org"),
            (org_b, "org"),
            (p_a, "person"),
            (email_a, "email"),
            (email_b, "email"),
            (phone_b, "phone"),
            (date_eff, "date"),
        ],
        negatives=[
            "Confidential Information",
            "Authorized Signatory",
            "three (3) years",
            "strategic investment",
        ],
    )


def employment_offer() -> DocSpec:
    org = "Halverson & Reed LLP"
    person = "Daniel Okonkwo"
    addr = "917 Glenbrook Terrace, Apartment 4C, Stamford, Connecticut 06901"
    salary = "$215,000"
    bonus = "$32,000"
    start = "September 15, 2025"
    emp_id = "Employee ID HR-88412"
    email = "d.okonkwo@halversonreed.example"
    return DocSpec(
        name="employment_offer",
        header=f"{org} — PERSONNEL — CONFIDENTIAL",
        pages=[
            f"OFFER OF EMPLOYMENT\n\n"
            f"Dear {person},\n\n"
            f"On behalf of {org}, I am delighted to offer you the position of Senior "
            f"Associate in our Corporate practice group. Your anticipated start date is "
            f"{start}. This offer letter will be sent to your home address at {addr} and "
            f"to your personal email at {email}.\n\n"
            f"Your personnel record will be created under {emp_id}.",
            f"COMPENSATION\n\n"
            f"Base Salary. Your annualized base salary will be {salary}, paid semi-monthly "
            f"in accordance with the firm's standard payroll practices.\n\n"
            f"Sign-On Bonus. You will receive a one-time sign-on bonus of {bonus}, payable "
            f"within thirty (30) days of your start date of {start}, subject to repayment "
            f"if you voluntarily resign within twelve (12) months.\n\n"
            f"Benefits. You will be eligible for the firm's standard benefits package, "
            f"including medical, dental and vision coverage.",
            f"CONDITIONS\n\n"
            f"This offer is contingent upon satisfactory completion of a background check "
            f"and verification of your authorization to work in the United States.\n\n"
            f"At-Will Employment. Your employment with {org} is at will.\n\n"
            f"Please indicate your acceptance by signing below.\n\n"
            f"Accepted:\n\n/s/ {person}\n{person}\n{emp_id}",
            f"APPENDIX A — PRACTICE GROUP POLICIES\n\n"
            f"All associates are subject to the firm's professional responsibility "
            f"policies, conflicts procedures, and information governance standards. "
            f"Questions regarding this appendix may be directed to the Human Resources "
            f"department. Correspondence will be acknowledged within five (5) business "
            f"days of receipt.",
        ],
        spans=[
            (org, "org"),
            (person, "person"),
            (addr, "address"),
            (salary, "amount"),
            (bonus, "amount"),
            (start, "date"),
            (emp_id, "id"),
            (email, "email"),
        ],
        negatives=[
            "OFFER OF EMPLOYMENT",
            "Senior Associate",
            "background check",
            "At-Will Employment",
            "Human Resources",
        ],
    )


def lease_agreement() -> DocSpec:
    landlord = "Korhonen Property Group LLC"
    tenant = "Bluestem Therapeutics Inc."
    p_l = "Astrid Korhonen"
    premises = "Suite 1200, 355 Harborview Plaza, San Diego, California 92101"
    notice_addr = "PO Box 7740, La Jolla, California 92038"
    rent = "$44,750.00"
    deposit = "$89,500.00"
    commence = "January 1, 2026"
    expire = "December 31, 2030"
    lease_id = "Lease Ref. KPG-SD-1200"
    return DocSpec(
        name="lease_agreement",
        header="COMMERCIAL LEASE — EXECUTION COPY",
        pages=[
            f"OFFICE LEASE AGREEMENT\n\n"
            f"This Office Lease Agreement (this \"Lease\") is made by and between "
            f"{landlord} (\"Landlord\") and {tenant} (\"Tenant\").\n\n"
            f"1. Premises. Landlord leases to Tenant the premises known as {premises} "
            f"(the \"Premises\"), comprising approximately 18,400 rentable square feet.\n\n"
            f"2. Term. The term commences on {commence} and expires on {expire}, unless "
            f"sooner terminated as provided herein. This Lease is tracked as {lease_id}.",
            f"3. Base Rent. Tenant shall pay base rent of {rent} per month, in advance, on "
            f"the first day of each calendar month. Rent is payable to {landlord} at the "
            f"notice address below.\n\n"
            f"4. Security Deposit. Upon execution, Tenant shall deposit {deposit} as "
            f"security for the faithful performance of Tenant's obligations.\n\n"
            f"5. Permitted Use. The Premises shall be used solely for general office and "
            f"laboratory administration purposes and for no other purpose.",
            f"6. Maintenance. Landlord shall maintain the structural elements and common "
            f"areas of the building. Tenant shall maintain the interior of the Premises "
            f"in good order and repair.\n\n"
            f"7. Assignment. Tenant shall not assign this Lease or sublet any portion of "
            f"the Premises without Landlord's prior written consent, which shall not be "
            f"unreasonably withheld.\n\n"
            f"8. Insurance. Tenant shall carry commercial general liability insurance "
            f"with limits of not less than two million dollars per occurrence.",
            f"9. Default. Failure to pay rent within five (5) days after written notice "
            f"constitutes an event of default.\n\n"
            f"10. Notices. Notices to Landlord shall be sent to {landlord}, attention "
            f"{p_l}, at {notice_addr}. Notices to Tenant shall be sent to the Premises at "
            f"{premises}.\n\n"
            f"11. Holdover. Any holdover shall be a month-to-month tenancy at 150% of the "
            f"then-current base rent of {rent}.",
            f"IN WITNESS WHEREOF, the parties have executed this Lease.\n\n"
            f"LANDLORD: {landlord}\nBy: /s/ {p_l}\nName: {p_l}\nTitle: Managing Member\n\n"
            f"TENANT: {tenant}\nBy: /s/ Authorized Officer\n\n"
            f"Commencement Date: {commence}\nReference: {lease_id}",
        ],
        spans=[
            (landlord, "org"),
            (tenant, "org"),
            (p_l, "person"),
            (premises, "address"),
            (notice_addr, "address"),
            (rent, "amount"),
            (deposit, "amount"),
            (commence, "date"),
            (expire, "date"),
            (lease_id, "id"),
        ],
        negatives=[
            "OFFICE LEASE AGREEMENT",
            "Security Deposit",
            "Permitted Use",
            "month-to-month tenancy",
            "rentable square feet",
        ],
    )


def settlement_agreement() -> DocSpec:
    claimant = "Rosalind Achterberg"
    respondent = "Meridian Freight Systems Inc."
    counsel = "Javier Ortega-Ruiz"
    amount = "$487,500.00"
    case_id = "Case No. 24-CV-08831"
    date_exec = "May 9, 2025"
    email = "jortega@ortegaruizlaw.example"
    return DocSpec(
        name="settlement_agreement",
        header="SETTLEMENT AGREEMENT AND RELEASE — PRIVILEGED",
        pages=[
            f"SETTLEMENT AGREEMENT AND RELEASE\n\n"
            f"This Settlement Agreement and Release (this \"Agreement\") is entered into "
            f"by and between {claimant} (\"Claimant\") and {respondent} (\"Respondent\"), "
            f"collectively the \"Parties\", in connection with the civil action pending "
            f"as {case_id}.\n\n"
            f"RECITALS\n\n"
            f"WHEREAS, Claimant has asserted claims against Respondent arising out of a "
            f"commercial dispute; and WHEREAS, the Parties desire to fully and finally "
            f"resolve all claims without admission of liability.",
            f"1. Settlement Payment. Respondent shall pay to Claimant the total sum of "
            f"{amount} (the \"Settlement Amount\") within thirty (30) days of the "
            f"execution date of {date_exec}. Payment shall be made by wire transfer to "
            f"the client trust account of Claimant's counsel, {counsel}, who may be "
            f"reached at {email}.\n\n"
            f"2. Dismissal. Within five (5) business days of receipt of the Settlement "
            f"Amount, Claimant shall file a stipulation of dismissal with prejudice in "
            f"{case_id}.",
            f"3. Release. Upon receipt of the Settlement Amount of {amount}, Claimant, on "
            f"behalf of herself and her heirs and assigns, releases and forever "
            f"discharges Respondent from any and all claims, known or unknown.\n\n"
            f"4. No Admission. This Agreement is a compromise of disputed claims and "
            f"shall not be construed as an admission of liability by any Party.\n\n"
            f"5. Confidentiality. The Parties shall keep the terms of this Agreement "
            f"strictly confidential, except as required by law.",
            f"IN WITNESS WHEREOF, the Parties have executed this Agreement as of "
            f"{date_exec}.\n\n"
            f"CLAIMANT:\n/s/ {claimant}\n{claimant}\n\n"
            f"RESPONDENT: {respondent}\nBy: /s/ Authorized Officer\n\n"
            f"APPROVED AS TO FORM:\n/s/ {counsel}\n{counsel}, Counsel for Claimant\n"
            f"{case_id}",
        ],
        spans=[
            (claimant, "person"),
            (respondent, "org"),
            (counsel, "person"),
            (amount, "amount"),
            (case_id, "id"),
            (date_exec, "date"),
            (email, "email"),
        ],
        negatives=[
            "SETTLEMENT AGREEMENT AND RELEASE",
            "Settlement Amount",
            "dismissal with prejudice",
            "admission of liability",
        ],
    )


def loan_agreement() -> DocSpec:
    lender = "Quarrystone Capital Partners LP"
    borrower = "Verdant Mills Manufacturing Co."
    p_l = "Henrietta Boateng"
    p_b = "Marcus Lindqvist"
    principal = "$3,400,000.00"
    payment = "$71,250.00"
    account = "Account No. 4471-882019-3"
    close_date = "June 30, 2025"
    maturity = "June 30, 2030"
    phone = "(617) 555-0163"
    return DocSpec(
        name="loan_agreement",
        header="TERM LOAN AGREEMENT — EXECUTION VERSION",
        pages=[
            f"TERM LOAN AGREEMENT\n\n"
            f"This Term Loan Agreement is entered into as of {close_date} between "
            f"{lender} (\"Lender\") and {borrower} (\"Borrower\").\n\n"
            f"ARTICLE I — THE LOAN\n\n"
            f"1.1 Commitment. Subject to the terms hereof, Lender agrees to make a term "
            f"loan to Borrower in the original principal amount of {principal} (the "
            f"\"Loan\").",
            f"1.2 Disbursement. The Loan shall be disbursed in a single advance to "
            f"Borrower's operating account designated as {account}.\n\n"
            f"1.3 Repayment. Borrower shall repay the Loan in equal monthly installments "
            f"of {payment}, commencing one month after the closing date of {close_date} "
            f"and continuing until the maturity date of {maturity}, when all outstanding "
            f"amounts become due and payable in full.",
            f"ARTICLE II — REPRESENTATIONS\n\n"
            f"2.1 Organization. Borrower is duly organized, validly existing and in good "
            f"standing under the laws of its jurisdiction of organization.\n\n"
            f"2.2 Authority. The execution and delivery of this Agreement have been duly "
            f"authorized by all necessary corporate action. The officer executing this "
            f"Agreement on behalf of Borrower, {p_b}, has full authority to bind "
            f"Borrower.",
            f"ARTICLE III — COVENANTS\n\n"
            f"3.1 Financial Reporting. Borrower shall deliver to Lender, attention "
            f"{p_l} (telephone {phone}), annual audited financial statements within 120 "
            f"days after each fiscal year end.\n\n"
            f"3.2 Negative Pledge. Borrower shall not create or suffer to exist any lien "
            f"on its assets other than permitted liens.\n\n"
            f"3.3 Use of Proceeds. Proceeds of the Loan shall be used solely for working "
            f"capital and capital expenditures.",
            f"ARTICLE IV — EVENTS OF DEFAULT\n\n"
            f"4.1 Payment Default. Failure to pay any installment of {payment} within "
            f"five (5) business days of the due date.\n\n"
            f"4.2 Acceleration. Upon an event of default, Lender may declare the entire "
            f"unpaid principal balance of {principal} immediately due and payable.\n\n"
            f"4.3 Remedies Cumulative. All remedies are cumulative and not exclusive.",
            f"IN WITNESS WHEREOF, the parties have executed this Agreement as of "
            f"{close_date}.\n\n"
            f"LENDER: {lender}\nBy: /s/ {p_l}\nName: {p_l}\nTitle: Authorized Signatory\n"
            f"Phone: {phone}\n\n"
            f"BORROWER: {borrower}\nBy: /s/ {p_b}\nName: {p_b}\nTitle: Chief Financial "
            f"Officer\nDisbursement Account: {account}",
        ],
        spans=[
            (lender, "org"),
            (borrower, "org"),
            (p_l, "person"),
            (p_b, "person"),
            (principal, "amount"),
            (payment, "amount"),
            (account, "id"),
            (close_date, "date"),
            (maturity, "date"),
            (phone, "phone"),
        ],
        negatives=[
            "TERM LOAN AGREEMENT",
            "EVENTS OF DEFAULT",
            "Negative Pledge",
            "permitted liens",
            "working capital",
        ],
    )


def wrap_test_contract() -> DocSpec:
    # Narrow column forces these multi-word entities to wrap across lines,
    # exercising multi-rect location. The same person also appears on two
    # pages, exercising duplicate-occurrence disambiguation.
    person = "Alexandra Konstantinopoulos Vandermeer"
    org = "Transcontinental Maritime Logistics Corporation"
    amount = "$925,000.00"
    date_eff = "October 21, 2025"
    return DocSpec(
        name="wrap_test_contract",
        header=None,
        column_width=220,
        pages=[
            f"CONSULTING AGREEMENT\n\n"
            f"This Consulting Agreement is made as of {date_eff} between "
            f"{org} (the \"Company\") and {person} (the \"Consultant\").\n\n"
            f"1. Engagement. The Company engages the Consultant to provide strategic "
            f"advisory services with respect to international freight operations.",
            f"2. Compensation. The Company shall pay the Consultant a fixed fee of "
            f"{amount} for the engagement, payable in two equal installments.\n\n"
            f"3. Independent Contractor. The Consultant is an independent contractor "
            f"and not an employee of the Company.",
            f"IN WITNESS WHEREOF, the parties have executed this Agreement as of "
            f"{date_eff}.\n\n"
            f"COMPANY: {org}\nBy: /s/ Authorized Officer\n\n"
            f"CONSULTANT:\n/s/ {person}\n{person}",
        ],
        spans=[
            (person, "person"),
            (org, "org"),
            (amount, "amount"),
            (date_eff, "date"),
        ],
        negatives=[
            "CONSULTING AGREEMENT",
            "Independent Contractor",
            "advisory services",
        ],
    )


def services_amendment() -> DocSpec:
    org_a = "Pinewood Clinical Research Ltd."
    org_b = "Atlas Data Services GmbH"
    p_a = "Genevieve Okafor-Hale"
    matter = "Engagement ID PCR-2024-117"
    old_amount = "$640,000.00"
    new_amount = "$812,000.00"
    date_amend = "April 3, 2025"
    email = "g.okaforhale@pinewoodcr.example"
    return DocSpec(
        name="services_amendment",
        header="AMENDMENT NO. 2 — CONFIDENTIAL",
        pages=[
            f"AMENDMENT NO. 2 TO SERVICES AGREEMENT\n\n"
            f"This Amendment No. 2 (this \"Amendment\") is made as of {date_amend} by "
            f"and between {org_a} and {org_b}, and amends the Services Agreement dated "
            f"as of February 1, 2024 between the parties (the \"Original Agreement\"), "
            f"identified internally as {matter}.\n\n"
            f"1. Fee Increase. The aggregate fee cap set forth in Section 4.1 of the "
            f"Original Agreement is increased from {old_amount} to {new_amount}.",
            f"2. Notices. The notice contact for {org_a} is updated to {p_a}, email "
            f"{email}.\n\n"
            f"3. No Other Changes. Except as expressly modified by this Amendment, all "
            f"terms of the Original Agreement remain in full force and effect. In the "
            f"event of a conflict between this Amendment and the Original Agreement, "
            f"this Amendment controls.\n\n"
            f"4. Counterparts. This Amendment may be executed in counterparts, each of "
            f"which is an original.",
            f"IN WITNESS WHEREOF, the parties have executed this Amendment as of "
            f"{date_amend}.\n\n"
            f"{org_a}\nBy: /s/ {p_a}\nName: {p_a}\nTitle: VP, Strategic Partnerships\n"
            f"Reference: {matter}\n\n"
            f"{org_b}\nBy: /s/ Authorized Officer\n"
            f"Aggregate fee cap as amended: {new_amount}",
        ],
        spans=[
            (org_a, "org"),
            (org_b, "org"),
            (p_a, "person"),
            (matter, "id"),
            (old_amount, "amount"),
            (new_amount, "amount"),
            (date_amend, "date"),
            (email, "email"),
        ],
        negatives=[
            "Original Agreement",
            "full force and effect",
            "executed in counterparts",
            "February 1, 2024",
        ],
    )


def supply_agreement() -> DocSpec:
    buyer = "Glasswing Avionics Inc."
    seller = "Tidewater Composites LLC"
    p_b = "Soren Mikkelsen"
    p_s = "Carlotta Esposito-Marin"
    unit_price = "$2,340.00"
    cap = "$5,600,000.00"
    po_id = "Purchase Order Series GA-7Q"
    date_eff = "July 18, 2025"
    phone = "(757) 555-0192"
    addr = "2406 Shipyard Industrial Way, Norfolk, Virginia 23502"
    return DocSpec(
        name="supply_agreement",
        header="MASTER SUPPLY AGREEMENT",
        pages=[
            f"MASTER SUPPLY AGREEMENT\n\n"
            f"This Master Supply Agreement is entered into as of {date_eff} between "
            f"{buyer} (\"Buyer\") and {seller} (\"Seller\").\n\n"
            f"1. Supply. Seller shall manufacture and sell to Buyer composite fuselage "
            f"panels conforming to the specifications attached as Exhibit A. All orders "
            f"shall be placed under {po_id}.",
            f"2. Pricing. The unit price for conforming panels is {unit_price} per unit, "
            f"FOB Seller's facility at {addr}. Aggregate purchases under this Agreement "
            f"shall not exceed {cap} without a written amendment.\n\n"
            f"3. Delivery. Seller shall deliver within forty-five (45) days of order "
            f"acceptance. Time is of the essence.\n\n"
            f"4. Quality. Seller's contact for quality escalations is {p_s}, telephone "
            f"{phone}.",
            f"5. Warranty. Seller warrants each unit against defects in materials and "
            f"workmanship for twenty-four (24) months from delivery.\n\n"
            f"6. Inspection. Buyer may inspect units at Seller's facility at {addr} upon "
            f"reasonable notice. Buyer's supply chain contact is {p_b}.\n\n"
            f"7. Limitation. Neither party is liable for indirect or consequential "
            f"damages, except for breaches of confidentiality.",
            f"IN WITNESS WHEREOF, the parties have executed this Agreement as of "
            f"{date_eff}.\n\n"
            f"BUYER: {buyer}\nBy: /s/ {p_b}\nName: {p_b}\nTitle: VP Supply Chain\n\n"
            f"SELLER: {seller}\nBy: /s/ {p_s}\nName: {p_s}\nTitle: President\n"
            f"Unit price of record: {unit_price} under {po_id}",
        ],
        spans=[
            (buyer, "org"),
            (seller, "org"),
            (p_b, "person"),
            (p_s, "person"),
            (unit_price, "amount"),
            (cap, "amount"),
            (po_id, "id"),
            (date_eff, "date"),
            (phone, "phone"),
            (addr, "address"),
        ],
        negatives=[
            "MASTER SUPPLY AGREEMENT",
            "Exhibit A",
            "Time is of the essence",
            "consequential damages",
            "forty-five (45) days",
        ],
    )


def financial_disclosure() -> DocSpec:
    # Task #4 fixture: checksummed identifier types (SSN/ITIN, payment card,
    # IBAN, ABA routing, IP, URL, gov ID, crypto) plus checksum-failing
    # negatives. Long tokens sit on their own lines: the card/crypto/URL rules
    # do not match across line wraps.
    org = "Meridian Trust Holdings LLC"
    person = "Beatrice Mwangi"
    email = "b.mwangi@meridiantrust.example"
    intl_phone = "+44 20 7946 0958"
    ssn = "545-12-0734"
    itin = "923-84-1297"
    card = "4539 1488 0343 6467"
    iban = "GB29 NWBK 6016 1331 9268 19"
    routing = "021000021"
    passport = "Passport No. X8273645"
    dl = "Driver's License No. D4471882"
    ipv4 = "192.168.10.45"
    ipv6 = "2001:0db8:85a3::8a2e:0370:7334"
    url = "https://pay.meridian.example/w/88213"
    btc = "1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN2"
    bech32 = "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"
    eth = "0x52908400098527886E0F7030069857D2E4169EE7"
    amount = "$48,200.00"
    date_exec = "November 7, 2025"
    return DocSpec(
        name="financial_disclosure",
        header="FINANCIAL DISCLOSURE — CONFIDENTIAL",
        pages=[
            f"FINANCIAL DISCLOSURE AND WIRE INSTRUCTION EXHIBIT\n\n"
            f"This Financial Disclosure Exhibit is delivered pursuant to the credit "
            f"agreement between {org} and the undersigned principal, executed as of "
            f"{date_exec}.\n\n"
            f"1. Principal. The undersigned, attention {person}, may be reached at "
            f"{email} or by telephone at\n{intl_phone}.\n\n"
            f"2. Tax Identification. The principal's Social Security number is "
            f"{ssn}. The co-applicant holds ITIN\n{itin}.",
            f"3. Funding Account. Wire settlement shall be initiated at 12:30:45 UTC "
            f"on the closing date to the account identified below.\n\n"
            f"Beneficiary IBAN: {iban}\n"
            f"Routing No. {routing}\n"
            f"Card on file: {card}\n"
            f"Declined test card: 4539 1488 0343 6468\n"
            f"Payment portal:\n{url}\n\n"
            f"4. Settlement Amount. The aggregate settlement amount is {amount}, "
            f"payable upon confirmation of identity.",
            f"5. Identity Verification. The principal has provided\n"
            f"{passport} and\n{dl}\n"
            f"for verification purposes. Courier reference TRK88213X applies to "
            f"document returns.\n\n"
            f"6. Digital Assets. Disclosed wallet addresses:\n"
            f"BTC {btc}\n"
            f"Bech32 {bech32}\n"
            f"ETH {eth}\n"
            f"A superseded address\n"
            f"1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN3\n"
            f"failed verification and must not be used.\n\n"
            f"7. Network Access. Filings are submitted from the principal's office "
            f"network at {ipv4} or\n{ipv6} only.\n\n"
            f"IN WITNESS WHEREOF, executed as of {date_exec}.\n\n"
            f"/s/ {person}\n{person}\nPrincipal",
        ],
        spans=[
            (org, "org"),
            (person, "person"),
            (email, "email"),
            (intl_phone, "phone"),
            (ssn, "ssn"),
            (itin, "ssn"),
            (card, "credit_card"),
            (iban, "bank"),
            (routing, "bank"),
            (passport, "gov_id"),
            (dl, "gov_id"),
            (ipv4, "ip"),
            (ipv6, "ip"),
            (url, "url"),
            (btc, "crypto"),
            (bech32, "crypto"),
            (eth, "crypto"),
            (amount, "amount"),
            (date_exec, "date"),
        ],
        negatives=[
            "4539 1488 0343 6468",  # fails Luhn; 16 digits exceeds the phone cap
            "12:30:45",  # clock time, not an IPv6 address
            "1BvBMSEYstWetqTFn5Au4m4GFg7xJaNVN3",  # fails Base58Check
            "Courier reference TRK88213X",  # unlabeled alphanumeric code
        ],
    )


def noisy_defined_terms() -> DocSpec:
    # Task #13 precision fixture: dense ALL-CAPS headings + Title-Case defined
    # terms (the real-contract over-tagging patterns) around a few genuine
    # entities. The defined terms/headings are NEGATIVES — they must NOT be
    # flagged; the real party/person/email/amount must be.
    org = "Greenfield Capital Partners LLC"
    person = "Beatrice Mwangi"
    email = "b.mwangi@greenfield.example"
    amount = "$2,450,000.00"
    return DocSpec(
        name="noisy_defined_terms",
        header="MASTER SERVICES AGREEMENT — EXECUTION COPY",
        pages=[
            f"This Master Services Agreement is entered into by and between "
            f"{org} (the \"Provider\") and the client.\n\n"
            f"1. DELIVERABLES AND WORK PRODUCT\n\n"
            f"Provider shall produce the Deliverables. All Work Product, "
            f"Intellectual Property, and Confidentiality Obligations vest as set "
            f"out in the Statement of Work. Each Affiliate and its Affiliates "
            f"remain bound by the Remaining Obligations.\n\n"
            f"2. NON-COMPETE AND NON-SOLICITATION\n\n"
            f"The Services, the Term, and the Feature set are defined herein. "
            f"The primary contact is {person}, reachable at {email}.\n\n"
            f"3. COMPENSATION\n\n"
            f"Total fees shall not exceed {amount} under this Agreement.",
        ],
        spans=[
            (org, "org"),
            (person, "person"),
            (email, "email"),
            (amount, "amount"),
        ],
        negatives=[
            "DELIVERABLES AND WORK PRODUCT",
            "Work Product",
            "Deliverables",
            "Intellectual Property",
            "Confidentiality Obligations",
            "Statement of Work",
            "Affiliate",
            "Affiliates",
            "Remaining Obligations",
            "NON-COMPETE AND NON-SOLICITATION",
            "Feature",
        ],
    )


ALL_SPECS = [
    msa_acme,
    nda_two_party,
    employment_offer,
    lease_agreement,
    settlement_agreement,
    loan_agreement,
    wrap_test_contract,
    services_amendment,
    noisy_defined_terms,
    supply_agreement,
    financial_disclosure,
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_spans = 0
    total_occurrences = 0
    for make in ALL_SPECS:
        spec = make()
        pdf_path = OUT_DIR / f"{spec.name}.pdf"
        gt_path = OUT_DIR / f"{spec.name}.gt.json"
        write_pdf(spec, pdf_path)
        gt = build_gt(spec, pdf_path)
        gt_path.write_text(json.dumps(gt, indent=2) + "\n")
        n_spans = len(gt["spans"])
        n_occ = sum(o["count"] for s in gt["spans"] for o in s["occurrences"])
        total_spans += n_spans
        total_occurrences += n_occ
        print(f"{spec.name}: {len(spec.pages)} pages, {n_spans} spans, {n_occ} occurrences")
    print(f"TOTAL: {total_spans} spans, {total_occurrences} occurrences")


if __name__ == "__main__":
    main()
