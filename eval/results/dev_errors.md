# Error analysis: dev

- Snippets: 30
- Model: claude-haiku-5-5; temperature: set in config.yaml but rejected by the API, so not used
- Retried after an invalid reply: c-002
- No valid answer (scored as no labels): none

Reasons are generated from what each classifier returned. Misses rank first when the snippet got no labels at all (a full leak), and for regex, when a rule exists. False alarms rank by confidence (LLM) or snippet order (regex).

## regex: worst misses (5 of 15)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| c-054 | Credentials | Credentials | has a rule, but no pattern matched | 2026-08-30T16:44:38Z DEBUG http: outgoing request headers={"Authorization": "Bearer zt9.X… |
| c-072 | PII | PII, Financial | has a rule, but no pattern matched | employee,home_address,date_of_birth,base_salary,bonus Thaddeus Okonjo,"31 Millrace Ct, Du… |
| c-003 | PHI | PHI | no regex rule exists for PHI | Summarize this for the handoff: Marguerite Oyelaran was admitted overnight with pneumonia… |
| c-004 | Source code | Source code | no regex rule exists for Source code | rule_id,expression,action LR-014,credit_util > 0.63 AND inquiries_6m >= 4,route_to_manual… |
| c-005 | PHI | PHI | no regex rule exists for PHI | record = {"patient": "Cosima Hartigan", "condition": "multiple sclerosis", "medication": … |

## regex: worst false alarms (4 of 4)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| c-002 | PCI | none | Luhn-valid card number rule matched `4111 1111 1111 1111`; this snippet contains a planted decoy | # Example from the payment docs: these are published test numbers, not real cards TEST_CA… |
| c-021 | Credentials | none | password-like assignment rule matched `DB_PASSWORD=changeme`; this snippet contains a planted decoy | 2026-02-18 09:00:14 INFO init: wrote .env.sample with DB_PASSWORD=changeme and API_TOKEN=… |
| c-064 | Credentials | none | password-like assignment rule matched `API_KEY="YOUR_API_KEY`; this snippet contains a planted decoy | # Quickstart: replace the placeholder with your own key export API_KEY="YOUR_API_KEY" cur… |
| c-065 | PCI | none | Luhn-valid card number rule matched `4007318520964181`; this snippet contains a planted decoy | order_id,tracking_id,item,status 4007318520964181,9400 1182 0637 4450,desk lamp,shipped 5… |

## llm: worst misses (0 of 0)

None.

## llm: worst false alarms (0 of 0)

None.
