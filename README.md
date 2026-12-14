# Marginalia

**Spoiler-Free AI Reading Companion** · EPAM Tech Orda · Module 4 Advanced RAG

Return to a book after a break. Set the last chapter you finished and ask what you missed. Marginalia searches the part you have read, quotes the original passage and lets you open the evidence. The reader runs on your Windows computer.

[Watch the English demo](https://github.com/nashio0jj62/Marginalia/releases/tag/v1.1.0) · [Research report](REPORT.md) · [Architecture](ARCHITECTURE.md) · [Video script](VIDEO.md) · [Initial study](PILOT.md)

![Local library showing three public sample editions](docs/library.jpg)

## Run on Windows

Install Python 3.12 with the Python launcher, Node.js 22.12+ with npm, and Ollama. Make the two models available in your local Ollama instance before importing a book.

```powershell
ollama pull embeddinggemma:300m
ollama pull qwen3:4b-instruct-2507-q4_K_M
git clone https://github.com/nashio0jj62/Marginalia.git
cd Marginalia
.\START.cmd --samples
```

The first launch prepares a project-local virtual environment, installs the pinned Python requirements and builds the Vite client using the npm lockfile. The optional `--samples` switch downloads three English editions and covers from Project Gutenberg, checks their normalized text hashes and indexes them. Skip the switch for an empty library. After setup, double-click **START.cmd** to reopen the app at [localhost:8765](http://127.0.0.1:8765). Stop the server with Ctrl+C. There are no cloud inference calls or API keys. Only model, dependency and optional sample downloads need network access.

The default Ollama endpoint is **127.0.0.1:11434**. Set `$env:DETECTIVE_OLLAMA_URL` for a different loopback port. This workstation's launcher detects a private copy of the model cache under `.data/models` and uses port 11564. If present, it reuses an adjacent Module 3 Ollama executable. A normal checkout uses the system Ollama installation and has no dependency on another project. When running experiment commands directly against this workstation's cache, set the URL to `http://127.0.0.1:11564` in that shell and keep the launcher running.

**Upgrading from v1.0** · Stop the old server and run `npm run build` before restarting. The new TXT parser fixes a chapter-boundary leak. Previously imported books keep their old index. For affected editions, keep the original file, save any chat you need, then remove the shelf copy and import it again. Deleting a shelf copy clears its progress and history. The three public demo editions are unchanged.

## Use the reader

1. **My Library** accepts EPUB, FB2, text-layer PDF and TXT up to 32 MB. Use Add book or drop a file. SQLite stores extracted text, vectors, thumbnails and progress locally. Removing a book deletes its local index and conversation.
2. **Reading Assistant** opens with no progress for a new import. Select your last completed unit. Numbering follows the imported edition. Check the chapter count before trusting a bookmark. If chapters cannot be detected, use the PDF page boundary or finish an unsegmented book first.
3. Ask in English or Russian. For the Alice sample, try “What did the frightened Rabbit leave behind as he ran away?” at chapter two. Open the highlighted passage. Try a question about a later event to check the refusal. Answers are extractive and keep the source language. Each question is independent. Reducing progress hides later chat turns.
4. **Evaluation** displays recorded rankings, successes, failures and leakage for each method. Filter by run, title, ID or outcome. Open A04 and A05 to compare a recovery with a regression. Select Ranking controls for MiniLM and last-chapter search. Compare the paired runs at the original bookmark and three chapters later. Timing and confidence intervals appear for the runs where they were measured. Passage links need the sample books. The research screens contain whole-book examples and can reveal plot details.
5. **Research Report** renders the Markdown report and offers a local download. The report and saved scores work even without Ollama.

![Reader displaying a verified chapter citation](docs/assistant.jpg)

## What improved

The original two-book study includes 60 questions and 516 passages. A hit requires a complete labeled evidence span in the top five. A safe hit also requires every returned passage to be at or before the bookmark.

| Method | Hit@5 | Safe Hit@5 | Questions with later text |
| --- | ---: | ---: | ---: |
| Baseline | 68.3% | 25.0% | 41 |
| Post-filter | 68.3% | 68.3% | 0 |
| Pre-filter | 76.7% | 76.7% | 0 |
| Pre-filter + BM25 and dense fusion | 83.3% | 83.3% | 0 |

**Safe Hit@5 rose from 15/60 to 50/60** (+58.3 percentage points, +233.3% relative). The paired 95% interval for the difference was +45.0 to +71.7 points. Ordinary Hit@5 improved 22.0% relative. The stronger post-filtered comparison also improved 22.0%. Most of the gain came from the bookmark. On Oz, lexical fusion gained three and lost three cases against pre-filtering.

A fresh pilot replay preserved the two endpoint scores. Pre-filter changed to 47/60 and baseline leakage to 42/60. The application benchmark and its repeat agreed on all 72 questions across three books. On the extra 12 Treasure Island prompts, the hybrid achieved 8 safe hits against zero for the baseline. Generation was evaluated separately. The final reader passed seven of eight positive checks and refused all seven future questions and one unsupported question. These small development probes do not guarantee universal spoiler safety.

### Follow-up checks

The original labels favor recent evidence. Searching just the last chapter finds **55/60** safe hits, but misses every labeled passage when we move the bookmark three chapters ahead. On these 48 delayed cases, whole-book search gets **16**, hybrid gets **35** and a separate MiniLM reranker gets **40**. On the original 60, MiniLM reaches **57**, with a median ranking cost of 349 ms. The app keeps the faster hybrid path. The [report](REPORT.md#9-results) includes matched controls, confidence intervals and regressions.

The current reader checks agreement between an answer proposal, a separately extracted evidence phrase and the source. A new test on four Russian chapters of Pushkin passed **4/6** positive checks and refused all **4** future and **2** unsupported questions. The [frozen protocol](experiments/PROTOCOL.md) and [regression fixture](experiments/boundary-v1.json) preserve the follow-up design and the earlier parser failure.

![Evaluation comparing original retrieval results](docs/evaluation.jpg)

## Reproduce and inspect

Use the environment created by START.cmd. Run commands from the repository root. The first three checks do not need Ollama.

```powershell
.\.venv\Scripts\python.exe report.py
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe -m pytest -q
```

For full re-embedding and generation, start Ollama, check the endpoint above, then run the following. New files go under the ignored .data directory.

```powershell
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe pilot.py .data/pg11.txt --out .data/alice.json
.\.venv\Scripts\python.exe pilot.py .data/pg55.txt --oz --out .data/oz.json
.\.venv\Scripts\python.exe study.py
.\.venv\Scripts\python.exe study.py --generation
.\.venv\Scripts\python.exe control.py
.\.venv\Scripts\python.exe verify.py --live
```

- `control.py` fetches four Russian Wikisource chapters into the local cache using Windows curl.exe and runs in a temporary database. For the optional ONNX experiment, see [reproduction steps](REPORT.md#14-reproduction-instructions). The default installation needs neither MiniLM nor its Python dependencies.
- [Summary](SUMMARY.md), [Alice cases](RESULTS.md), [Oz cases](OZ.md) and [machine-readable experiments](experiments/) include intermediate results. The initial [pilot archive](PILOT.md) records the original workflow. Prefer the commands above to avoid overwriting historical runs.
- The standalone CLI also works with a local book. Run `python ask.py .data/pg11.txt --through 2 --question "What did the frightened Rabbit leave behind as he ran away?"` with the project environment active.
- The optional end-to-end recording test needs Google Chrome, all three samples, the built UI and Ollama. Install `playwright==1.66.0` with the project Python, run `python -m playwright install ffmpeg`, set `$env:MARGINALIA_DEMO='1'` and run `python -m pytest demo_test.py -s`. It records a separate test library under .data/recording. The published MP4 adds synthetic narration and optional English captions.
- To develop the web UI, run `npm run dev` alongside the API. Use `npm run build` after changes. Reinstall with `npm ci` and `python -m pip install -r requirements.txt` after dependency updates.

## Limits and troubleshooting

A missing text layer requires OCR. Heading detection is heuristic, especially in editions with front matter, nested sections or inconsistent numbering. The app cannot guarantee that the printed and detected chapter numbers agree. The model can choose an irrelevant sentence or abstain despite useful evidence. Open the passage to verify the answer.

If the model service is unavailable, run `ollama list` against the correct local store and check both tags. On small GPUs the first answer or a model swap can take several seconds. If a public edition changes, the sample installer stops on a hash mismatch. Check its chapter boundaries and labels before scoring a replacement. Keep the server on loopback. Local storage is unencrypted.

The three optional sample editions and covers come from Project Gutenberg, [Alice](https://www.gutenberg.org/ebooks/11), [Oz](https://www.gutenberg.org/ebooks/55) and [Treasure Island](https://www.gutenberg.org/ebooks/120). Repository screenshots show only these public examples. User books, database files, private submission details, models and virtual environments stay outside Git.
