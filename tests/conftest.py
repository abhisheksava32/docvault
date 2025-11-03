import os
import pytest
import tempfile
import shutil
from docvault.core.config import VaultConfig
from docvault.core.service import VaultService
from docvault.core.models import Document, DocType


@pytest.fixture
def tmp_dir():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def config(tmp_dir):
    return VaultConfig(
        vault_path=tmp_dir,
        db_name="test_vault.db",
        index_dir=os.path.join(tmp_dir, ".test_index"),
    )


@pytest.fixture
def service(config):
    return VaultService(config)


@pytest.fixture
def sample_docs(service):
    docs = []
    docs.append(service.create_doc(
        "Python Best Practices", "Use virtual environments. Write tests for your code. Follow PEP 8 style guide. Use type hints where possible.",
        doc_type="article", tags=["python", "coding", "best-practices"],
    ))
    docs.append(service.create_doc(
        "Meeting Notes Jan 15", "Discussed project roadmap. Alice will handle frontend. Bob takes backend API. Deadline is March 1.",
        doc_type="note", tags=["meeting", "project"],
    ))
    docs.append(service.create_doc(
        "Docker Cheatsheet", "```\ndocker build -t myapp .\ndocker run -p 8080:80 myapp\ndocker ps\ndocker logs <container>\n```",
        doc_type="snippet", tags=["docker", "devops", "cheatsheet"],
    ))
    docs.append(service.create_doc(
        "Reading: Clean Code", "Key takeaway: functions should do one thing. Names should be descriptive. Comments are a failure to express in code.",
        doc_type="reference", tags=["reading", "programming"],
    ))
    docs.append(service.create_doc(
        "TODO Week 3", "- [ ] finish API endpoints\n- [ ] write integration tests\n- [x] set up CI pipeline\n- [ ] deploy to staging",
        doc_type="todo", tags=["todo", "sprint-3"],
    ))
    return docs
