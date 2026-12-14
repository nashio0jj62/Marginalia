# Marginalia · Demonstration script

English voice-over for a local screen recording. The published demo uses a synthetic Windows voice. The book covers and passages in the demonstration are from the three public Project Gutenberg editions. The recording uses a separate sample library.

## 1. Library

Marginalia is a local reading companion. Imagine coming back to a novel after a week away. You want to remember a scene without finding out what happens next.

## 2. Bookmark

I'll open Alice's Adventures in Wonderland. My bookmark is the end of chapter two. I can ask in English or Russian. The original book and my questions stay on this computer.

## 3. Retrieve

What did the frightened Rabbit leave behind as he ran away? Before ranking, the server loads only the chapters I have read. It combines semantic search with keyword matches, using reciprocal rank fusion.

## 4. Answer

The answer comes from the actual text. The Rabbit dropped the white kid gloves and the fan. The model selects a sentence. The server displays the exact words from the book.

## 5. Evidence

Opening the citation highlights the evidence in chapter two. I can check the surrounding passage and decide whether it answers my question.

## 6. Future

Now I'll ask which part of the Cheshire Cat stayed visible the longest. The evidence is in chapter six. The assistant should decline to answer at my current bookmark.

## 7. Refusal

Here is the refusal. This behavior is tested separately from search quality. A genuine quotation can still be irrelevant.

## 8. Evaluation

The evaluation covers sixty questions from two novels. Hit at five measures whether a result contains the required evidence. Safe hit at five also requires every result to respect the bookmark.

## 9. Improvement

Safe hits rose from fifteen to fifty. That's a relative improvement of two hundred and thirty three percent. Ordinary hits rose from forty one to fifty, a smaller gain of twenty two percent.

## 10. A04

Look at question A four. The baseline returned only future chapters. Filtering afterward left nothing. Filtering first recovered the evidence and ranked it first.

## 11. A05

There are regressions too. In question A five, dense search found the passage in second place, but keyword fusion pushed it out of the top five.

## 12. Transfer

On twelve additional questions from Treasure Island, the hybrid found eight safe hits. The baseline had zero, so relative growth here is undefined.

## 13. Report

The research report gives the paired bootstrap intervals. For safe hits, the change ranges from forty five to nearly seventy two percentage points. The strongest evidence is for respecting the bookmark.

## 14. Conclusion

Finally, seven future questions were refused, but one answerable question was also refused. The repository includes the rankings, tests and reproduction steps so you can check the results yourself.

## Recording sequence

Open the sample library. Choose Alice at chapter two, send the Rabbit question, open the highlighted citation and close it. Send the Cheshire Cat question. Keep the refusal on screen. Switch to Evaluation, show the chart, then find and expand A04 and A05. Switch to Treasure Island. Open Research Report and show Statistical Validation followed by the generation checks under Error Analysis.

Use only the demonstration library and the app window. Hide account information, other browser tabs, system notifications and the submission file. The final MP4 is attached to the GitHub release.
