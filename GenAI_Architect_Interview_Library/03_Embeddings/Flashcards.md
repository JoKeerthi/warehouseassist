---
topic: 03 · Embeddings
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Embeddings — Flashcards

Print duplex, **flip on long edge**, 100% scale. Odd pages = questions, even pages = answers. Cut on dashed lines.
Categories: Fundamentals · Implementation · Architecture · Production · Advanced · Traps.

## Fundamentals

### Card 01 · Fundamentals
**Q:** What is an embedding, in one breath?
**Recall:** Fixed vector · similar = close

**Answer:** A fixed-length vector from a trained encoder, positioned so that semantically similar inputs are close under a similarity function. In RAG the embedding model defines what "similar" means for retrieval.
**Key terms:** vector space, bi-encoder, semantic similarity
**Example:** "annual leave" and "vacation days" → cosine high; "annual report" → lower.
**Trade-off:** Captures meaning well, exact tokens (IDs, codes) poorly.
**Follow-up:** So what do you pair dense retrieval with? (BM25 / sparse → hybrid)

### Card 02 · Fundamentals
**Q:** How does a piece of text become a single embedding vector?
**Recall:** Tokenize · encode · pool · normalise

**Answer:** Tokenizer splits text into subword IDs (WordPiece/BPE) up to the max length; a transformer encoder produces one contextual vector per token; pooling collapses them to one vector; the vector is usually L2-normalised.
**Key terms:** CLS pooling, mean pooling, last-token (EOS) pooling, max sequence length
**Example:** BERT-style BGE → CLS; sentence-transformers MiniLM → mean; Qwen3-Embedding → last token.
**Trade-off:** Single-vector pooling loses token detail → late interaction keeps it.
**Follow-up:** Why last-token for decoder LLMs? (causal attention: only the last token sees everything)

### Card 03 · Fundamentals
**Q:** How are embedding models trained?
**Recall:** Pairs · contrastive · negatives

**Answer:** Start from a pretrained LM, then contrastive training on (query, positive) pairs — often weakly supervised web pairs first, then curated labelled data. InfoNCE loss pulls the positive close and pushes negatives away; other items in the batch act as free in-batch negatives, plus mined hard negatives.
**Key terms:** InfoNCE, temperature τ, in-batch negatives, hard negatives, large batch
**Techniques:** `MultipleNegativesRankingLoss` (sentence-transformers)
**Trade-off:** Bigger batches = more negatives = better, but GPU memory.
**Follow-up:** What makes a good hard negative? (topically close, not relevant — beware false negatives)

### Card 04 · Fundamentals
**Q:** Write the InfoNCE loss and explain τ.
**Recall:** Softmax over 1 positive + N negatives

**Answer:** L = −log [ exp(s(q,d⁺)/τ) / Σⱼ exp(s(q,dⱼ)/τ) ], where s is cosine similarity and the sum covers the positive and all negatives. It is cross-entropy with the positive as the correct "class".
**Key terms:** temperature τ (e.g. 0.01–0.05), logits, contrastive
**Trade-off:** Low τ sharpens the distribution and focuses on hard negatives but can destabilise training; high τ is too lenient.
**Follow-up:** Where do negatives come from? (in-batch, BM25-mined, model-mined)

### Card 05 · Fundamentals
**Q:** Cosine, dot product, Euclidean — formulas and when they are equivalent.
**Recall:** Unit vectors make them one

**Answer:** dot = Σ aᵢbᵢ; cosine = a·b / (‖a‖‖b‖); L2 = √Σ(aᵢ−bᵢ)². For L2-normalised vectors, cosine = dot, and ‖a−b‖² = 2 − 2·cos, so all three give the same ranking.
**Key terms:** L2 normalisation, unit vector, magnitude
**Example:** OpenAI embeddings come unit-length → use dot (cheaper) or cosine, same result.
**Trade-off:** Unnormalised dot rewards magnitude (some models intend this — follow the model card).
**Follow-up:** Which metric for Azure AI Search with OpenAI vectors? (cosine)

### Card 06 · Fundamentals
**Q:** Symmetric vs. asymmetric retrieval?
**Recall:** Same shape vs. short→long

**Answer:** Symmetric: both sides are similar text (duplicate detection, STS, clustering). Asymmetric: a short query searches long passages (search, RAG). Asymmetric tasks need models trained for it and role-aware inputs: query prefix vs. document prefix.
**Key terms:** `query:` / `passage:`, `input_type`, `task_type`
**Example:** E5 RAG → `query:` on questions, `passage:` on chunks; E5 STS → `query:` on both.
**Trade-off:** Role prefixes help retrieval but add a pipeline rule you can get wrong.
**Follow-up:** What happens if you forget the prefix? (silent recall loss)

### Card 07 · Fundamentals
**Q:** Dense vs. sparse vs. learned sparse vs. multi-vector.
**Recall:** One vector · term weights · expansion · per-token

**Answer:** Dense: one d-dim vector, semantic. Sparse (BM25/TF-IDF): vocabulary-sized term weights, exact match. Learned sparse (SPLADE, BGE-M3 sparse): a transformer predicts term weights plus expansion terms. Multi-vector (ColBERT): one vector per token, scored by MaxSim.
**Key terms:** inverted index, vocabulary mismatch, late interaction
**Trade-off:** Accuracy and storage rise from sparse → dense → multi-vector.
**Follow-up:** Which one model gives all three? (BGE-M3)

## Technical implementation

### Card 08 · Implementation
**Q:** OpenAI / Azure OpenAI embedding models — dims and limits.
**Recall:** 1536 · 3072 · 8,191

**Answer:** text-embedding-3-small: 1536 dims; text-embedding-3-large: 3072 dims; both accept the `dimensions` parameter (MRL). ada-002: 1536 fixed, no `dimensions`, legacy. Max input ~8,191 tokens; tokenizer `cl100k_base`.
**Key terms:** Azure deployment name, Foundry, `dimensions`
**Example:** OpenAI reported 3-large shortened to 256 dims still beats ada-002 at 1536 on MTEB.
**Trade-off:** 3-large ≈ 6.5× price of 3-small per token (list $0.13 vs. $0.02 per 1M).
**Follow-up:** Azure retirement for ada-002 v2? (listed 2027-04-15 — verify)

### Card 09 · Implementation
**Q:** What does the OpenAI `dimensions` parameter actually do?
**Recall:** Server-side MRL truncation

**Answer:** It returns a shorter embedding by truncating the Matryoshka-trained vector and re-normalising it server-side. Only text-embedding-3 (and later) support it. Doing it yourself = take the first k dims, then L2-normalise.
**Key terms:** Matryoshka Representation Learning, truncation, re-normalisation
**Example:** `client.embeddings.create(model=..., input=..., dimensions=1024)`
**Trade-off:** Fewer dims = less RAM and faster ANN, small recall loss; measure it.
**Follow-up:** Can you truncate ada-002 vectors? (no — not MRL-trained)

### Card 10 · Implementation
**Q:** How do Cohere, Voyage, Gemini and E5 distinguish queries from documents?
**Recall:** input_type · task_type · prefixes

**Answer:** Cohere: `input_type` = `search_query` / `search_document` (also `classification`, `clustering`). Voyage: `input_type` = `query` / `document`. Gemini: `task_type` = `RETRIEVAL_QUERY` / `RETRIEVAL_DOCUMENT`. E5: text prefixes `query:` / `passage:`. Nomic: `search_query:` / `search_document:`. BGE: instruction on queries only.
**Key terms:** instruction-tuned embeddings, asymmetric encoding
**Trade-off:** Must be applied consistently at ingest and query time.
**Follow-up:** Qwen3-Embedding? (task instruction on the query side)

### Card 11 · Implementation
**Q:** Write cosine similarity for a query against a matrix of documents in NumPy.
**Recall:** Normalise, then matmul

**Answer:** Normalise rows, then one matrix product: `D = D / np.linalg.norm(D, axis=1, keepdims=True)`; `q = q / np.linalg.norm(q)`; `scores = D @ q`; `top = np.argsort(-scores)[:k]`.
**Key terms:** vectorisation, broadcasting, `argpartition` for big N
**Example:** 100k × 1024 float32 ≈ 400 MB; one matmul is milliseconds.
**Trade-off:** Exact brute force is perfect recall but O(N·d) — ANN (HNSW) above ~1M vectors.
**Follow-up:** Euclidean ranking on the same unit vectors? (identical order)

### Card 12 · Implementation
**Q:** Fine-tuning an embedding model with sentence-transformers — the recipe.
**Recall:** Pairs · MNRL · hard negatives · eval

**Answer:** Build (anchor, positive[, hard negative]) triples from logs, FAQs or LLM-generated questions per chunk. Train with `MultipleNegativesRankingLoss` (InfoNCE, in-batch negatives), optionally wrapped in `MatryoshkaLoss`. Evaluate with `InformationRetrievalEvaluator` (recall@k, NDCG) against the base model.
**Techniques:** `SentenceTransformerTrainer`, hard-negative mining, `CachedMNRL` for large batches
**Example:** 10k synthetic Q-chunk pairs on internal acronyms.
**Trade-off:** Own the training, hosting and full re-embed on every new version.
**Follow-up:** Risk of synthetic pairs? (leakage, easy questions → overfit)

### Card 13 · Implementation
**Q:** What are the main open-weight embedding families and their licences?
**Recall:** BGE · E5 · Qwen3 · Nomic · Jina

**Answer:** BGE (BAAI: bge-large-en-v1.5, BGE-M3) — MIT. E5 (intfloat: e5-large-v2, multilingual-e5-large) — MIT. Qwen3-Embedding 0.6B/4B/8B — Apache 2.0. Nomic embed v1.5 / v2-moe — Apache 2.0. Jina v3 / v5-text — CC BY-NC (commercial licence needed); Jina v4 — Qwen Research licence.
**Key terms:** open weights vs. open licence, self-hosting
**Trade-off:** Free weights ≠ free operations: GPUs, scaling, patching.
**Follow-up:** How would you serve them? (TEI, vLLM, Ollama, Foundry managed compute)

## Architecture

### Card 14 · Architecture
**Q:** Which embedding model would you choose for an Azure enterprise RAG?
**Recall:** Default · bake-off · constraints

**Answer:** Default to text-embedding-3-large (or -small for cost) in Microsoft Foundry: private networking, Entra ID, same tenant, integrated vectorization. Then run a bake-off on a golden set against 2–3 alternatives (Cohere v4 in Foundry, BGE-M3 self-hosted) on recall@10/NDCG@10, cost, latency, language coverage.
**Key terms:** Foundry Models, data residency, golden set
**Trade-off:** Native integration and ops simplicity vs. a possibly better third-party score.
**Follow-up:** Multilingual corpus with many images? (Cohere v4, Azure Vision multimodal)

### Card 15 · Architecture
**Q:** What does Bedrock offer for embeddings?
**Recall:** Titan V2 · Cohere · Nova MM

**Answer:** Amazon Titan Text Embeddings V2 (1024/512/256 dims, 8,192 tokens, `normalize` flag); Titan Multimodal Embeddings G1 (1024/384/256); Amazon Nova Multimodal Embeddings (3072/1024/384/256, MRL); Cohere Embed v3 and v4. Bedrock Knowledge Bases embed for you.
**Key terms:** `amazon.titan-embed-text-v2:0`, Knowledge Bases, OpenSearch Serverless
**Example:** AWS reports 512-dim Titan V2 keeps ~99% of 1024-dim accuracy.
**Trade-off:** Native integration vs. weaker leaderboard position than top APIs.
**Follow-up:** Azure equivalent? (Azure OpenAI in Foundry + AI Search vectorizer)

### Card 16 · Architecture
**Q:** Where should embedding happen — integrated vectorization or your own pipeline?
**Recall:** Skill + vectorizer vs. code

**Answer:** Azure AI Search integrated vectorization: the Azure OpenAI Embedding skill embeds chunks at indexing and a vectorizer embeds the query, guaranteeing the same model on both sides. A custom pipeline (Functions, Databricks) gives control over batching, retries, non-Azure models and caching.
**Key terms:** AzureOpenAIEmbedding skill, vectorizer, AML/Foundry catalog vectorizer, Custom Web API
**Trade-off:** Less code and guaranteed symmetry vs. less control over throughput and model choice.
**Follow-up:** How do you prevent query/index model mismatch in custom code? (store model id in index metadata, CI check)

### Card 17 · Architecture
**Q:** How do you handle images and visually rich PDFs?
**Recall:** Parse-to-text · multimodal · ColPali

**Answer:** Three options: (1) parse to text (layout model, figure captions via an LLM) and use text embeddings; (2) multimodal embeddings putting images and text in one space (Azure AI Vision 1024-dim, Cohere v4, Nova MM, Gemini Embedding 2); (3) ColPali-style page-image multi-vector retrieval without OCR.
**Key terms:** CLIP, contrastive image-text, verbalisation, patch embeddings
**Trade-off:** Text verbalisation is cheap and citable; multimodal/ColPali keep layout but cost storage.
**Follow-up:** Azure AI Search support? (Vision vectorize skill + vectorizer, multimodal skills)

### Card 18 · Architecture
**Q:** Why is hybrid retrieval the default even with a strong embedding model?
**Recall:** Dense misses exact tokens

**Answer:** Dense vectors blur identifiers, numbers, rare names and negation. BM25 or learned sparse catches exact matches. Fusing them (RRF) then reranking with a cross-encoder gives the best recall and precision in most enterprise evaluations.
**Key terms:** RRF, semantic ranker, cross-encoder, vocabulary mismatch
**Example:** "error E-4021 on pump PX-9" — dense returns generic pump errors; BM25 nails the code.
**Trade-off:** Two indexes and fusion tuning vs. far fewer exact-match failures.
**Follow-up:** One-model alternative? (BGE-M3 dense + sparse)

## Production engineering

### Card 19 · Production
**Q:** How do you migrate a large index to a new embedding model?
**Recall:** Re-embed all · blue-green · eval gate

**Answer:** Vectors from different models are incomparable, so re-embed every chunk from stored source text into a new index/field, evaluate on the golden set, shadow traffic, then switch an alias or app config; keep the old index for rollback.
**Key terms:** blue-green index, model version metadata, idempotent pipeline, batch API
**Example:** 12M chunks × 400 tokens = 4.8B tokens; at $0.13/1M ≈ $624 for 3-large.
**Trade-off:** Double storage during cut-over vs. zero downtime and safe rollback.
**Follow-up:** Can you avoid full re-embedding? (only with the same model family/space, e.g. Voyage 4 tiers)

### Card 20 · Production
**Q:** How big is a vector index and how do you shrink it?
**Recall:** N × d × bytes

**Answer:** Raw size = vectors × dims × bytes (float32 = 4). 10M × 3072 × 4 ≈ 123 GB, before HNSW graph overhead. Shrink with MRL truncation (3072→1024 = 3×), scalar int8 (4×), binary (32×), and oversample + rescore with full-precision vectors.
**Key terms:** scalar quantization, binary quantization, oversampling, rescoring, `truncationDimension`
**Example:** Azure AI Search: MRL truncation + binary quantization + rescoring.
**Trade-off:** Compression cuts RAM/cost but loses recall unless you rescore.
**Follow-up:** Why is binary viable at high dims? (more bits survive; ≥1024 dims recommended)

### Card 21 · Production
**Q:** Similarity scores are all 0.75–0.85. How do you set a relevance threshold?
**Recall:** Anisotropy · rank · rerank

**Answer:** Raw cosine scores are model-specific and compressed (anisotropy), so a fixed threshold is fragile. Use top-k by rank, then threshold on a calibrated reranker score; calibrate per model on labelled data. Re-calibrate whenever the model changes.
**Key terms:** anisotropy, score calibration, reranker score, `@search.rerankerScore`
**Example:** ada-002 cosines rarely fall below ~0.7 even for unrelated text.
**Trade-off:** Strict thresholds reduce hallucination context but cause "no answer" on valid questions.
**Follow-up:** How to detect "no relevant doc"? (reranker threshold + abstain prompt)

### Card 22 · Production
**Q:** Ingestion is slow and hits 429 errors. Fixes?
**Recall:** Batch · parallel · backoff · quota

**Answer:** Send many inputs per request (OpenAI allows up to 2,048), run parallel workers within TPM/RPM quota, retry 429/5xx with exponential backoff and jitter, dedupe by content hash to skip unchanged chunks, and use the Batch API or off-peak runs for bulk re-embeds.
**Key terms:** TPM, RPM, content hash, idempotency, Batch API, PTU
**Trade-off:** Higher throughput vs. quota contention with online query embedding — separate deployments.
**Follow-up:** Why separate query and ingest deployments? (protect online latency)

### Card 23 · Production
**Q:** What should you log and monitor for embeddings in production?
**Recall:** Version · tokens · drift · recall

**Answer:** Model + version + dims per index, token counts and truncation events at ingest, embedding latency and errors, query-to-top-1 similarity distribution, retrieval recall on a canary golden set, and query-distribution drift (new topics, languages).
**Key terms:** embedding drift, canary eval, truncation rate, OpenTelemetry
**Trade-off:** Rich telemetry vs. logging sensitive query text — hash or redact.
**Follow-up:** What does a falling top-1 similarity trend mean? (content gaps or new query intents)

### Card 24 · Production
**Q:** API embedding vs. self-hosted open model — how do you decide?
**Recall:** Residency · scale · ops · licence

**Answer:** API (Azure OpenAI, Cohere, Voyage, Titan): fastest, SLA, no GPUs, but per-token cost and vendor-driven deprecations. Self-host (BGE-M3, Qwen3, E5): data never leaves, fine-tunable, flat cost at high volume, no forced migrations — but you run GPUs, scaling, security patches. Check licences (Jina non-commercial).
**Key terms:** TCO, data residency, TEI, vLLM, managed compute
**Trade-off:** Opex simplicity vs. control and long-term cost at scale.
**Follow-up:** Middle ground? (open model on Foundry managed compute / SageMaker)

## Advanced concepts

### Card 25 · Advanced
**Q:** Explain Matryoshka Representation Learning.
**Recall:** Nested prefixes all trained

**Answer:** MRL adds the loss at several prefix lengths (e.g. 64, 128, … full d) during training, so the first k dimensions form a usable embedding at every listed size. You truncate and re-normalise without retraining. Kusupati et al., NeurIPS 2022.
**Key terms:** nested dimensions, adaptive retrieval, funnel search
**Example:** Shortlist with 256-dim vectors, rescore with 3072-dim.
**Trade-off:** Quality drops gradually at small k; very small (<128) hurts.
**Follow-up:** Which models support it? (OpenAI 3-series, Cohere v4, Voyage, Gemini, Qwen3, Nomic, Titan V2)

### Card 26 · Advanced
**Q:** How does ColBERT late interaction score a document?
**Recall:** MaxSim summed over query tokens

**Answer:** Query and document are encoded to one vector per token (~128 dims). For each query token take the maximum similarity to any document token, then sum: score = Σᵢ maxⱼ qᵢ·dⱼ. Doc vectors are precomputed, so it is far cheaper than a cross-encoder.
**Key terms:** MaxSim, ColBERTv2 residual compression, PLAID, RAGatouille
**Trade-off:** Strong out-of-domain precision vs. 10–100× storage of single-vector.
**Follow-up:** Where does it fit? (reranker over dense top-100, or full retriever)

### Card 27 · Advanced
**Q:** What is SPLADE and why use learned sparse?
**Recall:** MLM head → term weights + expansion

**Answer:** SPLADE runs text through a BERT MLM head, applies log(1+ReLU) and max-pools over tokens to give a weight per vocabulary term, including terms not in the text (expansion). Stored in an inverted index like BM25 but with learned weights; regularisation keeps it sparse.
**Key terms:** term expansion, FLOPS regulariser, inverted index, ELSER, BGE-M3 sparse
**Trade-off:** Better than BM25 on semantics, keeps exact match; needs model inference and sparse-vector support.
**Follow-up:** Weakness? (mostly English vocabularies; long docs)

### Card 28 · Advanced
**Q:** What is BGE-M3 and why is it interesting architecturally?
**Recall:** Multi-lingual · -functional · -granular

**Answer:** One open model (MIT) giving dense (1024-dim), learned sparse and ColBERT multi-vector outputs, for 100+ languages and up to 8,192 tokens. You can run hybrid retrieval and late-interaction reranking from a single forward pass.
**Key terms:** M3 = multi-linguality, multi-functionality, multi-granularity; FlagEmbedding
**Example:** Self-hosted multilingual hybrid: dense + sparse, weighted sum.
**Trade-off:** One model to run vs. needing a store that supports sparse and multi-vector.
**Follow-up:** Library caveat? (sparse output needs FlagEmbedding, not every framework)

### Card 29 · Advanced
**Q:** What is ColPali?
**Recall:** Page images → patch vectors

**Answer:** A vision-language model (PaliGemma-based) embeds each document page image into patch-level vectors; queries are matched with ColBERT-style MaxSim. No OCR or layout parsing: tables, charts and fonts stay in the signal. Variants: ColQwen.
**Key terms:** visual document retrieval, ViDoRe benchmark, multi-vector
**Trade-off:** Skips fragile parsing vs. heavy storage, page-level (not passage-level) citations, and you still need a VLM to answer.
**Follow-up:** When prefer text parsing? (text-heavy docs, precise citations, BM25 needs)

### Card 30 · Advanced
**Q:** Newest embedding generation (2026) — what changed?
**Recall:** LLM backbones · multimodal · shared spaces

**Answer:** Decoder-LLM backbones with last-token pooling (Qwen3-Embedding, Jina v5), 32k–128k inputs, native multimodal (Gemini Embedding 2, Cohere v4/Embed 5, Nova MM), MRL + int8/binary outputs everywhere, and model families sharing one space (Voyage 4, Cohere Embed 5 Pro/Fast: index with the big model, query with the small).
**Key terms:** asymmetric model sizes, multimodal space, instruction-aware
**Trade-off:** Long inputs tempt huge chunks — retrieval precision still favours focused chunks.
**Follow-up:** Does the shared space remove re-embedding? (only within that family)

## Interview traps and follow-ups

### Card 31 · Traps
**Q:** "We'll pick the #1 model on the MTEB leaderboard." Your response?
**Recall:** Benchmark ≠ your domain

**Answer:** MTEB is a useful shortlist, not a decision. Scores average many task types (retrieval is one), some are self-reported, training-data overlap inflates ranks, and prompts change results. Check the retrieval subset, your languages, licence, size and latency, then run your own golden-set bake-off.
**Key terms:** MTEB, MMTEB, contamination, zero-shot, NDCG@10
**Trade-off:** Own eval costs labelling effort but avoids an expensive wrong migration.
**Follow-up:** How big a golden set? (200–500 queries with graded relevance)

### Card 32 · Traps
**Q:** "Cosine 0.83 means 83% relevant." True?
**Recall:** Scores are not probabilities

**Answer:** No. Cosine is a geometric score with a model-specific distribution; many models compress unrelated text into 0.7+. Only the ranking within one model is meaningful. Use reranker scores or a threshold calibrated on labelled data.
**Key terms:** anisotropy, calibration, relative ranking
**Trade-off:** Calibration effort vs. brittle "magic numbers" in code.
**Follow-up:** What changes if you switch models? (all thresholds must be re-learned)

### Card 33 · Traps
**Q:** "We'll embed new documents with the new model and keep the old ones." OK?
**Recall:** Different spaces

**Answer:** No. Each model (and even version or dimension setting) defines its own vector space; similarity across them is meaningless and the query can only be in one space. Re-embed the whole corpus or keep separate indexes with separate query embeddings.
**Key terms:** embedding space, model version pinning, re-index
**Trade-off:** Full re-embed cost vs. silently broken retrieval.
**Follow-up:** Exception? (models documented as sharing a space, e.g. Voyage 4 family)

### Card 34 · Traps
**Q:** "Bigger context window means we can embed whole documents." Good idea?
**Recall:** Dilution · citations

**Answer:** Usually not. One vector for 30 pages averages many topics, so specific questions match poorly; you also lose precise citations and send too much to the LLM. Long-context embedders help for late chunking or to give chunks document context, not as a replacement for chunking.
**Key terms:** semantic dilution, late chunking, contextual embeddings (voyage-context-3)
**Trade-off:** Fewer vectors vs. far lower retrieval precision.
**Follow-up:** And at 512-token models? (silent truncation — chunk below the limit)

### Card 35 · Traps
**Q:** Why can't you just set `dimensions=256` on ada-002, or cut BGE vectors in half?
**Recall:** Only MRL models truncate

**Answer:** Truncation only works when the model was trained with Matryoshka loss so the leading dimensions carry the most information. ada-002 rejects the parameter; cutting a non-MRL vector discards arbitrary information and breaks similarity. Use PCA or quantization instead, and re-normalise after any reduction.
**Key terms:** MRL, PCA, quantization, re-normalisation
**Trade-off:** PCA needs fitting and re-fitting on your data; quantization keeps dims.
**Follow-up:** Which compression stacks with MRL? (scalar / binary quantization)
