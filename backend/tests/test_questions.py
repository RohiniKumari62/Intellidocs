from app import llm, rag
from app.config import settings


def test_answer_streams_and_is_saved(asha):
    asha.upload()
    events = asha.ask("How many days of annual leave?")
    assert [kind for kind, _ in events] == ["passages", "text", "text", "done"]
    done = events[-1][1]
    assert done["answer"] == "It is 24 days [1]."
    saved = asha.get(f"/api/conversations/{done['conversation_id']}").json()
    assert saved["messages"][0]["sources"][0]["filename"] == "policy.txt"


def test_only_cited_documents_are_listed_as_sources():
    passages = [{"number": n, "document_id": n, "filename": f"{n}.pdf", "page": 1, "text": "x"} for n in (1, 2, 3)]
    assert [s["number"] for s in rag.cited_sources("Yes [2]. Also [2][9].", passages)] == [2]
    assert rag.cited_sources(rag.NOT_FOUND, passages) == []


def test_unrelated_question_never_reaches_the_ai(asha, fresh):
    asha.upload()
    events = asha.ask("Who won the football cup?")
    assert events[-1][1]["answer"] == rag.NOT_FOUND and events[-1][1]["sources"] == []
    assert fresh == []


def test_follow_up_uses_the_question_before_it(asha, fresh):
    asha.upload()
    chat = asha.ask("annual leave days")[-1][1]["conversation_id"]
    asha.ask("and for interns?", conversation_id=chat)
    last = fresh[-1]
    assert [m["role"] for m in last] == ["system", "user", "assistant", "user"]
    assert "24 days" in last[-1]["content"] and "[1]" not in last[2]["content"]


def test_chats_are_private_and_can_be_deleted(asha, ravi):
    asha.upload()
    ravi.upload()
    chat = asha.ask("annual leave")[-1][1]["conversation_id"]
    assert ravi.get(f"/api/conversations/{chat}").status_code == 404
    assert ravi.ask("annual leave", conversation_id=chat).status_code == 404
    assert ravi.delete(f"/api/conversations/{chat}").status_code == 404
    assert asha.delete(f"/api/conversations/{chat}").status_code == 204
    assert asha.get("/api/conversations").json() == []


def test_daily_limit(asha, monkeypatch):
    monkeypatch.setattr(settings, "max_questions_per_day", 2)
    asha.upload()
    chat = asha.ask("annual leave")[-1][1]["conversation_id"]
    asha.delete(f"/api/conversations/{chat}")
    asha.ask("annual leave")
    assert asha.ask("annual leave").status_code == 429


def test_ai_failure_is_explained_and_not_saved(asha, monkeypatch):
    asha.upload()

    def broken(_):
        raise llm.AnswerUnavailable("The AI service is busy right now.")
        yield

    monkeypatch.setattr(llm, "stream_answer", broken)
    assert asha.ask("annual leave")[-1] == ("error", "The AI service is busy right now.")
    assert asha.get("/api/conversations").json() == []


def test_blank_and_long_questions(asha):
    assert asha.ask("   ").status_code == 422
    assert asha.ask("a" * 2001).status_code == 422
