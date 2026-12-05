---
topic: 03 · Embeddings
revision: 2026-12-05
status: COMPLETE
---

# Embeddings — Interview Answer Playbook

Each question has three levels: **L1** (30 s) answers the question; **L2** (2 min) adds implementation and trade-offs; **L3** is for Principal-level follow-ups.
Speak L1 first, and go deeper only when the interviewer asks.

## Q1. "Explain how an embedding model turns text into a vector, and how it is trained."

!!! keywords "Keyword checklist before you speak"
    Tokenizer → transformer encoder → token vectors → pooling (CLS / mean / last-token) → L2-normalise → bi-encoder → contrastive training → InfoNCE → in-batch + hard negatives → temperature → MRL.

!!! l1 "Level 1 — 30-second answer"
    The text is tokenized into subwords, a transformer encoder produces a contextual vector per token, and a pooling step — CLS token, mean of tokens, or the last token for decoder-based models — collapses them into one vector, which is usually L2-normalised. The model is trained contrastively: query–passage pairs are pulled together and negatives pushed apart with an InfoNCE loss, so geometric closeness ends up meaning semantic relevance.

!!! l2 "Level 2 — 2-minute answer"
    **1. Tokenize.** WordPiece / BPE up to the model's max length (512 for many BERT-style models, 8k–32k for newer ones). Anything beyond is truncated, often silently.

    **2. Encode.** A bidirectional encoder (BERT / XLM-R family: BGE, E5) or a decoder LLM (Qwen3-Embedding, Jina v5) produces an `n × d` matrix of token vectors.

    **3. Pool.** CLS for BGE-style, mean pooling for many sentence-transformers, last-token (EOS) for decoder models because with causal attention only the last token has seen the whole input.

    **4. Post-process.** L2-normalise; optionally truncate (Matryoshka) and quantize (int8 / binary).

    **5. Training.** Stage 1: weakly supervised contrastive pre-training on huge web pairs (title–body, question–answer). Stage 2: supervised fine-tuning on curated labelled pairs with mined hard negatives. Loss = InfoNCE over the positive plus in-batch negatives, temperature-scaled.

    **Trade-off to state:** the bi-encoder design makes document vectors precomputable and search fast, but compressing everything into one vector loses token-level detail — that is why we add BM25 and a cross-encoder reranker.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Write the loss."** L = −log [exp(s(q,d⁺)/τ) / Σⱼ exp(s(q,dⱼ)/τ)], with s = cosine. Small τ sharpens the softmax and focuses learning on the hardest negatives.

    **"Why do large batches matter?"** Every other passage in the batch is a free negative, so larger batches give more and harder negatives. Tricks like GradCache / `CachedMultipleNegativesRankingLoss` get large effective batches on limited GPU memory.

    **"What goes wrong with hard negatives?"** False negatives — "negatives" that are actually relevant — teach the model the wrong thing. Mitigate by filtering mined negatives with a cross-encoder score or rank window.

    **"Why are cosine scores so high for unrelated text?"** Anisotropy: embeddings occupy a narrow cone of the space. Rankings are meaningful; absolute values are not.

#### Architecture sketch (draw this on the whiteboard)
```
"query: …" → tokenizer → encoder → [n × d] → pool (CLS|mean|last) → normalise → [d]
Training:  (q, d+, d−₁..d−ₙ) → cos/τ → softmax → −log p(d+)   (InfoNCE, in-batch negatives)
```

## Q2. "How would you select an embedding model for an enterprise RAG system?"

!!! keywords "Keyword checklist before you speak"
    Requirements (languages, modality, residency) → shortlist (MTEB retrieval subset) → golden set → recall@k / NDCG@10 → cost / latency / dims → licence → hosting (Foundry / Bedrock / self-host) → hybrid baseline → decision record → migration plan.

!!! l1 "Level 1 — 30-second answer"
    I start from constraints — languages, modalities, data residency, budget, and where it must run — and use the MTEB retrieval scores only to shortlist. Then I run a bake-off of three or four candidates on our own golden set, inside the real hybrid-plus-reranker pipeline, comparing recall@10, NDCG@10, cost per million tokens, index size and latency. On Azure my default baseline is text-embedding-3-large in Microsoft Foundry because of the security and integration story.

!!! l2 "Level 2 — 2-minute answer"
    **1. Constraints.** Languages (multilingual?), images or scanned PDFs (multimodal?), max chunk length, residency (API allowed or self-host only), volume and budget, licence (Jina = non-commercial).

    **2. Shortlist.** Managed: text-embedding-3-large/-small (Foundry), Cohere Embed v4 (Foundry, Bedrock), Titan V2 (Bedrock), Voyage, Gemini. Open: BGE-M3, Qwen3-Embedding, multilingual-e5-large.

    **3. Golden set.** 200–500 real queries with graded relevance, per language and query type (factoid, procedural, ID lookup).

    **4. Measure in-pipeline.** Same chunking, same hybrid + reranker; recall@10 and NDCG@10 end-to-end, plus faithfulness on a sample. Test dimension settings (e.g. 3072 vs. 1024) and quantization.

    **5. Cost model.** Ingest tokens × price + query tokens × price + index RAM (N × d × bytes) + re-embed cost of the next migration.

    **6. Decide and document.** ADR with the numbers; record model, version and dims in index metadata.

    **Trade-off to state:** the top-scoring model may cost 3× more RAM or need GPUs; the right answer is the cheapest model that passes the quality gate.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why not trust MTEB?"** It averages many task types, includes self-reported results, some models have trained on overlapping data, and prompts change scores. MTEB's maintainers themselves list contamination as a maintenance concern. Domain text (legal, product codes) behaves differently.

    **"Would you ever self-host?"** Yes — for residency, very high volume (flat GPU cost), fine-tuning, or to avoid vendor-forced migrations. BGE-M3 or Qwen3-Embedding on TEI / vLLM, or Foundry managed compute.

    **"How do the clouds compare?"** Azure: OpenAI 3-series plus Cohere in Foundry, and Azure AI Vision for multimodal. AWS Bedrock: Titan Text V2, Titan Multimodal G1, Nova Multimodal, Cohere. Google: gemini-embedding-001 and Gemini Embedding 2 (multimodal).

#### Architecture sketch (draw this on the whiteboard)
```
Constraints → shortlist (3–4) → same chunks → embed each → hybrid + rerank → golden set
        → recall@10 / NDCG@10 / cost / latency / RAM → ADR → pin model+dims in index metadata
```

## Q3. "Cosine similarity, dot product, Euclidean distance — which do you use and why?"

!!! keywords "Keyword checklist before you speak"
    Formulas → L2 normalisation → cosine = dot on unit vectors → ‖a−b‖² = 2 − 2cos → same ranking → follow model training → index metric setting → magnitude-aware models.

!!! l1 "Level 1 — 30-second answer"
    Dot product is Σ aᵢbᵢ, cosine divides that by both norms, and Euclidean is the root of summed squared differences. If vectors are L2-normalised — as OpenAI's are — cosine equals the dot product, and squared Euclidean equals 2 minus 2·cosine, so all three rank identically. I use whatever metric the model was trained with, normally cosine, and dot product on normalised vectors when the engine is faster with it.

!!! l2 "Level 2 — 2-minute answer"
    **1. Definitions.** dot = Σ aᵢbᵢ; cos = a·b / (‖a‖‖b‖), range [−1, 1]; L2 = √Σ(aᵢ − bᵢ)², lower is closer.

    **2. Equivalence.** With ‖a‖ = ‖b‖ = 1: cos = dot and ‖a − b‖² = 2 − 2cos. Rankings are identical; only score scales differ.

    **3. When they differ.** Unnormalised vectors: dot rewards magnitude (some models encode confidence or popularity in the norm), cosine ignores it, L2 penalises length differences.

    **4. Practice.** Normalise at ingest and query; set the index metric to match (Azure AI Search `metric: cosine`, also `dotProduct`, `euclidean`, `hamming` for binary). Re-normalise after manual Matryoshka truncation.

    **Trade-off to state:** dot on normalised vectors is the cheapest to compute, but only if you guarantee normalisation everywhere — one unnormalised path silently corrupts rankings.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Is the cosine score a relevance probability?"** No — distributions are model-specific and compressed (anisotropy). Use rank, then a calibrated reranker threshold.

    **"What about binary vectors?"** Hamming distance on bit vectors; used for fast candidate generation, then rescoring with float vectors.

    **"Why does HNSW care about the metric?"** Graph construction uses the distance function; changing the metric means rebuilding the index.

#### Architecture sketch (draw this on the whiteboard)
```
a, b → normalise → â·b̂ = cos(a,b) ;  ‖â − b̂‖² = 2 − 2·cos  ⇒ same top-k
```

## Q4. "What is Matryoshka Representation Learning and how do you use dimension reduction in production?"

!!! keywords "Keyword checklist before you speak"
    MRL → nested prefixes → `dimensions` parameter → truncate + re-normalise → int8 / binary quantization → oversampling + rescoring → Azure AI Search `truncationDimension` → RAM / cost.

!!! l1 "Level 1 — 30-second answer"
    Matryoshka training applies the loss at several prefix lengths, so the first k dimensions of the vector are themselves a good embedding. That lets you request shorter vectors — the `dimensions` parameter on text-embedding-3 — or truncate and re-normalise yourself. Combined with int8 or binary quantization and full-precision rescoring, it cuts index memory by an order of magnitude or more with a small, measurable recall loss.

!!! l2 "Level 2 — 2-minute answer"
    **1. Which models.** OpenAI text-embedding-3, Cohere v4 (256–1536), Voyage (256–2048), Gemini (3072 with 768/1536 recommended), Qwen3-Embedding, Nomic v1.5, Titan V2 (1024/512/256). Not ada-002.

    **2. Size maths.** N × d × bytes: 10M × 3072 × 4 B ≈ 123 GB; at 1024 dims ≈ 41 GB; binary at 1024 dims ≈ 1.3 GB.

    **3. Compression stack.** MRL truncation → scalar int8 (4×) or binary (32×) quantization → oversample (e.g. 2×) → rescore candidates with full-precision vectors.

    **4. Azure AI Search.** Vector compression config with `truncationDimension` plus scalar or binary quantization and rescoring; set it when creating the field.

    **5. Prove it.** Plot recall@10 against dimension / quantization on the golden set; choose the knee of the curve.

    **Trade-off to state:** discarding originals saves the most storage but removes the rescoring safety net; keep originals unless cost forces otherwise.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Truncation vs. PCA?"** MRL truncation needs no fitting and works for any new vector; PCA must be fitted on your data and refitted as data shifts.

    **"Funnel / adaptive retrieval?"** Shortlist with 256-dim vectors over the whole corpus, rerank the shortlist with full dims — the use case in the MRL paper.

    **"Binary at low dims?"** Quality degrades fast; Microsoft recommends ≥ 1024 dims with binary quantization.

#### Architecture sketch (draw this on the whiteboard)
```
3072 float32 ─► truncate 1024 ─► normalise ─► binary (128 B) in HNSW
query ─► ANN top-2k (Hamming) ─► rescore with float originals ─► top-k ─► reranker
```

## Q5. "Dense, sparse, learned sparse and multi-vector retrieval — compare them."

!!! keywords "Keyword checklist before you speak"
    Dense bi-encoder → BM25 / TF-IDF → SPLADE expansion → BGE-M3 → ColBERT MaxSim → PLAID → ColPali → hybrid RRF → storage vs. precision.

!!! l1 "Level 1 — 30-second answer"
    Dense gives one semantic vector per chunk — great for paraphrase, weak on exact identifiers. Sparse BM25 is exact and explainable but has no synonyms. Learned sparse like SPLADE predicts term weights plus expansion terms, so it keeps an inverted index but gains semantics. Multi-vector ColBERT keeps one vector per token and scores with MaxSim — the most precise, at 10–100× the storage. In production I start with dense + BM25 hybrid and a reranker.

!!! l2 "Level 2 — 2-minute answer"
    **1. Dense.** Pooled d-dim vector, ANN (HNSW). Default semantic retriever.

    **2. Sparse lexical.** BM25: TF saturation (k1), length normalisation (b), IDF. Catches codes, names, rare terms.

    **3. Learned sparse.** SPLADE: MLM logits → log(1+ReLU) → max-pool → weight per vocabulary term; expansion adds missing synonyms. Elastic ELSER, BGE-M3 sparse output.

    **4. Multi-vector.** ColBERT: per-token ~128-dim vectors, score = Σ over query tokens of max similarity to doc tokens. ColBERTv2 residual compression and PLAID make it practical. ColPali applies this to page images.

    **5. Combine.** Hybrid dense + sparse with RRF, then a cross-encoder or semantic ranker. Use ColBERT as a reranker if full multi-vector storage is too costly.

    **Trade-off to state:** each step up in precision costs storage, infra support or latency; justify it with an eval delta.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why is ColBERT cheaper than a cross-encoder?"** Doc token vectors are precomputed; only the query is encoded at runtime and MaxSim is a matrix operation. A cross-encoder must run the full transformer per (query, doc) pair.

    **"Does Azure AI Search support these?"** Dense vectors, BM25 full-text and hybrid with RRF natively, plus the semantic ranker (cross-encoder). Learned sparse and multi-vector need custom fields or another engine — verify current support.

    **"One model for all?"** BGE-M3 produces dense, sparse and multi-vector outputs in one pass.

#### Architecture sketch (draw this on the whiteboard)
```
query ─┬─► dense (HNSW) ──────┐
       ├─► BM25 / SPLADE ─────┼─► RRF ─► ColBERT or cross-encoder rerank ─► top-k ─► LLM
       └─► (optional) ColPali ┘
```

## Q6. "Why do some models need 'query:' and 'passage:' prefixes or an input_type?"

!!! keywords "Keyword checklist before you speak"
    Asymmetric retrieval → role-specific training → E5 `query:` / `passage:` → BGE query instruction → Cohere `input_type` → Voyage `input_type` → Gemini `task_type` → Qwen3 instruction → consistency at ingest and query.

!!! l1 "Level 1 — 30-second answer"
    Search is asymmetric: a short question is matched against a long passage, which are different kinds of text. Models such as E5, BGE, Nomic, Cohere, Voyage and Gemini were trained with role markers — text prefixes or an API parameter — so the encoder knows whether it is embedding a query or a document. Using the wrong or no marker silently lowers recall, so the role is a pipeline contract applied at ingest and at query time.

!!! l2 "Level 2 — 2-minute answer"
    **1. Per vendor.** E5: `query:` / `passage:`. BGE v1.5: instruction "Represent this sentence for searching relevant passages:" on queries only. Nomic: `search_query:` / `search_document:`. Cohere: `input_type=search_query|search_document|classification|clustering`. Voyage: `input_type=query|document`. Gemini: `task_type=RETRIEVAL_QUERY|RETRIEVAL_DOCUMENT|SEMANTIC_SIMILARITY…`. Qwen3-Embedding: task instruction on the query.

    **2. Symmetric tasks.** Use the same role on both sides (E5 recommends `query:` for STS and clustering).

    **3. OpenAI.** text-embedding-3 has no role parameter — same call for both.

    **4. Enforce it.** Wrap embedding in one library function with an explicit `role` argument; unit-test that ingest and query use the right prefix.

    **Trade-off to state:** role-aware models often retrieve better, but add a configuration contract that breaks silently.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you write custom instructions?"** Instruction-aware models (Qwen3, e5-instruct) accept task descriptions; domain-specific instructions can add a few points — test them.

    **"What breaks when you change prefix scheme?"** Everything already indexed was embedded with the old scheme — treat it like a model change and re-embed.

#### Architecture sketch (draw this on the whiteboard)
```
embed(text, role) ─► role=query → "query: " + text  |  role=doc → "passage: " + text
                   ─► Cohere input_type / Gemini task_type set from the same role
```

## Q7. "You need to migrate 20M chunks from ada-002 to a new embedding model. How?"

!!! keywords "Keyword checklist before you speak"
    Incompatible spaces → re-embed all → stored source text → golden-set eval → cost estimate → batch / quota → new index (blue-green) → shadow → alias swap → rollback → version metadata.

!!! l1 "Level 1 — 30-second answer"
    Vectors from different models can't be mixed, so it is a full re-embed. I keep the chunk text, prove the new model on a golden set, estimate cost as total tokens times price, then re-embed into a new index in parallel with the old one using batched, quota-aware jobs. After shadow testing I switch an alias or app config and keep the old index for rollback.

!!! l2 "Level 2 — 2-minute answer"
    **1. Decide with data.** Golden-set comparison of old vs. candidates at chosen dims; confirm the gain justifies the cost.

    **2. Estimate.** 20M chunks × ~400 tokens = 8B tokens; at $0.13 per 1M (3-large list) ≈ $1,040, plus index RAM for the parallel copy.

    **3. Pipeline.** Idempotent job reading stored chunk text, batching inputs, parallel workers within TPM, backoff on 429, checkpointing; separate deployment from online traffic.

    **4. Blue-green.** New index `kb-v2` (or new vector field) with the new model's vectorizer; query path switched by config, never mixed.

    **5. Validate and cut over.** Shadow queries, compare metrics, swap alias / config, keep `kb-v1` for N days, then delete.

    **6. Prevent recurrence.** Store model, version, dims, prefix scheme in metadata; CI check that query and index models match.

    **Trade-off to state:** doubled storage and a one-off embedding bill vs. zero downtime and instant rollback.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you map old vectors into the new space?"** Linear adapters between spaces exist in research but lose quality; for production I re-embed.

    **"How do you handle documents changing during migration?"** Dual-write: the ingest pipeline writes to both indexes until cut-over, or replay a change log after the bulk job.

    **"How do you avoid this next time?"** Prefer families with stable or shared spaces, keep the source text, and design the pipeline for a full re-embed from day one.

#### Architecture sketch (draw this on the whiteboard)
```
chunk store ─► re-embed job (batch, retries) ─► kb-v2 ┐
ingest ─► dual-write ─────────────────────────► kb-v1 ┤─► alias / config ─► app
golden set + shadow traffic ─► eval gate ─► swap ─► keep kb-v1 for rollback
```

## Q8. "When would you fine-tune an embedding model, and how?"

!!! keywords "Keyword checklist before you speak"
    Recall gap on golden set → hybrid / reranker first → training pairs (logs, synthetic) → hard negatives → MultipleNegativesRankingLoss → MatryoshkaLoss → InformationRetrievalEvaluator → hosting → re-embed.

!!! l1 "Level 1 — 30-second answer"
    Only after evaluation shows a recall gap that hybrid search, better chunking and a reranker don't close — typically heavy jargon, acronyms or a niche language. I build query–passage pairs from search logs or LLM-generated questions, mine hard negatives, fine-tune an open model like BGE with sentence-transformers' MultipleNegativesRankingLoss, and accept it only if it beats the base model on a held-out golden set.

!!! l2 "Level 2 — 2-minute answer"
    **1. Cheaper levers first.** Hybrid + reranker, chunk enrichment, query rewriting, a stronger off-the-shelf model.

    **2. Data.** Click / feedback logs, FAQ pairs, or synthetic questions per chunk; mine hard negatives with BM25 or the base model; filter false negatives.

    **3. Train.** sentence-transformers `MultipleNegativesRankingLoss` (InfoNCE, in-batch negatives), optional `MatryoshkaLoss`, a few epochs, large batch.

    **4. Evaluate.** Held-out queries never seen in training; recall@10, NDCG@10 versus the base model and the API baseline.

    **5. Operate.** Host (TEI, Foundry managed compute, SageMaker), version the model, re-embed the corpus on each new version.

    **Trade-off to state:** domain gains vs. owning a training pipeline, GPU hosting and periodic full re-embeds.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can you fine-tune OpenAI embeddings?"** Not as a hosted option I can confirm — the usual alternatives are a fine-tuned open model, or a lightweight adapter / linear transform on top of frozen API embeddings.

    **"Synthetic data risks?"** Questions copied from chunk wording make training too easy and inflate offline metrics; paraphrase, and evaluate on real user queries.

#### Architecture sketch (draw this on the whiteboard)
```
logs / LLM questions ─► (q, d+, hard d−) ─► MNRL (+MRL) fine-tune ─► eval vs. base
   ─► register model v2 ─► host (TEI / managed compute) ─► re-embed corpus ─► blue-green
```
