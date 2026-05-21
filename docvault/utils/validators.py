import re
from datetime import datetime


class ValidationError(Exception):
    def __init__(self, field, message):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")


class ValidationResult:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def add_error(self, field, message):
        self.errors.append(ValidationError(field, message))

    def add_warning(self, field, message):
        self.warnings.append({"field": field, "message": message})

    @property
    def is_valid(self):
        return len(self.errors) == 0

    def to_dict(self):
        return {
            "valid": self.is_valid,
            "errors": [{"field": e.field, "message": e.message} for e in self.errors],
            "warnings": self.warnings,
        }


def validate_title(title):
    result = ValidationResult()
    if not title or not title.strip():
        result.add_error("title", "Title cannot be empty")
        return result
    if len(title) > 500:
        result.add_error("title", "Title must be under 500 characters")
    if len(title) < 2:
        result.add_error("title", "Title must be at least 2 characters")
    if re.match(r'^[\s\-_]+$', title):
        result.add_error("title", "Title must contain at least one alphanumeric character")
    if len(title) > 200:
        result.add_warning("title", "Long titles may be truncated in some views")
    return result


def validate_tags(tags):
    result = ValidationResult()
    if not isinstance(tags, list):
        result.add_error("tags", "Tags must be a list")
        return result
    if len(tags) > 20:
        result.add_error("tags", "Maximum 20 tags allowed")
    seen = set()
    for tag in tags:
        if not isinstance(tag, str):
            result.add_error("tags", f"Tag must be a string, got {type(tag)}")
            continue
        if len(tag) > 50:
            result.add_error("tags", f"Tag '{tag[:20]}...' exceeds 50 chars")
        if not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9\-_]*$', tag):
            result.add_warning("tags", f"Tag '{tag}' contains special characters")
        lower = tag.lower()
        if lower in seen:
            result.add_warning("tags", f"Duplicate tag: '{tag}'")
        seen.add(lower)
    return result


def validate_folder_path(path):
    result = ValidationResult()
    if not path:
        return result
    if len(path) > 500:
        result.add_error("folder", "Folder path too long")
    if ".." in path:
        result.add_error("folder", "Folder path cannot contain '..'")
    if path.startswith("/"):
        result.add_error("folder", "Folder path cannot start with '/'")
    parts = path.split("/")
    for part in parts:
        if not re.match(r'^[a-zA-Z0-9][a-zA-Z0-9\-_ ]*$', part):
            result.add_warning("folder", f"Folder name '{part}' contains special characters")
    if len(parts) > 10:
        result.add_warning("folder", "Deep nesting may cause usability issues")
    return result


def validate_content(content, max_size_kb=1024):
    result = ValidationResult()
    if content is None:
        return result
    size_kb = len(content.encode("utf-8")) / 1024
    if size_kb > max_size_kb:
        result.add_error("content", f"Content size {size_kb:.1f}KB exceeds {max_size_kb}KB limit")
    if "\x00" in content:
        result.add_error("content", "Content contains null bytes")
    return result


def validate_document(doc):
    result = ValidationResult()
    title_result = validate_title(doc.title)
    result.errors.extend(title_result.errors)
    result.warnings.extend(title_result.warnings)
    tag_result = validate_tags(doc.tags)
    result.errors.extend(tag_result.errors)
    result.warnings.extend(tag_result.warnings)
    folder_result = validate_folder_path(doc.folder)
    result.errors.extend(folder_result.errors)
    result.warnings.extend(folder_result.warnings)
    content_result = validate_content(doc.content)
    result.errors.extend(content_result.errors)
    result.warnings.extend(content_result.warnings)
    return result
