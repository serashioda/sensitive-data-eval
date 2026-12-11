"""LLM classifier driven by the plain-language definitions in data/categories.yaml.

Model and effort come from config.yaml. Each reply is validated with
pydantic; an invalid reply gets one retry that includes the validation error.
"""

import time
from dataclasses import dataclass, field
from pathlib import Path

import anthropic
import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator, model_validator

ROOT = Path(__file__).resolve().parent.parent
MAX_TOKENS = 4096  # thinking counts toward this, so leave room beyond the short JSON

# USD per million tokens (input, output), for prompts up to 100K tokens.
PRICES = {"claude-haiku-5-5": (0.10, 0.50)}

PROMPT = """\
You label text for sensitive data. Categories and definitions:
{categories_yaml}
Return JSON only:
{{"labels": [...], "evidence": {{"<label>": "<exact span>"}}, "confidence": {{"<label>": 0.0-1.0}}}}
Use [] when nothing applies. Label only what the definitions cover.

Text:
{snippet}"""

RETRY = """

Your previous reply was not valid: {error}
Return only the JSON object described above."""


def load_categories() -> dict[str, str]:
    raw = yaml.safe_load((ROOT / "data" / "categories.yaml").read_text(encoding="utf-8"))
    return {name: entry["definition"].strip() for name, entry in raw.items()}


class Classification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    labels: list[str]
    evidence: dict[str, str]
    confidence: dict[str, float]

    @field_validator("labels")
    @classmethod
    def known_and_unique(cls, labels: list[str]) -> list[str]:
        unknown = set(labels) - set(load_categories())
        if unknown:
            raise ValueError(f"unknown labels: {sorted(unknown)}")
        if len(set(labels)) != len(labels):
            raise ValueError("duplicate labels")
        return labels

    @model_validator(mode="after")
    def every_label_supported(self) -> "Classification":
        for name in ("evidence", "confidence"):
            if set(getattr(self, name)) != set(self.labels):
                raise ValueError(f"{name} must have exactly one entry per label")
        if any(not 0 <= score <= 1 for score in self.confidence.values()):
            raise ValueError("confidence must be between 0 and 1")
        return self


@dataclass
class LLMResult:
    labels: list[str] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)
    confidence: dict[str, float] = field(default_factory=dict)
    latencies: list[float] = field(default_factory=list)  # seconds, one per API call
    input_tokens: int = 0
    output_tokens: int = 0
    error: str | None = None  # set when no valid answer came back


def strip_fence(reply: str) -> str:
    reply = reply.strip()
    if reply.startswith("```") and reply.endswith("```"):
        reply = reply.strip("`").strip().removeprefix("json")
    return reply.strip()


class LLMClassifier:
    def __init__(self) -> None:
        load_dotenv(ROOT / ".env")
        config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
        self.model = config["model"]
        self.effort = config["effort"]
        self.client = anthropic.Anthropic()  # retries rate limits and network errors itself
        definitions = {n: {"definition": d} for n, d in load_categories().items()}
        self.categories_yaml = yaml.safe_dump(definitions, sort_keys=False, width=80)

    def _call(self, prompt: str, result: LLMResult) -> anthropic.types.Message:
        start = time.perf_counter()
        message = self.client.messages.create(
            model=self.model,
            max_tokens=MAX_TOKENS,
            output_config={"effort": self.effort},
            messages=[{"role": "user", "content": prompt}],
        )
        result.latencies.append(time.perf_counter() - start)
        result.input_tokens += message.usage.input_tokens
        result.output_tokens += message.usage.output_tokens
        return message

    def classify(self, text: str) -> LLMResult:
        result = LLMResult()
        base = PROMPT.format(categories_yaml=self.categories_yaml, snippet=text)
        prompt = base
        for _ in range(2):  # first try plus one retry
            message = self._call(prompt, result)
            if message.stop_reason == "refusal":
                result.error = "model refused"
                return result
            reply = "".join(b.text for b in message.content if b.type == "text")
            try:
                answer = Classification.model_validate_json(strip_fence(reply))
            except ValidationError as e:
                result.error = "; ".join(err["msg"] for err in e.errors())
                if message.stop_reason == "max_tokens":
                    result.error = f"reply cut off at {MAX_TOKENS} tokens"
                prompt = base + RETRY.format(error=result.error)
                continue
            result.labels = answer.labels
            result.evidence = answer.evidence
            result.confidence = answer.confidence
            result.error = None
            return result
        return result

    def cost(self, result: dict) -> float:
        """USD for one snippet, retries included."""
        price_in, price_out = PRICES[self.model]
        return (result["input_tokens"] * price_in + result["output_tokens"] * price_out) / 1_000_000
