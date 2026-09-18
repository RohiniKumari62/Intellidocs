from app.rag import build_rag_prompt, create_source_citations


def test_rag_prompt_contains_question_and_context():
    chunks = [
        {
            "text": "Working hours are Monday through Friday, 9:00 AM to 6:00 PM.",
            "source": "company_policy.pdf",
            "page_number": 1,
            "chunk_id": 0,
            "distance": 0.1,
        }
    ]

    prompt = build_rag_prompt(
        query="What are the working hours?",
        retrieved_chunks=chunks,
    )

    assert "What are the working hours?" in prompt
    assert "Monday through Friday" in prompt
    assert "company_policy.pdf" in prompt
    assert "Use only information from the provided context." in prompt


def test_source_citations_use_original_filename():
    chunks = [
        {
            "text": "Working hours are Monday through Friday.",
            "source": "company_policy.pdf",
            "page_number": 1,
            "chunk_id": 0,
            "distance": 0.1,
        },
        {
            "text": "Employees receive a lunch break.",
            "source": "company_policy.pdf",
            "page_number": 1,
            "chunk_id": 1,
            "distance": 0.2,
        },
    ]

    sources = create_source_citations(chunks)

    assert len(sources) == 1
    assert sources[0]["citation"] == "[1]"
    assert sources[0]["source"] == "company_policy.pdf"
    assert sources[0]["page_number"] == 1


def test_source_citations_keep_different_pages():
    chunks = [
        {
            "text": "Page one information.",
            "source": "company_policy.pdf",
            "page_number": 1,
            "chunk_id": 0,
            "distance": 0.1,
        },
        {
            "text": "Page two information.",
            "source": "company_policy.pdf",
            "page_number": 2,
            "chunk_id": 1,
            "distance": 0.2,
        },
    ]

    sources = create_source_citations(chunks)

    assert len(sources) == 2
    assert sources[0]["page_number"] == 1
    assert sources[1]["page_number"] == 2