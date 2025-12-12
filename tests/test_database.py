import pytest
import os
import tempfile
from docvault.storage.database import VaultDB
from docvault.core.models import Document, DocType, DocStatus, DocVersion, DocLink, Folder


@pytest.fixture
def db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database = VaultDB(path)
    yield database
    os.remove(path)


def test_save_and_get(db):
    doc = Document(title="DB Test", content="Hello database")
    db.save_doc(doc)
    retrieved = db.get_doc(doc.id)
    assert retrieved is not None
    assert retrieved.title == "DB Test"


def test_update(db):
    doc = Document(title="Original", content="v1")
    db.save_doc(doc)
    doc.title = "Updated"
    doc.content = "v2"
    db.save_doc(doc)
    retrieved = db.get_doc(doc.id)
    assert retrieved.title == "Updated"
    assert retrieved.content == "v2"


def test_delete(db):
    doc = Document(title="Delete Me")
    db.save_doc(doc)
    assert db.delete_doc(doc.id)
    assert db.get_doc(doc.id) is None


def test_delete_nonexistent(db):
    assert not db.delete_doc("fake")


def test_list_all(db):
    for i in range(5):
        db.save_doc(Document(title=f"Doc {i}"))
    docs = db.list_docs()
    assert len(docs) == 5


def test_list_by_tag(db):
    db.save_doc(Document(title="Tagged", tags=["python"]))
    db.save_doc(Document(title="Not Tagged"))
    docs = db.list_docs(tag="python")
    assert len(docs) == 1


def test_list_by_status(db):
    doc = Document(title="Published", status=DocStatus.PUBLISHED)
    db.save_doc(doc)
    db.save_doc(Document(title="Draft"))
    docs = db.list_docs(status="published")
    assert len(docs) == 1


def test_count(db):
    for i in range(3):
        db.save_doc(Document(title=f"Count {i}"))
    assert db.count_docs() == 3


def test_versions(db):
    v = DocVersion(doc_id="abc", version=1, content="v1", title="Test")
    db.save_version(v)
    versions = db.get_versions("abc")
    assert len(versions) == 1
    assert versions[0].content == "v1"


def test_links(db):
    link = DocLink(source_id="a", target_id="b", link_text="ref")
    db.save_link(link)
    outgoing = db.get_links_from("a")
    assert len(outgoing) == 1
    backlinks = db.get_backlinks("b")
    assert len(backlinks) == 1


def test_stats(db):
    db.save_doc(Document(title="Stat Doc", content="words here"))
    stats = db.get_stats()
    assert stats["total_docs"] == 1


def test_folders(db):
    f = Folder(name="projects", description="All projects")
    db.save_folder(f)
    folders = db.get_folders()
    assert len(folders) == 1
    assert folders[0].name == "projects"


def test_search_filter(db):
    db.save_doc(Document(title="Python Guide", content="Learn Python programming"))
    db.save_doc(Document(title="Java Guide", content="Learn Java programming"))
    results = db.list_docs(search="Python")
    assert len(results) == 1
