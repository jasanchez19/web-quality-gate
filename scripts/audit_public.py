from __future__ import annotations

import json
import os
import re
import struct
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parents[1]
SKIP_PARTS = {".git", ".pytest_cache", ".ruff_cache", ".venv", "dist", "__pycache__"}
TEXT_SUFFIXES = {
    ".css",
    ".html",
    ".js",
    ".json",
    ".lock",
    ".md",
    ".mjs",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}

PATTERNS = {
    "absolute home path": re.compile(
        r"(?:/(?:Users|home)/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\)"
    ),
    "email address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "phone number": re.compile(
        r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)"
    ),
    "IPv4 address": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "MAC address": re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"),
    "credential assignment": re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*[\"'][^\"']{8,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}

PNG_PRIVATE_CHUNKS = {b"tEXt", b"zTXt", b"iTXt", b"eXIf"}


def text_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"LICENSE"}:
            yield path


def committed_fixture_urls():
    candidates = json.loads((ROOT / "data" / "candidates.json").read_text())
    for candidate in candidates:
        yield "data/candidates.json", candidate["url"]
    for path in sorted((ROOT / "examples" / "raw").glob("*.json")):
        payload = json.loads(path.read_text())
        url = payload.get("finalUrl") or payload.get("url")
        if url:
            yield str(path.relative_to(ROOT)), url


def png_private_chunks(path: Path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return []
    chunks = []
    offset = 8
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        chunk_type = data[offset + 4 : offset + 8]
        if chunk_type in PNG_PRIVATE_CHUNKS:
            chunks.append(chunk_type.decode("ascii"))
        offset += 12 + length
        if chunk_type == b"IEND":
            break
    return chunks


def main() -> int:
    findings = []
    count = 0
    private_terms = tuple(
        term.strip().lower()
        for term in os.environ.get("PUBLIC_AUDIT_DENY_TERMS", "").split("|")
        if term.strip()
    )
    for path in text_files():
        count += 1
        text = path.read_text(errors="replace")
        relative = path.relative_to(ROOT)
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{relative}: {label}")
        if path.name != "audit_public.py":
            lowered = text.lower()
            for term in private_terms:
                if term in lowered:
                    findings.append(f"{relative}: private denylist term detected")
    for relative, url in committed_fixture_urls():
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(".test"):
            findings.append(f"{relative}: committed fixture URL is not a reserved HTTPS .test domain")
        if parsed.query or parsed.fragment or parsed.username or parsed.password:
            findings.append(f"{relative}: committed fixture URL contains identifying components")
    png_count = 0
    for path in ROOT.rglob("*.png"):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        png_count += 1
        chunks = png_private_chunks(path)
        if chunks:
            relative = path.relative_to(ROOT)
            findings.append(f"{relative}: private PNG metadata chunks: {', '.join(chunks)}")
    if findings:
        print("Public-scope audit failed:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print(
        f"Public-scope audit passed for {count} text files, "
        f"{png_count} PNG files, and every committed fixture URL."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
