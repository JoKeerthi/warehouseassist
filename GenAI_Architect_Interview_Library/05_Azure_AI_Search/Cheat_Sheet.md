---
topic: 05 · Azure AI Search
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Azure AI Search (Foundry IQ retrieval engine)

<div class="meta">Recall targets: service sizing · indexes · indexers · skillsets · integrated vectorization · HNSW and compression · hybrid + RRF · semantic ranker · security trimming · knowledge bases (agentic retrieval) · ops. Verified 2026-12-05 against REST **2026-10-01** (latest GA) and `azure-search-documents` 12.1.0.
Tags: <span class="tag core">CORE</span> you use this today · <span class="tag learn">STRENGTHEN</span> know it cold · <span class="tag emerging">EMERGING</span> newer, cite with care · <span class="tag preview">PREVIEW</span> not GA.</div>

## 1. Overview — what and why

**Azure AI Search** (formerly Azure Cognitive Search; Learn pages now titled *"Foundry IQ (Azure AI Search)"*) is a managed retrieval engine: **inverted index (BM25) + vector index (HNSW / exhaustive KNN)** in one index, with a **pull-based ingestion pipeline** (indexers + AI-enrichment skillsets), **L2 semantic reranking** and, since 2025, **agentic retrieval** (knowledge sources + knowledge bases) that powers **Foundry IQ** for agents.

| Why use it for RAG? | What goes wrong if you build it yourself |
|---|---|
| Hybrid (BM25 + vector) fused by RRF in **one query** | Two stores, custom fusion, consistency bugs |
| Indexers: change + deletion detection, schedules, retries | Hand-written sync jobs miss deletes and ACL changes |
| Integrated vectorization: chunk + embed at ingest **and** query | Query/ingest embedding drift; extra service to run |
| Semantic ranker (cross-encoder, 0–4 score), captions, answers | No reranker → noisy top-k into the LLM |
| Filters, security trimming, Entra RBAC, private networking | ACL leakage; keys in code |
| Knowledge bases: query planning, multi-source, citations, MCP endpoint | Re-implement agentic RAG per agent |

**The core tension:** *built-in* (indexers, skills, vectorizers, knowledge bases) = fast, governed, less code · *custom* (push API, Custom Web API skills, own orchestration) = full control, more code. Most production systems **mix both**: built-in pipeline, custom skill for the one step it can't do.

!!! keywords "If the interviewer asks, don't forget these keywords"
    Data source → **Indexer** (schedule, change/deletion detection, field mappings) → **Skillset** (Document Layout / Content Understanding → Text Split → **Azure OpenAI Embedding**) → **Index projections** (parent → chunks) → **Index** (key, searchable, filterable, vector field + **vectorSearchProfile** → **HNSW** + **compression** + **vectorizer**) → Query: **hybrid** (BM25 + vector, **RRF k=60**) → **semantic ranker** (L2, `@search.rerankerScore` 0–4) → captions/answers → **security filter / permission filter** → LLM with citations.
    Also name-drop: **search units = replicas × partitions · `vectorFilterMode` preFilter · `exhaustive` KNN · scalar/binary quantization + rescoring/oversampling · `truncationDimension` (MRL) · scoring profiles · `maxTextRecallSize` · knowledge bases / knowledge sources / `retrievalReasoningEffort` · `x-ms-query-source-authorization` · Search Index Data Reader · shared private link · debug sessions · incremental enrichment cache.**

## 2. Architecture — how the components work together

```
 INGESTION (pull model; or push via the Documents API / SDK upload_documents)
 Data source ─► INDEXER ───────────────────────────────────────────────────► INDEX
 Blob, ADLS2,   │ document cracking (parsingMode)        field mappings        fields + attributes
 SQL, Cosmos,   │ change detection (HWM / SQL CT)  ──►   (source → field)      vector fields
 OneLake, SPO   │ deletion detection (soft delete)                             vectorSearch:
 (credential:   ▼                                                               profiles→HNSW/eKNN
 managed id)  SKILLSET (enrichment tree /document/...)                         compression
               Layout / CU skill ─► Text Split ─► Embedding skill ─► outputFieldMappings
               OCR, entities, key phrases, Custom Web API skill       or INDEX PROJECTIONS
               (cache: incremental enrichment, preview)               (1 doc → N chunk docs)

 QUERY (SearchClient / REST /docs/search)
 Text ─► VECTORIZER (same embedding model) ─► vector query ─┐
      └► analyzer ─► BM25 over inverted index ──────────────┼─► RRF fusion ─► top 50
 filter ($filter OData, permission filter) applied pre/post ┘   (L1 results)     │
                                                                 SEMANTIC RANKER (L2)
                                                                 rerankerScore,captions
 AGENTIC (knowledge base /retrieve, MCP tool knowledge_base_retrieve)            ▼
 chat msgs ─► LLM query planning ─► parallel subqueries over knowledge sources ─► merged,
             (reasoning effort)     (index, blob, OneLake, SharePoint, SQL, web)   cited refs
```

## 3. Terminology

| Term | Meaning |
|---|---|
| Search service / tier | The billed resource; tier (SKU) fixes partition size and limits |
| Replica / partition / SU | Query copies (QPS, HA) / storage shards (size, ingest); **SU = R × P** |
| Index | Schema + documents; one `key` field (Edm.String) required |
| Data source | Connection to Blob, ADLS Gen2, SQL, Cosmos DB, Table, MySQL, OneLake, SharePoint |
| Indexer | Crawler: reads source, cracks docs, runs skillset, writes index |
| Skillset | Ordered set of skills writing to the **enrichment tree** (`/document/...`) |
| Field mappings | Source field → index field (before skills); can apply mapping functions |
| Output field mappings | Enrichment-tree node → index field (after skills) |
| Index projections | Skillset-level map of one parent doc to many chunk docs in a (secondary) index |
| Integrated vectorization | Chunk + embed at ingest (skills) **and** embed query text (vectorizer) |
| Vectorizer | Query-time embedding config attached to a vector profile |
| Vector profile | Binds a vector field to algorithm + vectorizer + compression |
| Semantic configuration | Title / content / keyword fields fed to the semantic ranker |
| Scoring profile | Boosts BM25 (L1) scores: field weights + functions (freshness, magnitude, distance, tag) |
| Knowledge source | Reusable connection to content (index, blob, OneLake, SharePoint, SQL, web, file) |
| Knowledge base | Agentic-retrieval object: knowledge sources + LLM + reasoning effort + output mode |
| Knowledge store | Persist enrichments to Storage tables/blobs (analytics, not search) |
| Debug session | Portal tool to replay a skillset on one doc and edit skills live |

## 4. Taxonomy — retrieval modes and ingestion options

| Technique | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| Full-text (BM25) | Analyzer → tokens → inverted index; `simple` or `full` (Lucene) syntax | Exact terms, codes, names; cheap | Vocabulary mismatch | IDs, part numbers, legal terms |
| Vector (HNSW) | ANN over embeddings; `k` neighbours, metric per profile | Paraphrase, multilingual | Misses exact tokens; recall < 100% | Natural-language questions |
| Vector (exhaustive KNN) | Brute force over all vectors (`exhaustive: true` or eKNN profile) | 100% recall ground truth | O(N) latency | Small / filtered sets; eval baseline |
| **Hybrid** | Text + vector queries in one request, fused by **RRF** | Best of both; default for RAG | Two retrievals; tuning weights | **Default for enterprise RAG** |
| Hybrid + semantic ranker | RRF top 50 → cross-encoder rerank (L2) | Highest precision@k; captions | Extra latency, billed per query | Top-k into an LLM |
| Agentic retrieval (knowledge base) | LLM plans subqueries → parallel hybrid+semantic per source → merge | Multi-part / chat questions, multi-source | LLM cost + latency | Agents, complex questions, Foundry IQ |
| Push API | App uploads JSON batches (`upload/merge/mergeOrUpload/delete`) | Any source, real-time | You own sync, deletes, retries | Event-driven, unsupported sources |
| Indexer + skillset | Pull + built-in skills + scheduling | No code, change tracking | Supported sources only; 2-h run limit with skills | Blob/SQL/Cosmos corpora |
| Custom Web API skill | Indexer calls your HTTPS endpoint per batch | Any logic (semantic chunking, custom model) | You host, scale, secure it | Built-in skill gap |

#### Decision tree
```
Source supported by an indexer (Blob/ADLS/SQL/Cosmos/OneLake/SPO)?
├─ YES → Indexer + skillset (integrated vectorization); Custom Web API skill only for gaps
└─ NO / near-real-time events → Push API from your pipeline (Functions, Event Grid, ADF)
Query style?
├─ Keyword / IDs only        → BM25 (+ scoring profile)
├─ Natural language          → Hybrid (BM25 + vector, RRF) → + semantic ranker for LLM top-k
└─ Multi-part, conversational, many sources → Knowledge base (agentic retrieval)
Per-user permissions? → Native permission filter (supported sources) else security filter on group ids
Index > memory quota?  → Scalar/binary quantization + rescoring, narrow types, stored:false, MRL
```

## 5. Key configuration parameters

| Parameter | Value / range | Notes |
|---|---|---|
| Tiers | Free, Basic, S1, S2, S3, S3 HD, L1, L2 | Partition storage (new services): Basic 15 GB, S1 160 GB, S2 512 GB, S3 1 TB, L1 2 TB, L2 4 TB |
| Replicas / partitions | Up to 12 each (Basic: 3 replicas); max **36 SU** | ≥2 replicas for read SLA, ≥3 for read-write |
| Field attributes | `searchable`, `filterable`, `sortable`, `facetable`, `retrievable`, `key`, `stored` | Each attribute costs storage; vectors default `retrievable: false` |
| `analyzer` | `standard.lucene` default; `en.microsoft`, `en.lucene`, custom | Set per field; changing it = rebuild |
| Vector field | `Collection(Edm.Single)` (+ Half, SByte, Byte), `dimensions`, `vectorSearchProfile` | Dimensions must equal embedding model output |
| HNSW | `m` (links/node), `efConstruction` (default 400, 100–1000), `efSearch`, `metric` | REST example 4 / 400 / 500; metric `cosine`, `euclidean`, `dotProduct`, `hamming` |
| Compression | `scalarQuantization` (int8), `binaryQuantization` | `rescoringOptions`: `enableRescoring`, `defaultOversampling` (≥1), `rescoreStorageMethod` |
| `truncationDimension` | e.g. 1024 for `text-embedding-3-large` | MRL; only with quantization; not on existing fields |
| `vectorFilterMode` | `preFilter` (default), `postFilter` | `strictPostFilter` <span class="tag preview">PREVIEW</span> |
| Vector query | `kind` vector/text, `k`, `fields`, `exhaustive`, `oversampling`, `weight` (1.0) | `k` 30–50 when reranking; `top` separately |
| RRF | `1/(rank + k)`, **k = 60** (fixed) | `maxTextRecallSize` default 1,000, max 10,000 <span class="tag preview">PREVIEW</span> |
| BM25 | `k1` = 1.2, `b` = 0.75 | Set via `similarity`; update needs `allowIndexDowntime` |
| Semantic ranker | `queryType: semantic`, `semanticConfiguration` | `@search.rerankerScore` **0–4**; captions/answers `extractive` |
| Indexer schedule | `interval` 5 min – 24 h (`PT5M`–`PT24H`) | Run limit: **2 h with skillsets**, 24 h without |
| Batch indexing | `batchSize`; push ≤ 1,000 docs / 16 MB per request | HTTP **207** = partial success → retry failed keys |
| Knowledge base | `retrievalReasoningEffort` minimal / low / medium; `outputMode` | `extractiveData` vs `answerSynthesis`; `auto` effort <span class="tag preview">PREVIEW</span> |

## 6. Advantages vs. disadvantages (quick view)

| Option | ✔ | ✘ |
|---|---|---|
| Built-in pipeline (indexer + skills + vectorizer) | Low code; change/deletion detection; one embedding config | 2-h skillset window; limited chunking control; supported sources only |
| Custom Web API skill | Any logic inside the managed pipeline | You own hosting, scale, timeouts, auth |
| Push API | Real-time, any source | You own idempotency, deletes, ACL sync |
| Semantic ranker | Big precision lift, captions, no model to host | Latency, per-query cost, 0–4 scale ≠ probability |
| Knowledge bases | Planning, multi-source, citations, MCP endpoint | LLM tokens; less deterministic; newer API surface |
| Native permission filter | ACLs synced by indexer, enforced on user token | Limited to supported sources; user token per request |

## 7. Trade-offs an architect must articulate

- **Replicas vs. partitions:** replicas buy **QPS + availability**; partitions buy **storage, vector quota and indexing throughput**. Cost scales with SU.
- **Recall vs. latency vs. memory:** higher `m` / `efConstruction` / `efSearch` → recall ↑, memory and latency ↑. Quantization cuts memory 4× (int8) or ~32× (binary); claw back recall with **oversampling + rescoring**.
- **Pre- vs. post-filter:** `preFilter` guarantees `k` matching results but costs more on large filters; `postFilter` is faster but can return **fewer than k** when the filter is selective.
- **Built-in vs. custom:** integrated vectorization keeps ingest and query embedding in sync; custom gives semantic chunking, custom models, richer metadata.
- **Agentic vs. classic hybrid:** knowledge bases raise recall on complex questions at the price of LLM planning tokens and seconds of latency — use `minimal` effort for simple lookups.
- **Filter trimming vs. native ACLs:** group-ID filters work everywhere but you sync ACLs; native permission filtering is automatic but source-limited.

!!! trap "Interview traps and misconceptions"
    - "Semantic ranker is vector search" — **no**: it is an L2 **cross-encoder reranker** over the L1 (BM25/RRF) top 50; it doesn't retrieve.
    - Comparing `@search.score` across query types — BM25, cosine and RRF scores are on different scales; RRF scores are small (~0.01–0.03).
    - "`k` in RRF = `k` nearest neighbours" — different things (RRF constant 60 vs. vector `k`).
    - Expecting `rerankerScore` 0–4 to stay bounded with scoring profiles — `@search.rerankerBoostedScore` can exceed 4.
    - "Filters are applied after vector search" — default is **preFilter**.
    - Changing analyzer, vector dimensions, or a field type on a live index — needs a **rebuild** (new index + alias swap).
    - "Partitions make queries faster" — mainly replicas do; partitions add storage and parallelism.
    - Using API keys in production apps — use **Entra ID + RBAC**, `disableLocalAuth: true`.

## 8. Common production challenges

| Symptom | Likely cause | Fix |
|---|---|---|
| Indexer stops at 2 h, partial docs | Skillset run window | Schedule every 2 h (resumes via tracking); scale skills; split data sources |
| Deleted files still answered | No deletion detection | `NativeBlobSoftDeleteDeletionDetectionPolicy` or soft-delete column |
| Vector quota exceeded | Too many / large vectors | Quantization, `stored: false`, narrow types, MRL truncation, more partitions |
| Hybrid worse than vector alone | Noisy BM25 side, bad analyzer | Lower `maxTextRecallSize`, weight vector query, fix analyzer |
| 503 / throttled queries | QPS > replica capacity | Add replicas; cache; check `ThrottledSearchQueriesPercentage` metric |
| 207 on uploads | Some docs failed (size, field type) | Inspect per-key status; retry with backoff |
| Skill errors / warnings (`Could not execute skill`) | Timeouts, payload > limit, Foundry resource throttling | Debug session; `degreeOfParallelism`, `batchSize`; retry policy; bind billable Foundry resource |
| Users see documents they shouldn't | ACLs not indexed / filter missing | Permission filter or mandatory server-side group filter; test with real identities |

## 9. Best practices

1. **Hybrid + semantic ranker** as the default retrieval for RAG; `k` 30–50 per vector query, `top` 5–10 into the LLM.
2. Same embedding model in **skill and vectorizer**; version index names (`kb-v3`) behind an **index alias** for blue-green rebuilds.
3. **Minimise attributes**: only filter/sort/facet what you need; vectors `retrievable: false`, `stored: false` if not returned.
4. Size by **vector quota first**, then storage, then QPS; load-test with real filters.
5. **Entra ID everywhere**: managed identity to data sources and Azure OpenAI, RBAC roles for apps, private endpoint + shared private link.
6. Enforce security **server-side** (permission filter or mandatory group filter added by the API layer, never by the client).
7. Monitor indexer status, diagnostic logs to Log Analytics, latency/throttling metrics; alert on indexer failures.

## 10. Common interviewer questions

<div class="cols2" markdown="1">

1. Walk me through indexer → skillset → index.
2. How does hybrid search rank results?
3. What does the semantic ranker do, and what's the score?
4. HNSW vs. exhaustive KNN — when each?
5. How do you shrink a vector index 10×?
6. Pre-filter vs. post-filter for vectors?
7. How do you implement document-level security?
8. Replicas vs. partitions — how do you size?
9. What is agentic retrieval / a knowledge base?
10. How do you handle updates and deletes?
11. Integrated vectorization vs. push with your own embeddings?
12. Indexer fails at 2 hours — what now?

</div>

<div class="pb"></div>

<p class="meta"><b>Appendix — implementation reference.</b> Pages before this are the 5-minute scan. This appendix is for technical deep-dive rounds.</p>

## Appendix A — Components, skills and services: built-in vs. custom vs. external

| Area | Built-in (Azure AI Search) | Custom | External integration |
|---|---|---|---|
| Parsing | Document cracking, `parsingMode` (json, jsonLines, delimitedText, markdown…), OCR skill | Custom Web API skill | **Document Layout skill** (Document Intelligence), **Content Understanding skill** (Foundry Tools) |
| Chunking | Text Split skill (`pages`/`sentences`), Layout/CU skill chunking, Markdown `oneToMany` | Semantic / agentic chunker in Web API skill | — |
| Enrichment | Entity Recognition V3, Key Phrase Extraction, Language Detection, PII, Translation, Image Analysis, Shaper, Merge, Conditional | Web API skill | **GenAI Prompt skill** (chat completion, Azure OpenAI / Foundry model) |
| Embedding | — | Web API skill / vectorizer | **Azure OpenAI Embedding skill + vectorizer** (`text-embedding-3-small/large`, `ada-002`); AML / Foundry catalog vectorizer; AI Vision vectorizer |
| Ranking | BM25, RRF, scoring profiles, semantic ranker | App-side reranker | — |
| Agentic | Knowledge sources, knowledge bases, `/retrieve`, MCP endpoint | Own orchestration (LangGraph) | Azure OpenAI for planning/synthesis; Bing-based web source |
| Security | API keys, RBAC, permission filter, CMK, private endpoint | Security filter on `group_ids` | Entra ID, Purview labels <span class="tag preview">PREVIEW</span> |

**Status (verified 2026-12-05):** GA REST **2026-10-01** (prior GA 2026-04-01, 2025-09-01); preview **2026-11-01-preview**; management GA 2025-05-01. GA in 2026-04-01: knowledge bases (minimal effort, extractive), search-index / blob / OneLake / web knowledge sources, Content Understanding skill, GenAI Prompt skill, index aliases, Markdown parsing, user-assigned MI. GA in 2026-10-01: `low`/`medium` reasoning effort, `answerSynthesis`, retrieval/answer instructions, indexed SharePoint, indexed SQL and file knowledge sources, native **permission filtering** (`userIds`, `groupIds`, `rbacScope`) with `x-ms-query-source-authorization` and elevated read. Still preview: incremental enrichment cache, Text Split token unit (`azureOpenAITokens`), `strictPostFilter`, vector thresholds, `maxTextRecallSize`/hybrid count mode, query rewrites, `auto` reasoning effort, remote SharePoint / Work IQ / MCP / Fabric knowledge sources, sensitivity labels, `agentic` query type.

**Foundry IQ relationship:** Foundry IQ = the Microsoft Foundry knowledge layer; its knowledge bases **are** Azure AI Search knowledge bases. Foundry Agent Service connects through the knowledge base **MCP endpoint** (tool `knowledge_base_retrieve`) using the project managed identity; the agent writes the final answer (extractive mode recommended).

**Access control:** control plane = Owner / Contributor / Reader / **Search Service Contributor** (manages indexes, indexers, skillsets; no document read). Data plane = **Search Index Data Contributor** (load docs, run indexing) / **Search Index Data Reader** (query). `authOptions: aadOrApiKey` vs. `disableLocalAuth: true`. Outbound: system- or user-assigned **managed identity** on data sources, skills and vectorizers; **shared private link** for indexers to private resources; inbound **private endpoint** + `publicNetworkAccess: disabled`.

**Change & deletion detection:** `HighWaterMarkChangeDetectionPolicy` (rowversion / `_ts` / blob `LastModified` automatically), `SqlIntegratedChangeTrackingPolicy`; `SoftDeleteColumnDeletionDetectionPolicy` (column + marker value), `NativeBlobSoftDeleteDeletionDetectionPolicy`. **Reset** indexer = full re-crawl; reset docs / reset skills <span class="tag preview">PREVIEW</span>.

**Monitoring:** indexer status API (`lastResult`, `executionHistory`, errors/warnings per key), **debug sessions**, diagnostic settings → Log Analytics (`AzureDiagnostics`, query and indexing operations), metrics `SearchLatency`, `SearchQueriesPerSecond`, `ThrottledSearchQueriesPercentage`, `debug` query parameter (`semantic`, `vector`).

!!! verify "Verify before quoting (changing fast)"
    Verified 2026-12-05 from the `azure-search-documents` 12.1.0 / 12.2.0b1 wheels (API enums and release notes) and Microsoft Learn search results (direct Learn access blocked). Not independently confirmed: HNSW `m` range (commonly cited 4–10) and `efSearch` range; semantic ranker input limit (~2,048 tokens per doc) and "top 50" rerank window; Basic tier partition limit (up to 3 on newer services); vector quota per partition (Basic 5 GB, S1 35 GB, S2 150 GB, S3 300 GB, L1 150 GB, L2 300 GB per upgrade docs); max vector dimensions; Custom Web API skill maximum timeout (230 s commonly cited); SharePoint **indexer** GA status (the enum is in the GA SDK; it was long preview); Serverless tier status; agentic retrieval billing (search tokens + Azure OpenAI tokens). Naming history: "knowledge agents" (2025 previews) were renamed **knowledge bases** in 2025-11-01-preview.

## Appendix B — Implementation snippets

#### Index: vector field + HNSW + compression + vectorizer + semantic config (REST 2026-10-01)
```json
PUT /indexes/kb-chunks-v3?api-version=2026-10-01
{ "name": "kb-chunks-v3",
  "fields": [
    { "name": "chunk_id", "type": "Edm.String", "key": true, "analyzer": "keyword" },
    { "name": "parent_id", "type": "Edm.String", "filterable": true },
    { "name": "title", "type": "Edm.String", "searchable": true },
    { "name": "chunk", "type": "Edm.String", "searchable": true, "analyzer": "en.microsoft" },
    { "name": "group_ids", "type": "Collection(Edm.String)", "filterable": true,
      "retrievable": false },
    { "name": "text_vector", "type": "Collection(Edm.Single)", "searchable": true,
      "dimensions": 3072, "vectorSearchProfile": "hnsw-bq", "retrievable": false,
      "stored": false } ],
  "vectorSearch": {
    "algorithms": [{ "name": "hnsw-1", "kind": "hnsw",
      "hnswParameters": { "m": 4, "efConstruction": 400, "efSearch": 500, "metric": "cosine" } }],
    "compressions": [{ "name": "bq", "kind": "binaryQuantization", "truncationDimension": 1024,
      "rescoringOptions": { "enableRescoring": true, "defaultOversampling": 4,
                            "rescoreStorageMethod": "preserveOriginals" } }],
    "vectorizers": [{ "name": "aoai", "kind": "azureOpenAI",
      "azureOpenAIParameters": { "resourceUri": "https://<aoai>.openai.azure.com",
        "deploymentId": "te3-large", "modelName": "text-embedding-3-large" } }],
    "profiles": [{ "name": "hnsw-bq", "algorithm": "hnsw-1", "vectorizer": "aoai",
                   "compression": "bq" }] },
  "semantic": { "defaultConfiguration": "sem", "configurations": [{ "name": "sem",
    "prioritizedFields": { "titleField": { "fieldName": "title" },
      "prioritizedContentFields": [{ "fieldName": "chunk" }] } }] } }
```

#### Skillset: Document Layout → Text Split → Azure OpenAI Embedding → index projections
```json
{ "name": "kb-skillset",
  "skills": [
    { "@odata.type": "#Microsoft.Skills.Util.DocumentIntelligenceLayoutSkill",
      "context": "/document", "outputMode": "oneToMany", "markdownHeaderDepth": "h3",
      "inputs": [{ "name": "file_data", "source": "/document/file_data" }],
      "outputs": [{ "name": "markdown_document", "targetName": "sections" }] },
    { "@odata.type": "#Microsoft.Skills.Text.SplitSkill", "context": "/document/sections/*",
      "textSplitMode": "pages", "maximumPageLength": 2000, "pageOverlapLength": 200,
      "inputs": [{ "name": "text", "source": "/document/sections/*/content" }],
      "outputs": [{ "name": "textItems", "targetName": "pages" }] },
    { "@odata.type": "#Microsoft.Skills.Text.AzureOpenAIEmbeddingSkill",
      "context": "/document/sections/*/pages/*", "resourceUri": "https://<aoai>.openai.azure.com",
      "deploymentId": "te3-large", "modelName": "text-embedding-3-large", "dimensions": 3072,
      "inputs": [{ "name": "text", "source": "/document/sections/*/pages/*" }],
      "outputs": [{ "name": "embedding", "targetName": "text_vector" }] } ],
  "indexProjections": {
    "selectors": [{ "targetIndexName": "kb-chunks-v3", "parentKeyFieldName": "parent_id",
      "sourceContext": "/document/sections/*/pages/*",
      "mappings": [
        { "name": "chunk", "source": "/document/sections/*/pages/*" },
        { "name": "text_vector", "source": "/document/sections/*/pages/*/text_vector" },
        { "name": "title", "source": "/document/metadata_storage_name" },
        { "name": "group_ids", "source": "/document/group_ids" } ] }],
    "parameters": { "projectionMode": "skipIndexingParentDocuments" } } }
```

#### Data source + indexer (managed identity, deletion detection, schedule)
```json
{ "name": "kb-blob", "type": "azureblob",
  "credentials": { "connectionString": "ResourceId=/subscriptions/.../storageAccounts/kbdocs;" },
  "container": { "name": "policies" },
  "dataDeletionDetectionPolicy": {
    "@odata.type": "#Microsoft.Azure.Search.NativeBlobSoftDeleteDeletionDetectionPolicy" } }
```
```json
{ "name": "kb-indexer", "dataSourceName": "kb-blob", "targetIndexName": "kb-chunks-v3",
  "skillsetName": "kb-skillset", "schedule": { "interval": "PT2H" },
  "parameters": { "batchSize": 10, "maxFailedItems": 10,
    "configuration": { "dataToExtract": "contentAndMetadata", "allowSkillsetToReadFileData": true } },
  "fieldMappings": [{ "sourceFieldName": "acl_groups", "targetFieldName": "group_ids" }] }
```

#### Python SDK (`azure-search-documents` 12.x): hybrid + vectorizer + semantic + security filter
```python
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.models import VectorizableTextQuery

cred = DefaultAzureCredential()                       # RBAC: Search Index Data Reader
ep = "https://<svc>.search.windows.net"
index_client = SearchIndexClient(ep, cred)            # create_or_update_index(SearchIndex(...))
indexer_client = SearchIndexerClient(ep, cred)        # skillsets, data sources, indexers
indexer_client.run_indexer("kb-indexer")
status = indexer_client.get_indexer_status("kb-indexer")   # last_result, execution_history

search = SearchClient(ep, "kb-chunks-v3", cred)
groups = "g-hr,g-all"                                 # from the user's Entra token, server-side
results = search.search(
    search_text=question,                             # BM25 leg
    vector_queries=[VectorizableTextQuery(text=question, k_nearest_neighbors=50,
                                          fields="text_vector", exhaustive=False)],
    filter=f"group_ids/any(g: search.in(g, '{groups}'))",
    query_type="semantic", semantic_configuration_name="sem",
    query_caption="extractive", query_answer="extractive",
    select=["chunk_id", "title", "chunk"], top=5)
for r in results:
    print(r["@search.reranker_score"], r["title"], r["@search.captions"])
```

#### Knowledge base retrieval (agentic, Python)
```python
from azure.search.documents.knowledgebases import KnowledgeBaseRetrievalClient
from azure.search.documents.knowledgebases.models import (
    KnowledgeBaseRetrievalRequest, KnowledgeBaseMessage, KnowledgeBaseMessageTextContent)

kb = KnowledgeBaseRetrievalClient(ep, cred, knowledge_base_name="hr-kb")
resp = kb.retrieve(KnowledgeBaseRetrievalRequest(
    messages=[KnowledgeBaseMessage(role="user",
              content=[KnowledgeBaseMessageTextContent(text=question)])],
    include_activity=True),
    query_source_authorization=user_token)            # native permission filtering
# resp.response (grounding content), resp.references (citations), resp.activity (plan, tokens)
```

<div class="keep" markdown="1">

## Appendix C — Enterprise implementation example

**Scenario:** Global HR + IT policy assistant, 120k documents (PDF, DOCX, SharePoint pages), 3,000 concurrent users, per-department permissions, Foundry agent front end.

| Stage | Decision | Why |
|---|---|---|
| Service | S2, 3 replicas × 2 partitions (6 SU), private endpoint, `disableLocalAuth` | Read-write SLA; vector quota headroom; no keys |
| Ingest | Blob + ADLS Gen2 indexers, managed identity, every 2 h; soft-delete detection | No sync code; deletes propagate |
| Enrich | Document Layout (Markdown, h3) → Text Split 2,000 chars/200 overlap → `text-embedding-3-large` | Section-aware chunks; tables preserved |
| Index | Index projections to `kb-chunks-v3` behind alias `kb`; BQ + rescoring, MRL 1024 | ~10× smaller vectors; blue-green rebuilds |
| Security | ADLS Gen2 ACLs → native permission filter; SharePoint via indexed SharePoint source | Trimming on user token, not app logic |
| Retrieve | Knowledge base (`low` effort, `extractiveData`) via MCP to Foundry Agent Service; hybrid + semantic inside | Multi-part HR questions; agent writes answer |
| Operate | Indexer alerts, Log Analytics, golden set of 400 Qs (recall@10, groundedness) on every index version | Regression gate before alias swap |

</div>

**Sources** — [S1] Microsoft Learn: What's new in Azure AI Search / Foundry IQ (2026) · [S2] `azure-search-documents` 12.1.0 (2026-11-13) and 12.2.0b1 release notes and model enums (PyPI) · [S3] Learn: Service limits; Choose a service tier; Service upgrade · [S4] Learn: Relevance in vector search (HNSW); Indexes – Create REST reference · [S5] Learn: Hybrid search ranking (RRF) · [S6] Learn: Semantic ranking · [S7] Learn: Configure BM25 relevance scoring · [S8] Learn: Compress vectors using scalar or binary quantization; Truncate dimensions (MRL) · [S9] Learn: Agentic retrieval overview; Create a knowledge base; Set retrieval reasoning effort · [S10] Learn: What is Foundry IQ; Connect Foundry IQ to Foundry Agent Service · [S11] Learn: Document-level access control; Query-time ACL and RBAC enforcement · [S12] Learn: Connect using roles (RBAC); Enable or disable roles · [S13] Learn: Schedule indexers; Run or reset indexers; Tips for AI enrichment (2-h / 24-h limits).
