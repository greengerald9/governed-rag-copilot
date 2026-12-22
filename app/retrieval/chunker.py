import re
from pathlib import Path
from app.models.schemas import DocumentChunk


def _safe_id(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "-", text).strip("-").lower()


def chunk_markdown_file(file_path: Path) -> list[DocumentChunk]:
    raw_text = file_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return []

    source_file = file_path.name
    stem = _safe_id(file_path.stem)
    lines = raw_text.splitlines()

    doc_title = file_path.stem
    current_section = "Overview"
    buffer: list[str] = []
    chunks: list[DocumentChunk] = []

    def flush_chunk() -> None:
        body = "\n".join(buffer).strip()
        if not body:
            return
        idx = len(chunks) + 1
        chunk_id = f"{stem}-{idx:02d}"
        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                source_file=source_file,
                section=f"{doc_title} > {current_section}",
                content=body,
            )
        )

    for line in lines:
        if line.startswith("# "):
            doc_title = line[2:].strip()
        elif line.startswith("## "):
            flush_chunk()
            current_section = line[3:].strip()
            buffer = []
        else:
            buffer.append(line)

    flush_chunk()
    return chunks


def load_all_chunks(docs_dir: Path = Path("docs")) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    for path in sorted(docs_dir.glob("*.md")):
        chunks.extend(chunk_markdown_file(path))
    return chunks
