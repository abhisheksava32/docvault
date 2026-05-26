from docvault.core.diff import compute_diff, unified_diff, word_diff, summarize_changes, DiffResult


def test_no_changes():
    result = compute_diff("hello\nworld", "hello\nworld")
    assert result.total_changes == 0
    assert result.similarity_ratio == 1.0


def test_added_lines():
    result = compute_diff("line1\n", "line1\nline2\n")
    assert result.added_lines >= 1


def test_removed_lines():
    result = compute_diff("line1\nline2\n", "line1\n")
    assert result.removed_lines >= 1


def test_replaced_lines():
    result = compute_diff("old text\n", "new text\n")
    assert result.total_changes > 0


def test_similarity():
    r1 = compute_diff("abc\ndef\n", "abc\ndef\n")
    r2 = compute_diff("abc\ndef\n", "xyz\nuvw\n")
    assert r1.similarity_ratio > r2.similarity_ratio


def test_change_percentage():
    result = compute_diff("a\nb\nc\n", "a\nx\nc\n")
    assert result.change_percentage > 0


def test_unified_diff():
    result = unified_diff("old\n", "new\n", "file.md", "file.md")
    assert "---" in result or "+++ " in result or result == ""


def test_word_diff():
    result = word_diff("hello beautiful world", "hello amazing world")
    assert "[-beautiful-]" in result
    assert "[+amazing+]" in result


def test_word_diff_no_change():
    result = word_diff("same text", "same text")
    assert "[-" not in result
    assert "[+" not in result


def test_summarize_no_changes():
    assert summarize_changes("same", "same") == "No changes"


def test_summarize_minor():
    result = summarize_changes("hello world foo bar baz", "hello world foo bar qux")
    assert "minor" in result.lower() or "+" in result or "-" in result


def test_diff_result_properties():
    r = DiffResult(added_lines=5, removed_lines=3, unchanged_lines=10)
    assert r.total_changes == 8
