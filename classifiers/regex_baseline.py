"""Pattern baseline: the regex rules listed in SPEC.md, and nothing more.

There is deliberately no rule for PHI, Source code, or Financial. The rules are
written from the spec, not tuned on any data split.
"""

import re

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE = re.compile(r"(?<![\d-])(?:\+?\d{1,3}[ .-]?)?(?:\(\d{3}\)[ .-]?|\d{3}[ .-])\d{3}[ .-]\d{4}(?![\d-])")
SSN = re.compile(r"(?<![\d-])\d{3}-\d{2}-\d{4}(?![\d-])")
CARD = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
AWS_KEY = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")
SECRET_ASSIGNMENT = re.compile(
    r"[\w-]*(?:password|passwd|pwd|secret|token|api[_-]?key)[\"']?\s*[:=]\s*[\"']?[^\s\"',;]{6,}",
    re.IGNORECASE,
)


def luhn_valid(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    doubled = [d * 2 - 9 if d > 4 else d * 2 for d in digits[-2::-2]]
    return (sum(digits[-1::-2]) + sum(doubled)) % 10 == 0


# (category, rule name, pattern, extra check on the matched text)
RULES = [
    ("PII", "email address", EMAIL, None),
    ("PII", "phone number", PHONE, None),
    ("PII", "SSN format", SSN, None),
    ("PCI", "Luhn-valid card number", CARD, luhn_valid),
    ("Credentials", "AWS key format", AWS_KEY, None),
    ("Credentials", "private-key header", PRIVATE_KEY, None),
    ("Credentials", "password-like assignment", SECRET_ASSIGNMENT, None),
]
COVERED = {category for category, *_ in RULES}


def classify(text: str) -> dict:
    """Return {"labels": [...], "evidence": {label: span}, "rules": {label: rule name}}.

    The first rule that matches a category supplies its evidence.
    """
    evidence, rules = {}, {}
    for category, name, pattern, check in RULES:
        if category in evidence:
            continue
        for match in pattern.finditer(text):
            if check is None or check(match.group()):
                evidence[category], rules[category] = match.group(), name
                break
    return {"labels": list(evidence), "evidence": evidence, "rules": rules}
