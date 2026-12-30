from dataclasses import FrozenInstanceError
from hashlib import sha256

import pytest

from oxii.modules.knowledge.ingest import (
    IngestError,
    UnsupportedMediaTypeError,
    detect_mime,
    parse_document,
)

PLAIN = "Paragraf pertama.\n\nParagraf kedua."
MARKDOWN = (
    "# Retur\n\n## Kebijakan\n\nLampirkan nomor pesanan.\n\n"
    "## Batas Waktu\n\nRetur maksimal 14 hari."
)
HTML = (
    "<!DOCTYPE html><html><head><title>Panduan Retur</title>"
    "<script>alert('jahat')</script></head><body><h1>Retur</h1>"
    "<p>Lampirkan nomor pesanan.</p><h2>Batas</h2><p>Maksimal 14 hari.</p>"
    "<script>document.cookie</script></body></html>"
)
CSV_TEXT = "nama,pesanan\nAyu,PO-1\nBudi,PO-2"
JSON_TEXT = '{"judul": "Panduan Retur", "poin": ["nomor pesanan", "14 hari"], "meta": {"hal": 3}}'
XML_TEXT = (
    '<?xml version="1.0"?><panduan><bab>Retur</bab><bab>Batas<isi>14 hari</isi></bab></panduan>'
)
PDF_BYTES = b"%PDF-1.7 fake"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
ZIP_BYTES = b"PK\x03\x04" + b"\x00" * 16


def test_detect_mime_reads_signatures_and_content() -> None:
    assert detect_mime(PDF_BYTES) == "application/pdf"
    assert detect_mime(ZIP_BYTES) == "application/zip"
    assert detect_mime(PNG_BYTES) == "image/png"
    jpeg = b"\xff\xd8\xff\xe0" + b"\x00" * 8
    assert detect_mime(jpeg) == "image/jpeg"
    assert detect_mime(b"\x00\x01\x02\x03\xff") == "application/octet-stream"
    assert detect_mime(PLAIN.encode()) == "text/plain"
    assert detect_mime(MARKDOWN.encode()) == "text/markdown"
    assert detect_mime(HTML.encode()) == "text/html"
    assert detect_mime(JSON_TEXT.encode()) == "application/json"
    assert detect_mime(CSV_TEXT.encode()) == "text/csv"
    assert detect_mime(XML_TEXT.encode()) == "application/xml"


def test_parse_rejects_empty_blank_and_oversize_bytes() -> None:
    with pytest.raises(IngestError):
        parse_document(b"", source="a.txt")
    with pytest.raises(IngestError):
        parse_document(b"   \n\t  ", source="a.txt")
    with pytest.raises(IngestError):
        parse_document(b"x" * 33, source="a.txt", max_bytes=32)
    with pytest.raises(IngestError):
        parse_document(PLAIN.encode(), source="  ")
    with pytest.raises(IngestError):
        parse_document(PLAIN.encode(), source="a.txt", version=" ")


def test_unsupported_mime_fails_explicitly_even_when_declared_as_text() -> None:
    assert issubclass(UnsupportedMediaTypeError, IngestError)
    assert issubclass(UnsupportedMediaTypeError, ValueError)
    for payload in (PDF_BYTES, PNG_BYTES, ZIP_BYTES):
        with pytest.raises(UnsupportedMediaTypeError):
            parse_document(payload, source="x.bin", declared_mime="text/plain")


def test_declared_mime_is_recorded_but_detection_governs() -> None:
    doc = parse_document(PLAIN.encode(), source="a.txt", declared_mime="application/pdf")
    assert doc.declared_mime == "application/pdf"
    assert doc.mime == "text/plain"


def test_text_document_produces_bounded_stable_chunks() -> None:
    text = "\n\n".join(f"Paragraf {i} dengan isi yang cukup panjang." for i in range(50))
    data = text.encode()
    doc = parse_document(data, source="notes.txt", version="1", max_chunk_chars=200)
    assert doc.mime == "text/plain"
    assert doc.size_bytes == len(data)
    assert doc.digest == sha256(data).hexdigest()
    assert doc.chunk_count == len(doc.chunks) > 1
    assert [c.index for c in doc.chunks] == list(range(doc.chunk_count))
    assert all(len(c.text) <= 200 for c in doc.chunks)
    assert all(c.digest == sha256(c.text.encode()).hexdigest() for c in doc.chunks)
    assert all(c.section is None and c.page == 1 for c in doc.chunks)
    again = parse_document(data, source="notes.txt", version="1", max_chunk_chars=200)
    assert [c.chunk_id for c in doc.chunks] == [c.chunk_id for c in again.chunks]
    other = parse_document(data, source="notes.txt", version="2", max_chunk_chars=200)
    assert [c.chunk_id for c in doc.chunks] != [c.chunk_id for c in other.chunks]
    joined = "\n".join(c.text for c in doc.chunks)
    for i in range(50):
        assert f"Paragraf {i}" in joined


def test_form_feed_separates_pages() -> None:
    doc = parse_document(b"halaman satu\fhalaman dua", source="doc.txt")
    assert sorted({c.page for c in doc.chunks}) == [1, 2]


def test_markdown_heading_hierarchy_becomes_chunk_metadata() -> None:
    doc = parse_document(MARKDOWN.encode(), source="guide.md", version="1")
    assert doc.mime == "text/markdown"
    assert doc.title == "Retur"
    paths = {c.heading_path for c in doc.chunks}
    assert paths == {("Retur", "Kebijakan"), ("Retur", "Batas Waktu")}
    assert {c.section for c in doc.chunks} == {"Kebijakan", "Batas Waktu"}
    all_text = "\n".join(c.text for c in doc.chunks)
    assert "Lampirkan nomor pesanan." in all_text
    assert "Retur maksimal 14 hari." in all_text


def test_html_gives_title_headings_and_skips_script_content() -> None:
    doc = parse_document(HTML.encode(), source="guide.html", declared_mime="text/html")
    assert doc.mime == "text/html"
    assert doc.title == "Panduan Retur"
    assert {c.heading_path for c in doc.chunks} == {("Retur",), ("Retur", "Batas")}
    all_text = "\n".join(c.text for c in doc.chunks)
    assert "Lampirkan nomor pesanan." in all_text
    assert "Maksimal 14 hari." in all_text
    assert "alert" not in all_text
    assert "document.cookie" not in all_text


def test_csv_rows_become_evidence_lines() -> None:
    doc = parse_document(CSV_TEXT.encode(), source="data.csv")
    assert doc.mime == "text/csv"
    texts = [c.text for c in doc.chunks]
    assert any("nama" in t and "pesanan" in t for t in texts)
    assert any("Ayu" in t and "PO-1" in t for t in texts)
    assert any("Budi" in t and "PO-2" in t for t in texts)


def test_json_string_values_become_blocks() -> None:
    doc = parse_document(JSON_TEXT.encode(), source="data.json")
    assert doc.mime == "application/json"
    all_text = "\n".join(c.text for c in doc.chunks)
    assert "Panduan Retur" in all_text
    assert "nomor pesanan" in all_text
    assert "14 hari" in all_text


def test_xml_text_nodes_become_blocks() -> None:
    doc = parse_document(XML_TEXT.encode(), source="doc.xml")
    assert doc.mime == "application/xml"
    all_text = "\n".join(c.text for c in doc.chunks)
    assert "Retur" in all_text
    assert "14 hari" in all_text


def test_single_oversized_block_is_split_at_the_bound() -> None:
    doc = parse_document(("x" * 2500).encode(), source="blob.txt", max_chunk_chars=100)
    assert doc.chunk_count == 25
    assert all(len(c.text) == 100 for c in doc.chunks)


def test_xml_with_dtd_or_entities_is_rejected_as_unsafe() -> None:
    payload = b'<?xml version="1.0"?><!DOCTYPE panduan [<!ENTITY x "boom">]><panduan>&x;</panduan>'
    assert detect_mime(payload) == "application/xml"
    with pytest.raises(IngestError):
        parse_document(payload, source="evil.xml")


def test_deep_json_and_oversized_csv_fields_fail_as_validation_errors() -> None:
    deep_json = ("[" * 2000 + '"value"' + "]" * 2000).encode()
    with pytest.raises(IngestError):
        parse_document(deep_json, source="deep.json")
    large_csv = ("name,value\nentry," + "x" * 150000).encode()
    with pytest.raises(IngestError):
        parse_document(large_csv, source="large.csv")


def test_parsed_shapes_are_immutable() -> None:
    doc = parse_document(PLAIN.encode(), source="a.txt")
    with pytest.raises(FrozenInstanceError):
        doc.digest = "tampered"
    with pytest.raises(FrozenInstanceError):
        doc.chunks[0].text = "tampered"
