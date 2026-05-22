from docvault.render.extensions import (
    process_wiki_links, process_tags, process_checkboxes,
    process_highlights, process_footnotes, process_callouts,
    process_all_extensions, extract_metadata_from_content,
)


def test_wiki_links():
    result = process_wiki_links("See [[My Document]] for details")
    assert "[My Document]" in result


def test_wiki_links_with_alias():
    result = process_wiki_links("See [[target|display text]]")
    assert "display text" in result


def test_process_tags():
    result = process_tags("Check out #python and #coding")
    assert "tag" in result
    assert "python" in result


def test_process_checkboxes():
    result = process_checkboxes("- [ ] pending\n- [x] done")
    assert "checkbox" in result
    assert "checked" in result


def test_process_highlights():
    result = process_highlights("This is ==important== text")
    assert "<mark>important</mark>" in result


def test_footnotes():
    content = "Text with reference[^1]\n\n[^1]: This is footnote"
    result = process_footnotes(content)
    assert "fn-1" in result


def test_callouts():
    content = "> [!warning] Be careful\n> This is dangerous"
    result = process_callouts(content)
    assert "callout" in result
    assert "Be careful" in result


def test_process_all():
    content = "See [[doc]] with #tag and ==highlight=="
    result = process_all_extensions(content)
    assert "tag" in result
    assert "mark" in result


def test_extract_metadata_urls():
    content = "Visit https://example.com for more"
    meta = extract_metadata_from_content(content)
    assert "urls" in meta
    assert "https://example.com" in meta["urls"]


def test_extract_metadata_tasks():
    content = "- [ ] pending\n- [x] done\n- [ ] another"
    meta = extract_metadata_from_content(content)
    assert meta["tasks"]["pending"] == 2
    assert meta["tasks"]["done"] == 1


def test_extract_metadata_code():
    content = "```python\nprint('hi')\n```\n```javascript\nconsole.log('hi')\n```"
    meta = extract_metadata_from_content(content)
    assert "python" in meta["code_languages"]
    assert "javascript" in meta["code_languages"]


def test_extract_metadata_dates():
    content = "Meeting on 2024-03-15 and follow-up on 2024-03-22"
    meta = extract_metadata_from_content(content)
    assert "dates_mentioned" in meta
    assert "2024-03-15" in meta["dates_mentioned"]


def test_extract_metadata_empty():
    meta = extract_metadata_from_content("simple text no special stuff")
    assert "urls" not in meta
    assert "tasks" not in meta
