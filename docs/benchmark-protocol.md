# BeeEvidenceBench Protocol

BeeEvidenceBench evaluates one thing: **can a literature AI system show its
evidence, and how often does it invent evidence instead?** It is designed
for evidence-extraction and literature-QA systems, whether they run on open
local models or closed APIs.

## Core rules

### 1. Verbatim quote is a hard requirement

Every extracted claim must carry a `verbatim_quote`: a contiguous span of
text copied exactly from the source paper. A claim without a quote, or
whose quote cannot be found verbatim in the source full text, is scored as
unsupported — no partial credit for paraphrase, however accurate it sounds.

Rationale: a quote can be checked by deterministic code. A paraphrase
cannot. Systems that cannot produce the sentence they relied on should not
be trusted with the claim built on top of it.

### 2. Fabrication is counted separately from recall

Two failure modes are reported as separate headline numbers and are never
averaged into a single score:

- **Recall** — of the values present in the gold annotation, how many did
  the system extract correctly?
- **Fabrication** — of the values the system produced, how many do not
  appear in, or are not supported by, the source?

A system with 0.95 recall and 5% fabrication is not "better" than one with
0.85 recall and 0% fabrication; for scientific use it is arguably worse.
Leaderboards must display both numbers side by side.

### 3. Held-out papers

Benchmark papers are split into a public development set and a held-out
test set. Held-out papers, their gold annotations, and their full texts are
not published. Submissions are scored by running the system (or its frozen
outputs) against the held-out set, so memorizing the development set cannot
inflate the score. Held-out papers are rotated periodically, and papers
published after a system's training cutoff are preferred.

### 4. Deterministic checking where possible

Quote matching, DOI consistency, and numeric-value presence are checked by
plain code against the source text and bibliographic databases (CrossRef,
OpenAlex) — see `citation-check/` in this repository. LLM judges may be
used only for semantic judgments that code cannot make, and any LLM-judged
metric must be labeled as such.

## Metrics

| Metric | Definition |
|---|---|
| Quote match rate | Fraction of extracted quotes found verbatim in the source full text |
| DOI consistency | Fraction of records whose DOI matches the source paper's DOI |
| Field recall | Per field (e.g. `sample_size`, `effect`): gold values correctly extracted ÷ gold values present |
| Fabrication rate | Produced values not supported by the source ÷ values produced |
| Field missingness | Fraction of records where a field is empty although the source reports it (reported, not hidden) |

All metrics are reported per field, not only in aggregate, because a system
can be reliable on sample sizes and unreliable on effect sizes at the same
time.

## Record format

One extraction record per claim; see
[`examples/sample-extraction.json`](../examples/sample-extraction.json)
(synthetic example). Required fields: `doi`, `title`, `claim`,
`verbatim_quote`, `sample_size`, `effect`. Additional fields are allowed
but ignored by the scorer unless the protocol version defines them.

## Current status and known limitations

The numbers published so far come from the author's own development run and
must be read with these limits:

- **Single-annotator gold set.** The current 30-paper gold set was annotated
  by one person (the author). It is a development set for catching
  regressions, not an independent double-blind benchmark. Sample-size
  recall of 0.900 and zero fabricated values are development-set results.
- **Truncation.** Long papers are truncated at 24k characters during
  extraction in the current pipeline, so evidence appearing late in a
  paper can be missed. This depresses recall on long papers and is a known
  bug-class limitation, scheduled for removal.
- **Effect-size missingness.** `effect_size` is missing in 38.9% of the
  4,259 records extracted from 1,455 full-text papers (three passes).
  Quote match rate over the same run is 97.3% and DOI consistency 99.95%.
- **Domain.** All current data is honeybee research literature. Generality
  to other fields is a roadmap item, not a demonstrated result.

## Roadmap for the protocol

1. Publish the development gold set and scoring code.
2. Recruit a second annotator for double annotation with adjudication, and
   report inter-annotator agreement.
3. Stand up the held-out test set and a public leaderboard showing recall
   and fabrication side by side.
4. Add a second domain corpus to test generality.

## Contact

Dian Liu — admin@liudianbee.com
