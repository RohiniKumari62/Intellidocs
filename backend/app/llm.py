import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv(override=True)

MODEL_NAME = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:latest",
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://127.0.0.1:11434",
)


def get_llm():
    return ChatOllama(
        model=MODEL_NAME,
        base_url=OLLAMA_BASE_URL,
        temperature=0,
    )


def generate_answer(prompt: str) -> str:
    llm = get_llm()
    response = llm.invoke(prompt)
    return response.content