---
topic: 00 · Interview Knowledge Roadmap
revision: 2026-12-05
status: PHASE 1 – proposal for approval
---

# Interview Knowledge Roadmap

**Purpose:** turn existing hands-on GenAI architecture experience into fast, confident interview recall for Senior, Lead, Principal and GenAI Architect roles.
This document is the Phase 1 deliverable: profile assessment, topic catalog, gaps, preparation order, folder structure and design system.

---

## 1. Profile assessment

### 1.1 Evidence used

| Source | What it shows |
|---|---|
| Stated background (brief) | RAG, Azure AI Foundry, Azure AI Search, OpenAI models/embeddings, ingestion & indexing, agents/multi-agent, LangChain/LangGraph, evaluation, Responsible AI, MCP/A2A, Azure; AWS Bedrock developing; Python refreshing |
| This repository (`warehouseassist`) | **Foundry agent-as-code PoC**: versioned prompt agents (`PromptAgentDefinition`, `azure-ai-projects` SDK, pre-GA), `gpt-4.1` deployment, tools `web_search_preview` + `code_interpreter`, `DefaultAzureCredential`, **Azure AI User** RBAC, Git as source of truth, rename-target redeploy, idempotent versioning |

The repo is good interview material. *"I treat agents as code: the spec lives in Git, deployments are versioned and non-destructive, and environments are targeted by config"* is an LLMOps answer you can back with a real example. It will be reused in topics 11, 14 and 17.

### 1.2 Strength map (hypothesis — please correct)

| Tier | Areas | Interview risk | Library treatment |
|---|---|---|---|
| **CORE** — you do this | RAG architecture, Azure AI Search, Foundry agents, OpenAI models & embeddings, ingestion/indexing, prompt engineering, enterprise integration | *Recall*, not understanding: you know it but under-name it (terms, parameters, algorithm names) | Keyword checklists, configuration tables, "how I built it" answers |
| **REINFORCE** — used it, need to know it cold | Evaluation metrics (formulas: MRR, NDCG, faithfulness), LangGraph internals (reducers, checkpointers, interrupts), vector index internals (HNSW `m`/`efConstruction`/`efSearch`, quantization), MCP/A2A protocol detail, Responsible AI controls, LLMOps release patterns | Follow-ups go one level deeper than day-to-day use | L3 deep-dive answers, "explain the internals" cards |
| **LEARN / STRENGTHEN** — gap areas | LLM internals (attention maths, positional encodings, KV cache), fine-tuning (LoRA/QLoRA, DPO), GPU inference & vLLM, **AWS Bedrock** (Knowledge Bases, Guardrails, Agents, AgentCore), Python live coding | Principal interviewers test breadth; Bedrock comparison is common for multi-cloud roles | Foundations-first cheat sheets, more fundamentals cards, coding drills |

!!! tip "Your action"
    Add your own 1–5 self-rating per topic in `Topic_Progress_Tracker.md`. The order in §4 changes if your ratings differ from this hypothesis.

---

## 2. Current terminology watch-list (naming changes interviewers notice)

| Old / common name | Current name (verify at topic time) | Status |
|---|---|---|
| Azure AI Foundry | **Microsoft Foundry** (Ignite, Nov 2025) | Confirmed via search |
| Azure AI Services / Cognitive Services | **Foundry Tools** | Confirmed via search |
| Content filters (model-deployment level) | **Guardrails** in Foundry Control Plane, now also applied at agent level | Confirmed via search |
| Per-agent RAG pipelines | **Foundry IQ** knowledge bases backed by Azure AI Search (agentic retrieval; knowledge sources: Blob, OneLake, SharePoint, search indexes, web) | Verify details in topic 05 |
| Azure Form Recognizer | Azure **Document Intelligence** (in Foundry Tools); **Content Understanding** skill recommended for new skillsets | Verify in topics 05 / 06 |
| Semantic Kernel + AutoGen | **Microsoft Agent Framework** (successor) | Verify in topic 11 |
| Bedrock Agents only | **Amazon Bedrock AgentCore** (runtime, memory, gateway, identity, observability) alongside Bedrock Agents | Verify in topic 17 |
| LangChain `AgentExecutor`, legacy retrievers | LangChain **v1** `create_agent` on LangGraph; legacy items in `langchain-classic` | Verify in topic 11 |

Rule: each cheat sheet states the **verification date** and marks changing facts with a **VERIFY** box.

---

## 3. Complete topic catalog

Folders 01–05 keep the numbering you proposed. **NEW** = a topic I recommend adding. Card counts are estimates.

| # | Folder | Scope (summary) | Tier | Cards |
|---|---|---|---|---|
| 01 | `01_RAG_Architecture` | Naive → Advanced → Modular RAG; Agentic, Graph (GraphRAG, LightRAG), Corrective (CRAG), Self-RAG, Adaptive, Multimodal, Hybrid (structured + unstructured); query transformation (rewrite, HyDE, multi-query, step-back, decomposition, RAG-Fusion); contextual retrieval; retrieval vs. generation optimisation; RAG vs. long context vs. fine-tuning | CORE | 40 |
| 02 | `02_Chunking` | All 15 techniques + contextual retrieval, late chunking, propositions; sizing and overlap; Azure skills; code | CORE | 35 |
| 03 | `03_Embeddings` | Dense / sparse / learned sparse (SPLADE) / multi-vector (ColBERT); symmetric vs. asymmetric; Matryoshka and dimension reduction; similarity metrics and normalisation; **verified model comparison** (OpenAI, Azure catalog, Cohere, Amazon Titan, BGE/BGE-M3, E5, Jina, Nomic, Voyage, Gemini, Qwen3, MTEB caveats) | CORE | 35 |
| 04 | `04_Vector_Search_Indexing` | Flat / IVF / HNSW / DiskANN; ANN vs. exact KNN; PQ, scalar and binary quantization, oversampling + rescoring; pre/post/iterative filtering; recall vs. latency; index maintenance; full ingestion lifecycle; vector DB landscape (Azure AI Search, Cosmos DB, PostgreSQL pgvector, OpenSearch, Pinecone, Qdrant, Weaviate, Milvus) | REINFORCE | 30 |
| 05 | `05_Azure_AI_Search` | Every component in brief §4E: indexers, skillsets, integrated vectorization, vector profiles, HNSW config, semantic ranker, hybrid + RRF, scoring profiles, index projections, **agentic retrieval / knowledge sources / knowledge bases**, security trimming, incremental enrichment, monitoring; REST + Python SDK | CORE ★ | 45 |
| 06 | `06_Document_Ingestion_Parsing` **NEW** | OCR, layout analysis, Document Intelligence / Content Understanding, table and figure extraction, multimodal parsing, Unstructured / Docling, PII scrubbing at ingest, data quality gates | CORE | 20 |
| 07 | `07_Hybrid_Search_Reranking` **NEW** | BM25 internals, sparse + dense fusion (RRF, weighted), cross-encoder rerankers (Cohere Rerank, BGE reranker, semantic ranker), LLM rerankers, MMR / diversity, query routing; often the deciding follow-up in RAG interviews | REINFORCE | 25 |
| 08 | `08_LLM_Fundamentals` | Transformer, attention maths, MHA / GQA / MQA, RoPE, tokenisation (BPE), KV cache, decoding (temperature, top-p, top-k), reasoning models, hallucination causes, structured output, function calling, model selection matrix | LEARN | 40 |
| 09 | `09_Prompt_Context_Engineering` **NEW** | Prompt patterns (few-shot, CoT, ReAct), system prompt design, context engineering, prompt caching, long-context strategies, prompt versioning, structured-output schemas | CORE | 25 |
| 10 | `10_Model_Customization` **NEW** | RAG vs. fine-tuning decision; SFT, instruction tuning, LoRA / QLoRA / PEFT, RLHF, DPO, distillation, reinforcement fine-tuning; Foundry and Bedrock fine-tuning options; data requirements | LEARN | 25 |
| 11 | `11_Agentic_AI_LangGraph` | Agent patterns (router, supervisor, planner-executor, hierarchical, reflection, swarm); memory and state; HITL; failure recovery; **LangGraph deep dive** (StateGraph, reducers, checkpointers, interrupts, subgraphs, streaming, ToolNode); LangChain vs. LangGraph code; Foundry Agent Service, Microsoft Agent Framework, Bedrock Agents / AgentCore, OpenAI Agents SDK | CORE / REINFORCE | 45 |
| 12 | `12_MCP_A2A` | MCP host / client / server; tools, resources, prompts; sampling and elicitation; transports (stdio, Streamable HTTP); OAuth 2.1 authorisation; tool poisoning risks; A2A agent cards, tasks, messages, artifacts, streaming; MCP vs. A2A | REINFORCE | 30 |
| 13 | `13_Evaluation` | Offline / online, golden sets, LLM-as-judge (bias and calibration), pairwise; every metric in brief §4H with formulas; RAGAS, DeepEval, Azure AI Evaluation SDK, Foundry evaluations, LangSmith, Bedrock evaluations; CI quality gates; agent evaluation (tool-call accuracy, task completion, trajectory) | REINFORCE | 40 |
| 14 | `14_LLMOps` | Prompt / dataset / model versioning; evaluation pipelines; CI/CD for agents (agent-as-code — your PoC); canary, blue-green, shadow; tracing (OpenTelemetry GenAI conventions); drift; rollback; cost monitoring | REINFORCE | 35 |
| 15 | `15_Responsible_AI_Security` | Direct and indirect prompt injection, jailbreaks, Prompt Shields, groundedness detection, content safety, PII/PHI, guardrails (NeMo, Guardrails AI, Bedrock Guardrails), OWASP Top 10 for LLM apps, RBAC / managed identity / OAuth / Key Vault, data isolation, audit; governance (EU AI Act, NIST AI RMF, ISO/IEC 42001) | REINFORCE | 40 |
| 16 | `16_Production_Architecture` | Scalability, PTU vs. pay-as-you-go, APIM AI gateway (load balancing, token rate limits, semantic caching), retries / circuit breakers, async and streaming, token / latency / cost optimisation, GPU inference, vLLM (PagedAttention, continuous batching), quantization (GPTQ, AWQ, FP8) | LEARN | 35 |
| 17 | `17_Cloud_Platforms_Foundry_vs_Bedrock` | Side-by-side on all 11 dimensions in brief §4M, using current product names | LEARN (Bedrock) | 30 |
| 18 | `18_GenAI_System_Design` **NEW** ★ | Interview answer framework (requirements → NFRs → architecture → data → model → eval → safety → ops → cost) applied to 6–8 classic prompts: enterprise knowledge assistant, contact-centre copilot, document-processing agent, text-to-SQL analytics, multi-agent workflow, code assistant | Capstone | 25 |
| 19 | `19_Architect_Leadership` **NEW** | Build vs. buy, model/vendor selection, TCO and ROI, AI strategy and roadmaps, stakeholder management, CoE / platform teams, STAR stories from your own projects | — | 20 |
| 20 | `20_Python_for_GenAI` **NEW** | Live-coding drills: async OpenAI calls, a minimal RAG, a LangGraph agent, a chunker, cosine similarity in NumPy, a Pydantic structured output, FastAPI streaming endpoint, an evaluation script | LEARN | 20 |

**Also covered inside topics** (no separate folder): text-to-SQL and structured RAG (01, 18), semantic caching (16), multimodal (01, 03, 06), knowledge graphs (01), small language models (08, 16), cost modelling (16, 19).

---

## 4. Recommended preparation order

Ordered by interview frequency × your gap × dependency. Core topics come first because they are asked most and are the quickest to convert into confident answers.

| Wave | Topics | Why this order |
|---|---|---|
| **1 — Your home turf** (most asked) | 02 Chunking → 01 RAG → 05 Azure AI Search → 03 Embeddings → 07 Hybrid & Reranking | Almost every GenAI architect loop opens here; fastest return on effort |
| **2 — Depth under follow-ups** | 04 Vector Indexing → 06 Ingestion → 13 Evaluation → 11 Agentic & LangGraph → 12 MCP & A2A | Where senior interviewers probe one level deeper |
| **3 — Production credibility** | 15 Responsible AI & Security → 14 LLMOps → 16 Production Architecture → 09 Prompt & Context Engineering | Separates Lead/Principal from Senior answers |
| **4 — Breadth and gaps** | 08 LLM Fundamentals → 10 Model Customization → 17 Foundry vs. Bedrock → 20 Python | Fills learning gaps; Bedrock for multi-cloud roles |
| **5 — Synthesis** | 18 System Design → 19 Leadership | Capstone that reuses all earlier keyword checklists |

Chunking comes first (not RAG) because it is the sample you approve the format with. RAG then reuses its vocabulary.
**If an interview is booked**, tell me the date and job description and I will reorder by what that role emphasises.

---

## 5. Folder structure

```
GenAI_Architect_Interview_Library/
├── README.md                         how to use, print and rebuild
├── 00_Master_Index/
│   ├── Interview_Knowledge_Roadmap.md   (this file)
│   ├── Topic_Progress_Tracker.md
│   └── Glossary.md                   A–Z, grows with every topic, links to topic folder
├── 01_RAG_Architecture/  …  20_Python_for_GenAI/   (one folder per topic, identical layout)
│   ├── Cheat_Sheet.md   → Cheat_Sheet.pdf          4-page core + implementation appendix
│   ├── Flashcards.md    → Flashcards.pdf           duplex, 6 cards per A4, cut lines
│   └── Interview_Answers.md → Interview_Answers.pdf  L1 / L2 / L3 playbook
├── 99_Study_Planner/
│   ├── Weekly_Revision_Plan.md       spaced-repetition schedule across waves
│   ├── Daily_Revision_Checklist.md   15/30/45-minute routines
│   └── Weak_Area_Tracker.md          cards you missed → targeted re-study
├── _templates/                       the fixed skeleton every topic follows
└── _build/                           build.py, print.css, flashcards.css (Markdown → PDF)
```

Markdown is the single source of truth. PDFs are always regenerated by `python _build/build.py <topic>`, never edited by hand.

---

## 6. Design system (see sample: `02_Chunking/`)

### Cheat sheet — 4-page core + appendix

| Section | Covers brief item |
|---|---|
| Overview (what and why, the core tension) | 1 |
| **Keyword checklist** — "If the interviewer asks, don't forget these keywords" (green box, page 1) | 12 |
| Architecture flow diagram | 6 |
| Terminology table | 2 |
| Taxonomy comparison table + decision tree | 3 |
| Configuration parameters | 7 |
| Advantages / disadvantages | 8 |
| Trade-offs + **Interview traps** (red box) | 9 |
| Production challenges (symptom → cause → fix) | 10 |
| Best practices | 11 |
| Common interviewer questions | 13 |
| Appendix A: frameworks, libraries, services · B: code · C: enterprise example · sources | 4, 5, 14 |

The core is designed to be scanned in about 5 minutes. The appendix is for technical deep-dive rounds. Complex topics (05, 11) may need 5 core pages. Font size is never reduced to save pages (body 9.2 pt).

**Tags:** <span class="tag core">CORE</span> <span class="tag learn">STRENGTHEN</span> <span class="tag emerging">EMERGING</span> <span class="tag preview">PREVIEW</span> <span class="tag deprecated">DEPRECATED</span> · **Boxes:** green = keywords, red = traps, amber = verify before quoting, blue = tip.

### Flashcards

- **Front:** card number, category, the question, and a short recall cue.
- **Back:** Answer · Key terms · Techniques · Example · Trade-off · Follow-up.
- **Layout:** 105 × 99 mm cards, 6 per A4 sheet. Backs are mirrored for long-edge duplex, and dashed lines are the cut lines.
- **Overflow check:** the build flags any card whose content would be clipped (`--check`).
- **Categories:** Fundamentals · Implementation · Architecture · Production · Advanced · Traps.

### Interview playbook

Each important question gets a keyword checklist, an **L1** 30-second answer, an **L2** 2-minute structured answer, and **L3** deep-dive follow-ups, plus a whiteboard architecture sketch.

---

## 7. Verification and sourcing policy

1. Changing facts (model names, dimensions, context lengths, SKUs, API parameters, product names) are verified on the day the topic is generated, and the date is stamped on the sheet.
2. Sources are listed per sheet: vendor docs, papers and official blogs. Benchmarks are quoted only with their source and scope ("best of configurations tested", not "best").
3. Anything unverifiable is marked **VERIFY** rather than stated as fact. Preview and deprecated features are tagged.
4. **Environment limitation:** this cloud session's network blocks `learn.microsoft.com`, so Microsoft facts were confirmed through web-search results rather than reading the pages directly. For Topics 03, 05 and 17 especially, allowing `learn.microsoft.com` (and `docs.aws.amazon.com`) in the environment's network settings would let me read primary documentation in full.

---

## 8. Decisions needed from you (Phase 2)

1. Approve or adjust the **topic list**, especially the 7 NEW topics (06, 07, 09, 10, 18, 19, 20).
2. Approve the **preparation order**, or give an interview date and job description to reorder.
3. Approve the **sample format** in `02_Chunking/`: density, 4-page core + appendix, card size (6 per page vs. 8 smaller cards), and the L1/L2/L3 playbook.
4. **DOCX** copies: needed or not? (They are optional in the brief; omitted for now to keep one source of truth.)
5. Correct the **strength map** in §1.2 and add self-ratings in the tracker.
