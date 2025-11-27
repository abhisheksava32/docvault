from docvault.plugins.base import PluginManager
from docvault.plugins.word_counter import WordCountPlugin
from docvault.plugins.auto_tagger import AutoTaggerPlugin
from docvault.core.models import Document


def test_register_plugin():
    pm = PluginManager()
    p = WordCountPlugin()
    pm.register(p)
    assert len(pm.get_plugins()) == 1
    assert pm.get_plugins()[0]["name"] == "word_counter"


def test_unregister():
    pm = PluginManager()
    pm.register(WordCountPlugin())
    pm.unregister("word_counter")
    assert len(pm.get_plugins()) == 0


def test_word_counter():
    wc = WordCountPlugin()
    doc = Document(title="Test", content="hello world foo bar")
    wc.on_doc_create(doc)
    stats = wc.get_stats()
    assert stats["total_words_added"] == 4
    assert stats["tracked_docs"] == 1


def test_word_counter_update():
    wc = WordCountPlugin()
    doc = Document(id="abc", title="Test", content="one two three")
    wc.on_doc_create(doc)
    doc.content = "one two three four five"
    wc.on_doc_update(doc)
    stats = wc.get_stats()
    assert stats["total_words_added"] == 5


def test_auto_tagger():
    at = AutoTaggerPlugin()
    content = "def hello():\n    print('hello')\n\nimport os\nimport sys"
    tags = at.suggest_tags(content)
    assert "python" in tags


def test_auto_tagger_docker():
    at = AutoTaggerPlugin()
    content = "Use docker build to create a container image. Then deploy to kubernetes."
    tags = at.suggest_tags(content)
    assert "devops" in tags


def test_auto_tagger_empty():
    at = AutoTaggerPlugin()
    tags = at.suggest_tags("")
    assert isinstance(tags, list)
