---
topic: 02 · Chunking Strategies
revision: 2026-12-05
status: COMPLETE
---

# Chunking Strategies for RAG

<div class="meta">Recall targets: what · why · types · internals · implementation · trade-offs · production failures · how to defend the decision.
Tags: <span class="tag core">CORE</span> you use this today · <span class="tag learn">STRENGTHEN</span> know it cold for interviews · <span class="tag emerging">EMERGING</span> newer, cite with care · <span class="tag preview">PREVIEW</span> not GA.</div>

## 1. Overview — what and why

**Chunking** = splitting parsed documents into retrieval units that are embedded, indexed and returned as LLM context.
The chunk is the **unit of retrieval *and* the unit of grounding**. Bad chunks cannot be fixed downstream by a better model or reranker.

| Why chunk? | What goes wrong without it |
|---|---|
| Embedding models have input limits (e.g. OpenAI `text-embedding-3-*`: 8,191 tokens) | Truncation silently drops content |
| One vector per long document = averaged ("diluted") meaning | Low similarity to specific questions → poor recall |
| LLM context is finite and costs tokens | Whole documents → cost, latency, *lost-in-the-middle* |
| Citations need precise spans | Can't point to the paragraph that supports the answer |

**The core tension:** *small chunks* = precise matching, weak context · *large chunks* = rich context, diluted embeddings. Most advanced techniques exist to **decouple the retrieval unit from the generation unit** (parent-child, sentence-window, hierarchical, contextual retrieval).

!!! keywords "If the interviewer asks, don't forget these keywords"
    Parse → Clean → **Structure-aware split** → **Recursive token split (512, 10–25% overlap)** → Heading path metadata → **Contextual chunk header** → Embed (same model) → Index (chunk + vector + `parent_id` + ACL) → **Hybrid + rerank** → **Small-to-big (parent-child / auto-merging / sentence-window)** → Evaluate (**recall@k, context precision, faithfulness**) → Re-index on strategy change.
    Also name-drop: **lost-in-the-middle · semantic breakpoint percentile · propositions · late chunking · contextual retrieval · index projections · Text Split skill · Document Layout skill · tree-sitter · table header repetition.**

## 2. Architecture flow — where chunking sits

```
INGESTION (offline, re-run in full when the chunking strategy changes)
 Source ─► Crack & parse ─► Clean ─► CHUNK ─► Enrich ─► Embed ─► Index
 Blob     OCR, layout      headers,  ★ this    title,     same     chunk text
 SPO      → Markdown,      footers,  topic     heading    model    + vector
 ADLS     tables, figures  dedupe              path, ACL  as query + parent_id

QUERY (online)
 Question ─► Rewrite ─► Hybrid search ─► Rerank ─► Expand ─────────► LLM + citations
                        BM25 + vector    cross-    child→parent,
                        fused by RRF     encoder   auto-merge
```

## 3. Terminology

| Term | Meaning |
|---|---|
| Chunk size | Max length of a chunk — measure in **tokens** of the *embedding* model, not characters |
| Overlap / stride | Content repeated between consecutive chunks; stride = size − overlap |
| Separator hierarchy | Ordered split boundaries: `\n\n` → `\n` → `" "` → `""` |
| Boundary / breakpoint | Where a split happens; semantic chunkers pick breakpoints by embedding distance |
| Retrieval unit vs. synthesis unit | What you match on vs. what you send to the LLM |
| Parent / child | Large context chunk vs. small searchable chunk linked by `parent_id` |
| Chunk enrichment | Adding title, headings path, summary, keywords, metadata to a chunk |
| Contextual chunk header | Prepending doc title + section path to chunk text before embedding |
| Contextual retrieval | LLM-generated, document-aware context prepended to each chunk (Anthropic, 2024) |
| Late chunking | Embed the whole document at token level first, then pool per chunk <span class="tag emerging">EMERGING</span> |
| Proposition | Atomic, self-contained factoid used as a retrieval unit (Dense X Retrieval, 2023) |
| Index projection | Azure AI Search: map one source document to many chunk documents in an index |

## 4. Taxonomy — the 15 techniques at a glance

| # | Technique | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|---|
| 1 | Fixed-size | Cut every *N* units regardless of content | Simple, predictable, fast | Splits sentences, tables, ideas | Baseline; uniform plain text; logs |
| 2 | Character-based | Fixed-size measured in characters | No tokenizer needed | Char ≠ token; size drifts by language | Prototypes; Azure Text Split default unit |
| 3 | Token-based | Fixed-size measured with model tokenizer (`tiktoken`) | Respects embedding/LLM limits exactly | Still content-blind | Whenever limits matter (always in prod) |
| 4 | Sentence-based | Split on sentence boundaries (NLTK, spaCy), pack to size | Never breaks a sentence | Sentences vary wildly in length | Q&A over prose, FAQs, news |
| 5 | Paragraph-based | Split on blank lines / `<p>` | Authors' own topical units | Paragraph length unbounded | Well-written prose, policies |
| 6 | Recursive character | Try separators in order until pieces ≤ size | Good default; keeps paragraphs, then sentences | Needs tuning; still structure-blind | **General-purpose default** |
| 7 | Semantic | Embed sentences; break where adjacent distance exceeds a threshold | Topic-coherent chunks | Embedding cost at ingest; variable size; threshold tuning | Long unstructured narrative, transcripts |
| 8 | Document-structure | Split on headings / sections / HTML / Markdown / layout | Keeps logical sections + heading metadata | Needs good parsing (layout model) | **Enterprise docs: policies, manuals, contracts** |
| 9 | Hierarchical | Multi-level chunks (e.g. 2048 → 512 → 128 tokens) | Retrieve small, merge up to larger | More storage, more complex retrieval | Long technical docs, books |
| 10 | Parent-child | Embed small child chunks, return the larger parent | Precise match **and** full context | Duplicate storage; parent may exceed budget | **Most common production upgrade** |
| 11 | Sliding window | Fixed window moves by stride < size | No boundary is missed | Many near-duplicate chunks | Dense text where facts span boundaries |
| 12 | Overlapping | Any splitter + overlap (typically 10–25%) | Context continuity across splits | Index bloat; duplicate hits | Default add-on to 1–6 |
| 13 | Agentic / LLM-based | LLM decides boundaries or rewrites into propositions | Highest coherence; self-contained units | Slow, costly, non-deterministic | High-value, low-volume corpora |
| 14 | Table-aware | Keep tables intact; repeat header row per split; serialize rows | Preserves row/column semantics | Needs table detection (layout/OCR) | Financials, spec sheets, price lists |
| 15 | Code-aware | Split on AST nodes (functions/classes) via tree-sitter or language separators | Compilable, meaningful units | Per-language support | Code search, dev assistants |

#### Decision tree
```
Source structured? (headings, sections, HTML/Markdown, layout-model output)
├─ YES → Structure-based chunking (one chunk per section)
│        └─ Section > size limit? → recursive token split inside it; keep heading path
└─ NO  → Long narrative / transcript with topic drift?
         ├─ YES → Semantic chunking (baseline first: recursive + overlap)
         └─ NO  → Recursive splitting, token-measured, 10–25% overlap
Tables?                          → Table-aware: keep whole, or rows + repeated header
Code?                            → Code-aware: AST / language separators
Answer needs more than the span? → Parent-child / sentence-window / auto-merging
Chunk ambiguous out of context?  → Contextual chunk header / contextual retrieval
```

## 5. Key configuration parameters

| Parameter | Typical starting point | Notes |
|---|---|---|
| Chunk size | **256–512 tokens** for retrieval; 1–2k for parents | Microsoft's Azure AI Search tests found **512 tokens with 25% overlap** the best of the configurations tested [S2]; validate on *your* data |
| Overlap | 10–25% of chunk size | More overlap ≠ better: bloats index, creates duplicate hits |
| Separators | `\n\n`, `\n`, `. `, ` `, `""` | Add domain separators: `Article `, `Section `, `## ` |
| Semantic threshold | percentile 90–95 | Lower → more, smaller chunks |
| Hierarchy levels | 2048 / 512 / 128 tokens (LlamaIndex default) | Auto-merge when enough children of a parent are retrieved |
| Top-k × chunk size | Fit context budget with headroom | k=5 × 512 = ~2.5k tokens of context |
| Azure Text Split | `maximumPageLength` default 5,000 chars (300–50,000) | `azureOpenAITokens` unit aligns with the embedding model <span class="tag preview">PREVIEW</span> |

**Sizing rule of thumb:** factoid Q&A → smaller (128–256); explanatory / procedural → larger (512–1024) or parent-child; summarisation → section or document level.

## 6. Advantages vs. disadvantages (quick view)

| Approach | ✔ | ✘ |
|---|---|---|
| Content-blind (fixed / char / token / sliding) | Cheap, deterministic, easy to re-run | Breaks meaning; tables and lists split |
| Boundary-aware (sentence / paragraph / recursive) | Good quality-to-cost ratio | Structure still ignored |
| Structure-aware (headings / layout / table / code) | Best for enterprise documents; free metadata | Depends on parser quality |
| Meaning-aware (semantic / agentic / propositions) | Coherent self-contained chunks | Ingest cost, latency, variability |
| Multi-granularity (parent-child / hierarchical / window) | Decouples matching from context | Storage, retrieval complexity |

## 7. Trade-offs an architect must articulate

- **Precision vs. context:** small chunks rank better; large chunks answer better → *retrieve small, generate big*.
- **Ingest cost vs. query quality:** semantic/agentic/contextual chunking moves cost to ingestion (one-time, cacheable) — often worth it for stable corpora, not for high-churn data.
- **Overlap vs. index size:** 25% overlap ≈ 1.33× chunks, storage and embedding cost.
- **Determinism vs. coherence:** LLM chunking changes between runs → harder regression testing.
- **Uniform vs. per-document-type strategy:** one strategy is simpler to operate; per-type (policy, table, code, email) wins on quality.

!!! trap "Interview traps and misconceptions"
    - "Bigger overlap always improves recall" — **no**: duplicates crowd out diverse results in top-k.
    - "Semantic chunking is always better" — results are mixed; recursive + structure is often as good, far cheaper.
    - Measuring chunk size in characters while the model limit is in tokens.
    - Thinking reranking fixes bad chunks — the reranker only reorders what retrieval returned.
    - Forgetting that changing chunking **requires a full re-index** (and re-embedding).
    - Splitting tables row-wise without repeating the header row → numbers lose their meaning.

## 8. Common production challenges

| Symptom | Likely chunking cause | Fix |
|---|---|---|
| Right doc found, wrong answer | Answer spans two chunks | Overlap, parent-child, sentence-window |
| "It / the company / this policy" chunks retrieved for nothing | Chunk lacks context | Contextual headers / contextual retrieval |
| Numbers hallucinated from tables | Table split or flattened badly | Table-aware chunking, Markdown/HTML tables, row serialization |
| Same passage 3× in top-5 | Excessive overlap / duplicate docs | Lower overlap, dedupe by hash, MMR |
| Headers/footers dominate matches | No cleaning before chunking | Strip boilerplate; layout model `pageHeader`/`pageFooter` roles |
| Scanned PDFs return garbage | OCR before chunking missing / poor | Layout/OCR model; quality gate on parse confidence |

## 9. Best practices

1. **Parse well first** — chunking quality is capped by parsing quality (layout → Markdown, tables preserved).
2. Start with **structure-aware + recursive token split, 512 tokens, 10–25% overlap**; tune with an eval set.
3. Store **rich metadata** (`doc_id`, `parent_id`, heading path, page, version, ACL groups); embed **title + heading path + text**, display raw text.
4. Use **parent-child** when answers need more context than the matched span.
5. Treat chunking as a **versioned, evaluated configuration** — measure recall@k, context precision, faithfulness per strategy.
6. Make ingestion **idempotent**: deterministic chunk IDs (`hash(doc_id + offset + version)`), delete-then-upsert on change.

## 10. Common interviewer questions

<div class="cols2" markdown="1">

1. Chunk size and overlap — how would you *prove* it?
2. Fixed vs. recursive vs. semantic — when is semantic not worth it?
3. Chunking PDFs with tables, images, multi-column layout?
4. What is parent-child retrieval and why does it help?
5. Right document retrieved, incomplete answer — what do you check?
6. Chunking in Azure AI Search: built-in skill or custom?
7. Changing strategy on a 5M-document index — what happens?
8. What are contextual retrieval and late chunking?

</div>

<div class="pb"></div>

<p class="meta"><b>Appendix — implementation reference.</b> Pages before this are the 5-minute scan. This appendix is for technical deep-dive rounds.</p>

## Appendix A — Frameworks, libraries and services

| Capability | LangChain (`langchain-text-splitters`) | LlamaIndex (node parsers) | Azure AI Search (built-in skills) |
|---|---|---|---|
| Fixed / char | `CharacterTextSplitter` | `TokenTextSplitter` | Text Split skill, `unit: characters` |
| Token | `TokenTextSplitter`, `from_tiktoken_encoder()` | `TokenTextSplitter` | Text Split skill, `unit: azureOpenAITokens` + `encoderModelName` <span class="tag preview">PREVIEW</span> |
| Sentence | `NLTKTextSplitter`, `SpacyTextSplitter` | `SentenceSplitter` | Text Split skill, `textSplitMode: sentences` |
| Recursive | `RecursiveCharacterTextSplitter` | `SentenceSplitter` (sentence-first packing) | — (Text Split `pages` mode uses sentence-aware boundaries) |
| Semantic | `SemanticChunker` (`langchain_experimental`) | `SemanticSplitterNodeParser` | Custom Web API skill |
| Structure | `MarkdownHeaderTextSplitter`, `HTMLHeaderTextSplitter`, `RecursiveJsonSplitter` | `MarkdownNodeParser`, `HTMLNodeParser`, `JSONNodeParser` | **Document Layout skill** (Document Intelligence layout → Markdown sections) |
| Hierarchical | — | `HierarchicalNodeParser` + `AutoMergingRetriever` | Index projections (parent + chunks) |
| Parent-child | `ParentDocumentRetriever` | `HierarchicalNodeParser`, `RecursiveRetriever` | Index projections with `parent_id` key |
| Sentence window | — | `SentenceWindowNodeParser` + `MetadataReplacementPostProcessor` | Custom |
| Code | `RecursiveCharacterTextSplitter.from_language(Language.PYTHON)` | `CodeSplitter` (tree-sitter) | Custom Web API skill |

Other tools worth naming: **Unstructured** (`chunk_by_title`), **Docling** (IBM, `HybridChunker`), **Chonkie**, **semchunk**. Azure also documents an **Azure Content Understanding skill** as the recommended option for new skillsets.

!!! verify "Verify before quoting (changing fast)"
    Azure skill names and parameters were checked against Microsoft Learn search results on 2026-12-05 (direct page access was blocked from the build environment). Azure Document Intelligence is now presented as part of **Foundry Tools** (rebrand of Azure AI Services, Ignite 2025). LangChain v1 moved several legacy retrievers (incl. `ParentDocumentRetriever`) into `langchain-classic` — check the import path for your version.

## Appendix B — Implementation snippets <span class="tag learn">STRENGTHEN</span>

#### Recursive, token-measured (the default you should be able to write from memory)
```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    encoding_name="cl100k_base",       # tokenizer of text-embedding-3-*
    chunk_size=512, chunk_overlap=64,  # tokens, ~12% overlap
    separators=["\n\n", "\n", ". ", " ", ""],
)
chunks = splitter.split_text(text)
```

#### Structure-first, then size-bounded (enterprise default)
```python
from langchain_text_splitters import MarkdownHeaderTextSplitter

md = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")])
sections = md.split_text(markdown_from_layout_model)   # Documents with metadata {"h1":..,"h2":..}
chunks = splitter.split_documents(sections)            # re-split oversized sections; metadata is kept
for c in chunks:                                       # contextual chunk header for the embedding
    path = " > ".join(c.metadata.get(k, "") for k in ("h1", "h2", "h3") if c.metadata.get(k))
    c.page_content = f"{doc_title} | {path}\n{c.page_content}"
```

#### Semantic chunking
```python
from langchain_experimental.text_splitter import SemanticChunker
from langchain_openai import AzureOpenAIEmbeddings

chunker = SemanticChunker(AzureOpenAIEmbeddings(azure_deployment="text-embedding-3-large"),
                          breakpoint_threshold_type="percentile",  # or std-dev / IQR / gradient
                          breakpoint_threshold_amount=95)
chunks = chunker.split_text(text)   # cap size afterwards: semantic chunks are unbounded
```

#### Parent-child (small-to-big)
```python
parents = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=0).split_documents(docs)
child_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=30)
for i, p in enumerate(parents):
    p.metadata["parent_id"] = f"{p.metadata['doc_id']}-{i}"
    docstore[p.metadata["parent_id"]] = p                       # key-value store / parent index
    for ch in child_splitter.split_documents([p]):
        vectorstore.add_documents([ch])                         # child inherits parent_id
# query time: search children → dedupe parent_ids → send parents to the LLM
```

#### Azure AI Search — Text Split skill + index projections (token unit is preview-API only; GA uses `characters`)
```json
{ "@odata.type": "#Microsoft.Skills.Text.SplitSkill",
  "context": "/document", "textSplitMode": "pages",
  "unit": "azureOpenAITokens",
  "azureOpenAITokenizerParameters": { "encoderModelName": "cl100k_base" },
  "maximumPageLength": 512, "pageOverlapLength": 128,
  "inputs":  [{ "name": "text",      "source": "/document/content" }],
  "outputs": [{ "name": "textItems", "targetName": "pages" }] }
```
```json
"indexProjections": { "selectors": [{
    "targetIndexName": "chunks-idx", "parentKeyFieldName": "parent_id",
    "sourceContext": "/document/pages/*",
    "mappings": [ { "name": "chunk", "source": "/document/pages/*" },
                  { "name": "text_vector", "source": "/document/pages/*/text_vector" },
                  { "name": "title", "source": "/document/metadata_storage_name" } ] }],
  "parameters": { "projectionMode": "skipIndexingParentDocuments" } }
```

<div class="keep" markdown="1">

## Appendix C — Enterprise implementation example

**Scenario:** HR + IT policy assistant, 40k documents (PDF, DOCX, SharePoint pages), Azure AI Search + Azure OpenAI.

| Stage | Decision | Why |
|---|---|---|
| Parse | Document Layout skill → Markdown with H1–H3 | Policies are heading-structured; tables preserved |
| Chunk | Section-based; sections > 512 tokens re-split recursively, 64-token overlap | Keeps clauses together, bounds size |
| Tables | Kept intact as Markdown up to 1,500 tokens; larger split by rows + repeated header | Benefit tables must stay readable |
| Enrich | Title + heading path prepended; `country`, `effective_date`, `acl_groups` fields | Filters + security trimming + better embeddings |
| Index | Index projections: one parent doc → many chunk docs, `parent_id` key | Native one-to-many in integrated vectorization |
| Retrieve | Hybrid (BM25 + vector, RRF) + semantic ranker, top 5, expand to section | Exact policy terms + semantic paraphrase |
| Evaluate | 300-question golden set; compared 256/512/1024 and +/− overlap | Chose 512/64: best context recall at acceptable token cost |

</div>

**Sources** — [S1] LangChain text splitters docs (python.langchain.com) · [S2] Microsoft, "Azure AI Search: Outperforming vector search with hybrid retrieval and ranking capabilities" (Tech Community, 2023) · [S3] Microsoft Learn: Text Split skill; Document Layout skill; "Chunk large documents for vector search"; "Chunk and vectorize by document layout" · [S4] Anthropic, "Introducing Contextual Retrieval" (2024) · [S5] Liu et al., "Lost in the Middle" (2023) · [S6] Chen et al., "Dense X Retrieval: What Retrieval Granularity Should We Use?" (2023) · [S7] Günther et al. (Jina AI), "Late Chunking" (2024) · [S8] LlamaIndex node parser docs.

