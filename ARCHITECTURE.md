# Marginalia architecture

The application is a single-user Windows process with a loopback HTTP API, a local model server and a SQLite database. Vite builds the client into static files. FastAPI serves those files and the API at the same origin. Fonts and icons are bundled locally.

## Book import

```mermaid
flowchart LR
    U[EPUB / FB2 / TXT / text PDF] --> P[books.parse]
    P --> C[Ordered chapters or pages]
    P --> M[Title, author, optional JPEG cover]
    C --> W[Original slices and normalized words]
    W --> E[EmbeddingGemma via local Ollama]
    E --> D[(SQLite)]
    M --> D
    W --> D
```

The upload endpoint accepts up to 32 MB. TXT supports UTF-8, UTF-16 with a byte order mark and a Windows-1251 fallback. It recognizes English and Russian headings, numeric or Roman dividers, title and author fields, and common bylines. EPUB uses the package spine and HTML headings. FB2 uses the main bodies, sections, author fields and binary cover. PDF uses the text layer and tries chapter headings, then top-level outline destinations, then physical pages. A file without a text layer needs OCR outside the application.

For plain text, explicit chapter numbers and all-decimal sequences are checked for continuity. Gaps and unknown explicit numbers fall back to a single book. Word numbers include English one through ninety-nine and Russian feminine ordinals through twenty. Mixed titled dividers such as “2. Встреча” are retained. Bare Roman headings follow document order. This cannot detect every missing or unconventional heading. The fix applies when building a new index.

A title can fall back to the filename stem. Missing authors are shown explicitly. Covers are decoded locally and re-encoded as JPEG. Plain text has no embedded cover. The three optional demo covers are fetched by the sample installer only. No filename or title is sent to a cover lookup service on upload.

An uploaded book's ID is the file SHA-256. Re-importing identical bytes preserves its bookmark. The reading units use one-based sequence numbers. The last indexable position in each chunk is exclusive. A chunk spans at most 180 Unicode word tokens, advances 130 tokens and never crosses a detected unit. The original slice retains case, punctuation and line breaks. Normalized words feed the index. The book and vectors are inserted together after embedding succeeds.

## Reading path

```mermaid
sequenceDiagram
    participant UI as Reader
    participant API as FastAPI
    participant DB as SQLite
    participant Local as Ollama
    UI->>API: Book ID, question, expected bookmark
    API->>DB: Read persisted bookmark
    API->>DB: Select book chunks with chapter <= bookmark
    API->>Local: Embed question
    Local-->>API: Normalized query vector
    API->>API: Dense ranking + BM25 + RRF
    API->>API: Build numbered sentences from allowed top five
    API->>Local: Question and candidate text
    Local-->>API: Proposed answer and sentence ID
    API->>API: Check ID and content word overlap
    API->>Local: Question, quote and bounded context
    Local-->>API: Confirming phrase or empty output
    API->>API: Check agreement and slice original text or refuse
    API->>DB: Save exchange with its bookmark
    API-->>UI: Verified slice, source and highlight offsets or refusal
```

The persisted bookmark is authoritative. A zero bookmark locks the chat. A changed bookmark invalidates a stale question. Lowering progress hides whole exchanges from later bookmarks, including their questions. History is displayed locally. Only the current question and eligible passages go to the model. No chat transcript is appended to the model context.

The exact dense search scans an eligible prefix using normalized 768-dimensional vectors stored as double-precision blobs. BM25 computes statistics on the same prefix. Reciprocal rank fusion takes the top 20 from each branch with a rank constant of 20 and returns at most five. When all lexical matches are absent, dense order wins. This keeps multilingual lookups from inheriting arbitrary ties. Local scans avoid a separate vector service at this scale.

The generator uses structured output and a fixed seed. It proposes a short answer and a numbered sentence. The server discards the free-form answer after checking for a shared content token, including short names and numbers. A second call to the same model sees the quote, up to 280 preceding and 140 following characters in that passage and the question. It sees no proposed answer. A non-function token must occur in the proposal, the selected sentence and the second extraction. The server checks the selected ID, maps it to a specific original passage and returns only that substring. This blocks invented plot details from appearing as generated prose. A weak overlap test can still pass an irrelevant choice. Exact source membership does not imply relevance. No source is shown for refusals.

## Storage and API

| Resource | Behavior |
| --- | --- |
| GET, POST /api/books | List the shelf or upload a book as multipart field `file` |
| DELETE /api/books/{id} | Remove a library copy, vectors and exchanges through foreign keys |
| GET /api/books/{id}/cover | JPEG thumbnail |
| PUT /api/books/{id}/bookmark | Set `through` between zero and the number of units |
| GET, POST /api/books/{id}/chat | Read allowed history or submit `question` and `through` |
| GET /api/evaluation | Read committed per-question experiment outputs |
| GET /api/evaluation/{number}/{chapter}/{offset} | Resolve public sample passages only |
| GET /api/report | Read the same Markdown report distributed in the repository |

SQLite holds books, chunks and exchanges. Uploaded originals are parsed in memory and the extracted text remains in the database. The application does not encrypt the local database. Protect the computer account accordingly. The public research view intentionally compares unrestricted search against filtered search. Its passage endpoint can query only sample IDs. It has no path to a private upload. Reading Assistant never uses this endpoint.

## Reproducibility

- `pilot.py` and `report.py` retain the historical ASCII protocol and offline summaries. `PILOT.md` preserves the original narrative.
- `study.py` compares four strategies with the application's rank function. It saves timings, hashes, ranks and chapter-cluster intervals separately from the pilot.
- Generation probes pass through the same SQL prefix selection and sentence selector as live chat. Public outputs store citation coordinates and hashes. `verify.py --live` reconstructs the slices from the sample texts.
- `stress.py` compares two additional rankings across 120 bookmark scenarios. MiniLM is an offline experiment. Its dependencies are imported only when scoring. `control.py` uses an isolated database for the Russian prompts and boundary regression.
- The demo test copies only the three public sample rows and chunks into a disposable database and starts an isolated application instance. It checks visible results before advancing. No existing chat history enters a recording.

The API binds to loopback. It has no accounts or multi-user authorization. Do not expose it to a network. Uploaded books, the local database, generated videos, the submission TXT, models, environment files and build outputs are excluded from version control.
