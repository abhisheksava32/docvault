import re
from collections import Counter


def word_count(text):
    if not text:
        return 0
    return len(text.split())


def reading_time(text, wpm=200):
    words = word_count(text)
    minutes = max(1, words // wpm)
    return minutes


def extract_keywords(text, top_n=10):
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "can", "to", "of", "in", "for", "on",
        "with", "at", "by", "from", "as", "into", "through", "during",
        "before", "after", "above", "below", "between", "out", "off",
        "over", "under", "again", "then", "once", "here", "there",
        "when", "where", "why", "how", "all", "both", "each", "few",
        "more", "most", "other", "some", "no", "not", "only", "same",
        "so", "than", "too", "very", "just", "but", "and", "or", "if",
        "while", "that", "this", "it", "its", "i", "we", "they", "you",
        "he", "she", "my", "your", "his", "her", "our", "their", "what",
        "which", "who", "whom", "about", "also", "really",
    }
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    filtered = [w for w in words if w not in stop_words]
    return Counter(filtered).most_common(top_n)


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    return text[:80].strip('-')


def truncate(text, max_length=200, suffix="..."):
    if not text or len(text) <= max_length:
        return text or ""
    return text[:max_length - len(suffix)].rsplit(' ', 1)[0] + suffix


def count_sentences(text):
    if not text:
        return 0
    sentences = re.split(r'[.!?]+', text)
    return len([s for s in sentences if s.strip()])


def normalize_whitespace(text):
    if not text:
        return ""
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def extract_urls(text):
    pattern = re.compile(r'https?://[^\s<>"\'\]]+')
    return pattern.findall(text)


def strip_markdown(text):
    text = re.sub(r'#{1,6}\s+', '', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'`{1,3}[^`]*`{1,3}', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', '', text)
    text = re.sub(r'^[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^>\s+', '', text, flags=re.MULTILINE)
    return text.strip()


def highlight_term(text, term, before="**", after="**"):
    if not term or not text:
        return text
    pattern = re.compile(re.escape(term), re.IGNORECASE)
    return pattern.sub(lambda m: f"{before}{m.group()}{after}", text)


def diff_texts(old_text, new_text):
    old_lines = old_text.split('\n')
    new_lines = new_text.split('\n')

    added = 0
    removed = 0
    old_set = set(old_lines)
    new_set = set(new_lines)

    for line in new_lines:
        if line not in old_set:
            added += 1
    for line in old_lines:
        if line not in new_set:
            removed += 1

    return {
        "added_lines": added,
        "removed_lines": removed,
        "old_line_count": len(old_lines),
        "new_line_count": len(new_lines),
        "changed": added > 0 or removed > 0,
    }
