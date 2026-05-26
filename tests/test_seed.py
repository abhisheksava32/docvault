from docvault.utils.seed import generate_sample_docs


def test_generate_default():
    docs = generate_sample_docs(count=10)
    assert len(docs) == 10
    assert all(d.title for d in docs)
    assert all(d.content for d in docs)


def test_generate_has_tags():
    docs = generate_sample_docs(count=20)
    tagged = [d for d in docs if d.tags]
    assert len(tagged) > 0


def test_generate_varied_types():
    docs = generate_sample_docs(count=50)
    types = set(d.doc_type for d in docs)
    assert len(types) >= 3


def test_generate_deterministic():
    docs1 = generate_sample_docs(count=5, seed=42)
    docs2 = generate_sample_docs(count=5, seed=42)
    assert [d.title for d in docs1] == [d.title for d in docs2]


def test_generate_different_dates():
    docs = generate_sample_docs(count=20)
    dates = set(d.created_at.date() for d in docs)
    assert len(dates) > 1
