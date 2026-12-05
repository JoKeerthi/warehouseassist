---
topic: 07 · Hybrid Search & Reranking
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Hybrid Search & Reranking — Flashcards

Print duplex, **flip on long edge**, 100% scale. Odd pages = questions, even pages = answers. Cut on dashed lines.
Categories: Fundamentals · Implementation · Architecture · Production · Advanced · Traps.

## Fundamentals

### Card 01 · Fundamentals
**Q:** What is an inverted index and what does BM25 need from it?
**Recall:** Term → postings

**Answer:** A map from each analysed term to a postings list of documents containing it, with term frequency (and positions). BM25 also needs document frequency per term, each document's length and the average document length.
**Key terms:** postings list, df, tf, avgdl, analyzer
**Example:** "valve" → [doc7 tf=3, doc42 tf=1, …]; query terms intersect/union postings.
**Trade-off:** Exact-token matching is fast and explainable but blind to synonyms and paraphrase.
**Follow-up:** What does the analyzer do before indexing?

### Card 02 · Fundamentals
**Q:** Write the BM25 formula and explain k1 and b.
**Recall:** Saturation · length normalisation

**Answer:** score = Σ_t IDF(t) · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl)). **k1** controls how fast term-frequency gains saturate (≈1.2). **b** controls document-length normalisation: 0 = none, 1 = full (0.75 default).
**Key terms:** IDF, TF saturation, avgdl, Lucene defaults
**Example:** 10 mentions of "pump" score only modestly more than 3; long docs are penalised.
**Trade-off:** Defaults work broadly; tune only with an eval set.
**Follow-up:** How is BM25 better than raw TF-IDF? (saturation + length norm)

### Card 03 · Fundamentals
**Q:** What does an analyzer do, and why does it matter for hybrid search?
**Recall:** Char filter · tokenizer · token filters

**Answer:** It turns text into index terms: character filters, a tokenizer, then token filters (lowercase, stemming or lemmatisation, stop words, synonyms). Query and index must use compatible analyzers. A bad analyzer makes the BM25 leg weak and drags fusion down.
**Techniques:** language analyzers (`en.microsoft`, `en.lucene`), keyword analyzer for codes, synonym maps for acronyms
**Example:** Standard tokenizer splits `HX-2231-B` into pieces → keyword analyzer keeps it whole.
**Follow-up:** Stemming vs. lemmatisation?

### Card 04 · Fundamentals
**Q:** Why does vector-only search fail in enterprise RAG? Give five cases.
**Recall:** IDs · acronyms · rare terms · negation · names

**Answer:** Embeddings capture meaning, not exact tokens. They fail on (1) exact IDs, SKUs and error codes, (2) acronyms and internal jargon, (3) rare or new terms, (4) negation and exclusions, (5) people and product names. Close strings get close vectors, so `ERR-4012` retrieves `ERR-4021`.
**Techniques:** hybrid BM25 + vector, exact-match fields, filters, query routing
**Trade-off:** BM25 alone fails on paraphrase; hybrid covers both.
**Follow-up:** How would you prove it? (adversarial query set)

### Card 05 · Fundamentals
**Q:** Bi-encoder vs. cross-encoder — what is the difference?
**Recall:** Separate vs. joint encoding

**Answer:** A bi-encoder embeds query and document separately; document vectors are precomputed, so retrieval is an ANN lookup over millions. A cross-encoder feeds query and document together so every token attends to every other, giving a more accurate score — but it needs one model pass per pair at query time.
**Key terms:** two-tower, joint attention, precomputable, retrieve-then-rerank
**Trade-off:** Bi = scalable recall; cross = precise but O(N) per query → only for top 20–100.
**Follow-up:** Where does ColBERT sit?

## Technical implementation

### Card 06 · Implementation
**Q:** Write the RRF formula. What is k and why 60?
**Recall:** Ranks only

**Answer:** RRF(d) = Σ_r 1/(k + rank_r(d)), summing over retrievers with ranks starting at 1. The constant k damps the dominance of top ranks; k = 60 came from Cormack et al. (2009) and is the default in Azure AI Search, OpenSearch and Elasticsearch.
**Key terms:** rank fusion, calibration-free, `rank_constant`
**Example:** Doc ranked 1 in BM25 and 3 in vector: 1/61 + 1/63 ≈ 0.0323.
**Trade-off:** Robust and tuning-free, but discards how much better one result scored.
**Follow-up:** How is this k different from vector `k`?

### Card 07 · Implementation
**Q:** How does weighted / convex score fusion work, and how do you normalise?
**Recall:** α · min-max · z-score

**Answer:** Normalise each retriever's scores to a common scale, then combine: α·dense + (1−α)·sparse. Min-max maps to [0,1] per query; z-score uses (s−μ)/σ and is less outlier-sensitive. Choose α by sweeping on a labelled set.
**Techniques:** OpenSearch `normalization-processor`, Elastic `linear` retriever, Weaviate relative score fusion, Pinecone α scaling
**Trade-off:** Keeps score margins and can beat RRF, but needs labels and re-tuning when models change.
**Follow-up:** Why can min-max mislead? (one outlier squashes the rest)

### Card 08 · Implementation
**Q:** How do you run hybrid + semantic ranking in Azure AI Search?
**Recall:** One request, three stages

**Answer:** Send `search` text and `vectorQueries` in one request; results are fused by RRF. Add `queryType: semantic` with a semantic configuration; the semantic ranker rescores the top 50 into `@search.rerankerScore` (0–4), plus optional captions and answers.
**Key terms:** `weight` per vector query, `maxTextRecallSize` (default 1,000), `k`, `top`
**Example:** `vectorQueries: [{kind: "text", text: q, k: 50, fields: "text_vector"}]`
**Trade-off:** Zero infra, but a 50-doc cap and Basic-or-higher tier.
**Follow-up:** Which score do you threshold on?

### Card 09 · Implementation
**Q:** Implement MMR — formula and λ.
**Recall:** Relevance minus redundancy

**Answer:** Greedily pick argmax over candidates of λ·sim(q,d) − (1−λ)·max_{s∈S} sim(d,s), where S is already selected. λ = 1 is pure relevance; λ = 0 pure diversity; 0.5–0.7 is a common start.
**Key terms:** Carbonell & Goldstein 1998, greedy selection, cosine on normalised embeddings
**Example:** LangChain `search_type="mmr"` with `fetch_k=20, k=5, lambda_mult=0.5`.
**Trade-off:** Fewer near-duplicates, but may drop a second highly relevant passage.
**Follow-up:** MMR vs. dedupe by `parent_id`?

### Card 10 · Implementation
**Q:** How do you call a cross-encoder reranker in Python, self-hosted and via API?
**Recall:** CrossEncoder · co.rerank

**Answer:** Self-hosted: `CrossEncoder("BAAI/bge-reranker-v2-m3").predict([(q, d) ...])`, sort by score, keep top k. API: `cohere.ClientV2().rerank(model=..., query=q, documents=docs, top_n=5)` returns `index` + `relevance_score`.
**Techniques:** batching, `max_length` truncation, GPU, TEI serving
**Trade-off:** Self-host = GPU ops and data stays in your boundary; API = per-call cost, data egress, versions change.
**Follow-up:** How do you map results back? (`index` into input list)

## Architecture

### Card 11 · Architecture
**Q:** Name the retrieval stages of a production retrieval pipeline.
**Recall:** Retrieve → fuse → rerank → post-process

**Answer:** (1) Route/rewrite query and apply filters/ACL. (2) Retrieve in parallel: BM25 + vector ANN, 50–1,000 each. (3) Fuse (RRF or convex) → top ~50. (4) Rerank with cross-encoder or semantic ranker. (5) Threshold, dedupe, MMR → top 3–8 to the LLM.
**Key terms:** recall stage (L1), precision stage (L2), funnel
**Trade-off:** Each stage costs latency; skip stages via routing for simple lookups.
**Follow-up:** Which stage sets the quality ceiling? (retrieval recall)

### Card 12 · Architecture
**Q:** Where is hybrid search built in across platforms?
**Recall:** Azure · OpenSearch · Elastic · Weaviate · Qdrant · Pinecone

**Answer:** Azure AI Search: text + vector in one request, RRF, vector `weight`. OpenSearch: `hybrid` query + normalization or RRF processor. Elasticsearch: `rrf` / `linear` retrievers. Weaviate: `alpha` + relative score fusion. Qdrant: Query API `prefetch` + `rrf`/`dbsf`. Pinecone: sparse-dense dotproduct index with client-side α. Bedrock KB: `HYBRID` search type.
**Trade-off:** Built-in fusion is simpler; custom fusion in the app gives full control.
**Follow-up:** Which ones support score-based fusion?

### Card 13 · Architecture
**Q:** How does query routing fit into hybrid retrieval?
**Recall:** Intent → path

**Answer:** Classify the query and send it to the cheapest path that can answer: exact IDs → keyword/filter lookup; conceptual questions → hybrid + rerank; aggregates → SQL / structured store; out-of-scope → refuse. Routers can be rules, a small classifier or an LLM.
**Techniques:** regex for codes, semantic router (embedding similarity to route exemplars), LLM function call
**Example:** `HX-2231-B price` → catalogue lookup, no reranker, p95 < 150 ms.
**Trade-off:** Mis-routing loses answers; keep hybrid as fallback.
**Follow-up:** How do you evaluate a router?

### Card 14 · Architecture
**Q:** Which reranker would you pick — managed or open-source?
**Recall:** Data boundary · latency · ops

**Answer:** On Azure AI Search, start with the built-in semantic ranker. Need cross-platform or longer docs → Cohere Rerank (API, Foundry, Bedrock) or Voyage. Data must stay in your VNet / low cost at scale → self-host bge-reranker-v2-m3, mxbai or Jina on GPU.
**Key terms:** Rerank 5 pro/fast, `amazon.rerank-v1:0`, `cohere.rerank-v3-5:0`
**Trade-off:** Managed = no ops, per-query fees, opaque updates; OSS = control, GPU cost and MLOps.
**Follow-up:** How would you benchmark them? (NDCG@10 on your golden set + p95)

## Production engineering

### Card 15 · Production
**Q:** What is your latency and cost budget for reranking?
**Recall:** Rerank 50 → keep 5

**Answer:** Cost and latency scale with N × doc length. Typical: rerank 20–100 fused candidates, keep 3–8. Measure p95 per stage; cap doc tokens; batch on GPU; use "fast" model tiers; cache by normalised query.
**Example:** Rerank 50 × 512-token chunks; if p95 exceeds budget, drop to N = 25 and check NDCG@10 loss.
**Trade-off:** Smaller N saves latency but caps recall reaching the reranker.
**Follow-up:** How do you find the right N? (plot NDCG@10 vs. N vs. p95)

### Card 16 · Production
**Q:** How do you detect "no answer" in retrieval?
**Recall:** Reranker score floor

**Answer:** Threshold on a calibrated-ish reranker score (Azure 0–4, Cohere 0–1), not on BM25, cosine or RRF scores, which are not comparable across queries. Tune the threshold on in-scope and out-of-scope eval queries; below it, abstain or ask a clarifying question.
**Key terms:** abstention, answerability, out-of-scope set, precision/recall of abstain
**Trade-off:** High floor = fewer hallucinations, more "I don't know".
**Follow-up:** What breaks thresholds? (model version updates → re-tune)

### Card 17 · Production
**Q:** Hybrid search scored worse than vector-only. What do you check?
**Recall:** Weak BM25 leg

**Answer:** The lexical leg is probably weak: wrong language analyzer, no stemming, boilerplate text, or queries that are purely conceptual. Check BM25 alone on the eval set, fix analyzers, then weight the vector leg higher or tune α. Also check that BM25 indexes the same chunks as the vectors.
**Techniques:** per-leg recall@50, weighted RRF, analyzer test API
**Trade-off:** Down-weighting BM25 can re-break ID queries — evaluate by query segment.
**Follow-up:** How do you segment the eval set?

### Card 18 · Production
**Q:** How do you deduplicate retrieved results?
**Recall:** Hash · parent · near-dup

**Answer:** Exact duplicates by content hash; same-source chunks by collapsing on `parent_id` or doc ID; near-duplicates by embedding similarity (> ~0.95) or MinHash; then MMR for remaining redundancy. Dedupe at ingest where possible.
**Example:** Same policy in SharePoint and Blob → keep newest version by `effective_date`.
**Trade-off:** Aggressive dedupe can drop versions users need to compare.
**Follow-up:** Ingest-time vs. query-time dedupe?

### Card 19 · Production
**Q:** How do you evaluate a reranker?
**Recall:** NDCG@k · MRR · recall@N

**Answer:** On a labelled query set, compare before vs. after reranking: NDCG@10 (graded, position-discounted), MRR (rank of first relevant), Hit/Recall@k for the final k; recall@N of the candidate set shows the ceiling. Also end-to-end faithfulness and p95 latency.
**Key terms:** graded relevance, golden set, LLM-judged labels
**Trade-off:** Offline metrics may not reflect user satisfaction → add online A/B.
**Follow-up:** Formula for NDCG? (topic 13)

## Advanced concepts

### Card 20 · Advanced
**Q:** What is ColBERT late interaction?
**Recall:** Token vectors · MaxSim

**Answer:** Documents are stored as per-token embeddings. Score = Σ over query tokens of the max similarity to any document token (MaxSim). It keeps token-level interaction like a cross-encoder while document vectors stay precomputed.
**Key terms:** ColBERTv2 residual compression, PLAID, multi-vector
**Trade-off:** Near cross-encoder quality at lower latency, but storage grows with tokens.
**Follow-up:** Can ColBERT be a first-stage retriever? (yes, with PLAID-style indexes)

### Card 21 · Advanced
**Q:** How do LLMs act as rerankers?
**Recall:** Pointwise · pairwise · listwise

**Answer:** Pointwise: score each doc independently (yes/no or 0–10). Pairwise: compare two docs. Listwise: give the LLM a window of docs and ask for a permutation; RankGPT slides a window from the bottom up to rerank top-100.
**Key terms:** RankGPT, sliding window, position bias, distilled listwise rerankers
**Trade-off:** Instruction-aware and strong zero-shot, but slow, costly, nondeterministic.
**Follow-up:** When is it worth it? (low QPS, complex relevance, top 10–20 only)

### Card 22 · Advanced
**Q:** What are learned sparse vectors (SPLADE) and how do they relate to hybrid?
**Recall:** Expansion terms in an inverted index

**Answer:** A transformer predicts weights for vocabulary terms, including expansion terms not in the text, giving a sparse vector usable in an inverted index. It adds vocabulary-mismatch robustness to lexical search while keeping exact matching.
**Key terms:** SPLADE, term expansion, sparse-dense, BGE-M3 sparse output
**Trade-off:** Better than BM25 in many benchmarks, but needs a model at ingest and query time.
**Follow-up:** Which vector DBs store sparse vectors natively?

## Interview traps and follow-ups

### Card 23 · Traps
**Q:** "Our reranker will fix our poor retrieval recall." Agree?
**Recall:** Reorder ≠ retrieve

**Answer:** No. A reranker only reorders the candidates it receives. If the relevant chunk is not in the top N, no reranker recovers it. Fix recall first: chunking, hybrid search, query rewriting, larger N.
**Techniques:** measure recall@50 before reranking; precision@5 after
**Trade-off:** Raising N helps recall reach the reranker but costs latency.
**Follow-up:** Which metric isolates retrieval from reranking?

### Card 24 · Traps
**Q:** "RRF combines BM25 and cosine scores." What is wrong?
**Recall:** Ranks, not scores

**Answer:** RRF ignores raw scores and uses only rank positions, which is exactly why it works without normalising incompatible scales. Also, RRF's k (constant, 60) is not the vector query's k (number of neighbours).
**Example:** Azure: vector `k: 50` sets candidates; RRF constant is fixed internally.
**Trade-off:** Rank-only loses score margins; score fusion keeps them but needs normalisation.
**Follow-up:** Can you threshold on RRF scores? (no — not comparable across queries)

### Card 25 · Traps
**Q:** Why can't you use a cross-encoder as the first-stage retriever?
**Recall:** No precomputed vectors

**Answer:** It must run the model on every (query, document) pair at query time. Over a million chunks, that is a million transformer passes per query — impossible at interactive latency. Use bi-encoder and BM25 for recall, then a cross-encoder on the top 20–100.
**Key terms:** retrieve-then-rerank, cascade, O(N) inference
**Trade-off:** Cascade gives most of the cross-encoder's accuracy at a fraction of the cost.
**Follow-up:** What is the middle ground? (ColBERT late interaction)
