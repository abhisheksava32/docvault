import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, Float, Index
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from docvault.core.models import Document, DocType, DocStatus, DocVersion, DocLink, Tag, Folder


class Base(DeclarativeBase):
    pass


class DocTable(Base):
    __tablename__ = "documents"
    id = Column(String(12), primary_key=True)
    title = Column(String(500), nullable=False, index=True)
    content = Column(Text, nullable=False, default="")
    doc_type = Column(String(20), default="note")
    status = Column(String(20), default="draft", index=True)
    tags_json = Column(Text, default="[]")
    folder = Column(String(500), default="", index=True)
    author = Column(String(200), default="")
    source_url = Column(String(1000), default="")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow)
    metadata_json = Column(Text, default="{}")
    pinned = Column(Boolean, default=False)
    word_count = Column(Integer, default=0)
    content_hash = Column(String(16), default="")


class VersionTable(Base):
    __tablename__ = "versions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    doc_id = Column(String(12), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    title = Column(String(500), default="")
    content = Column(Text, default="")
    diff_summary = Column(Text, default="")
    content_hash = Column(String(16), default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class LinkTable(Base):
    __tablename__ = "links"
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(String(12), nullable=False, index=True)
    target_id = Column(String(12), nullable=False, index=True)
    link_text = Column(String(500), default="")
    link_type = Column(String(50), default="reference")
    created_at = Column(DateTime, default=datetime.utcnow)


class TagTable(Base):
    __tablename__ = "tags"
    name = Column(String(100), primary_key=True)
    color = Column(String(7), default="")
    doc_count = Column(Integer, default=0)
    last_used = Column(DateTime, default=datetime.utcnow)


class FolderTable(Base):
    __tablename__ = "folders"
    path = Column(String(500), primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    parent = Column(String(500), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    doc_count = Column(Integer, default=0)


class VaultDB:
    def __init__(self, db_path: str = "vault.db"):
        self.engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _to_model(self, row: DocTable) -> Document:
        tags = json.loads(row.tags_json) if row.tags_json else []
        metadata = json.loads(row.metadata_json) if row.metadata_json else {}
        return Document(
            id=row.id, title=row.title, content=row.content,
            doc_type=DocType(row.doc_type), status=DocStatus(row.status),
            tags=tags, folder=row.folder, author=row.author,
            source_url=row.source_url, created_at=row.created_at,
            updated_at=row.updated_at, metadata=metadata,
            pinned=row.pinned, word_count=row.word_count,
        )

    def save_doc(self, doc: Document) -> str:
        session = self.Session()
        try:
            doc.updated_at = datetime.utcnow()
            doc.word_count = len(doc.content.split()) if doc.content else 0
            existing = session.query(DocTable).filter(DocTable.id == doc.id).first()
            if existing:
                existing.title = doc.title
                existing.content = doc.content
                existing.doc_type = doc.doc_type.value
                existing.status = doc.status.value
                existing.tags_json = json.dumps(doc.tags)
                existing.folder = doc.folder
                existing.author = doc.author
                existing.source_url = doc.source_url
                existing.updated_at = doc.updated_at
                existing.metadata_json = json.dumps(doc.metadata)
                existing.pinned = doc.pinned
                existing.word_count = doc.word_count
                existing.content_hash = doc.content_hash
            else:
                row = DocTable(
                    id=doc.id, title=doc.title, content=doc.content,
                    doc_type=doc.doc_type.value, status=doc.status.value,
                    tags_json=json.dumps(doc.tags), folder=doc.folder,
                    author=doc.author, source_url=doc.source_url,
                    created_at=doc.created_at, updated_at=doc.updated_at,
                    metadata_json=json.dumps(doc.metadata), pinned=doc.pinned,
                    word_count=doc.word_count, content_hash=doc.content_hash,
                )
                session.add(row)
            session.commit()
            return doc.id
        finally:
            session.close()

    def get_doc(self, doc_id: str) -> Document | None:
        session = self.Session()
        try:
            row = session.query(DocTable).filter(DocTable.id == doc_id).first()
            return self._to_model(row) if row else None
        finally:
            session.close()

    def delete_doc(self, doc_id: str) -> bool:
        session = self.Session()
        try:
            row = session.query(DocTable).filter(DocTable.id == doc_id).first()
            if not row:
                return False
            session.delete(row)
            session.query(VersionTable).filter(VersionTable.doc_id == doc_id).delete()
            session.query(LinkTable).filter(
                (LinkTable.source_id == doc_id) | (LinkTable.target_id == doc_id)
            ).delete()
            session.commit()
            return True
        finally:
            session.close()

    def list_docs(self, folder: str = None, tag: str = None, doc_type: str = None,
                  status: str = None, pinned: bool = None, search: str = None,
                  sort_by: str = "updated_at", limit: int = 100, offset: int = 0) -> list[Document]:
        session = self.Session()
        try:
            q = session.query(DocTable)
            if folder is not None:
                q = q.filter(DocTable.folder == folder)
            if doc_type:
                q = q.filter(DocTable.doc_type == doc_type)
            if status:
                q = q.filter(DocTable.status == status)
            if pinned is not None:
                q = q.filter(DocTable.pinned == pinned)
            if tag:
                q = q.filter(DocTable.tags_json.like(f'%"{tag}"%'))
            if search:
                pattern = f"%{search}%"
                q = q.filter(
                    (DocTable.title.like(pattern)) | (DocTable.content.like(pattern))
                )

            if sort_by == "created_at":
                q = q.order_by(DocTable.created_at.desc())
            elif sort_by == "title":
                q = q.order_by(DocTable.title)
            elif sort_by == "word_count":
                q = q.order_by(DocTable.word_count.desc())
            else:
                q = q.order_by(DocTable.updated_at.desc())

            rows = q.offset(offset).limit(limit).all()
            return [self._to_model(r) for r in rows]
        finally:
            session.close()

    def count_docs(self, folder: str = None, status: str = None) -> int:
        session = self.Session()
        try:
            q = session.query(DocTable)
            if folder:
                q = q.filter(DocTable.folder == folder)
            if status:
                q = q.filter(DocTable.status == status)
            return q.count()
        finally:
            session.close()

    def save_version(self, version: DocVersion):
        session = self.Session()
        try:
            row = VersionTable(
                doc_id=version.doc_id, version=version.version,
                title=version.title, content=version.content,
                diff_summary=version.diff_summary,
                content_hash=version.content_hash,
                created_at=version.created_at,
            )
            session.add(row)
            session.commit()
        finally:
            session.close()

    def get_versions(self, doc_id: str) -> list[DocVersion]:
        session = self.Session()
        try:
            rows = session.query(VersionTable).filter(
                VersionTable.doc_id == doc_id
            ).order_by(VersionTable.version.desc()).all()
            return [
                DocVersion(
                    doc_id=r.doc_id, version=r.version,
                    content=r.content, title=r.title,
                    diff_summary=r.diff_summary,
                    content_hash=r.content_hash,
                    created_at=r.created_at,
                )
                for r in rows
            ]
        finally:
            session.close()

    def save_link(self, link: DocLink):
        session = self.Session()
        try:
            row = LinkTable(
                source_id=link.source_id, target_id=link.target_id,
                link_text=link.link_text, link_type=link.link_type,
            )
            session.add(row)
            session.commit()
        finally:
            session.close()

    def get_links_from(self, doc_id: str) -> list[DocLink]:
        session = self.Session()
        try:
            rows = session.query(LinkTable).filter(LinkTable.source_id == doc_id).all()
            return [
                DocLink(source_id=r.source_id, target_id=r.target_id,
                        link_text=r.link_text, link_type=r.link_type)
                for r in rows
            ]
        finally:
            session.close()

    def get_backlinks(self, doc_id: str) -> list[DocLink]:
        session = self.Session()
        try:
            rows = session.query(LinkTable).filter(LinkTable.target_id == doc_id).all()
            return [
                DocLink(source_id=r.source_id, target_id=r.target_id,
                        link_text=r.link_text, link_type=r.link_type)
                for r in rows
            ]
        finally:
            session.close()

    def get_all_tags(self) -> list[Tag]:
        session = self.Session()
        try:
            rows = session.query(TagTable).order_by(TagTable.doc_count.desc()).all()
            return [Tag(name=r.name, color=r.color, doc_count=r.doc_count) for r in rows]
        finally:
            session.close()

    def update_tag_counts(self):
        session = self.Session()
        try:
            all_docs = session.query(DocTable).all()
            tag_counts = {}
            for doc in all_docs:
                tags = json.loads(doc.tags_json) if doc.tags_json else []
                for tag in tags:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1

            session.query(TagTable).delete()
            for name, count in tag_counts.items():
                session.add(TagTable(name=name, doc_count=count))
            session.commit()
        finally:
            session.close()

    def get_folders(self) -> list[Folder]:
        session = self.Session()
        try:
            rows = session.query(FolderTable).order_by(FolderTable.path).all()
            return [
                Folder(name=r.name, path=r.path, description=r.description,
                       parent=r.parent, doc_count=r.doc_count)
                for r in rows
            ]
        finally:
            session.close()

    def save_folder(self, folder: Folder):
        session = self.Session()
        try:
            existing = session.query(FolderTable).filter(FolderTable.path == folder.full_path).first()
            if existing:
                existing.description = folder.description
                existing.doc_count = folder.doc_count
            else:
                session.add(FolderTable(
                    path=folder.full_path, name=folder.name,
                    description=folder.description, parent=folder.parent,
                    doc_count=folder.doc_count,
                ))
            session.commit()
        finally:
            session.close()

    def get_stats(self) -> dict:
        session = self.Session()
        try:
            total = session.query(DocTable).count()
            published = session.query(DocTable).filter(DocTable.status == "published").count()
            drafts = session.query(DocTable).filter(DocTable.status == "draft").count()
            archived = session.query(DocTable).filter(DocTable.status == "archived").count()
            total_words = sum(r[0] or 0 for r in session.query(DocTable.word_count).all())
            tags = session.query(TagTable).count()
            folders = session.query(FolderTable).count()
            versions = session.query(VersionTable).count()
            links = session.query(LinkTable).count()
            return {
                "total_docs": total, "published": published,
                "drafts": drafts, "archived": archived,
                "total_words": total_words, "total_tags": tags,
                "total_folders": folders, "total_versions": versions,
                "total_links": links,
            }
        finally:
            session.close()
