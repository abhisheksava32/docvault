import re
import html
from datetime import datetime


class MarkdownToText:
    def convert(self, md_content):
        text = md_content
        text = self._remove_frontmatter(text)
        text = self._convert_headings(text)
        text = self._convert_emphasis(text)
        text = self._convert_links(text)
        text = self._convert_images(text)
        text = self._convert_code_blocks(text)
        text = self._convert_inline_code(text)
        text = self._convert_blockquotes(text)
        text = self._convert_lists(text)
        text = self._convert_horizontal_rules(text)
        text = self._convert_tables(text)
        text = self._clean_whitespace(text)
        return text

    def _remove_frontmatter(self, text):
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                return parts[2].strip()
        return text

    def _convert_headings(self, text):
        for level in range(6, 0, -1):
            pattern = f"^{'#' * level}\\s+(.+)$"
            text = re.sub(pattern, lambda m: m.group(1).upper() if level <= 2 else m.group(1), text, flags=re.MULTILINE)
        text = re.sub(r'^(.+)\n=+\s*$', lambda m: m.group(1).upper(), text, flags=re.MULTILINE)
        text = re.sub(r'^(.+)\n-+\s*$', lambda m: m.group(1), text, flags=re.MULTILINE)
        return text

    def _convert_emphasis(self, text):
        text = re.sub(r'\*\*\*([^*]+)\*\*\*', r'\1', text)
        text = re.sub(r'___([^_]+)___', r'\1', text)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'__([^_]+)__', r'\1', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'_([^_]+)_', r'\1', text)
        text = re.sub(r'~~([^~]+)~~', r'\1', text)
        text = re.sub(r'==([^=]+)==', r'\1', text)
        return text

    def _convert_links(self, text):
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = re.sub(r'\[\[([^\]|]+?)(?:\|([^\]]+))?\]\]', lambda m: m.group(2) or m.group(1), text)
        text = re.sub(r'<(https?://[^>]+)>', r'\1', text)
        return text

    def _convert_images(self, text):
        text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', lambda m: f'[Image: {m.group(1)}]' if m.group(1) else '', text)
        return text

    def _convert_code_blocks(self, text):
        def replace_block(m):
            lang = m.group(1) or ""
            code = m.group(2).strip()
            if lang:
                return f"\n[Code ({lang})]\n{code}\n"
            return f"\n{code}\n"
        text = re.sub(r'```(\w*)\n(.*?)```', replace_block, text, flags=re.DOTALL)
        return text

    def _convert_inline_code(self, text):
        return re.sub(r'`([^`]+)`', r'\1', text)

    def _convert_blockquotes(self, text):
        lines = text.split('\n')
        result = []
        for line in lines:
            if line.startswith('> '):
                result.append('  ' + line[2:])
            elif line.strip() == '>':
                result.append('')
            else:
                result.append(line)
        return '\n'.join(result)

    def _convert_lists(self, text):
        text = re.sub(r'^\s*[-*+]\s+\[x\]\s*', '  [done] ', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*[-*+]\s+\[ \]\s*', '  [todo] ', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*[-*+]\s+', '  - ', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*(\d+)\.\s+', r'  \1. ', text, flags=re.MULTILINE)
        return text

    def _convert_horizontal_rules(self, text):
        return re.sub(r'^[-*_]{3,}\s*$', '-' * 40, text, flags=re.MULTILINE)

    def _convert_tables(self, text):
        lines = text.split('\n')
        result = []
        for line in lines:
            if re.match(r'^\|[-:| ]+\|$', line.strip()):
                continue
            if '|' in line and line.strip().startswith('|'):
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                result.append('  '.join(cells))
            else:
                result.append(line)
        return '\n'.join(result)

    def _clean_whitespace(self, text):
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+$', '', text, flags=re.MULTILINE)
        return text.strip()


class TextToMarkdown:
    def convert(self, text, title=""):
        lines = text.strip().split('\n')
        md_lines = []

        if title:
            md_lines.append(f"# {title}\n")

        in_list = False
        for line in lines:
            stripped = line.strip()

            if not stripped:
                md_lines.append("")
                in_list = False
                continue

            if stripped.startswith("  - "):
                md_lines.append(f"- {stripped[4:]}")
                in_list = True
                continue

            if re.match(r'^\d+\.\s', stripped):
                md_lines.append(stripped)
                in_list = True
                continue

            if stripped.isupper() and len(stripped) < 100:
                md_lines.append(f"\n## {stripped.title()}\n")
                continue

            md_lines.append(stripped)

        return '\n'.join(md_lines)


def convert_html_to_text(html_content):
    text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
    text = re.sub(r'<br\s*/?\s*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<p[^>]*>', '\n\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</p>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<h(\d)[^>]*>(.*?)</h\1>', lambda m: f"\n{'#' * int(m.group(1))} {m.group(2)}\n", text, flags=re.IGNORECASE)
    text = re.sub(r'<li[^>]*>(.*?)</li>', lambda m: f"- {m.group(1)}", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r'[\2](\1)', text, flags=re.IGNORECASE)
    text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', text, flags=re.IGNORECASE)
    text = re.sub(r'<em>(.*?)</em>', r'*\1*', text, flags=re.IGNORECASE)
    text = re.sub(r'<code>(.*?)</code>', r'`\1`', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    text = html.unescape(text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def detect_format(content):
    if content.strip().startswith('{') or content.strip().startswith('['):
        return "json"
    if content.strip().startswith('<!DOCTYPE') or content.strip().startswith('<html'):
        return "html"
    if re.search(r'^#{1,6}\s', content, re.MULTILINE):
        return "markdown"
    if content.strip().startswith('---\n'):
        return "markdown"
    if re.search(r'```\w*\n', content):
        return "markdown"
    return "text"
