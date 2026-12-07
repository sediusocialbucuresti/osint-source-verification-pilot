"""Reproduce the ECB public-source pilot using only Python's standard library."""
import argparse
import json
import re
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
EMPTY = {"percent": None, "source": None}
FIELDS = {
    "deposit": ("deposit facility", "facilitatea de depozit"),
    "refinancing": ("refinancing operations", "operațiunile principale de refinanțare"),
    "marginal": ("marginal lending facility", "facilitatea de creditare marginală"),
}


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


def reference(question, sources, use_effective):
    text = question["question"]
    date = re.search(r"\d{4}-\d{2}-\d{2}", text).group()
    metric = next((k for k, labels in FIELDS.items() if any(x in text for x in labels)), None)
    available = [s for s in sources if s["published"] <= date and
                 (not use_effective or s["effective"] <= date)]
    if not available or metric is None:
        return EMPTY.copy()
    doc = max(available, key=lambda s: s["published"])
    return {"percent": doc["percent"][metric], "source": doc["id"]}


def generate(question, sources, port):
    instruction = ('Use only the supplied ECB records. Select the rate legally in effect on the '
                   'question date. Answer with a JSON object with exactly two keys: "percent" '
                   '(percentage number as a string) and "source" (the inline document id). '
                   'If the evidence is insufficient, set both values to null. No explanation.')
    payload = {"model": "osint-pilot", "seed": 41, "temperature": 0, "max_tokens": 64,
               "messages": [{"role": "system", "content": instruction},
                            {"role": "user", "content": json.dumps(sources, ensure_ascii=False)
                             + "\n" + question["question"]}]}
    request = Request(f"http://127.0.0.1:{port}/v1/chat/completions",
                      data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urlopen(request, timeout=180) as response:
        result = json.load(response)
    raw = result["choices"][0]["message"]["content"]
    try:
        answer = json.loads(raw.strip())
        if not isinstance(answer, dict) or set(answer) != set(EMPTY):
            raise ValueError("Invalid answer schema")
    except (ValueError, TypeError):
        answer = {"percent": "INVALID", "source": "INVALID"}
    return answer, {"raw": raw, "seconds": round(time.perf_counter() - start, 3),
                    "completion_tokens": result.get("usage", {}).get("completion_tokens")}


def number_equal(actual, expected):
    try:
        return Decimal(str(actual)) == Decimal(str(expected))
    except InvalidOperation:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-port", type=int, help="Local OpenAI-compatible llama-server port")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    sources, questions, gold = read("sources"), read("questions"), read("gold")
    modes = ["latest_published", "effective_date"] + (["local_llm"] if args.model_port else [])
    report = {}
    for mode in modes:
        rows = []
        for q in questions:
            docs = [s for s in sources if s["lang"] == q["lang"]]
            answer, extra = (generate(q, docs, args.model_port) if mode == "local_llm" else
                             (reference(q, docs, mode == "effective_date"), {}))
            label = gold[q["id"]]
            supported = label["source"] is not None
            cited = supported and answer["source"] == label["source"]
            success = (cited and number_equal(answer["percent"], label["percent"])
                       if supported else answer == EMPTY)
            rows.append(dict(id=q["id"], supported=supported, answer=answer,
                             correct_citation=cited, correct=success, **extra))
        report[mode] = {"cases": len(rows), "correct": sum(r["correct"] for r in rows),
                        "supported": sum(r["supported"] for r in rows),
                        "correct_source_on_supported": sum(r["correct_citation"] for r in rows),
                        "unsupported": sum(not r["supported"] for r in rows),
                        "correct_abstentions": sum(r["correct"] for r in rows if not r["supported"]),
                        "rows": rows}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
