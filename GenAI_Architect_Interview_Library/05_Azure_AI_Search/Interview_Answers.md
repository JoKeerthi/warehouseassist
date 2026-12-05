---
topic: 05 · Azure AI Search
revision: 2026-12-05
status: COMPLETE
---

# Azure AI Search — Interview Answer Playbook

Each question has three levels: **L1** (30 s) answers the question; **L2** (2 min) adds implementation and trade-offs; **L3** is for Principal-level follow-ups.
Speak L1 first, and go deeper only when the interviewer asks. Facts verified against REST **2026-10-01** (latest GA) on 2026-12-05.

## Q1. "Walk me through how you build a RAG ingestion pipeline in Azure AI Search."

!!! keywords "Keyword checklist before you speak"
    Data source (managed identity) → indexer (schedule, change + deletion detection) → skillset (Document Layout / Content Understanding → Text Split → Azure OpenAI Embedding) → index projections (`parent_id`) → index (vector profile, HNSW, compression, vectorizer, semantic config) → alias → eval gate.

!!! l1 "Level 1 — 30-second answer"
    I use the pull model with integrated vectorization. A data source points at Blob, ADLS or SharePoint through managed identity. An indexer on a schedule handles change and deletion detection. The skillset runs the Document Layout skill to get Markdown sections, Text Split to bound chunk size, and the Azure OpenAI Embedding skill. Index projections write one chunk document per chunk, with a `parent_id`. The index has a vector profile with HNSW, quantization and a vectorizer, so queries embed with the same model.

!!! l2 "Level 2 — 2-minute answer"
    **1. Connect.** Data source with a managed identity connection string (`ResourceId=...`), Storage Blob Data Reader on the account, and `NativeBlobSoftDeleteDeletionDetectionPolicy` so deletes propagate. Blob changes are tracked by `LastModified`; SQL uses a high-water mark or integrated change tracking.

    **2. Crack and enrich.** The indexer sets `dataToExtract: contentAndMetadata` and `allowSkillsetToReadFileData` for the layout skill. Skills:

    - **Document Layout skill** (Document Intelligence) → Markdown by heading (`oneToMany`, `markdownHeaderDepth: h3`); tables preserved. Alternative: **Content Understanding skill**, GA since 2026-04-01.
    - **Text Split skill** inside large sections (`pages`, length + overlap).
    - **Azure OpenAI Embedding skill** (`text-embedding-3-large`, 3072 dims).

    **3. Project.** Index projections map `/document/sections/*/pages/*` to chunk documents, with `skipIndexingParentDocuments`. The chunk key uses the `keyword` analyzer.

    **4. Index design.** Searchable `chunk` and `title`; filterable `group_ids`, `doc_type`, `effective_date`; a vector field with `stored: false`; a vector profile → HNSW + binary quantization with rescoring + Azure OpenAI vectorizer; a semantic configuration.

    **5. Operate.** Schedule `PT2H` (skillset runs are capped at 2 h); alerts on indexer status; a versioned index behind an **alias**, swapped after the golden-set eval.

    **Trade-off:** built-in = no code and synced embeddings; I add a **Custom Web API skill** only for gaps such as semantic chunking or a non-Azure model.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why not push with your own pipeline?"** Push suits unsupported sources or sub-minute freshness. You then own change tracking, deletes, retries on 207, ACL sync and embedding consistency. I've used hybrid designs: indexers for bulk content, push for event-driven updates into the same index.

    **"How do you avoid re-embedding everything when you tweak a skill?"** Incremental enrichment (indexer `cache` in Storage) re-runs only affected skills. It's preview, so in regulated production I'd version the index and rebuild instead, or use reset docs (also preview) for targeted reprocessing.

    **"What breaks at scale?"** The 2-hour skillset window, Azure OpenAI TPM throttling (429s surface as skill warnings), and vector quota per partition. Fixes: parallel indexers over partitioned data sources, `batchSize`/`degreeOfParallelism` tuning, quota increases, and compression.

#### Architecture sketch
```
Blob/ADLS/SPO ─► Data source (MI, soft-delete policy) ─► Indexer (PT2H, HWM)
   ─► Skillset [Layout → Split → AOAI Embedding] ─► Index projections (parent_id)
   ─► Index kb-v3 (BM25 fields + vector field → profile: HNSW + BQ + vectorizer + semantic)
   ◄─ alias "kb" ◄─ app / knowledge base
```

## Q2. "How does hybrid search work in Azure AI Search, and why is it the default for RAG?"

!!! keywords "Keyword checklist before you speak"
    BM25 (`k1` 1.2, `b` 0.75) + HNSW vector → parallel → **RRF 1/(rank+60)** → vector `weight` → `maxTextRecallSize` (preview) → semantic ranker L2 (top 50, 0–4) → captions/answers → `k` vs. `top`.

!!! l1 "Level 1 — 30-second answer"
    A hybrid query sends search text and one or more vector queries in one request. The text leg runs BM25 over the inverted index; the vector leg runs HNSW over embeddings. The two ranked lists are fused with Reciprocal Rank Fusion: each document gets 1 over rank plus 60 per list, summed. It's the default for RAG because BM25 catches exact terms like codes and names, while vectors catch paraphrases. I add the semantic ranker on top for precision.

!!! l2 "Level 2 — 2-minute answer"
    **1. Request.** `search` text + `vectorQueries` (`kind: text` with a vectorizer, or raw `vector`), `k` ≈ 50, `top` 5–10, `$filter`, `queryType: semantic`.

    **2. Retrieval (L1).** The text leg uses analyzer → BM25 (`k1`, `b` tunable via `similarity`). The vector leg uses HNSW (`efSearch`) with filtering in `preFilter` mode by default.

    **3. Fusion.** RRF is rank-based, so it sidesteps incomparable score scales. `weight` on a vector query scales its contribution. `maxTextRecallSize` (preview) caps BM25 candidates when the text side is noisy.

    **4. Rerank (L2).** The semantic ranker re-scores the fused top results with a cross-encoder over the semantic configuration fields and returns `@search.rerankerScore` 0–4, captions and answers.

    **5. Ground.** Pass the top chunks with their reranker scores and citations to the LLM.

    **Trade-off:** two retrieval legs plus a reranker add latency (and per-query semantic billing), for consistently better relevance. Microsoft's own 2023 tests found hybrid + semantic ranking beat vector-only on their benchmark sets [Microsoft Tech Community, 2023]; validate on your data.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why RRF instead of a weighted score sum?"** BM25 is unbounded and corpus-dependent, while cosine is bounded. A linear blend needs normalisation and per-query calibration. RRF only needs ranks. The cost is that it ignores score margins: a far-better rank-1 counts the same as a marginal one.

    **"Hybrid is worse than vector-only on our data — why?"** Usually a noisy text leg: wrong analyzer, boilerplate-heavy chunks, or long queries matching stopword-like terms. Check per-leg results with `debug=vector`, lower `maxTextRecallSize`, raise the vector `weight`, restrict `searchFields`, or fix chunk cleaning.

    **"Multiple vector fields?"** Send several vector queries (for example title vector and content vector, or text and image); each list goes into RRF with its own weight.

#### Architecture sketch
```
query ─► analyzer ─► BM25 top N ──────┐
     └► vectorizer ─► HNSW top k ─────┼─► RRF Σ w/(rank+60) ─► top 50 ─► semantic ranker ─► top 5
           ($filter pre-applied) ─────┘                                    (0–4, captions)
```

## Q3. "What does the semantic ranker do? How do you use its score?"

!!! keywords "Keyword checklist before you speak"
    L2 reranker · cross-encoder (Microsoft, Bing-derived) · semantic configuration (title, content, keywords) · top 50 · `@search.rerankerScore` 0–4 · captions/answers (extractive) · `rerankerBoostedScore` · `semanticErrorMode` · per-query billing.

!!! l1 "Level 1 — 30-second answer"
    The semantic ranker is a second-stage reranker, not a retriever. It takes the top results from BM25 or the hybrid RRF list and builds a summary per document from the fields in the semantic configuration. A cross-encoder then scores each query–document pair from 0 to 4. It also returns extractive captions and answers. I use the reranker score to order and threshold what goes into the LLM context.

!!! l2 "Level 2 — 2-minute answer"
    **1. Configure.** A semantic configuration with `titleField`, `prioritizedContentFields` (chunk text) and `prioritizedKeywordsFields` (tags). Order matters: early fields are more likely to fit the input limit.

    **2. Query.** `queryType: semantic`, `semanticConfiguration`, `captions: extractive|highlight-true`, `answers: extractive|count-3`.

    **3. Read.** `@search.rerankerScore` 0–4 (higher = more relevant). With scoring profiles, `@search.rerankerBoostedScore` can exceed 4, and `rankingOrder` chooses which one sorts.

    **4. Use.** Drop results below a calibrated threshold (often around 1.5–2, tuned on a golden set). Feed captions to the UI and full chunks to the LLM.

    **5. Resilience.** `semanticErrorMode: partial` returns L1 results if the reranker times out or is overloaded; `semanticMaxWaitInMilliseconds` bounds latency.

    **Trade-off:** a large precision gain and no model to host, against added latency and a separate billing meter; it can't recover what L1 missed.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How is it different from Cohere Rerank or a BGE reranker?"** Same idea (cross-encoder reranking), but managed and built in. External rerankers need a call from your app after search, which means more latency and another dependency, but they let you choose the model and run multilingual or domain-tuned rerankers.

    **"Can you use it with vector-only queries?"** Yes. It reranks whatever L1 returns, including vector-only results, as long as the semantic configuration fields contain text.

    **"Is the score a probability?"** No. It's an ordinal relevance scale. Compare it within a query and calibrate thresholds per domain.

## Q4. "How do you size and scale an Azure AI Search service?"

!!! keywords "Keyword checklist before you speak"
    Tier → partition size + **vector quota** → partitions (storage, quota, ingest) → replicas (QPS, HA: 2 read / 3 read-write) → SU = R × P (max 36) → compression → load test with filters → S3 HD multi-tenant / L tiers storage.

!!! l1 "Level 1 — 30-second answer"
    I size in three passes. First vector quota: number of vectors times dimensions times bytes, plus graph overhead, against the per-partition vector quota of the tier. Then text storage against partition size. Then queries per second, which I meet with replicas, using at least two for the read SLA and three for read-write. Billing is search units, replicas times partitions. Before buying partitions I apply quantization and MRL truncation, because that often cuts vector memory by an order of magnitude.

!!! l2 "Level 2 — 2-minute answer"
    **1. Estimate.** Chunks × dims × 4 bytes (float32). For example, 10M × 3072 × 4 ≈ 123 GB raw. Newer services have larger partitions (S1 160 GB, S2 512 GB, S3 1 TB, L1 2 TB, L2 4 TB), but vector quota is much smaller than storage, so it usually binds first.

    **2. Shrink.** Binary quantization (~32×) or scalar int8 (~4×) with rescoring and oversampling; `truncationDimension` 1024 for `text-embedding-3-large`; `stored: false` on vectors; narrow types.

    **3. Choose a tier.** S1/S2 for most RAG; S3 HD for many small tenant indexes; L1/L2 for huge, latency-tolerant archives.

    **4. Replicas.** Load test the real query mix (hybrid + semantic + filters). Scale replicas on `SearchLatency` and `ThrottledSearchQueriesPercentage`, and keep ≥3 replicas if indexing runs continuously.

    **5. Cost.** Price = SU × tier rate, plus semantic ranker queries, plus enrichment (Foundry Tools / Azure OpenAI tokens).

    **Trade-off:** compression is cheaper than partitions but costs some recall; measure it with exhaustive KNN as ground truth.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you change tier later?"** Historically no: you created a new service and re-indexed. Microsoft now documents some in-place changes between Basic and Standard tiers and an upgrade path that gives older services the newer, larger partitions. Verify per region before you commit.

    **"Partitions vs. replicas for latency?"** Replicas add concurrency. Partitions split each query across shards and merge the results, which helps very large indexes and ingestion but isn't a latency cure.

    **"Multi-region?"** There's no built-in geo-replication. Run services in two regions, feed both (indexers or a push fan-out), and front them with Traffic Manager or Front Door, or route in the app.

## Q5. "How do you implement document-level security trimming?"

!!! keywords "Keyword checklist before you speak"
    Server-side · `group_ids` filterable field · `search.in` · Entra group claims / Graph overage · native permission filter (`permissionFilter`: userIds, groupIds, rbacScope) · `x-ms-query-source-authorization` · elevated read · ACL resync · test with personas.

!!! l1 "Level 1 — 30-second answer"
    There are two patterns. The classic one indexes allowed group IDs per chunk in a filterable field. My API layer validates the user's Entra token, resolves the groups and adds a mandatory `search.in` filter; the client never controls it. The newer native option, GA in the 2026-10-01 API for ADLS Gen2, Blob RBAC and SharePoint, has the indexer ingest ACLs into permission-filter fields. Each query passes the user's token in `x-ms-query-source-authorization`, and the service trims the results itself.

!!! l2 "Level 2 — 2-minute answer"
    **1. Classic filter.** `group_ids: Collection(Edm.String)`, filterable, not retrievable. Populate it at ingestion from source ACLs (custom skill, push, or metadata). Query filter: `group_ids/any(g: search.in(g, 'id1,id2,...'))`. `search.in` handles hundreds of values efficiently.

    **2. Identity.** Group overage: tokens list up to 200 groups, so beyond that call Graph and cache. Handle nested groups explicitly.

    **3. Native.** Index `permissionFilterOption: enabled`; fields with `permissionFilter` = `userIds` / `groupIds` / `rbacScope`. The data source sets `indexerPermissionOptions`. The query sends the user token header. **Elevated read** is a separate privileged path for admin and debugging; never combine it with the user header. Use permission **resync** when ACLs change but content doesn't.

    **4. Agentic.** Knowledge base `/retrieve` accepts `query_source_authorization`, so trimming carries through Foundry IQ.

    **5. Verify.** Persona-based tests in CI: user A must never retrieve doc X.

    **Trade-off:** filter = portable, full control, you own ACL sync; native = automatic sync and less code, limited to supported sources.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"ACL changed an hour ago — is the index stale?"** In the classic pattern, yes, until the next run picks up the metadata change. That's why ACL-only changes must bump change detection. In native mode, use the permissions resync option (`IndexerResyncOption.PERMISSIONS` in the SDK).

    **"What about Purview sensitivity labels?"** Label-based query-time enforcement exists but is still preview; I'd note it and not rely on it for compliance yet.

    **"Why not separate indexes per group?"** Overlapping memberships explode the index count and duplicate content. Use index-per-tenant for hard isolation, and filters within a tenant.

#### Architecture sketch
```
User ─► API (validate Entra JWT, groups/overage→Graph) ─► SearchClient
          ├─ classic: $filter=group_ids/any(g: search.in(g,'...'))
          └─ native : header x-ms-query-source-authorization: <user token>
Indexer ─► content + ACLs (ADLS/Blob RBAC/SharePoint) ─► permissionFilter fields
```

## Q6. "Explain HNSW configuration and vector compression in Azure AI Search."

!!! keywords "Keyword checklist before you speak"
    `m` · `efConstruction` (400) · `efSearch` · metric (cosine, dotProduct, euclidean, hamming) · exhaustive KNN ground truth · scalar int8 / binary quantization · `rescoringOptions` (enableRescoring, defaultOversampling, preserveOriginals/discardOriginals) · `truncationDimension` (MRL) · `stored: false` · narrow types.

!!! l1 "Level 1 — 30-second answer"
    HNSW is a layered proximity graph. `m` sets links per node, `efConstruction` the candidate list while building, and `efSearch` the candidate list at query time. Raising them increases recall at the cost of memory or latency. To control memory I compress: scalar quantization to int8 is about 4× smaller, binary quantization about 32×. Rescoring retrieves an oversampled candidate set on the compressed vectors and re-ranks it with the full-precision originals. With MRL models I also truncate dimensions.

!!! l2 "Level 2 — 2-minute answer"
    **1. Algorithm.** `kind: hnsw`, `hnswParameters` (REST example `m` 4, `efConstruction` 400, `efSearch` 500), `metric: cosine` for OpenAI embeddings. `exhaustiveKnn` for small or filtered sets and for recall baselines.

    **2. Compression.** `compressions: scalarQuantization | binaryQuantization`, `rescoringOptions { enableRescoring: true, defaultOversampling: 4–10, rescoreStorageMethod: preserveOriginals }`. Override per query with `oversampling`.

    **3. MRL.** `truncationDimension: 1024` on `text-embedding-3-large` vectors; allowed only with quantization and only on new fields. Microsoft suggests ≥1024 with binary.

    **4. Storage.** `stored: false` (can't return vectors), `Edm.Half` / `Edm.SByte`, packed `Edm.Byte` for binary embeddings with `hamming`.

    **5. Measure.** recall@k vs. an `exhaustive: true` baseline, p95 latency, and index size.

    **Trade-off:** each compression step trades a little recall for big memory savings; rescoring wins most of it back at query-time cost.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why does binary quantization work at all?"** High-dimensional embeddings keep most of their angular information in the sign pattern. Hamming distance on bits is a cheap first pass, and rescoring restores precision on a short list.

    **"`discardOriginals`?"** It saves disk by dropping full-precision vectors. Rescoring then works only from the compressed representation, which loses more recall. Use it when storage dominates and you've measured the loss.

    **"Filters and HNSW?"** With `preFilter`, traversal is restricted to matching documents, so `k` is guaranteed. With very selective filters, consider `exhaustive` for that query. `postFilter` is faster but can under-fill `k`.

## Q7. "What is agentic retrieval / a knowledge base, and when would you use it instead of a classic hybrid query?"

!!! keywords "Keyword checklist before you speak"
    Knowledge sources (searchIndex, azureBlob, indexedOneLake, indexedSharePoint, indexedSql, web, file) · knowledge base · `/retrieve` · query planning (LLM) · subqueries in parallel · semantic ranker per source · `retrievalReasoningEffort` minimal/low/medium (auto preview) · `outputMode` extractiveData/answerSynthesis · references + activity · MCP endpoint · Foundry IQ · GA 2026-04-01 / 2026-10-01.

!!! l1 "Level 1 — 30-second answer"
    Agentic retrieval is Azure AI Search's built-in multi-query RAG pipeline. You define knowledge sources (indexes, blob, OneLake, SharePoint, SQL, web) and a knowledge base over them. A retrieve call takes the conversation. An LLM plans focused subqueries, runs them in parallel with hybrid search and semantic ranking, and merges the results into grounding data with citations and an activity log. I use it for conversational, multi-part or multi-source questions, and for agents through Foundry IQ's MCP endpoint.

!!! l2 "Level 2 — 2-minute answer"
    **1. Sources.** A `searchIndex` source points at an existing index (semantic configuration required). Blob, OneLake, SharePoint, SQL and file sources can **generate** the indexer pipeline for you. Web is a Bing-backed external source.

    **2. Knowledge base.** `models` (Azure OpenAI deployment), `retrievalReasoningEffort`: **minimal** (no LLM planning, direct searches), **low** (one planning pass), **medium** (iterative, with a semantic classifier deciding a second pass). `outputMode`: `extractiveData` (chunks for your agent) or `answerSynthesis`.

    **3. Retrieve.** `messages`, per-source params (filters, `alwaysQuerySource`, `maxOutputDocuments`), `includeActivity`, user token for permission filtering, and streaming (`retrieve_stream` in the SDK).

    **4. Integrate.** Foundry Agent Service calls the knowledge base MCP tool `knowledge_base_retrieve` using the project's managed identity; LangGraph can call `/retrieve` as a tool.

    **5. Status.** GA from 2026-04-01 (minimal effort, extractive); 2026-10-01 GA adds low/medium, answer synthesis, instructions, SharePoint, SQL and file sources. Preview: `auto` effort, MCP / Work IQ / remote SharePoint / Fabric sources.

    **Trade-off:** higher recall on complex questions vs. LLM tokens, seconds of latency and less determinism.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Build it yourself in LangGraph or use knowledge bases?"** Knowledge bases give a governed, reusable retrieval layer shared by many agents, with permissions, citations and telemetry built in. Custom orchestration wins when you need non-Azure retrievers, custom planners or tight control of every step. A common split: the knowledge base does retrieval, and LangGraph or the Foundry agent does reasoning and tools.

    **"How do you control cost?"** Use `minimal` effort for lookups; cap `maxOutputSize` and `maxOutputDocuments`; use extractive mode so the agent's model writes once; watch the token counts in the activity log.

    **"Naming history?"** 2025 previews called it a "knowledge agent". It was renamed to knowledge base in 2025-11-01-preview, and Foundry IQ is the Foundry-facing brand.

#### Architecture sketch
```
Foundry agent ──MCP knowledge_base_retrieve──► Knowledge base (effort=low, extractive)
                                                 │ LLM query planning (AOAI)
             ┌──────────────┬──────────────┬─────┴────────┐
         index KS        blob KS        SharePoint KS     web KS (Bing)
       hybrid+semantic  (auto pipeline)  (ACL-trimmed)
             └──────── merge · dedupe · references · activity ─► agent writes answer
```

## Q8. "How do you keep the index in sync — updates, deletes and failures?"

!!! keywords "Keyword checklist before you speak"
    High-water mark (`rowversion`, `_ts`, `LastModified`) · SQL integrated change tracking · soft-delete column / native blob soft delete · schedule (5 min–24 h) · 2-h skillset window · reset vs. run · `maxFailedItems` · execution history · debug session · push `delete` actions · 207 handling.

!!! l1 "Level 1 — 30-second answer"
    For indexers, change detection is a high-water mark: blob last-modified, SQL rowversion or Cosmos timestamp, or SQL integrated change tracking. Deletes need a soft-delete policy, either a column marker or native blob soft delete, because indexers can't see missing rows. I schedule the indexer, alert on failures, and inspect per-document errors in the execution history or a debug session. For push sources I send merge and delete actions and retry failed keys from 207 responses.

!!! l2 "Level 2 — 2-minute answer"
    **1. Changes.** `HighWaterMarkChangeDetectionPolicy` (indexed column) or `SqlIntegratedChangeTrackingPolicy`; blob is automatic.

    **2. Deletes.** `SoftDeleteColumnDeletionDetectionPolicy` (`softDeleteColumnName`, `softDeleteMarkerValue`) or `NativeBlobSoftDeleteDeletionDetectionPolicy`. Projections remove child chunks with their parent.

    **3. Runs.** Schedule interval 5 min–24 h; skillset indexers are capped at 2 h per run and resume on the next run. **Reset** clears the tracking state for a full re-crawl.

    **4. Errors.** `maxFailedItems` / `maxFailedItemsPerBatch` to tolerate bad files. Indexer status → errors and warnings with document keys. A debug session replays one document through the skills.

    **5. Observability.** Diagnostic settings → Log Analytics; alert on `lastResult.status != success` and on growing warning counts.

    **Trade-off:** a frequent schedule gives freshness but adds source load and enrichment cost; event-driven push gives seconds-level freshness at the price of custom code.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"A hard-deleted blob is still in the index."** No policy saw it. Enable soft delete going forward, then reconcile: list source keys, diff them against index keys, and delete the orphans by key. Or rebuild into a new index and swap the alias.

    **"ACL or metadata change only?"** It still bumps `LastModified` for blob metadata. For native ACLs, use the permission resync instead of re-enriching content.

    **"How do you avoid re-paying for enrichment on resets?"** Use the incremental enrichment cache (preview), or reset docs / reset skills (preview) for targeted reprocessing.

## Q9. "Built-in skills vs. Custom Web API skill vs. external services — how do you decide?"

!!! keywords "Keyword checklist before you speak"
    Built-in (Text Split, Shaper, Merge, Conditional, projections) · Foundry Tools-backed (Entity Recognition V3, Key Phrase, PII, OCR, Image Analysis, Translation) · Document Layout (Document Intelligence) · Content Understanding · Azure OpenAI Embedding · GenAI Prompt · Custom Web API skill (`uri`, `authResourceId`, `batchSize`, `degreeOfParallelism`) · billable resource attachment.

!!! l1 "Level 1 — 30-second answer"
    I start with built-in skills because they're declarative and run inside the indexer's retry and tracking model. Several of them call external Azure services: Document Intelligence for layout, Content Understanding, Azure OpenAI for embeddings and the GenAI Prompt skill, and the Foundry Tools language and vision APIs for entities and key phrases. I use a Custom Web API skill only when no built-in skill does the job, for example semantic chunking, a domain NER model or a lookup against an internal system.

!!! l2 "Level 2 — 2-minute answer"
    **1. Parsing.** Document Layout skill (Markdown, tables, `oneToMany`) or Content Understanding skill (extraction + chunking, optional image description via a chat model).

    **2. Enrichment.** Entity Recognition V3 and Key Phrase Extraction for filterable facets; PII Detection with masking for compliance; the GenAI Prompt skill for LLM summaries or classification at ingest.

    **3. Embedding.** Azure OpenAI Embedding skill paired with a matching vectorizer.

    **4. Custom.** A Web API skill (Function or Container App) with managed-identity auth (`authResourceId`), with `batchSize` and `degreeOfParallelism` tuned to its throughput.

    **5. Costs.** Foundry Tools skills need an attached billable resource beyond the small free daily allowance; Azure OpenAI costs are per token.

    **Trade-off:** every external call adds latency, quota and a failure mode inside a 2-hour window. Custom skills add code you must operate, but give full control.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"GenAI Prompt skill for summaries — risks?"** Cost scales with corpus size, output varies between runs, and prompt injection can come from document content. Use structured output, cache results (the incremental cache is preview), and evaluate the summaries.

    **"Custom skill timeouts?"** Keep each call short and batch-friendly, scale out the endpoint, return per-record errors rather than failing the whole batch, and make it idempotent.

## Q10. "How would you secure and operate Azure AI Search for an enterprise RAG platform?"

!!! keywords "Keyword checklist before you speak"
    `disableLocalAuth` · RBAC roles (Search Service Contributor, Search Index Data Contributor / Reader) · managed identity outbound · private endpoint + shared private link · CMK · security trimming · index aliases · diagnostic logs · metrics · golden-set gate · IaC (Bicep/Terraform) + REST/SDK for data-plane objects.

!!! l1 "Level 1 — 30-second answer"
    Identity first: keys disabled and Entra RBAC only. Platform admins get Search Service Contributor, ingestion pipelines Index Data Contributor, and apps Index Data Reader. The service uses managed identity to reach storage and Azure OpenAI. The network is private: a private endpoint inbound and shared private links outbound. Data is protected with customer-managed keys if required, and with server-side security trimming. I deploy the service with IaC and the indexes, skillsets and indexers as versioned JSON through CI, with an eval gate before the alias swap.

!!! l2 "Level 2 — 2-minute answer"
    **1. Control plane.** Bicep or Terraform for the service, SKU, replicas, partitions, network, identity and `disableLocalAuth: true`.

    **2. Data plane as code.** Index, skillset, data source and indexer JSON in Git, applied by a pipeline through REST 2026-10-01 or the SDK; index names versioned; the alias points to the live one.

    **3. Network.** Private endpoint and private DNS; shared private links to Storage, SQL and Azure OpenAI; `publicNetworkAccess: disabled`.

    **4. Monitoring.** Metrics (latency, QPS, throttling), diagnostic logs to Log Analytics, indexer status alerts, semantic ranker partial-result rate.

    **5. Quality.** A golden set run per index version (recall@k, nDCG, groundedness) and persona-based security tests.

    **Trade-off:** full private networking and CMK add cost and operational steps, which are justified for regulated data.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why isn't the index schema in Bicep?"** Indexes and skillsets are data-plane objects; ARM manages the service, not its contents. I keep them as JSON and apply them with a small deploy script, which is the same agent-as-code idea as my Foundry PoC.

    **"Disaster recovery?"** No built-in geo-replication: run a second service in a paired region and feed it from the same sources (or replay the push pipeline). Rebuild from source is the backup strategy.
