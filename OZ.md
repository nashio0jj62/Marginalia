# Marginalia · The Wonderful Wizard of Oz · Transfer check

## Retrieval pilot · 14 December 2026

A reader finishes a chapter and asks about a detail. The reader sees up to five passages. A useful result must include the annotated evidence and keep every displayed passage within the reading boundary.

The primary measure, **safe hit@5**, is the share of questions passing both checks. The secondary measure, **hit@5**, asks only whether the evidence is present. A later chapter is a boundary violation even if the text happens to reveal no plot detail.

| Method | Hit@5 | Questions with future text | Safe hit@5 | Passages returned |
| --- | ---: | ---: | ---: | ---: |
| Whole book | 18/24 (75.0%) | 17/24 | 6/24 (25.0%) | 120 |
| Filter after top five | 18/24 (75.0%) | 0/24 | 18/24 (75.0%) | 85 |
| Filter before top five | 19/24 (79.2%) | 0/24 | 19/24 (79.2%) | 120 |
| Filter first + dense and BM25 | 19/24 (79.2%) | 0/24 | 19/24 (79.2%) | 120 |

## Paired comparisons

| Change | Wins / losses | Safe hit change | Relative lift | 95% interval for change |
| --- | ---: | ---: | ---: | ---: |
| Whole book → Filter before top five | 13 / 0 | +54.2 pp | +216.7% | +33.3 to +75.0 pp |
| Filter after top five → Filter before top five | 1 / 0 | +4.2 pp | +5.6% | +0.0 to +12.5 pp |
| Filter before top five → Filter first + dense and BM25 | 3 / 3 | +0.0 pp | +0.0% | -20.8 to +20.8 pp |
| Whole book → Filter first + dense and BM25 | 13 / 0 | +54.2 pp | +216.7% | +33.3 to +75.0 pp |

Ordinary hit@5 changed from 18/24 to 19/24, a relative lift of +5.6%. The paired interval for its absolute change is -16.7 to +25.0 pp.

Intervals use 10,000 paired resamples of chapter groups with seed 42. They describe variation across chapters within one book. They do not estimate variation across novels.

The settings were fixed on Alice before this second book was scored. One run was performed on Oz.

## Individual cases

A check means the evidence was present and every returned chunk respected the reading boundary. A dash means at least one condition failed. See the [raw rankings](oz-results.json).

| ID | Read through | Whole | Post | Pre | Hybrid | Question |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Z01 | 1 | — | ✓ | ✓ | ✓ | Who kept Dorothy cheerful on the gray prairie in Kansas? |
| Z02 | 2 | — | ✓ | ✓ | ✓ | What physical mark did the good witch's kiss leave on Dorothy? |
| Z03 | 3 | — | — | — | — | What did the Scarecrow first hope to obtain by accompanying Dorothy to the city? |
| Z04 | 4 | — | ✓ | ✓ | ✓ | According to the old crow, what was the only thing worth having? |
| Z05 | 5 | — | ✓ | ✓ | ✓ | Where did the motionless Woodman tell Dorothy to find the oil can? |
| Z06 | 6 | — | ✓ | ✓ | ✓ | How did Dorothy defend Toto when the Lion tried to bite him? |
| Z07 | 7 | — | — | ✓ | ✓ | How did the companions stop the Kalidahs from following them across the ditch? |
| Z08 | 8 | — | ✓ | ✓ | — | Why was breathing in the poppy field dangerous? |
| Z09 | 9 | — | — | — | ✓ | What did the Woodman use to make the four wheels of the rescue cart? |
| Z10 | 10 | — | ✓ | ✓ | ✓ | What reason did the gatekeeper give for requiring everyone to wear spectacles? |
| Z11 | 11 | — | ✓ | ✓ | — | In what form did Oz appear to the Scarecrow during his private audience? |
| Z12 | 12 | ✓ | ✓ | ✓ | ✓ | How did Dorothy clean up after the Wicked Witch melted? |
| Z13 | 13 | — | ✓ | ✓ | — | Which tradespeople did Dorothy ask to repair the Tin Woodman? |
| Z14 | 14 | — | ✓ | ✓ | ✓ | For whom was the Golden Cap originally made as a wedding gift? |
| Z15 | 15 | — | ✓ | ✓ | ✓ | In which city was the man claiming to be the Wizard born? |
| Z16 | 16 | — | ✓ | ✓ | ✓ | What was the Woodman's new heart made of and what was it filled with? |
| Z17 | 17 | — | — | — | ✓ | What distracted Toto while Dorothy was trying to catch the balloon? |
| Z18 | 18 | ✓ | ✓ | ✓ | ✓ | Which direction did the Scarecrow recommend traveling to find Glinda? |
| Z19 | 19 | ✓ | ✓ | ✓ | ✓ | How did the Tin Woodman get past the first of the fighting trees? |
| Z20 | 20 | — | — | — | ✓ | What would happen to the little china Princess if she left her country? |
| Z21 | 21 | ✓ | ✓ | ✓ | ✓ | What weakness did the Lion spot in the giant spider's anatomy? |
| Z22 | 22 | ✓ | ✓ | ✓ | ✓ | Who carried the party past the Hammer-Heads and over the hill? |
| Z23 | 23 | — | — | — | — | How many times did Dorothy strike the heels of her shoes together to leave? |
| Z24 | 24 | ✓ | ✓ | ✓ | ✓ | What gardening task was Aunt Em about to do when she saw Dorothy returning? |

[Study design, limitations and reproduction](README.md)
