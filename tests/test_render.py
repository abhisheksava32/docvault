from docvault.render.markdown_render import DocRenderer


def test_render_html():
    r = DocRenderer()
    html = r.render_html("# Hello\n\nWorld", "Test")
    assert "<html>" in html
    assert "Hello" in html
    assert "Test" in html


def test_render_plain():
    r = DocRenderer()
    plain = r.render_plain("# Heading\n\n**bold** text *italic*")
    assert "#" not in plain
    assert "**" not in plain
    assert "bold" in plain


def test_extract_headings():
    r = DocRenderer()
    headings = r.extract_headings("# H1\n## H2\n### H3")
    assert len(headings) == 3
    assert headings[0]["level"] == 1
    assert headings[0]["text"] == "H1"


def test_extract_links():
    r = DocRenderer()
    links = r.extract_links("[Click](http://example.com) and [[wiki link]]")
    assert len(links) == 2


def test_extract_images():
    r = DocRenderer()
    images = r.extract_images("![alt](http://img.com/pic.png)")
    assert len(images) == 1
    assert images[0]["alt"] == "alt"


def test_extract_code_blocks():
    r = DocRenderer()
    blocks = r.extract_code_blocks("```python\nprint('hi')\n```")
    assert len(blocks) == 1
    assert blocks[0]["language"] == "python"


def test_count_elements():
    r = DocRenderer()
    content = "# H1\n\n[link](url)\n\n- item\n- item\n\n```py\ncode\n```"
    counts = r.count_elements(content)
    assert counts["headings"] == 1
    assert counts["links"] == 1
    assert counts["code_blocks"] == 1
    assert counts["lists"] >= 2
