"""
AI Mock Interview Coach - Day 19 Deliverable Verification
Input handling and parsing: PDF, plain text, multipart, and bad/empty file error handling.
"""

import os
import sys
import json
import zlib

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import input_parser


def build_minimal_pdf(text_line: str) -> bytes:
    """Creates a valid minimal PDF containing a single text stream."""
    stream_data = f"BT /F1 12 Tf 72 720 Td ({text_line}) Tj ET".encode("latin-1")
    compressed = zlib.compress(stream_data)
    pdf = (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        b"3 0 obj << /Type /Page /Parent 2 0 R /Contents 4 0 R >> endobj\n"
        b"4 0 obj << /Length " + str(len(compressed)).encode() + b" /Filter /FlateDecode >>\n"
        b"stream\n" + compressed + b"\nendstream\nendobj\n"
        b"%%EOF\n"
    )
    return pdf


def run_day19_tests():
    print("=" * 60)
    print("🚀 ALTA BUILDER 30 — Day 19: Input Handling & Parsing Tests")
    print("=" * 60)

    os.makedirs("docs", exist_ok=True)
    report = []

    # 1. Plain text file upload
    txt_bytes = b"Senior Backend Engineer\n\nSkills: Python, FastAPI, PostgreSQL, Redis, Docker.\r\nBuilt distributed payment systems."
    res_txt = input_parser.parse_uploaded_input(filename="resume.txt", file_bytes=txt_bytes)
    assert res_txt["source_type"] == "plain_text"
    assert "Python" in res_txt["detected_skills"]
    print(f"✅ Test 1 (Plain Text .txt): Extracted {res_txt['word_count']} words, skills={res_txt['detected_skills']}")
    report.append({"case": "plain_text_upload", "status": "ok", "output": res_txt})

    # 2. PDF file upload
    pdf_bytes = build_minimal_pdf("Full-Stack Developer skilled in React, Node.js, PostgreSQL and Redis")
    res_pdf = input_parser.parse_uploaded_input(filename="candidate_cv.pdf", file_bytes=pdf_bytes)
    assert res_pdf["source_type"] == "pdf"
    assert "React" in res_pdf["detected_skills"]
    print(f"✅ Test 2 (PDF .pdf): Extracted {res_pdf['word_count']} words, skills={res_pdf['detected_skills']}")
    report.append({"case": "pdf_upload", "status": "ok", "output": res_pdf})

    # 3. Raw text input
    res_raw = input_parser.parse_uploaded_input(raw_text="   Preparing for   System Design   with Kafka and SQL.  ")
    assert res_raw["source_type"] == "raw_text"
    assert res_raw["cleaned_text"] == "Preparing for System Design with Kafka and SQL."
    print(f"✅ Test 3 (Raw Text): Cleaned -> '{res_raw['cleaned_text']}'")
    report.append({"case": "raw_text_input", "status": "ok", "output": res_raw})

    # 4. Empty file handling
    try:
        input_parser.parse_uploaded_input(filename="empty.txt", file_bytes=b"   \n\t ")
        raise AssertionError("Empty file should have failed")
    except input_parser.InputParsingError as e:
        print(f"✅ Test 4 (Empty File Guardrail): Rejected -> {e}")
        report.append({"case": "empty_file_rejected", "status": "handled", "error": str(e)})

    # 5. Bad/corrupted PDF handling
    try:
        input_parser.parse_uploaded_input(filename="corrupt.pdf", file_bytes=b"NOT_A_REAL_PDF_12345")
        raise AssertionError("Corrupt PDF should have failed")
    except input_parser.InputParsingError as e:
        print(f"✅ Test 5 (Bad PDF Guardrail): Rejected -> {e}")
        report.append({"case": "corrupt_pdf_rejected", "status": "handled", "error": str(e)})

    # 6. Unsupported file extension
    try:
        input_parser.parse_uploaded_input(filename="malware.exe", file_bytes=b"MZ\x90\x00")
        raise AssertionError("Unsupported file should have failed")
    except input_parser.InputParsingError as e:
        print(f"✅ Test 6 (Unsupported Extension): Rejected -> {e}")
        report.append({"case": "unsupported_ext_rejected", "status": "handled", "error": str(e)})

    # 7. Multipart form-data parsing
    boundary = "----ALTABuilderBoundary"
    multipart_body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="notes.md"\r\n'
        f"Content-Type: text/markdown\r\n\r\n"
        f"# Study Notes\nMicroservices with Docker and Kubernetes.\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")
    fname, fbytes, _ = input_parser.parse_multipart_form_data(
        f"multipart/form-data; boundary={boundary}", multipart_body
    )
    res_mp = input_parser.parse_uploaded_input(filename=fname, file_bytes=fbytes)
    assert "Docker" in res_mp["detected_skills"]
    print(f"✅ Test 7 (Multipart Upload): Parsed {res_mp['filename']} -> skills={res_mp['detected_skills']}")
    report.append({"case": "multipart_upload", "status": "ok", "output": res_mp})

    out_path = "docs/day19_upload_outputs.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\n📁 Day 19 test output saved to: {out_path}")
    print("=" * 60)


if __name__ == "__main__":
    run_day19_tests()
