| Term | Definition | Topic |
|---|---|---|
| Embedding | Fixed-length vector from a trained encoder; semantically similar inputs lie close together | 03 |
| Bi-encoder | Encodes query and document independently so document vectors can be precomputed for ANN search | 03 |
| Pooling | Collapsing per-token vectors into one vector: CLS, mean or last-token (EOS) | 03 |
| Last-token pooling | Uses the final token's hidden state; standard for decoder-LLM embedders (e.g. Qwen3-Embedding) | 03 |
| Contrastive learning | Training that pulls matching pairs together and pushes non-matching pairs apart in vector space | 03 |
| InfoNCE | Softmax cross-entropy loss over one positive and many negatives with temperature τ | 03 |
| In-batch negatives | Other examples in the same training batch used as free negatives | 03 |
| Hard negatives | Topically similar but non-relevant passages mined to teach fine distinctions | 03 |
| Temperature (τ) | Scaling factor in contrastive loss; lower values sharpen focus on hard negatives | 03 |
| Symmetric retrieval | Matching texts of similar form, e.g. duplicate detection or semantic textual similarity | 03 |
| Asymmetric retrieval | Short query matched against longer passages, as in search and RAG | 03 |
| Instruction prefix | Role marker such as `query:` / `passage:` (E5) telling the model what it embeds | 03 |
| input_type | Cohere / Voyage API parameter marking text as query or document | 03 |
| task_type | Gemini API parameter such as RETRIEVAL_QUERY or RETRIEVAL_DOCUMENT | 03 |
| Matryoshka Representation Learning (MRL) | Training so leading dimensions form usable smaller embeddings; enables truncation | 03 |
| `dimensions` parameter | OpenAI text-embedding-3 option returning a shorter, re-normalised MRL embedding | 03 |
| Cosine similarity | a·b / (‖a‖‖b‖); angle-based similarity in [−1, 1] | 03 |
| Dot product | Σ aᵢbᵢ; equals cosine when vectors are L2-normalised | 03 |
| Euclidean (L2) distance | √Σ(aᵢ−bᵢ)²; for unit vectors ‖a−b‖² = 2 − 2·cos | 03 |
| L2 normalisation | Scaling a vector to unit length so dot product equals cosine | 03 |
| Anisotropy | Embeddings concentrated in a narrow cone, compressing cosine scores into a high band | 03 |
| Dense embedding | One low-dimensional, mostly non-zero vector per text capturing semantics | 03 |
| Sparse vector | Vocabulary-sized vector of term weights, mostly zeros (BM25, TF-IDF, SPLADE) | 03 |
| Learned sparse retrieval | Transformer predicts term weights and expansion terms for an inverted index | 03 |
| SPLADE | Learned sparse model using an MLM head with log(1+ReLU) and max pooling over tokens | 03 |
| BGE-M3 | BAAI open model (MIT) producing dense, sparse and multi-vector outputs; 100+ languages, 8,192 tokens | 03 |
| Late interaction | Scoring with per-token vectors after independent encoding (ColBERT) | 03 |
| MaxSim | ColBERT score: sum over query tokens of the maximum similarity to any document token | 03 |
| ColBERT | Multi-vector retriever storing one vector per token, scored by MaxSim | 03 |
| ColPali | Vision-language retriever embedding page images as patch vectors with late interaction, no OCR | 03 |
| Multimodal embedding | Model placing text, images (and more) in one shared vector space, e.g. CLIP, Cohere v4 | 03 |
| CLIP | Contrastive image–text model with separate text and image encoders aligned in one space | 03 |
| Binary quantization | Storing one bit per dimension (32× smaller than float32), usually with rescoring | 03 |
| Scalar (int8) quantization | Mapping float32 values to 8-bit integers (4× smaller) | 03 |
| Rescoring | Re-ranking ANN candidates from compressed vectors with full-precision vectors | 03 |
| MTEB | Massive Text Embedding Benchmark across retrieval, STS, classification, clustering and more | 03 |
| MMTEB | Massively multilingual extension of MTEB with 500+ tasks | 03 |
| Embedding drift | Change in query or content distribution (or model) that degrades retrieval over time | 03 |
| Re-embedding | Regenerating all vectors after a model, version, dimension or prefix change | 03 |
| Text Embeddings Inference (TEI) | Hugging Face server for self-hosting open embedding models | 03 |
