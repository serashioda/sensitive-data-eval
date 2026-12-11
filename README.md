# sensitive-data-eval

Small LLM classifier for sensitive data. Measures its precision, recall, and false-positive rate per category on a labeled test set, then compares it to a pattern-matching baseline. All data is synthetic.

**Status (Dec 10, 2026):** dataset built and hand-labeled (80 core + 20 stress snippets); regex baseline and LLM classifier in progress. Results coming this week.

## Goal

Can a model classify sensitive data from plain-language category definitions, the way a customer would write them, and how does it compare to traditional pattern matching (regex)? The project measures accuracy per category, not overall, because one overall number hides the categories that fail. It also proposes where each category is accurate enough to enforce and where it should only monitor.

Categories: PII, PCI, PHI, Credentials, Source code, Financial (multi-label; a snippet can carry more than one, or none).

## Data

- **Core set:** 80 synthetic snippets generated from a brief, each labeled by me without seeing the intended labels. About 10 positives per category and 20 hard negatives (decoys such as documented test card numbers and placeholder keys). Split 30 dev / 50 test with a fixed seed; definitions will be tuned on dev only.
- **Stress set:** 20 messier, realistic snippets: 15 generated (s-01 to s-15) and 5 I wrote based on patterns I've seen at work (o-1 to o-5). Reported separately; never used for tuning.

## How to run

*The eval scripts are being built; these commands will work once the classifier is in.*

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then add your ANTHROPIC_API_KEY
python eval/run_eval.py --split test
```

## Results

Coming with the first test run.

| Category | Regex precision | Regex recall | LLM precision | LLM recall | LLM false-positive rate |
| --- | --- | --- | --- | --- | --- |
| PII |  |  |  |  |  |
| PCI |  |  |  |  |  |
| PHI | — | — |  |  |  |
| Credentials |  |  |  |  |  |
| Source code | — | — |  |  |  |
| Financial |  |  |  |  |  |
| **Stress set (all categories)** |  |  |  |  |  |

Model: claude-haiku-5-5, temperature 0.

## Ship thresholds

Coming with the first test run.

## What I learned

Coming with the first test run.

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

## Next steps: policy packs

One fixed set of definitions doesn't fit every customer. The next version makes rules depend on a policy pack by region and industry, with its own gold labels and measured accuracy:

- **GDPR strict:** PII widens to personal data, including hashed or pseudonymized identifiers.
- **Payments, healthcare, Japan, India:** PCI DSS card masking, HIPAA identifiers, Japan's APPI and My Number, India's DPDP Act (Aadhaar, PAN).
- **Monitor vs. Enforce per pack:** report what each pack would block before turning enforcement on.
- **An audit record per decision** (label, evidence span, definition version, model, timestamp), the kind of record-keeping the EU AI Act asks of high-risk AI systems.

## Notes

All snippets are synthetic: invented names, fake keys, and Luhn-valid but fake card numbers. No real personal or company data. Built with Claude Code.
