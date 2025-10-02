import re
import markdown
from pygments import highlight
from pygments.lexers import get_lexer_by_name, TextLexer
from pygments.formatters import HtmlFormatter


class DocRenderer:
    def __init__(self, extensions=None):
        self.extensions = extensions or [
            "fenced_code", "tables", "toc", "footnotes",
            "attr_list", "def_list", "abbr", "md_in_html",
        ]

    def render_html(self, content: str, title: str = "") -> str:
        md = markdown.Markdown(extensions=self.extensions)
        body = md.convert(content)
        body = self._highlight_code_blocks(body)
        toc = getattr(md, "toc", "")
        return self._wrap_html(body, title, toc)

    def render_plain(self, content: str) -> str:
        text = re.sub(r'#+ ', '', content)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'`([^`]+)`', r'\1', text)
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', r'[image: \1]', text)
        text = re.sub(r'^[-*+] ', '  - ', text, flags=re.MULTILINE)
        text = re.sub(r'^\d+\. ', '  ', text, flags=re.MULTILINE)
        text = re.sub(r'^>{1,} ?', '', text, flags=re.MULTILINE)
        text = re.sub(r'^---+$', '-' * 40, text, flags=re.MULTILINE)
        return text.strip()

    def extract_headings(self, content: str) -> list[dict]:
        headings = []
        for match in re.finditer(r'^(#{1,6})\s+(.+)$', content, re.MULTILINE):
            level = len(match.group(1))
            text = match.group(2).strip()
            headings.append({"level": level, "text": text})
        return headings

    def extract_links(self, content: str) -> list[dict]:
        links = []
        for match in re.finditer(r'\[([^\]]+)\]\(([^\)]+)\)', content):
            links.append({"text": match.group(1), "url": match.group(2)})
        for match in re.finditer(r'\[\[([^\]]+)\]\]', content):
            links.append({"text": match.group(1), "url": f"doc:{match.group(1)}"})
        return links

    def extract_images(self, content: str) -> list[dict]:
        images = []
        for match in re.finditer(r'!\[([^\]]*)\]\(([^\)]+)\)', content):
            images.append({"alt": match.group(1), "src": match.group(2)})
        return images

    def extract_code_blocks(self, content: str) -> list[dict]:
        blocks = []
        for match in re.finditer(r'```(\w*)\n(.*?)```', content, re.DOTALL):
            lang = match.group(1) or "text"
            code = match.group(2).strip()
            blocks.append({"language": lang, "code": code, "lines": code.count('\n') + 1})
        return blocks

    def count_elements(self, content: str) -> dict:
        return {
            "headings": len(self.extract_headings(content)),
            "links": len(self.extract_links(content)),
            "images": len(self.extract_images(content)),
            "code_blocks": len(self.extract_code_blocks(content)),
            "paragraphs": len(re.findall(r'\n\n', content)) + 1,
            "lists": len(re.findall(r'^\s*[-*+]\s', content, re.MULTILINE)),
        }

    def _highlight_code_blocks(self, html: str) -> str:
        def replace_code(match):
            lang = match.group(1) or "text"
            code = match.group(2)
            try:
                lexer = get_lexer_by_name(lang)
            except Exception:
                lexer = TextLexer()
            formatter = HtmlFormatter(nowrap=True)
            highlighted = highlight(code, lexer, formatter)
            return f'<pre><code class="lang-{lang}">{highlighted}</code></pre>'

        pattern = r'<pre><code class="language-(\w+)">(.*?)</code></pre>'
        return re.sub(pattern, replace_code, html, flags=re.DOTALL)

    def _wrap_html(self, body: str, title: str, toc: str) -> str:
        css = HtmlFormatter().get_style_defs('.highlight')
        return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>
body {{ font-family: -apple-system, sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; line-height: 1.6; color: #333; }}
h1, h2, h3 {{ color: #111; }}
code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; }}
pre {{ background: #f8f8f8; padding: 16px; border-radius: 6px; overflow-x: auto; }}
blockquote {{ border-left: 4px solid #ddd; margin: 0; padding: 0 16px; color: #666; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background: #f5f5f5; }}
.toc {{ background: #f9f9f9; padding: 16px; border-radius: 6px; margin-bottom: 24px; }}
{css}
</style></head><body>
{"<h1>" + title + "</h1>" if title else ""}
{"<div class='toc'>" + toc + "</div>" if toc else ""}
{body}
</body></html>"""
