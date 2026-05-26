import difflib
from dataclasses import dataclass


@dataclass
class DiffResult:
    added_lines: int = 0
    removed_lines: int = 0
    changed_lines: int = 0
    unchanged_lines: int = 0
    similarity_ratio: float = 0.0
    hunks: list = None

    def __post_init__(self):
        if self.hunks is None:
            self.hunks = []

    @property
    def total_changes(self):
        return self.added_lines + self.removed_lines + self.changed_lines

    @property
    def change_percentage(self):
        total = self.added_lines + self.removed_lines + self.unchanged_lines
        if total == 0:
            return 0.0
        return round(self.total_changes / total * 100, 1)


def compute_diff(old_text, new_text):
    old_lines = old_text.splitlines(keepends=True)
    new_lines = new_text.splitlines(keepends=True)
    
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    ratio = matcher.ratio()
    
    added = 0
    removed = 0
    unchanged = 0
    hunks = []
    
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            unchanged += i2 - i1
        elif tag == "replace":
            removed += i2 - i1
            added += j2 - j1
            hunks.append({
                "type": "replace",
                "old_start": i1, "old_end": i2,
                "new_start": j1, "new_end": j2,
                "old_text": "".join(old_lines[i1:i2]),
                "new_text": "".join(new_lines[j1:j2]),
            })
        elif tag == "delete":
            removed += i2 - i1
            hunks.append({
                "type": "delete",
                "old_start": i1, "old_end": i2,
                "old_text": "".join(old_lines[i1:i2]),
            })
        elif tag == "insert":
            added += j2 - j1
            hunks.append({
                "type": "insert",
                "new_start": j1, "new_end": j2,
                "new_text": "".join(new_lines[j1:j2]),
            })

    return DiffResult(
        added_lines=added, removed_lines=removed,
        unchanged_lines=unchanged, similarity_ratio=round(ratio, 4),
        hunks=hunks,
    )


def unified_diff(old_text, new_text, old_name="old", new_name="new", context=3):
    old_lines = old_text.splitlines(keepends=True)
    new_lines = new_text.splitlines(keepends=True)
    diff = difflib.unified_diff(old_lines, new_lines, fromfile=old_name, tofile=new_name, n=context)
    return "".join(diff)


def html_diff(old_text, new_text, old_name="Previous", new_name="Current"):
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    differ = difflib.HtmlDiff(tabsize=4, wrapcolumn=80)
    return differ.make_file(old_lines, new_lines, fromdesc=old_name, todesc=new_name, context=True, numlines=3)


def word_diff(old_text, new_text):
    old_words = old_text.split()
    new_words = new_text.split()
    matcher = difflib.SequenceMatcher(None, old_words, new_words)
    
    result = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            result.extend(old_words[i1:i2])
        elif tag == "replace":
            result.append("[-" + " ".join(old_words[i1:i2]) + "-]")
            result.append("[+" + " ".join(new_words[j1:j2]) + "+]")
        elif tag == "delete":
            result.append("[-" + " ".join(old_words[i1:i2]) + "-]")
        elif tag == "insert":
            result.append("[+" + " ".join(new_words[j1:j2]) + "+]")
    
    return " ".join(result)


def summarize_changes(old_text, new_text):
    diff = compute_diff(old_text, new_text)
    
    if diff.total_changes == 0:
        return "No changes"
    
    parts = []
    if diff.added_lines > 0:
        parts.append(f"+{diff.added_lines} lines")
    if diff.removed_lines > 0:
        parts.append(f"-{diff.removed_lines} lines")
    
    if diff.similarity_ratio > 0.9:
        parts.append("minor edit")
    elif diff.similarity_ratio > 0.5:
        parts.append("moderate changes")
    else:
        parts.append("major rewrite")
    
    return ", ".join(parts)
