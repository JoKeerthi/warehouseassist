---
topic: 00 · Glossary
revision: 2026-12-05
status: grows with every topic
---

# Glossary (A–Z)

One-line definitions in the exact wording used across all topics. Column **Topic** points to where the term is covered in depth.

| Term | Definition | Topic |
|---|---|---|
| Adaptive RAG | Classifier routes queries by complexity: no / single-step / multi-step retrieval (Jeong et al., 2024) | 01 |
| Advanced RAG | RAG with pre-retrieval (rewrite, expansion) and post-retrieval (rerank, compress) steps | 01 |
| Agentic chunking | LLM decides chunk boundaries or rewrites text into self-contained propositions | 02 |
| Agentic RAG | An LLM agent decides when, where and how often to retrieve, using retrieval as tools | 01 |
| Agentic retrieval (Azure) | Azure AI Search pipeline that plans and runs parallel subqueries via a knowledge base | 01 |
| Analyzer | Text-processing chain (char filters → tokenizer → token filters such as lowercase, stemming, synonyms) that turns text into index terms | 07 |
| Anisotropy | Embeddings concentrated in a narrow cone, compressing cosine scores into a high band | 03 |
| Answerability / abstention | Deciding not to answer when no retrieved document passes a relevance threshold | 07 |
| Asymmetric retrieval | Short query matched against longer passages, as in search and RAG | 03 |
| Auto-merging retrieval | Hierarchical retrieval that replaces retrieved child chunks with their parent when enough siblings match (LlamaIndex `AutoMergingRetriever`) | 02 |
| avgdl | Average document length in the collection; used by BM25 length normalisation | 07 |
| `b` (BM25) | Document-length normalisation strength, 0 = none, 1 = full; default 0.75 | 07 |
| BGE-M3 | BAAI open model (MIT) producing dense, sparse and multi-vector outputs; 100+ languages, 8,192 tokens | 03 |
| Bi-encoder | Encodes query and document independently so document vectors can be precomputed for ANN search | 03, 07 |
| Binary quantization | Storing one bit per dimension (32× smaller than float32), usually with rescoring | 03, 05 |
| BM25 | Probabilistic lexical ranking function: IDF × saturating term frequency with length normalisation | 07 |
| Chunk overlap | Tokens repeated between consecutive chunks to protect facts at boundaries; typically 10–25% | 02 |
| Chunk size | Maximum length of a chunk, measured in tokens of the embedding model | 02 |
| CLIP | Contrastive image–text model with separate text and image encoders aligned in one space | 03 |
| ColBERT | Multi-vector retriever storing one vector per token, scored by MaxSim | 03, 07 |
| ColPali | Vision-language retriever embedding page images as patch vectors with late interaction, no OCR | 03 |
| Community report | LLM-written summary of one GraphRAG graph community, used by global search | 01 |
| Context compression | Removing irrelevant content from retrieved chunks before generation | 01 |
| Contextual chunk header | Document title + heading path prepended to chunk text before embedding | 02 |
| Contextual retrieval | Anthropic technique: an LLM writes a short document-aware context for each chunk before embedding and BM25 indexing | 02 |
| Contrastive learning | Training that pulls matching pairs together and pushes non-matching pairs apart in vector space | 03 |
| Convex combination | Score fusion α·dense + (1−α)·sparse after per-query normalisation | 07 |
| Corrective RAG (CRAG) | Retrieval evaluator grades docs → Correct / Ambiguous / Incorrect → refine or web search (Yan et al., 2024) | 01 |
| Cosine similarity | a·b / (‖a‖‖b‖); angle-based similarity in [−1, 1] | 03 |
| Cross-encoder | Model that reads query and document together and outputs a relevance score; accurate but not indexable | 07 |
| Custom Web API skill | Skill that calls your HTTPS endpoint with batched records for custom enrichment | 05 |
| Data source (Azure AI Search) | Connection definition (Blob, ADLS Gen2, SQL, Cosmos DB, Table, MySQL, OneLake, SharePoint) used by an indexer | 05 |
| DBSF | Distribution-Based Score Fusion (Qdrant): normalises each result list by mean ± 3σ before summing | 07 |
| Debug session | Azure portal tool to replay a skillset on one document and edit skills interactively | 05 |
| Dense embedding | One low-dimensional, mostly non-zero vector per text capturing semantics | 03 |
| `dimensions` parameter | OpenAI text-embedding-3 option returning a shorter, re-normalised MRL embedding | 03 |
| Document Layout skill | Azure AI Search built-in skill using the Document Intelligence layout model to output Markdown/text with structure-aware chunking | 02, 05 |
| Dot product | Σ aᵢbᵢ; equals cosine when vectors are L2-normalised | 03 |
| DRIFT search | GraphRAG hybrid: community-report primer + follow-up questions answered by local search | 01 |
| Embedding | Fixed-length vector from a trained encoder; semantically similar inputs lie close together | 03 |
| Embedding drift | Change in query or content distribution (or model) that degrades retrieval over time | 03 |
| Enrichment tree | In-memory document structure (`/document/...`) that skills read from and write to | 05 |
| Euclidean (L2) distance | √Σ(aᵢ−bᵢ)²; for unit vectors ‖a−b‖² = 2 − 2·cos | 03 |
| Exhaustive KNN | Brute-force vector search over all vectors; 100% recall, linear cost | 05 |
| Field mappings | Indexer mapping from source fields to index fields before enrichment | 05 |
| Foundry IQ | Microsoft Foundry's managed knowledge layer for agents, built on Azure AI Search agentic retrieval | 01, 05 |
| Global search (GraphRAG) | Map-reduce over community reports for corpus-wide questions | 01 |
| GraphRAG | Microsoft method: LLM-built knowledge graph + Leiden communities + community reports | 01 |
| Groundedness | Degree to which answer claims are supported by the provided context | 01 |
| Hard negatives | Topically similar but non-relevant passages mined to teach fine distinctions | 03 |
| High-water mark policy | Indexer change detection using a monotonically increasing column or timestamp | 05 |
| History condensation | Rewrite a follow-up plus chat history into a standalone search query | 01 |
| Hybrid RAG (structured + unstructured) | Combines text-to-SQL / API results with document retrieval in one answer | 01 |
| Hybrid search | Running lexical (BM25/sparse) and dense vector retrieval in parallel and fusing their results | 05, 07 |
| HyDE | Embed an LLM-generated hypothetical answer instead of the question (Gao et al., 2022) | 01 |
| IDF | Inverse document frequency; weights rare terms higher | 07 |
| In-batch negatives | Other examples in the same training batch used as free negatives | 03 |
| Incremental enrichment | Preview indexer cache that stores skill outputs so only affected skills re-run | 05 |
| Index alias | Stable name pointing to a versioned index, enabling zero-downtime index swaps | 05 |
| Index projection | Azure AI Search mapping of one source document to many chunk documents in a target index, linked by a parent key | 02, 05 |
| Index projections | Skillset mapping of one source document to many chunk documents with a parent key | 05 |
| Indexer | Azure AI Search crawler that reads a data source, cracks documents, runs a skillset and writes to an index | 05 |
| InfoNCE | Softmax cross-entropy loss over one positive and many negatives with temperature τ | 03 |
| input_type | Cohere / Voyage API parameter marking text as query or document | 03 |
| Instruction prefix | Role marker such as `query:` / `passage:` (E5) telling the model what it embeds | 03 |
| Integrated vectorization | Built-in chunking + embedding at indexing time plus query-time embedding via a vectorizer | 05 |
| Inverted index | Map from each term to a postings list of documents (and frequencies, positions) containing it | 07 |
| `k1` (BM25) | Term-frequency saturation parameter; default about 1.2 | 07 |
| Knowledge base | Azure AI Search agentic-retrieval object combining knowledge sources, an LLM, reasoning effort and output mode | 05 |
| Knowledge base (Azure AI Search) | Foundry IQ object linking knowledge sources to an LLM for agentic retrieval; formerly "knowledge agent" | 01 |
| Knowledge source | Indexed or remote content (index, Blob, OneLake, SharePoint, web) attached to a knowledge base | 01, 05 |
| L2 normalisation | Scaling a vector to unit length so dot product equals cosine | 03 |
| Last-token pooling | Uses the final token's hidden state; standard for decoder-LLM embedders (e.g. Qwen3-Embedding) | 03 |
| Late chunking | Embed the full document at token level with a long-context model, then pool token embeddings per chunk | 02, 03 |
| Late interaction | Scoring with per-token vectors after independent encoding (ColBERT) | 03, 07 |
| LazyGraphRAG | Microsoft GraphRAG variant deferring LLM summarisation to query time; low indexing cost | 01 |
| Learned sparse retrieval | Transformer predicts term weights and expansion terms for an inverted index | 03 |
| LightRAG | HKU graph RAG with dual-level (entity / relation) retrieval and incremental updates | 01 |
| Listwise reranking | LLM receives several candidates at once and outputs a ranked permutation (e.g. RankGPT) | 07 |
| Local search (GraphRAG) | Entity-anchored retrieval of neighbours, relations and source chunks | 01 |
| Lost in the middle | LLMs use information at the start and end of long contexts better than in the middle (Liu et al., 2023) | 01, 02 |
| Matryoshka Representation Learning (MRL) | Training so leading dimensions form usable smaller embeddings; enables truncation | 03 |
| MaxSim | ColBERT score: sum over query tokens of the maximum similarity to any document token | 03, 07 |
| `maxTextRecallSize` | Azure AI Search hybrid setting for how many BM25 results enter RRF (default 1,000) | 05, 07 |
| maxTextRecallSize | Preview hybrid-query setting capping BM25 candidates fed into RRF (default 1,000) | 05 |
| Min-max normalisation | Rescale a result list's scores to [0,1] using its min and max | 07 |
| MMR | Maximal Marginal Relevance: greedy selection trading relevance (λ) against redundancy (1−λ) | 07 |
| MMTEB | Massively multilingual extension of MTEB with 500+ tasks | 03 |
| Modular RAG | RAG as swappable modules wired by linear, conditional, branching or loop flows (Gao et al., 2024) | 01 |
| MTEB | Massive Text Embedding Benchmark across retrieval, STS, classification, clustering and more | 03 |
| Multi-query retrieval | Search with several LLM-generated paraphrases and merge results | 01 |
| Multimodal embedding | Model placing text, images (and more) in one shared vector space, e.g. CLIP, Cohere v4 | 03 |
| Multimodal RAG | Retrieval over images, tables and page images via captions, multimodal embeddings or ColPali | 01 |
| Naive RAG | Index → embed query → top-k → stuff prompt → generate; no optimisation | 01 |
| Output field mappings | Indexer mapping from enrichment-tree nodes to index fields after skills run | 05 |
| Parent-child retrieval | Search small child chunks, return their larger parent chunk to the LLM ("small-to-big") | 02 |
| Partition | Storage shard of a search service; adds storage, vector quota and indexing throughput | 05 |
| Permission filter | Native Azure AI Search document-level access control field (userIds, groupIds, rbacScope) | 05 |
| Pointwise reranking | Scoring each query-document pair independently (cross-encoder or LLM rating) | 07 |
| Pooling | Collapsing per-token vectors into one vector: CLS, mean or last-token (EOS) | 03 |
| Proposition | Atomic, self-contained factual statement used as a retrieval unit (Dense X Retrieval) | 02 |
| Query decomposition | Split a complex question into sub-questions answered in parallel or sequence | 01 |
| Query expansion | Add synonyms, acronyms or generated terms to a query to raise recall | 01 |
| Query router | Component choosing source or strategy per query (rules, semantic, LLM or classifier) | 01 |
| Query routing | Classifying a query to send it to the cheapest suitable retrieval path (keyword, hybrid, SQL, refuse) | 01, 07 |
| Query transformation | Rewriting the user question into better search input (one or many queries) | 01 |
| RAFT | Fine-tuning a model to answer from retrieved docs while ignoring distractors | 01 |
| RAG (Retrieval-Augmented Generation) | Retrieve evidence at query time and condition the LLM on it (Lewis et al., 2020) | 01 |
| RAG-Fusion | Multi-query retrieval merged with Reciprocal Rank Fusion | 01 |
| RankGPT | LLM listwise reranking with a sliding window over candidates (Sun et al., 2023) | 07 |
| Re-embedding | Regenerating all vectors after a model, version, dimension or prefix change | 03 |
| Reciprocal Rank Fusion (RRF) | Rank-only fusion: score = Σ 1/(k + rank), conventionally k = 60 | 05, 07 |
| Recursive character splitting | Split on an ordered separator hierarchy (`\n\n`, `\n`, space, char) until pieces fit the size limit | 02 |
| Reflection tokens | Self-RAG control tokens: Retrieve, IsRel, IsSup, IsUse | 01 |
| Relative score fusion | Weaviate fusion: min-max normalise each list then weighted sum by `alpha`; default from v1.24 | 07 |
| Replica | Copy of the index that serves queries; adds QPS and availability (2 for read SLA, 3 for read-write) | 05 |
| Rerank depth (N) | Number of fused candidates passed to the reranker, typically 20–100 | 07 |
| Reranker | Second-stage model that rescores retrieved candidates for precision | 07 |
| Rescoring | Re-ranking ANN candidates from compressed vectors with full-precision vectors | 03 |
| Rescoring / oversampling | Retrieve k × oversampling candidates on compressed vectors, then rerank with full-precision vectors | 05 |
| Retrieval reasoning effort | Knowledge base setting: minimal (no LLM planning), low (one pass), medium (iterative) | 05 |
| Scalar (int8) quantization | Mapping float32 values to 8-bit integers (4× smaller) | 03 |
| Scalar quantization | Compression of float32 vector components to int8 (~4× smaller) | 05 |
| Scoring profile | Index-level boosting of BM25 scores by field weights and freshness/magnitude/distance/tag functions | 05 |
| Search unit (SU) | Billing unit of an Azure AI Search service = replicas × partitions (max 36) | 05 |
| Security trimming | Restricting search results to documents the user may see, usually via a group-ID filter | 05 |
| Self-RAG | LM trained to emit reflection tokens to retrieve on demand and critique its output (Asai et al., 2023) | 01 |
| Self-Route | Answer with RAG first; fall back to full long context if judged unanswerable (Li et al., 2024) | 01 |
| Semantic chunking | Split where embedding similarity between adjacent sentences drops below a threshold | 02 |
| Semantic configuration | Index setting naming title, content and keyword fields used by the semantic ranker | 05 |
| Semantic ranker | Azure AI Search built-in cross-encoder reranker over the top 50 results; `@search.rerankerScore` 0–4 | 05, 07 |
| Sentence-window retrieval | Embed single sentences; at query time return the sentence plus N surrounding sentences | 02 |
| Shared private link | Outbound private connection from a search service (indexers, skills) to a private Azure resource | 05 |
| Skillset | Ordered set of AI enrichment skills that write to the enrichment tree during indexing | 05 |
| Soft-delete detection | Indexer deletion detection via a marker column or native blob soft delete | 05 |
| Sparse vector | Vocabulary-sized vector of term weights, mostly zeros (BM25, TF-IDF, SPLADE) | 03 |
| SPLADE | Learned sparse model using an MLM head with log(1+ReLU) and max pooling over tokens | 03, 07 |
| Step-back prompting | Retrieve for a more abstract version of the question as well as the original (Zheng et al., 2023) | 01 |
| Symmetric retrieval | Matching texts of similar form, e.g. duplicate detection or semantic textual similarity | 03 |
| Synonym map | Index-time or query-time list of equivalent terms (e.g. acronym ↔ expansion) for lexical search | 07 |
| task_type | Gemini API parameter such as RETRIEVAL_QUERY or RETRIEVAL_DOCUMENT | 03 |
| Temperature (τ) | Scaling factor in contrastive loss; lower values sharpen focus on hard negatives | 03 |
| Text Embeddings Inference (TEI) | Hugging Face server for self-hosting open embedding models | 03 |
| Text Split skill | Azure AI Search built-in skill splitting text into pages or sentences by characters or Azure OpenAI tokens | 02, 05 |
| Text-to-SQL | LLM generates SQL from natural language over a described schema | 01 |
| TF-IDF | Term frequency × inverse document frequency weighting; BM25's predecessor | 07 |
| truncationDimension | Azure AI Search compression setting that keeps the first N dimensions of an MRL embedding | 05 |
| Vector profile | Named binding of a vector field to an algorithm, vectorizer and compression | 05 |
| Vector weight | Azure AI Search per-vector-query multiplier applied before RRF to raise or lower its influence | 05, 07 |
| vectorFilterMode | Whether `$filter` applies before (`preFilter`, default) or after (`postFilter`) the vector search | 05 |
| Vectorizer | Query-time embedding configuration (Azure OpenAI, Custom Web API, AML, AI Vision) on a vector profile | 05 |
| x-ms-query-source-authorization | Request header carrying the end user's token so the service enforces native permission filters | 05 |
| Z-score normalisation | Standardise scores as (s − μ)/σ before fusion; less outlier-sensitive than min-max | 07 |
