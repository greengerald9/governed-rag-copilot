import os
import re
from pathlib import Path
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from app.models.schemas import Citation, DocumentChunk
from app.retrieval.chunker import load_all_chunks

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "how", "if", "in", "is", "it", "of", "on", "or", "should",
    "that", "the", "this", "to", "we", "what", "when", "where", "which", "with",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in STOP_WORDS}


class LocalKeywordRetriever:
    def __init__(self, docs_dir: Path = Path("docs")) -> None:
        self.chunks: list[DocumentChunk] = load_all_chunks(docs_dir)

    def search(self, query: str, top_k: int = 3) -> list[Citation]:
        q_tokens = _tokenize(query)
        if not q_tokens:
            return []

        scored: list[Citation] = []
        for chunk in self.chunks:
            c_tokens = _tokenize(f"{chunk.section} {chunk.content}")
            overlap = q_tokens & c_tokens
            if not overlap:
                continue
            score = round(len(overlap) / len(q_tokens), 3)
            excerpt = chunk.content[:800].replace("\n", " ").strip()
            scored.append(
                Citation(
                    chunk_id=chunk.chunk_id,
                    source_file=chunk.source_file,
                    section=chunk.section,
                    score=score,
                    excerpt=excerpt,
                )
            )

        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:top_k]


class AzureSearchRetriever:
    def __init__(self, endpoint: str, api_key: str, index_name: str = "protocol-chunks") -> None:
        self.endpoint = endpoint
        self.index_name = index_name
        self.client = SearchClient(
            endpoint=endpoint,
            index_name=index_name,
            credential=AzureKeyCredential(api_key),
        )

    def search(self, query: str, top_k: int = 3) -> list[Citation]:
        clean_terms = sorted(_tokenize(query))
        if not clean_terms:
            return []
        results = self.client.search(search_text=" ".join(clean_terms), top=top_k)
        citations: list[Citation] = []
        for item in results:
            content = str(item.get("content", ""))
            citations.append(
                Citation(
                    chunk_id=str(item["chunk_id"]),
                    source_file=str(item["source_file"]),
                    section=str(item["section"]),
                    score=round(float(item.get("@search.score", 0.0)), 3),
                    excerpt=content[:800].replace("\n", " ").strip(),
                )
            )
        return citations


def get_retriever():
    endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    api_key = os.getenv("AZURE_SEARCH_API_KEY")
    index_name = os.getenv("AZURE_SEARCH_INDEX", "protocol-chunks")
    if endpoint and api_key:
        return AzureSearchRetriever(endpoint=endpoint, api_key=api_key, index_name=index_name)
    return LocalKeywordRetriever()
