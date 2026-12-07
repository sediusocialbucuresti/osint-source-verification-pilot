# Which ECB rate was actually in effect?

A journalist checking a story on 6 June 2025 would have seen the ECB's 5 June announcement. The new deposit rate took effect on 11 June. A company checking a financing memo faces the same dating problem. This small, bilingual OSINT experiment tests whether a system can return the percentage in effect, cite the matching public document in the question language and abstain when the available evidence is insufficient.

## Run it

Python 3.9 or later, standard library only. From the repository directory:

    python3 verify_sources.py
    python3 evaluate.py --output /tmp/reference-results.json

The first command checks the three percentages and effective date in one paragraph in each live ECB edition. The second runs offline. The frozen corpus contains normalized facts transcribed from two ECB decisions in English and Romanian. Document IDs resolve to URLs and paragraph descriptions in [sources.json](sources.json). The two languages report the same decisions. Translations are not independent corroboration.

To repeat the local LLM run, use llama.cpp build **b13047** (commit **bfc7585f8**), the model file [Qwen2.5-0.5B-Instruct Q4_K_M at the tested revision](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf), and these commands in separate terminals:

    llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf -ngl 0 -t 4 -c 2048 --host 127.0.0.1 --port 18634 --alias osint-pilot
    python3 evaluate.py --model-port 18634 --output /tmp/my-results.json

Weight SHA-256: `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. CPU inference on Linux x86-64, four worker threads, seed 41, temperature zero, 64 generated tokens maximum. The LLM sees both source records in the question language, including their dates, and the natural-language question. It never sees the gold answers. The rule baselines parse the same question using three explicit bilingual phrase pairs. The publication-date rule selects the last available announcement. The effective-date rule also checks whether the rate had entered into force.

## Observed results

| Method | Fully correct, all 18 | Correct source ID, 14 answerable | Correct abstention, 4 unsupported |
|---|---:|---:|---:|
| Latest publication, rules | 10 | 8 | 2 |
| Effective date, rules | 18 | 14 | 4 |
| Local Qwen 0.5B, direct prompt | 1 | 10 | 0 |

For an answerable question the numeric value and the document ID must both match. An unsupported answer must return null for both. The unanswerable cases cover a date before the first change in the corpus and a private loan rate absent from both announcements. For example, on the English 6 June deposit question the LLM selected the April source but returned a null percentage. Median end-to-end local request latency was 2.26 seconds for 18 sequential calls, with server-side prompt caching and model loading excluded. This is a functional CPU run. No JUPITER performance was measured.

[Raw generations, timing and per-case scores](results.json) · [Questions](questions.json) · [Scoring key](gold.json) · [Evaluation code](evaluate.py)

## What this establishes

The test catches the difference between selecting a document and extracting its answer. It is an intentionally narrow, author-labelled development fixture comprising nine scenarios translated into two languages, with one institution and two releases. It cannot establish general journalistic accuracy, market demand or model rankings. The rate rules are specific to this dataset. A practical next experiment would lock a multilingual holdout from several independent publishers before any tuning, review labels with editors, compare a larger checkpoint against the same rules, then report false assertions, correction time and GPU-hours per verified answer. Never use public model output alone as financial advice or as the basis for publishing a claim.
