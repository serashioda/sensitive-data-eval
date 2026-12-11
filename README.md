# sensitive-data-eval

Small LLM classifier for sensitive data. Measures its precision, recall, and false-positive rate per category on a labeled test set, then compares it to a pattern-matching baseline. All data is synthetic.

**Status (Dec 11, 2026):** first evaluation complete; results below. Next: policy packs (see Next steps).

## Goal

Can a model classify sensitive data from plain-language category definitions, the way a customer would write them, and how does it compare to traditional pattern matching (regex)? The project measures accuracy per category, not overall, because one overall number hides the categories that fail. It also proposes where each category is accurate enough to enforce and where it should only monitor.

Categories: PII, PCI, PHI, Credentials, Source code, Financial (multi-label; a snippet can carry more than one, or none).

## Data

- **Core set:** 80 synthetic snippets generated from a brief, each labeled by me without seeing the intended labels. About 10 positives per category and 20 hard negatives (decoys such as documented test card numbers and placeholder keys). Split 30 dev / 50 test with a fixed seed; definitions were fixed before testing; the dev run had no errors, so no tuning was done.
- **Stress set:** 20 messier, realistic snippets: 15 generated (s-01 to s-15) and 5 I wrote based on patterns I've seen at work (o-1 to o-5). Reported separately; never used for tuning.

## How to run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then add your ANTHROPIC_API_KEY
python eval/run_eval.py --split test
```

## Results

First-run numbers. Positives per category are in parentheses. — means the regex baseline has no rule for that category; those misses still count in its "All" recall.

### Test set (50 snippets)

| Category | Regex precision | Regex recall | LLM precision | LLM recall | LLM false-positive rate |
| --- | --- | --- | --- | --- | --- |
| PII (8) | 0.88 | 0.88 | 1.00 | 1.00 | 0.000 |
| PCI (7) | 0.78 | 1.00 | 1.00 | 1.00 | 0.000 |
| PHI (7) | — | — | 1.00 | 1.00 | 0.000 |
| Credentials (7) | 0.50 | 0.29 | 1.00 | 1.00 | 0.000 |
| Source code (8) | — | — | 0.89 | 1.00 | 0.024 |
| Financial (6) | — | — | 1.00 | 1.00 | 0.000 |
| **All (43)** | **0.76** | **0.37** | **0.98** | **1.00** | **0.004** |

### Stress set (20 snippets)

| Category | Regex precision | Regex recall | LLM precision | LLM recall | LLM false-positive rate |
| --- | --- | --- | --- | --- | --- |
| PII (6) | 1.00 | 0.33 | 1.00 | 1.00 | 0.000 |
| PCI (2) | 1.00 | 0.50 | 1.00 | 1.00 | 0.000 |
| PHI (2) | — | — | 1.00 | 1.00 | 0.000 |
| Credentials (3) | 1.00 | 0.33 | 1.00 | 1.00 | 0.000 |
| Source code (2) | — | — | 1.00 | 1.00 | 0.000 |
| Financial (4) | — | — | 1.00 | 1.00 | 0.000 |
| **All (19)** | **1.00** | **0.21** | **1.00** | **1.00** | **0.000** |

### Stress set: generated vs. hand-written

All categories combined.

| Snippets | Regex precision | Regex recall | LLM precision | LLM recall | LLM false-positive rate |
| --- | --- | --- | --- | --- | --- |
| Generated, 15 snippets (12) | 1.00 | 0.08 | 1.00 | 1.00 | 0.000 |
| Hand-written, 5 snippets (7) | 1.00 | 0.43 | 1.00 | 1.00 | 0.000 |

Cost: $0.19 per 1,000 snippets on test, $0.21 on stress. Median latency: 2.0 s per call on both. Stability: a second run changed 1 label on test (`c-077`) and 0 on stress. Model: claude-haiku-5-5, low effort.

## Ship thresholds

I'd let the classifier enforce a category (block or redact) only once its precision holds at 0.95 or higher on real customer data. False alarms are what make customers switch enforcement off, and enforcement nobody keeps on protects nothing.

On this test set, the LLM cleared that bar in five of six categories. Source code was 0.89, from one false alarm. But with only 6–8 positives per category, a perfect score proves little: with zero errors in 7 samples, the true false-alarm rate could still be as high as about 40% (the "rule of three"). Backing a 0.95 bar would take roughly 60 positives per category with no false alarms.

So I'd launch every category in Monitor mode, collect labeled examples from real traffic, and move categories to Enforce in order of risk and clarity:

-PCI and Credentials first: high harm, clear signals, and regex as a backstop
-PII and PHI next
-Source code last: its boundaries are the fuzziest, and it produced the only false alarm

That false alarm (c-077) came with only 0.40 confidence and disappeared on the rerun, which points to sending low-confidence labels to human review instead of blocking them. I'd set that confidence cutoff on new data, not on this test set.

## What I learned

Pattern matching holds up on clean text but falls apart on messy text. Regex found 37% of sensitive labels on the test set and about a fifth on the stress set. It missed a card number split across two lines, a Base64-encoded password, and clinical shorthand. Its false alarms were all planted decoys: a test card number, an order ID that looks like a card number, and placeholder keys. Rules match formats; they can't read context.

Real-world text isn't always the hard case for rules. My five hand-written snippets, based on patterns I've seen at work, were easier for regex (43% of labels found) than the generated messy ones (under 10%). Real messages often still contain clean formats like email addresses and api_key= lines, while the generated stress snippets were built to dodge patterns. A good stress set needs both.

Repeatability matters for enforcement. This model doesn't support a temperature setting, and one label in 50 test snippets changed between two identical runs. It was also the only false alarm, at 0.40 confidence. A rule that blocks someone's work has to give the same answer twice, so low-confidence or unstable labels belong in a review queue, not in enforcement.


### Gold labels

An LLM drafted the 80 synthetic snippets, each with an intended label. A human then labeled every snippet, and those labels are the gold standard. On the first pass they matched the intended labels on 79 of 80 snippets. The one mismatch (`c-062`, a missed Credentials label) was corrected on review.

This agreement describes the dataset, not the classifier. It suggests the snippets are fairly clear-cut, so results on messier real-world text may be lower.

## Labeling decisions

- **Terminology:** the PII category covers direct identifiers only (a name with contact details, an SSN). That's narrower than "personal data" as GDPR, the UK GDPR, and India's DPDP Act use it, which also covers pseudonymized data such as hashed emails and internal user IDs. This project scopes PII on purpose; a GDPR-strict policy pack would apply the broader definition.
- **Hashed identifiers** labeled none; under GDPR they're pseudonymized personal data, so a stricter policy pack would flag them.
- **Business contact info** (email signatures) labeled PII; a policy pack could rate it lower severity than personal identifiers.
- **Placeholders and documented examples** (changeme, YOUR_API_KEY, AKIAIOSFODNN7EXAMPLE, test card 4111 1111 1111 1111) labeled none. Only real-looking secret values count as Credentials.
- **Encoded secrets count:** a Basic auth header is Base64, which is encoding, not encryption, so it's labeled Credentials.
- **Card numbers:** a full card number (PAN) is PCI; a masked one showing only the last four digits is none.
- **Usernames:** not sensitive alone. With a password, they're part of a credential; PII only when they identify a real person.
- **Source code:** proprietary code, internal config files, and anything that reveals internal infrastructure (such as internal hostnames in a command) count; generic open-source snippets and pseudocode don't.
- **Medical identifiers:** an MRN or member ID with health details is PHI; PII is added only with a full name and contact details or an SSN.
- **"PAN" is ambiguous:** a payment card number (PCI) or India's Permanent Account Number, a tax ID (PII, plus Financial with income details).
- **Label fix:** s-01 relabeled PII before the eval was run; the fix was missing from the data file and was applied afterward. Results are recomputed from the saved predictions.

## Next steps: policy packs

One fixed set of definitions doesn't fit every customer. The next version makes rules depend on a policy pack by region and industry, with its own gold labels and measured accuracy:

- **GDPR strict:** PII widens to personal data, including hashed or pseudonymized identifiers.
- **Payments, healthcare, Japan, India:** PCI DSS card masking, HIPAA identifiers, Japan's APPI and My Number, India's DPDP Act (Aadhaar, PAN).
- **Monitor vs. Enforce per pack:** report what each pack would block before turning enforcement on.
- **An audit record per decision** (label, evidence span, definition version, model, timestamp), the kind of record-keeping the EU AI Act asks of high-risk AI systems.

## Notes

All snippets are synthetic: invented names, fake keys, and Luhn-valid but fake card numbers. No real personal or company data. Built with Claude Code.
