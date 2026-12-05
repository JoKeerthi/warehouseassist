| Term | Definition | Topic |
|---|---|---|
| RAG (Retrieval-Augmented Generation) | Retrieve evidence at query time and condition the LLM on it (Lewis et al., 2020) | 01 |
| Naive RAG | Index → embed query → top-k → stuff prompt → generate; no optimisation | 01 |
| Advanced RAG | RAG with pre-retrieval (rewrite, expansion) and post-retrieval (rerank, compress) steps | 01 |
| Modular RAG | RAG as swappable modules wired by linear, conditional, branching or loop flows (Gao et al., 2024) | 01 |
| Agentic RAG | An LLM agent decides when, where and how often to retrieve, using retrieval as tools | 01 |
| Corrective RAG (CRAG) | Retrieval evaluator grades docs → Correct / Ambiguous / Incorrect → refine or web search (Yan et al., 2024) | 01 |
| Self-RAG | LM trained to emit reflection tokens to retrieve on demand and critique its output (Asai et al., 2023) | 01 |
| Reflection tokens | Self-RAG control tokens: Retrieve, IsRel, IsSup, IsUse | 01 |
| Adaptive RAG | Classifier routes queries by complexity: no / single-step / multi-step retrieval (Jeong et al., 2024) | 01 |
| GraphRAG | Microsoft method: LLM-built knowledge graph + Leiden communities + community reports | 01 |
| Community report | LLM-written summary of one GraphRAG graph community, used by global search | 01 |
| Global search (GraphRAG) | Map-reduce over community reports for corpus-wide questions | 01 |
| Local search (GraphRAG) | Entity-anchored retrieval of neighbours, relations and source chunks | 01 |
| DRIFT search | GraphRAG hybrid: community-report primer + follow-up questions answered by local search | 01 |
| LazyGraphRAG | Microsoft GraphRAG variant deferring LLM summarisation to query time; low indexing cost | 01 |
| LightRAG | HKU graph RAG with dual-level (entity / relation) retrieval and incremental updates | 01 |
| Multimodal RAG | Retrieval over images, tables and page images via captions, multimodal embeddings or ColPali | 01 |
| Hybrid RAG (structured + unstructured) | Combines text-to-SQL / API results with document retrieval in one answer | 01 |
| Text-to-SQL | LLM generates SQL from natural language over a described schema | 01 |
| Query transformation | Rewriting the user question into better search input (one or many queries) | 01 |
| HyDE | Embed an LLM-generated hypothetical answer instead of the question (Gao et al., 2022) | 01 |
| Multi-query retrieval | Search with several LLM-generated paraphrases and merge results | 01 |
| RAG-Fusion | Multi-query retrieval merged with Reciprocal Rank Fusion | 01 |
| Step-back prompting | Retrieve for a more abstract version of the question as well as the original (Zheng et al., 2023) | 01 |
| Query decomposition | Split a complex question into sub-questions answered in parallel or sequence | 01 |
| Query expansion | Add synonyms, acronyms or generated terms to a query to raise recall | 01 |
| History condensation | Rewrite a follow-up plus chat history into a standalone search query | 01 |
| Query router | Component choosing source or strategy per query (rules, semantic, LLM or classifier) | 01 |
| Context compression | Removing irrelevant content from retrieved chunks before generation | 01 |
| Lost in the middle | LLMs use facts at the start/end of long context better than the middle (Liu et al., 2023) | 01 |
| Groundedness | Degree to which answer claims are supported by the provided context | 01 |
| Self-Route | Answer with RAG first; fall back to full long context if judged unanswerable (Li et al., 2024) | 01 |
| RAFT | Fine-tuning a model to answer from retrieved docs while ignoring distractors | 01 |
| Agentic retrieval (Azure) | Azure AI Search pipeline that plans and runs parallel subqueries via a knowledge base | 01 |
| Knowledge base (Azure AI Search) | Foundry IQ object linking knowledge sources to an LLM for agentic retrieval; formerly "knowledge agent" | 01 |
| Knowledge source | Indexed or remote content (index, Blob, OneLake, SharePoint, web) attached to a knowledge base | 01 |
| Foundry IQ | Microsoft Foundry's managed knowledge layer for agents, built on Azure AI Search agentic retrieval | 01 |
