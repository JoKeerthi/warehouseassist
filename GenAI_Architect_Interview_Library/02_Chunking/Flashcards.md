---
topic: 02 · Chunking Strategies
revision: 2026-12-05
status: SAMPLE – 8 of ~35 cards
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

## Technical implementation

### Card 03 · Implementation
**Q:** Why measure chunk size in tokens, and how?
**Recall:** Model limits are tokens

**Answer:** Embedding and LLM limits and costs are in tokens; characters per token vary by language and content. Use the embedding model's tokenizer as the length function.
**Key terms:** `tiktoken`, `cl100k_base`, length function
**Example:** `RecursiveCharacterTextSplitter.from_tiktoken_encoder(encoding_name="cl100k_base", chunk_size=512, chunk_overlap=64)`; Azure Text Split `unit: azureOpenAITokens`.
**Trade-off:** Tokenizing adds ingest CPU; negligible versus embedding calls.
**Follow-up:** Azure Text Split default unit? (characters)

### Card 04 · Implementation
**Q:** How do you implement chunking in Azure AI Search without custom code?
**Recall:** Skillset · split · embed · project

**Answer:** Integrated vectorization: indexer → skillset with Document Layout or Text Split skill → Azure OpenAI Embedding skill → index projections map one source doc to many chunk docs with a `parent_id`.
**Key terms:** `textSplitMode: pages`, `maximumPageLength`, `pageOverlapLength`, `indexProjections`, `skipIndexingParentDocuments`
**Trade-off:** Built-in = less code, less control; semantic/agentic chunking needs a Custom Web API skill.
**Follow-up:** How do you handle deletes and updates? (change detection, deletion policy)

## Architecture

### Card 05 · Architecture
**Q:** What is parent-child (small-to-big) retrieval and why use it?
**Recall:** Match small, return big

**Answer:** Embed small child chunks (~128–300 tokens) for precise matching; store larger parents (section / ~2k tokens). At query time, retrieve children, dedupe their `parent_id`s, send parents to the LLM.
**Techniques:** `ParentDocumentRetriever`, `HierarchicalNodeParser` + `AutoMergingRetriever`, sentence-window
**Trade-off:** Extra storage and lookup; parents can blow the context budget → cap or rerank parents.
**Follow-up:** How is auto-merging different? (merges up when enough siblings hit)

## Production engineering

### Card 06 · Production
**Q:** RAG finds the right document but answers are incomplete. What do you check in chunking?
**Recall:** Span · overlap · tables · context

**Answer:** Answer likely spans chunks or lost context. Inspect retrieved chunks for the failing questions; check splits mid-list or mid-table, overlap, missing heading context, and whether top-k is full of near-duplicates.
**Techniques:** overlap, parent-child, contextual headers, table-aware, MMR/dedupe
**Example:** Benefits table split from its header → model guesses values; fix by repeating headers.
**Follow-up:** Which metric shows this? (context recall)

### Card 07 · Production
**Q:** What does changing the chunking strategy cost on a large live index?
**Recall:** Re-embed · re-index · blue-green

**Answer:** Every chunk changes, so you re-chunk, re-embed and re-index everything. Build a new index in parallel, evaluate it on the golden set, then switch an alias or app config (blue-green) and keep the old index for rollback.
**Key terms:** index versioning, deterministic chunk IDs, embedding cost, idempotent ingestion
**Trade-off:** Doubled storage and embedding spend during cut-over versus zero-downtime and safe rollback.
**Follow-up:** How would you estimate the embedding cost?

## Advanced concepts & traps

### Card 08 · Traps
**Q:** "We use 50% overlap to maximise recall." Good idea?
**Recall:** Duplicates crowd top-k

**Answer:** Usually not. Heavy overlap inflates index and embedding cost about 2×, and near-duplicate chunks fill top-k, reducing diversity. Typical overlap is 10–25%, and you should validate it with recall@k and context precision.
**Techniques:** MMR, hash dedupe, parent-child instead of overlap
**Trade-off:** Some overlap protects boundary facts; past that, returns diminish fast.
**Follow-up:** Where did the "512 tokens / 25% overlap" guidance come from? (Microsoft Azure AI Search tests, 2023)
