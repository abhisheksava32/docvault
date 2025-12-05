from docvault.render.templates import get_template, list_templates, render_template, BUILTIN_TEMPLATES


def test_list_templates():
    names = list_templates()
    assert "note" in names
    assert "meeting" in names
    assert "daily" in names
    assert len(names) >= 7


def test_get_template():
    t = get_template("meeting")
    assert t is not None
    assert "Attendees" in t["content"]
    assert "meeting" in t.get("tags", [])


def test_get_nonexistent():
    assert get_template("nonexistent") is None


def test_date_substitution():
    t = get_template("daily")
    import datetime
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    assert today in t["title"]


def test_render_with_variables():
    t = render_template("note", {"title": "Custom"})
    assert t is not None


def test_all_templates_valid():
    for name in list_templates():
        t = get_template(name)
        assert t is not None
        assert "content" in t
        assert "title" in t
