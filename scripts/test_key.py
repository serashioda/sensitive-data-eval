"""Smoke test: load ANTHROPIC_API_KEY from .env, make one call with the
model named in config.yaml, and print the reply.

Usage (from the repo root or anywhere):
    python scripts/test_key.py
"""

import os
import sys
from pathlib import Path

import anthropic
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY not found in .env or environment.", file=sys.stderr)
        return 1

    with open(ROOT / "config.yaml") as f:
        config = yaml.safe_load(f)
    model = config["model"]

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    try:
        response = client.messages.create(
            model=model,
            max_tokens=64,
            messages=[{"role": "user", "content": "Reply with a short greeting."}],
        )
    except anthropic.APIError as e:
        print(f"API call failed ({type(e).__name__}): {e}", file=sys.stderr)
        return 1

    reply = "".join(block.text for block in response.content if block.type == "text")
    print(f"Model: {response.model}")
    print(f"Reply: {reply}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
