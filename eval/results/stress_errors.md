# Error analysis: stress

- Snippets: 20
- Model: claude-haiku-5-5; effort: low
- Retried after an invalid reply: none
- No valid answer (scored as no labels): none
- LLM labels changed from run 1 to run 2: 0
- Rescored from the saved run 1 predictions after the s-01 label fix (none to PII); the model was not rerun

Reasons are generated from what each classifier returned. Misses rank first when the snippet got no labels at all (a full leak), and for regex, when a rule exists. False alarms rank by confidence (LLM) or snippet order (regex).

## regex: worst misses (5 of 15)

| id | Category | Gold | Reason | Text |
| --- | --- | --- | --- | --- |
| s-01 | PII | PII | has a rule, but no pattern matched | @kmorita can u resend the shipping addr for the Tanaka acct? it's 3-14-2 Jingumae, Shibuy… |
| s-02 | PII | PII | has a rule, but no pattern matched | 顧客: 佐藤 美咲様 / 電話 090-4417-2286 / マイナンバー 4829 1736 5021（本人確認済） |
| s-04 | PCI | PCI | has a rule, but no pattern matched | card is 4929 0371 5846 2210 exp 09/28, cvv on the back is 7 1 4 |
| s-06 | Credentials | Credentials, Source code | has a rule, but no pattern matched | curl -H 'Authorization: Basic ZGVwbG95OkhvdXNlQm9hdDQ0IQ==' https://builds.kestrel.intern… |
| s-11 | Credentials | Credentials, Source code | has a rule, but no pattern matched | def route_score(load): # TODO rm before merge: tmp svc token hgf_svc_7Rk2Lp9Qz4Wm return … |

## regex: worst false alarms (0 of 0)

None.

## llm: worst misses (0 of 0)

None.

## llm: worst false alarms (0 of 0)

None.
