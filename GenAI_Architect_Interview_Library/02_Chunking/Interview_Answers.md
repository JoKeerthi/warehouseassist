---
topic: 02 · Chunking Strategies
revision: 2026-12-05
status: SAMPLE – 1 of ~8 questions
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
