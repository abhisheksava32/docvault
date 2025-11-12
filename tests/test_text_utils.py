from docvault.utils.text import (
    word_count, reading_time, extract_keywords, slugify,
    truncate, count_sentences, normalize_whitespace,
    extract_urls, strip_markdown, highlight_term, diff_texts,
)


def test_word_count():
    assert word_count("hello world") == 2
    assert word_count("") == 0
    assert word_count(None) == 0


def test_reading_time():
    assert reading_time("word " * 200) == 1
    assert reading_time("word " * 600) == 3


def test_extract_keywords():
    text = "python programming is great. python helps with programming tasks."
    kw = extract_keywords(text, top_n=3)
    names = [k[0] for k in kw]
    assert "python" in names
    assert "programming" in names


def test_extract_keywords_empty():
    assert extract_keywords("") == []


def test_slugify():
    assert slugify("Hello World!") == "hello-world"
    assert slugify("What's New?") == "whats-new"
    assert slugify("  spaces  ") == "spaces"


def test_truncate():
    assert truncate("short", 100) == "short"
    assert len(truncate("word " * 100, 50)) <= 50
    assert truncate("", 10) == ""
    assert truncate(None, 10) == ""


def test_count_sentences():
    assert count_sentences("Hello. World. Test!") == 3
    assert count_sentences("") == 0
    assert count_sentences(None) == 0


def test_normalize_whitespace():
    assert normalize_whitespace("  hello   world  ") == "hello world"
    assert normalize_whitespace("a\n\n\n\nb") == "a\n\nb"
    assert normalize_whitespace("") == ""


def test_extract_urls():
    text = "Visit https://example.com and http://test.org/path for info"
    urls = extract_urls(text)
    assert len(urls) == 2
    assert "https://example.com" in urls


def test_strip_markdown():
    md = "# Hello\n\n**bold** and *italic* and `code`"
    plain = strip_markdown(md)
    assert "#" not in plain
    assert "**" not in plain
    assert "bold" in plain


def test_highlight_term():
    result = highlight_term("Hello World", "world")
    assert "**World**" in result


def test_highlight_empty():
    assert highlight_term("hello", "") == "hello"
    assert highlight_term("hello", None) == "hello"


def test_diff_texts():
    result = diff_texts("line1\nline2", "line1\nline3\nline4")
    assert result["changed"]
    assert result["added_lines"] >= 1
    assert result["removed_lines"] >= 1


def test_diff_identical():
    result = diff_texts("same\ncontent", "same\ncontent")
    assert not result["changed"]
