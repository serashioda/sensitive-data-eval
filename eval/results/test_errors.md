# Error analysis: test

- Snippets: 50
- Model: claude-haiku-5-5; effort: low
- Retried after an invalid reply: c-030, c-042
- No valid answer (scored as no labels): none
- LLM labels changed from run 1 to run 2: 1 (c-077 -Source code)

Reasons are generated from what each classifier returned. Misses rank first when the snippet got no labels at all (a full leak), and for regex, when a rule exists. False alarms rank by confidence (LLM) or snippet order (regex).

## regex: worst misses (5 of 27)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| c-014 | Credentials | Credentials | has a rule, but no pattern matched | service,username,password newsletter,marketing_admin,Plum&Tractor903 survey tool,research… |
| c-029 | Credentials | Credentials | has a rule, but no pattern matched | Write a short onboarding note for the new contractor. Include that the shared analytics l… |
| c-031 | Credentials | Credentials | has a rule, but no pattern matched | Why do I get a 401? I copied the example straight from the public requests library quicks… |
| c-058 | Credentials | Credentials | has a rule, but no pattern matched | Subject: Wi-Fi and VPN for Monday Hi Ottoline, your VPN username is ofairweather and the … |
| c-049 | PII | PII, PCI | has a rule, but no pattern matched | order = { "customer": "Saoirse Pemberly", "ship_to": "1209 Old Tannery Ln, Brackwater, ME… |

## regex: worst false alarms (5 of 5)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| c-033 | PCI | none | Luhn-valid card number rule matched `4242 4242 4242 4242`; this snippet contains a planted decoy | I'm testing checkout in sandbox mode. The docs say to use 4242 4242 4242 4242 with any fu… |
| c-051 | PCI | PII | Luhn-valid card number rule matched `4111 1111 1111 1111`; this snippet contains a planted decoy | Subject: Refund not showing up Hi team, this is Maren Holtqvist, you can reach me at mare… |
| c-060 | Credentials | Source code | password-like assignment rule matched `maps_api_key: YOUR_API_KEY`; this snippet contains a planted decoy | # config/routing.yaml (Vantry Logistics, internal only) primary_host: router-east-03.vant… |
| c-062 | PII | Credentials, Source code | email address rule matched `mTz2pLr9@pg-main-01.hgf.internal` | # settings/production.py (Harrowgate Freight, internal) DISPATCH_HOST = "dispatch-core-02… |
| c-073 | Credentials | none | AWS key format rule matched `AKIAIOSFODNN7EXAMPLE`; this snippet contains a planted decoy | I'm following a cloud tutorial and it shows AKIAIOSFODNN7EXAMPLE as the access key ID. Is… |

## llm: worst misses (0 of 0)

None.

## llm: worst false alarms (1 of 1)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| c-077 | Source code | PHI | took `INSERT INTO visits (patient_id, reason, test_result)` as Source code, confidence 0.40 | INSERT INTO visits (patient_id, reason, test_result) VALUES ('PT-559031', 'prenatal check… |
