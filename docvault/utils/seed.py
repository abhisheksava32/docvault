import random
from datetime import datetime, timedelta
from docvault.core.models import Document, DocType, DocStatus


SAMPLE_TITLES = [
    "Getting started with Python asyncio",
    "Notes on distributed systems design",
    "Weekly standup - sprint 14",
    "API authentication patterns comparison",
    "Database migration strategy",
    "Debugging memory leaks in Node.js",
    "Product roadmap Q2 planning",
    "Linux command line cheatsheet",
    "Code review guidelines for the team",
    "Architecture decision record: message queue",
    "Performance benchmarking results",
    "Customer feedback analysis - March",
    "Setting up CI/CD with GitHub Actions",
    "Docker networking deep dive",
    "Reading notes: Designing Data-Intensive Applications",
    "Incident post-mortem: API outage 2024-03-15",
    "Terraform best practices",
    "GraphQL vs REST: when to use which",
    "Team onboarding checklist",
    "Monitoring and alerting setup guide",
    "Security audit findings - Q1",
    "Caching strategies overview",
    "Microservices communication patterns",
    "Load testing plan for v2 launch",
    "Data pipeline architecture notes",
    "Frontend state management comparison",
    "Kubernetes deployment manifests",
    "Error handling patterns in Go",
    "Meeting notes: client kickoff call",
    "Backup and disaster recovery plan",
]

SAMPLE_CONTENTS = {
    "note": "## Key Points\n\n- First important point to remember\n- Second insight from discussion\n- Follow-up action needed by end of week\n\n## Details\n\n{detail}\n\n## Next Steps\n\n- [ ] Review documentation\n- [ ] Schedule follow-up\n- [ ] Update tracking board",
    "article": "## Introduction\n\n{detail}\n\n## Background\n\nThis topic has been gaining attention recently due to several factors. The main consideration is understanding how different approaches compare in real-world scenarios.\n\n## Analysis\n\nWhen evaluating options, consider:\n\n1. Performance characteristics under load\n2. Developer experience and learning curve\n3. Community support and ecosystem maturity\n4. Long-term maintenance implications\n\n## Conclusion\n\nBased on the analysis above, the recommended approach depends heavily on specific requirements and team expertise.",
    "snippet": "## Usage\n\n```python\n{detail}\n```\n\n## Parameters\n\n- `input_data`: The data to process\n- `options`: Configuration dictionary\n- `timeout`: Maximum execution time in seconds\n\n## Notes\n\nThis pattern works well for most cases. For edge cases with large datasets, consider using the batched variant instead.",
    "reference": "## Source\n\nTitle: {title}\nDate reviewed: {date}\n\n## Summary\n\n{detail}\n\n## Key Takeaways\n\n1. Focus on simplicity over cleverness\n2. Measure before optimizing\n3. Design for failure from the start\n\n## Quotes\n\n> The best code is no code at all.",
}

SAMPLE_TAGS = [
    "python", "javascript", "golang", "rust", "docker", "kubernetes",
    "devops", "ci-cd", "testing", "architecture", "database", "api",
    "frontend", "backend", "security", "performance", "monitoring",
    "documentation", "meeting", "sprint", "planning", "review",
    "learning", "tutorial", "cheatsheet", "debug", "incident",
    "infrastructure", "networking", "linux",
]

DETAILS = [
    "The main challenge here is managing state transitions cleanly without introducing race conditions between concurrent requests.",
    "After benchmarking three different approaches, the async implementation showed 3x throughput improvement over the synchronous baseline.",
    "Connection pooling reduced average latency from 45ms to 12ms, with p99 improving from 230ms to 28ms.",
    "The key insight is that caching at the service layer rather than the database layer gives better control over invalidation.",
    "Team agreed to adopt trunk-based development starting next sprint, with feature flags for incomplete work.",
    "Memory profiling revealed that the JSON serialization step was allocating 10x more objects than necessary.",
    "Rate limiting should be applied at the API gateway level, with per-user quotas tracked in Redis.",
    "Schema migrations need to be backwards-compatible for at least two releases to support zero-downtime deploys.",
    "Log aggregation pipeline processes roughly 2.5 million events per hour during peak traffic.",
    "The retry mechanism uses exponential backoff with jitter to prevent thundering herd scenarios.",
]


def generate_sample_docs(count=50, seed=42):
    random.seed(seed)
    docs = []
    now = datetime.utcnow()

    for i in range(count):
        title = random.choice(SAMPLE_TITLES) + f" ({i+1})"
        doc_type = random.choice(list(DocType))
        template = SAMPLE_CONTENTS.get(doc_type.value, SAMPLE_CONTENTS["note"])
        detail = random.choice(DETAILS)
        
        content = template.format(
            detail=detail,
            title=title,
            date=now.strftime("%Y-%m-%d"),
        )
        
        num_tags = random.randint(1, 5)
        tags = random.sample(SAMPLE_TAGS, min(num_tags, len(SAMPLE_TAGS)))
        
        days_ago = random.randint(0, 365)
        created = now - timedelta(days=days_ago)
        updated = created + timedelta(days=random.randint(0, min(days_ago, 30)))
        
        status = random.choices(
            [DocStatus.DRAFT, DocStatus.PUBLISHED, DocStatus.ARCHIVED],
            weights=[40, 50, 10],
        )[0]
        
        folders = ["", "projects", "notes", "references", "archive", "meetings", "snippets"]
        folder = random.choice(folders)
        
        doc = Document(
            title=title, content=content, doc_type=doc_type,
            status=status, tags=tags, folder=folder,
            created_at=created, updated_at=updated,
            author="user",
        )
        docs.append(doc)

    return docs
