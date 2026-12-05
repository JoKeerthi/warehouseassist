---
topic: 01 · RAG Architecture
revision: 2026-12-05
status: COMPLETE – QA pending
---

# RAG Architecture Patterns

<div class="meta">Recall targets: the pattern zoo (Naive → Advanced → Modular → Agentic, Graph, CRAG, Self-RAG, Adaptive, Multimodal, Hybrid) · query transformation · when to use what · RAG vs. long context vs. fine-tuning. Deep details: chunking → 02, embeddings → 03, Azure AI Search → 05, hybrid + reranking → 07, metrics → 13.
Tags: <span class="tag core">CORE</span> <span class="tag learn">STRENGTHEN</span> <span class="tag emerging">EMERGING</span> <span class="tag preview">PREVIEW</span></div>

## 1. Overview — what and why

**RAG** = retrieve relevant evidence at query time and condition the LLM on it (Lewis et al., 2020 [S1]). It gives the model **fresh, private, citable knowledge without retraining**.
Gao et al.'s survey [S2] gives the evolution: **Naive** (index → retrieve → generate) → **Advanced** (pre- and post-retrieval optimisation) → **Modular** (swappable modules + flows: routing, loops, branching). **Agentic RAG** puts an LLM in control of that flow.

| Why RAG? | What goes wrong without it (or with naive RAG) |
|---|---|
| Knowledge is private / changes daily | Model answers from stale or no knowledge → hallucination |
| Need citations and auditability | Fine-tuned "knowledge" can't be traced to a source |
| Per-user permissions | One model can't hide documents per user; retrieval can (ACL filters) |
| Naive top-k misses or mis-ranks | Vocabulary mismatch, multi-hop questions, "whole-corpus" questions, follow-up questions without context |

**The core tension:** every pattern beyond Naive trades **latency + cost + complexity** for **recall, precision and robustness**. Pick the *cheapest pattern that passes your eval*, and route only hard queries to expensive paths.

!!! keywords "If the interviewer asks, don't forget these keywords"
    Ingest (parse → chunk → enrich → embed → index) → **Condense history** → **Route** (no-retrieval / single-step / multi-step / SQL / graph) → **Query transform** (rewrite, multi-query, HyDE, step-back, decompose) → **Hybrid retrieve** (BM25 + vector, **RRF**) + filters + **security trimming** → **Rerank** (cross-encoder / semantic ranker) → **Grade / correct** (CRAG) → Compress + order context → **Grounded generation with citations** → Groundedness check → **Evaluate** (retrieval vs. generation metrics).
    Also name-drop: **Modular RAG · agentic retrieval · Foundry IQ knowledge bases · GraphRAG local / global / DRIFT · community reports · LightRAG · Self-RAG reflection tokens · Adaptive-RAG classifier · RAG-Fusion · contextual retrieval · ColPali · text-to-SQL · Self-Route · lost-in-the-middle.**

## 2. Architecture flow — Advanced / Modular RAG reference

```
INGESTION (offline)                                         details → topics 02, 03, 05, 06
 Sources ─► Parse ─► Chunk ─► Enrich (title, headings, ACL, ctx) ─► Embed ─► Index (+ graph, SQL)

QUERY (online)                         pre-retrieval │ retrieval │ post-retrieval │ generation
 User + chat history
  └► Condense (standalone question) ─► ROUTER ─┬─ no retrieval ───────────────────────► LLM
                                               ├─ SQL / API (structured) ──┐
                                               ├─ graph (global / multi-hop)┤
                                               └─ docs: transform query    │
                                                  (rewrite·multi·HyDE·decomp)
                                                  ─► hybrid search + filters ─► RRF ─► rerank
                                                  ─► GRADE: relevant? ──no──► rewrite / web ─┐
                                                          │yes                               │
                                                          ▼                                  │
                         compress + order context ◄───────┴──────────────────────────────────┘
                          ─► LLM (grounded prompt, cite [doc#]) ─► groundedness / citation check
                          ─► answer + citations    (loop back max N times if not supported)
```

## 3. Terminology

| Term | Meaning |
|---|---|
| Pre- / post-retrieval | Optimisation before search (query side) vs. after (rerank, filter, compress) |
| Query transformation | Rewrite the user question into better search input (one or many queries) |
| HyDE | Embed an LLM-written *hypothetical answer* instead of the question [S6] |
| Multi-query / RAG-Fusion | N paraphrases → N searches → merge; Fusion merges with **RRF** [S8] |
| Step-back prompting | Ask a more general question first to retrieve principles [S7] |
| Query decomposition | Split a complex question into sub-questions (parallel or sequential) |
| Query expansion | Add synonyms, acronyms, related terms (classic IR, or LLM-generated) |
| Routing | Pick index / tool / strategy per query (semantic or LLM router) |
| Grounding / groundedness | Answer claims supported by the supplied context |
| Context compression | Drop irrelevant sentences/chunks before generation |
| Contextual retrieval | LLM-written chunk context prepended before embedding + BM25 [S9] |
| Community report | GraphRAG LLM summary of a Leiden graph community [S10] |
| Reflection tokens | Self-RAG special tokens: Retrieve, IsRel, IsSup, IsUse [S4] |
| Knowledge base (Azure) | Foundry IQ / Azure AI Search object that runs agentic retrieval over knowledge sources <span class="tag preview">PARTLY PREVIEW</span> |

## 4. Taxonomy — RAG patterns at a glance

| Pattern | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| Naive | Embed query → top-k → stuff prompt | Simple, fast, cheap | Misses keywords, no rerank, no correction | PoC, small clean corpus |
| Advanced | + query rewrite, hybrid, rerank, compression | Big quality gain, still linear | Fixed pipeline for all queries | **Production default** |
| Modular | Swappable modules + flows (route, loop, branch) | Flexible, testable per module | Orchestration complexity | Many sources / query types |
| Hybrid (struct + unstruct) | Route to text-to-SQL / API **and** doc search; merge | Exact numbers + narrative | SQL errors, schema drift, security | "Revenue for X **and** why" |
| Graph (GraphRAG, LightRAG) | Extract entities/relations → graph → communities | Global themes, multi-hop | Costly indexing; graph upkeep | Corpus-wide "themes", linked entities |
| Corrective (CRAG) | Grade retrieved docs → correct / ambiguous / incorrect → refine or web search | Robust to bad retrieval | Extra LLM calls; web = data risk | Noisy or incomplete KB |
| Self-RAG | Fine-tuned LM emits reflection tokens to retrieve / critique | Retrieves on demand, self-checks | Needs a trained model | Research; idea reused via LLM graders |
| Adaptive | Classifier routes: no / single-step / multi-step retrieval | Cost ∝ difficulty | Classifier errors | Mixed simple + complex traffic |
| Agentic | LLM agent plans, calls retrieval tools, iterates | Multi-source, multi-hop | Latency, cost, non-determinism | Complex research / analyst tasks |
| Multimodal | Retrieve images/tables/pages (verbalise or multimodal embed) | Charts, diagrams, scans | Costly parsing, hard eval | Manuals, slides, scanned docs |
| Conversational | Condense history → standalone query → RAG | Handles follow-ups | Condense errors, extra call | Any chat UX |

| Query technique | How it works | Strength | Limitation | Use when |
|---|---|---|---|---|
| Rewrite | LLM cleans / clarifies query | Cheap, fixes typos and chat refs | Can drift from intent | Always for chat |
| Multi-query / RAG-Fusion | N variants, merge (RRF) | Recall, robustness | N× search cost | Ambiguous, short queries |
| HyDE | Embed a fake answer | Bridges question ↔ document style | Hallucinated specifics bias search | Zero-shot, no labelled data |
| Step-back | Add an abstract question | Retrieves principles + specifics | Extra call | Reasoning / "why" questions |
| Decomposition | Sub-questions → retrieve each → synthesise | Multi-hop, comparisons | Latency; sequential chains | "Compare A vs. B", multi-hop |
| Expansion | Synonyms, acronyms, glossary | Lexical recall | Noise / topic drift | Jargon-heavy domains |

#### Decision tree
```
Answer from model knowledge / chit-chat?         → no retrieval (adaptive router)
Needs exact numbers from tables/DB?              → text-to-SQL / API tool (+ docs = hybrid RAG)
"Main themes across the whole corpus?"           → GraphRAG global / DRIFT / LazyGraphRAG, or summary index
Multi-hop across entities?                       → decomposition / graph local / agentic loop
Single fact in docs?                             → Advanced RAG: hybrid + rerank (+ rewrite)
  └ retrieval often weak or KB incomplete?       → add CRAG grading (+ web fallback if allowed)
Many sources, tools, iterative reasoning?        → agentic RAG (cap iterations) / Foundry IQ KB
Images, charts, scans matter?                    → multimodal RAG (verbalise or page embeddings)
Small static corpus that fits context?           → long context (+ prompt caching), skip RAG
Need style / format / domain language?           → fine-tune (still RAG for facts)
```

## 5. Key configuration parameters

| Parameter | Typical starting point | Notes |
|---|---|---|
| Retrieve k → rerank to n | k = 50 candidates → n = 3–10 to the LLM | Recall from retrieval, precision from reranker |
| RRF constant `k` | 60 [S11] | Azure AI Search hybrid uses RRF (see 07) |
| Multi-query N | 3–5 variants (+ original) | Cost ≈ N searches + 1 LLM call |
| Reranker / grader threshold | Tune on eval set | Below threshold → CRAG fallback or "I don't know" |
| Agent / correction loop cap | 2–3 iterations | Prevents runaway cost and loops |
| History window (condense) | Last 3–6 turns or a summary | Too long → topic drift; too short → lost referents |
| Context budget | 2–8k tokens of evidence | Order best chunks first/last (lost-in-the-middle [S12]) |
| Generation temperature | 0–0.3 for grounded QA | Higher → more unsupported claims |
| Azure knowledge base | reasoning effort `minimal` / `low` / `medium` <span class="tag preview">PREVIEW</span> | `minimal` = no LLM query planning (§A) |

## 6. Advantages vs. disadvantages (quick view)

| Family | ✔ | ✘ |
|---|---|---|
| Linear (Naive / Advanced) | Predictable latency, easy to debug and eval | One path for every query; no self-correction |
| Self-correcting (CRAG, Self-RAG, groundedness loop) | Catches bad retrieval and unsupported claims | +1–3 LLM calls; threshold tuning |
| Routed (Adaptive, Modular, Hybrid) | Cost and latency follow difficulty | Router is a new failure point to evaluate |
| Agentic | Multi-source, multi-hop, tool use | Highest latency/cost, hard to test, needs guardrails |
| Graph | Global and relational questions | Expensive indexing, schema/graph maintenance |

## 7. Trade-offs an architect must articulate

- **Retrieval vs. generation optimisation:** fix retrieval first (recall@k, context recall); a better LLM can't use evidence it never saw. Then tune prompt and grounding (faithfulness).
- **RAG vs. long context vs. fine-tuning:** RAG = fresh, permissioned, cited facts. Long context = simpler for small/static sets but cost per call, latency and lost-in-the-middle. Fine-tune = behaviour, format, domain language, not changing facts [S13]. Hybrid: **Self-Route** (try RAG, fall back to long context when "unanswerable") cut cost ~65% (Gemini-1.5-Pro) / ~39% (GPT-4o) at comparable quality in Li et al. [S14].
- **Agentic vs. pipeline:** autonomy and recall vs. latency, cost, determinism. Default to pipeline + router; go agentic only for queries that need it.
- **GraphRAG cost:** LLM extraction over every chunk at ingest; LazyGraphRAG defers it (Microsoft: indexing cost ≈ vector RAG) [S10].
- **Web fallback (CRAG):** better coverage vs. data exfiltration, untrusted content and prompt injection.

!!! trap "Interview traps and misconceptions"
    - "Long context makes RAG obsolete" — no: cost per query, latency, permissions, freshness, citations, and recall still drops in the middle.
    - "Fine-tune the model on our docs instead of RAG" — weak for fact injection, no citations, no per-user ACL, retrain on every change.
    - Reaching for agentic RAG first — most traffic is single-hop; route it to the cheap path.
    - HyDE as a default — hallucinated specifics can pull wrong documents; use it when queries and docs differ in style.
    - Evaluating only the final answer — you can't tell retrieval failure from generation failure.
    - Security trimming *after* the LLM — filter by ACL **at retrieval** (see 15).

## 8. Common production challenges

| Symptom | Likely cause | Fix |
|---|---|---|
| Right doc exists, never retrieved | Vocabulary mismatch, vector-only | Hybrid BM25 + vector, rewrite / expansion, contextual retrieval |
| Retrieved but answer wrong | Chunk split, noise, lost-in-the-middle | Rerank, compress, parent-child, reorder context |
| Follow-up "and for Germany?" fails | No history condensation | Condense to standalone query |
| Confident answer, no support | Weak grounding prompt, no check | "Answer only from sources", cite IDs, groundedness check, abstain |
| Summary / theme questions poor | Top-k can't cover the whole corpus | GraphRAG global, map-reduce over summaries |
| Agent latency 20 s+ | Unbounded loops, serial tool calls | Iteration cap, parallel sub-queries, adaptive routing, cache |
| Numbers from tables wrong | Text RAG over tabular data | Text-to-SQL path, table-aware chunking |
| User sees others' documents | No security trimming | ACL / group filters in the index query |

## 9. Best practices

1. **Start Advanced, not agentic:** hybrid + semantic/cross-encoder rerank + rewrite; add CRAG/routing only where eval shows failures.
2. **Separate retrieval and generation evaluation** (context recall/precision vs. faithfulness/answer relevance — see 13); build a golden set by query type.
3. **Route by query type**: no-retrieval, single-hop, multi-hop, structured (SQL), global (graph); log the route for analysis.
4. **Ground and cite:** chunk IDs in context, require citations, validate cited IDs exist, allow "I don't know".
5. **Bound agentic loops** (max iterations, timeouts, token budget) and trace every step (OpenTelemetry).
6. **Treat external/web content as untrusted** (prompt-injection shields, allow-lists).

## 10. Common interviewer questions

<div class="cols2" markdown="1">

1. Naive vs. Advanced vs. Modular RAG?
2. When would you choose agentic RAG?
3. Explain CRAG and Self-RAG.
4. How does GraphRAG answer global questions?
5. HyDE vs. multi-query vs. step-back?
6. RAG vs. long context vs. fine-tuning?
7. How do you handle follow-up questions?
8. Combine SQL data with documents?
9. Retrieval or generation — which to fix first?
10. What is agentic retrieval in Azure AI Search?

</div>

<div class="pb"></div>

<p class="meta"><b>Appendix — implementation reference.</b> Pages before this are the 5-minute scan. This appendix is for technical deep-dive rounds.</p>

## Appendix A — Frameworks, libraries, models and services

| Pattern | LangChain / LangGraph | LlamaIndex | Azure |
|---|---|---|---|
| Hybrid retrieve | `EnsembleRetriever` (classic), `AzureSearch` hybrid | `QueryFusionRetriever` | AI Search hybrid + RRF + semantic ranker |
| Multi-query / Fusion | `MultiQueryRetriever` (classic, deprecated) or LCEL | `QueryFusionRetriever(num_queries=4)` | Knowledge base query planning <span class="tag preview">PREVIEW</span> |
| HyDE | Custom LCEL chain | `HyDEQueryTransform` + `TransformQueryEngine` | Custom |
| Decomposition | LangGraph map (`Send`) | `SubQuestionQueryEngine` | Knowledge base subqueries |
| Rewrite | LCEL prompt | `QueryTransform`s | Semantic ranker `queryRewrites` <span class="tag preview">PREVIEW</span> |
| CRAG / Adaptive / Self-RAG | LangGraph `StateGraph` + conditional edges (official tutorials) | Workflows | Custom on Foundry Agent Service |
| Graph | `langchain-neo4j` | `PropertyGraphIndex` | Microsoft **GraphRAG** (open source) |
| Agentic | `create_agent` (v1) / LangGraph | Agents / Workflows | **Foundry IQ knowledge base** as agent tool (MCP) |

**Agentic retrieval in Azure AI Search (Foundry IQ)** [S15]: a **knowledge base** (renamed from *knowledge agent* in `2025-11-01-preview`) connects one or more **knowledge sources** (search index, Blob, OneLake, SharePoint, web, …) to an Azure OpenAI model. On `/retrieve` it plans subqueries, runs them in parallel (hybrid + **semantic ranker required**), merges results, and returns grounding data with references, or a synthesised answer (`outputMode`: `extractiveData` / `answerSynthesis`). **Indexed** sources are crawled into AI Search; **remote** sources are queried live.
Other names: **GraphRAG** (local / global / DRIFT search), **LazyGraphRAG**, **LightRAG** (HKU; modes `naive`, `local`, `global`, `hybrid`, `mix`), **RAGFlow**, **Haystack**, **DSPy**, **ColPali** (page-image retrieval).

!!! verify "Verify before quoting (changing fast)"
    Checked 2026-12-05 via search results (learn.microsoft.com not directly readable). Agentic retrieval: a **GA subset** in REST `2026-04-01` (reports: minimal effort / extractive only); query planning, answer synthesis, reasoning effort and some source types (SharePoint, web, Fabric, MCP) remain **preview** (`2025-11-01-preview`, `2026-08-01-preview`); portals are preview-only; an `auto` reasoning effort is in preview. Exact source-type GA status conflicts between secondary sources — check *What's new*. Semantic ranker `queryRewrites` (`generative\|count-N`, N 1–10) is preview. "Azure OpenAI On Your Data" is the older built-in RAG — confirm its status before mentioning. LangChain v1 moved `MultiQueryRetriever` / `EnsembleRetriever` to `langchain_classic`.

## Appendix B — Implementation snippets <span class="tag learn">STRENGTHEN</span>

#### Minimal hybrid RAG chain with citations (LangChain LCEL + Azure AI Search)
```python
from langchain_community.vectorstores.azuresearch import AzureSearch
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

emb = AzureOpenAIEmbeddings(azure_deployment="text-embedding-3-large")
store = AzureSearch(azure_search_endpoint=EP, azure_search_key=None, index_name="kb-chunks",
                    embedding_function=emb.embed_query)
retriever = store.as_retriever(search_type="hybrid", k=5)  # BM25 + vector, RRF-fused (or semantic_hybrid)
llm = AzureChatOpenAI(azure_deployment="gpt-4.1", temperature=0)

prompt = ChatPromptTemplate.from_template(
    "Answer ONLY from the sources. Cite as [n]. If not found, say you don't know.\n"
    "Sources:\n{ctx}\n\nQuestion: {q}")

def answer(q: str) -> str:
    docs = retriever.invoke(q)
    ctx = "\n".join(f"[{i+1}] ({d.metadata.get('source')}) {d.page_content}" for i, d in enumerate(docs))
    return (prompt | llm).invoke({"ctx": ctx, "q": q}).content
```

#### Conversational: condense follow-up into a standalone query
```python
condense = ChatPromptTemplate.from_template(
    "Rewrite the last user message as a standalone search query.\nHistory:\n{h}\nMessage: {m}")
standalone = (condense | llm).invoke({"h": history[-6:], "m": user_msg}).content
docs = retriever.invoke(standalone)
```

#### Multi-query + RRF (RAG-Fusion) and HyDE — framework-free
```python
def rrf(result_lists, k=60):                      # Cormack et al., 2009
    scores = {}
    for results in result_lists:
        for rank, d in enumerate(results):
            scores[d.id] = scores.get(d.id, 0) + 1 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)

variants = llm.invoke(f"Write 4 different search queries for: {q}. One per line.").content.split("\n")
fused_ids = rrf([retriever.invoke(v) for v in [q, *variants] if v.strip()])

hypo = llm.invoke(f"Write a short passage that answers: {q}").content   # HyDE
hyde_hits = store.similarity_search_by_vector(emb.embed_query(hypo), k=10)
```

#### LlamaIndex: fusion retriever and HyDE
```python
from llama_index.core.retrievers import QueryFusionRetriever
from llama_index.core.indices.query.query_transform import HyDEQueryTransform
from llama_index.core.query_engine import TransformQueryEngine

fusion = QueryFusionRetriever([vector_retriever, bm25_retriever], similarity_top_k=5,
                              num_queries=4, mode="reciprocal_rerank")   # num_queries=1 disables generation
hyde_engine = TransformQueryEngine(index.as_query_engine(),
                                   query_transform=HyDEQueryTransform(include_original=True))
```

#### CRAG + adaptive routing skeleton (LangGraph)
```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class S(TypedDict):
    question: str; docs: list; answer: str; tries: int

def route(s):    return "direct" if classify(s["question"]) == "simple" else "retrieve"  # adaptive
def retrieve(s): return {"docs": retriever.invoke(s["question"])}
def grade(s):    return {"docs": [d for d in s["docs"] if grader(s["question"], d) == "yes"]}
def decide(s):   return "generate" if s["docs"] or s.get("tries", 0) >= 2 else "rewrite"
def rewrite(s):  return {"question": rewriter(s["question"]), "tries": s.get("tries", 0) + 1}
def generate(s): return {"answer": rag_chain(s["question"], s["docs"])}
def direct(s):   return {"answer": llm.invoke(s["question"]).content}

g = StateGraph(S)
for name, fn in [("retrieve", retrieve), ("grade", grade), ("rewrite", rewrite),
                 ("generate", generate), ("direct", direct)]:
    g.add_node(name, fn)
g.add_conditional_edges(START, route, {"direct": "direct", "retrieve": "retrieve"})
g.add_edge("retrieve", "grade")
g.add_conditional_edges("grade", decide, {"generate": "generate", "rewrite": "rewrite"})
g.add_edge("rewrite", "retrieve")            # CRAG variant: rewrite → web_search → generate
g.add_edge("generate", END); g.add_edge("direct", END)
app = g.compile()
```

#### Azure AI Search knowledge base retrieve (REST shape, preview API) <span class="tag preview">PREVIEW</span>
```json
POST {endpoint}/knowledgebases/{kb-name}/retrieve?api-version=2025-11-01-preview
{ "messages": [ { "role": "user",
                  "content": [ { "type": "text", "text": "Compare PTO policy in UK and DE" } ] } ],
  "retrievalReasoningEffort": { "kind": "low" },
  "outputMode": "extractiveData" }
```

<div class="keep" markdown="1">

## Appendix C — Enterprise implementation example

**Scenario:** Finance + HR copilot for 20k employees: policies (PDF/SharePoint), HR data in Azure SQL, quarterly reports. Microsoft Foundry agent + Azure AI Search.

| Stage | Decision | Why |
|---|---|---|
| Ingest | Layout parsing, structure chunking, ACL groups per chunk (02, 06) | Clean, permissioned chunks |
| Condense | Last 6 turns → standalone query (small model) | Follow-ups work; cheap |
| Route | Classifier: chit-chat / policy / data (SQL) / mixed | 70% of traffic takes the single-step path |
| Policy path | Hybrid + semantic ranker, top 50 → 5, CRAG grade → rewrite once | Robust without web fallback (data stays internal) |
| Data path | Text-to-SQL on read-only views, row-level security, query allow-list | Exact numbers, no table hallucination |
| Mixed | Run both, merge with labelled sources | "Headcount in DE **and** the policy reason" |
| Generate | `gpt-4.1`, temp 0, cite `[doc#]`, abstain if no evidence | Faithfulness, auditability |
| Evaluate | Golden set per route; context recall, faithfulness, SQL exact-match (13) | Fix the failing stage, not the whole system |

</div>

**Sources** — [S1] Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks" (2020) · [S2] Gao et al., "Retrieval-Augmented Generation for LLMs: A Survey" (2023); "Modular RAG" (2024) · [S3] Yan et al., "Corrective Retrieval Augmented Generation" (arXiv 2401.15884) · [S4] Asai et al., "Self-RAG" (arXiv 2310.11511) · [S5] Jeong et al., "Adaptive-RAG" (NAACL 2024; github.com/starsuzi/Adaptive-RAG) · [S6] Gao et al., "Precise Zero-Shot Dense Retrieval without Relevance Labels" (HyDE, 2022) · [S7] Zheng et al., "Take a Step Back" (2023) · [S8] Raudaschl, "RAG-Fusion" (2023) · [S9] Anthropic, "Introducing Contextual Retrieval" (2024) · [S10] Edge et al., "From Local to Global" (GraphRAG, 2024); Microsoft Research blogs on DRIFT search and LazyGraphRAG · [S11] Cormack et al., "Reciprocal Rank Fusion" (SIGIR 2009) · [S12] Liu et al., "Lost in the Middle" (2023) · [S13] Ovadia et al., "Fine-Tuning or Retrieval?" (2023) · [S14] Li et al., "RAG or Long-Context LLMs?" (EMNLP 2024 Industry) · [S15] Microsoft Learn: Agentic retrieval overview; Create a knowledge base; Migrate agentic retrieval code; What is Foundry IQ · [S16] HKUDS/LightRAG (GitHub) · [S17] LangGraph CRAG / adaptive RAG tutorials; LlamaIndex query-transformation docs.
