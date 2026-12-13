# Korean search for a local markdown knowledge base, and what to check before adopting KURE-v2 (as of 2026-12-12)

Reading notes:

- Every page was read through the WebFetch tool, which returns a model-made extraction, not raw text. Quotes are short and may be paraphrased by the tool. I did not download pages and diff them against the quotes, unlike the 2026-12-12-initial notes. Numbers come from the extraction; recheck the ones you will build on.
- "verified" = a primary source states it (HF API JSON, model card, official docs, arXiv abstract). "unconfirmed" = one weak source, a conflict, or not found.
- Benchmarks on other systems are hints for this kit, not facts about it. No source here measured a Korean markdown wiki of a few thousand pages.
- Budget was about 10 minutes. Sections 2 to 5 are thinner than section 1.

## 1. KURE-v2

### Takeaway
KURE-v2 exists, but it is not a drop-in successor to KURE-v1. It is a 154M late-interaction (ColBERT-style, multi-vector) model on a different base, and it needs the PyLate library or sentence-transformers 6.0+ multi-vector support. The single-vector model that behaves like BGE-M3 is still KURE-v1 (568M) or the newer KURE-v3 (1.1B). Late-interaction needs an index of per-token vectors, which does not fit a stdlib-only CLI.

### Cited findings

Existence, publisher, dates:
- Publisher is nlpai-lab (NLP&AI Lab, Korea University). GitHub update log: "2026.08.29: KURE-v2 released." Also "2026.10.20: KURE-v3 released with API", "2026.10.12: KURE-Sparse-base ... and KURE-Sparse-nano released", "2026.10.01: KURE-Reranker-base ... and KURE-Reranker-nano released", "2024.12.21: KURE-v1 released with the MTEB-ko-retrieval leaderboard". verified (primary source, tool extraction) - https://github.com/nlpai-lab/KURE (read 2026-12-12)
- HF API for KURE-v2: createdAt 2026-08-17T06:12:55Z, lastModified 2026-11-16T04:54:42Z. verified - https://huggingface.co/api/models/nlpai-lab/KURE-v2?blobs=true
- HF API for KURE-v1: createdAt 2024-12-18T15:03:47Z. verified - https://huggingface.co/api/models/nlpai-lab/KURE-v1?blobs=true
- The 2026-08-17 HF creation date and the 2026-08-29 README release date differ by 12 days (probably repo creation vs announcement). unconfirmed which is the release date.

Model list from the GitHub README (Type, Params, Base):
- KURE-v3: Dense, 1.1B, nvidia/Nemotron-3-Embed-1B-BF16
- KURE-v2: Late-interaction (multi-vector), 154M, skt/A.X-Encoder-base
- KURE-v1: Dense, 568M, BAAI/bge-m3
- KURE-Reranker-nano: cross-encoder, 149M, skt/A.X-Encoder-base; KURE-Reranker-base: 1.7B, Qwen/Qwen3-1.7B
- KURE-Sparse-nano: learned sparse, 149M; KURE-Sparse-base: 593M
verified (tool extraction) - https://github.com/nlpai-lab/KURE

KURE-v2 specifics:
- Base and architecture: "Built on skt/A.X-Encoder-base with a multi-layer projection head (128-d per token)." Tags include modernbert, ColBERT, PyLate. verified - GitHub README and HF API above.
- Parameters: README says 154M. HF API safetensors total is 148,733,184 (BF16). The two disagree; I did not resolve it. unconfirmed which is exact; both are about 0.15B.
- File size: model.safetensors is 297,479,520 bytes, plus three small projection files (4,718,792 + 4,718,792 + 196,712) and tokenizer.json 1,087,863. About 0.3 GB on disk, BF16. verified - HF API.
- Output: one 128-dim vector per token, scored with MaxSim. Example shapes on the card: query (64, 128), document (29, 128). verified (tool extraction) - https://huggingface.co/nlpai-lab/KURE-v2
- Max input: "up to 8,192 tokens". Prefixes: "queries and documents need no task instruction." Normalization: the card gives no normalization step for the embeddings; the HNSW setup it describes uses "inner product on L2-normalized embeddings". verified (tool extraction) - https://huggingface.co/nlpai-lab/KURE-v2/raw/main/README.md
- Libraries: PyLate (`pip install -U pylate`, PLAID index) and sentence-transformers via `MultiVectorEncoder` with `encode_query` / `encode_document`; README says KURE-v2 needs sentence-transformers 6.0 or later and the PyLate path needs a separate environment. No FlagEmbedding or plain-transformers path was found. verified (tool extraction).
- License: HF card and API say Apache-2.0. The GitHub README says `MIT` under License. Conflict between the model page and the repo page; the HF card is the one that governs the weights, but check the LICENSE file before shipping. unconfirmed.
- Builds: the HF page lists "text-embeddings-inference" tag and one quantized derivative; "The page names no ONNX fine-tunes". I did not search for GGUF, MLX or OpenVINO builds of KURE-v2. unconfirmed (not found, not searched exhaustively).
- Index size claim: "Hierarchical token pooling at 2x halves the index size for about a 0.04 nDCG drop"; "Asymmetric binary quantization shrinks the index about 9.4x"; whole nine-corpus index "about 1.7 GB". verified (tool extraction, authors' own numbers). This is the cost of multi-vector storage: a vector per token.
- Speed reported only on GPU: "KURE-v2 encodes in 13.8 ms" (single A100 80GB). No CPU or Apple Silicon figure on the card. verified (tool extraction).
- Limits: the card has no limitations section. Long documents beyond 8,192 tokens, domain shift and code-mixed Korean/English are not discussed. Training: "20.7M weakly related Korean/English pairs", then "3.03M triplets with hard negatives". verified (absence, tool extraction).

KURE-v1 specifics (for comparison):
- 567,754,752 parameters F32, model.safetensors 2,271,064,456 bytes (about 2.3 GB), 1024-dim, 8192 tokens, MIT, base BAAI/bge-m3, sentence-transformers. verified - HF API and https://huggingface.co/nlpai-lab/KURE-v1
- Loaded as `SentenceTransformer("nlpai-lab/KURE-v1")`; the card shows no prefix. The sibling model KoE5 does need "query: " and "passage: " (GitHub README). verified (tool extraction).

KURE-v3 specifics:
- Dense, 1,140,918,272 parameters BF16, usedStorage 2,300,450,631 bytes, Apache-2.0, sentence-transformers, Matryoshka, not gated, createdAt 2026-10-15. verified - https://huggingface.co/api/models/nlpai-lab/KURE-v3
- README: "KURE-v3 keeps about 99% of its score at 1,024 dimensions." The release note says "released with API (kure.kullm.ai)"; that API is external and must not be used under the kit's rules. I did not read the v3 card. unconfirmed beyond the above.

Scores. Benchmark: MTEB(kor, v2) Retrieval, nine tasks, average nDCG@10 / Recall@10, from the KURE GitHub README (author-reported; tool extraction):

| Model | Type | Params | Avg nDCG@10 | Avg Recall@10 |
|---|---|---|---|---|
| KURE-v2 | Late-interaction | 154M | 0.8160 | 0.8921 |
| KURE-v3 | Dense | 1.1B | 0.8027 | 0.8857 |
| Qwen3-Embedding-8B | Dense | 7.6B | 0.7826 | 0.8815 |
| Qwen3-Embedding-4B | Dense | 4.0B | 0.7737 | 0.8753 |
| snowflake-arctic-embed-l-v2.0-ko | Dense | 568M | 0.7653 | 0.8609 |
| KURE-v1 | Dense | 568M | 0.7616 | 0.8629 |
| BGE-M3 | Dense | 568M | 0.7509 | 0.8588 |
| jina-embeddings-v5-text-small-retrieval | Dense | 596M | 0.7419 | 0.8434 |
| KoE5 | Dense | 560M | 0.7337 | 0.8300 |
| EmbeddingGemma-300m | Dense | 308M | 0.7254 | 0.8383 |
| Qwen3-Embedding-0.6B | Dense | 596M | 0.7140 | 0.8222 |

- Not in that table and unconfirmed: multilingual-e5-large, jina-embeddings-v3/v4, Upstage and OpenAI embeddings. The README extraction says it "does not report scores" for multilingual-e5-large, Upstage and OpenAI. The snowflake row is the "-ko" variant, not the plain v2.0 model.
- Older evidence from the KURE-v1 card (author-reported, 2024-12, a different benchmark set, averages over all datasets, Top-k 10): KURE-v1 Recall 0.79682, NDCG 0.69473; BAAI/bge-m3 Recall 0.79195, NDCG 0.68723; multilingual-e5-large Recall 0.75902, NDCG 0.66370; snowflake-arctic-embed-l-v2.0 Recall 0.78669, NDCG 0.68189; jina-embeddings-v3 Recall 0.76277, NDCG 0.65290; openai/text-embedding-3-large Recall 0.72946, NDCG 0.61670. Upstage not listed. Source note: the tool said the card labels all sections "_top1", so labels may be wrong. https://huggingface.co/nlpai-lab/KURE-v1
- KURE-v1 vs BGE-M3 per task (nDCG@10, from the KURE-v2 README): AutoRAG 0.8708 vs 0.8301; MrTidy 0.5909 (KURE-v1) vs 0.6471 (BGE-M3); MIRACL 0.6816 vs 0.7015; MLDR 0.4637 vs 0.4287; average 0.7616 vs 0.7509. KURE-v1 is below BGE-M3 on MrTidy and MIRACL. verified (raw README text matched 2026-12-12; corrected AutoRAG from 0.8701): https://huggingface.co/nlpai-lab/KURE-v2/raw/main/README.md
- Independent number, different benchmark: a community Korean IR leaderboard (modified MTEB, "not directly comparable") lists Qwen3-Embedding-4B 81.37 (rank 4), embeddinggemma-300m 78.19 (rank 9), Qwen3-Embedding-0.6B 75.88. Seen only in a search summary; unconfirmed. https://discuss.pytorch.kr/t/ko-embedding-leaderboard/11416

All KURE scores are published by the KURE authors on a benchmark they co-maintain. I found no third-party reproduction of KURE-v2.

## 2. Running cost on ordinary hardware

### Takeaway
No source gives CPU or Apple Silicon speed for KURE-v1, KURE-v2 or BGE-M3 that I could confirm. Sizes are firm: KURE-v1 is 2.27 GB at F32, KURE-v2 is 0.30 GB at BF16. Dependency sizes (torch) were not measured.

### Cited findings
- BGE-M3 class CPU speed: one ONNX export reports "857 ms against 1091 ms for FlagEmbedding on CPU" (about 1.27x), with hardware and batch not stated. unconfirmed (search snippet only). https://huggingface.co/a-ivanovitch/bge-m3-onnx
- BGE-M3 int8 and OpenVINO community builds exist (libryo-ai/BAAI-bge-m3-int8, stellars/bge-m3-openvino-int8); I found no measured speedup. unconfirmed. https://huggingface.co/libryo-ai/BAAI-bge-m3-int8
- Torch and sentence-transformers wheel sizes on Windows/macOS: not searched. unconfirmed.
- Static embedding option: minishlab/potion-multilingual-128M, 256-dim, MIT, distilled from BAAI/bge-m3. Card: MTEB mean task 47.31 versus LaBSE 52.07 ("90.86% of the performance of LaBSE"); Retrieval 37.86 versus 33.17 (LaBSE). "orders of magnitude faster on both GPU and CPU". Disk size not on the card (an ONNX export is reported at 512 MB by a search summary; an int8 community copy about 64 MB). No Korean-specific score. verified (tool extraction) for card numbers; Korean quality unconfirmed. https://huggingface.co/minishlab/potion-multilingual-128M
- Lighter Korean-specific small models: KURE-v2 (154M), KURE-Sparse-nano (149M) and EmbeddingGemma-300m (308M, 0.7254 nDCG@10 on the table above) are the small ones with numbers. EmbeddingGemma-300m scores 0.7254 against BGE-M3 0.7509 on the same table (0.0255 lower). Qwen3-Embedding-0.6B scores 0.7140.

## 3. Korean lexical search without heavy dependencies

### Cited findings
- FTS5 trigram: "The trigram tokenizer extends FTS5 to support substring matching in general, instead of the usual token matching." and "Substrings consisting of fewer than 3 unicode characters do not match any rows when used with a full-text query." So a 2-syllable Korean word (e.g. 검색) returns no rows with MATCH on a trigram table. verified (tool extraction) - https://sqlite.org/fts5.html
- Trigram also supports "indexed GLOB and LIKE pattern matching" (unless remove_diacritics is set); LIKE with 1 or 2 characters falls back to a scan, which is fine at a few thousand pages. A SQLite check-in concerns trigram LIKE/GLOB with runs of 2 or fewer non-wildcard characters of 3+ bytes in UTF-8; Hangul is 3 bytes. Which version has the fix: unconfirmed. https://sqlite.org/cgi/src/info/0d50172477064dce
- unicode61: token characters are Unicode categories L and N (plus Co); Hangul syllables are category Lo, so they are token characters. Whitespace splits tokens; there is no particle stripping, so 검색을 and 검색은 are different tokens from 검색. The particle consequence is my inference, not from a source. verified for the category rule - https://sqlite.org/fts5.html
- ICU tokenizer: not read (page truncated). It needs an SQLite build with ICU, which stock Python builds usually lack; unconfirmed.
- Not in the stdlib route: SQLite FTS5 availability in the Python `sqlite3` module depends on the build; not checked on Windows/macOS Python. unconfirmed.
- kiwipiepy: latest 0.25.1, uploaded Nov 20, 2026, Apache-2.0 (`license_expression`; the license field is null). Wheels listed: `kiwipiepy-0.25.1-cp39-abi3-win_amd64.whl` 3.9 MB; `kiwipiepy-0.25.1-cp39-abi3-macosx_11_0_arm64.whl` 6.2 MB; `kiwipiepy-0.25.1-cp39-abi3-macosx_10_14_x86_64.whl` 15.6 MB. README: "모델 데이터 패키지인 kiwipiepy_model은 의존성으로 선언되어 있어 PyPI에서 자동으로 설치" (the model package installs as a dependency). So the install is two packages from PyPI, with no torch. The size of kiwipiepy_model was not read. verified (tool extraction) - https://pypi.org/project/kiwipiepy/ and https://github.com/bab2min/kiwipiepy. An earlier search summary guessed LGPL; the PyPI and README say Apache-2.0.
- Evidence on bigram vs morphological BM25: I found no controlled 2025-2026 comparison. unconfirmed. Related hints: a small synthetic Korean notes test (30 notes, 40 queries) found "hybrid BM25 fusion hurt results with a naive tokenizer", dense-only top-1 82.5%, from a summary only: https://raw.githubusercontent.com/KIOKO-LAB/freshvault/HEAD/docs/ko-bench.md (not opened; unconfirmed). HAKARI-Bench (arXiv 2606.22778) uses per-language morphological tokenizers in hybrid; no Kiwi-vs-bigram split seen.
- Hangul normalization: Apple's HFS+ "stores file names in a variant of NFD (the newer APFS doesn't enforce that anymore)"; common advice is to choose NFC and apply `unicodedata.normalize('NFC', ...)` on both sides. Source is a search summary of Python issue 10209 and forum posts; verify with test files on a Mac. unconfirmed. https://bugs.python.org/issue10209

## 4. Hybrid and reranking for Korean

- Authors' own reranker and sparse models: KURE-Reranker-nano (149M), KURE-Reranker-base (1.7B) and KURE-Sparse-nano/base (nDCG@10 0.7716 and 0.7984 on MTEB(kor, v2) per the README). I found no reranker nDCG numbers and no BM25+dense fusion numbers on Korean. unconfirmed.
- AWS Korean blog compares BM25, Titan dense, a Korean SPLADE-style sparse model and hybrids on MIRACL-ko with OpenSearch. The fetch returned no body; numbers not read. unconfirmed. https://aws.amazon.com/ko/blogs/tech/ko-splade-neural-sparse-opensearch-hybrid/

## 5. Agentic search versus dense retrieval

- "Is Grep All You Need?" (arXiv 2605.15184, submitted 14 May 2026): "Experiment 1 compares grep and vector retrieval on a 116-question sample from LongMemEval." Result: "grep generally yields higher accuracy than vector retrieval in our comparisons in experiment 1." Harnesses: a custom one (Chronos) and Claude Code, Codex, Gemini CLI. No numbers or corpus size in the abstract. verified (abstract) - https://arxiv.org/abs/2605.15184. English conversation memory, not Korean.
- "BM25 Wins at Scale" (arXiv 2607.26497, 2026-07-29): 28 nested corpus tiers spanning roughly 450-fold; File-System Agent "performs best at the smallest shared tiers" and costs "39 times more query tokens at the bedrock"; "Around 10 million corpus tokens, BM25 overtakes the File-System Agent"; BM25 lead "approaching 20 points at full scale"; dense retrieval "efficient but less accurate". verified (abstract, tool extraction) - https://arxiv.org/abs/2607.26497. English, a single reader model.
- Coding-agent long-context paper (arXiv 2603.20432, 2026-03-20): abstract says agents "outperform published state-of-the-art by 17.3% on average" with corpora "up to three trillion tokens". A search summary says standard retrieval tools gave no consistent gain; I did not confirm that sentence. unconfirmed. https://arxiv.org/abs/2603.20432
- No Korean-language or markdown-wiki experiment found. The crossover (about 10M tokens) is the only corpus-size number.

## What this means for the kit

1. Do not adopt KURE-v2 as a plain embedding model. It is a multi-vector model (128-d per token, MaxSim); using it needs PyLate or sentence-transformers 6.0+ plus torch, and an index that stores a vector per token. The single-vector alternative from the same lab is KURE-v1 (2.27 GB F32, MIT) or KURE-v3 (1.1B, Apache-2.0).
2. License conflict (HF Apache-2.0, GitHub MIT) is harmless in practice (both are permissive) but record the one you verified.
3. Corpus of a few dozen to a few thousand pages is far below the 10M-token crossover. Page count x average tokens: 3,000 pages at 1,500 tokens is 4.5M tokens (my arithmetic, not a source). The evidence says grep plus an index file is competitive here, and BM25 is the lexical fallback if it grows. Dense retrieval is optional.
4. Lexical layer that keeps the stdlib rule: SQLite FTS5 is in the stdlib `sqlite3` if the build has FTS5 (unchecked). Trigram cannot MATCH 2-syllable words; handle queries under 3 characters with LIKE, or index character bigrams yourself as text (pre-split NFC text into bigrams, store in an unicode61 table). Neither route is benchmarked on Korean here.
5. Normalize all file names and text to NFC before indexing and before comparing, because macOS file names and pasted text can be NFD.
6. If morphology is wanted, kiwipiepy is Apache-2.0, ships Windows and macOS wheels of 3.9 to 15.6 MB, and needs no torch. It would be the kit's first non-stdlib dependency; keep it optional.
7. If dense is wanted offline on CPU laptops, the cheapest checked options by size are KURE-v2 (0.3 GB, but multi-vector) and potion-multilingual-128M (static, no Korean score). Measure speed on the target laptops; no published CPU figure was found.

## Unverified items

- KURE-v2 parameter count (154M README vs 148,733,184 HF API) and release date (2026-08-17 HF creation vs 2026-08-29 README).
- KURE-v2 ONNX, GGUF, MLX, OpenVINO builds; CPU and Apple Silicon speed and memory for any KURE model.
- Scores for multilingual-e5-large, jina-embeddings-v3/v4, Upstage and OpenAI on MTEB(kor, v2); EmbeddingGemma and Qwen3 are only on the KURE authors' table.
- Third-party reproduction of KURE-v2; KURE-v3 card contents; KURE-v3 API terms.
- Size of torch and sentence-transformers wheels; size of `kiwipiepy_model`.
- Whether the Python `sqlite3` on Windows/macOS ships FTS5; ICU tokenizer behavior for Hangul.
- Any controlled bigram vs Kiwi/Mecab/Okt BM25 result for Korean; Korean hybrid and reranking numbers.
- The claim in 2603.20432 that retrieval tools do not consistently help (summary only).
- Hangul NFC/NFD behavior on current macOS (search summary only).
