# sensitive-data-eval
LLM classifier for sensitive data (PII, PCI, PHI, credentials, source code, financial data). Measures precision, recall, and false-positive rate per category on a labeled test set against a regex baseline.

## Gold labels

An LLM drafted the 80 synthetic snippets, each with an intended label. A human then labeled every snippet, and those labels are the gold standard. On the first pass they matched the intended labels on 79 of 80 snippets. The one mismatch (`c-062`, a missed Credentials label) was corrected on review.

This agreement describes the dataset, not the classifier. It suggests the snippets are fairly clear-cut, so results on messier real-world text may be lower.
