# Contract regression fixtures

Fixed inputs for `tests/test_regression_contract_redact.py` (`make regress`).

| File | Origin |
| --- | --- |
| `contract_en_ko.docx` | `qa-runs/DD-2026-10-03-contract/output-en-ko.docx` (EN source + KO draft, 169-row table) |
| `contract_ko_en.docx` | `qa-runs/DD-2026-10-03-contract/output-ko-en.docx` (KO source + EN draft, 169-row table) |

Both are bilingual translation tables of a public SEC filing: Master
Commercial Services Agreement (Exhibit 10.51), inVentiv Commercial Services,
LLC (Syneos Health) and VBI Vaccines Inc., 2019,
<https://www.sec.gov/Archives/edgar/data/764195/000149315221005171/ex10-51.htm>.
No confidential client material.

Before 66056da the headless `redactor redact` export of both files was
refused with `verification_failed`: accepted surfaces still extracted from the
PDF proof inside longer tokens (`EMA`, `PHI`, `CLIENT`, `WORK ORDER`,
`third party vendor`, plus extra `당사자` / `비용` hits). The test also re-reads
the outputs for the QA-reported surfaces `마케팅법` and `상업적`. Do not edit
these files; add new fixtures instead.
