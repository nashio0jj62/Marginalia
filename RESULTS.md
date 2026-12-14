# Marginalia · Alice’s Adventures in Wonderland · Development

## Retrieval pilot · 14 December 2026

A reader finishes a chapter and asks about a detail. The reader sees up to five passages. A useful result must include the annotated evidence and keep every displayed passage within the reading boundary.

The primary measure, **safe hit@5**, is the share of questions passing both checks. The secondary measure, **hit@5**, asks only whether the evidence is present. A later chapter is a boundary violation even if the text happens to reveal no plot detail.

| Method | Hit@5 | Questions with future text | Safe hit@5 | Passages returned |
| --- | ---: | ---: | ---: | ---: |
| Whole book | 23/36 (63.9%) | 24/36 | 9/36 (25.0%) | 180 |
| Filter after top five | 23/36 (63.9%) | 0/36 | 23/36 (63.9%) | 132 |
| Filter before top five | 27/36 (75.0%) | 0/36 | 27/36 (75.0%) | 180 |
| Filter first + dense and BM25 | 31/36 (86.1%) | 0/36 | 31/36 (86.1%) | 180 |

## Paired comparisons

| Change | Wins / losses | Safe hit change | Relative lift | 95% interval for change |
| --- | ---: | ---: | ---: | ---: |
| Whole book → Filter before top five | 18 / 0 | +50.0 pp | +200.0% | +30.6 to +69.4 pp |
| Filter after top five → Filter before top five | 4 / 0 | +11.1 pp | +17.4% | +2.8 to +19.4 pp |
| Filter before top five → Filter first + dense and BM25 | 7 / 3 | +11.1 pp | +14.8% | -5.6 to +27.8 pp |
| Whole book → Filter first + dense and BM25 | 23 / 1 | +61.1 pp | +244.4% | +41.7 to +77.8 pp |

Ordinary hit@5 changed from 23/36 to 31/36, a relative lift of +34.8%. The paired interval for its absolute change is +8.3 to +36.1 pp.

Intervals use 10,000 paired resamples of chapter groups with seed 42. They describe variation across chapters within one book. They do not estimate variation across novels.

The three dense rankings matched across both launches for every question: **True**. The two runs use the same questions, so the sample size stays at 36.

## Individual cases

A check means the evidence was present and every returned chunk respected the reading boundary. A dash means at least one condition failed. See the [raw rankings](comparison.json).

| ID | Read through | Whole | Post | Pre | Hybrid | Question |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A01 | 1 | — | ✓ | ✓ | ✓ | What made the rabbit unusual enough for Alice to chase him? |
| A02 | 1 | — | ✓ | ✓ | ✓ | What was supposed to be inside the jar Alice picked up while falling? |
| A03 | 1 | — | ✓ | ✓ | ✓ | Why couldn't Alice open the tiny door after shrinking? |
| A04 | 2 | — | — | ✓ | ✓ | What did the frightened Rabbit leave behind as he ran away? |
| A05 | 2 | — | ✓ | ✓ | — | What object caused Alice to keep getting smaller in the hall? |
| A06 | 2 | — | ✓ | ✓ | ✓ | What was the source of the first French phrase Alice tried on the Mouse? |
| A07 | 3 | — | ✓ | ✓ | ✓ | Whose conquest did the Mouse bring up to help the group dry off? |
| A08 | 3 | — | ✓ | ✓ | ✓ | Who did the Dodo finally declare the winner of the race? |
| A09 | 3 | — | — | — | ✓ | What prize did Alice herself receive from the Dodo? |
| A10 | 4 | — | — | ✓ | — | What name did the Rabbit use when he mistook Alice for his servant? |
| A11 | 4 | — | — | — | ✓ | Who was ordered to enter the house through the chimney? |
| A12 | 4 | — | — | — | ✓ | What did the stones on the floor of the Rabbit's house turn into? |
| A13 | 5 | — | — | — | — | Which poem did the Caterpillar ask Alice to recite? |
| A14 | 5 | — | — | — | ✓ | How would eating opposite sides of the mushroom affect Alice's size? |
| A15 | 5 | — | — | — | ✓ | What physical feature made the Pigeon reject Alice's claim to be a girl? |
| A16 | 6 | — | ✓ | ✓ | ✓ | Which ingredient does Alice think the cook has overused in the soup? |
| A17 | 6 | — | — | — | — | What animal did Alice finally realize she was carrying out of the house? |
| A18 | 6 | — | — | ✓ | ✓ | Which part of the Cheshire Cat stayed visible the longest? |
| A19 | 7 | — | — | — | ✓ | What did the March Hare put into the mechanism of the Hatter's watch? |
| A20 | 7 | ✓ | ✓ | ✓ | ✓ | What hour is it perpetually for the people at the tea table? |
| A21 | 7 | — | ✓ | ✓ | ✓ | What kind of well did the three sisters live in, according to the Dormouse? |
| A22 | 8 | ✓ | ✓ | ✓ | — | What mistake were the gardeners trying to hide with their paint? |
| A23 | 8 | — | — | ✓ | ✓ | What did the players use as balls and mallets in the Queen's game? |
| A24 | 8 | — | ✓ | ✓ | ✓ | Why did the executioner object to the order concerning the Cat? |
| A25 | 9 | ✓ | ✓ | ✓ | ✓ | What do mustard and flamingoes have in common according to the Duchess? |
| A26 | 9 | — | ✓ | ✓ | ✓ | Why did the Mock Turtle call his schoolmaster a Tortoise? |
| A27 | 9 | — | ✓ | ✓ | ✓ | How did the Gryphon explain the name of the school lessons? |
| A28 | 10 | ✓ | ✓ | ✓ | ✓ | What do the dancers throw out to sea in the quadrille? |
| A29 | 10 | ✓ | ✓ | ✓ | ✓ | In the first dance song, why does the fish want the snail to speed up? |
| A30 | 10 | ✓ | ✓ | ✓ | ✓ | What color is the food praised in the Mock Turtle's final song? |
| A31 | 11 | — | ✓ | ✓ | ✓ | Why were the jurors writing their own names before the trial started? |
| A32 | 11 | — | ✓ | ✓ | ✓ | Why did Alice take a writing instrument from a juror? |
| A33 | 11 | — | — | — | ✓ | What did the nervous Hatter bite by accident while giving evidence? |
| A34 | 12 | ✓ | ✓ | ✓ | ✓ | According to the King's rule number 42, who must leave the court? |
| A35 | 12 | ✓ | ✓ | ✓ | ✓ | What missing detail did the Knave cite to deny writing the document? |
| A36 | 12 | ✓ | ✓ | ✓ | ✓ | What was Alice's sister brushing off her face when she woke up? |

[Study design, limitations and reproduction](README.md)
