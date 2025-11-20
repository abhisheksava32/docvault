import os
import json
import pytest
from docvault.export.exporter import VaultExporter, VaultImporter
from docvault.core.models import Document, DocType


@pytest.fixture
def exporter():
    return VaultExporter()


@pytest.fixture
def importer():
    return VaultImporter()


@pytest.fixture
def docs():
    return [
        Document(title="Doc 1", content="Content one", tags=["tag1"]),
        Document(title="Doc 2", content="Content two with more words here", tags=["tag2", "tag3"]),
    ]


def test_to_json(exporter, docs):
    result = exporter.to_json(docs)
    data = json.loads(result)
    assert len(data) == 2
    assert data[0]["title"] == "Doc 1"


def test_to_csv(exporter, docs):
    result = exporter.to_csv(docs)
    lines = result.strip().split("\n")
    assert len(lines) == 3
    assert "Doc 1" in lines[1]


def test_to_markdown_files(exporter, docs, tmp_dir):
    out = os.path.join(tmp_dir, "md_out")
    exporter.to_markdown_files(docs, out)
    files = os.listdir(out)
    assert len(files) == 2


def test_to_html_files(exporter, docs, tmp_dir):
    out = os.path.join(tmp_dir, "html_out")
    exporter.to_html_files(docs, out)
    files = os.listdir(out)
    assert len(files) == 2


def test_to_zip(exporter, docs, tmp_dir):
    zip_path = os.path.join(tmp_dir, "test.zip")
    exporter.to_zip(docs, zip_path)
    assert os.path.exists(zip_path)


def test_from_json(importer):
    data = json.dumps([{"title": "Imported", "content": "Hello", "doc_type": "note"}])
    docs = importer.from_json(data)
    assert len(docs) == 1
    assert docs[0].title == "Imported"


def test_from_csv(importer):
    csv_str = "title,content,doc_type,tags\nTest,Hello,note,a;b"
    docs = importer.from_csv(csv_str)
    assert len(docs) == 1
    assert docs[0].title == "Test"


def test_from_markdown(importer, tmp_dir):
    md_path = os.path.join(tmp_dir, "test.md")
    with open(md_path, "w") as f:
        f.write("---\ntitle: From MD\ntags: [x, y]\n---\n\n# Hello\n\nContent here")
    doc = importer.from_markdown_file(md_path)
    assert doc.title == "From MD"
    assert "Hello" in doc.content
