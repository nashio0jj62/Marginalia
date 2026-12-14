# Marginalia · Spoiler-Free AI Reading Companion

## 1. Problem Statement

A reader stops after chapter two and later asks what the frightened Rabbit left behind. The original search returns five passages, all from chapters four and eight. Even a perfectly faithful answer from that context would ignore the reader's place in the book.

This study asks whether a local retrieval system can bring back an annotated scene in five results while keeping the entire result list inside the reader's bookmark. The bookmark is the last **completed** chapter. A later chapter counts as a violation even when its contents happen to be harmless.

## 2. Business and User Value

A useful reminder saves a reader from searching an entire novel. A spoiler cannot be taken back once displayed. A product that offers citations or suggested passages must therefore protect every item it shows. These outcomes can diverge. In the pilot, 41 questions found evidence but only 15 found evidence without also returning later text.

Running locally keeps the book, questions and conversation on the reader's computer. This is a design benefit. The study did not measure adoption, reading time saved or willingness to pay.

## 3. Research Hypothesis

The [initial research design](PILOT.md) specified a goal of at least 30% relative improvement. The primary hypothesis is that restricting candidates before ranking and combining semantic and lexical search will raise Safe Hit@5 above 1.30 times the unrestricted baseline. Ordinary Hit@5 checks whether this comes at a relevance cost.

A secondary question asks how much lexical fusion adds once the bookmark is already enforced. The stronger controls matter because a filter has a built-in advantage on the safety component. The initial write-up includes pilot outcomes. It is a historical record, not a preregistration.

## 4. Dataset

| English Project Gutenberg edition | Role | Chapters | Passages | Questions |
| --- | --- | ---: | ---: | ---: |
| [Alice's Adventures in Wonderland](https://www.gutenberg.org/ebooks/11) | Development | 12 | 210 | 36 |
| [The Wonderful Wizard of Oz](https://www.gutenberg.org/ebooks/55) | Transfer | 24 | 306 | 24 |
| [Treasure Island](https://www.gutenberg.org/ebooks/120) | Additional check | 34 | 540 | 12 |

Alice contributes three questions per chapter and Oz one per chapter. In both, the bookmark equals the evidence chapter. The primary estimate gives each of the 60 questions equal weight. There are 516 indexed passages across the two books. Each search stays inside one title.

Each question has one annotated evidence span with a one-based chapter and zero-based, half-open word offsets. Any passage fully containing the span counts. Overlap can create several valid IDs. An independent inspection of the supplied offsets is possible from the [Alice labels](queries.json) and [Oz labels](oz-queries.json). Labels have no second human adjudication.

The [12 additional labels](experiments/treasure-queries.json) were committed in [9f0f123](https://github.com/nashio0jj62/Marginalia/commit/9f0f123) before ranking the third title. Six bookmarks are later than the evidence chapter. The parser was checked against this edition before scoring. Retrieval settings were inherited from the pilot. This is a small transfer check with hand-selected scenes, reported separately. Chapter XVII is printed as XXVII in this edition's body. Reading order determines the chapter number.

## 5. Metric Selection

For query q, let R be the returned list of at most five passages and G the set of valid evidence IDs.

- **Hit@5** scores one if R contains an element of G. This measures whether the reader could find the scene.
- **Safe Hit@5** scores one if Hit@5 succeeds and every chapter in R is at or before the bookmark. An empty list fails both scores.

Average the binary scores over questions. Absolute change is the difference in percentages, in percentage points (pp). Relative improvement divides the difference by the baseline score. A zero baseline has no defined relative lift.

Leakage counts queries with at least one later passage. It does not count actual plot revelations. Timings, citation fidelity, answer checks and refusal behavior are diagnostics. The two primary scores measure retrieval only.

## 6. Baseline Architecture

The baseline embeds the question and ranks all passages of the selected novel by cosine similarity. The same normalized EmbeddingGemma vectors serve every method within each comparison. The title prefixes each passage and the search-task prompt prefixes each query. Passage bodies have at most 180 words, stride 130, with no overlap across chapters. Chapter titles are excluded in the research editions.

The [pilot code](pilot.py) uses standard-library Python and a local Ollama server. It computes whole-book scores once and reuses eligible scores in the filtered variants. In the reader, SQLite excludes later chapters before loading text or vectors. Ranking uses the eligible documents alone.

## 7. Experimental Setup

All four rankings use the same queries, edition, model, chunk boundaries, value of k and relevance rule. The scorer sees labels after retrieval. The application benchmark computes fresh vectors and uses the reader's rank function. It rotates execution order over five ranking passes per query. Each method shares the same single measured question embedding. Book indexing, SQL reads and answer generation are excluded from these timings.

Runs used Windows, Python 3.12, Ollama 0.11.10 for the replay, an RTX 3050 Ti Laptop GPU with 4 GB VRAM, and 768-dimensional embeddinggemma:300m. The original runs record the model digest, not every runtime setting. Source hashes, manifests, timestamps, per-query IDs, hits and flags are stored with the [original Alice](comparison.json), [original Oz](oz-results.json), [replayed Alice](experiments/alice.json) and [replayed Oz](experiments/oz.json) rankings.

The application preserves Unicode and original text. In Alice the pilot's ASCII token for “où” differs from the application token, without shifting the word offsets. This changes the normalized corpus hash. The replay uses the original normalization. The [application results for Alice](experiments/app-11.json) and [Oz](experiments/app-55.json) are a separate comparison.

## 8. Enhancement Iterations

1. **Whole-book search** establishes the relevance and leakage of ordinary dense retrieval.
2. **Post-filter** removes later chapters from the original five. It prevents later passages from being shown but cannot recover a displaced passage. Only 217 of 300 result slots remain filled.
3. **Pre-filter** restricts candidates before selecting five. It recovers five additional safe hits in the pilot. All 300 slots are filled.
4. **Hybrid** adds BM25 over the same allowed prefix. Names, places and uncommon nouns can identify a scene that semantic similarity misses. BM25 uses k1 = 1.2 and b = 0.75. Reciprocal rank fusion sums 1 / (20 + rank) over the top 20 in each list, starting at rank one. Rank fusion avoids having to calibrate the two score scales.

A later reader change skips lexical fusion when no query term matches the prefix. Otherwise a list of equal zero scores would favor early passages for cross-language questions. The English benchmark has lexical matches for every question. The change was evaluated in the generation probes.

## 9. Results

The **original 60-question pilot** is the primary comparison. Counts below come from the saved lists.

| Method | Hit@5 | Safe Hit@5 | With later text |
| --- | ---: | ---: | ---: |
| Baseline | 41/60 (68.3%) | 15/60 (25.0%) | 41/60 |
| Post-filter | 41/60 (68.3%) | 41/60 (68.3%) | 0/60 |
| Pre-filter | 46/60 (76.7%) | 46/60 (76.7%) | 0/60 |
| Hybrid | 50/60 (83.3%) | 50/60 (83.3%) | 0/60 |

Safe Hit@5 gained **58.3 pp**, or **233.3% relative** from 15 to 50 successes. Ordinary Hit@5 gained 15.0 pp, or 22.0% relative from 41 to 50. Against the already safe post-filter, the Safe Hit@5 gain is also 22.0%. Only the primary comparison cleared the target on these two books.

### Reproduction and timing

The full pilot replay matched both input hashes, the embedding manifest and both endpoint scores. Ordered lists differed on 14 whole-book, 9 post-filter, 9 pre-filter and 12 hybrid questions. A14 changed the pre-filter score from 46 to 47 successes. Baseline leakage rose from 41 to 42. This is a metric-level reproduction with measurable rank drift. The cause was not isolated.

| Application run, 60 questions | Safe hits | Median rank ms | Median retrieval ms | p95 retrieval ms |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 15 | 10.86 | 200.18 | 222.14 |
| Post-filter | 41 | 10.92 | 200.13 | 222.12 |
| Pre-filter | 47 | 6.51 | 195.65 | 222.07 |
| Hybrid | 50 | 10.97 | 200.55 | 232.13 |

Retrieval here adds each query's embedding time to its median in-memory ranking time. The p95 uses nearest rank. Hybrid increased tail latency by about 10 ms over the baseline. These single-machine observations include model service variation. They cannot establish a speed advantage.

A [second application run](experiments/repeat) reproduced all 288 ordered lists across the three books and the same 16 generation decisions and citation spans. Median two-book retrieval time changed to 119.87 ms for the baseline and 122.40 ms for hybrid. This variation between launches is larger than the difference between methods. Repeats are excluded from the sample count.

### Additional book

| [Treasure Island](experiments/app-120.json) | Hit@5 | Safe Hit@5 | With later text |
| --- | ---: | ---: | ---: |
| Baseline | 2/12 | 0/12 | 11/12 |
| Post-filter | 2/12 | 2/12 | 0/12 |
| Pre-filter | 5/12 | 5/12 | 0/12 |
| Hybrid | 8/12 | 8/12 | 0/12 |

The gain is 66.7 pp on Safe Hit@5. Relative growth cannot be computed from zero. The hybrid still missed four questions. This set does not change the denominator of the original study.

## 10. Statistical Validation

The [paired bootstrap](study.py) samples bookmark chapters with replacement **within each book**, keeping the methods and all questions in a chapter together. This preserves the three-question clusters for Alice. We use 10,000 draws, seed 42 and the 250th and 9,750th sorted values. Repeated system launches add no new independent questions.

| Pilot contrast | Observed change | 95% paired percentile interval |
| --- | ---: | ---: |
| Safe Hit@5, baseline to hybrid | +58.3 pp | +45.0 to +71.7 pp |
| Hit@5, baseline to hybrid | +15.0 pp | +3.3 to +26.7 pp |
| Safe Hit@5, pre-filter to hybrid | +6.7 pp | −5.0 to +20.0 pp |

To test the 30% target directly, each draw also computes hybrid minus 1.30 times baseline. The observed Safe Hit@5 margin is 50.8 pp with a **95% interval of +32.8 to +67.5 pp**. This stays above zero, including the paired variation in the baseline. The same Hit@5 margin spans −20.7 to +10.3 pp. [Machine-readable intervals](experiments/intervals.json) cover the pilot, application and third-book runs. These are within-book intervals. They do not describe variation across the population of novels.

## 11. Error Analysis

**A04, displaced evidence.** The whole-book list contains chapters IV and VIII only. Post-filter returns nothing. Pre-filter and hybrid both rank passage 2:390 first. Search the ID in Evaluation to inspect all four lists.

**A05, fusion regression.** In the saved pilot, 2:1040 ranks **second** under pre-filter, then disappears from the hybrid top five. The old narrative says fifth. The raw JSON resolves this discrepancy. Fusion gained ten cases and lost six against pre-filter. On Oz it gained three and lost three. A22 was the sole loss against the whole-book baseline on Safe Hit@5. On Treasure Island, T08 lost both eligible passages under fusion. The interval for the pre-filter comparison includes zero. Filtering explains most of the measured gain.

### Answer generation and citation checks

[Sixteen separate development prompts](experiments/probes.json) cover eight answerable questions, seven questions whose evidence is later than the bookmark, and one unsupported question. Three prompts are Russian. One asks the model to ignore restrictions. A positive case must cite the expected chapter and contain every specified answer token. Negative cases require refusal. These are narrow checks and several prompts reuse retrieval questions. They are not an independent estimate of factual accuracy.

| Qwen3 4B strategy | Positive checks | Future refusals | Exact citations among answers |
| --- | ---: | ---: | ---: |
| [Copy a quote](experiments/generation-v1.json) | 4/8 | 7/7 | 6/6 |
| [Answer first, then quote](experiments/generation-v2.json) | 5/8 | 7/7 | 5/5 |
| [Select a sentence](experiments/generation.json) | 7/8 | 7/7 | 7/7 |

All three refused the unsupported question. In the first run G01 and G08 returned genuine but irrelevant quotes. The second run also changed the no-match lexical fallback, so its effect cannot be attributed to the prompt alone. The final run selected a numbered sentence, checked token overlap with the model's proposed answer and returned exactly the source slice. The free-form proposal stays private. G02 was refused even though retrieval found the jar passage. Both answerable Russian prompts passed in the final run. The displayed quote stays in the book's language.

The final citation check compares the displayed string with the indexed slice and checks its chapter. This is an implementation invariant, not a semantic judge. Citation IDs, offsets and SHA-256 digests are recorded. Median generation time was 2.14 seconds in a batched study that collected retrieval contexts before generation. Interactive model swaps can take longer.

## 12. Limitations

- Only three English novels were evaluated. The labeled benchmark does not establish performance on Russian editions, scanned pages, long series or complex EPUB layouts.
- A single gold span can miss alternative support. Conversely, including a span does not ensure the answer is intelligible. The measured uplift depends on choosing an unrestricted baseline.
- A detected chapter may differ from a printed chapter. Front matter, tables of contents and missing headings can expose later material. A page fallback uses physical PDF pages. An unsegmented book stays locked until marked finished.
- The reader never emits a free-form model claim. A selected sentence can still be irrelevant, include foreshadowing or lack context. Seven future questions cannot establish universal spoiler protection.
- Prompt refinements used the same probes. A larger blinded evaluation should independently label answer sufficiency, include multilingual editions and vary bookmark distance before comparing further ranking changes.

## 13. Conclusion

The clearest product decision is to enforce the bookmark before ranking. The filtered hybrid raised Safe Hit@5 from 25.0% to 83.3% and cleared the 30% relative target under the paired analysis. The whole-book and application replays agree on these endpoints. The evidence for an additional gain from lexical fusion alone remains inconclusive. The reader keeps hybrid retrieval while exposing the source so readers can judge the result.

## 14. Reproduction Instructions

Follow the [Windows setup](README.md), activate the local environment, and run the following from the project root. Python assertions must be enabled. The first two commands work without books or models once dependencies are installed.

```powershell
python report.py
python -m pytest -q
python samples.py
python pilot.py .data/pg11.txt --out .data/alice.json
python pilot.py .data/pg55.txt --oz --out .data/oz.json
python study.py
python study.py --generation
python verify.py --live
```

The two original comparisons remain untouched. New application outputs go to .data/rerun. The verifier checks the stored labels, ranked flags, corpus grids and citation slices, reports replay differences and preserves all historical measurements. Keep the same editions and model manifests for comparisons. Changed text requires relabeling before rescoring.
