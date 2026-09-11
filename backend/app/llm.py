from langchain_ollama import ChatOllama


MODEL_NAME = "llama3.2:latest"


def get_llm():
    return ChatOllama(
        model=MODEL_NAME,
        temperature=0
    )


def generate_answer(prompt: str) -> str:
    llm = get_llm()

    response = llm.invoke(prompt)

    return response.content