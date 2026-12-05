---
topic: 05 · Azure AI Search
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Azure AI Search — Flashcards

Print duplex, **flip on long edge**, 100% scale. Odd pages = questions, even pages = answers. Cut on dashed lines.
Categories: Fundamentals · Implementation · Architecture · Production · Advanced · Traps. Verified against REST 2026-10-01 (GA).

## Fundamentals

### Card 01 · Fundamentals
**Q:** What are the core objects of Azure AI Search and how do they relate?
**Recall:** Source · indexer · skillset · index

**Answer:** A **data source** holds the connection. An **indexer** crawls it, cracks documents and runs an optional **skillset** (AI enrichment). It writes to an **index** through field mappings, output field mappings or index projections. Queries hit the index through the **SearchClient**. Synonym maps, aliases, knowledge sources and knowledge bases sit beside the index.
**Key terms:** enrichment tree, `/document`, field mappings, index projections
**Trade-off:** The pull model (indexer) gives change tracking for free; the push API gives real-time control.
**Follow-up:** When would you skip indexers entirely?

### Card 02 · Fundamentals
**Q:** Replicas, partitions and search units — what does each buy you?
**Recall:** QPS/HA · storage · R × P

**Answer:** **Replicas** are copies of the index that serve queries: they add QPS and availability (≥2 for the read SLA, ≥3 for read-write). **Partitions** shard storage and vector quota and add indexing throughput. **Search units = replicas × partitions**, max 36. Up to 12 of each on Standard tiers.
**Example:** 3 R × 2 P = 6 SU billed.
**Trade-off:** Cost is linear in SU; partitions rarely fix query latency.
**Follow-up:** Which limit do you usually hit first in RAG? (vector quota)

### Card 03 · Fundamentals
**Q:** Name the service tiers and partition sizes.
**Recall:** Free, Basic, S1–S3, S3 HD, L1–L2

**Answer:** Free (shared, for trials), Basic, Standard **S1 / S2 / S3**, **S3 HD** (high density: many small indexes, multi-tenant SaaS) and Storage Optimized **L1 / L2**. Partition storage on newer services: Basic 15 GB, S1 160 GB, S2 512 GB, S3 1 TB, L1 2 TB, L2 4 TB.
**Key terms:** vector index quota (separate, smaller), tier fixed at creation (some Basic↔Standard changes now allowed)
**Trade-off:** L tiers = cheap storage, higher query latency.
**Follow-up:** Why can a 160 GB S1 fail at 40 GB of vectors?

### Card 04 · Fundamentals
**Q:** List the index field attributes and what each costs.
**Recall:** S F S F R K + stored

**Answer:** `key` (one Edm.String, unique id), `searchable` (full-text or vector, analysed), `filterable` (`$filter`), `sortable` (`$orderby`), `facetable` (facet counts), `retrievable` (returned in results), `stored` (kept on disk for return). Each enabled attribute adds index structures and storage.
**Example:** `group_ids`: filterable, not retrievable; vector: searchable, `retrievable:false`, `stored:false`.
**Trade-off:** Over-attributing inflates size; under-attributing forces a rebuild later.
**Follow-up:** Which changes need an index rebuild?

### Card 05 · Fundamentals
**Q:** What does an analyzer do, and which would you choose?
**Recall:** Tokenise · filter · normalise

**Answer:** An analyzer turns text into terms for the inverted index and the query: char filters → tokenizer → token filters (lowercase, stemming, stopwords). The default is `standard.lucene`. Language analyzers (`en.microsoft`, `de.lucene`) add lemmatisation/stemming. Use `keyword` for IDs and codes, or a custom analyzer (for example n-grams for partial match).
**Trade-off:** Microsoft analyzers lemmatise better; Lucene ones are faster. Changing an analyzer forces a rebuild.
**Follow-up:** Why does the key field use `keyword` with index projections?

### Card 06 · Fundamentals
**Q:** What is integrated vectorization?
**Recall:** Embed at ingest AND query

**Answer:** Built-in chunking and embedding during indexing (Text Split / Layout / Content Understanding skill + **Azure OpenAI Embedding skill**, index projections) plus a **vectorizer** on the vector profile that embeds query text at query time. The app sends text (`VectorizableTextQuery`), not vectors.
**Key terms:** vectorizer kinds: `azureOpenAI`, `customWebApi`, `aml`, `aiServicesVision`
**Trade-off:** Same model on both sides and no embedding code, but less control than your own pipeline.
**Follow-up:** What breaks if the skill and vectorizer use different models?

### Card 07 · Fundamentals
**Q:** What is a semantic configuration and what does the semantic ranker return?
**Recall:** Title · content · keywords → L2

**Answer:** A semantic configuration names a `titleField`, `prioritizedContentFields` and `prioritizedKeywordsFields`. With `queryType: semantic`, the ranker (Microsoft cross-encoder) reorders the L1 top results and returns `@search.rerankerScore` **0–4**. It can also return extractive **captions** (with highlights) and **answers**.
**Example:** Keep only results with score ≥ ~2 as LLM context (tune on your data).
**Trade-off:** Precision lift for latency and per-query billing.
**Follow-up:** What happens to the score with a scoring profile?

### Card 08 · Fundamentals
**Q:** What are knowledge sources and knowledge bases?
**Recall:** What to search · how to search

**Answer:** A **knowledge source** is a reusable connection to content: search index, Azure Blob, OneLake, indexed SharePoint, indexed SQL, web, file. Some kinds auto-generate the indexer pipeline. A **knowledge base** combines sources with an LLM, retrieval reasoning effort and output mode. It exposes `/retrieve` and an MCP endpoint. It is the engine behind **Foundry IQ**.
**Key terms:** formerly "knowledge agents" (2025 preview); GA 2026-04-01, extended in 2026-10-01
**Follow-up:** Extractive data vs. answer synthesis?

## Technical implementation

### Card 09 · Implementation
**Q:** Field mappings vs. output field mappings vs. index projections?
**Recall:** Before skills · after skills · one-to-many

**Answer:** **Field mappings** map source fields to index fields before enrichment, with functions like `base64Encode`. **Output field mappings** map enrichment-tree nodes (`/document/keyphrases`) to fields after skills: one source document → one index document. **Index projections** map a repeating node (`/document/pages/*`) to many chunk documents with a `parentKeyFieldName`.
**Key terms:** `projectionMode`: `skipIndexingParentDocuments` / `includeIndexingParentDocuments`
**Follow-up:** Why must chunk key fields use the `keyword` analyzer?

### Card 10 · Implementation
**Q:** Write the skill chain for PDF RAG ingestion.
**Recall:** Layout → split → embed → project

**Answer:** **Document Layout skill** (`outputMode: oneToMany`, `markdownHeaderDepth`) produces Markdown sections. **Text Split skill** (`textSplitMode: pages`, `maximumPageLength`, `pageOverlapLength`) bounds size. The **Azure OpenAI Embedding skill** (`deploymentId`, `modelName`, `dimensions`) adds vectors. **Index projections** write chunks. The indexer needs `allowSkillsetToReadFileData: true` for `file_data`.
**Alternative:** The **Content Understanding skill** does extraction + chunking in one skill (GA 2026-04-01).
**Follow-up:** How do tables survive?

### Card 11 · Implementation
**Q:** How does a Custom Web API skill work?
**Recall:** HTTPS · values[] · recordId

**Answer:** The indexer POSTs `{"values":[{"recordId","data":{...}}]}` batches to your endpoint (Function, Container App). The endpoint returns the same `recordId`s with `data`, `errors` and `warnings`. You configure `uri`, `httpHeaders`, `timeout`, `batchSize`, `degreeOfParallelism`, and `authResourceId` for Entra auth with managed identity.
**Use for:** semantic chunking, custom NER, external lookups, non-Azure models.
**Trade-off:** Full control; you own scale, latency and errors.
**Follow-up:** How do you stop it throttling the indexer?

### Card 12 · Implementation
**Q:** Which built-in AI skills should you be able to name?
**Recall:** Text · vision · utility · LLM

**Answer:** Text: **Entity Recognition V3**, **Key Phrase Extraction**, Language Detection, PII Detection, Sentiment V3, Translation, Entity Linking, Custom Entity Lookup, **Text Split**. Vision: OCR, Image Analysis. Utility: Shaper, Merge, Conditional, Document Extraction, **Document Layout**, **Content Understanding**. Model: **Azure OpenAI Embedding**, **GenAI Prompt** (chat completion). Custom: **Web API**; AML skill is preview.
**Trade-off:** Foundry Tools-backed skills need an attached billable resource beyond the free daily quota.
**Follow-up:** Which ones are external services?

### Card 13 · Implementation
**Q:** Define a vector field and its profile.
**Recall:** Type · dims · profile → algo + vectorizer + compression

**Answer:** Field: `type: Collection(Edm.Single)` (narrow: `Edm.Half`, `Edm.SByte`, packed `Edm.Byte`), `searchable: true`, `dimensions` = model output, `vectorSearchProfile`. `vectorSearch` defines `algorithms` (hnsw / exhaustiveKnn), `vectorizers`, `compressions` and `profiles`, which bind them by name.
**Example:** `text-embedding-3-large` → 3072 dims, cosine.
**Trade-off:** Several profiles per index let you A/B algorithms per field.
**Follow-up:** Can you change dimensions later? (no — new field/index)

### Card 14 · Implementation
**Q:** Write a hybrid + semantic query in Python.
**Recall:** search_text + VectorizableTextQuery + semantic

**Answer:** `client.search(search_text=q, vector_queries=[VectorizableTextQuery(text=q, k_nearest_neighbors=50, fields="text_vector")], query_type="semantic", semantic_configuration_name="sem", query_caption="extractive", filter=..., top=5)`. Read `@search.reranker_score` and `@search.captions`.
**Key terms:** `VectorizedQuery` when you pass your own vector; `weight`, `exhaustive`, `oversampling`
**Trade-off:** `k` 50 feeds the reranker; `top` limits LLM context.
**Follow-up:** Why can `k` be larger than `top`?

### Card 15 · Implementation
**Q:** Change detection options for indexers?
**Recall:** HWM · SQL CT · built-in for blob

**Answer:** `HighWaterMarkChangeDetectionPolicy` uses a monotonically increasing column (SQL `rowversion`, Cosmos `_ts`). Blob and ADLS track `LastModified` automatically. `SqlIntegratedChangeTrackingPolicy` uses SQL Server change tracking and needs no column. The indexer stores the high-water mark and processes only changed rows on each run.
**Trade-off:** HWM needs an indexed, always-updated column; integrated CT needs CT enabled on the table.
**Follow-up:** What does change detection not catch? (deletes)

### Card 16 · Implementation
**Q:** How are deletions propagated to the index?
**Recall:** Soft delete — never hard delete

**Answer:** Indexers can't see a row or blob that no longer exists. Use `SoftDeleteColumnDeletionDetectionPolicy` (a column such as `IsDeleted` = marker value) or `NativeBlobSoftDeleteDeletionDetectionPolicy` (storage soft delete enabled). With the push API, you send `delete` actions by key. Index projections remove child chunks when the parent is deleted.
**Example:** Retire a policy → set metadata `IsDeleted=true` → next run removes it.
**Follow-up:** How do you clean up after a hard delete? (reset + full re-run, or a scripted delete)

### Card 17 · Implementation
**Q:** How do you authenticate apps and the indexer without keys?
**Recall:** RBAC in · managed identity out

**Answer:** Inbound: enable RBAC (`authOptions: aadOrApiKey`, or `disableLocalAuth: true`). Apps use `DefaultAzureCredential` with **Search Index Data Reader** (query) or **Search Index Data Contributor** (write). Admins use **Search Service Contributor**. Outbound: a system- or user-assigned managed identity on data sources, skills and vectorizers, granted roles such as Storage Blob Data Reader and Cognitive Services OpenAI User.
**Trade-off:** Role assignments take a few minutes to propagate.
**Follow-up:** Which role can read documents? (not Service Contributor)

### Card 18 · Implementation
**Q:** Scoring profiles — what can they do?
**Recall:** Weights + functions, L1 only

**Answer:** A scoring profile boosts BM25 scores with `text.weights` (per field) and functions: **freshness** (date), **magnitude** (rating, popularity), **distance** (geo), **tag** (match user tags). It uses interpolation (`linear`, `constant`, `quadratic`, `logarithmic`) and `functionAggregation`. It affects L1 ranking. With semantic ranking, a boosted score (`@search.rerankerBoostedScore`) can apply.
**Example:** Boost `effective_date` within 365 days.
**Trade-off:** Hand-tuned boosts drift; validate with an eval set.
**Follow-up:** How do you stop boosts overriding the reranker order? (`rankingOrder`)

## Architecture

### Card 19 · Architecture
**Q:** Walk through query execution for a hybrid semantic query.
**Recall:** Parse → parallel → RRF → L2

**Answer:** (1) Apply the filter: pre-filter for vectors by default. (2) Run in parallel: text → analyzer → BM25 over the inverted index, and text → vectorizer → HNSW top-`k`. (3) Fuse the ranked lists with **RRF**. (4) Send the top 50 to the **semantic ranker** to rerank, add captions and answers. (5) Return `top`, `select`ed fields.
**Key terms:** L1 (recall) vs. L2 (precision), `@search.score` vs. `@search.rerankerScore`
**Follow-up:** Where do you add security trimming?

### Card 20 · Architecture
**Q:** How does Reciprocal Rank Fusion work?
**Recall:** 1 / (rank + 60)

**Answer:** Each result list (BM25, each vector query) contributes **1/(rank + k)** per document, with **k = 60**. Scores are summed across lists, so documents ranked well in several lists rise. RRF is rank-based, which avoids normalising incomparable scores. Vector queries can carry a `weight` (default 1.0) to scale their contribution.
**Example:** Rank 1 in both lists ≈ 2/61 ≈ 0.033.
**Trade-off:** Robust and parameter-light, but it ignores score margins.
**Follow-up:** How do you reduce noisy BM25 influence? (`maxTextRecallSize`, weights)

### Card 21 · Architecture
**Q:** Built-in vs. custom vs. external — map a RAG ingestion design.
**Recall:** Indexer core · Web API gap · Foundry models

**Answer:** **Built-in:** indexer, cracking, change/deletion detection, Text Split, index projections, HNSW, BM25, RRF, semantic ranker. **External integrations** (called by built-in skills): Document Intelligence (Layout), Content Understanding, Azure OpenAI embeddings and chat (GenAI Prompt), Foundry Tools language and vision. **Custom:** Web API skill or vectorizer for semantic chunking or non-Azure models; push API for unsupported sources.
**Trade-off:** Every external integration adds a quota, a cost line and an identity to manage.
**Follow-up:** Which is cheapest to operate?

### Card 22 · Architecture
**Q:** Agentic retrieval — how does a knowledge base answer?
**Recall:** Plan → fan-out → merge → cite

**Answer:** `/knowledgebases/{kb}/retrieve` takes chat messages. At `low`/`medium` effort, an LLM (Azure OpenAI) does **query planning**: rewrites and decomposes into subqueries and picks sources. Subqueries run in parallel (hybrid + semantic per index source). Results are merged and returned as **extractive data** or a synthesised answer, with **references** and an **activity** log (tokens, timings).
**Key terms:** `retrievalReasoningEffort` minimal / low / medium (`auto` preview), `outputMode`
**Trade-off:** Better recall on complex questions; LLM latency and cost.
**Follow-up:** When would you use `minimal`?

### Card 23 · Architecture
**Q:** How does Foundry IQ relate to Azure AI Search?
**Recall:** Same knowledge base · MCP

**Answer:** **Foundry IQ** is Microsoft Foundry's knowledge layer. Its knowledge bases are Azure AI Search knowledge bases over knowledge sources. A Foundry agent connects through the knowledge base **MCP endpoint** (tool `knowledge_base_retrieve`) using the project's managed identity. The agent orchestrates and writes the answer; the knowledge base plans and retrieves. Microsoft recommends extractive output for this pattern.
**Trade-off:** Reusable, governed knowledge across agents vs. less per-agent customisation.
**Follow-up:** How do user permissions flow to retrieval?

### Card 24 · Architecture
**Q:** One index or many — how do you design for multi-tenancy?
**Recall:** Filter · index-per-tenant · service-per-tenant

**Answer:** **Shared index + `tenant_id` filter**: cheapest, but noisy-neighbour risk and the filter must be enforced server-side. **Index per tenant**: isolation and per-tenant schema, limited by the index count per tier (S3 HD is built for many small indexes). **Service per tenant**: strongest isolation and separate keys/CMK, at the highest cost.
**Trade-off:** Isolation vs. cost vs. operational sprawl.
**Follow-up:** How do you route queries to the right index? (aliases or config map)

### Card 25 · Architecture
**Q:** Network-isolated Azure AI Search — what's needed?
**Recall:** PE in · SPL out · trusted services

**Answer:** Inbound: a **private endpoint** with `publicNetworkAccess: disabled`, plus private DNS `privatelink.search.windows.net`. Outbound (indexers, skills, vectorizers to private Storage, SQL, Azure OpenAI): **shared private link** resources approved on the target, so indexers run in the private execution environment. Or use the trusted-service exception with managed identity.
**Trade-off:** SPL adds cost and approval steps; private-environment indexers get a 24-h window.
**Follow-up:** Why do skillset indexers behave differently in private mode?

## Production engineering

### Card 26 · Production
**Q:** How do you size a service for 20M chunks of 3072-dim vectors?
**Recall:** Bytes = N × d × 4 → quota

**Answer:** Raw float32 = 20M × 3072 × 4 B ≈ **246 GB**, plus HNSW graph overhead. Compare that with the **vector quota per partition** (far below partition storage). Options: binary quantization + MRL truncation to 1024, `stored: false`, narrow types. Then add partitions for quota and replicas for QPS (load test).
**Trade-off:** Compression vs. recall (recover with oversampling + rescoring).
**Follow-up:** What does BQ do to that number? (~32× smaller in memory)

### Card 27 · Production
**Q:** Indexer with a skillset stops after 2 hours. What do you do?
**Recall:** Run window · schedule · resume

**Answer:** Skillset indexers run in the multi-tenant environment with a **2-hour** maximum (24 h without skillsets). Put the indexer on a schedule (for example `PT2H`): each run resumes from tracked state. Also tune `batchSize` and `degreeOfParallelism`, split the source into several data sources and indexers writing to one index, and check skill throttling.
**Key terms:** execution history, `maxFailedItems`, reset vs. run
**Follow-up:** How does incremental enrichment help? (cache, preview)

### Card 28 · Production
**Q:** What is incremental enrichment?
**Recall:** Cache enrichments · reprocess deltas

**Answer:** The indexer `cache` (a storage connection) stores skill outputs per document. When you edit a skillset, only the affected skills re-run on affected documents, which saves AI cost and time. **Preview** (absent from the 2026-10-01 GA surface). Related preview APIs are reset skills and reset documents.
**Trade-off:** Storage cost and preview status vs. large re-enrichment savings.
**Follow-up:** Which changes invalidate the whole cache? (e.g. changing the data source)

### Card 29 · Production
**Q:** How do you troubleshoot indexer and skill failures?
**Recall:** Status · debug session · logs

**Answer:** `get_indexer_status`: `lastResult`, `executionHistory`, per-document errors and warnings with keys. Use a **debug session** in the portal to replay one document through the skillset and edit inputs and outputs live. Send diagnostic logs to Log Analytics. Common causes: unsupported or encrypted docs, payload or field-size limits, skill timeouts, Azure OpenAI 429s, missing role assignments.
**Example:** "Could not execute skill … 429" → raise the TPM quota or lower `degreeOfParallelism`.
**Follow-up:** `maxFailedItems` — when do you set it?

### Card 30 · Production
**Q:** Queries are throttled (503) at peak. Fix?
**Recall:** Replicas · cache · cheaper queries

**Answer:** Check the `ThrottledSearchQueriesPercentage`, `SearchLatency` and `SearchQueriesPerSecond` metrics. Add **replicas**. Cache frequent answers. Reduce query cost: smaller `k`, fewer `select` fields, filters on `filterable` fields, fewer facets. Avoid `exhaustive`. Retry with exponential backoff.
**Trade-off:** Replicas raise cost linearly; caching risks staleness.
**Follow-up:** How does semantic ranker capacity show up? (`semanticErrorMode`, `capacityOverloaded`)

### Card 31 · Production
**Q:** How do you roll out a schema change with zero downtime?
**Recall:** New index · alias swap

**Answer:** Breaking changes (analyzer, dimensions, field type, key, removing a field) need a **new index**. Build `kb-v4` in parallel with its own indexer, run the golden-set eval, then repoint the **index alias** (GA 2026-04-01) or app config. Keep v3 for rollback, then delete it. Additive changes (new fields, new profiles, scoring profiles) work in place.
**Trade-off:** Double storage and ingestion during cut-over.
**Follow-up:** Which changes can be done in place?

### Card 32 · Production
**Q:** Push API at scale — what are the rules?
**Recall:** Batches · 207 · idempotent

**Answer:** Batch with `upload`, `merge`, `mergeOrUpload` or `delete` actions, up to 1,000 docs or 16 MB per request. Handle **207 Multi-Status**: retry only the failed keys with backoff. Use deterministic keys (`hash(doc_id + chunk_no)`). Run parallel senders to saturate partitions. `SearchIndexingBufferedSender` in the SDK does batching and retries.
**Trade-off:** Real-time freshness, but you own change and delete tracking.
**Follow-up:** Why must keys be URL-safe? (base64 encode)

### Card 33 · Production
**Q:** How do you evaluate and tune relevance in Azure AI Search?
**Recall:** Golden set · knobs · debug

**Answer:** Build a labelled query set and measure recall@k, nDCG and MRR plus answer groundedness. Knobs: analyzers and synonyms, BM25 `k1`/`b`, scoring profiles, vector `k`/`weight`, `efSearch`, oversampling, the semantic configuration fields and reranker threshold, and the chunking strategy. Use `debug=vector|semantic` to inspect per-leg scores.
**Trade-off:** Many knobs; change one at a time, version the configs.
**Follow-up:** Which knob gives the biggest win first? (usually hybrid + semantic + chunking)

## Advanced concepts

### Card 34 · Advanced
**Q:** Explain HNSW parameters in Azure AI Search.
**Recall:** m · efConstruction · efSearch · metric

**Answer:** `m` is the bi-directional links per node (graph degree). `efConstruction` is the candidate list size at build time (default 400). `efSearch` is the candidate list size at query time. `metric` is `cosine`, `euclidean`, `dotProduct` or `hamming` (binary). The REST example uses 4 / 400 / 500.
**Trade-off:** Higher `m`: recall ↑, memory ↑. Higher `efConstruction`: better graph, slower indexing. Higher `efSearch`: recall ↑, latency ↑.
**Follow-up:** Which parameter only affects query time? (`efSearch`)

### Card 35 · Advanced
**Q:** Scalar vs. binary quantization, rescoring and oversampling?
**Recall:** int8 4× · 1-bit 32× · rescore

**Answer:** **Scalar** maps float32 to int8 (~4× smaller). **Binary** keeps 1 bit per dimension (~32× smaller); it suits high-dimension models. Rescoring: retrieve `k × defaultOversampling` candidates on compressed vectors, then rescore with full-precision originals (`rescoreStorageMethod: preserveOriginals`; `discardOriginals` saves disk).
**Key terms:** `rescoringOptions.enableRescoring`, per-query `oversampling`
**Trade-off:** Memory vs. recall; oversampling adds latency.
**Follow-up:** When combine with `truncationDimension`?

### Card 36 · Advanced
**Q:** What is `truncationDimension` (MRL) and when is it valid?
**Recall:** Matryoshka · first N dims

**Answer:** Matryoshka Representation Learning models (OpenAI `text-embedding-3-*`) pack the most information into the leading dimensions. `truncationDimension` on a compression keeps only the first N (for example 1024 of 3072). It is allowed only with scalar or binary quantization and only on new fields. Microsoft suggests ≥1024 with binary quantization plus rescoring.
**Trade-off:** Large memory savings for a small recall loss (measure it).
**Follow-up:** Why not with ada-002? (not MRL-trained)

### Card 37 · Advanced
**Q:** `preFilter` vs. `postFilter` for vector queries?
**Recall:** Guaranteed k vs. fast

**Answer:** **preFilter** (default) restricts the HNSW traversal to documents that match `$filter`, so `k` results always come back when they exist. **postFilter** runs ANN first and then filters, which is faster but may return fewer than `k` when the filter is selective. `strictPostFilter` (preview) filters after the global top-`k`.
**Trade-off:** preFilter costs more on huge filter sets; postFilter risks empty results.
**Follow-up:** How do you handle a filter that matches 0.1% of docs? (preFilter or exhaustive)

### Card 38 · Advanced
**Q:** Document-level security — filter approach vs. native ACLs?
**Recall:** `group_ids` filter vs. permission filter

**Answer:** **Filter approach** (works everywhere): index `group_ids`; your API resolves the user's Entra groups and adds `group_ids/any(g: search.in(g, '...'))`. **Native** (GA in 2026-10-01 for ADLS Gen2 ACL, Blob RBAC, SharePoint ACL): fields with `permissionFilter` (`userIds`, `groupIds`, `rbacScope`); indexers sync ACLs; queries pass the user token in `x-ms-query-source-authorization`. Elevated read is for admins.
**Trade-off:** Control vs. automatic ACL sync.
**Follow-up:** How do you handle ACL changes without content changes? (permission resync)

### Card 39 · Advanced
**Q:** Knowledge base settings an architect must know.
**Recall:** Sources · effort · output · instructions

**Answer:** `knowledgeSources` (with per-source params: filters, `alwaysQuerySource`, `maxOutputDocuments`), `models` (Azure OpenAI for planning and synthesis), `retrievalReasoningEffort` (minimal = no LLM planning; low = single planning pass; medium = iterative with a semantic classifier), `outputMode` (`extractiveData` / `answerSynthesis`), `retrievalInstructions`, `answerInstructions`. Request: `messages`, `includeActivity`, `maxOutputSize…`.
**Trade-off:** Effort ↑ → recall ↑, tokens and latency ↑.
**Follow-up:** Which settings are still preview? (`auto` effort, MCP/Work IQ/remote SharePoint sources)

### Card 40 · Advanced
**Q:** Exhaustive KNN — when and how?
**Recall:** Brute force · ground truth

**Answer:** Two ways: an `exhaustiveKnn` algorithm in the profile (no graph is built), or `exhaustive: true` on a query against an HNSW field. It compares the query to every vector, so recall is 100%. Use it for small or highly filtered sets, and as **ground truth** to measure HNSW recall.
**Trade-off:** Latency grows linearly with N; heavy load at scale.
**Follow-up:** How do you measure ANN recall loss? (compare top-k overlap)

## Interview traps and follow-ups

### Card 41 · Traps
**Q:** "The semantic ranker gives us semantic (vector) search." True?
**Recall:** Reranker, not retriever

**Answer:** No. The semantic ranker is an **L2 reranker**: a cross-encoder that scores query–document pairs from the top 50 L1 results of BM25 or RRF. It cannot find documents L1 missed. Vector search (embeddings + HNSW) is the semantic retriever. Use both: hybrid for recall, the semantic ranker for precision.
**Follow-up:** What's the reranker score range? (0–4; boosted can exceed 4)

### Card 42 · Traps
**Q:** "Let's threshold results at `@search.score` > 0.8." Problem?
**Recall:** Scales differ

**Answer:** `@search.score` means different things: BM25 (unbounded TF-IDF-like), cosine-derived similarity (vector-only), RRF (small, about 0.01–0.03). A fixed threshold breaks when the query type changes. Threshold on `@search.rerankerScore` (0–4, stable semantics) or on vector similarity thresholds (preview) instead.
**Trade-off:** Thresholds need per-domain calibration on an eval set.
**Follow-up:** How would you pick the cut-off? (precision/recall curve on golden set)

### Card 43 · Traps
**Q:** "Add partitions to make queries faster." Right?
**Recall:** Replicas = QPS

**Answer:** Mostly no. Partitions add storage, vector quota and indexing throughput. They parallelise each query over more shards, but they also add merge overhead. Query throughput and HA come from **replicas**. Fix slow queries first with smaller `k`, fewer facets, `select`, filter design and compression; then add replicas.
**Follow-up:** When do partitions help latency? (very large indexes, heavy ingestion contention)

### Card 44 · Traps
**Q:** "Security trimming: the client app passes the user's groups in the filter." OK?
**Recall:** Never trust the client

**Answer:** No. A client-supplied filter can be removed or forged. Resolve identity server-side (API layer validates the Entra token, reads group claims or calls Graph for overage), then append the mandatory filter. Or use native permission filtering with `x-ms-query-source-authorization`. Use query keys or Data Reader roles only on the backend.
**Trade-off:** Group overage (>200 groups in token) needs a Graph lookup and cache.
**Follow-up:** How do you test it? (real user personas in the eval suite)

### Card 45 · Traps
**Q:** "We'll just change the embedding model on the existing index." Problem?
**Recall:** Vectors incompatible

**Answer:** Vectors from different models live in different spaces, and dimensions may differ. Mixing them breaks similarity, and the query vectorizer must match. You need a new vector field or index, re-embedding of every chunk (cost: tokens × price), and a blue-green alias swap after evaluation. Pin `modelName` and `dimensions` in both the skill and the vectorizer.
**Follow-up:** How do you estimate the re-embedding cost and time? (tokens ÷ TPM quota)
