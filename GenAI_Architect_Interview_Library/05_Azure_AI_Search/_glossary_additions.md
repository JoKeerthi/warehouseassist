| Term | Definition | Topic |
|---|---|---|
| Search unit (SU) | Billing unit of an Azure AI Search service = replicas × partitions (max 36) | 05 |
| Replica | Copy of the index that serves queries; adds QPS and availability (2 for read SLA, 3 for read-write) | 05 |
| Partition | Storage shard of a search service; adds storage, vector quota and indexing throughput | 05 |
| Indexer | Azure AI Search crawler that reads a data source, cracks documents, runs a skillset and writes to an index | 05 |
| Data source (Azure AI Search) | Connection definition (Blob, ADLS Gen2, SQL, Cosmos DB, Table, MySQL, OneLake, SharePoint) used by an indexer | 05 |
| Skillset | Ordered set of AI enrichment skills that write to the enrichment tree during indexing | 05 |
| Enrichment tree | In-memory document structure (`/document/...`) that skills read from and write to | 05 |
| Field mappings | Indexer mapping from source fields to index fields before enrichment | 05 |
| Output field mappings | Indexer mapping from enrichment-tree nodes to index fields after skills run | 05 |
| Index projections | Skillset mapping of one source document to many chunk documents with a parent key | 05 |
| Integrated vectorization | Built-in chunking + embedding at indexing time plus query-time embedding via a vectorizer | 05 |
| Vectorizer | Query-time embedding configuration (Azure OpenAI, Custom Web API, AML, AI Vision) on a vector profile | 05 |
| Vector profile | Named binding of a vector field to an algorithm, vectorizer and compression | 05 |
| Exhaustive KNN | Brute-force vector search over all vectors; 100% recall, linear cost | 05 |
| Scalar quantization | Compression of float32 vector components to int8 (~4× smaller) | 05 |
| Binary quantization | Compression of each vector dimension to 1 bit (~32× smaller), compared with Hamming distance | 05 |
| Rescoring / oversampling | Retrieve k × oversampling candidates on compressed vectors, then rerank with full-precision vectors | 05 |
| truncationDimension | Azure AI Search compression setting that keeps the first N dimensions of an MRL embedding | 05 |
| vectorFilterMode | Whether `$filter` applies before (`preFilter`, default) or after (`postFilter`) the vector search | 05 |
| Semantic ranker | Azure AI Search L2 cross-encoder reranker over L1 results; returns `rerankerScore` 0–4, captions and answers | 05 |
| Semantic configuration | Index setting naming title, content and keyword fields used by the semantic ranker | 05 |
| Reciprocal Rank Fusion (RRF) | Rank-based fusion of result lists: score = Σ 1/(rank + k), k = 60 in Azure AI Search | 05 |
| Scoring profile | Index-level boosting of BM25 scores by field weights and freshness/magnitude/distance/tag functions | 05 |
| maxTextRecallSize | Preview hybrid-query setting capping BM25 candidates fed into RRF (default 1,000) | 05 |
| Knowledge source | Reusable Azure AI Search connection to content (index, blob, OneLake, SharePoint, SQL, web, file) for agentic retrieval | 05 |
| Knowledge base | Azure AI Search agentic-retrieval object combining knowledge sources, an LLM, reasoning effort and output mode | 05 |
| Retrieval reasoning effort | Knowledge base setting: minimal (no LLM planning), low (one pass), medium (iterative) | 05 |
| Foundry IQ | Microsoft Foundry knowledge layer for agents, built on Azure AI Search knowledge bases and exposed via MCP | 05 |
| Permission filter | Native Azure AI Search document-level access control field (userIds, groupIds, rbacScope) | 05 |
| x-ms-query-source-authorization | Request header carrying the end user's token so the service enforces native permission filters | 05 |
| Security trimming | Restricting search results to documents the user may see, usually via a group-ID filter | 05 |
| High-water mark policy | Indexer change detection using a monotonically increasing column or timestamp | 05 |
| Soft-delete detection | Indexer deletion detection via a marker column or native blob soft delete | 05 |
| Incremental enrichment | Preview indexer cache that stores skill outputs so only affected skills re-run | 05 |
| Debug session | Azure portal tool to replay a skillset on one document and edit skills interactively | 05 |
| Shared private link | Outbound private connection from a search service (indexers, skills) to a private Azure resource | 05 |
| Index alias | Stable name pointing to a versioned index, enabling zero-downtime index swaps | 05 |
| Custom Web API skill | Skill that calls your HTTPS endpoint with batched records for custom enrichment | 05 |
