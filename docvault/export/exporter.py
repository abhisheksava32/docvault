import json
import csv
import io
import os
import zipfile
from datetime import datetime
from docvault.core.models import Document


class VaultExporter:
    def to_json(self, docs: list[Document], pretty: bool = True) -> str:
        data = [d.to_dict() for d in docs]
        indent = 2 if pretty else None
        return json.dumps(data, indent=indent, default=str)

    def to_csv(self, docs: list[Document]) -> str:
        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)
        writer.writerow(["id", "title", "doc_type", "status", "tags", "folder",
                         "author", "word_count", "created_at", "updated_at"])
        for doc in docs:
            writer.writerow([
                doc.id, doc.title, doc.doc_type.value, doc.status.value,
                ";".join(doc.tags), doc.folder, doc.author,
                doc.word_count, doc.created_at.isoformat(), doc.updated_at.isoformat(),
            ])
        return output.getvalue()

    def to_markdown_files(self, docs: list[Document], output_dir: str):
        os.makedirs(output_dir, exist_ok=True)
        for doc in docs:
            frontmatter = f"---\ntitle: {doc.title}\ntags: {doc.tags}\ntype: {doc.doc_type.value}\ndate: {doc.created_at.isoformat()}\n---\n\n"
            filename = f"{doc.slug or doc.id}.md"
            filepath = os.path.join(output_dir, filename)
            with open(filepath, "w") as f:
                f.write(frontmatter + doc.content)

    def to_html_files(self, docs: list[Document], output_dir: str):
        from docvault.render.markdown_render import DocRenderer
        renderer = DocRenderer()
        os.makedirs(output_dir, exist_ok=True)
        for doc in docs:
            html = renderer.render_html(doc.content, doc.title)
            filename = f"{doc.slug or doc.id}.html"
            filepath = os.path.join(output_dir, filename)
            with open(filepath, "w") as f:
                f.write(html)

    def to_zip(self, docs: list[Document], zip_path: str, include_html: bool = False):
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for doc in docs:
                md_name = f"docs/{doc.slug or doc.id}.md"
                frontmatter = f"---\ntitle: {doc.title}\ntags: {doc.tags}\n---\n\n"
                zf.writestr(md_name, frontmatter + doc.content)

                if include_html:
                    from docvault.render.markdown_render import DocRenderer
                    renderer = DocRenderer()
                    html = renderer.render_html(doc.content, doc.title)
                    html_name = f"html/{doc.slug or doc.id}.html"
                    zf.writestr(html_name, html)

            manifest = self.to_json(docs)
            zf.writestr("manifest.json", manifest)


class VaultImporter:
    def from_json(self, json_str: str) -> list[Document]:
        data = json.loads(json_str)
        if isinstance(data, dict):
            data = [data]
        return [Document.from_dict(d) for d in data]

    def from_csv(self, csv_str: str) -> list[Document]:
        reader = csv.DictReader(io.StringIO(csv_str))
        docs = []
        for row in reader:
            tags = row.get("tags", "").split(";") if row.get("tags") else []
            doc = Document(
                title=row.get("title", ""),
                content=row.get("content", ""),
                doc_type=DocType(row.get("doc_type", "note")) if row.get("doc_type") else DocType.NOTE,
                tags=[t.strip() for t in tags if t.strip()],
                folder=row.get("folder", ""),
                author=row.get("author", ""),
            )
            docs.append(doc)
        return docs

    def from_markdown_file(self, filepath: str) -> Document:
        with open(filepath) as f:
            content = f.read()

        title = os.path.splitext(os.path.basename(filepath))[0]
        tags = []
        body = content

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                import yaml
                try:
                    meta = yaml.safe_load(parts[1])
                    if isinstance(meta, dict):
                        title = meta.get("title", title)
                        tags = meta.get("tags", [])
                        if isinstance(tags, str):
                            tags = [t.strip() for t in tags.split(",")]
                except Exception:
                    pass
                body = parts[2].strip()

        return Document(title=title, content=body, tags=tags)

    def from_directory(self, dir_path: str, pattern: str = "*.md") -> list[Document]:
        import glob
        files = glob.glob(os.path.join(dir_path, "**", pattern), recursive=True)
        docs = []
        for filepath in sorted(files):
            try:
                doc = self.from_markdown_file(filepath)
                doc.folder = os.path.relpath(os.path.dirname(filepath), dir_path)
                if doc.folder == ".":
                    doc.folder = ""
                docs.append(doc)
            except Exception:
                continue
        return docs
