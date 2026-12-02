"""
AI Mock Interview Coach - Input Handling & Parsing Engine
ALTA BUILDER 30 - Track B: Day 19 (Input handling and parsing)
Accepts PDF or plain text files / raw text, extracts cleaned text,
and safely rejects empty, unsupported, or corrupted inputs.
"""

import re
import zlib
import base64
from typing import Dict, Any, List, Optional, Tuple

MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB limit
ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}

KNOWN_SKILLS = [
    "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "FastAPI",
    "Django", "Flask", "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite",
    "Docker", "Kubernetes", "AWS", "GCP", "Kafka", "RabbitMQ", "GraphQL",
    "REST", "Microservices", "System Design", "CI/CD", "Git", "WebSockets", "SQL"
]


class InputParsingError(ValueError):
    """Raised when uploaded file or text input is empty, unsupported, or corrupted."""
    pass


def clean_extracted_text(raw_text: str) -> str:
    """Normalizes whitespace, removes null/control bytes, and trims."""
    if not raw_text:
        return ""
    # Remove null bytes and non-printable control chars except newlines/tabs
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", raw_text)
    # Normalize Windows/Mac line endings
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse multiple spaces/tabs on a line
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    # Collapse 3+ consecutive newlines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    # Strip trailing whitespace per line
    lines = [line.strip() for line in cleaned.split("\n")]
    return "\n".join(lines).strip()


def extract_skills(text: str) -> List[str]:
    """Detects technical skills mentioned in the cleaned text."""
    lower = text.lower()
    found = []
    for skill in KNOWN_SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, lower):
            found.append(skill)
    return found


def _decode_pdf_literal(raw_bytes: bytes) -> str:
    """Decodes PDF parenthesized string literals with basic escape handling."""
    s = raw_bytes.decode("latin-1", errors="ignore")
    s = s.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
    s = s.replace(r"\n", "\n").replace(r"\r", " ").replace(r"\t", " ")
    return s


def _extract_text_from_pdf_stream(stream_bytes: bytes) -> List[str]:
    """Extracts text strings from PDF content stream operators (Tj / TJ)."""
    chunks: List[str] = []
    # Match (text) Tj
    for m in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", stream_bytes):
        chunks.append(_decode_pdf_literal(m.group(1)))
    # Match [(text) ...] TJ arrays
    for arr in re.finditer(rb"\[(.*?)\]\s*TJ", stream_bytes, flags=re.DOTALL):
        parts = []
        for m in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr.group(1)):
            parts.append(_decode_pdf_literal(m.group(1)))
        if parts:
            chunks.append("".join(parts))
    return chunks


def extract_text_from_pdf_bytes(data: bytes) -> str:
    """
    Pure-Python PDF text extractor supporting uncompressed and FlateDecode streams.
    Validates PDF header and rejects corrupted/empty PDFs.
    """
    if not data or len(data) < 8:
        raise InputParsingError("Uploaded PDF file is empty or too small.")

    if not data.lstrip().startswith(b"%PDF-"):
        raise InputParsingError("Invalid PDF file: missing %PDF header signature.")

    extracted_segments: List[str] = []

    # 1. Inspect stream ... endstream blocks
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, flags=re.DOTALL):
        raw_stream = match.group(1)
        candidates = [raw_stream]
        # Try zlib decompression for FlateDecode streams
        try:
            candidates.insert(0, zlib.decompress(raw_stream))
        except Exception:
            pass

        for candidate in candidates:
            segs = _extract_text_from_pdf_stream(candidate)
            if segs:
                extracted_segments.extend(segs)
                break

    # 2. Also scan top-level uncompressed Tj/TJ blocks outside streams if needed
    if not extracted_segments:
        extracted_segments.extend(_extract_text_from_pdf_stream(data))

    joined = "\n".join(extracted_segments)
    cleaned = clean_extracted_text(joined)

    # Ensure meaningful readable content exists
    alpha_chars = len(re.findall(r"[A-Za-z0-9]", cleaned))
    if alpha_chars < 3:
        raise InputParsingError(
            "Could not extract readable text from PDF. The PDF may be corrupted, encrypted, or image-only."
        )

    return cleaned


def extract_text_from_plain_bytes(data: bytes) -> str:
    """Extracts and validates UTF-8/Latin-1 plain text from file bytes."""
    if not data or len(data.strip()) == 0:
        raise InputParsingError("Uploaded text file is empty.")

    # Reject obvious binary files (null bytes)
    if b"\x00" in data:
        raise InputParsingError("File appears to be binary rather than plain text.")

    try:
        decoded = data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            decoded = data.decode("latin-1")
        except Exception:
            raise InputParsingError("Unable to decode file text encoding.")

    cleaned = clean_extracted_text(decoded)
    if not cleaned:
        raise InputParsingError("Uploaded file contains no readable text.")
    return cleaned


def parse_uploaded_input(
    *,
    filename: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    raw_text: Optional[str] = None
) -> Dict[str, Any]:
    """
    Unified Day 19 parser accepting either a file (PDF/TXT/MD) or raw text input.
    Returns structured payload with cleaned_text, metrics, and detected skills.
    """
    if file_bytes is not None:
        if len(file_bytes) == 0:
            raise InputParsingError("Uploaded file is empty (0 bytes).")
        if len(file_bytes) > MAX_FILE_BYTES:
            raise InputParsingError("Uploaded file exceeds the 2 MB size limit.")

        safe_name = (filename or "uploaded.txt").strip()
        ext = ""
        if "." in safe_name:
            ext = "." + safe_name.rsplit(".", 1)[1].lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise InputParsingError(
                f"Unsupported file format '{ext or 'unknown'}'. Allowed formats: .pdf, .txt, .md"
            )

        if ext == ".pdf":
            cleaned = extract_text_from_pdf_bytes(file_bytes)
            source_type = "pdf"
        else:
            cleaned = extract_text_from_plain_bytes(file_bytes)
            source_type = "plain_text"

        used_filename = safe_name
    elif raw_text is not None:
        cleaned = clean_extracted_text(raw_text)
        if not cleaned:
            raise InputParsingError("Text input cannot be empty.")
        if len(cleaned.encode("utf-8")) > MAX_FILE_BYTES:
            raise InputParsingError("Text input exceeds size limit.")
        source_type = "raw_text"
        used_filename = "pasted_input.txt"
    else:
        raise InputParsingError("Provide either a file (.pdf, .txt, .md) or non-empty text input.")

    words = re.findall(r"\S+", cleaned)
    if len(words) == 0:
        raise InputParsingError("Input produced zero readable words after cleaning.")

    skills = extract_skills(cleaned)

    return {
        "status": "ok",
        "filename": used_filename,
        "source_type": source_type,
        "cleaned_text": cleaned,
        "char_count": len(cleaned),
        "word_count": len(words),
        "detected_skills": skills
    }


def parse_multipart_form_data(content_type: str, body: bytes) -> Tuple[Optional[str], Optional[bytes], Optional[str]]:
    """
    Lightweight pure-Python multipart/form-data parser for file/text uploads
    (compatible with Python 3.13+ where cgi module was removed).
    Returns (filename, file_bytes, text_field).
    """
    match = re.search(r'boundary=(?:"([^"]+)"|([^;\s]+))', content_type, flags=re.IGNORECASE)
    if not match:
        raise InputParsingError("Missing multipart boundary in Content-Type header.")

    boundary = (match.group(1) or match.group(2)).encode("latin-1")
    delimiter = b"--" + boundary
    parts = body.split(delimiter)

    found_filename: Optional[str] = None
    found_file_bytes: Optional[bytes] = None
    found_text: Optional[str] = None

    for part in parts:
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue
        if b"\r\n\r\n" not in part:
            continue

        header_blob, payload = part.split(b"\r\n\r\n", 1)
        headers_text = header_blob.decode("latin-1", errors="ignore")

        disp_match = re.search(r'name="([^"]+)"', headers_text)
        field_name = disp_match.group(1) if disp_match else ""
        fname_match = re.search(r'filename="([^"]*)"', headers_text)

        if fname_match is not None:
            found_filename = fname_match.group(1)
            found_file_bytes = payload
        elif field_name == "text":
            found_text = payload.decode("utf-8", errors="replace")

    return found_filename, found_file_bytes, found_text
