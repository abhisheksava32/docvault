from datetime import datetime
from docvault.core.models import Document, DocStatus
from docvault.core.service import VaultService


class BatchOperations:
    def __init__(self, service: VaultService):
        self.svc = service

    def bulk_tag(self, doc_ids, tags_to_add=None, tags_to_remove=None):
        results = {"updated": 0, "skipped": 0, "errors": []}
        for doc_id in doc_ids:
            doc = self.svc.get_doc(doc_id)
            if not doc:
                results["errors"].append(f"{doc_id}: not found")
                continue
            current_tags = list(doc.tags)
            if tags_to_add:
                for tag in tags_to_add:
                    if tag.lower() not in [t.lower() for t in current_tags]:
                        current_tags.append(tag)
            if tags_to_remove:
                current_tags = [t for t in current_tags if t.lower() not in [r.lower() for r in tags_to_remove]]
            self.svc.update_doc(doc_id, tags=current_tags)
            results["updated"] += 1
        return results

    def bulk_move(self, doc_ids, target_folder):
        results = {"moved": 0, "errors": []}
        for doc_id in doc_ids:
            doc = self.svc.get_doc(doc_id)
            if not doc:
                results["errors"].append(f"{doc_id}: not found")
                continue
            self.svc.update_doc(doc_id, folder=target_folder)
            results["moved"] += 1
        return results

    def bulk_status(self, doc_ids, new_status):
        results = {"updated": 0, "errors": []}
        for doc_id in doc_ids:
            doc = self.svc.get_doc(doc_id)
            if not doc:
                results["errors"].append(f"{doc_id}: not found")
                continue
            self.svc.update_doc(doc_id, status=new_status)
            results["updated"] += 1
        return results

    def bulk_delete(self, doc_ids, confirm=False):
        if not confirm:
            return {"error": "must confirm bulk delete"}
        results = {"deleted": 0, "errors": []}
        for doc_id in doc_ids:
            if self.svc.delete_doc(doc_id):
                results["deleted"] += 1
            else:
                results["errors"].append(f"{doc_id}: not found")
        return results

    def find_duplicates(self):
        docs = self.svc.list_docs(limit=10000)
        hash_groups = {}
        for doc in docs:
            h = doc.content_hash
            if h not in hash_groups:
                hash_groups[h] = []
            hash_groups[h].append(doc)

        duplicates = []
        for h, group in hash_groups.items():
            if len(group) > 1:
                duplicates.append({
                    "content_hash": h,
                    "count": len(group),
                    "docs": [{"id": d.id, "title": d.title} for d in group],
                })
        return duplicates

    def merge_docs(self, doc_ids, merged_title=None, separator="\n\n---\n\n"):
        docs = []
        for doc_id in doc_ids:
            doc = self.svc.get_doc(doc_id)
            if doc:
                docs.append(doc)
        if not docs:
            return None

        all_tags = set()
        contents = []
        for doc in docs:
            all_tags.update(doc.tags)
            contents.append(f"## {doc.title}\n\n{doc.content}")

        title = merged_title or f"Merged: {docs[0].title} + {len(docs) - 1} more"
        merged_content = separator.join(contents)

        return self.svc.create_doc(
            title=title,
            content=merged_content,
            tags=list(all_tags),
            folder=docs[0].folder,
        )

    def archive_old_drafts(self, days=90):
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(days=days)
        docs = self.svc.list_docs(status="draft", limit=10000)
        archived = 0
        for doc in docs:
            if doc.updated_at < cutoff:
                self.svc.update_doc(doc.id, status="archived")
                archived += 1
        return {"archived": archived, "checked": len(docs)}
