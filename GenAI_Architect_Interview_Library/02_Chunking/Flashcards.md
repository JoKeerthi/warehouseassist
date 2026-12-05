---
topic: 02 · Chunking Strategies
revision: 2026-12-05
status: COMPLETE
---

# Chunking — Flashcards

Print duplex, **flip on long edge**, 100% scale. Odd pages = questions, even pages = answers. Cut on dashed lines.
Categories: Fundamentals · Implementation · Architecture · Production · Advanced · Traps.

## Fundamentals

### Card 01 · Fundamentals
**Q:** Why do we chunk documents in RAG at all?
**Recall:** Limits · dilution · context budget · citations

**Answer:** The chunk is both the retrieval unit and the grounding unit. Chunking keeps inputs inside embedding limits, gives each vector one focused meaning, and fits top-k results into the LLM context budget with precise citations.
**Key terms:** embedding input limit, semantic dilution, context window, lost-in-the-middle
**Example:** 60-page policy → ~200 section chunks of ≤512 tokens, each citable by page.
**Trade-off:** Small = precise but context-poor; large = context-rich but diluted.
**Follow-up:** How do you get precision *and* context? (parent-child)

### Card 02 · Fundamentals
**Q:** Fixed vs. recursive vs. semantic chunking — one line each.
**Recall:** Count · separators · embeddings

**Answer:** Fixed cuts every N tokens. Recursive tries `\n\n` → `\n` → `" "` → `""` until pieces fit, so paragraphs and sentences survive. Semantic embeds sentences and breaks where adjacent similarity drops.
**Techniques:** `RecursiveCharacterTextSplitter`, `SemanticChunker` (percentile / std-dev / IQR / gradient)
**Trade-off:** Semantic costs embeddings at ingest and gives variable sizes, often for small gains over recursive + structure.
**Follow-up:** When would you pay for semantic chunking?

### Card 03 · Fundamentals
**Q:** What is "semantic dilution" and how does chunk size cause it?
**Recall:** One vector, many topics

**Answer:** An embedding compresses a whole chunk into one vector. If the chunk covers several topics, the vector is an average of them and sits far from any specific question, so similarity scores drop and the chunk ranks lower.
**Key terms:** mean pooling, topical coherence, embedding granularity
**Example:** A 3,000-token chunk covering leave, travel and expenses ranks below a 300-token "parental leave" chunk.
**Trade-off:** Fixing dilution with tiny chunks loses context → small-to-big retrieval.
**Follow-up:** How does late chunking address this?

### Card 04 · Fundamentals
**Q:** Retrieval unit vs. synthesis unit — why separate them?
**Recall:** Match on small, answer with big

**Answer:** The best unit for *matching* a question (short, focused) is rarely the best unit for *answering* it (enough surrounding context). Decoupling them lets you rank precisely and still give the LLM complete context.
**Techniques:** parent-child, sentence-window, auto-merging, hierarchical node parser
**Example:** Match one sentence about notice periods; send the full "Termination" section.
**Trade-off:** More storage and a lookup step at query time.
**Follow-up:** Which LlamaIndex components implement this?

### Card 05 · Fundamentals
**Q:** What does chunk overlap do, and what is a typical value?
**Recall:** Boundary protection · 10–25%

**Answer:** Overlap repeats the end of one chunk at the start of the next, so a fact that straddles a boundary still appears whole in at least one chunk. Typical overlap is 10–25% of chunk size.
**Key terms:** stride = size − overlap, sliding window
**Example:** 512-token chunks with 64-token overlap (12.5%).
**Trade-off:** More overlap = more chunks, cost and near-duplicate hits.
**Follow-up:** When would you use zero overlap? (structure-based sections, parent chunks)

### Card 06 · Fundamentals
**Q:** Which chunk size suits which question type?
**Recall:** Factoid · procedural · summary

**Answer:** Factoid lookups favour small chunks (128–256 tokens). Explanations and procedures favour 512–1,024 or parent-child. Summaries need section- or document-level units, often a separate summary index.
**Key terms:** query intent, granularity, summary index
**Example:** IT helpdesk "what is the VPN URL?" → small; "how do I set up VPN on Mac?" → section.
**Trade-off:** One size never fits all intents; multi-granularity indexes add complexity.
**Follow-up:** How would you route queries to different indexes?

## Technical implementation

### Card 07 · Implementation
**Q:** Why measure chunk size in tokens, and how?
**Recall:** Model limits are tokens

**Answer:** Embedding and LLM limits and costs are in tokens; characters per token vary by language and content. Use the embedding model's tokenizer as the length function.
**Key terms:** `tiktoken`, `cl100k_base`, length function
**Example:** `from_tiktoken_encoder(encoding_name="cl100k_base", chunk_size=512, chunk_overlap=64)`; Azure Text Split `unit: azureOpenAITokens` (preview API).
**Trade-off:** Tokenizing adds ingest CPU; negligible versus embedding calls.
**Follow-up:** Azure Text Split default unit? (characters)

### Card 08 · Implementation
**Q:** How does `RecursiveCharacterTextSplitter` work internally?
**Recall:** Separator list, recurse, merge

**Answer:** It splits on the first separator (`\n\n`). Any piece still over `chunk_size` is split again with the next separator (`\n`, then `" "`, then `""`). Small pieces are then merged back up to `chunk_size`, with `chunk_overlap` carried between chunks.
**Key terms:** separators, length_function, keep_separator
**Example:** Add domain separators such as `"\nArticle "` for contracts.
**Trade-off:** Structure-blind: a heading can end up at the bottom of the previous chunk.
**Follow-up:** Defaults? (chunk_size 4000 chars, overlap 200)

### Card 09 · Implementation
**Q:** How does semantic chunking pick its breakpoints?
**Recall:** Sentence embeddings · distance · threshold

**Answer:** Split into sentences (optionally buffered with neighbours), embed each, and compute cosine distance between adjacent ones. Break wherever distance exceeds a threshold: percentile (e.g. 95th), standard deviation, interquartile range or gradient.
**Techniques:** LangChain `SemanticChunker`, LlamaIndex `SemanticSplitterNodeParser` (`breakpoint_percentile_threshold`)
**Trade-off:** One embedding call per sentence at ingest; chunk sizes are unbounded, so cap them afterwards.
**Follow-up:** What happens to a 5,000-token coherent section? (needs a size cap)

### Card 10 · Implementation
**Q:** How do you chunk Markdown or HTML by structure?
**Recall:** Headers → metadata → re-split

**Answer:** Split on headings with `MarkdownHeaderTextSplitter` / `HTMLHeaderTextSplitter`, which records the heading path as metadata. Re-split oversized sections with a recursive token splitter, then prepend title + heading path to each chunk before embedding.
**Key terms:** heading path, contextual chunk header, metadata inheritance
**Example:** `Employee Handbook > Leave > Parental leave` prefixed to every chunk in that section.
**Trade-off:** Depends on clean structure; scanned PDFs need a layout model first.
**Follow-up:** How do you get Markdown from a PDF? (Document Layout skill / Docling)

### Card 11 · Implementation
**Q:** How do you implement chunking in Azure AI Search without custom code?
**Recall:** Skillset · split · embed · project

**Answer:** Integrated vectorization: indexer → skillset with Document Layout or Text Split skill → Azure OpenAI Embedding skill → index projections map one source doc to many chunk docs with a `parent_id`.
**Key terms:** `textSplitMode: pages`, `maximumPageLength`, `pageOverlapLength`, `indexProjections`, `skipIndexingParentDocuments`
**Trade-off:** Built-in = less code, less control; semantic/agentic chunking needs a Custom Web API skill.
**Follow-up:** How do you handle deletes and updates? (change detection, deletion policy)

### Card 12 · Implementation
**Q:** Text Split skill — the key parameters?
**Recall:** Mode · unit · length · overlap

**Answer:** `textSplitMode` (`pages` or `sentences`); `unit` (`characters` default, or `azureOpenAITokens` (preview API) with `azureOpenAITokenizerParameters.encoderModelName`, e.g. `cl100k_base`); `maximumPageLength` (default 5,000 chars); `pageOverlapLength`; `maximumPagesToTake`. Output: `textItems`.
**Key terms:** skill context `/document`, output `/document/pages/*`
**Example:** pages mode, 512 tokens, 128 overlap → feeds the embedding skill per page.
**Trade-off:** Size-based only; no heading awareness (use Document Layout skill for that).
**Follow-up:** Where does the overlap setting apply? (pages mode only)

### Card 13 · Implementation
**Q:** How do you chunk source code?
**Recall:** AST · functions · classes

**Answer:** Split on syntactic units — functions, classes, methods — using a parser (tree-sitter) or language-specific separators. Keep imports / class signature as context, and store file path, symbol name and language as metadata.
**Techniques:** `RecursiveCharacterTextSplitter.from_language(Language.PYTHON)`, LlamaIndex `CodeSplitter`
**Example:** Each Python function becomes a chunk prefixed with `module.Class.method` and its docstring.
**Trade-off:** Very long functions still need splitting; cross-file context is lost.
**Follow-up:** How would you add call-graph context? (graph metadata / code index)

### Card 14 · Implementation
**Q:** How do you make chunking idempotent for incremental updates?
**Recall:** Deterministic IDs · delete-then-upsert

**Answer:** Generate chunk IDs deterministically (hash of doc ID + chunk ordinal/offset + content version). On document change, delete all chunks for that `parent_id` and upsert the new set; on deletion, remove by `parent_id`.
**Key terms:** change detection, high-water mark, soft-delete, parent key
**Example:** SharePoint page edited → 14 old chunks removed, 15 new chunks indexed.
**Trade-off:** Re-chunking a whole document on small edits costs embeddings; diffing chunks is complex.
**Follow-up:** How do index projections handle this in Azure? (parent key cleanup)

## Architecture

### Card 15 · Architecture
**Q:** What is parent-child (small-to-big) retrieval and why use it?
**Recall:** Match small, return big

**Answer:** Embed small child chunks (~128–300 tokens) for precise matching; store larger parents (section / ~2k tokens). At query time, retrieve children, dedupe their `parent_id`s, send parents to the LLM.
**Techniques:** `ParentDocumentRetriever`, `HierarchicalNodeParser` + `AutoMergingRetriever`, sentence-window
**Trade-off:** Extra storage and lookup; parents can blow the context budget → cap or rerank parents.
**Follow-up:** How is auto-merging different? (merges up when enough siblings hit)

### Card 16 · Architecture
**Q:** Sentence-window retrieval — how does it work?
**Recall:** Embed one sentence, return its neighbours

**Answer:** Each sentence is a node; its surrounding window (e.g. 3 sentences either side) is stored as metadata. Retrieval matches the single sentence; a post-processor replaces it with the window before generation.
**Techniques:** LlamaIndex `SentenceWindowNodeParser` + `MetadataReplacementPostProcessor`
**Example:** Legal Q&A where one clause matches but the conditions are in adjacent sentences.
**Trade-off:** Many tiny vectors (index size); windows can cut through section boundaries.
**Follow-up:** Sentence-window vs. parent-child?

### Card 17 · Architecture
**Q:** How would you design chunking for a mixed corpus (policies, spreadsheets, emails, code)?
**Recall:** Route by type · one schema

**Answer:** Route by content type to specialised chunkers — structure-based for policies, table/row-aware for spreadsheets, thread/message-based for email, AST for code — but write all chunks to a common index schema (`content`, `vector`, `doc_type`, `parent_id`, `heading_path`, ACL fields).
**Key terms:** content-type router, unified schema, per-type evaluation
**Trade-off:** More pipelines to operate vs. markedly better quality per type.
**Follow-up:** One index or several? (filters vs. separate indexes per type)

### Card 18 · Architecture
**Q:** Where does chunking sit relative to parsing, enrichment and embedding?
**Recall:** Parse → clean → chunk → enrich → embed → index

**Answer:** After parsing (OCR, layout → Markdown) and cleaning (boilerplate, headers/footers), before enrichment (title, heading path, summaries, ACLs) and embedding. Enrichment travels with each chunk so it can be embedded and filtered.
**Key terms:** ingestion pipeline, skillset, enrichment tree
**Example:** Azure: Document Layout skill → Text Split → Embedding skill → index projections.
**Trade-off:** Any change upstream of embedding forces re-embedding.
**Follow-up:** What do you store besides the vector?

### Card 19 · Architecture
**Q:** How does chunking affect hybrid search and reranking?
**Recall:** BM25 likes terms · rerankers can't recover splits

**Answer:** BM25 benefits when exact terms and headings stay together; vectors benefit from focused chunks. A reranker only reorders candidates — it cannot recover a fact split away from its context, so fix chunking before tuning rerankers.
**Key terms:** RRF, cross-encoder, semantic ranker, candidate set
**Example:** Product code in a header + spec in the body → keep together or add heading path.
**Trade-off:** Larger chunks help BM25 recall but hurt vector precision.
**Follow-up:** Reranker input limits? (semantic ranker truncates long inputs)

## Production engineering

### Card 20 · Production
**Q:** RAG finds the right document but answers are incomplete. What do you check in chunking?
**Recall:** Span · overlap · tables · context

**Answer:** Answer likely spans chunks or lost context. Inspect retrieved chunks for the failing questions; check splits mid-list or mid-table, overlap, missing heading context, and whether top-k is full of near-duplicates.
**Techniques:** overlap, parent-child, contextual headers, table-aware, MMR/dedupe
**Example:** Benefits table split from its header → model guesses values; fix by repeating headers.
**Follow-up:** Which metric shows this? (context recall)

### Card 21 · Production
**Q:** What does changing the chunking strategy cost on a large live index?
**Recall:** Re-embed · re-index · blue-green

**Answer:** Every chunk changes, so you re-chunk, re-embed and re-index everything. Build a new index in parallel, evaluate it on the golden set, then switch an alias or app config (blue-green) and keep the old index for rollback.
**Key terms:** index versioning, deterministic chunk IDs, embedding cost, idempotent ingestion
**Trade-off:** Doubled storage and embedding spend during cut-over versus zero-downtime and safe rollback.
**Follow-up:** How would you estimate the embedding cost?

### Card 22 · Production
**Q:** How do you estimate embedding cost for a corpus?
**Recall:** Tokens × overlap × price

**Answer:** Total tokens ≈ corpus tokens × (1 + overlap ratio) (+ any contextual headers/summaries). Cost = total tokens × embedding price per token. Add index storage: chunks × (dimensions × bytes per value + text + metadata).
**Key terms:** overlap multiplier, dimensions, quantization
**Example:** 2B tokens, 25% overlap → 2.5B tokens to embed; 1536-dim float32 ≈ 6 KB per vector.
**Trade-off:** Fewer dimensions / quantization cut storage at some recall loss.
**Follow-up:** How do you reduce re-embedding on model change? (it is unavoidable — version the index and budget for it)

### Card 23 · Production
**Q:** How do you choose and prove a chunking configuration?
**Recall:** Golden set · A/B configs · metrics

**Answer:** Build a golden set (questions + expected source passages). Index 2–3 candidate configs; compare recall@k / hit rate, context precision and recall, faithfulness, answer correctness, tokens per answer and latency. Pick the cheapest config meeting the quality gates.
**Techniques:** RAGAS, Azure AI Evaluation SDK, LangSmith experiments
**Example:** 256 vs. 512 vs. 1024 tokens; 512/64 wins on context recall.
**Trade-off:** Golden sets cost SME time and drift with content.
**Follow-up:** How big should the golden set be?

### Card 24 · Production
**Q:** How do you handle tables when chunking?
**Recall:** Keep whole · repeat header · serialize

**Answer:** Detect tables with a layout model and keep them as Markdown/HTML. Small tables stay in one chunk; large tables are split by row groups with the header row repeated in each. Optionally serialize rows ("Plan: Gold; Deductible: $500") or index an LLM summary of the table as a separate vector.
**Key terms:** table-aware chunking, row serialization, multi-vector
**Trade-off:** Summaries add LLM cost; splitting by rows loses cross-row comparisons.
**Follow-up:** Text-to-SQL instead? (for large numeric tables, yes)

### Card 25 · Production
**Q:** How do you deal with headers, footers and boilerplate?
**Recall:** Clean before chunking

**Answer:** Remove repeated page headers/footers, page numbers, legal disclaimers and navigation text before chunking; otherwise they appear in every chunk, dominate similarity and pollute BM25. Layout models label `pageHeader`/`pageFooter` roles; frequency-based detection works for others.
**Key terms:** boilerplate removal, near-duplicate detection, MinHash
**Example:** "Confidential – Company X" on every page matched every query mentioning "Company X".
**Trade-off:** Over-aggressive cleaning can delete meaningful repeated text.
**Follow-up:** How do you dedupe whole documents? (hash / MinHash)

### Card 26 · Production
**Q:** How do chunk size and top-k interact with cost and latency?
**Recall:** Context tokens = k × size

**Answer:** Generation input ≈ k × chunk tokens + prompt + history. Doubling chunk size or k roughly doubles context cost and time-to-first-token, and can trigger lost-in-the-middle. Retrieve wider (e.g. 50), rerank, then send a small top-n.
**Key terms:** context budget, reranking, TTFT, prompt caching
**Example:** k=5 × 512 ≈ 2.5k tokens of context.
**Trade-off:** Fewer chunks = cheaper but riskier recall.
**Follow-up:** What do you do when parents exceed the budget?

## Advanced concepts

### Card 27 · Advanced
**Q:** What is contextual retrieval (Anthropic)?
**Recall:** LLM-written context per chunk

**Answer:** Before indexing, an LLM reads the whole document and writes a short (≈50–100 token) context for each chunk, which is prepended before embedding and BM25 indexing. Anthropic reported 35% fewer failed retrievals with contextual embeddings, 49% with contextual BM25 added, and 67% with reranking.
**Key terms:** contextual embeddings, contextual BM25, prompt caching
**Trade-off:** One LLM call per chunk at ingest (mitigated by caching the document).
**Follow-up:** Cheaper alternative? (heading-path headers)

### Card 28 · Advanced
**Q:** What is late chunking?
**Recall:** Embed first, chunk second <span class="tag emerging">EMERGING</span>

**Answer:** Run the whole document (up to the model's long context) through the embedding model to get token-level embeddings, then mean-pool tokens per chunk span. Each chunk vector is conditioned on the full document, so pronouns and references keep their meaning.
**Key terms:** token embeddings, long-context embedding model, Jina (2024)
**Trade-off:** Needs a long-context model with token-level output; not available via most hosted APIs.
**Follow-up:** Late chunking vs. contextual retrieval?

### Card 29 · Advanced
**Q:** What are propositions as retrieval units?
**Recall:** Atomic self-contained facts

**Answer:** An LLM rewrites text into atomic, self-contained statements with references resolved ("The Eiffel Tower is 330 m tall"). Each proposition is indexed. Dense X Retrieval (2023) reported better retrieval than passage- or sentence-level units on its open-domain QA benchmarks.
**Key terms:** propositionizer, agentic chunking, decontextualization
**Trade-off:** High ingest cost, many more vectors, and rewriting can introduce errors.
**Follow-up:** When is that worth it? (high-value, low-volume corpora)

### Card 30 · Advanced
**Q:** Hierarchical chunking with auto-merging — how does it work?
**Recall:** 2048 / 512 / 128 · merge up

**Answer:** Build a tree of chunks at several sizes (LlamaIndex default 2048 → 512 → 128 tokens). Only leaves are embedded. If enough leaves under one parent are retrieved, they're replaced by the parent, giving larger coherent context automatically.
**Techniques:** `HierarchicalNodeParser`, `AutoMergingRetriever`, docstore
**Trade-off:** More moving parts; the merge threshold needs tuning.
**Follow-up:** How would you do this in Azure AI Search? (custom: parent index + lookup)

### Card 31 · Advanced
**Q:** How do you chunk multimodal documents (images, diagrams)?
**Recall:** Caption · link · multimodal vector

**Answer:** Extract figures with a layout model. Generate a text description (vision LLM) or use a multimodal embedding, and store the figure as its own chunk linked to the surrounding section and page. Keep figure captions with the image chunk.
**Key terms:** verbalization, multimodal embeddings, figure extraction
**Example:** Network diagram → generated description indexed; image URL kept for citation display.
**Trade-off:** Vision calls at ingest add cost; descriptions can miss details.
**Follow-up:** Which Azure skill extracts images? (verify current skill options)

## Interview traps and follow-ups

### Card 32 · Traps
**Q:** "We use 50% overlap to maximise recall." Good idea?
**Recall:** Duplicates crowd top-k

**Answer:** Usually not. Heavy overlap inflates index and embedding cost about 2×, and near-duplicate chunks fill top-k, reducing diversity. Typical overlap is 10–25%, and you should validate it with recall@k and context precision.
**Techniques:** MMR, hash dedupe, parent-child instead of overlap
**Trade-off:** Some overlap protects boundary facts; past that, returns diminish fast.
**Follow-up:** Where did the "512 tokens / 25% overlap" guidance come from? (Microsoft Azure AI Search tests, 2023)

### Card 33 · Traps
**Q:** "Long-context models make chunking unnecessary." Agree?
**Recall:** Cost · latency · attention · access control

**Answer:** No. Corpora are far larger than any context window. Stuffing more context raises cost and latency, suffers lost-in-the-middle effects, and prevents per-chunk security trimming and citations. Long context changes chunk size and top-k, not the need for retrieval.
**Key terms:** context window, lost-in-the-middle, RAG vs. long context
**Trade-off:** For small, static document sets, long context can be simpler.
**Follow-up:** When would you skip RAG?

### Card 34 · Traps
**Q:** "We'll fix poor retrieval with a better reranker." What's the trap?
**Recall:** Reranker reorders only

**Answer:** A reranker only reorders the candidate set retrieval produced. If the answer is split across chunks, buried in a diluted chunk or never retrieved, reranking can't fix it. Check recall@k of the candidate set first; fix parsing and chunking before tuning rerankers.
**Key terms:** candidate recall, cross-encoder, pipeline order
**Trade-off:** Rerankers add latency per query; chunking fixes cost a re-index.
**Follow-up:** How do you measure candidate recall? (recall@50 on golden set)

### Card 35 · Traps
**Q:** Your chunks are perfect but answers cite the wrong page. Why?
**Recall:** Metadata lost in the pipeline

**Answer:** Page and location metadata were dropped or misaligned during parsing/chunking — e.g. text concatenated across pages before splitting, or offsets not mapped back. Carry page number, bounding region and heading path through every stage.
**Key terms:** provenance, page mapping, bounding regions, citations
**Example:** Document Intelligence returns page numbers per paragraph; keep them when merging into chunks (store page range).
**Trade-off:** Richer metadata = larger index and more pipeline code.
**Follow-up:** How do you display citations to users?
