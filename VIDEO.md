# Marginalia · Demonstration script

English voice-over for a local screen recording. The published demo uses a synthetic Windows voice. The book covers and passages in the demonstration are from the three public Project Gutenberg editions. The recording uses a separate sample library.

## 1. Library

A week after putting a novel down, I remember a scene, but not the details. Marginalia helps me find it without spoiling the next chapter.

## 2. Bookmark

Here is Alice's Adventures in Wonderland. I have finished chapter two. This bookmark controls what the assistant can read. Both models run locally.

## 3. Retrieve

What did the frightened Rabbit leave behind as he ran away? The database filters out unread chapters first. Then reciprocal rank fusion combines semantic search with keyword matches.

## 4. Answer

The Rabbit dropped the white kid gloves and the fan. A second model call checks the evidence. The server returns only the original text.

## 5. Evidence

When I open the citation, I can read the highlighted sentence in context and check the chapter myself.

## 6. Future

Now I'll ask about the Cheshire Cat. Which part stayed visible the longest? That scene is in chapter six, four chapters beyond my bookmark.

## 7. Refusal

The assistant declines to answer. We test refusals separately, because a genuine quote can still be irrelevant.

## 8. Evaluation

The original study covers sixty questions. A hit means the evidence is in the top five. A safe hit also requires every passage to respect the bookmark.

## 9. Improvement

Safe hits rose from fifteen to fifty, a relative gain of two hundred and thirty three percent. Ordinary hits improved by twenty two percent.

## 10. Recovery

In question A four, the baseline returned only future passages. Filtering afterward left nothing. Filtering first recovered the evidence at rank one.

## 11. Controls

There is a catch. All sixty answers lie in the last completed chapter. Searching just that chapter scores fifty five. A cross encoder reaches fifty seven, at extra cost.

## 12. Delayed recall

For forty eight questions, we can move the bookmark three chapters ahead. Last chapter search now misses everything. Hybrid finds thirty five safe hits. Reranking finds forty.

## 13. Report

The report uses a paired bootstrap. The lower bound for the original safe hit gain is forty five percentage points. The extra benefit from keyword fusion alone is uncertain.

## 14. Conclusion

The report also documents failed approaches and a separate Russian book test. The repository includes the questions, ranked passages and scripts to reproduce the measurements.

## Recording sequence

Open Alice at chapter two and ask about the Rabbit. Open the highlighted passage. Close it and ask about the Cheshire Cat. Show the refusal. Switch to Evaluation and expand A04. Show Ranking controls and the paired study three chapters later. Open Statistical Validation and the generation checks in Error Analysis.

Use only the demonstration library and the app window. Hide account information, other browser tabs, system notifications and the submission file. The final MP4 is attached to the GitHub release.
