from datetime import datetime
from docvault.core.models import DocType


BUILTIN_TEMPLATES = {
    "note": {
        "title": "New Note",
        "content": "",
        "doc_type": DocType.NOTE,
    },
    "meeting": {
        "title": "Meeting Notes - {date}",
        "content": """## Attendees\n\n- \n\n## Agenda\n\n1. \n\n## Discussion\n\n\n\n## Action Items\n\n- [ ] \n\n## Decisions\n\n- """,
        "doc_type": DocType.NOTE,
        "tags": ["meeting"],
    },
    "daily": {
        "title": "Daily Journal - {date}",
        "content": """## What I did today\n\n- \n\n## What I learned\n\n- \n\n## Challenges\n\n- \n\n## Tomorrow's plan\n\n- """,
        "doc_type": DocType.JOURNAL,
        "tags": ["daily", "journal"],
    },
    "bug_report": {
        "title": "Bug: ",
        "content": """## Description\n\n\n\n## Steps to Reproduce\n\n1. \n2. \n3. \n\n## Expected Behavior\n\n\n\n## Actual Behavior\n\n\n\n## Environment\n\n- OS: \n- Version: \n\n## Additional Notes\n\n""",
        "doc_type": DocType.REFERENCE,
        "tags": ["bug"],
    },
    "project": {
        "title": "Project: ",
        "content": """## Overview\n\n\n\n## Goals\n\n- \n\n## Milestones\n\n- [ ] \n\n## Resources\n\n- \n\n## Notes\n\n""",
        "doc_type": DocType.ARTICLE,
        "tags": ["project"],
    },
    "snippet": {
        "title": "Snippet: ",
        "content": """## Description\n\n\n\n## Code\n\n```python\n\n```\n\n## Usage\n\n```\n\n```\n\n## Notes\n\n""",
        "doc_type": DocType.SNIPPET,
        "tags": ["code"],
    },
    "todo": {
        "title": "TODO: {date}",
        "content": """## High Priority\n\n- [ ] \n\n## Medium Priority\n\n- [ ] \n\n## Low Priority\n\n- [ ] \n\n## Done\n\n- [x] """,
        "doc_type": DocType.TODO,
        "tags": ["todo"],
    },
    "reading": {
        "title": "Reading Notes: ",
        "content": """## Source\n\nTitle: \nAuthor: \nURL: \n\n## Key Points\n\n- \n\n## Quotes\n\n> \n\n## My Thoughts\n\n\n\n## Related\n\n- """,
        "doc_type": DocType.REFERENCE,
        "tags": ["reading"],
    },
}


def get_template(name):
    template = BUILTIN_TEMPLATES.get(name)
    if not template:
        return None
    result = dict(template)
    now = datetime.utcnow()
    result["title"] = result["title"].replace("{date}", now.strftime("%Y-%m-%d"))
    result["content"] = result["content"].replace("{date}", now.strftime("%Y-%m-%d"))
    return result


def list_templates():
    return list(BUILTIN_TEMPLATES.keys())


def render_template(name, variables=None):
    template = get_template(name)
    if not template:
        return None
    if variables:
        for key, val in variables.items():
            template["title"] = template["title"].replace(f"{{{key}}}", str(val))
            template["content"] = template["content"].replace(f"{{{key}}}", str(val))
    return template
