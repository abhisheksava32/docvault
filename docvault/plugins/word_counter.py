import logging
from docvault.plugins.base import Plugin

logger = logging.getLogger(__name__)


class WordCountPlugin(Plugin):
    name = "word_counter"
    version = "1.0.0"
    description = "Tracks word count statistics across the vault"

    def __init__(self):
        self.total_words_added = 0
        self.total_words_removed = 0
        self.doc_word_counts = {}

    def on_doc_create(self, doc):
        wc = len(doc.content.split()) if doc.content else 0
        self.doc_word_counts[doc.id] = wc
        self.total_words_added += wc
        logger.info(f"New doc '{doc.title}': {wc} words")

    def on_doc_update(self, doc):
        old_wc = self.doc_word_counts.get(doc.id, 0)
        new_wc = len(doc.content.split()) if doc.content else 0
        diff = new_wc - old_wc
        if diff > 0:
            self.total_words_added += diff
        else:
            self.total_words_removed += abs(diff)
        self.doc_word_counts[doc.id] = new_wc

    def on_doc_delete(self, doc_id):
        wc = self.doc_word_counts.pop(doc_id, 0)
        self.total_words_removed += wc

    def get_stats(self):
        return {
            "total_words_added": self.total_words_added,
            "total_words_removed": self.total_words_removed,
            "net_words": self.total_words_added - self.total_words_removed,
            "tracked_docs": len(self.doc_word_counts),
        }
