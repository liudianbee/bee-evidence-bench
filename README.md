# BeeEvidenceBench

[![CI](https://github.com/liudianbee/bee-evidence-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/liudianbee/bee-evidence-bench/actions/workflows/ci.yml)

**Open, citation-verified scientific AI that runs locally.**

BeeEvidenceBench is an early open release from a working research project by
Dian Liu, a master's student in Agronomy and Seed Industry at Chongqing
Normal University, China, researching honeybees. It contains the parts of
the project that are ready to be public today: a deterministic citation
checker, a benchmark protocol for evidence extraction, and a synthetic
example of the extraction format.

## Why

Closed AI assistants are now a default way researchers read literature, but
they hallucinate citations and invent numbers, and their answers cannot be
audited. In science, a confident answer with a fabricated DOI is worse than
no answer. Open models can fix this only if the whole pipeline — retrieval,
extraction, citation checking, and evaluation — is open and reproducible,
not just the model weights.

This project takes a simple stance: **every claim must carry a verbatim
quote from its source, and fabrication must be measured separately from
recall.** If a system cannot show you the sentence it relied on, you should
not have to trust it.

## What exists today

Two systems are built and running in the author's lab. This repository is
the public, verifiable slice of that work; it is not yet the full stack.

### Prism (running, invite-only, not yet open source)

A literature question-answering system driven by a local open model over a
curated corpus of ~3,700 honeybee papers. It answers in plain language
first, then shows terminology and clickable DOIs.
Site: https://liudianbee.com — QA system: https://prism-bee.duckdns.org/bee-qa/
(invite code required; reviewer access available on request).

**Prism itself is not open source yet.** Opening its core pipeline is
milestone 1 of the roadmap below. Nothing in this repository should be read
as claiming otherwise.

### BeeEvidence (running in the lab)

An evidence-extraction engine that has processed 1,455 full-text papers in
three independent passes, producing 4,259 extraction records. Every record
must carry a verbatim quote from the source text.

### citation-check (in this repository, open now)

A deterministic, no-LLM citation verifier. Give it a reference list; it
checks each entry against CrossRef and OpenAlex through five gates
(existence, consistency, retraction status, evidence snippet, human
read-signature) and returns pass / reject / needs-human-review with
evidence. See [`citation-check/`](citation-check/).

## Measured results (with scope limits)

| Metric | Value | Scope |
|---|---|---|
| Full-text papers processed | 1,455 (3 passes, 4,259 records) | BeeEvidence extraction run |
| Verbatim quote match rate | 97.3% | Extracted quotes found verbatim in source text |
| DOI consistency | 99.95% | Extracted DOI matches source record |
| Sample-size recall | 0.900 | 30-paper hand-checked gold set |
| Fabricated values | 0 | Same 30-paper gold set |
| citation-check acceptance | 25/25 real references pass; 0/5 fabricated pass | Test set in this repo, 2026-12-24 |

Known limitations, stated plainly:

- The 30-paper gold set was annotated by **one person** (the author) and is
  a **development set**, not an independent double-blind benchmark. Recall
  and fabrication numbers above are development-set numbers.
- `effect_size` is missing in **38.9%** of extraction records.
- Long papers are currently truncated at **24k characters** during
  extraction, so evidence late in a paper can be missed.

These are exactly the failure modes the benchmark protocol in
[`docs/benchmark-protocol.md`](docs/benchmark-protocol.md) is designed to
measure in the open.

## Download (no Python needed)

Single-file `citation-check` executables for Linux (x64), Windows (x64) and
macOS (Apple Silicon) are built by GitHub Actions and published on the
[Releases page](https://github.com/liudianbee/bee-evidence-bench/releases/latest).
Download the executable for your system plus `test_set.json`, then run:

```bash
./citation-check-linux-x64 test_set.json   # Windows/macOS: use that file name
```

Results are written to `results.json` next to the executable. The binaries
are not code-signed, so Windows SmartScreen / macOS Gatekeeper may warn on
first run; running from source (below) avoids that.

## Quick start

Run the citation checker on the included acceptance test set
(25 real references + 5 fabricated ones). Requires Python 3.8+ and network
access to CrossRef / OpenAlex; no third-party packages.

```bash
cd citation-check
python3 check.py test_set.json            # writes results.json
python3 check.py my_refs.json -o out.json # check your own list
```

Input format: a JSON list of
`{"id": 1, "doi": "10.xxxx/xxxx", "title": "...", "first_author": "Surname", "year": 2024}`.
`doi` may be empty (title search in both databases) or an arXiv ID
(`"doi": "arXiv:2609.37845"`).

## Repository structure

```
.
├── README.md                  # this file
├── LICENSE                    # MIT
├── citation-check/
│   ├── check.py               # five-gate citation verifier (deterministic)
│   ├── test_set.json          # 25 real + 5 fabricated references
│   ├── results.json           # acceptance run output (2026-12-24)
│   └── README.md              # gate definitions and verdict rules
├── docs/
│   └── benchmark-protocol.md  # BeeEvidenceBench protocol and metrics
└── examples/
    └── sample-extraction.json # synthetic example of one extraction record
```

## Roadmap (12 months)

1. **Months 1–3 — Open the core.** Publish the extraction pipeline and the
   BeeEvidenceBench gold set, scoring code, and leaderboard protocol
   (held-out papers, verbatim-quote requirement, fabrication counted
   separately from recall). Documentation sufficient for another lab to
   reproduce the numbers above.
2. **Months 4–6 — Generalize beyond bees.** Domain-agnostic corpus layer
   (bring your own papers), worked examples in additional fields, and
   long-document handling that removes the 24k-character truncation.
3. **Months 7–9 — Local-first packaging.** One-command deployment on a
   single workstation GPU, efficient small-model configurations, and a
   published comparison of open local models vs. closed APIs on citation
   fidelity.
4. **Months 10–12 — Adoption and handover.** Onboard external labs, publish
   benchmark results and a methods write-up, and set up community
   maintenance so the project outlives any single grant or degree.

## Status

Early open release. The citation checker and benchmark protocol are public
and usable today; the extraction pipeline and Prism core are not yet open
source, and Prism remains invite-only. Numbers in this README are
development measurements with the scope limits stated above, not
independent benchmark results.

## License

MIT — see [LICENSE](LICENSE).

## Contact

Dian Liu — admin@liudianbee.com
