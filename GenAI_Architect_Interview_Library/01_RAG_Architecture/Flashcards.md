---
topic: 01 · RAG Architecture
revision: 2026-12-05
status: COMPLETE – QA pending
---

# RAG Architecture — Flashcards

Print duplex, **flip on long edge**, 100% scale. Odd pages = questions, even pages = answers. Cut on dashed lines.
Categories: Fundamentals · Implementation · Architecture · Production · Advanced · Traps.

## Fundamentals

### Card 01 · Fundamentals
**Q:** What is RAG and what problem does it solve?
**Recall:** Retrieve · augment · generate · cite

**Answer:** Retrieval-Augmented Generation retrieves relevant evidence at query time and puts it in the prompt so the LLM answers from it. It adds fresh, private, permissioned knowledge without retraining and makes answers citable.
**Key terms:** grounding, parametric vs. non-parametric memory, citations, security trimming
**Example:** HR assistant answers "UK parental leave?" from the current policy PDF, citing section 4.2.
**Trade-off:** Answer quality is capped by retrieval quality.
**Follow-up:** Who coined it? (Lewis et al., 2020)

### Card 02 · Fundamentals
**Q:** Naive vs. Advanced vs. Modular RAG?
**Recall:** Linear · optimised · composable

**Answer:** Naive: index → retrieve top-k → generate. Advanced adds pre-retrieval (rewrite, expansion) and post-retrieval (rerank, compress) optimisation, still linear. Modular breaks RAG into swappable modules with flows: routing, branching, loops (iterative, adaptive).
**Key terms:** Gao et al. survey (2023), Modular RAG (2024), orchestration
**Example:** Advanced = hybrid + semantic ranker; Modular = router → SQL or docs → CRAG loop.
**Trade-off:** Each step up adds quality and complexity.
**Follow-up:** Where does agentic RAG fit? (LLM controls the modular flow)

### Card 03 · Fundamentals
**Q:** Name the main RAG patterns beyond Advanced RAG.
**Recall:** A-G-C-S-A-M-H

**Answer:** Agentic (LLM plans and calls retrieval tools), Graph (GraphRAG, LightRAG), Corrective (CRAG: grade then fix), Self-RAG (reflection tokens), Adaptive (route by query complexity), Multimodal (images, tables, pages), Hybrid (structured SQL + unstructured docs), Conversational (history condensation).
**Trade-off:** Each targets a specific failure mode; combine only what the eval shows you need.
**Follow-up:** Which do you use first in production? (Advanced + routing)

### Card 04 · Fundamentals
**Q:** Pre-retrieval vs. retrieval vs. post-retrieval optimisation?
**Recall:** Query side · search · after search

**Answer:** Pre-retrieval improves the query or index: rewrite, multi-query, HyDE, decomposition, routing, better chunking and metadata. Retrieval: hybrid BM25 + vector, filters, fusion. Post-retrieval: rerank, filter by score, compress, reorder, deduplicate, expand to parent.
**Techniques:** RRF, cross-encoder, semantic ranker, MMR, context compression
**Trade-off:** Pre-retrieval adds LLM calls before search; post-retrieval adds reranker latency.
**Follow-up:** Which gives the biggest gain usually? (hybrid + rerank)

### Card 05 · Fundamentals
**Q:** Retrieval optimisation vs. generation optimisation — which first?
**Recall:** Evidence before eloquence

**Answer:** Retrieval first. If the evidence isn't in the context, no model or prompt can ground the answer. Measure context recall/precision separately from faithfulness and answer relevance, then fix the failing stage.
**Key terms:** recall@k, context precision, faithfulness, answer relevance (see 13)
**Example:** Faithfulness 0.9 but correctness 0.6 → retrieval misses; context recall 0.95 but faithfulness 0.7 → prompt/grounding.
**Follow-up:** How do you build the golden set?

### Card 06 · Fundamentals
**Q:** RAG vs. long context vs. fine-tuning?
**Recall:** Facts · size · behaviour

**Answer:** RAG for fresh, permissioned, cited facts at scale. Long context for small, static corpora or whole-document reasoning, at a per-call token cost and with lost-in-the-middle. Fine-tuning for behaviour, format, tone, domain language, not for changing facts. They combine.
**Key terms:** Self-Route, prompt caching, knowledge injection
**Example:** Fine-tune tone for support replies; RAG for the current product catalogue.
**Trade-off:** Long context = simplest build, highest run cost.
**Follow-up:** Evidence on fine-tuning vs. RAG? (Ovadia et al. 2023: RAG better for new knowledge)

## Technical implementation

### Card 07 · Implementation
**Q:** What is query rewriting and when do you use it?
**Recall:** Clean · clarify · search-ready

**Answer:** An LLM (often a small model) turns the raw user message into a search-optimised query: fixes typos, expands acronyms, removes chit-chat, resolves references from chat history.
**Techniques:** LCEL prompt; Azure semantic ranker `queryRewrites` (preview, up to 10 rewrites)
**Example:** "hey whats the wfh rule 4 contractors?" → "remote work policy for contractors".
**Trade-off:** +1 LLM call; can drift from intent → keep the original query in the search too.
**Follow-up:** How do you evaluate a rewriter? (retrieval recall with vs. without)

### Card 08 · Implementation
**Q:** Explain HyDE.
**Recall:** Fake answer → embed → search

**Answer:** Hypothetical Document Embeddings: the LLM writes a plausible answer passage; you embed that passage (not the question) and search with it. Answer-to-document similarity beats question-to-document when styles differ.
**Key terms:** Gao et al. 2022, zero-shot dense retrieval, query–document asymmetry
**Techniques:** LlamaIndex `HyDEQueryTransform(include_original=True)` + `TransformQueryEngine`
**Trade-off:** Hallucinated specifics (names, numbers) can pull wrong documents; +1 LLM call.
**Follow-up:** When does HyDE hurt? (very specific factoid / ID queries)

### Card 09 · Implementation
**Q:** Multi-query retrieval vs. RAG-Fusion?
**Recall:** N variants · merge · RRF

**Answer:** Multi-query: LLM generates N paraphrases, retrieves for each and takes the union. RAG-Fusion adds Reciprocal Rank Fusion to rank the merged lists, so documents found by several variants rise to the top.
**Techniques:** RRF score = Σ 1/(k + rank), k = 60; LlamaIndex `QueryFusionRetriever(num_queries=4, mode="reciprocal_rerank")`
**Trade-off:** N× search cost and one extra LLM call for better recall on ambiguous queries.
**Follow-up:** Why RRF instead of raw scores? (scores aren't comparable across lists)

### Card 10 · Implementation
**Q:** What is step-back prompting in retrieval?
**Recall:** Abstract first

**Answer:** Generate a more general "step-back" question (the principle or concept behind the query), retrieve for both the original and step-back question, and give both contexts to the LLM.
**Key terms:** Zheng et al. 2023 (Google DeepMind), abstraction
**Example:** "Can I carry over 7 days of leave in Germany?" → step-back "What are the leave carry-over rules?"
**Trade-off:** +1 LLM call and more context tokens.
**Follow-up:** Contrast with decomposition. (abstract vs. split)

### Card 11 · Implementation
**Q:** How does query decomposition work?
**Recall:** Split · retrieve each · synthesise

**Answer:** An LLM splits a complex question into sub-questions. Independent ones run in parallel; dependent ones run sequentially, feeding earlier answers into later queries (least-to-most, IRCoT style). A final step synthesises.
**Techniques:** LlamaIndex `SubQuestionQueryEngine`; LangGraph `Send` fan-out
**Example:** "Compare 2024 travel policy in UK and US" → two sub-queries, one per country.
**Trade-off:** Latency grows with sequential hops.
**Follow-up:** How do you cap it? (max sub-queries, timeouts)

### Card 12 · Implementation
**Q:** How do you handle follow-up questions in conversational RAG?
**Recall:** Condense → standalone

**Answer:** History condensation: an LLM rewrites the latest message plus recent turns into a standalone question, which drives retrieval. Generation still sees the condensed question, history and retrieved context.
**Key terms:** standalone question, coreference, history window, summary memory
**Example:** "And in Germany?" → "What is the parental leave policy in Germany?"
**Trade-off:** Extra call and condense errors vs. broken follow-ups.
**Follow-up:** How many turns? (3–6 or a running summary)

### Card 13 · Implementation
**Q:** How do you implement hybrid RAG over structured and unstructured data?
**Recall:** Route · SQL · docs · merge

**Answer:** A router classifies the question. Numeric/aggregate parts go to text-to-SQL (or an API tool) on governed views; narrative parts go to document search. The LLM merges both with labelled sources.
**Key terms:** text-to-SQL, schema linking, read-only views, row-level security, query allow-list
**Example:** "Q3 attrition in DE and the policy behind it" → SQL + policy search.
**Trade-off:** SQL generation errors and injection risk; needs schema descriptions and evaluation (execution accuracy).
**Follow-up:** How do you secure generated SQL?

### Card 14 · Implementation
**Q:** Sketch a CRAG graph in LangGraph.
**Recall:** Retrieve · grade · decide · rewrite/web · generate

**Answer:** `StateGraph` nodes: retrieve → grade_documents (LLM yes/no per doc) → conditional edge: all relevant → generate; otherwise transform_query → web_search (or re-retrieve) → generate. State holds question, documents, generation, loop count.
**Techniques:** `add_conditional_edges`, structured-output grader, Tavily/Bing web tool
**Trade-off:** One grading call per document; batch or use a small model.
**Follow-up:** How do you prevent infinite loops? (counter in state, max tries)

## Architecture

### Card 15 · Architecture
**Q:** Explain Corrective RAG (CRAG).
**Recall:** Evaluator · 3 actions · refine · web

**Answer:** A lightweight retrieval evaluator (fine-tuned T5-large) scores retrieved documents. Correct → refine via decompose-then-recompose (keep relevant strips). Incorrect → discard, use web search. Ambiguous → combine both.
**Key terms:** Yan et al. 2024, confidence thresholds, knowledge refinement
**Example:** Internal KB lacks a new regulation → evaluator says Incorrect → web search on allow-listed sites.
**Trade-off:** Robustness vs. extra calls; web search brings data-leakage and injection risk.
**Follow-up:** Enterprise version without web? (rewrite + re-retrieve, or abstain)

### Card 16 · Architecture
**Q:** Explain Self-RAG.
**Recall:** Reflection tokens

**Answer:** One LM is trained to emit reflection tokens: Retrieve (retrieve or not), IsRel (passage relevant?), IsSup (claim supported?), IsUse (useful answer?). At inference it retrieves on demand and uses token probabilities to rank candidate segments.
**Key terms:** Asai et al. 2023, critic model, on-demand retrieval, segment-level beam search
**Trade-off:** Needs a fine-tuned model; in practice teams mimic it with LLM graders in LangGraph.
**Follow-up:** CRAG vs. Self-RAG? (external evaluator + corrective actions vs. self-reflective trained LM)

### Card 17 · Architecture
**Q:** What is Adaptive RAG?
**Recall:** Complexity → strategy

**Answer:** A small classifier predicts query complexity and routes: no retrieval (simple/parametric), single-step retrieval, or multi-step iterative retrieval. Cost and latency follow difficulty.
**Key terms:** Jeong et al., NAACL 2024; T5-large classifier; silver labels; IRCoT for multi-step
**Example:** "What does PTO stand for?" → no retrieval; "Compare benefits across 3 countries" → multi-step.
**Trade-off:** Misrouted hard queries lose quality → bias the router toward retrieval.
**Follow-up:** LLM router vs. trained classifier? (flexibility vs. latency/cost)

### Card 18 · Architecture
**Q:** What makes RAG "agentic"?
**Recall:** LLM decides when, where, how often

**Answer:** An agent (ReAct / planner) treats retrieval as tools: it decides whether to search, which source, how to reformulate, and when evidence is sufficient, looping until done. Supports multi-source, multi-hop and tool use.
**Key terms:** tool calling, planner-executor, reflection, iteration cap
**Example:** Agent with tools `search_policies`, `query_hr_db`, `web_search`; Foundry IQ knowledge base exposed via MCP.
**Trade-off:** Highest latency and cost, least deterministic, harder to evaluate (trajectory eval).
**Follow-up:** When not to use it? (single-hop FAQ traffic)

### Card 19 · Architecture
**Q:** How does Microsoft GraphRAG index a corpus?
**Recall:** Extract · graph · Leiden · reports

**Answer:** An LLM extracts entities, relationships and claims from chunks, builds a knowledge graph, clusters it hierarchically with Leiden community detection, and writes a summary ("community report") per community at each level.
**Key terms:** Edge et al. 2024 "From Local to Global", community hierarchy, entity descriptions
**Trade-off:** Many LLM calls at index time; expensive to rebuild on churn.
**Follow-up:** How is it queried? (local / global / DRIFT)

### Card 20 · Architecture
**Q:** GraphRAG local vs. global vs. DRIFT search?
**Recall:** Entity · map-reduce · hybrid

**Answer:** Local: start from entities matching the query, fan out to neighbours, relationships and source chunks — specific entity questions. Global: map-reduce over community reports — corpus-wide "themes" questions. DRIFT: start with top-k community reports for a primer answer plus follow-up questions, then answer them with local search.
**Trade-off:** Global search is costly; DRIFT trades some cost for local-search detail.
**Follow-up:** Cheaper alternative? (LazyGraphRAG)

### Card 21 · Architecture
**Q:** What are LazyGraphRAG and LightRAG?
**Recall:** Defer summaries · dual-level

**Answer:** LazyGraphRAG (Microsoft) skips up-front LLM summarisation; indexing cost ≈ vector RAG, and work happens at query time. LightRAG (HKU) builds an entity–relation graph with dual-level retrieval: low-level (entities) and high-level (relations/themes); modes `naive`, `local`, `global`, `hybrid`, `mix`, with incremental updates.
**Trade-off:** Cheaper indexing vs. less pre-computed global structure.
**Follow-up:** When is graph RAG worth it at all? (relational / global questions)

### Card 22 · Architecture
**Q:** How do you build multimodal RAG?
**Recall:** Verbalise · or embed images

**Answer:** Option 1: parse figures/tables, have a vision LLM caption them (verbalisation), index the text with a link to the image. Option 2: multimodal embeddings for images and text in one vector space. Option 3: page-image retrieval (ColPali late interaction). Send retrieved images to a vision-capable LLM.
**Key terms:** image verbalisation, multimodal embeddings, ColPali
**Trade-off:** Captioning cost at ingest vs. weaker cross-modal embeddings.
**Follow-up:** How do you cite an image? (page + bounding box)

### Card 23 · Architecture
**Q:** What is Modular RAG's main architectural idea?
**Recall:** Modules + operators + flows

**Answer:** RAG as a reconfigurable system: modules (search, memory, routing, rewrite, rerank, fusion, predict, task adapter) wired by flow patterns — linear, conditional (routing), branching (parallel), and loop (iterative, recursive, adaptive).
**Key terms:** Gao et al. "Modular RAG" (2024), orchestration, LEGO-style composition
**Example:** LangGraph graph where each node is a module and edges encode the flow.
**Trade-off:** Flexibility vs. operational and evaluation complexity.
**Follow-up:** How do you test modules? (per-module eval + end-to-end)

### Card 24 · Architecture
**Q:** What is agentic retrieval in Azure AI Search / Foundry IQ?
**Recall:** Knowledge base · sources · plan · subqueries

**Answer:** A knowledge base (formerly "knowledge agent") links knowledge sources (search indexes, Blob, OneLake, SharePoint, web…) to an Azure OpenAI model. `/retrieve` plans subqueries, runs them in parallel with hybrid search and semantic ranking, merges results and returns grounding data with references or a synthesised answer.
**Key terms:** `retrievalReasoningEffort` (minimal/low/medium), `outputMode`, indexed vs. remote sources
**Trade-off:** Managed multi-query vs. preview API churn; LLM cost per query.
**Follow-up:** What's GA? (subset in 2026-04-01; verify)

## Production engineering

### Card 25 · Production
**Q:** How do you enforce grounding and citations?
**Recall:** IDs · instruct · validate · abstain

**Answer:** Number each chunk with a source ID in the prompt, instruct "answer only from sources, cite [n], say I don't know otherwise", validate that cited IDs exist and claims are supported (groundedness check), and render citations with links.
**Techniques:** groundedness detection (Azure AI Content Safety), LLM-as-judge faithfulness, structured output with citation fields
**Trade-off:** Strict grounding raises abstentions; tune with users.
**Follow-up:** Sentence-level vs. answer-level citations?

### Card 26 · Production
**Q:** What is contextual retrieval and what did it achieve?
**Recall:** Chunk context → embed + BM25

**Answer:** An LLM writes a short document-aware context for each chunk; it is prepended before embedding and before BM25 indexing. Anthropic reported failed top-20 retrievals down 35% (contextual embeddings), 49% (+ contextual BM25), 67% (+ reranking) on their tests.
**Techniques:** prompt caching to cut ingest cost (see 02)
**Trade-off:** One LLM call per chunk at ingest; re-index needed.
**Follow-up:** Why does BM25 benefit? (context adds missing entity terms)

### Card 27 · Production
**Q:** Your RAG answers are slow (8 s). Where do you cut?
**Recall:** Profile each stage

**Answer:** Trace every stage. Typical fixes: skip rewrite/HyDE for simple queries (adaptive routing), run sub-queries in parallel, smaller model for rewrite/grading, cap rerank candidates, cache embeddings and answers (semantic cache), stream tokens, reduce context tokens.
**Key terms:** time-to-first-token, semantic caching, OpenTelemetry spans
**Trade-off:** Each removed step may cost recall — re-run the eval.
**Follow-up:** Which stage is usually slowest? (LLM generation, then agent loops)

### Card 28 · Production
**Q:** How do you secure enterprise RAG retrieval?
**Recall:** Trim at query time

**Answer:** Store ACL group IDs per chunk and filter at retrieval with the user's groups (security trimming); use Entra ID and managed identity; never rely on the LLM to hide content. For SQL paths: read-only views and row-level security. Treat retrieved text as untrusted (indirect prompt injection).
**Key terms:** security filters, document-level access, Prompt Shields
**Trade-off:** ACL sync lag vs. query-time permission checks.
**Follow-up:** What if permissions change hourly? (incremental ACL sync, see 05/15)

### Card 29 · Production
**Q:** How do you evaluate a RAG system briefly?
**Recall:** Retrieval · generation · end-to-end

**Answer:** Golden set by query type. Retrieval: recall@k, MRR/nDCG, context precision/recall. Generation: faithfulness/groundedness, answer relevance, correctness. System: latency, cost, abstention rate. Run in CI as gates; sample production traffic online.
**Techniques:** RAGAS, Azure AI Evaluation SDK / Foundry evaluations, LangSmith (deep dive → 13)
**Trade-off:** LLM-as-judge is cheap but biased — calibrate against humans.
**Follow-up:** How do you build the golden set?

### Card 30 · Production
**Q:** Retrieved context is right but the answer ignores it. Why?
**Recall:** Order · noise · prompt · model

**Answer:** Likely too much noisy context, key chunk buried mid-prompt (lost-in-the-middle), weak grounding instructions, or the model preferring parametric knowledge. Fix: rerank and keep fewer chunks, put the best first/last, compress, stronger instructions, lower temperature, groundedness check.
**Key terms:** context compression, faithfulness, knowledge conflict
**Follow-up:** How do you detect it automatically? (faithfulness metric)

## Advanced concepts

### Card 31 · Advanced
**Q:** What is Self-Route?
**Recall:** RAG first, long context fallback

**Answer:** From Li et al. (EMNLP 2024 Industry): the model first answers with RAG and may declare the question "unanswerable"; only then is the full long context used. Reported cost cut ~65% (Gemini-1.5-Pro) and ~39% (GPT-4o) at performance comparable to long context.
**Key terms:** long-context LLM, routing by self-reflection
**Trade-off:** Long-context fallback is slow and costly for the hard tail.
**Follow-up:** Their main finding? (LC beats RAG when resourced, at much higher cost)

### Card 32 · Advanced
**Q:** How do you design a query router?
**Recall:** Rules · embeddings · LLM · classifier

**Answer:** Options: keyword rules; semantic router (embed query, nearest route exemplars); LLM with structured output; trained small classifier. Output: route + confidence. Low confidence → safe default (full retrieval). Log routes and evaluate routing accuracy.
**Techniques:** structured output (Pydantic), LangGraph conditional edges
**Trade-off:** LLM router = flexible, +latency; classifier = fast, needs labels.
**Follow-up:** How do you get training labels? (silver labels from which strategy succeeded, as Adaptive-RAG did)

### Card 33 · Advanced
**Q:** Query expansion — classic vs. LLM?
**Recall:** Synonyms · PRF · generated terms

**Answer:** Classic IR: synonym lists, acronym glossaries, pseudo-relevance feedback (add terms from top results). LLM-based: generate related terms or a pseudo-document (query2doc / HyDE-like) and append to the BM25 query.
**Key terms:** pseudo-relevance feedback, synonym maps (Azure AI Search), query2doc
**Trade-off:** Recall up, precision down via topic drift — rerank after.
**Follow-up:** Where do synonym maps live in Azure? (index-level synonym maps)

### Card 34 · Advanced
**Q:** How do you order and compress context?
**Recall:** Fewer · best at edges · strip noise

**Answer:** After reranking, keep the top n by score threshold, deduplicate, expand to parents if needed, then compress (extract relevant sentences or LLM summarise). Put the strongest evidence at the start and end of the context (lost-in-the-middle).
**Techniques:** `LongContextReorder`, `ContextualCompressionRetriever`, LLMLingua
**Trade-off:** Compression can drop needed facts; measure context recall afterwards.
**Follow-up:** Compression vs. bigger context window?

### Card 35 · Advanced
**Q:** Iterative vs. recursive vs. adaptive retrieval?
**Recall:** Repeat · refine · decide

**Answer:** Iterative: retrieve → generate → use output to retrieve again (e.g. ITER-RETGEN, IRCoT interleaving). Recursive: progressively refine/decompose the query or drill into hierarchical indexes. Adaptive: the model or router decides whether and when to retrieve (Self-RAG, FLARE, Adaptive-RAG).
**Trade-off:** More hops → better multi-hop recall, more latency and error compounding.
**Follow-up:** How do you stop? (sufficiency check, max hops)

## Interview traps and follow-ups

### Card 36 · Traps
**Q:** "1M-token context windows make RAG obsolete." Respond.
**Recall:** Cost · latency · ACL · freshness

**Answer:** No. Per-query cost and latency scale with tokens; corporate corpora exceed any window; per-user permissions need filtering; recall degrades for mid-context facts; citations are harder. Long context complements RAG: put better, larger retrieved context in it.
**Key terms:** lost-in-the-middle, prompt caching, Self-Route
**Trade-off:** For a small static corpus, long context + caching can be the simpler choice.
**Follow-up:** When would you skip RAG?

### Card 37 · Traps
**Q:** "Let's fine-tune the model on our documents instead of RAG."
**Recall:** Behaviour, not facts

**Answer:** Fine-tuning is unreliable for injecting new facts, can't cite sources, can't enforce per-user access and must be redone when docs change. Use it for style, format, domain language or tool-use behaviour, combined with RAG for facts.
**Key terms:** knowledge injection, catastrophic forgetting, RAFT
**Example:** Ovadia et al. 2023: RAG consistently beat unsupervised fine-tuning for knowledge injection.
**Follow-up:** What is RAFT? (fine-tune to use retrieved docs and ignore distractors)

### Card 38 · Traps
**Q:** "We'll make everything agentic for best quality."
**Recall:** Route; cheapest path that passes

**Answer:** Most traffic is single-hop; an agent adds several LLM calls, latency, cost and non-determinism. Use an Advanced RAG pipeline with a router; escalate only complex or multi-source queries to an agentic loop with iteration caps and tracing.
**Key terms:** adaptive routing, iteration cap, trajectory evaluation
**Trade-off:** Agentic wins on multi-hop recall; pipeline wins on SLOs.
**Follow-up:** How would you measure that the agent is worth it? (A/B on hard-query slice)

### Card 39 · Traps
**Q:** "GraphRAG is better than vector RAG." True?
**Recall:** Depends on question type

**Answer:** Only for some questions. GraphRAG shines on global sense-making and multi-hop entity questions; for single-fact lookups vector/hybrid RAG is cheaper and as good. Graph indexing costs many LLM calls and must be maintained under churn.
**Key terms:** global vs. local questions, LazyGraphRAG, comprehensiveness/diversity metrics
**Trade-off:** Indexing cost vs. global answer quality.
**Follow-up:** How would you decide? (eval by question type)

### Card 40 · Traps
**Q:** The answer is wrong — retrieval or generation problem? How do you tell?
**Recall:** Look at the context first

**Answer:** Inspect the retrieved context for failing cases. Answer absent → retrieval (recall@k, context recall low): fix chunking, hybrid, rewrite, rerank. Answer present but ignored or distorted → generation (faithfulness low): fix prompt, ordering, compression, model.
**Key terms:** error attribution, component-level eval, tracing
**Trade-off:** Component metrics need labelled relevant chunks — more effort.
**Follow-up:** Which metric when no labels? (LLM-judged context relevance)
