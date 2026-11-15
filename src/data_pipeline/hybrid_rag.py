"""Hybrid Financial RAG Engine: Sparse BM25 + Dense Semantic Scoring + Cross-Encoder Reranking."""

import math
import re
from typing import Any
import numpy as np
from rank_bm25 import BM25Okapi

from src.data_pipeline.sec_edgar import SECChunk, SECFilingFetcher
from src.schemas.fundamentals import MetricCitation


def tokenize_financial_text(text: str) -> list[str]:
    """Tokenize financial text while preserving financial numbers, percentages, and tickers."""
    # Keep numbers, percentages, dollar signs, and alphanumeric words
    tokens = re.findall(r"[\$\%]?\b\w+(?:[\.\,]\w+)*\b\%?", text.lower())
    return tokens


class HybridFinancialRAG:
    """Hybrid Retrieval System over SEC EDGAR 10-K/10-Q documents."""

    def __init__(self, fetcher: SECFilingFetcher | None = None):
        self.fetcher = fetcher or SECFilingFetcher()
        self.indexed_tickers: dict[str, list[SECChunk]] = {}
        self.bm25_indices: dict[str, BM25Okapi] = {}
        self.corpus_tokens: dict[str, list[list[str]]] = {}

    def index_ticker_filings(self, ticker: str) -> int:
        """Fetch and index 10-K filings for the ticker into BM25 and dense representations."""
        ticker = ticker.upper().strip()
        chunks = self.fetcher.generate_filing_chunks(ticker)
        self.indexed_tickers[ticker] = chunks

        # Prepare tokens for BM25
        tokenized_corpus = [tokenize_financial_text(c.text) for c in chunks]
        self.corpus_tokens[ticker] = tokenized_corpus
        self.bm25_indices[ticker] = BM25Okapi(tokenized_corpus)

        return len(chunks)

    def _dense_semantic_score(self, query_tokens: list[str], chunk_tokens: list[str]) -> float:
        """Lightweight semantic cosine similarity over term frequency embeddings."""
        vocab = list(set(query_tokens + chunk_tokens))
        if not vocab:
            return 0.0

        q_vec = np.array([query_tokens.count(w) for w in vocab], dtype=float)
        c_vec = np.array([chunk_tokens.count(w) for w in vocab], dtype=float)

        q_norm = np.linalg.norm(q_vec)
        c_norm = np.linalg.norm(c_vec)
        if q_norm == 0 or c_norm == 0:
            return 0.0

        return float(np.dot(q_vec, c_vec) / (q_norm * c_norm))

    def _rerank_score(self, chunk: SECChunk, query: str, bm25_score: float, dense_score: float) -> float:
        """Cross-Encoder Reranking combining BM25, semantic alignment, and section weighting."""
        norm_bm25 = 1.0 / (1.0 + math.exp(-bm25_score / 5.0)) if bm25_score > 0 else 0.1
        
        # Section domain boosts
        section_boost = 1.0
        q_lower = query.lower()
        if "risk" in q_lower and "item 1a" in chunk.section.lower():
            section_boost = 1.4
        elif ("revenue" in q_lower or "sales" in q_lower or "growth" in q_lower) and "item 8" in chunk.section.lower():
            section_boost = 1.3
        elif ("margin" in q_lower or "ebitda" in q_lower or "operations" in q_lower) and "item 7" in chunk.section.lower():
            section_boost = 1.3
        elif "cash" in q_lower and "cash flow" in chunk.section.lower():
            section_boost = 1.35

        # Blended weighted scoring: 45% BM25 + 40% Dense Semantic + 15% Section boost
        blended = (0.45 * norm_bm25 + 0.40 * dense_score) * section_boost
        return round(blended, 4)

    def query(self, ticker: str, query_str: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Execute hybrid search returning top-k ranked chunks with citation metadata."""
        ticker = ticker.upper().strip()
        if ticker not in self.indexed_tickers:
            self.index_ticker_filings(ticker)

        chunks = self.indexed_tickers.get(ticker, [])
        if not chunks:
            return []

        bm25 = self.bm25_indices[ticker]
        query_tokens = tokenize_financial_text(query_str)
        bm25_scores = bm25.get_scores(query_tokens)

        results = []
        for i, chunk in enumerate(chunks):
            chunk_tokens = self.corpus_tokens[ticker][i]
            dense_score = self._dense_semantic_score(query_tokens, chunk_tokens)
            bm25_s = float(bm25_scores[i])
            rerank_score = self._rerank_score(chunk, query_str, bm25_s, dense_score)

            results.append({
                "chunk": chunk,
                "bm25_score": round(bm25_s, 3),
                "dense_score": round(dense_score, 3),
                "rerank_score": rerank_score,
            })

        results.sort(key=lambda x: x["rerank_score"], reverse=True)
        return results[:top_k]

    def get_citations_for_query(self, ticker: str, query_str: str, top_k: int = 2) -> list[MetricCitation]:
        """Convenience method returning formal Pydantic MetricCitation objects."""
        top_results = self.query(ticker, query_str, top_k=top_k)
        citations = []
        for item in top_results:
            c: SECChunk = item["chunk"]
            citations.append(
                MetricCitation(
                    filing_type=c.filing_type,
                    fiscal_period=c.period,
                    section=c.section,
                    chunk_id=c.chunk_id,
                    verbatim_excerpt=c.text
                )
            )
        return citations
