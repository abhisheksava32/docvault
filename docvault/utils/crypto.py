import hashlib
import hmac
import base64
import os
import json
from datetime import datetime


def hash_content(content, algorithm="sha256"):
    if isinstance(content, str):
        content = content.encode("utf-8")
    if algorithm == "sha256":
        return hashlib.sha256(content).hexdigest()
    elif algorithm == "md5":
        return hashlib.md5(content).hexdigest()
    elif algorithm == "sha1":
        return hashlib.sha1(content).hexdigest()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")


def short_hash(content, length=12):
    return hash_content(content)[:length]


def content_fingerprint(content):
    normalized = " ".join(content.lower().split())
    return hash_content(normalized)[:16]


def verify_integrity(content, expected_hash, algorithm="sha256"):
    actual = hash_content(content, algorithm)
    return hmac.compare_digest(actual, expected_hash)


def generate_id(prefix="doc"):
    random_bytes = os.urandom(8)
    hex_str = random_bytes.hex()
    return f"{prefix}_{hex_str[:12]}"


def checksum_file(filepath, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def create_manifest(files_with_hashes):
    manifest = {
        "created_at": datetime.utcnow().isoformat(),
        "file_count": len(files_with_hashes),
        "files": files_with_hashes,
    }
    manifest_json = json.dumps(manifest, sort_keys=True)
    manifest["manifest_hash"] = hash_content(manifest_json)
    return manifest


def verify_manifest(manifest):
    expected_hash = manifest.get("manifest_hash", "")
    check = dict(manifest)
    check.pop("manifest_hash", None)
    check_json = json.dumps(check, sort_keys=True)
    actual_hash = hash_content(check_json)
    return hmac.compare_digest(actual_hash, expected_hash)


def encode_base64(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return base64.urlsafe_b64encode(data).decode("ascii")


def decode_base64(encoded):
    return base64.urlsafe_b64decode(encoded.encode("ascii")).decode("utf-8")


def compare_hashes(hash1, hash2):
    return hmac.compare_digest(hash1, hash2)


def hash_dict(data):
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hash_content(serialized)


