from docvault.utils.validators import (
    validate_title, validate_tags, validate_folder_path,
    validate_content, validate_document, ValidationResult,
)
from docvault.core.models import Document


def test_valid_title():
    r = validate_title("My Document")
    assert r.is_valid


def test_empty_title():
    r = validate_title("")
    assert not r.is_valid


def test_long_title():
    r = validate_title("x" * 501)
    assert not r.is_valid


def test_short_title():
    r = validate_title("x")
    assert not r.is_valid


def test_title_warning():
    r = validate_title("x" * 250)
    assert r.is_valid
    assert len(r.warnings) >= 1


def test_valid_tags():
    r = validate_tags(["python", "coding"])
    assert r.is_valid


def test_too_many_tags():
    r = validate_tags([f"tag{i}" for i in range(25)])
    assert not r.is_valid


def test_long_tag():
    r = validate_tags(["x" * 60])
    assert not r.is_valid


def test_duplicate_tags():
    r = validate_tags(["Python", "python"])
    assert r.is_valid
    assert len(r.warnings) >= 1


def test_valid_folder():
    r = validate_folder_path("projects/personal")
    assert r.is_valid


def test_folder_traversal():
    r = validate_folder_path("../secret")
    assert not r.is_valid


def test_folder_absolute():
    r = validate_folder_path("/root/folder")
    assert not r.is_valid


def test_deep_folder():
    r = validate_folder_path("/".join([f"level{i}" for i in range(12)]))
    assert len(r.warnings) >= 1


def test_valid_content():
    r = validate_content("Hello world")
    assert r.is_valid


def test_null_bytes():
    r = validate_content("hello\x00world")
    assert not r.is_valid


def test_validate_document():
    doc = Document(title="Valid Doc", content="Content", tags=["tag1"])
    r = validate_document(doc)
    assert r.is_valid


def test_validate_bad_document():
    doc = Document(title="", content="x", tags=["a" * 60])
    r = validate_document(doc)
    assert not r.is_valid


def test_validation_result_to_dict():
    r = ValidationResult()
    r.add_error("field", "message")
    d = r.to_dict()
    assert not d["valid"]
    assert len(d["errors"]) == 1
