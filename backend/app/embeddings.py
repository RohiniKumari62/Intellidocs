from langchain_huggingface import HuggingFaceEmbeddings


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def get_embedding_model():
    """
    Load the Hugging Face embedding model.
    """

    return HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        model_kwargs={
            "device": "cpu"
        },
        encode_kwargs={
            "normalize_embeddings": True
        }
    )


def generate_embeddings(
    texts: list[str]
) -> list[list[float]]:
    """
    Convert a list of text chunks into numerical vectors.
    """

    embedding_model = get_embedding_model()

    embeddings = embedding_model.embed_documents(texts)

    return embeddings