# Marginalia · A reading companion that respects your bookmark

**Module 4 · Research pilot · 14 December 2026**

A reader returning to a novel needs a reminder about what they have already read. A relevant passage can sit alongside material that gives away the ending. This experiment asks whether a reader can find an earlier scene while keeping all five recommendations within their current reading progress.

[Results for both books](SUMMARY.md) · [Alice, 36 queries](RESULTS.md) · [Oz, 24 queries](OZ.md)

## Research design

A bookmark marks the last completed chapter. Each query is about a detail the reader has just encountered. The original system performs cosine search over an entire book. For each of the same questions, the improved system restricts the eligible chapters before ranking. An additional experiment combines exact terms with semantic matches.

The primary outcome is **safe hit@5**. A query passes if at least one returned passage contains the annotated evidence and every returned passage falls at or before the bookmark. Returning nothing fails. The secondary outcome is **hit@5**, which ignores the bookmark and measures whether the reader could find the annotated passage at all. Relative gain is the change divided by the original score. The study targets a relative gain of at least 30% in a meaningful metric. The count of results containing later chapters helps explain the primary score.

Each question has one manually selected text span defined by chapter and word offsets. Overlapping chunks containing the full span count equally. The search receives the question and the user's reading boundary. It never sees the annotated offsets. Three questions per chapter were prepared for Alice. The same search settings were then applied to one new question per chapter of Oz, by a different author. The two sets are in [queries.json](queries.json) and [oz-queries.json](oz-queries.json).

### Four comparisons

1. **Whole book.** Rank every passage by cosine similarity and return the top five.
2. **Filter afterwards.** Drop passages beyond the bookmark from those five. This can leave fewer than five visible results.
3. **Filter first.** Rank only passages within the bookmark, then take five. For efficiency the benchmark reuses dense scores for all three comparisons. The interactive demo embeds only the allowed prefix.
4. **Hybrid.** On that same prefix, combine dense search with BM25. Names, concrete objects and unusual words can help locate an exact scene. Rank fusion takes the top 20 of each list and sums 1 / (20 + rank) per passage. Return five. BM25 uses k1 = 1.2 and b = 0.75.

All methods use the same 180-word chunks, a 130-word stride and no cross-chapter chunks. Normalization extracts lowercase ASCII letter and number sequences. Titles and chapter headings are excluded from the passage body. The embedding prompt includes the book title. EmbeddingGemma 300M runs locally with 768 dimensions. Full rankings of the returned passages, model identifiers and input hashes are in [the first dense run](pilot-results.json), [Alice comparison](comparison.json) and [Oz comparison](oz-results.json).

## What the runs show

The whole-book method returned the required evidence without later material in 15 of 60 cases. Filtering after selection raised this to 41. Filtering first recovered five more successes. Hybrid retrieval reached 50. The largest improvement came from respecting reading progress. Against the stronger post-filtered control, the hybrid gain was 9/41 or 22.0% relative. Against unfiltered search the relative gain was 233.3% on the primary measure. Ordinary hit@5 rose from 41 to 50, a 22.0% relative increase overall.

**A useful demonstration.** In A04 a reader has finished chapter II and asks what the frightened Rabbit left behind. All five whole-book results came from chapters IV and VIII. Removing future results left no answer. Both methods that filtered first put the annotated passage at chapter II, word offset 390, in first place. A live local Qwen run with that bookmark identified the gloves and fan and cited the verified text at 2:390.

**A regression.** A05 asks what made Alice shrink. The filtered dense ranking included 2:1040 in fifth place. Hybrid fusion pushed it out. Across Oz, hybrid search gained three cases and lost three compared with filtered dense search. For these two books the evidence for filtering is much stronger than the evidence for consistently preferring keyword fusion. A next experiment should examine such failures on development data and use fresh questions for confirmation.

## Reproduce

The ZIP contains the code, labels, raw results and reports. Get the two original English UTF-8 files separately from Project Gutenberg. Keep the supplied filenames.

- Lewis Carroll, [Alice’s Adventures in Wonderland, no. 11](https://www.gutenberg.org/ebooks/11) · [pg11.txt](https://www.gutenberg.org/cache/epub/11/pg11.txt)
- L. Frank Baum, [The Wonderful Wizard of Oz, no. 55](https://www.gutenberg.org/ebooks/55) · [pg55.txt](https://www.gutenberg.org/cache/epub/55/pg55.txt)

Run from the directory containing the Python scripts. Python 3.12 with its standard library is sufficient to verify saved results. Keep Python assertions enabled.

```powershell
python report.py
```

For a fresh run, start a local Ollama server and make the models available. The default address is http://127.0.0.1:11434. The environment variable DETECTIVE_OLLAMA_URL can point to another local port. The first two commands download the models only if needed.

```powershell
ollama pull embeddinggemma:300m
ollama pull qwen3:4b-instruct-2507-q4_K_M
python pilot.py pg11.txt
python pilot.py pg55.txt --oz
python report.py
python ask.py pg11.txt --through 2 --question "What did the frightened Rabbit leave behind as he ran away?"
```

The historical first run stays in pilot-results.json. The comparison scripts refresh the other JSON files. The report checks that the edition and model still agree with the reference run. Passage IDs use a one-based chapter and zero-based word offset. If a Gutenberg edition changes, verify the text and update the labels before using new scores.

## Limits and next checks

This pilot uses two English TXT editions. The command-line reader expects their chapter structure. EPUB, PDF and arbitrary editions are outside this pilot. The results measure retrieval on 60 answerable questions, with one live answer demonstration. The labels were prepared for this experiment and have not been independently reviewed. Alternative answers elsewhere in a book can be missed by exact span scoring.

A later passage is counted as a reading-boundary violation even when it would be harmless to read. Keeping later passages out of context cannot prevent a language model from recalling a plot detail. The demo verifies that the cited excerpt appears in an allowed passage. It does not verify every assertion in a generated sentence. Before presenting a general spoiler-prevention claim, test questions about future events, reader bookmarks far beyond the relevant passage, and unsupported answers. Record failures.

Related research includes [MeReader](https://arxiv.org/abs/2611.18513) on progress-aware reading and [NovelQA](https://novelqa.github.io/) on questions grounded in novels. The question sets and reported measurements here were produced for this pilot.
