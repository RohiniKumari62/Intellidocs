from langchain_text_splitters import RecursiveCharacterTextSplitter

# Short passages match questions more sharply. The model reads at most about 1,000 characters.
_splitter = RecursiveCharacterTextSplitter(
    chunk_size=450, chunk_overlap=80, separators=["\n\n", "\n", ". ", " ", ""], keep_separator="end"
)


def create_chunks(pages: list[dict]) -> list[dict]:
    """Split pages into overlapping passages that remember their page number."""
    chunks = []
    for page in pages:
        for text in _splitter.split_text(page["text"]):
            chunks.append({"index": len(chunks), "page": page["page"], "text": text.strip()})
    return chunks
