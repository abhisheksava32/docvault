import re
from datetime import datetime, timedelta


def human_size(size_bytes):
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def human_number(n):
    if n < 1000:
        return str(n)
    if n < 1000000:
        return f"{n / 1000:.1f}K"
    return f"{n / 1000000:.1f}M"


def human_duration(seconds):
    if seconds < 60:
        return f"{int(seconds)}s"
    if seconds < 3600:
        return f"{int(seconds / 60)}m"
    if seconds < 86400:
        h = int(seconds / 3600)
        m = int((seconds % 3600) / 60)
        return f"{h}h {m}m" if m else f"{h}h"
    days = int(seconds / 86400)
    return f"{days}d"


def truncate_middle(text, max_len=60):
    if len(text) <= max_len:
        return text
    half = (max_len - 3) // 2
    return text[:half] + "..." + text[-half:]


def format_table(headers, rows, padding=2):
    if not rows:
        return ""
    
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(str(cell)))

    sep = " " * padding
    header_line = sep.join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    divider = sep.join("-" * w for w in col_widths)
    
    lines = [header_line, divider]
    for row in rows:
        line = sep.join(
            str(cell).ljust(col_widths[i]) if i < len(col_widths) else str(cell)
            for i, cell in enumerate(row)
        )
        lines.append(line)
    
    return "\n".join(lines)


def format_progress_bar(current, total, width=30, fill_char="=", empty_char=" "):
    if total == 0:
        pct = 0
    else:
        pct = min(current / total, 1.0)
    
    filled = int(width * pct)
    bar = fill_char * filled + empty_char * (width - filled)
    return f"[{bar}] {pct * 100:.0f}%"


def format_tree(items, indent=0, prefix=""):
    lines = []
    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        connector = "+-" if is_last else "|-"
        child_prefix = "  " if is_last else "| "
        
        if isinstance(item, dict):
            name = item.get("name", str(item))
            children = item.get("children", [])
        else:
            name = str(item)
            children = []
        
        lines.append(f"{prefix}{connector} {name}")
        if children:
            lines.extend(format_tree(children, indent + 1, prefix + child_prefix))
    
    return lines


def format_tag_list(tags, separator=", ", max_tags=5):
    if not tags:
        return ""
    if len(tags) <= max_tags:
        return separator.join(tags)
    shown = separator.join(tags[:max_tags])
    return f"{shown} +{len(tags) - max_tags} more"


def wrap_text(text, width=80):
    words = text.split()
    lines = []
    current = []
    current_len = 0
    
    for word in words:
        if current_len + len(word) + 1 > width and current:
            lines.append(" ".join(current))
            current = [word]
            current_len = len(word)
        else:
            current.append(word)
            current_len += len(word) + 1
    
    if current:
        lines.append(" ".join(current))
    
    return "\n".join(lines)


def colorize_level(level, text):
    colors = {
        "error": "\033[91m",
        "warning": "\033[93m",
        "success": "\033[92m",
        "info": "\033[94m",
        "dim": "\033[2m",
    }
    reset = "\033[0m"
    color = colors.get(level, "")
    return f"{color}{text}{reset}" if color else text


def strip_ansi(text):
    return re.sub(r'\033\[[0-9;]*m', '', text)


def pluralize(count, singular, plural=None):
    if plural is None:
        plural = singular + "s"
    return f"{count} {singular}" if count == 1 else f"{count} {plural}"
