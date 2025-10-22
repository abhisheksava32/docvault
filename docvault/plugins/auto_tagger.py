import re
from collections import Counter
from docvault.plugins.base import Plugin
from docvault.utils.text import extract_keywords


class AutoTaggerPlugin(Plugin):
    name = "auto_tagger"
    version = "1.0.0"
    description = "Suggests tags based on document content"

    TAG_RULES = {
        r'\bpython\b|\bdef\s+\w+|import\s+\w+': "python",
        r'\bjavascript\b|\bfunction\s+\w+|\bconst\s+\w+': "javascript",
        r'\breact\b|\bjsx\b|\bcomponent': "react",
        r'\bdocker\b|\bcontainer\b|\bkubernetes\b': "devops",
        r'\bapi\b|\bendpoint\b|\brest\b|\bgraphql\b': "api",
        r'\bdatabase\b|\bsql\b|\bquery\b|\btable\b': "database",
        r'\bbug\b|\bfix\b|\berror\b|\bcrash\b': "bugfix",
        r'\btodo\b|\btask\b|\b\[ \]\b': "todo",
        r'\bmeeting\b|\bagenda\b|\battendees\b': "meeting",
        r'\bdesign\b|\barchitecture\b|\bpattern\b': "design",
    }

    def on_doc_create(self, doc):
        pass

    def on_doc_update(self, doc):
        pass

    def on_doc_delete(self, doc_id):
        pass

    def suggest_tags(self, content, max_tags=5):
        suggestions = set()
        text = content.lower()

        for pattern, tag in self.TAG_RULES.items():
            if re.search(pattern, text, re.IGNORECASE):
                suggestions.add(tag)

        keywords = extract_keywords(content, top_n=max_tags)
        for word, count in keywords:
            if count >= 3 and len(word) > 3:
                suggestions.add(word)

        return list(suggestions)[:max_tags]
