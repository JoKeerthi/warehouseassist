---
topic: 03 · Embeddings
revision: 2026-12-05
status: COMPLETE – QA pending
---

# Embeddings for Retrieval and RAG

<div class="meta">Recall targets: how text becomes a vector · dense / sparse / learned sparse / multi-vector · query vs. document · Matryoshka · similarity maths · model selection · migration cost.
Tags: <span class="tag core">CORE</span> you use this today · <span class="tag learn">STRENGTHEN</span> know it cold · <span class="tag emerging">EMERGING</span> newer, cite with care · <span class="tag preview">PREVIEW</span> not GA · <span class="tag deprecated">DEPRECATED</span> legacy.</div>

## 1. Overview — what and why

An **embedding** is a fixed-length vector produced by a trained encoder so that **semantically similar inputs land close together** under a similarity function (cosine / dot / L2).
In RAG, the embedding model defines **what "similar" means** for your retriever. Query and documents **must** be embedded by the *same model, version, dimension and preprocessing* — vectors from different models are not comparable.

| Why embeddings? | What goes wrong without (or with the wrong) one |
|---|---|
| Match meaning, not just words ("car" ≈ "automobile") | Keyword-only search misses paraphrases and cross-lingual matches |
| Enables ANN vector search over millions of chunks | Wrong model → domain terms (SKUs, legal, medical) collapse together |
| Same space for text, images, code (multimodal models) | Mixing models/versions in one index → silent garbage results |
| Dimension + precision control storage and latency | 3072-dim float32 × 100M chunks ≈ 1.2 TB of raw vectors |

**The core tension:** *quality* (bigger model, more dimensions, multi-vector) vs. *cost* (embedding latency, index RAM, re-embedding the corpus). Dense vectors are **great at meaning, weak at exact tokens** (IDs, codes, rare names) → production retrieval is **hybrid** (dense + BM25/sparse) plus a reranker.

!!! keywords "If the interviewer asks, don't forget these keywords"
    Tokenize → **Transformer encoder (bi-encoder)** → **Pooling (CLS / mean / last-token)** → **L2-normalise** → Index (HNSW) → Query with **same model + query prefix / input_type** → **Cosine = dot on unit vectors** → Hybrid with BM25 / learned sparse → Rerank (cross-encoder) → Evaluate (**recall@k, NDCG@10 on your data**) → **Version the model; re-embed on change**.
    Also name-drop: **contrastive learning · InfoNCE · in-batch negatives · hard negatives · asymmetric retrieval · Matryoshka (MRL) · `dimensions` · SPLADE · BGE-M3 · ColBERT late interaction (MaxSim) · ColPali · int8 / binary quantization · MTEB / MMTEB · anisotropy · embedding drift · blue-green re-index.**

## 2. Architecture flow — how text becomes a vector, and where it is used

```
TRAINING   pretrained LM ─► contrastive fine-tune (query, positive, hard negatives)
           ─► InfoNCE loss + in-batch negatives ─► optional Matryoshka (MRL) loss

INFERENCE  (identical for documents offline and queries online)
 "passage: …" ─► tokenizer ─► transformer encoder ─► token vectors [n × d]
 prefix or       WordPiece/    bidirectional, or      │
 input_type      BPE, ≤ max    decoder LLM (causal)   ├► pool CLS|mean|last ─► dense [d]
                                                      ├► MLM head ─► sparse {term:w} SPLADE
                                                      └► keep tokens ─► [n × 128] ColBERT
 dense ─► truncate k dims (MRL) ─► L2-normalise ─► int8 / binary ─► vector index (HNSW)

QUERY  q ─► embed (query prefix) ─► ANN top-k ─► fuse with BM25 (RRF) ─► rerank ─► LLM
```

## 3. Terminology

| Term | Meaning |
|---|---|
| Bi-encoder | Query and doc encoded **independently** → vectors precomputable, fast ANN; vs. cross-encoder (joint, slow, reranking only) |
| Pooling | Collapse token vectors to one: **CLS** (BERT-style), **mean** (sentence-transformers), **last-token / EOS** (decoder-LLM embedders, e.g. Qwen3-Embedding) |
| Contrastive learning | Pull (query, positive) together, push negatives apart in vector space |
| InfoNCE | Softmax cross-entropy over 1 positive + N negatives, temperature τ: `−log e^{s(q,d+)/τ} / Σ e^{s(q,dj)/τ}` |
| In-batch / hard negatives | Other batch items as free negatives / mined "near-miss" docs (BM25 or model-mined) that teach fine distinctions |
| Symmetric vs. asymmetric | Similar-length inputs (dup detection, STS) vs. short query → long passage (search, RAG) |
| Instruction / prefix | Text or parameter telling the model the role: `query:`/`passage:` (E5), `input_type` (Cohere, Voyage), `task_type` (Gemini) |
| Matryoshka (MRL) | Training so the **first k dims** are a usable embedding → truncate + re-normalise |
| Sparse vector | Vocabulary-sized vector, mostly zeros; weight per term (BM25, TF-IDF, SPLADE) |
| Learned sparse | Transformer predicts term weights **and expansion terms** (SPLADE, BGE-M3 sparse) |
| Late interaction | Keep one vector per token; score = Σ over query tokens of **MaxSim** over doc tokens (ColBERT) |
| Anisotropy | Embeddings occupy a narrow cone → cosines cluster high (ada-002 seldom < 0.7); compare **ranks, not absolute scores** |
| MTEB / MMTEB | Massive Text Embedding Benchmark (8 task types, 58 datasets, 2022) / massively multilingual extension (500+ tasks, 2025) |

## 4. Taxonomy — embedding types at a glance

| Technique | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| Dense single-vector <span class="tag core">CORE</span> | One pooled d-dim vector per text | Semantics, paraphrase, cross-lingual; cheap ANN | Weak on exact IDs, rare terms, negation | Default RAG retriever |
| Sparse lexical (BM25 / TF-IDF) | Term-frequency × IDF weights; inverted index | Exact match, explainable, no GPU, no training | Vocabulary mismatch, no synonyms | Always as hybrid partner; codes, names |
| Learned sparse (SPLADE, BGE-M3 sparse, ELSER) | MLM head predicts weights over vocabulary incl. expansion terms | Lexical precision + some semantics; inverted index | Needs sparse-vector support; English-centric (SPLADE) | Hybrid without a separate BM25 tuning; Elastic/OpenSearch |
| Multi-vector / late interaction (ColBERT) | Store per-token vectors; MaxSim at query time | Fine-grained matching, strong out-of-domain | 10–100× storage; special index (PLAID) | High-precision search; rerank stage |
| Visual multi-vector (ColPali / ColQwen) | VLM embeds page **images** as patch vectors | Skips OCR; tables, charts, layout | Heavy storage; newer tooling <span class="tag emerging">EMERGING</span> | Visually rich PDFs, slides, scans |
| Multilingual dense | Trained on parallel / multilingual pairs | Query in DE finds doc in EN | Low-resource languages weaker | Global corpora (BGE-M3, multilingual-e5, Cohere multilingual) |
| Multimodal (CLIP-style) | Text + image towers (or one VLM) aligned contrastively | Text→image, image→image search | Text-only quality may lag text models | Product catalogs, figures, mixed docs |
| Domain fine-tuned | Contrastive fine-tune on domain pairs (sentence-transformers) | Largest gains on niche jargon *(measure on your set)* | Needs pairs, eval, hosting, MLOps | Legal, medical, code, internal acronyms |

#### Decision tree
```
Data must stay on-prem / no API?  → open weights self-hosted (BGE-M3, Qwen3-Embedding, E5)
                                   → else managed API (Foundry, Bedrock, Vertex)
Corpus multilingual?              → multilingual model (BGE-M3, Cohere v4/v5, Qwen3, Gemini)
Many IDs, part numbers, codes?    → dense + BM25 hybrid (or BGE-M3 dense + sparse)
Visually rich PDFs / scans?       → layout parse → text embeddings; or ColPali / multimodal
Images in the corpus?             → multimodal (Cohere v4, Azure Vision, Nova MM, Gemini Emb 2)
Storage / RAM is the constraint?  → MRL truncation + int8 / binary quantization + rescoring
Jargon / recall gap on golden set? → fine-tune (sentence-transformers, hard negatives)
```

## 5. Key configuration parameters

| Parameter | Typical starting point | Notes |
|---|---|---|
| Model | `text-embedding-3-large` / `-small` (Azure); Cohere v4 / Titan V2 (Bedrock); BGE-M3 (open) | Choose on **your** golden set, not the leaderboard |
| Dimensions | 1024–1536; MRL models allow 256–3072 | `dimensions` (OpenAI), `output_dimension` (Voyage), `output_dimensionality` (Gemini), `dimensions` (Titan V2) |
| Max input tokens | Chunk well below the limit (e.g. 512 of 8,191) | Over-limit input: error (OpenAI) or **silent truncation** (many open models at 512) |
| Query/doc role | `input_type=search_query` / `search_document` | Missing prefix on E5/BGE/Nomic → measurable recall loss |
| Similarity metric | **Cosine** (or dot on normalised vectors) | Must match how the model was trained; set in index (`metric: cosine`) |
| Normalisation | L2-normalise before storing | OpenAI vectors arrive unit-length; re-normalise after manual truncation |
| Precision | float32 → int8 (4×) → binary (32×) | Oversample (2–4×) + rescore with full precision |
| Batch size | Up to provider limit (OpenAI: ≤ 2,048 inputs/request) | Respect TPM; retry 429 with backoff |

## 6. Advantages vs. disadvantages (quick view)

| Approach | ✔ | ✘ |
|---|---|---|
| Managed API (OpenAI, Cohere, Voyage, Titan, Gemini) | No GPU ops, SLA, strong quality, MRL/quantized outputs | Per-token cost, data leaves app boundary, **vendor deprecations force re-embed** |
| Open weights (BGE, E5, Qwen3, Nomic, Jina) | Data residency, fine-tunable, fixed cost at scale | GPU hosting, scaling, patching; **check licence** (Jina = CC BY-NC) |
| High dimensions (3072) | Best quality ceiling | 2–4× RAM, slower ANN, bigger index bills |
| Single vs. multi-vector | Single: cheap, simple | Multi-vector: best precision, 10–100× storage |

## 7. Trade-offs an architect must articulate

- **Quality vs. cost per vector:** `3-large@3072` vs. `3-large@1024` vs. `3-small@1536` — measure the recall delta, then price RAM + embedding tokens.
- **Dimensions vs. recall:** MRL truncation degrades gracefully; binary quantization needs rescoring. Combined (3072→1024, binary) ≈ 96× fewer bytes per vector.
- **API vs. self-host:** API = speed to value; self-host = control, residency, no forced migrations, but MLOps burden.
- **General vs. domain model:** fine-tuning wins on jargon but owns you a training pipeline and a re-embed per new version.
- **Dense-only vs. hybrid:** hybrid costs a second index, but rescues exact-match queries; it is the safe default.

!!! trap "Interview traps and misconceptions"
    - "Cosine 0.82 means 82% relevant" — **no**: scores are model-specific and anisotropic; use rank + reranker scores, calibrate thresholds per model.
    - Mixing embeddings of two models (or ada-002 + 3-large) in one index — **not comparable**; upgrading = re-embed everything.
    - Forgetting query/document prefixes (E5 `query:`/`passage:`, Cohere `input_type`) — silent quality loss.
    - Truncating a non-MRL model's vector (e.g. ada-002) — breaks it; only MRL-trained models truncate safely.
    - Picking #1 on MTEB — benchmark ≠ your domain; contamination, self-reported scores, averages hide retrieval.
    - Assuming dot product = cosine — only when vectors are **L2-normalised**.
    - Ignoring silent truncation at 512 tokens in many open models — the tail of long chunks is never embedded.

## 8. Common production challenges

| Symptom | Likely cause | Fix |
|---|---|---|
| Part numbers / error codes not found | Dense model blurs exact tokens | Hybrid BM25 or learned sparse; keyword fields |
| Quality drop after "minor" model change | Model/version mismatch between query and index | Pin model version in index metadata; re-embed + blue-green |
| All similarity scores 0.75–0.85, thresholds useless | Anisotropy; no calibration | Rank-based cut-off, reranker score threshold, per-model calibration |
| Long chunks retrieved for nothing | Silent truncation at model max length | Chunk to ≤ model limit; log token counts at ingest |
| Index RAM / cost explodes | High dims × float32 × chunks | MRL truncation, int8/binary quantization, oversample + rescore |
| 429 / slow ingestion | TPM / RPM limits, small batches | Batch inputs, parallel workers, backoff, PTU / batch API |
| Cross-language queries fail | English-only model (e5-large-v2, bge-large-en) | Multilingual model; evaluate per language |

## 9. Best practices

1. **Evaluate on your data**: 200–500 labelled queries; compare 3–4 models on recall@k / NDCG@10 + cost + latency.
2. **Version everything**: store `model`, `version`, `dimensions`, prefix scheme in index metadata; one model per vector field.
3. **Use the role correctly**: query vs. document prefix / `input_type` / `task_type`; normalise vectors; match metric to training.
4. **Default hybrid**: dense + BM25 (RRF) + reranker; add learned sparse or ColBERT only if eval shows a gap.
5. **Budget dimensions**: MRL + quantization with rescoring; keep full-precision originals if you may need to rescore.
6. **Plan migration from day one**: keep source text, idempotent re-embed pipeline, blue-green index swap, cost estimate = tokens × price.

## 10. Common interviewer questions

<div class="cols2" markdown="1">

1. How does a sentence become an embedding?
2. Dense vs. sparse vs. ColBERT — when each?
3. Cosine vs. dot vs. Euclidean — when equivalent?
4. Which embedding model would you pick and why?
5. What is Matryoshka / the `dimensions` parameter?
6. Why prefixes like `query:` / `input_type`?
7. When do you fine-tune an embedding model?
8. How do you migrate to a new embedding model?
9. Can you trust the MTEB leaderboard?
10. How do you embed images and PDFs?

</div>

<div class="pb"></div>

<p class="meta"><b>Appendix — implementation reference.</b> Pages before this are the 5-minute scan. This appendix is for technical deep-dive rounds.</p>

## Appendix A — Models and services (verified 2026-12-05)

Specs from vendor docs / model cards via web search [S1–S12]. **"verify"** = could not confirm from a primary source. Dims: default first; "MRL" = truncatable.

| Provider | Model | Dimensions | Max input tokens | Strengths | Limitations | Commercial / deployment |
|---|---|---|---|---|---|---|
| OpenAI | text-embedding-3-small | 1536 (MRL via `dimensions`) | 8,191 | Cheap, solid baseline; MTEB 62.3 [S1] | English-leaning vs. multilingual leaders | API; Azure OpenAI in **Microsoft Foundry** |
| OpenAI | text-embedding-3-large | 3072 (MRL, e.g. 256–3072) | 8,191 | Best OpenAI quality; MTEB 64.6; 256-dim beats ada-002 [S1] | Not top of current leaderboards | API; Foundry (Azure retirement listed 2027-04-15 for small/ada — verify large) |
| OpenAI | text-embedding-ada-002 <span class="tag deprecated">LEGACY</span> | 1536 fixed | 8,191 | Huge installed base | No MRL; weaker; MTEB 61.0 | API; Foundry retirement listed 2027-04-15 [S2] |
| Cohere | embed-english / multilingual-v3.0 | 1024 (light: 384) | 512 | `input_type`; int8/binary output; 100+ langs (multi) | Short 512 context | API, Bedrock, Foundry, OCI |
| Cohere | embed-v4.0 | 1536 (MRL 256/512/1024) | ~128k | Text + image + interleaved; multilingual | Long input ≠ good chunking | API, Bedrock, Foundry (`embed-v-4-0`, Direct from Azure) |
| Cohere | Embed 5 (`embed-v5.0-pro` / `-fast`) <span class="tag emerging">NEW</span> | 2048 (MRL to 256) | 128k | Pro/Fast share one space (index Pro, query Fast) | Released 2026-09-30 — verify | API; Foundry lists v5 Fast |
| Amazon | Titan Text Embeddings V2 | 1024 / 512 / 256 | 8,192 (50k chars) | `normalize` flag; 512-dim ≈ 99% of 1024 (AWS) | Fewer dims; AWS-only | Bedrock (`amazon.titan-embed-text-v2:0`) |
| BAAI | bge-large-en-v1.5 | 1024 | 512 | Strong open English; query instruction | English only; 512 tokens | MIT; self-host, NIM, Workers AI |
| BAAI | BGE-M3 | 1024 (+ sparse + multi-vector) | 8,192 | Dense + sparse + ColBERT in one; 100+ langs | Sparse needs FlagEmbedding | MIT; self-host; Foundry catalog — verify |
| intfloat (Microsoft) | e5-large-v2 | 1024 | 512 | `query:` / `passage:` prefixes; strong for size | English only; truncates at 512 | MIT; self-host |
| intfloat | multilingual-e5-large | 1024 | 512 | ~100 languages (XLM-R base) | Low-resource langs weaker | MIT; self-host; Foundry, Vertex MaaS |
| Jina AI | jina-embeddings-v3 | 1024 (MRL to 32) | 8,192 | Task LoRA adapters; multilingual | **CC BY-NC** (commercial licence needed) | Jina API; self-host non-commercial |
| Jina AI | jina-embeddings-v4 / v5-text | v4: 2048 multimodal; v5-small: 1024 | 32k | v4 text + images; v5 distilled, last-token pooling | Non-commercial licences | Jina API; v5 released 2026-02 |
| Nomic | nomic-embed-text-v1.5 / v2-moe | 768 (MRL 64–768 / 256–768) | 8,192 (v1.5) | Fully open (data + code); `search_query:` prefixes | v2 context: verify | Apache 2.0; Ollama, self-host |
| Voyage AI (MongoDB) | voyage-3.5 / voyage-4 family | 1024 (2048/512/256) | 32,000 | Strong retrieval; int8/binary; v4 models share a space | v3.x ↔ v4 vectors incompatible | API, MongoDB Atlas, Foundry, AWS Marketplace |
| Google | gemini-embedding-001 | 3072 (MRL; 768/1536 recommended) | 2,048 | `task_type`; 100+ langs | Short input limit | Gemini API, Vertex AI |
| Google | Gemini Embedding 2 | 3072 (MRL) | 8,192 text | Native multimodal: text, image, video, audio, PDF | GA 2026-04 per Vertex — verify | Vertex AI, Gemini API |
| Alibaba Qwen | Qwen3-Embedding 0.6B / 4B / 8B | 1024 / 2560 / 4096 (MRL) | 32k | Instruction-aware; 8B MMTEB-multilingual 70.58 [S9] | GPU cost at 4B/8B | Apache 2.0; self-host, vLLM |

**Multimodal services:** Azure AI Vision multimodal embeddings (`vectorizeImage` / `vectorizeText`, **1024 dims**, model `2023-04-15` multilingual; Azure AI Search skill + vectorizer) · Amazon **Titan Multimodal Embeddings G1** (1024 / 384 / 256) and **Amazon Nova Multimodal Embeddings** (3072 / 1024 / 384 / 256, MRL) · Cohere v4/v5 · Gemini Embedding 2 · Voyage multimodal-3.5 · CLIP / SigLIP (open).
**Libraries:** `sentence-transformers` (training + inference), `FlagEmbedding` (BGE-M3), `fastembed`, `colbert-ai` / RAGatouille, `byaldi` (ColPali), TEI (Text Embeddings Inference), `mteb`.

!!! verify "Verify before quoting (changing fast)"
    Checked by web search on 2026-12-05; vendor pages on huggingface.co, docs.voyageai.com and learn.microsoft.com could not be fetched directly. Verify: **Azure retirement date for text-embedding-3-large** (2027-04-15 confirmed for ada-002 v2 and 3-small v1); OpenAI max input **8,191 vs. 8,192** (sources differ); **Cohere Embed 5** specs and release date (secondary sources); **voyage-4** context (32K in MongoDB docs, 40K in one listing); **Nomic v2-moe** context (512 vs. 8,192); **Gemini Embedding 2** GA date and limits; whether **BGE-M3** is in the Foundry catalog; MTEB scores are vendor/third-party reports on MTEB v1 English — not comparable with the current MMTEB board. Azure AI Search MRL `truncationDimension` was preview in older API versions — check your API version.

## Appendix B — Implementation snippets <span class="tag learn">STRENGTHEN</span>

#### Azure OpenAI (Foundry) / OpenAI embeddings with `dimensions`
```python
from openai import AzureOpenAI          # or: from openai import OpenAI; client = OpenAI()
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

scope = "https://cognitiveservices.azure.com/.default"
token = get_bearer_token_provider(DefaultAzureCredential(), scope)
client = AzureOpenAI(azure_endpoint=ENDPOINT, azure_ad_token_provider=token,
                     api_version="2024-10-21")

resp = client.embeddings.create(
    model="text-embedding-3-large",    # Azure: your *deployment* name
    input=["chunk one", "chunk two"],  # batch; each input ≤ 8,191 tokens
    dimensions=1024,                   # MRL truncation server-side (text-embedding-3 only)
)
vectors = [d.embedding for d in resp.data]   # usage: resp.usage.total_tokens
```

#### sentence-transformers with E5 prefixes (asymmetric retrieval)
```python
from sentence_transformers import SentenceTransformer
model = SentenceTransformer("intfloat/multilingual-e5-large")
q = model.encode(["query: how many vacation days do new hires get?"],
                 normalize_embeddings=True)
d = model.encode(["passage: New employees receive 25 days of annual leave ...",
                  "passage: Laptops are refreshed every three years ..."],
                 normalize_embeddings=True)
scores = q @ d.T          # unit vectors → dot product == cosine similarity
# symmetric tasks (STS, clustering): use "query: " on both sides
```

#### Cosine, dot, Euclidean and normalisation in NumPy
```python
import numpy as np
a, b = np.array([0.3, 0.4, 0.5]), np.array([0.1, 0.9, 0.2])

dot    = a @ b                                          # Σ a_i·b_i (magnitude counts)
cosine = dot / (np.linalg.norm(a) * np.linalg.norm(b))  # a·b / (‖a‖‖b‖), range [-1, 1]
l2     = np.linalg.norm(a - b)                          # sqrt(Σ(a_i−b_i)²), lower=closer

def normalize(x): return x / np.linalg.norm(x, axis=-1, keepdims=True)
an, bn = normalize(a), normalize(b)
assert np.isclose(an @ bn, cosine)                                  # dot == cosine
assert np.isclose(np.linalg.norm(an - bn)**2, 2 - 2 * cosine)       # same ranking for L2
# Matryoshka truncation by hand (MRL models only): keep first k dims, then re-normalise
v_256 = normalize(np.asarray(vectors[0])[:256])
```

#### Fine-tune with in-batch negatives (MultipleNegativesRankingLoss = InfoNCE)
```python
from sentence_transformers import SentenceTransformer, losses
from sentence_transformers.trainer import SentenceTransformerTrainer
from datasets import Dataset
model = SentenceTransformer("BAAI/bge-base-en-v1.5")
train = Dataset.from_dict({"anchor": queries, "positive": passages,
                           "negative": hard_negatives})
loss = losses.MatryoshkaLoss(model, losses.MultipleNegativesRankingLoss(model),
                             matryoshka_dims=[768, 512, 256, 128])
SentenceTransformerTrainer(model=model, train_dataset=train, loss=loss).train()
```

<div class="keep" markdown="1">

## Appendix C — Enterprise implementation example

**Scenario:** Migrate a 12M-chunk multilingual policy/knowledge index from `text-embedding-ada-002` (1536) to `text-embedding-3-large`, Azure AI Search + Azure OpenAI in Microsoft Foundry.

| Stage | Decision | Why |
|---|---|---|
| Bake-off | 400-query golden set (EN/DE/FR); compared ada-002, 3-small, 3-large@1024/3072, BGE-M3 | Leaderboard ≠ our jargon; per-language recall |
| Choice | `text-embedding-3-large`, `dimensions=1024` | +recall@10 vs. ada-002; 3072 added little for 3× RAM |
| Compression | Binary quantization + rescoring with originals, 2× oversampling | Index fits fewer partitions; recall loss within gate |
| Pipeline | New vector field + new index `kb-v2`; idempotent re-embed from stored chunk text; batch API off-peak | No mixing of models; cost ≈ total tokens × price |
| Cut-over | Shadow queries → eval gate → swap alias / app config; keep `kb-v1` 30 days | Blue-green, instant rollback |
| Guardrails | Model + dims stored in index metadata; CI test fails if query model ≠ index model | Prevents silent mismatch |

</div>

**Sources** — [S1] OpenAI, "New embedding models and API updates" (Jan 2024) and Embeddings guide / API reference (developers.openai.com) · [S2] Microsoft Learn, Foundry model retirement schedule; Azure AI Search Azure OpenAI Embedding skill; vector quantization and `truncationDimension` docs · [S3] Cohere docs: Embed models, `embedding_types`, Embed v4 changelog; Embed 5 coverage (MarkTechPost, 2026-10) · [S4] AWS: Titan Text Embeddings V2 docs and launch blog; Titan Multimodal G1; Nova Multimodal Embeddings · [S5] BAAI model cards; Chen et al., "M3-Embedding" (arXiv 2402.03216) · [S6] Wang et al., "Text Embeddings by Weakly-Supervised Contrastive Pre-training" (E5, 2022); intfloat model cards · [S7] Jina AI model pages; arXiv 2409.10173 (v3), 2506.18902 (v4), 2602.15547 (v5) · [S8] Nomic model cards; MongoDB Voyage AI docs · [S9] Qwen3 Embedding (arXiv 2506.05176) · [S10] Google Vertex AI text embeddings and Gemini Embedding 2 docs/blog · [S11] Kusupati et al., "Matryoshka Representation Learning" (NeurIPS 2022) · [S12] Muennighoff et al., "MTEB" (2022); "Maintaining MTEB" (arXiv 2506.21182) · [S13] Khattab & Zaharia, "ColBERT" (2020); Formal et al., "SPLADE" (2021); Faysse et al., "ColPali" (2024); van den Oord et al., InfoNCE (2018) · [S14] Microsoft Learn, Azure AI Vision multimodal embeddings.
