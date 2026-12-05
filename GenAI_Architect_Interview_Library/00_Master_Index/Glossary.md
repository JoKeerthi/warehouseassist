---
topic: 00 · Glossary
revision: 2026-12-05
status: seeded from 02_Chunking – grows with every topic
---

# Glossary (A–Z)

One-line definitions in the exact wording used across all topics. Column **Topic** points to where the term is covered in depth.

| Term | Definition | Topic |
|---|---|---|
| Agentic chunking | LLM decides chunk boundaries or rewrites text into self-contained propositions | 02 |
| Auto-merging retrieval | Hierarchical retrieval that replaces retrieved child chunks with their parent when enough siblings match (LlamaIndex `AutoMergingRetriever`) | 02 |
| Chunk overlap | Tokens repeated between consecutive chunks to protect facts at boundaries; typically 10–25% | 02 |
| Chunk size | Maximum length of a chunk, measured in tokens of the embedding model | 02 |
| Contextual chunk header | Document title + heading path prepended to chunk text before embedding | 02 |
| Contextual retrieval | Anthropic technique: an LLM writes a short document-aware context for each chunk before embedding and BM25 indexing | 02 |
| Document Layout skill | Azure AI Search built-in skill using the Document Intelligence layout model to output Markdown/text with structure-aware chunking | 02, 05 |
| Index projection | Azure AI Search mapping of one source document to many chunk documents in a target index, linked by a parent key | 02, 05 |
| Late chunking | Embed the full document at token level with a long-context model, then pool token embeddings per chunk | 02, 03 |
| Lost in the middle | LLMs use information at the start and end of long contexts better than in the middle (Liu et al., 2023) | 01, 02 |
| Parent-child retrieval | Search small child chunks, return their larger parent chunk to the LLM ("small-to-big") | 02 |
| Proposition | Atomic, self-contained factual statement used as a retrieval unit (Dense X Retrieval) | 02 |
| Recursive character splitting | Split on an ordered separator hierarchy (`\n\n`, `\n`, space, char) until pieces fit the size limit | 02 |
| Semantic chunking | Split where embedding similarity between adjacent sentences drops below a threshold | 02 |
| Sentence-window retrieval | Embed single sentences; at query time return the sentence plus N surrounding sentences | 02 |
| Text Split skill | Azure AI Search built-in skill splitting text into pages or sentences by characters or Azure OpenAI tokens | 02, 05 |
