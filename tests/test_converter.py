from docvault.render.converter import (
    MarkdownToText, TextToMarkdown, convert_html_to_text, detect_format,
)


def test_md_to_text_headings():
    md = "# Title\n\n## Section\n\nContent here"
    result = MarkdownToText().convert(md)
    assert "TITLE" in result
    assert "#" not in result


def test_md_to_text_emphasis():
    md = "**bold** and *italic* and ~~strike~~"
    result = MarkdownToText().convert(md)
    assert "**" not in result
    assert "bold" in result


def test_md_to_text_links():
    md = "[click here](http://example.com)"
    result = MarkdownToText().convert(md)
    assert "click here" in result
    assert "http" not in result


def test_md_to_text_code():
    md = "Use `print()` function\n\n```python\nprint('hello')\n```"
    result = MarkdownToText().convert(md)
    assert "`" not in result
    assert "print" in result


def test_md_to_text_lists():
    md = "- item 1\n- item 2\n\n1. first\n2. second"
    result = MarkdownToText().convert(md)
    assert "item 1" in result


def test_md_to_text_blockquote():
    md = "> This is a quote"
    result = MarkdownToText().convert(md)
    assert "quote" in result
    assert ">" not in result


def test_md_to_text_frontmatter():
    md = "---\ntitle: Test\n---\n\nContent"
    result = MarkdownToText().convert(md)
    assert "Content" in result
    assert "---" not in result


def test_text_to_md():
    text = "MY TITLE\n\nSome paragraph text here."
    result = TextToMarkdown().convert(text)
    assert "##" in result


def test_html_to_text():
    html_doc = "<h1>Title</h1><p>Hello <strong>world</strong></p>"
    result = convert_html_to_text(html_doc)
    assert "Title" in result
    assert "**world**" in result


def test_html_strips_scripts():
    html_doc = "<p>text</p><script>alert('xss')</script>"
    result = convert_html_to_text(html_doc)
    assert "alert" not in result


def test_detect_markdown():
    assert detect_format("# Heading\n\nContent") == "markdown"


def test_detect_json():
    assert detect_format('{"key": "value"}') == "json"


def test_detect_html():
    assert detect_format("<!DOCTYPE html><html>") == "html"


def test_detect_text():
    assert detect_format("just plain text") == "text"
