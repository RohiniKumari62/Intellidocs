from langchain_text_splitters import RecursiveCharacterTextSplitter


# Chunk configuration
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


def create_text_chunks(pages: list[dict], filename: str) -> list[dict]:
    """
    Split extracted document text into smaller overlapping chunks.

    Each chunk keeps:
    - source filename
    - page number
    - chunk index
    - chunk text
    """

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]
    )

    chunks = []

    chunk_index = 0

    for page in pages:

        page_number = page.get("page_number")
        text = page.get("text", "").strip()

        if not text:
            continue

        page_chunks = text_splitter.split_text(text)

        for chunk_text in page_chunks:

            chunks.append(
                {
                    "chunk_id": chunk_index,
                    "source": filename,
                    "page_number": page_number,
                    "text": chunk_text
                }
            )

            chunk_index += 1

    return chunks