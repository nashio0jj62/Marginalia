# Marginalia · Two-book retrieval results

Questions are weighted equally. Alice contributes 36 questions and Oz contributes 24.

| Search method | Hit@5 | Returned later text | Safe hit@5 |
| --- | ---: | ---: | ---: |
| Whole book | 41/60 (68.3%) | 41/60 (68.3%) | 15/60 (25.0%) |
| Filter after top five | 41/60 (68.3%) | 0/60 (0.0%) | 41/60 (68.3%) |
| Filter before top five | 46/60 (76.7%) | 0/60 (0.0%) | 46/60 (76.7%) |
| Filter first + dense and BM25 | 50/60 (83.3%) | 0/60 (0.0%) | 50/60 (83.3%) |

## Whole-book dense retrieval compared with the filtered hybrid

- **Safe hit@5** increased by 58.3 percentage points (+233.3% relative). The 95% interval for the change was +45.0 to +71.7 percentage points.
- **Hit@5** increased by 15.0 percentage points (+22.0% relative). The 95% interval for the change was +3.3 to +26.7 percentage points.

Paired bootstrap over chapters within each book, 10,000 draws, seed 42. The interval covers question variation within these books. It cannot establish performance on other titles.

[Alice cases](RESULTS.md) · [Oz cases](OZ.md) · [Method and interpretation](README.md)
