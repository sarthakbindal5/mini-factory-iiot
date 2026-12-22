"""Split the manuals into chunks and store them in a local Chroma vector database."""
from pathlib import Path

import chromadb

MANUALS = Path(__file__).parent / "manuals"
DB_PATH = Path(__file__).parent / "chroma_db"


def chunk_markdown(text, source):
    """One chunk per '## ' section, with the page title kept for context."""
    title = text.splitlines()[0].lstrip("# ").strip()
    chunks = []
    for i, section in enumerate(text.split("\n## ")[1:]):
        heading = section.splitlines()[0].strip()
        chunks.append({
            "id": f"{source}-{i}",
            "text": f"{title} - {heading}\n{section}",
            "meta": {"source": source, "section": heading},
        })
    return chunks


def main():
    client = chromadb.PersistentClient(path=str(DB_PATH))
    try:
        client.delete_collection("manuals")        # rebuild from scratch each run
    except Exception:
        pass
    col = client.create_collection("manuals")     # default local embedding model

    chunks = []
    for f in sorted(MANUALS.glob("*.md")):
        chunks += chunk_markdown(f.read_text(), f.name)

    col.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["meta"] for c in chunks],
    )
    print(f"Indexed {len(chunks)} chunks from {len(list(MANUALS.glob('*.md')))} manuals")

    res = col.query(query_texts=["spindle stopped and won't turn"], n_results=2)
    print("Test search:", [m["section"] + " / " + m["source"] for m in res["metadatas"][0]])


if __name__ == "__main__":
    main()
