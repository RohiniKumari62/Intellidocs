import io

import pymupdf
import pytest
from docx import Document as Docx

from app.auth import User
from app.config import UPLOAD_DIR, settings
from tests.conftest import Person


def pdf(*pages, **save):
    document = pymupdf.open()
    for text in pages:
        document.new_page().insert_text((50, 80), text)
    return document.tobytes(**save)


def only(person):
    [document] = person.get("/api/documents").json()["documents"]
    return document


def test_pdf_is_read_with_page_numbers(asha):
    assert asha.upload("policy.pdf", pdf("Working hours are nine to six.", "Annual leave is 24 days.")).status_code == 201
    document = only(asha)
    assert (document["status"], document["pages"]) == ("ready", 2)
    done = asha.ask("annual leave days")[-1][1]
    assert done["sources"][0]["page"] == 2


def test_word_tables_are_read(asha):
    docx = Docx()
    docx.add_paragraph("Travel policy")
    row = docx.add_table(1, 2).rows[0].cells
    row[0].text, row[1].text = "Hotel limit", "4500 rupees"
    file = io.BytesIO()
    docx.save(file)
    asha.upload("travel.docx", file.getvalue())
    assert "Hotel limit | 4500 rupees" in asha.ask("hotel limit rupees")[0][1][0]["text"]


@pytest.mark.parametrize("name,content,message", [
    ("scan.pdf", pdf(""), "No text found"),
    ("broken.pdf", b"%PDF-1.4 nonsense", "damaged"),
    ("broken.docx", b"not a zip", "damaged"),
    ("locked.pdf", pdf("secret", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y"), "password"),
])
def test_unreadable_files_say_why(asha, name, content, message):
    asha.upload(name, content)
    document = only(asha)
    assert document["status"] == "failed" and message in document["error"]


@pytest.mark.parametrize("name,content,status", [
    ("virus.exe", b"x", 400), ("empty.txt", b"", 400), ("large.txt", b"a" * (10 * 1024 * 1024 + 1), 413),
])
def test_bad_uploads_are_refused(asha, name, content, status):
    assert asha.upload(name, content).status_code == status
    assert asha.get("/api/documents").json()["documents"] == []


def test_windows_text_and_odd_names(asha):
    asha.upload("..\\..\\notes.txt", "Café opens at ten".encode("cp1252"))
    assert only(asha)["name"] == "notes.txt"
    assert "Café" in asha.ask("opens ten")[0][1][0]["text"]


def test_delete_removes_everything(asha):
    asha.upload()
    before = set(UPLOAD_DIR.iterdir())
    assert asha.delete(f"/api/documents/{only(asha)['id']}").status_code == 204
    assert len(before - set(UPLOAD_DIR.iterdir())) == 1
    assert asha.ask("annual leave").status_code == 409


def test_people_cannot_see_each_others_documents(asha, ravi):
    asha.upload()
    ravi.upload("lunch.txt", b"Lunch is served at one.")
    document = only(asha)
    assert only(ravi)["name"] == "lunch.txt"
    assert ravi.delete(f"/api/documents/{document['id']}").status_code == 404
    kinds = ravi.ask("annual leave days each year", document_ids=[document["id"]])
    assert kinds[-1][1]["sources"] == [] and kinds[0][0] == "text"


def test_guests_have_a_lower_limit():
    guest = Person(User("33333333-3333-3333-3333-333333333333", None, guest=True))
    codes = [guest.upload(f"{n}.txt").status_code for n in range(settings.guest_max_documents + 1)]
    assert codes == [201] * settings.guest_max_documents + [400]


def test_sign_in_is_required():
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    for path in ("/api/documents", "/api/conversations"):
        assert client.get(path).status_code == 401
    assert client.post("/api/ask", json={"question": "hi"}).status_code == 401


def test_interrupted_and_version_1_files_are_finished_at_start(asha):
    from sqlalchemy import update

    from app.database import SessionLocal
    from app.models import Document
    from app.processing import resume_unfinished

    asha.upload("one.txt"), asha.upload("two.txt")
    ids = [d["id"] for d in asha.get("/api/documents").json()["documents"]]
    with SessionLocal() as db:
        db.execute(update(Document).where(Document.id == ids[0]).values(status="processing", chunk_count=0))
        db.execute(update(Document).where(Document.id == ids[1]).values(status="ready", chunk_count=0))
        db.commit()
    resume_unfinished()
    assert [(d["status"], d["passages"]) for d in asha.get("/api/documents").json()["documents"]] == [("ready", 1)] * 2
