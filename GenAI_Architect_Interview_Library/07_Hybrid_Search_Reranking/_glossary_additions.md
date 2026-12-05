| Term | Definition | Topic |
|---|---|---|
| Analyzer | Text-processing chain (char filters → tokenizer → token filters such as lowercase, stemming, synonyms) that turns text into index terms | 07 |
| Answerability / abstention | Deciding not to answer when no retrieved document passes a relevance threshold | 07 |
| avgdl | Average document length in the collection; used by BM25 length normalisation | 07 |
| `b` (BM25) | Document-length normalisation strength, 0 = none, 1 = full; default 0.75 | 07 |
| Bi-encoder | Model that embeds query and document separately so document vectors can be precomputed and indexed | 03, 07 |
| BM25 | Probabilistic lexical ranking function: IDF × saturating term frequency with length normalisation | 07 |
| ColBERT | Late-interaction retriever/reranker storing per-token vectors and scoring with MaxSim | 03, 07 |
| Convex combination | Score fusion α·dense + (1−α)·sparse after per-query normalisation | 07 |
| Cross-encoder | Model that reads query and document together and outputs a relevance score; accurate but not indexable | 07 |
| DBSF | Distribution-Based Score Fusion (Qdrant): normalises each result list by mean ± 3σ before summing | 07 |
| Hybrid search | Running lexical (BM25/sparse) and dense vector retrieval in parallel and fusing their results | 05, 07 |
| IDF | Inverse document frequency; weights rare terms higher | 07 |
| Inverted index | Map from each term to a postings list of documents (and frequencies, positions) containing it | 07 |
| `k1` (BM25) | Term-frequency saturation parameter; default about 1.2 | 07 |
| Late interaction | Scoring that compares query and document token embeddings after independent encoding (ColBERT) | 07 |
| Listwise reranking | LLM receives several candidates at once and outputs a ranked permutation (e.g. RankGPT) | 07 |
| MaxSim | ColBERT score: sum over query tokens of the maximum similarity to any document token | 07 |
| `maxTextRecallSize` | Azure AI Search hybrid setting for how many BM25 results enter RRF (default 1,000) | 05, 07 |
| Min-max normalisation | Rescale a result list's scores to [0,1] using its min and max | 07 |
| MMR | Maximal Marginal Relevance: greedy selection trading relevance (λ) against redundancy (1−λ) | 07 |
| Pointwise reranking | Scoring each query-document pair independently (cross-encoder or LLM rating) | 07 |
| Query routing | Classifying a query to send it to the cheapest suitable retrieval path (keyword, hybrid, SQL, refuse) | 01, 07 |
| RankGPT | LLM listwise reranking with a sliding window over candidates (Sun et al., 2023) | 07 |
| Reciprocal Rank Fusion (RRF) | Rank-only fusion: score = Σ 1/(k + rank), conventionally k = 60 | 05, 07 |
| Relative score fusion | Weaviate fusion: min-max normalise each list then weighted sum by `alpha`; default from v1.24 | 07 |
| Rerank depth (N) | Number of fused candidates passed to the reranker, typically 20–100 | 07 |
| Reranker | Second-stage model that rescores retrieved candidates for precision | 07 |
| Semantic ranker | Azure AI Search built-in cross-encoder reranker over the top 50 results; `@search.rerankerScore` 0–4 | 05, 07 |
| SPLADE | Learned sparse model predicting weighted vocabulary terms (with expansion) for inverted-index retrieval | 03, 07 |
| Synonym map | Index-time or query-time list of equivalent terms (e.g. acronym ↔ expansion) for lexical search | 07 |
| TF-IDF | Term frequency × inverse document frequency weighting; BM25's predecessor | 07 |
| Vector weight | Azure AI Search per-vector-query multiplier applied before RRF to raise or lower its influence | 05, 07 |
| Z-score normalisation | Standardise scores as (s − μ)/σ before fusion; less outlier-sensitive than min-max | 07 |
