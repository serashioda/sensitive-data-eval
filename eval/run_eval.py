"""Run the regex baseline and the LLM classifier on one split and score both.

Usage:
    python eval/run_eval.py --split dev
    python eval/run_eval.py --split test --runs 2   # run 1 is the result; run 2 checks stability

Tune definitions on dev only. Run test once, at the end.

Writes to eval/results/:
    <split>_metrics.csv        per-category metrics, cost, and latency
    <split>_errors.md          five worst misses and false alarms per classifier
    <split>_predictions.jsonl  raw predictions, so errors can be checked without a rerun
    <split>_predictions_run2.jsonl  the same for repeat runs
    stress_metrics_by_source.csv    stress only: generated (s-) vs hand-written (o-)
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifiers import regex_baseline  # noqa: E402
from classifiers.llm_classifier import LLMClassifier, load_categories  # noqa: E402

RESULTS = ROOT / "eval" / "results"
ALL = "All (micro)"


def ratio(top: int, bottom: int) -> float | None:
    return top / bottom if bottom else None


def score(name: str, rows: list[dict], categories: list[str], cost: float, latency: float) -> list[dict]:
    out, totals = [], dict.fromkeys(("tp", "fp", "fn", "tn"), 0)
    for category in categories + [ALL]:
        if category == ALL:
            n = totals
        else:
            pairs = [(category in r["gold"], category in r[name]["labels"]) for r in rows]
            n = {"tp": pairs.count((True, True)), "fp": pairs.count((False, True)),
                 "fn": pairs.count((True, False)), "tn": pairs.count((False, False))}
            totals = {k: totals[k] + n[k] for k in totals}
        out.append({
            "classifier": name, "category": category, "positives": n["tp"] + n["fn"], **n,
            "precision": ratio(n["tp"], n["tp"] + n["fp"]),
            "recall": ratio(n["tp"], n["tp"] + n["fn"]),
            "false_positive_rate": ratio(n["fp"], n["fp"] + n["tn"]),
            "cost_per_1k_usd": cost, "median_latency_s": latency,
        })
    return out


def quote(text: str, limit: int = 90) -> str:
    text = " ".join(text.split()).replace("|", "\\|").replace("`", "'")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def miss_reason(name: str, row: dict, category: str) -> str:
    got = row[name]
    if got.get("error"):
        return f"no valid answer: {got['error']}"
    if name == "regex":
        return ("has a rule, but no pattern matched" if category in regex_baseline.COVERED
                else f"no regex rule exists for {category}")
    if not got["labels"]:
        return "returned no labels"
    return "returned only " + "; ".join(f"{c} (`{quote(got['evidence'][c], 50)}`)" for c in got["labels"])


def alarm_reason(name: str, row: dict, category: str) -> str:
    got = row[name]
    span = f"`{quote(got['evidence'][category], 60)}`"
    if name == "regex":
        reason = f"{got['rules'][category]} rule matched {span}"
    else:
        reason = f"took {span} as {category}, confidence {got['confidence'][category]:.2f}"
    return reason + ("; this snippet contains a planted decoy" if row["hard_negative"] else "")


def errors_markdown(split: str, rows: list[dict], categories: list[str], notes: list[str]) -> str:
    lines = [f"# Error analysis: {split}", "", *notes, "",
             "Reasons are generated from what each classifier returned. Misses rank first when the "
             "snippet got no labels at all (a full leak), and for regex, when a rule exists. "
             "False alarms rank by confidence (LLM) or snippet order (regex)."]
    for name in ("regex", "llm"):
        misses = [(r, c) for r in rows for c in categories if c in r["gold"] and c not in r[name]["labels"]]
        alarms = [(r, c) for r in rows for c in categories if c not in r["gold"] and c in r[name]["labels"]]
        misses.sort(key=lambda m: (name == "regex" and m[1] not in regex_baseline.COVERED,
                                   bool(m[0][name]["labels"])))
        if name == "llm":
            alarms.sort(key=lambda a: -a[0][name]["confidence"][a[1]])
        for title, found, reason in (("misses", misses, miss_reason), ("false alarms", alarms, alarm_reason)):
            lines += ["", f"## {name}: worst {title} ({min(5, len(found))} of {len(found)})", ""]
            if not found:
                lines.append("None.")
                continue
            lines += ["| id | Category | Gold | Reason | Text |", "| --- | --- | --- | --- | --- |"]
            lines += [f"| {r['id']} | {c} | {', '.join(r['gold']) or 'none'} | {reason(name, r, c)} | {quote(r['text'])} |"
                      for r, c in found[:5]]
    return "\n".join(lines) + "\n"


def show(metrics: pd.DataFrame, categories: list[str]) -> None:
    def cell(value) -> str:
        return "n/a" if pd.isna(value) else f"{value:.2f}"

    table = []
    by = metrics.set_index(["classifier", "category"])
    for category in categories + [ALL]:
        regex, llm = by.loc[("regex", category)], by.loc[("llm", category)]
        has_rule = category == ALL or category in regex_baseline.COVERED
        table.append({
            "Category": category, "Positives": llm["positives"],
            "Regex precision": cell(regex["precision"]) if has_rule else "—",
            "Regex recall": cell(regex["recall"]) if has_rule else "—",
            "Regex FPR": cell(regex["false_positive_rate"]) if has_rule else "—",
            "LLM precision": cell(llm["precision"]), "LLM recall": cell(llm["recall"]),
            "LLM FPR": cell(llm["false_positive_rate"]),
        })
    print(pd.DataFrame(table).to_string(index=False))


def run_once(snippets: list[dict], classifier: LLMClassifier, path: Path) -> tuple[list[dict], list[float]]:
    """Classify every snippet, saving each raw prediction as it arrives."""
    rows, regex_times = [], []
    with open(path, "w", encoding="utf-8") as f:
        for i, s in enumerate(snippets, 1):
            print(f"\r{path.stem}: {i}/{len(snippets)}", end="", file=sys.stderr, flush=True)
            start = time.perf_counter()
            regex = regex_baseline.classify(s["text"])
            regex_times.append(time.perf_counter() - start)
            llm = classifier.classify(s["text"])
            rows.append({"id": s["id"], "text": s["text"], "gold": s["labels"],
                         "hard_negative": s["hard_negative"], "regex": regex, "llm": vars(llm)})
            f.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
            f.flush()
    print(file=sys.stderr)
    return rows, regex_times


def compute_metrics(rows: list[dict], regex_times: list[float], categories: list[str],
                    classifier: LLMClassifier) -> pd.DataFrame:
    cost = 1000 * sum(classifier.cost(r["llm"]) for r in rows) / len(rows)
    latency = statistics.median(t for r in rows for t in r["llm"]["latencies"])
    return pd.DataFrame(score("regex", rows, categories, 0.0, statistics.median(regex_times))
                        + score("llm", rows, categories, cost, latency))


def label_changes(first: list[dict], second: list[dict]) -> list[str]:
    """One entry per LLM label added or dropped between two runs."""
    changes = []
    for a, b in zip(first, second, strict=True):
        before, after = set(a["llm"]["labels"]), set(b["llm"]["labels"])
        changes += [f"{a['id']} +{c}" for c in sorted(after - before)]
        changes += [f"{a['id']} -{c}" for c in sorted(before - after)]
    return changes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", required=True, choices=["dev", "test", "stress"])
    parser.add_argument("--runs", type=int, default=1, help="repeat runs; run 1 is always the reported result")
    args = parser.parse_args()
    split = args.split

    path = ROOT / "data" / f"{split}.jsonl"
    snippets = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    categories = list(load_categories())
    classifier = LLMClassifier()
    RESULTS.mkdir(parents=True, exist_ok=True)

    rows, regex_times = run_once(snippets, classifier, RESULTS / f"{split}_predictions.jsonl")
    metrics = compute_metrics(rows, regex_times, categories, classifier)
    metrics.to_csv(RESULTS / f"{split}_metrics.csv", index=False, float_format="%.6g")

    failed = [r["id"] for r in rows if r["llm"]["error"]]
    retried = [r["id"] for r in rows if len(r["llm"]["latencies"]) > 1]
    notes = [f"- Snippets: {len(rows)}", f"- Model: {classifier.model}; effort: {classifier.effort}",
             f"- Retried after an invalid reply: {', '.join(retried) or 'none'}",
             f"- No valid answer (scored as no labels): {', '.join(failed) or 'none'}"]
    for n in range(2, args.runs + 1):
        again, _ = run_once(snippets, classifier, RESULTS / f"{split}_predictions_run{n}.jsonl")
        changes = label_changes(rows, again)
        notes.append(f"- LLM labels changed from run 1 to run {n}: {len(changes)}"
                     + (f" ({', '.join(changes)})" if changes else ""))
    (RESULTS / f"{split}_errors.md").write_text(errors_markdown(split, rows, categories, notes), encoding="utf-8")

    show(metrics, categories)
    llm = metrics[metrics["classifier"] == "llm"].iloc[0]
    print(f"\nLLM cost: ${llm['cost_per_1k_usd']:.4f} per 1,000 snippets. "
          f"Median latency: {llm['median_latency_s']:.2f} s per call.")
    print("\n".join(notes))

    if split == "stress":
        parts = []
        for source, prefix in (("generated", "s-"), ("hand-written", "o-")):
            picked = [i for i, r in enumerate(rows) if r["id"].startswith(prefix)]
            part = compute_metrics([rows[i] for i in picked], [regex_times[i] for i in picked], categories, classifier)
            print(f"\n{source} ({prefix}): {len(picked)} snippets")
            show(part, categories)
            part.insert(0, "source", source)
            parts.append(part)
        pd.concat(parts).to_csv(RESULTS / "stress_metrics_by_source.csv", index=False, float_format="%.6g")
    return 0


if __name__ == "__main__":
    sys.exit(main())
