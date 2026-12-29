import csv
import io
import json
import re
from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
from xml.parsers import expat

MAX_INGEST_BYTES = 5 * 1024 * 1024
MAX_CHUNK_CHARS = 1000

SUPPORTED_MIME = frozenset(
    {
        "text/plain",
        "text/markdown",
        "text/csv",
        "application/json",
        "text/html",
        "application/xml",
        "text/xml",
    }
)

_BINARY_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"%PDF-", "application/pdf"),
    (b"PK\x03\x04", "application/zip"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"\x1f\x8b", "application/gzip"),
    (b"{\\rtf", "application/rtf"),
    (b"%!PS", "application/postscript"),
    (b"\x7fELF", "application/x-elf"),
    (b"SQLite format 3\x00", "application/x-sqlite3"),
)

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_XML_DECL_RE = re.compile(r"^<\?xml[^>]*\?>")
_UNSAFE_XML_RE = re.compile(r"<!\s*(doctype|entity)", re.IGNORECASE)
_HTML_TAG_RE = re.compile(
    r"<(p|div|span|table|ul|ol|li|h[1-6]|body|head|title|br|hr|section|article|pre)\b",
    re.IGNORECASE,
)
_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "li",
        "tr",
        "br",
        "section",
        "article",
        "header",
        "footer",
        "ul",
        "ol",
        "table",
        "blockquote",
        "pre",
        "hr",
    }
)
_SKIP_TAGS = frozenset({"script", "style", "noscript", "template"})
_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

type _Block = tuple[tuple[str, ...], int | None, str]


class IngestError(ValueError):
    pass


class UnsupportedMediaTypeError(IngestError):
    pass


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    chunk_id: str
    index: int
    heading_path: tuple[str, ...]
    section: str | None
    page: int | None
    text: str
    digest: str


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    source: str
    version: str
    declared_mime: str | None
    mime: str
    size_bytes: int
    digest: str
    title: str | None
    chunks: tuple[DocumentChunk, ...]

    @property
    def chunk_count(self) -> int:
        return len(self.chunks)


def detect_mime(data: bytes) -> str:
    for signature, mime in _BINARY_SIGNATURES:
        if data.startswith(signature):
            return mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return "application/octet-stream"
    if any((ord(char) < 32 and char not in "\t\n\r\f\v") or ord(char) == 127 for char in text):
        return "application/octet-stream"
    return _sniff_text_mime(text)


def _sniff_text_mime(text: str) -> str:
    stripped = text.lstrip()
    if not stripped:
        return "text/plain"
    head = stripped[:2048].lower()
    if (
        head.startswith("<!doctype html")
        or head.startswith("<html")
        or re.search(r"<html[\s>]", head)
    ):
        return "text/html"
    if stripped.startswith("<"):
        if "<html" in head:
            return "text/html"
        if _UNSAFE_XML_RE.search(stripped):
            return "application/xml"
        try:
            _xml_blocks(stripped)
            return "application/xml"
        except IngestError:
            if _HTML_TAG_RE.search(head):
                return "text/html"
            return "text/plain"
    if stripped[0] in "{[":
        try:
            json.loads(stripped)
            return "application/json"
        except RecursionError:
            return "application/json"
        except json.JSONDecodeError:
            pass
    if re.search(r"^#{1,6}\s+\S", text, re.MULTILINE):
        return "text/markdown"
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) >= 2:
        for delimiter in (",", ";", "\t"):
            counts = [line.count(delimiter) for line in lines[:8]]
            if counts[0] >= 1 and all(count == counts[0] for count in counts):
                return "text/csv"
    return "text/plain"


def _text_blocks(text: str, *, markdown: bool) -> tuple[list[_Block], str | None]:
    blocks: list[_Block] = []
    stack: list[tuple[int, str]] = []
    title: str | None = None
    for page_number, page_text in enumerate(text.split("\f"), start=1):
        paragraph: list[str] = []
        for line in page_text.splitlines():
            heading = _HEADING_RE.match(line) if markdown else None
            if heading is not None:
                if paragraph:
                    blocks.append(
                        (tuple(name for _, name in stack), page_number, " ".join(paragraph))
                    )
                    paragraph = []
                level = len(heading.group(1))
                name = heading.group(2).strip()
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, name))
                if level == 1 and title is None:
                    title = name
                continue
            if not line.strip():
                if paragraph:
                    blocks.append(
                        (tuple(name for _, name in stack), page_number, " ".join(paragraph))
                    )
                    paragraph = []
                continue
            paragraph.append(line.strip())
        if paragraph:
            blocks.append((tuple(name for _, name in stack), page_number, " ".join(paragraph)))
    return blocks, title


class _HtmlExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[_Block] = []
        self.title: str | None = None
        self._stack: list[tuple[int, str]] = []
        self._buffer: list[str] = []
        self._skip_depth = 0
        self._heading_level = 0
        self._heading_parts: list[str] = []
        self._in_title = False
        self._title_parts: list[str] = []

    def _flush(self) -> None:
        text = " ".join("".join(self._buffer).split())
        if text:
            self.blocks.append((tuple(name for _, name in self._stack), None, text))
        self._buffer = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in _HEADING_TAGS:
            self._flush()
            self._heading_level = int(tag[1])
            self._heading_parts = []
        elif tag == "title":
            self._in_title = True
            self._title_parts = []
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            if self._skip_depth:
                self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if tag in _HEADING_TAGS and self._heading_level:
            name = " ".join("".join(self._heading_parts).split())
            while self._stack and self._stack[-1][0] >= self._heading_level:
                self._stack.pop()
            if name:
                self._stack.append((self._heading_level, name))
            self._heading_level = 0
            self._heading_parts = []
        elif tag == "title" and self._in_title:
            self.title = " ".join("".join(self._title_parts).split()) or None
            self._in_title = False
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._heading_level:
            self._heading_parts.append(data)
        elif self._in_title:
            self._title_parts.append(data)
        else:
            self._buffer.append(data)

    def finish(self) -> tuple[list[_Block], str | None]:
        self._flush()
        return self.blocks, self.title


def _html_blocks(text: str) -> tuple[list[_Block], str | None]:
    extractor = _HtmlExtractor()
    extractor.feed(text)
    extractor.close()
    return extractor.finish()


def _csv_blocks(text: str) -> list[_Block]:
    blocks: list[_Block] = []
    try:
        for row in csv.reader(io.StringIO(text)):
            line = " | ".join(cell.strip() for cell in row if cell.strip())
            if line:
                blocks.append(((), None, line))
    except csv.Error as exc:
        raise IngestError("CSV could not be parsed") from exc
    return blocks


def _json_blocks(text: str) -> list[_Block]:
    strings: list[str] = []
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise IngestError("JSON could not be parsed") from exc
    pending: list[tuple[object, int]] = [(value, 0)]
    while pending:
        node, depth = pending.pop()
        if depth > 100:
            raise IngestError("JSON exceeds the supported nesting depth")
        if isinstance(node, str):
            if node.strip():
                strings.append(node.strip())
        elif isinstance(node, list):
            pending.extend((item, depth + 1) for item in reversed(node))
        elif isinstance(node, dict):
            pending.extend((item, depth + 1) for item in reversed(list(node.values())))
    if not strings:
        strings = [json.dumps(value, ensure_ascii=False, sort_keys=True)]
    return [((), None, line) for line in strings]


def _xml_blocks(text: str) -> list[_Block]:
    blocks: list[_Block] = []
    pieces: list[str] = []

    def flush() -> None:
        value = " ".join("".join(pieces).split())
        if value:
            blocks.append(((), None, value))
        pieces.clear()

    def reject(*args: object) -> None:
        raise IngestError("XML with DTD or entity declarations is not accepted")

    def reject_external(
        context: str, base: str | None, system_id: str | None, public_id: str | None
    ) -> int:
        raise IngestError("External XML entities are not accepted")

    parser = expat.ParserCreate()
    parser.StartElementHandler = lambda _name, _attrs: flush()
    parser.EndElementHandler = lambda _name: flush()
    parser.CharacterDataHandler = pieces.append
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject_external
    try:
        parser.Parse(text, True)
    except expat.ExpatError as exc:
        raise IngestError("Malformed XML") from exc
    flush()
    return blocks


def _split_long_block(text: str, limit: int) -> list[str]:
    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + limit, len(text))
        if end < len(text):
            last_break = max(
                text.rfind(" ", start, end),
                text.rfind("\n", start, end),
                text.rfind("\t", start, end),
            )
            if last_break > start:
                end = last_break
        parts.append(text[start:end].strip())
        start = end
    return [part for part in parts if part]


def _make_chunk(
    index: int,
    meta: tuple[tuple[str, ...], int | None],
    text: str,
    *,
    source: str,
    version: str,
    digest: str,
) -> DocumentChunk:
    chunk_id = sha256(f"{digest}|{source}|{version}|{index}|{text}".encode()).hexdigest()
    return DocumentChunk(
        chunk_id=chunk_id,
        index=index,
        heading_path=meta[0],
        section=meta[0][-1] if meta[0] else None,
        page=meta[1],
        text=text,
        digest=sha256(text.encode()).hexdigest(),
    )


def _build_chunks(
    blocks: list[_Block],
    *,
    source: str,
    version: str,
    digest: str,
    max_chunk_chars: int,
) -> tuple[DocumentChunk, ...]:
    chunks: list[DocumentChunk] = []
    parts: list[str] = []
    meta: tuple[tuple[str, ...], int | None] = ((), None)
    length = 0

    def flush() -> None:
        nonlocal parts, length
        if parts:
            chunks.append(
                _make_chunk(
                    len(chunks),
                    meta,
                    "\n".join(parts),
                    source=source,
                    version=version,
                    digest=digest,
                )
            )
            parts = []
            length = 0

    for heading_path, page, text in blocks:
        block_meta = (heading_path, page)
        if parts and block_meta != meta:
            flush()
        if not parts:
            meta = block_meta
        for piece in _split_long_block(text, max_chunk_chars):
            if parts and length + len(piece) + 1 > max_chunk_chars:
                flush()
            parts.append(piece)
            length += len(piece) + (1 if len(parts) > 1 else 0)
    flush()
    return tuple(chunks)


def parse_document(
    data: bytes,
    *,
    source: str,
    version: str = "1",
    declared_mime: str | None = None,
    max_bytes: int = MAX_INGEST_BYTES,
    max_chunk_chars: int = MAX_CHUNK_CHARS,
) -> ParsedDocument:
    if not source.strip():
        raise IngestError("source identity is required")
    if not version.strip():
        raise IngestError("source version is required")
    if max_bytes < 1 or max_chunk_chars < 1:
        raise IngestError("size and chunk limits must be positive")
    if not data:
        raise IngestError("document is empty")
    if len(data) > max_bytes:
        raise IngestError(f"document exceeds the {max_bytes} byte limit")
    mime = detect_mime(data)
    if mime not in SUPPORTED_MIME:
        raise UnsupportedMediaTypeError(f"unsupported media type: {mime}")
    text = data.decode("utf-8")
    if mime in ("application/xml", "text/xml") and _UNSAFE_XML_RE.search(text):
        raise IngestError("XML with DTD or entity declarations is not accepted")
    digest = sha256(data).hexdigest()
    title: str | None = None
    if mime in ("text/plain", "text/markdown"):
        blocks, title = _text_blocks(text, markdown=mime == "text/markdown")
    elif mime == "text/html":
        blocks, title = _html_blocks(text)
    elif mime == "text/csv":
        blocks = _csv_blocks(text)
    elif mime == "application/json":
        blocks = _json_blocks(text)
    else:
        blocks = _xml_blocks(text)
    if not blocks:
        raise IngestError("document has no extractable text")
    chunks = _build_chunks(
        blocks, source=source, version=version, digest=digest, max_chunk_chars=max_chunk_chars
    )
    return ParsedDocument(
        source=source,
        version=version,
        declared_mime=declared_mime,
        mime=mime,
        size_bytes=len(data),
        digest=digest,
        title=title,
        chunks=chunks,
    )
