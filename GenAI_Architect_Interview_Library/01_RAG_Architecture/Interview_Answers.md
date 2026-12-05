---
topic: 01 · RAG Architecture
revision: 2026-12-05
status: COMPLETE
---

# RAG Architecture — Interview Answer Playbook

Each question has three levels: **L1** (30 s) answers the question; **L2** (2 min) adds implementation and trade-offs; **L3** is for Principal-level follow-ups.
Speak L1 first, and go deeper only when the interviewer asks.

## Q1. "Walk me through how you would architect an enterprise RAG system."

!!! keywords "Keyword checklist before you speak"
    Requirements → ingestion (parse, chunk, enrich, ACL) → hybrid index → condense → route → query transform → hybrid + RRF → rerank → grade → grounded prompt + citations → groundedness check → eval gates → tracing, cost, security.

!!! l1 "Level 1 — 30-second answer"
    I separate it into an offline ingestion pipeline and an online query pipeline. Ingestion parses documents with layout awareness, chunks by structure, enriches with metadata and ACLs, and indexes text and vectors together. At query time I condense chat history, route by query type, run hybrid search with reranking and security filters, and generate a grounded answer with citations. Retrieval and generation are evaluated separately against a golden set before every release.

!!! l2 "Level 2 — 2-minute answer"
    **1. Requirements.** Sources, volume and churn, users and permissions, query types (factoid, procedural, analytical, global), latency SLO, cost per query, residency.

    **2. Ingestion.** Layout parsing → structure-aware chunking with parent-child (02) → enrichment: title, heading path, `acl_groups`, dates → embeddings (03) → Azure AI Search index with text + vector fields (05). Incremental, idempotent, versioned.

    **3. Query pipeline (Advanced RAG).**

    - Condense follow-ups into a standalone question.
    - Router: no retrieval / docs / SQL / multi-step.
    - Hybrid BM25 + vector fused with RRF, security filter, semantic ranker or cross-encoder rerank (07).
    - Grade or threshold the results; abstain if nothing relevant.

    **4. Generation.** Numbered sources in the prompt, "answer only from sources, cite [n]", temperature 0, groundedness check before returning.

    **5. Operate.** Golden set per query type; context recall, faithfulness and answer relevance as CI gates (13); OpenTelemetry tracing per stage; token and cost dashboards; prompt-injection shields (15).

    **Trade-off to state:** I start with this linear pipeline and add CRAG loops or agentic retrieval only for query slices where the eval shows failures, because every extra step costs latency.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Why hybrid and not vector-only?"** Vectors miss exact tokens: product codes, policy IDs, names. BM25 misses paraphrase. RRF fuses ranks without calibrating scores; a reranker then fixes precision. In Microsoft's Azure AI Search tests, hybrid + semantic ranker beat either retriever alone (details in 07).

    **"How do you handle permissions?"** ACL group IDs per chunk, filtered at query time with the user's Entra groups. The LLM never sees what the user can't see. Permission changes flow through incremental indexing.

    **"How would you scale to 10M documents?"** Partition by tenant or domain, tune HNSW and quantization (04), use incremental indexing, add a semantic cache, and route simple queries to a smaller model.

#### Architecture sketch (draw this on the whiteboard)
```
Sources → Parse (layout) → Chunk (structure + parent) → Enrich (meta, ACL) → Embed → AI Search
User → Condense → Router ─┬─ direct LLM
                          ├─ SQL tool (views, RLS)
                          └─ Hybrid (BM25+HNSW, RRF) + ACL filter → Rerank → Grade
                                → LLM (cite [n], temp 0) → Groundedness check → Answer
Tracing + eval gates + cost dashboard around every stage
```

## Q2. "Naive, Advanced, Modular and Agentic RAG — what's the difference, and which do you use?"

!!! keywords "Keyword checklist before you speak"
    Naive (retrieve-read) → Advanced (pre/post-retrieval) → Modular (modules + flows: route, branch, loop) → Agentic (LLM-controlled tools) → cost/latency vs. recall → route to cheapest path.

!!! l1 "Level 1 — 30-second answer"
    Naive RAG is embed, top-k, stuff the prompt. Advanced RAG adds pre-retrieval optimisation like rewriting and post-retrieval steps like reranking and compression, still in one linear pipeline. Modular RAG makes the pipeline composable with routing, branching and loops. Agentic RAG hands control of that flow to an LLM that decides when and where to retrieve. In production I default to Advanced RAG with a router, and escalate only complex queries to agentic loops.

!!! l2 "Level 2 — 2-minute answer"
    **1. Naive.** Fails on vocabulary mismatch, noise, multi-hop and follow-ups. Fine for a PoC.

    **2. Advanced.** Query rewrite, hybrid search, reranking, context compression, parent expansion. The biggest quality gain per unit of complexity.

    **3. Modular** (Gao et al. 2024). Modules such as search, memory, routing, fusion and rerank, wired as linear, conditional, branching or loop flows. CRAG, Adaptive-RAG and Self-RAG are specific loop and routing flows.

    **4. Agentic.** A ReAct or planner agent with retrieval tools across sources, iterating until evidence is sufficient. Highest recall on multi-hop and multi-source questions; highest latency, cost and variance.

    **5. Decision.** Profile the query mix. If 80% are single-hop, the router sends them down the Advanced path, and only the remainder goes to decomposition or an agent with an iteration cap.

    **Trade-off to state:** autonomy improves recall on hard queries but makes behaviour less predictable and harder to test, so agentic paths need trajectory evaluation and tracing.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How does Azure support agentic retrieval?"** Azure AI Search knowledge bases (Foundry IQ) plan subqueries with an LLM, run them in parallel with hybrid search and the semantic ranker, and return merged grounding data with references. Agents in Foundry consume the knowledge base as a tool, including via MCP. Much of this is still preview, so I check API versions before committing.

    **"How do you evaluate an agentic RAG system?"** Beyond answer metrics: tool-call accuracy, number of steps, trajectory compared with a reference, and cost per task. Regression-test on fixed seeds and traces (see 11, 13).

## Q3. "Explain Corrective RAG and Self-RAG. Would you use them in production?"

!!! keywords "Keyword checklist before you speak"
    CRAG: retrieval evaluator → Correct / Ambiguous / Incorrect → decompose-then-recompose → web search · Self-RAG: reflection tokens Retrieve, IsRel, IsSup, IsUse → on-demand retrieval → LangGraph graders as practical version.

!!! l1 "Level 1 — 30-second answer"
    Both add self-correction. CRAG puts a lightweight evaluator after retrieval: if documents are relevant it refines them, if not it falls back to web search, and if unsure it does both. Self-RAG trains the model itself to emit reflection tokens that decide whether to retrieve and whether passages and claims are relevant and supported. In production I implement the ideas with LLM graders in LangGraph, without web fallback for confidential data.

!!! l2 "Level 2 — 2-minute answer"
    **1. CRAG (Yan et al. 2024).** A fine-tuned T5-large evaluator scores query–document relevance. Above the upper threshold → Correct → knowledge refinement (split into strips, keep relevant ones, recompose). Below the lower threshold → Incorrect → discard and use web search with a rewritten query. In between → Ambiguous → both.

    **2. Self-RAG (Asai et al. 2023).** One LM generates reflection tokens: `Retrieve`, `IsRel`, `IsSup`, `IsUse`. It retrieves only when needed and ranks candidate segments by these signals.

    **3. Production version.** LangGraph `StateGraph`: retrieve → grade documents (small model, structured yes/no) → conditional edge: generate, or rewrite and re-retrieve (max 2 loops) → generate → hallucination grader (is it grounded?) → answer grader (does it answer?) → return or retry.

    **4. Cost control.** Batch grading, small grader model, grade only top-n after reranking.

    **Trade-off to state:** each grader adds a call and latency; I apply the loop only to routes where eval shows retrieval misses, and I keep web fallback off for confidential corpora unless allow-listed.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Isn't a reranker threshold the same as CRAG grading?"** Close. A reranker score threshold is a cheap evaluator. CRAG adds the corrective action: rewrite, alternative source, or abstain.

    **"How do you set thresholds?"** On a labelled set, plot answer correctness against grader score and pick thresholds that balance abstention rate against wrong-answer rate. Re-check them when the model or corpus changes.

    **"Risks of web fallback?"** Data leakage in the query, untrusted content and indirect prompt injection. Mitigate with domain allow-lists, query sanitisation and content safety.

#### Architecture sketch (draw this on the whiteboard)
```
question → retrieve → grade docs ─ relevant ─► generate → grounded? ─ yes ─► useful? ─ yes ─► answer
                         │ none/weak               │ no                  │ no
                         ▼                         ▼                     ▼
                   rewrite query ◄──────────── regenerate        rewrite query (max N loops)
                         └─► re-retrieve  (or web search if allowed)
```

## Q4. "When would you use GraphRAG, and how does it work?"

!!! keywords "Keyword checklist before you speak"
    Entity + relationship extraction → knowledge graph → Leiden communities → community reports → local / global / DRIFT search → LazyGraphRAG · LightRAG → indexing cost → global vs. local questions.

!!! l1 "Level 1 — 30-second answer"
    GraphRAG is for questions that top-k chunk retrieval can't answer: corpus-wide themes and multi-hop relationships. Microsoft's GraphRAG uses an LLM to extract entities and relationships, clusters the graph into hierarchical communities with Leiden, and writes a summary per community. Global search map-reduces over those summaries; local search starts from matching entities. It's expensive to index, so I use it only for the question types where vector RAG fails.

!!! l2 "Level 2 — 2-minute answer"
    **1. Index.** Chunk → LLM extracts entities, relations, claims → graph → Leiden hierarchical communities → community reports at each level → embeddings for entities and reports.

    **2. Query modes.**

    - **Local:** entity match → neighbours, relationships, source chunks → answer. For "What did supplier X change?"
    - **Global:** map over community reports, reduce to an answer. For "What are the main risk themes?"
    - **DRIFT:** top-k community reports give a primer answer and follow-up questions, then local search refines.

    **3. Cheaper options.** LazyGraphRAG defers summarisation to query time (Microsoft reports indexing cost similar to vector RAG). LightRAG uses dual-level retrieval with incremental updates.

    **4. Decision.** Run an eval by question type; add graph only if global/multi-hop slices fail with hybrid RAG.

    **Trade-off to state:** big LLM indexing bill and graph maintenance under churn, in exchange for global sense-making answers.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Graph DB or not?"** Microsoft GraphRAG stores outputs as tables (Parquet) and can use a vector store; a graph database (Neo4j, Cosmos DB for Apache Gremlin) helps when you also need live Cypher/Gremlin traversal and updates.

    **"How do you evaluate global answers?"** No single ground truth. The GraphRAG paper used LLM pairwise judgement on comprehensiveness, diversity and empowerment. I add human review on a sample.

    **"Alternative without a graph?"** Hierarchical summaries (RAPTOR-style tree) or map-reduce summarisation over documents.

## Q5. "Explain query transformation techniques. When would you use each?"

!!! keywords "Keyword checklist before you speak"
    Rewrite · condense · multi-query · RAG-Fusion (RRF) · HyDE · step-back · decomposition (parallel / sequential) · expansion · routing · cost = extra LLM call + N searches · measure recall gain.

!!! l1 "Level 1 — 30-second answer"
    Query transformation turns the user's words into better search input. Rewriting cleans and clarifies; multi-query and RAG-Fusion search several paraphrases and fuse with RRF; HyDE embeds a hypothetical answer; step-back adds a more general question; decomposition splits multi-part questions. Each costs an LLM call, so I apply them by query type and keep only those that raise retrieval recall on my eval set.

!!! l2 "Level 2 — 2-minute answer"
    **1. Rewrite / condense:** always in chat. Cheap small model.

    **2. Multi-query / RAG-Fusion:** short or ambiguous queries. 3–5 variants plus the original, fused with RRF (k = 60). Cost: N searches.

    **3. HyDE:** when questions and documents differ in style (short questions vs. long technical prose) and there is no labelled data. Avoid for ID or number lookups.

    **4. Step-back:** "why" and reasoning questions where principles live in different chunks from specifics.

    **5. Decomposition:** comparisons and multi-hop. Parallel when independent (LangGraph `Send`), sequential when each step needs the previous answer.

    **6. Expansion:** synonym maps and acronym glossaries for jargon-heavy domains.

    **Implementation:** LlamaIndex `QueryFusionRetriever`, `HyDEQueryTransform`, `SubQuestionQueryEngine`; LangChain LCEL chains; Azure semantic ranker query rewrites (preview) or knowledge-base query planning.

    **Trade-off to state:** latency and cost vs. recall; transformations can drift from user intent, so I always keep the original query in the set.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How do you prove a transformation helps?"** A/B on the golden set: recall@k and context recall with and without it, per query type, plus latency p95.

    **"Why does HyDE work?"** Dense retrievers compare query and document vectors; a hypothetical answer looks like a document, so it lands closer to real answer passages. The encoder's bottleneck filters out the hallucinated details somewhat, but not fully.

## Q6. "RAG, long context or fine-tuning — how do you decide?"

!!! keywords "Keyword checklist before you speak"
    Facts vs. behaviour · freshness · corpus size · ACL · citations · cost per query · lost-in-the-middle · prompt caching · Self-Route · RAFT · combine.

!!! l1 "Level 1 — 30-second answer"
    I ask whether the gap is knowledge or behaviour. Changing, private, permissioned knowledge that needs citations goes to RAG. A small, stable document set that fits in context can use long context with prompt caching. Fine-tuning is for behaviour: format, tone, domain language, tool use. They combine. Long-context studies show it can beat RAG when resourced, but at a much higher cost, so hybrids like Self-Route make sense.

!!! l2 "Level 2 — 2-minute answer"
    **1. Decision factors.** Corpus size vs. window; update frequency; per-user permissions; citation needs; cost per query × volume; latency SLO.

    **2. RAG.** Large or changing corpora, ACLs, audit. Cost: retrieval infrastructure and engineering.

    **3. Long context.** Few documents, whole-document reasoning (a contract review). Watch token cost, latency, lost-in-the-middle. Prompt caching cuts repeated-prefix cost.

    **4. Fine-tuning.** Output style, structured formats, domain vocabulary, smaller cheaper model distilled from a larger one. Weak for injecting facts (Ovadia et al. 2023).

    **5. Hybrids.** Self-Route: RAG first, long context when the model says "unanswerable" — cost down ~65% (Gemini-1.5-Pro) / ~39% (GPT-4o) in Li et al. 2024. RAFT: fine-tune the model to use retrieved documents and ignore distractors.

    **Trade-off to state:** long context minimises engineering but maximises run cost; RAG is the reverse.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Can long context replace retrieval for a 500-page manual?"** Possibly, with caching, if traffic is low. I would test accuracy on mid-document facts and compare cost per 1,000 queries against RAG.

    **"Fine-tune embeddings instead of the LLM?"** Often the better lever for domain retrieval: fine-tune or adapt the embedding model / reranker on query–passage pairs (03, 07).

## Q7. "How would you combine structured data in SQL with unstructured documents?"

!!! keywords "Keyword checklist before you speak"
    Router → text-to-SQL (schema linking, few-shot, views) → validation (read-only, allow-list, RLS) → doc retrieval → merge with labelled sources → execution accuracy eval.

!!! l1 "Level 1 — 30-second answer"
    I route by intent. Questions needing exact numbers or aggregates go to a text-to-SQL tool over governed, read-only views; explanatory questions go to document retrieval; mixed questions use both and the LLM merges the results with labelled sources. Generated SQL is validated, executed with the user's identity and row-level security, and evaluated on execution accuracy.

!!! l2 "Level 2 — 2-minute answer"
    **1. Router.** LLM with structured output: `sql`, `docs` or `both`, plus extracted entities.

    **2. Text-to-SQL.** Schema linking (retrieve relevant tables and column descriptions from a schema index), few-shot examples of similar questions, generate SQL, validate (parse, SELECT-only, table allow-list, LIMIT), execute under the user's identity, retry once on error.

    **3. Documents.** Standard hybrid RAG path.

    **4. Merge.** Prompt with two labelled blocks — "Data (SQL result)" and "Sources" — and require that numbers come only from the data block.

    **5. Evaluate.** Execution accuracy on a question–SQL golden set; faithfulness for the narrative part.

    **Trade-off to state:** text-to-SQL is flexible but risky; for frequent questions, predefined parameterised queries or a semantic layer exposed as tools are safer.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"How do you stop SQL injection or data leakage?"** Read-only credentials, views instead of base tables, row-level security, query parsing and allow-lists, timeouts and row limits, and audit logs.

    **"Agentic alternative?"** An agent with tools `query_sql` and `search_docs` decides the order. Good for exploratory analytics, with an iteration cap.

## Q8. "Your RAG chatbot gives wrong or unsupported answers in production. How do you debug it?"

!!! keywords "Keyword checklist before you speak"
    Collect failures → trace → classify: routing / retrieval / ranking / generation → context recall vs. faithfulness → targeted fix → regression set → CI gate.

!!! l1 "Level 1 — 30-second answer"
    I collect failing conversations with full traces and classify each failure by stage: wrong route, evidence not retrieved, retrieved but ranked low, or present but ignored or distorted by the model. Retrieval failures get hybrid search, rewriting, chunking or reranking fixes; generation failures get prompt, context ordering, grounding checks or a stronger model. Every failure is added to the regression set.

!!! l2 "Level 2 — 2-minute answer"
    **1. Observe.** Tracing per stage: condensed query, route, retrieved IDs and scores, final prompt, answer, user feedback.

    **2. Attribute.**

    - Evidence absent → retrieval: vocabulary mismatch (add BM25, expansion), chunk split (parent-child), stale index, ACL filter too strict.
    - Evidence ranked low → reranker, k too small.
    - Evidence present, answer wrong → noise, lost-in-the-middle, weak instructions, knowledge conflict.
    - Follow-up failures → history condensation.

    **3. Fix and verify.** One change at a time, measured on the golden set plus new failure cases.

    **4. Guard.** Groundedness check and abstention, so unsupported answers become "I don't know" plus sources.

    **Trade-off to state:** stricter grounding lowers hallucination but raises abstentions; agree the balance with the business owner.

!!! l3 "Level 3 — Deep-dive follow-ups"
    **"Which metrics on a dashboard?"** Groundedness/faithfulness on sampled traffic, abstention rate, thumbs-down rate, retrieval hit rate on labelled samples, latency p95, cost per answer.

    **"Hallucination despite correct context?"** Lower temperature, shorter focused context, explicit citation requirement, structured output with citation fields, and a post-generation groundedness check that blocks or regenerates.
