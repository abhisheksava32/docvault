from docvault.utils.formatting import (
    human_size, human_number, human_duration, truncate_middle,
    format_table, format_progress_bar, format_tag_list,
    wrap_text, strip_ansi, colorize_level, pluralize,
)


def test_human_size():
    assert human_size(500) == "500.0 B"
    assert human_size(1024) == "1.0 KB"
    assert "MB" in human_size(1048576)


def test_human_number():
    assert human_number(42) == "42"
    assert "K" in human_number(5000)
    assert "M" in human_number(2000000)


def test_human_duration():
    assert human_duration(30) == "30s"
    assert human_duration(120) == "2m"
    assert "h" in human_duration(7200)
    assert "d" in human_duration(172800)


def test_truncate_middle():
    assert truncate_middle("short", 20) == "short"
    long = "a" * 100
    result = truncate_middle(long, 20)
    assert len(result) <= 20
    assert "..." in result


def test_format_table():
    headers = ["Name", "Count"]
    rows = [["Alice", "5"], ["Bob", "3"]]
    result = format_table(headers, rows)
    assert "Alice" in result
    assert "Name" in result


def test_format_table_empty():
    assert format_table(["A"], []) == ""


def test_progress_bar():
    bar = format_progress_bar(50, 100)
    assert "50%" in bar
    assert "[" in bar


def test_progress_bar_zero():
    bar = format_progress_bar(0, 0)
    assert "0%" in bar


def test_format_tag_list():
    assert format_tag_list(["a", "b"]) == "a, b"
    result = format_tag_list(["a", "b", "c", "d", "e", "f", "g"], max_tags=3)
    assert "+4 more" in result


def test_format_tag_list_empty():
    assert format_tag_list([]) == ""


def test_wrap_text():
    text = "word " * 30
    wrapped = wrap_text(text, width=40)
    for line in wrapped.split("\n"):
        assert len(line) <= 45


def test_strip_ansi():
    colored = "\033[91mred text\033[0m"
    assert strip_ansi(colored) == "red text"


def test_colorize():
    result = colorize_level("error", "oops")
    assert "oops" in result


def test_pluralize():
    assert pluralize(1, "doc") == "1 doc"
    assert pluralize(5, "doc") == "5 docs"
    assert pluralize(0, "entry", "entries") == "0 entries"
