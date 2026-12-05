---
topic: 02 · Chunking Strategies
revision: 2026-12-05
status: COMPLETE
---

# Chunking — Interview Answer Playbook

Each question has three levels: **L1** (30 s) answers the question; **L2** (2 min) adds implementation and trade-offs; **L3** is for Principal-level follow-ups.
Speak L1 first, and go deeper only when the interviewer asks.

## Q1. "How do you decide on a chunking strategy, chunk size and overlap for an enterprise RAG system?"

!!! keywords "Keyword checklist before you speak"
    Document types → structure-aware → recursive token split → 512 / 10–25% → heading path → parent-child → golden set → recall@k, context precision, faithfulness → re-index cost.

!!! l1 "Level 1 — 30-second answer"
    I start from the documents, not from a number. For structured enterprise content I chunk by document structure — sections from a layout model — and re-split oversized sections recursively, measured in embedding-model tokens. My starting point is about 512 tokens with 10–25% overlap. I use parent-child retrieval when answers need more context than the matched span. Then I treat chunking as a tunable configuration and choose it on a golden dataset, using retrieval recall@k and faithfulness rather than intuition.

!!! l2 "Level 2 — 2-minute answer"
    **1. Profile the corpus.** Document types (policies, contracts, manuals, tables, code), structure quality, typical question type (factoid vs. procedural vs. summarisation).

    **2. Parse before you chunk.** Use a layout model (Document Intelligence via the Document Layout skill) to get Markdown with headings and tables. Chunk quality is capped by parse quality.

    **3. Choose per document type.**

    - Structured docs → section-based, then recursive token split inside large sections.
    - Narrative / transcripts → recursive with overlap; semantic only if evaluation shows a gain.
    - Tables → keep whole, or split by rows and repeat the header.
    - Code → AST-aware.

    **4. Size and overlap.** Start at ~512 tokens with 10–25% overlap. Microsoft's Azure AI Search experiments found 512/25% the best of the configurations they tested. Go smaller for factoid lookup, larger or parent-child for procedures.

    **5. Enrich.** Prepend title and heading path before embedding. Store `parent_id`, page, version and ACL groups for filtering and security trimming.

    **6. Prove it.** Run a golden set (~200–500 questions) against 2–3 candidate configs. Compare recall@k, context precision and recall, faithfulness, and token cost per answer, then pick the cheapest config that meets the quality gates.

    **Trade-off to state:** smaller chunks improve ranking precision but starve the generator of context. Parent-child gives both, at the cost of storage and retrieval complexity.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why not just use semantic chunking?"** It puts embedding cost at ingest, produces unbounded and variable chunk sizes, and needs threshold tuning (percentile / std-dev / IQR / gradient). Published comparisons show inconsistent gains over recursive + structure-aware splitting. I use it for long unstructured text with topic drift, and only if the eval delta justifies re-embedding cost.

    **"Chunks lose meaning out of context — 'the company shall…'."** Use contextual chunk headers (title + heading path), or Anthropic-style *contextual retrieval*: an LLM writes a 50–100-token document-aware preamble per chunk, which is then embedded and BM25-indexed. Anthropic reported 49% fewer failed retrievals, and 67% with reranking. Prompt caching keeps ingest cost reasonable. An emerging alternative is *late chunking*: embed the whole document with a long-context model, then pool token embeddings per chunk.

    **"How does this work at 5M documents with daily changes?"** Use deterministic chunk IDs, incremental indexing with change detection, and a deletion policy for removed sources. Strategy changes are a full re-embed, so I version the index and cut over blue-green via an alias or config switch after the eval gate. I estimate cost as tokens × (1 + overlap ratio) × embedding price.

    **"How does chunking interact with hybrid search and reranking?"** BM25 benefits from chunks that keep exact terms and headings together. The vector side benefits from focused chunks. A cross-encoder or semantic reranker reorders the candidate set but can't recover a fact that was split away, so chunking fixes come before reranker tuning.

#### Architecture sketch (draw this on the whiteboard)
```
Blob/SharePoint → Indexer → Skillset[Document Layout → (Text Split if >512) → Embedding]
    → Index projections (parent_id) → chunks index (text, vector, heading_path, acl_groups)
Query → hybrid (BM25 + HNSW, RRF) → semantic ranker → expand to section → GPT model w/ citations
```

## Q2. "Compare fixed, recursive and semantic chunking. When is semantic chunking not worth it?"

!!! keywords "Keyword checklist before you speak"
    Content-blind → boundary-aware → meaning-aware · separators · breakpoint threshold · ingest cost · variable size · eval delta.

!!! l1 "Level 1 — 30-second answer"
    Fixed chunking cuts every N tokens and ignores content, so it's cheap but breaks sentences and tables. Recursive splitting tries paragraph, then line, then word boundaries until pieces fit, which is my default. Semantic chunking embeds sentences and splits where meaning shifts. It produces coherent chunks but costs embeddings at ingest and gives unpredictable sizes. I only use it when evaluation shows a measurable gain, typically on long unstructured text like transcripts.

!!! l2 "Level 2 — 2-minute answer"
    **1. Fixed / token.** Deterministic, fast, easy to re-run. It's my baseline and fine for uniform text such as logs.

    **2. Recursive.** Uses a separator hierarchy (`\n\n` → `\n` → space → char), then merges pieces up to the size limit with overlap. It keeps paragraphs and sentences intact at almost no extra cost.

    **3. Semantic.** Sentence embeddings, cosine distance between neighbours, and a breakpoint threshold (percentile, standard deviation, IQR or gradient). It gives topic-coherent chunks.

    **4. When semantic is not worth it:**

    - Documents already have structure (headings): structure-based splitting gives coherence for free.
    - High-churn content, where per-sentence embedding at every update is costly.
    - Strict size budgets, because semantic chunks are unbounded and need a second split anyway.
    - No eval delta: if recall@k doesn't move on the golden set, it's pure cost.

    **Trade-off:** coherence versus ingest cost and determinism.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How do you tune the threshold?"** Sweep percentile 85–98 on a sample. Measure chunk-size distribution and retrieval metrics, and reject settings that produce many tiny chunks (noise) or giant ones (dilution).

    **"Isn't semantic chunking just topic segmentation?"** Yes. It is a greedy, local version of TextTiling-style segmentation using embeddings. It only looks at adjacent sentences, so it misses document-level structure.

    **"What about LLM/agentic chunking?"** An LLM decides boundaries or writes propositions. This gives the highest coherence but is slow, costly and non-deterministic. I reserve it for small, high-value corpora and pin the model and prompt version so results are reproducible.

## Q3. "How do you chunk complex PDFs with tables, images and multi-column layouts?"

!!! keywords "Keyword checklist before you speak"
    Layout model → reading order → Markdown → sections → table-aware → figure verbalization → page/bounding metadata → quality gate.

!!! l1 "Level 1 — 30-second answer"
    I don't chunk raw PDF text. I first run a layout model, Document Intelligence through the Document Layout skill or Docling, which restores reading order across columns and outputs Markdown with headings and tables. I chunk by section, keep tables intact or split them by rows with the header repeated, and turn figures into text descriptions linked to their section. Page numbers and regions travel with each chunk for citations.

!!! l2 "Level 2 — 2-minute answer"
    **1. Parse.** Run a layout model to get reading order, headings, tables (with merged cells), figures, and page header/footer roles. Plain text extraction scrambles multi-column layouts.

    **2. Clean.** Drop page headers and footers and repeated boilerplate.

    **3. Sections.** Split on H1–H3 and re-split long sections by tokens.

    **4. Tables.** Keep small tables whole as Markdown or HTML. Split large tables by row groups and repeat the header. Optionally index a table summary or row-serialised text, and route numeric questions to text-to-SQL when tables are the system of record.

    **5. Figures.** Extract images and generate a description with a vision model, or use multimodal embeddings. Keep the caption and the link to the image.

    **6. Metadata.** Store page range, bounding regions and heading path per chunk.

    **7. Quality gate.** Check OCR confidence and empty-page detection, and quarantine bad parses.

    **Trade-off:** layout models and vision calls add ingest cost and latency, but they're the biggest quality lever for PDF-heavy corpora.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Azure-native implementation?"** Indexer → skillset: the Document Layout skill outputs Markdown sections (or text with chunking properties). Then the embedding skill, then index projections into a chunk index. For new skillsets, Microsoft documents the Content Understanding skill as the recommended option; verify the current skill choice when you design it.

    **"Scanned documents?"** OCR quality is the ceiling. Measure confidence and route low-confidence pages to human review or re-scan. Never silently index garbage.

    **"Tables spanning pages?"** Layout models can merge continued tables; verify this on samples. Otherwise merge by header similarity before chunking.

## Q4. "What is parent-child retrieval and when would you use it?"

!!! keywords "Keyword checklist before you speak"
    Retrieval unit ≠ synthesis unit · child 128–300 tokens · parent section/~2k · `parent_id` · dedupe · auto-merging · sentence-window · context budget.

!!! l1 "Level 1 — 30-second answer"
    Parent-child separates what you match on from what you send to the model. Small child chunks are embedded because they match questions precisely. Each child points to a larger parent, usually its section. At query time I retrieve children, deduplicate their parents, and pass the parents to the LLM. I use it when answers need more context than the matching sentence, such as procedures, policies and contracts.

!!! l2 "Level 2 — 2-minute answer"
    **1. Build.** Split into parents (sections, or ~1–2k tokens), then split each parent into children (~200 tokens). Embed children only. Store parents in a document store or a parent index keyed by `parent_id`.

    **2. Query.** Run a hybrid search over children for the top 20–50, rerank, group by `parent_id`, take the top-n parents, and trim to the context budget.

    **3. Variants:**

    - **Sentence-window:** child = sentence; the parent is a window of neighbouring sentences.
    - **Auto-merging:** multi-level tree; merge up when enough siblings are retrieved.
    - **Azure:** index projections create chunk documents with `parent_id`, and the application fetches the parent or section text.

    **Trade-off:** better answer completeness versus extra storage, a lookup step, and the risk of oversized parents eating the context window.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How do you stop parents blowing the budget?"** Cap parent size at chunking time, rerank parents rather than children, or send the matched child plus a bounded neighbourhood instead of the full parent.

    **"How do you evaluate it?"** Compare context recall and faithfulness with and without parent expansion, and watch tokens per answer. Expansion should raise recall without dropping precision too much.

## Q5. "Your RAG system retrieves the right document but answers are incomplete or wrong. How do you debug chunking?"

!!! keywords "Keyword checklist before you speak"
    Trace → inspect retrieved chunks → boundary split? → table/list split? → missing context? → duplicates? → metrics: context recall vs. faithfulness.

!!! l1 "Level 1 — 30-second answer"
    First I separate retrieval from generation. I trace the failing questions and inspect exactly which chunks reached the model. If the needed text isn't in them, it's a chunking or retrieval problem: answers split across chunks, tables cut from their headers, or top-k filled with near-duplicates. Fixes are overlap, parent expansion, table-aware chunking or deduplication. If the text was present, it's a generation problem.

!!! l2 "Level 2 — 2-minute answer"
    **1. Classify the failure** using context recall (was the evidence retrieved?) and faithfulness (did the answer use it?).

    **2. Inspect traces** (LangSmith, Foundry tracing or App Insights). Look at chunk boundaries, headings and table fragments.

    **3. Common chunking causes:**

    - The answer spans two chunks → overlap or parent-child.
    - The chunk lacks its subject ("it", "the plan") → contextual headers.
    - A table is split from its header → table-aware chunking.
    - Duplicates crowd out top-k → reduce overlap, dedupe, MMR.

    **4. Fix, re-index into a new index version, and re-run the golden set.** Confirm there's no regression on other question types.

    **Trade-off:** each fix adds index size or ingest cost, so fix the dominant failure mode, not all of them.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How do you find failing questions in production?"** Use user feedback signals, low groundedness scores from online evaluation, "I don't know" rates, and sampled LLM-as-judge reviews. Failing questions are clustered and added to the regression set.

## Q6. "How did you implement chunking in Azure AI Search — built-in skill or custom?"

!!! keywords "Keyword checklist before you speak"
    Integrated vectorization · Document Layout skill · Text Split skill (`pages`, `azureOpenAITokens`) · Embedding skill · index projections · `parent_id` · Custom Web API skill · push API alternative.

!!! l1 "Level 1 — 30-second answer"
    I default to built-in integrated vectorization. The indexer runs a skillset: the Document Layout skill to get Markdown sections, the Text Split skill in token units to cap size, and the Azure OpenAI Embedding skill. Index projections then write one chunk document per section with a `parent_id`. I switch to a Custom Web API skill, or a push-model pipeline, when I need semantic or table-specific chunking or contextual enrichment that built-in skills don't offer.

!!! l2 "Level 2 — 2-minute answer"
    **Built-in (pull model):** data source → indexer (schedule, change and deletion detection) → skillset → index projections (`skipIndexingParentDocuments`) → chunk index with vector field, vector profile and vectorizer, so queries are vectorised at search time.

    **Custom (still in the indexer):** a Custom Web API skill hosted in Azure Functions or Container Apps does the specialised chunking or enrichment and returns chunks to the enrichment tree.

    **Push model:** your own pipeline (Python, Durable Functions, Data Factory) parses, chunks and embeds, then pushes documents through the SDK. You get full control and any chunker, but you own retries, scaling and change detection.

    **Decision:** built-in for speed and operational simplicity; custom skill for one special step; push model for complex multi-source pipelines or non-supported sources.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Limits you hit?"** Skill execution timeouts and batch sizes for custom skills, embedding throughput (TPM) during large backfills, and indexer run duration. Mitigate with parallel indexers, scheduling and embedding deployment capacity. Verify current limits for the service tier.

## Q7. "What happens when you change the chunking strategy on a 5-million-document index?"

!!! keywords "Keyword checklist before you speak"
    Full re-chunk + re-embed · new index version · backfill throughput · cost estimate · golden-set gate · alias / config switch · rollback · dual-write during cut-over.

!!! l1 "Level 1 — 30-second answer"
    It's a full rebuild: every chunk and every vector changes. I build a new index version in parallel, backfill it within embedding throughput limits, and dual-write updates during cut-over. I gate the switch on golden-set metrics, then flip the application config or alias, keeping the old index for rollback. I estimate the cost up front as tokens × overlap factor × embedding price.

!!! l2 "Level 2 — 2-minute answer"
    **1. Estimate.** Corpus tokens × (1 + overlap) × price, plus storage for the new vector count and the backfill duration at your TPM quota.

    **2. Build.** Create a new index (`chunks-v2`). Backfill with parallel workers and rate-limit-aware retries.

    **3. Consistency.** Dual-write new and changed documents to v1 and v2, or replay changes since the backfill started.

    **4. Gate.** Run offline eval on the golden set, then shadow or A/B traffic and compare online metrics.

    **5. Switch and rollback.** Flip config, keep v1 until confidence is established, then decommission it.

    **Trade-off:** double cost and storage during migration buys a zero-downtime, reversible change.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you avoid re-embedding everything?"** Only for documents whose chunks are unchanged under the new strategy, which is rare. A model change always forces a full re-embed.

## Q8. "What are contextual retrieval and late chunking?"

!!! keywords "Keyword checklist before you speak"
    Chunks lose context · LLM-written chunk context · contextual embeddings + contextual BM25 · 35% / 49% / 67% (Anthropic) · prompt caching · late chunking = embed document first, pool per chunk.

!!! l1 "Level 1 — 30-second answer"
    Both fix the problem that chunks lose meaning out of context. Contextual retrieval, from Anthropic, has an LLM write a short document-aware preamble for each chunk before embedding and BM25 indexing. Anthropic reported failed retrievals down 49%, and 67% with reranking. Late chunking embeds the entire document with a long-context embedding model, then pools token embeddings per chunk, so every chunk vector carries document context without any LLM calls.

!!! l2 "Level 2 — 2-minute answer"
    **Contextual retrieval:** for each chunk, prompt an LLM with the full document plus the chunk to get 50–100 tokens of context. Prepend it, then embed and BM25-index. Prompt caching makes the repeated document cheap. Anthropic's numbers were relative reductions in top-20 retrieval failures: 35% (embeddings), 49% (+ BM25), 67% (+ reranking).

    **Late chunking:** a long-context embedding model produces token embeddings for the whole document; mean-pool each chunk's span. This needs model-level access, which most hosted embedding APIs don't expose, so it is emerging.

    **Cheaper baseline:** prepend title and heading path. It's often most of the gain on well-structured documents.

    **Trade-off:** contextual retrieval adds per-chunk LLM cost at ingest; late chunking constrains your choice of embedding model.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Which would you pick for 40k policy documents on Azure?"** Heading-path headers first, then measure. If ambiguous chunks remain a top failure mode, add contextual retrieval as a Custom Web API skill using a small, cheap model with prompt caching, and A/B it on the golden set.
