import re
from datetime import datetime


def process_wiki_links(content, doc_lookup=None):
    def replace_link(match):
        text = match.group(1)
        parts = text.split("|", 1)
        target = parts[0].strip()
        display = parts[1].strip() if len(parts) > 1 else target

        if doc_lookup:
            doc = doc_lookup(target)
            if doc:
                return f'[{display}](doc:{doc.id})'
        return f'[{display}](#{target.lower().replace(" ", "-")})'

    return re.sub(r'\[\[([^\]]+)\]\]', replace_link, content)


def process_tags(content):
    def replace_tag(match):
        tag = match.group(1)
        return f'<span class="tag">{tag}</span>'

    return re.sub(r'(?<!\w)#(\w[\w-]*)', replace_tag, content)


def process_checkboxes(content):
    content = re.sub(r'- \[x\]', '<input type="checkbox" checked disabled>', content)
    content = re.sub(r'- \[ \]', '<input type="checkbox" disabled>', content)
    return content


def process_highlights(content):
    return re.sub(r'==([^=]+)==', r'<mark>\1</mark>', content)


def process_footnotes(content):
    footnotes = {}
    def collect_footnote(match):
        key = match.group(1)
        text = match.group(2)
        footnotes[key] = text
        return ""

    content = re.sub(r'^\[\^(\w+)\]:\s*(.+)$', collect_footnote, content, flags=re.MULTILINE)

    def replace_ref(match):
        key = match.group(1)
        if key in footnotes:
            return f'<sup><a href="#fn-{key}">{key}</a></sup>'
        return match.group(0)

    content = re.sub(r'\[\^(\w+)\]', replace_ref, content)

    if footnotes:
        content += '\n<hr>\n<div class="footnotes">\n'
        for key, text in footnotes.items():
            content += f'<p id="fn-{key}"><sup>{key}</sup> {text}</p>\n'
        content += '</div>\n'

    return content


def process_callouts(content):
    callout_types = {
        "note": ("info", "Note"),
        "tip": ("success", "Tip"),
        "warning": ("warning", "Warning"),
        "danger": ("danger", "Danger"),
        "info": ("info", "Info"),
    }

    lines = content.split('\n')
    result = []
    in_callout = False
    callout_class = ""
    callout_title = ""
    callout_lines = []

    for line in lines:
        match = re.match(r'^>\s*\[!(\w+)\]\s*(.*)?$', line)
        if match:
            if in_callout:
                result.append(_render_callout(callout_class, callout_title, callout_lines))
                callout_lines = []
            ct = match.group(1).lower()
            extra = match.group(2) or ""
            if ct in callout_types:
                callout_class, callout_title = callout_types[ct]
                if extra:
                    callout_title = extra
            else:
                callout_class = "info"
                callout_title = ct.title()
            in_callout = True
        elif in_callout and line.startswith('> '):
            callout_lines.append(line[2:])
        elif in_callout and line.strip() == '>':
            callout_lines.append('')
        else:
            if in_callout:
                result.append(_render_callout(callout_class, callout_title, callout_lines))
                callout_lines = []
                in_callout = False
            result.append(line)

    if in_callout:
        result.append(_render_callout(callout_class, callout_title, callout_lines))

    return '\n'.join(result)


def _render_callout(cls, title, lines):
    body = '\n'.join(lines)
    return f'<div class="callout callout-{cls}"><strong>{title}</strong><p>{body}</p></div>'


def process_all_extensions(content, doc_lookup=None):
    content = process_callouts(content)
    content = process_wiki_links(content, doc_lookup)
    content = process_tags(content)
    content = process_checkboxes(content)
    content = process_highlights(content)
    content = process_footnotes(content)
    return content


def extract_metadata_from_content(content):
    metadata = {}

    urls = re.findall(r'https?://[^\s<>"\'\]]+', content)
    if urls:
        metadata["urls"] = urls[:20]

    emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', content)
    if emails:
        metadata["emails"] = list(set(emails))[:10]

    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', content)
    if dates:
        metadata["dates_mentioned"] = list(set(dates))[:10]

    code_langs = re.findall(r'```(\w+)', content)
    if code_langs:
        metadata["code_languages"] = list(set(code_langs))

    todos = len(re.findall(r'- \[ \]', content))
    done = len(re.findall(r'- \[x\]', content))
    if todos + done > 0:
        metadata["tasks"] = {"pending": todos, "done": done, "total": todos + done}

    return metadata
