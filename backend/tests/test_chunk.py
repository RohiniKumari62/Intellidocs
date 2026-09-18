from app.chunk import create_text_chunks


def test_create_text_chunks():
    pages = [
        {
            "page_number": 1,
            "text": (
                "ACME TECHNOLOGIES\n"
                "Employee Company Policy\n\n"
                "Working Hours\n"
                "The standard working schedule is Monday through Friday, "
                "from 9:00 AM to 6:00 PM.\n\n"
                "Employees receive a one-hour lunch break."
            ),
        }
    ]

    chunks = create_text_chunks(
        pages=pages,
        filename="company_policy.pdf",
    )

    assert len(chunks) > 0
    assert chunks[0]["source"] == "company_policy.pdf"
    assert chunks[0]["page_number"] == 1
    assert chunks[0]["text"]
    assert chunks[0]["chunk_id"] == 0


def test_empty_page_is_skipped():
    pages = [
        {
            "page_number": 1,
            "text": "",
        },
        {
            "page_number": 2,
            "text": "This page contains useful information.",
        },
    ]

    chunks = create_text_chunks(
        pages=pages,
        filename="test.pdf",
    )

    assert len(chunks) > 0
    assert all(chunk["page_number"] == 2 for chunk in chunks)