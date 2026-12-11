# SPEC: Sensitive-Data Classifier Evaluation

Small LLM classifier for sensitive data. Measures its precision, recall, and false-positive rate per category on a labeled test set, then compares it to a pattern-matching baseline. All data is synthetic.

## Categories and labeled test set

Six categories plus "none," labeled multi-label (one snippet can be PII and PCI at once). Use synthetic data only; never employer or customer data.

| Category | Example signals | Hard negatives to include |
| --- | --- | --- |
| PII | Name plus email, phone, address, or SSN | A name alone; the word "SSN" with no number |
| PCI | Card number, expiry, CVV | Test card numbers in docs (4111 1111 1111 1111); order IDs that look like cards |
| PHI | Diagnosis, medication, or treatment tied to a person | General health articles; a drug name with no patient |
| Credentials | API keys, passwords, private keys, connection strings | Placeholder keys (YOUR_API_KEY); key formats in tutorials |
| Source code | Proprietary code or internal configs | Public open-source snippets; pseudocode |
| Financial | Bank account numbers, salaries, unreleased revenue | Public earnings figures; prices on a product page |

**Terminology:** the PII category covers direct identifiers only (a name with contact details, an SSN). That's narrower than "personal data" as GDPR, the UK GDPR, and India's DPDP Act use it, which also covers pseudonymized data such as hashed emails and internal user IDs. This project scopes PII on purpose; a GDPR-strict policy pack would apply the broader definition.

**Size:** 80 snippets, 1–5 sentences each: about 10 positives per category and 20 with no category, plus 20 hard negatives (15 of the no-category snippets, and 5 positives that also carry a decoy). Mix formats: chat prompts, emails, log lines, code, CSV rows.

**How to build it:**

1. Have an LLM generate candidates per category, including hard negatives, from a short brief.
2. The human labels every snippet. Those labels are the gold standard; the LLM only drafts the text.
3. Split it: 30 snippets for **dev** (tune definitions on these) and 50 for **test** (held out, run once at the end).

**Format (JSONL, one snippet per line):**

```json
{"id": "t-031", "text": "Pt. Maria Lopez, DOB 3/2/81, started metformin 500mg", "labels": ["PII", "PHI"], "hard_negative": false, "notes": ""}
```

## Classifiers

Run two classifiers on the same snippets so the results have a comparison point.

**1. Pattern baseline (regex).** Emails, phone numbers, SSN format, card numbers with a Luhn checksum, AWS key format (`AKIA` plus 16 characters), private-key headers, and password-like assignments. There's no rule for PHI, source code, or financial data; that gap is part of the story.

**2. LLM classifier from plain-language definitions.** Each category is a short definition in a YAML file, the way a customer would write it. The model returns labels, the text span that triggered each one, and a confidence score.

```yaml
PHI:
  definition: >
    Health information about an identifiable person: a diagnosis,
    medication, test result, or treatment linked to a name, ID, or
    date of birth. General health facts with no person are not PHI.
```

Prompt shape:

```text
You label text for sensitive data. Categories and definitions:
{categories_yaml}

Return JSON only:
{"labels": [...], "evidence": {"<label>": "<exact span>"}, "confidence": {"<label>": 0.0-1.0}}
Use [] when nothing applies. Label only what the definitions cover.

Text:
{snippet}
```

Use a small, cheap model with low effort (both set in `config.yaml`). Tune only the definitions, and only against the dev set.

## Metrics and eval

Score each category separately, since one overall accuracy number hides the categories that fail.

- **Precision:** of the snippets flagged as this category, the share that really were. Low precision means false alarms, which make users turn enforcement off.
- **Recall:** of the snippets that really were this category, the share that got flagged. Low recall means leaks.
- **False-positive rate:** false alarms divided by all snippets that weren't this category.
- **Cost and latency:** dollars per 1,000 snippets and median seconds per call.

**Results table for the README** (fill it from the held-out test set):

| Category | Regex precision | Regex recall | LLM precision | LLM recall | LLM false-positive rate |
| --- | --- | --- | --- | --- | --- |
| PII |  |  |  |  |  |
| PCI |  |  |  |  |  |
| PHI | — | — |  |  |  |
| Credentials |  |  |  |  |  |
| Source code | — | — |  |  |  |
| Financial | — | — |  |  |  |

**Error analysis:** list the five worst misses and five worst false alarms, each with a one-line reason (for example, "tutorial key flagged as a real credential").

**Ship decision:** propose a threshold per category, for example, enforce only where precision is at least 0.95, and run everything else in Monitor mode.

## Optional: MCP server

Wrap the classifier as a small MCP server with the Python MCP SDK, then connect it to Claude Desktop or Claude Code.

- `classify_text(text)` returns labels, evidence spans, and confidence.
- `category_metrics(category)` returns that category's measured precision and recall from the last eval run.

Demo: ask an agent to check a draft message before sending it, and it calls `classify_text` first.

## Repo layout and stack

Python 3.11, the Anthropic SDK, pydantic for the JSON output, pandas, and scikit-learn for metrics.

```text
sensitive-data-eval/
  README.md              # goal, results table, ship thresholds, what I learned
  SPEC.md                # this file
  config.yaml            # model, effort, seed, split sizes
  data/categories.yaml   # plain-language definitions
  data/dev.jsonl         # 30 snippets for tuning
  data/test.jsonl        # 50 held-out snippets
  classifiers/regex_baseline.py
  classifiers/llm_classifier.py
  eval/run_eval.py       # runs both classifiers, writes metrics
  eval/results/          # metrics CSV and error-analysis markdown
  mcp_server.py          # optional

Keep the API key in an environment variable (`ANTHROPIC_API_KEY` in `.env`), never in the repo. All data is synthetic.
