---
topic: 07 · Hybrid Search & Reranking
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Hybrid Search & Reranking

<div class="meta">Recall targets: BM25 internals · why vector-only fails · fusion (RRF, convex, RSF/DBSF) · bi- vs. cross-encoder vs. ColBERT · rerankers · MMR · thresholds · latency budgets.
Tags: <span class="tag core">CORE</span> you use this today · <span class="tag learn">STRENGTHEN</span> know it cold · <span class="tag emerging">EMERGING</span> newer, cite with care · <span class="tag preview">PREVIEW</span> not GA.</div>

## 1. Overview — what and why

**Hybrid search** = run a **lexical** (BM25 / sparse) and a **dense vector** query in parallel and **fuse** their ranked lists. **Reranking** = rescore the fused top-N with a slower, more accurate model (cross-encoder or LLM) and keep the top-k for the LLM.
Retrieval optimises **recall** cheaply over millions of docs; reranking optimises **precision** expensively over ~50.

| Why hybrid + rerank? | What goes wrong with vector-only |
|---|---|
| Exact tokens: IDs, SKUs, error codes, part numbers | `ERR-4012` ≈ `ERR-4021` in embedding space → wrong doc |
| Acronyms, product names, rare / new terms | Out-of-vocabulary terms embed poorly; no exact match signal |
| Negation and constraints ("not", "except", "without") | Embeddings largely ignore negation → opposite docs score high |
| Bi-encoder compresses a doc into one vector | Fine-grained query-doc interaction lost → mediocre top-5 order |
| LLM context is small and costly | Noisy top-k → hallucination, lost-in-the-middle, token cost |

**The core tension:** each stage trades **recall vs. precision vs. latency/cost**. Recall is set by retrieval + fusion (a reranker cannot recover a doc that was never retrieved); precision at top-k is set by the reranker.

!!! keywords "If the interviewer asks, don't forget these keywords"
    Analyzer → **BM25 (k1 = 1.2, b = 0.75)** ∥ **dense ANN (HNSW)** → **Fuse (RRF, k = 60** or weighted min-max) → top-50 → **Cross-encoder rerank** → **threshold / "no answer"** → **MMR / dedupe** → top-5 to LLM → evaluate **NDCG@10, MRR, recall@50**.
    Also name-drop: **inverted index · IDF · length normalisation · SPLADE · convex combination · z-score · relative score fusion · DBSF · bi-encoder · ColBERT late interaction (MaxSim) · semantic ranker (L2, 0–4) · Cohere Rerank · bge-reranker-v2-m3 · RankGPT listwise · MMR λ · query routing.**

## 2. Architecture flow — the retrieval stages

```
QUERY (online)
 Question ─► Route / rewrite ─┬─► BM25 (inverted index, analyzer) ─── top 50–1000 ─┐
  (intent, filters, lang)     └─► Vector ANN (HNSW, same embed model) ── top 50 ───┤
                                                                                  ▼
            FUSE  RRF: Σ 1/(k + rank)  or  α·norm(dense) + (1-α)·norm(sparse)  → top-N (~50)
                                                                                  ▼
            RERANK  cross-encoder / semantic ranker / LLM, scores (q, d) jointly   → top-N scored
                                                                                  ▼
            POST  score threshold → "no answer" · dedupe · MMR diversity · ACL trim → top 3–8
                                                                                  ▼
                                                                       LLM + citations
 Stage cost:  retrieve ~ms over millions │ fuse ~free │ rerank ~10s–100s ms over ~50 │ LLM s
```

## 3. Terminology

| Term | Meaning |
|---|---|
| Inverted index | term → postings list (doc IDs, term freq, positions); the BM25 data structure |
| Analyzer | char filters → tokenizer → token filters (lowercase, stemming/lemma, stop words, synonyms) |
| TF-IDF | term frequency × log(N / df); rare terms weigh more |
| BM25 | TF-IDF with **saturating TF** (k1) and **document-length normalisation** (b) |
| Sparse vector | Vocabulary-sized vector, mostly zeros (BM25 weights or learned, e.g. SPLADE) |
| Score fusion | Merge ranked lists from heterogeneous retrievers into one ranking |
| RRF | Reciprocal Rank Fusion: rank-only fusion, score = Σ 1/(k + rank) |
| Convex combination | α·s_dense + (1−α)·s_sparse after normalisation (a.k.a. linear / weighted) |
| Bi-encoder | Query and doc embedded **separately**; similarity by dot/cosine → indexable |
| Cross-encoder | Query **and** doc fed **together** through one transformer → relevance score; not indexable |
| Late interaction | ColBERT: per-token vectors; score = Σ over query tokens of max sim to doc tokens (MaxSim) |
| MMR | Maximal Marginal Relevance: trade relevance vs. redundancy when selecting top-k |
| Reranker score | Calibrated-ish relevance (Azure semantic ranker 0–4; Cohere 0–1) — comparable across queries, unlike BM25 |

## 4. Taxonomy — fusion methods and rerankers

**BM25:** score(q,d) = Σ_t IDF(t) · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl)). **k1** (≈1.2) = TF saturation; **b** (0.75) = length normalisation (0 = off, 1 = full). IDF(t) = ln(1 + (N − df + 0.5)/(df + 0.5)) (Lucene form).

| Fusion | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| **RRF** | Σ_r 1/(k + rank_r(d)), k = 60 (Cormack 2009) | No score calibration; robust; zero tuning | Discards score margins; ties at rank level | **Default**; heterogeneous scorers |
| Weighted RRF | w_r / (k + rank) per retriever | Bias towards lexical or dense | Weights tuned on eval set | One retriever clearly stronger |
| Convex (min-max) | Min-max each list to [0,1], α·dense + (1−α)·sparse | Keeps score margins; often best when tuned | Outlier-sensitive; α per domain | Labelled eval data to tune α |
| Convex (z-score) | (s − μ)/σ per list, then weighted sum | Less outlier-sensitive than min-max | Assumes ~normal scores | Skewed BM25 scores |
| Relative score fusion | Weaviate: min-max per list then weighted (alpha) sum | Preserves relative gaps | Same as min-max | Weaviate default (≥ v1.24) |
| DBSF | Qdrant: normalise by mean ± 3σ, then sum | Distribution-aware, no params | Needs enough results | Qdrant, calibrated retrievers |

| Reranker class | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| Cross-encoder (Cohere, bge, Jina, Voyage, mxbai) | Joint (q, d) attention → score | **Highest accuracy / cost**; easy API | O(N) model passes per query; length cap | **Default 2nd stage**, N ≈ 20–100 |
| Semantic ranker (Azure) | Built-in multilingual cross-encoder over top 50 | Zero infra; captions + answers | 50-doc cap; tier + per-query cost | Already on Azure AI Search |
| Late interaction (ColBERT) | Pre-computed token vectors, MaxSim | Near cross-encoder quality, faster | Storage ×10–100 (token vectors) | Low-latency high-QPS rerank / retrieve |
| LLM pointwise | LLM scores each doc 0–10 / yes-no | Instructions, domain reasoning | Slow, costly, poorly calibrated | Low QPS, complex relevance |
| LLM listwise (RankGPT) | LLM permutes a window of docs, sliding window | Strong zero-shot ranking | Position bias, long prompts, latency | Offline / high-value queries |

#### Decision tree
```
Queries contain IDs / codes / jargon / names?  → hybrid (BM25 + vector) — almost always YES in enterprise
Can you label ~100+ queries?  ├─ NO  → RRF (k=60), equal weights
                             └─ YES → tune weighted RRF or convex α on NDCG@10; keep the winner
Top-5 precision still poor?  → add cross-encoder rerank on top 50 (semantic ranker if on Azure)
Latency budget < 100 ms?     → smaller / "fast" reranker, N ≤ 20, or ColBERT; cache by query
Need domain reasoning?       → LLM rerank on top 10–20 only (listwise), offline-evaluated
Duplicates / one doc floods? → dedupe by hash / parent_id + MMR (λ ≈ 0.5–0.7)
Weak top score?              → threshold on reranker score → "I don't know" / ask to clarify
```

## 5. Key configuration parameters

| Parameter | Typical starting point | Notes |
|---|---|---|
| BM25 `k1`, `b` | 1.2, 0.75 (Lucene / Azure defaults) | Lower b for docs where length ≈ content (e.g. chunks of equal size) |
| RRF `k` | 60 | Smaller k → top ranks dominate; OpenSearch / Elastic default 60 |
| Candidates per retriever | 50–200 (Azure `k` for vector; BM25 window) | Azure `maxTextRecallSize` default 1,000 |
| Fusion weight / α | 0.5 (equal) → tune | Azure vector `weight`; Weaviate `alpha` (1 = pure vector) |
| Rerank depth N | 20–100; Azure semantic ranker = top 50 | Recall@N caps final quality; cost ∝ N |
| Final top-k to LLM | 3–8 chunks | Fit context budget; more ≠ better |
| Reranker threshold | Tune on eval (e.g. Azure ≥ ~2 of 4) | Scores drift on model updates → re-tune |
| MMR λ | 0.5–0.7 | 1 = pure relevance, 0 = pure diversity |
| Max tokens per doc | Model-specific (bge-v2-m3 ~512–1024; Cohere v5 32k) | Truncation silently loses evidence |

## 6. Advantages vs. disadvantages (quick view)

| Approach | ✔ | ✘ |
|---|---|---|
| BM25 only | Exact match, explainable, cheap, no embeddings | Vocabulary mismatch, no paraphrase |
| Vector only | Semantics, paraphrase, multilingual | IDs, rare terms, negation; opaque scores |
| Hybrid + RRF | Best of both; robust default | Two indexes; little tuning headroom |
| + cross-encoder rerank | Large top-k precision gains | +latency, +cost per query, length limits |
| + LLM rerank | Instruction-aware, reasoning | Slowest, costliest, nondeterministic |

## 7. Trade-offs an architect must articulate

- **Rank vs. score fusion:** RRF is calibration-free and robust; convex combination keeps margins and can win when tuned — but needs labels and re-tuning after model changes.
- **Rerank depth N:** larger N raises recall for the reranker but latency/cost grow linearly; typical sweet spot "rerank 50 → keep 5".
- **Quality vs. latency:** cross-encoder adds roughly tens to hundreds of ms per query depending on N, doc length, model size, hardware.
- **Managed vs. self-hosted reranker:** API (Cohere, Voyage, semantic ranker) = no GPUs, data leaves boundary/per-call cost; OSS (bge, mxbai, Jina) = GPU ops, full control.
- **Precision vs. diversity:** MMR lowers redundancy but can drop the single best second passage.

!!! trap "Interview traps and misconceptions"
    - "RRF uses the scores" — **no**, only ranks; BM25 and cosine scores are on different scales.
    - "Rerankers improve recall" — they only **reorder** retrieved candidates; recall is fixed upstream.
    - Confusing RRF `k` (constant, 60) with vector `k` (nearest neighbours).
    - Thresholding on **RRF / BM25 scores** for "no answer" — not comparable across queries; use reranker scores.
    - "Cross-encoders can be used for first-stage retrieval" — not at scale: no precomputed doc vectors.
    - Assuming embeddings handle negation or exact codes — test with adversarial queries.

## 8. Common production challenges

| Symptom | Likely cause | Fix |
|---|---|---|
| Part-number queries return similar but wrong items | Vector-only or tokenizer splits codes | Hybrid; keyword analyzer / exact field; boost exact match |
| Hybrid worse than vector alone | Weak BM25 (bad analyzer, language) dragging fusion | Right language analyzer; weight dense higher; eval α |
| p95 latency jumps after adding rerank | N too large, long docs, cold GPU | N ≤ 50, truncate, "fast" model, batch, cache |
| Same doc 3× in top-5 | Overlapping chunks / duplicates | Dedupe by hash / `parent_id`, MMR |
| Confident answers to out-of-scope questions | No relevance floor | Reranker-score threshold → abstain |
| Quality changed overnight, no deploy | Managed reranker/model update shifted scores | Pin versions; regression eval; re-tune thresholds |

## 9. Best practices

1. **Default to hybrid + RRF** for enterprise text; it rarely loses to vector-only and fixes ID/acronym failures.
2. Tune the **lexical side first**: language analyzer, synonyms map (acronyms), exact-match fields for codes.
3. Rerank **top 50, keep 3–8**; measure NDCG@10 / MRR before vs. after, and p95 latency.
4. Use **reranker scores** for thresholds and "no answer"; re-calibrate per model version.
5. **Route queries**: ID lookups → keyword/filter; conceptual → hybrid + rerank; analytics → SQL.
6. Apply **security trimming and filters before** ranking (pre-filter), never after the LLM.

## 10. Common interviewer questions

<div class="cols2" markdown="1">

1. Why does vector-only search fail? Examples?
2. Explain BM25 — what do k1 and b do?
3. RRF vs. weighted score fusion — which and why?
4. Bi-encoder vs. cross-encoder vs. ColBERT?
5. How many docs do you rerank and keep? Why?
6. How do you decide "no answer"?
7. What is MMR and when do you use it?
8. LLM as a reranker — when is it worth it?

</div>

<div class="pb"></div>

<p class="meta"><b>Appendix — implementation reference.</b> Pages before this are the 5-minute scan. This appendix is for technical deep-dive rounds.</p>

## Appendix A — Frameworks, models and services

#### Where hybrid search is implemented (built-in)

| Platform | Hybrid mechanism | Fusion / knobs |
|---|---|---|
| Azure AI Search | `search` text + `vectorQueries` in one request | **RRF** (k = 60); per-vector-query `weight`; `maxTextRecallSize` (default 1,000, max 10,000); semantic ranker after RRF |
| OpenSearch | `hybrid` query + search pipeline | `normalization-processor` (min_max / l2 / z_score + arithmetic/geometric/harmonic mean, weights) or `score-ranker-processor` RRF (`rank_constant` 60) |
| Elasticsearch | Retrievers API | `rrf` retriever (`rank_constant` 60, `rank_window_size`); `linear` retriever (weights, `minmax` / `l2_norm`); `text_similarity_reranker` |
| Weaviate | `hybrid` query | `alpha` (0 = BM25, 1 = vector); `relativeScoreFusion` (default ≥ v1.24) or `rankedFusion` |
| Qdrant | Query API `prefetch` (sparse + dense) | `fusion`: `rrf` or `dbsf`; weighted RRF (≥ v1.17) |
| Pinecone | Sparse-dense vectors, `dotproduct` index | Client-side convex: scale dense by α, sparse by (1 − α) |
| Bedrock Knowledge Bases | `overrideSearchType: HYBRID` (vector store dependent) | `rerankingConfiguration` in Retrieve / RetrieveAndGenerate |

#### Reranker options

| Reranker | Type / access | Notes |
|---|---|---|
| Azure AI Search semantic ranker | Built-in, Microsoft cross-encoder (Bing-derived) | Top 50 from L1; `@search.rerankerScore` 0–4; captions, answers; used by Foundry IQ agentic retrieval |
| Cohere Rerank 5 (`rerank-v5.0-pro` / `-fast`) | API, Foundry, SageMaker | 32k tokens per (q, d) pair; Context Focus passages <span class="tag emerging">NEW</span> Oct 2026 |
| Cohere Rerank 4 (pro / fast), 3.5 | API; 3.5 on Bedrock | 3.5 deprecated on some platforms → replaced by 4-fast |
| BAAI `bge-reranker-v2-m3` | OSS (Apache-2.0), ~0.6B, multilingual | Self-host via sentence-transformers / FlagEmbedding / TEI |
| Jina `jina-reranker-v3` | API + weights, 0.6B (Qwen3), **listwise** | Multilingual; check licence for commercial use |
| Voyage `rerank-2.5` / `-lite` | API (also Foundry catalog) | 32k context; instruction-following |
| mixedbread `mxbai-rerank-*-v2` | OSS (base 0.5B, large 1.5B) | Self-host |
| Amazon Bedrock | `amazon.rerank-v1:0`, `cohere.rerank-v3-5:0` | Rerank API + KB rerankingConfiguration; region-specific |
| LLM-as-reranker | GPT / Claude / Llama prompts | Pointwise, pairwise, listwise (RankGPT sliding window) |

!!! verify "Verify before quoting (changing fast)"
    Checked by web search on 2026-12-05 (direct Microsoft/Cohere/Voyage doc pages were blocked from the build environment):

    - **Cohere Rerank 5** IDs and 32k context from Cohere changelog (21 Oct 2026); third-party parameter counts not confirmed. Rerank 3.5 → 4-fast auto-migration date (1 Aug 2026) seen on Pinecone docs only.
    - **Voyage**: `rerank-3` appears in Vercel's catalog but not confirmed in Voyage docs.
    - **Azure** vector `weight` was introduced in 2024-05-01-preview — confirm GA API version; semantic ranker pricing/tier per region.
    - **Weaviate** `alpha` default: docs say 0.5, Academy/forum say server default 0.75 — set it explicitly.
    - **Qdrant** RRF constant default (docs mention k = 2 in their formula vs. 60 in the paper) — check before quoting.
    - Bedrock rerank model regions differ by model; check the "Supported Regions and models for reranking" page.

## Appendix B — Implementation snippets <span class="tag learn">STRENGTHEN</span>

#### RRF from scratch (be able to write this live)
```python
from collections import defaultdict

def rrf(ranked_lists: list[list[str]], k: int = 60, weights: list[float] | None = None):
    """ranked_lists: each list is doc_ids, best first. Returns [(doc_id, score)] best first."""
    weights = weights or [1.0] * len(ranked_lists)
    scores = defaultdict(float)
    for w, lst in zip(weights, ranked_lists):
        for rank, doc_id in enumerate(lst, start=1):      # ranks are 1-based
            scores[doc_id] += w / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)

fused = rrf([bm25_ids, vector_ids])[:50]
```

#### Convex combination with min-max normalisation
```python
def minmax(d: dict[str, float]) -> dict[str, float]:
    lo, hi = min(d.values()), max(d.values())
    return {k: (v - lo) / (hi - lo) if hi > lo else 1.0 for k, v in d.items()}

def convex(dense: dict, sparse: dict, alpha: float = 0.5):
    dn, sn = minmax(dense), minmax(sparse)            # missing doc = 0 contribution
    ids = dn.keys() | sn.keys()
    return sorted(((i, alpha * dn.get(i, 0) + (1 - alpha) * sn.get(i, 0)) for i in ids),
                  key=lambda x: x[1], reverse=True)
```

#### MMR (Maximal Marginal Relevance) with NumPy
```python
import numpy as np

def mmr(q: np.ndarray, docs: np.ndarray, k: int = 5, lam: float = 0.7) -> list[int]:
    """q: (d,), docs: (n, d), both L2-normalised. Returns indices of selected docs."""
    rel = docs @ q                                    # sim(q, d_i)
    selected, candidates = [], list(range(len(docs)))
    while candidates and len(selected) < k:
        if selected:
            red = (docs[candidates] @ docs[selected].T).max(axis=1)   # max sim to selected
        else:
            red = np.zeros(len(candidates))
        score = lam * rel[candidates] - (1 - lam) * red
        best = candidates[int(np.argmax(score))]
        selected.append(best); candidates.remove(best)
    return selected
```

#### Cross-encoder rerank (sentence-transformers)
```python
from sentence_transformers import CrossEncoder

ce = CrossEncoder("BAAI/bge-reranker-v2-m3", max_length=512)   # GPU if available
pairs = [(query, d["text"]) for d in candidates]                 # ~50 fused candidates
scores = ce.predict(pairs, batch_size=32)
top = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)[:5]
# shortcut: ce.rank(query, [d["text"] for d in candidates], top_k=5)
```

#### Cohere Rerank (v2 client)
```python
import cohere

co = cohere.ClientV2()                                 # CO_API_KEY env var
resp = co.rerank(model="rerank-v5.0-fast", query=query,
                 documents=[d["text"] for d in candidates], top_n=5)
for r in resp.results:                                 # r.index → candidates[r.index]
    print(r.index, round(r.relevance_score, 3))
```

#### Azure AI Search — hybrid + semantic ranker (azure-search-documents)
```python
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizableTextQuery

client = SearchClient(endpoint, "chunks-idx", DefaultAzureCredential())
vq = VectorizableTextQuery(text=query, k_nearest_neighbors=50,
                           fields="text_vector", weight=1.5)   # weight: newer API versions
results = client.search(
    search_text=query,                       # BM25 leg
    vector_queries=[vq],                     # vector leg → fused by RRF
    query_type="semantic", semantic_configuration_name="default",
    filter="acl_groups/any(g: search.in(g, 'hr,all'))",
    select=["id", "title", "chunk"], top=50)
hits = [r for r in results if r["@search.reranker_score"] >= 2.0][:5]   # "no answer" floor
```

<div class="keep" markdown="1">

## Appendix C — Enterprise implementation example

**Scenario:** field-service assistant for 120k manuals, bulletins and parts catalogues; queries mix part numbers (`HX-2231-B`), error codes and natural language.

| Stage | Decision | Why |
|---|---|---|
| Lexical | `en.microsoft` analyzer on text; keyword analyzer on `part_no`, `error_code`; synonym map for acronyms | Codes matched exactly; "PRV" ↔ "pressure relief valve" |
| Dense | `text-embedding-3-large`, HNSW, k = 50 | Paraphrase and symptom descriptions |
| Route | Regex detects part/error code → keyword + filter path | Exact lookups skip vector + rerank (p95 < 150 ms) |
| Fuse | RRF; vector `weight` 1.0 after α sweep showed no gain from 1.5 | Kept calibration-free default |
| Rerank | Semantic ranker on top 50 → keep 5 | +NDCG@10 vs. RRF alone on 400-query golden set |
| Post | Reranker-score floor → "not found, contact support"; dedupe by `parent_id` | Fewer confident wrong answers |
| Evaluate | NDCG@10, MRR, recall@50, abstain precision; p95 latency per stage | Gate in CI before index or model changes |

</div>

**Sources** — [S1] Robertson & Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond" (2009) · [S2] Cormack, Clarke, Büttcher, "Reciprocal Rank Fusion outperforms Condorcet…" (SIGIR 2009) · [S3] Microsoft Learn: "Relevance scoring in hybrid search using RRF"; "Create a hybrid query"; "Semantic ranking in Azure AI Search" · [S4] OpenSearch docs: normalization processor; RRF score-ranker-processor · [S5] Elastic docs: RRF retriever; linear retriever · [S6] Weaviate docs: hybrid search; "Hybrid search fusion algorithms" blog · [S7] Qdrant docs: Hybrid and multi-stage queries · [S8] Pinecone docs: query sparse-dense vectors · [S9] Cohere changelog: "Announcing Cohere's Rerank 5 models" (Oct 2026) · [S10] AWS docs: Supported Regions and models for reranking; KnowledgeBaseVectorSearchConfiguration · [S11] Khattab & Zaharia, "ColBERT" (SIGIR 2020) · [S12] Sun et al., "Is ChatGPT Good at Search? (RankGPT)" (EMNLP 2023) · [S13] Carbonell & Goldstein, "The Use of MMR…" (SIGIR 1998) · [S14] Model pages: BAAI bge-reranker-v2-m3; Jina reranker v3; Voyage rerank-2.5; mixedbread mxbai-rerank-v2.
