import os
import tempfile
from docvault.utils.crypto import (
    hash_content, short_hash, content_fingerprint, verify_integrity,
    generate_id, checksum_file, create_manifest, verify_manifest,
    encode_base64, decode_base64, compare_hashes, hash_dict,
)


def test_hash_content():
    h = hash_content("hello")
    assert len(h) == 64
    assert h == hash_content("hello")


def test_hash_different():
    assert hash_content("hello") != hash_content("world")


def test_short_hash():
    h = short_hash("test content")
    assert len(h) == 12


def test_content_fingerprint():
    fp1 = content_fingerprint("Hello   World")
    fp2 = content_fingerprint("hello world")
    assert fp1 == fp2


def test_verify_integrity():
    content = "important data"
    h = hash_content(content)
    assert verify_integrity(content, h)
    assert not verify_integrity("wrong data", h)


def test_generate_id():
    id1 = generate_id("doc")
    id2 = generate_id("doc")
    assert id1 != id2
    assert id1.startswith("doc_")
    assert len(id1) == 16


def test_checksum_file():
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
        f.write("file content for hashing")
        path = f.name
    try:
        h = checksum_file(path)
        assert len(h) == 64
        assert h == checksum_file(path)
    finally:
        os.remove(path)


def test_manifest():
    files = {"a.txt": "hash1", "b.txt": "hash2"}
    manifest = create_manifest(files)
    assert manifest["file_count"] == 2
    assert "manifest_hash" in manifest


def test_verify_manifest():
    files = {"a.txt": "abc123"}
    manifest = create_manifest(files)
    assert verify_manifest(manifest)


def test_base64_roundtrip():
    original = "hello world special chars: @#$%"
    encoded = encode_base64(original)
    decoded = decode_base64(encoded)
    assert decoded == original


def test_compare_hashes():
    h = hash_content("same")
    assert compare_hashes(h, h)
    assert not compare_hashes(h, hash_content("different"))


def test_hash_dict():
    d1 = {"b": 2, "a": 1}
    d2 = {"a": 1, "b": 2}
    assert hash_dict(d1) == hash_dict(d2)


def test_md5_hash():
    h = hash_content("test", algorithm="md5")
    assert len(h) == 32


def test_sha1_hash():
    h = hash_content("test", algorithm="sha1")
    assert len(h) == 40
