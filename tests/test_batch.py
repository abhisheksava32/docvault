import pytest
from docvault.core.batch import BatchOperations


def test_bulk_tag(service, sample_docs):
    batch = BatchOperations(service)
    ids = [d.id for d in sample_docs[:3]]
    result = batch.bulk_tag(ids, tags_to_add=["bulk-tagged"])
    assert result["updated"] == 3
    for doc_id in ids:
        doc = service.get_doc(doc_id)
        assert "bulk-tagged" in doc.tags


def test_bulk_remove_tag(service, sample_docs):
    batch = BatchOperations(service)
    ids = [sample_docs[0].id]
    result = batch.bulk_tag(ids, tags_to_remove=["python"])
    assert result["updated"] == 1
    doc = service.get_doc(sample_docs[0].id)
    assert "python" not in doc.tags


def test_bulk_move(service, sample_docs):
    batch = BatchOperations(service)
    ids = [d.id for d in sample_docs[:2]]
    result = batch.bulk_move(ids, "archive/2024")
    assert result["moved"] == 2


def test_bulk_status(service, sample_docs):
    batch = BatchOperations(service)
    ids = [d.id for d in sample_docs]
    result = batch.bulk_status(ids, "published")
    assert result["updated"] == 5


def test_bulk_delete_no_confirm(service, sample_docs):
    batch = BatchOperations(service)
    result = batch.bulk_delete([sample_docs[0].id])
    assert "error" in result


def test_bulk_delete_confirmed(service, sample_docs):
    batch = BatchOperations(service)
    result = batch.bulk_delete([sample_docs[0].id], confirm=True)
    assert result["deleted"] == 1


def test_find_duplicates(service):
    service.create_doc("Dup 1", "same content here")
    service.create_doc("Dup 2", "same content here")
    batch = BatchOperations(service)
    dups = batch.find_duplicates()
    assert len(dups) >= 1
    assert dups[0]["count"] >= 2


def test_merge_docs(service, sample_docs):
    batch = BatchOperations(service)
    ids = [sample_docs[0].id, sample_docs[1].id]
    merged = batch.merge_docs(ids, "Merged Doc")
    assert merged is not None
    assert "Python Best Practices" in merged.content
    assert "Meeting Notes" in merged.content


def test_archive_old_drafts(service, sample_docs):
    batch = BatchOperations(service)
    result = batch.archive_old_drafts(days=0)
    assert result["archived"] >= 0
