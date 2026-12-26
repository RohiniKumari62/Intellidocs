"""Sentence embeddings with all-MiniLM-L6-v2, run by ONNX Runtime.

This is the same model the first version loaded through PyTorch, without PyTorch's
size, and it is loaded once instead of on every request.
"""
import threading

from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

_model = None
_lock = threading.Lock()


def embed(texts: list[str]) -> list[list[float]]:
    global _model
    with _lock:
        _model = _model or ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
        vectors = []
        for start in range(0, len(texts), 4):  # small batches keep memory low
            vectors += [v.tolist() for v in _model(texts[start:start + 4])]
        return vectors
