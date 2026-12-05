---
topic: 07 · Hybrid Search & Reranking
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Hybrid Search & Reranking — Interview Answer Playbook

Each question has three levels: **L1** (30 s) answers the question; **L2** (2 min) adds implementation and trade-offs; **L3** is for Principal-level follow-ups.
Speak L1 first, and go deeper only when the interviewer asks.

## Q1. "Why would you use hybrid search instead of pure vector search?"

!!! keywords "Keyword checklist before you speak"
    IDs / codes / acronyms / rare terms / negation → BM25 exact match → vector paraphrase → RRF (k = 60) → complementary failure modes → evaluate per query segment → recall@50, NDCG@10.

!!! l1 "Level 1 — 30-second answer"
    Vector search is good at meaning but poor at exact tokens: part numbers, error codes, acronyms, names and rare terms, and it largely ignores negation. BM25 is the opposite — exact and explainable, but blind to paraphrase. Their failure modes are complementary, so I run both in parallel and fuse with Reciprocal Rank Fusion. In enterprise corpora hybrid rarely loses to vector-only, and I confirm that on a golden set segmented by query type.

!!! l2 "Level 2 — 2-minute answer"
    **1. Show the failure.** Build an adversarial slice: ID lookups, acronyms, product names, "X without Y" queries. Vector-only typically retrieves near-miss codes (`ERR-4012` vs. `ERR-4021`).

    **2. Lexical leg.** BM25 over the same chunks, with the right language analyzer, synonym map for acronyms and a keyword-analyzed field for codes.

    **3. Dense leg.** Same embedding model for documents and queries, HNSW, k ≈ 50.

    **4. Fuse.** RRF: score = Σ 1/(60 + rank). It needs no score calibration, so BM25 and cosine scales don't matter. In Azure AI Search this is built in when a request has both `search` and `vectorQueries`.

    **5. Measure by segment.** Recall@50 and NDCG@10 for each slice: hybrid should win on IDs and tie or win on conceptual queries. If it loses, the BM25 leg is usually misconfigured.

    **Trade-off to state:** two indexes and slightly more latency, in exchange for robustness across query types.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Isn't a better embedding model enough?"** Better models narrow the gap on paraphrase, but exact-token matching is a different problem — an embedding of a 9-character code carries little discriminative signal. Learned sparse models (SPLADE, BGE-M3 sparse) are another way to add lexical signal.

    **"When would you not use hybrid?"** Purely conceptual, multilingual queries over short texts where BM25 adds noise, or images and audio. I'd still test it — the eval decides.

    **"How does chunking interact?"** BM25 benefits from chunks that keep headings and exact terms together; length normalisation (b) matters less when chunks are equal-sized.

#### Architecture sketch (draw this on the whiteboard)
```
query ─┬─► BM25 (analyzer, synonyms, keyword fields) ─ top 50 ─┐
       └─► embed ─► HNSW ANN ───────────────────────── top 50 ─┴─► RRF (k=60) ─► rerank ─► LLM
```

## Q2. "Explain BM25. What do k1 and b do?"

!!! keywords "Keyword checklist before you speak"
    Inverted index → TF × IDF → TF saturation (k1 ≈ 1.2) → length normalisation (b = 0.75) → avgdl → analyzer → Lucene defaults.

!!! l1 "Level 1 — 30-second answer"
    BM25 is a probabilistic ranking function over an inverted index. For each query term it multiplies an IDF weight — rare terms count more — by a term-frequency component that saturates, so the tenth mention adds little. k1 controls that saturation, around 1.2. b controls document-length normalisation, 0.75 by default, so long documents don't win just by repeating words.

!!! l2 "Level 2 — 2-minute answer"
    **1. Formula.** score(q,d) = Σ_t IDF(t) · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl)).

    **2. IDF.** ln(1 + (N − df + 0.5)/(df + 0.5)) in Lucene — rare terms dominate.

    **3. k1.** Higher k1 → TF keeps adding score for longer; k1 = 0 → binary presence.

    **4. b.** b = 1 full length normalisation; b = 0 none. Lower b for corpora where length tracks content richness.

    **5. Analysis matters more than parameters.** Stemming, stop words, synonyms and the tokenizer decide what a "term" is. Azure AI Search, Elasticsearch and OpenSearch default to BM25 with k1 = 1.2, b = 0.75.

    **Trade-off to state:** BM25 is cheap, explainable and exact, but cannot match synonyms it was not given.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How is it different from TF-IDF?"** TF-IDF grows linearly with term frequency and has no principled length normalisation; BM25 saturates TF and normalises by length relative to the average.

    **"Why are BM25 scores not comparable across queries?"** They are unbounded sums that depend on the number of query terms, IDF of those terms and corpus statistics — so they can't be thresholded and must be rank-fused or normalised before combining with cosine.

    **"What would you tune first?"** The analyzer and synonym map, then field boosts / scoring profiles, and only then k1 and b against NDCG on a labelled set.

## Q3. "RRF or weighted score fusion — which do you use and why?"

!!! keywords "Keyword checklist before you speak"
    Rank vs. score → RRF Σ 1/(k + rank), k = 60 → no calibration → convex α · min-max / z-score → score margins → labelled data → re-tune on model change → DBSF / relative score fusion.

!!! l1 "Level 1 — 30-second answer"
    I default to Reciprocal Rank Fusion: it uses only ranks, so it needs no normalisation of BM25 and cosine scores and has nothing to tune. If I have a labelled evaluation set, I test a convex combination — min-max or z-score normalised, then alpha-weighted — because it keeps score margins and can beat RRF. I keep whichever wins on NDCG@10, and re-check after any model change.

!!! l2 "Level 2 — 2-minute answer"
    **1. RRF.** Σ_r 1/(k + rank_r(d)), k = 60 (Cormack 2009). Each list contributes at most ~1/k. Weighted RRF multiplies each term by a per-retriever weight (Azure vector `weight`, Qdrant weighted RRF).

    **2. Convex combination.** Normalise per query, then α·dense + (1−α)·sparse. Min-max is simple but outlier-sensitive; z-score is more robust; Qdrant's DBSF uses mean ± 3σ; Weaviate's relative score fusion is min-max based.

    **3. Choosing.** No labels or frequently changing models → RRF. Labelled data, stable models, and evidence that score gaps matter → tune α.

    **4. Platform support.** Azure AI Search: RRF only (plus weights). OpenSearch: normalization processor or RRF processor. Elasticsearch: `rrf` or `linear` retriever. Weaviate: `alpha`. Pinecone: client-side α.

    **Trade-off to state:** RRF = robust, zero tuning, loses margins; score fusion = more headroom, more maintenance.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"What does changing k do?"** Small k (e.g. 1–10) makes the top ranks dominate; large k flattens contributions so documents present in both lists win. 60 is a well-tested middle ground.

    **"Why can min-max hurt?"** With one very high outlier, every other score collapses near zero; when a retriever returns few hits, min-max stretches weak scores to 1.

    **"Does a reranker make fusion choice irrelevant?"** Partly — the reranker reorders the fused top-N, so fusion matters mainly for which documents make it into that window (recall@N).

## Q4. "Why are cross-encoders more accurate than bi-encoders, and where does ColBERT fit?"

!!! keywords "Keyword checklist before you speak"
    Bi-encoder → separate embeddings → precomputed → ANN · cross-encoder → joint attention over (q, d) → O(N) passes · late interaction → token vectors → MaxSim → storage.

!!! l1 "Level 1 — 30-second answer"
    A bi-encoder compresses each document into one vector before it ever sees the query, so it can only compare summaries. A cross-encoder reads query and document together, letting every query token attend to every document token, which captures exact interactions like negation and constraints — but it must run once per pair at query time. So I use bi-encoders and BM25 for recall and a cross-encoder on the top 50. ColBERT sits in between: token-level vectors, precomputed, scored with MaxSim.

!!! l2 "Level 2 — 2-minute answer"
    **1. Bi-encoder.** E(q)·E(d); document side indexed offline; millisecond ANN over millions.

    **2. Cross-encoder.** f([q; d]) → score; full attention; no index; cost ∝ N × length.

    **3. Late interaction.** ColBERT stores one vector per document token; score = Σ_q max_d sim. ColBERTv2/PLAID compress and index token vectors.

    **4. Cascade.** Retrieve 50–1,000 with BM25 + bi-encoder, fuse, cross-encode top 20–100, keep 3–8.

    **5. Options.** Azure semantic ranker (built in), Cohere Rerank, bge-reranker-v2-m3, Jina, Voyage, mxbai.

    **Trade-off to state:** accuracy per query vs. latency and GPU cost; cascade gets most of the gain for a fraction of the cost.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you distil a cross-encoder into a bi-encoder?"** Yes — cross-encoder scores are commonly used as soft labels to train bi-encoders (knowledge distillation), narrowing but not closing the gap.

    **"What about long documents?"** Cross-encoders have length limits (often 512–1,024 tokens for OSS models, longer for some APIs); text beyond it is truncated. Rerank chunks, not whole documents, or use a long-context reranker.

    **"Why is a cross-encoder score better for thresholds?"** It is a direct relevance estimate for the pair, more comparable across queries than cosine or BM25 — though still model-specific.

#### Architecture sketch (draw this on the whiteboard)
```
Bi-encoder:   q → Enc → v_q ─┐                  Cross-encoder:  [CLS] q [SEP] d → Enc → score
              d → Enc → v_d ─┴─ cos(v_q, v_d)    ColBERT:  Σ_i max_j  q_i · d_j  (token vectors)
```

## Q5. "Design the reranking stage: which reranker, how many documents, what latency?"

!!! keywords "Keyword checklist before you speak"
    Rerank top-N (20–100) → keep 3–8 → p95 budget → doc token cap → managed vs. OSS → data boundary → NDCG@10 vs. N curve → cache → version pinning.

!!! l1 "Level 1 — 30-second answer"
    I rerank the top 50 fused candidates and keep about five. On Azure AI Search I start with the built-in semantic ranker, which takes exactly the top 50. Elsewhere I compare a managed reranker like Cohere Rerank against an open model like bge-reranker-v2-m3 on our golden set, choosing on NDCG@10 at an agreed p95 latency, cost per thousand queries and data-residency requirements.

!!! l2 "Level 2 — 2-minute answer"
    **1. Budget.** Agree an end-to-end p95 and allocate per stage; reranking typically gets tens to a few hundred ms.

    **2. Pick N.** Plot NDCG@10 and p95 against N = 10, 25, 50, 100; choose the knee. Recall@N tells you the ceiling.

    **3. Pick the model.** Built-in (semantic ranker), API (Cohere Rerank 5 pro/fast, Voyage rerank-2.5), cloud catalogue (Bedrock `cohere.rerank-v3-5:0`, `amazon.rerank-v1:0`), or self-hosted (bge-reranker-v2-m3, mxbai, Jina) on GPU.

    **4. Control length.** Rerank chunks; cap tokens per doc; put the most informative fields first (title, heading path).

    **5. Optimise.** Batch on GPU, "fast" tiers, cache by normalised query, skip rerank for routed exact lookups.

    **6. Operate.** Pin model versions, regression-test on upgrades, re-tune thresholds.

    **Trade-off to state:** managed = no GPUs but per-call cost and data leaves the boundary; OSS = control and fixed cost but MLOps.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"When would you use an LLM as reranker?"** Low QPS, complex relevance needing instructions or reasoning (legal, clinical), only on the top 10–20. Listwise (RankGPT-style sliding window) is strongest; watch position bias, cost and nondeterminism.

    **"Semantic ranker vs. Cohere on Azure?"** Semantic ranker is zero-infra and integrated with captions/answers and agentic retrieval; Cohere (via Foundry) offers longer context per doc and cross-platform portability. Benchmark both on your data.

    **"How do you prove the reranker is worth it?"** A/B the pipeline with and without it: NDCG@10, MRR, answer faithfulness, and cost/latency deltas.

#### Architecture sketch (draw this on the whiteboard)
```
fused top-50 ─► [router: exact ID? → skip] ─► reranker (GPU batch / API) ─► score ≥ τ ? ─► top-5
                                                   p95 budget ~100–300 ms     └─ no → abstain
```

## Q6. "How do you stop the system from answering when retrieval found nothing relevant?"

!!! keywords "Keyword checklist before you speak"
    Reranker score threshold → not BM25 / cosine / RRF → out-of-scope eval set → abstain or clarify → groundedness check → re-tune on model update.

!!! l1 "Level 1 — 30-second answer"
    I put a relevance floor on the reranker score — semantic ranker 0–4 or Cohere 0–1 — because BM25, cosine and RRF scores are not comparable across queries. I tune the floor on a mix of in-scope and out-of-scope questions; below it the assistant says it can't find the answer or asks a clarifying question. A groundedness check on the generated answer is a second line of defence.

!!! l2 "Level 2 — 2-minute answer"
    **1. Build an answerability set.** In-scope questions with known sources, plus out-of-scope and unanswerable ones.

    **2. Score distribution.** Plot top-1 reranker score for both classes; pick τ to hit a target abstain precision.

    **3. Policy.** No doc ≥ τ → abstain or clarify; few docs ≥ τ → answer with fewer chunks.

    **4. Prompt.** Instruct the LLM to answer only from context and say "not found" otherwise.

    **5. Post-check.** Groundedness / faithfulness evaluator on the answer.

    **6. Operate.** Scores shift on model updates — re-tune τ; monitor abstain rate.

    **Trade-off to state:** higher τ = fewer hallucinations but more false "I don't know".

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why not ask the LLM if the context is relevant?"** You can (LLM-as-judge per chunk), but it costs a call and is less calibrated; the reranker score is free once you rerank.

    **"What about MMR and dedupe here?"** Apply after thresholding: dedupe by `parent_id`, then MMR to diversify the surviving top-k.

## Q7. "What is MMR and when would you use it?"

!!! keywords "Keyword checklist before you speak"
    Maximal Marginal Relevance → λ·sim(q,d) − (1−λ)·max sim(d, selected) → greedy → λ 0.5–0.7 → near-duplicate chunks → overlap → dedupe → multi-aspect questions.

!!! l1 "Level 1 — 30-second answer"
    MMR selects results greedily, rewarding similarity to the query and penalising similarity to what is already selected, with lambda balancing the two. I use it when top-k fills with near-duplicate chunks — overlapping chunks or the same document in several places — or when a question has several aspects. I first dedupe exactly by hash or parent ID, then apply MMR with lambda around 0.5 to 0.7.

!!! l2 "Level 2 — 2-minute answer"
    **1. Formula.** argmax_{d∈R\S} [λ·sim(q,d) − (1−λ)·max_{s∈S} sim(d,s)].

    **2. Inputs.** Candidate embeddings (normalised); fetch_k (e.g. 20–50) → select k (5).

    **3. Placement.** After reranking: use the reranker score as the relevance term if available.

    **4. Tuning.** Sweep λ on the eval set; watch context recall vs. redundancy.

    **5. Built-in options.** LangChain `search_type="mmr"` (`lambda_mult`), LlamaIndex MMR mode.

    **Trade-off to state:** diversity can push out a second genuinely relevant passage.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"MMR vs. dedupe?"** Dedupe removes identical or same-parent items deterministically; MMR handles semantic redundancy softly. Use both, dedupe first.

    **"Complexity?"** O(k·n) similarity computations for k selections from n candidates — trivial at n ≈ 50.
