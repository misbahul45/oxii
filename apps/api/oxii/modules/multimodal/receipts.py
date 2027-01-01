import asyncio
import re
import sys
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from oxii.core.errors import AppError, ErrorCode
from oxii.modules.workspace.operations import (
    Command,
    Context,
    Data,
    WorkspaceInput,
    verified_owner_context,
)

MAX_BYTES = 4 * 1024 * 1024
MIN_CONFIDENCE = 65
TOTAL = re.compile(
    r"(?:grand\s+)?total(?:\s+(?:belanja|bayar|harga))?[\s:=]*(?:rp\.?\s*)?"
    r"(\d{1,3}(?:[., ]\d{3})+|\d+)(?:[,.]00)?",
    re.I,
)
OCR_SLOTS = asyncio.Semaphore(2)


class Extraction(BaseModel):
    merchant: str
    total: int
    confidence: int


def parse_receipt(text: str, confidence: int) -> Extraction:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if confidence < MIN_CONFIDENCE or len(lines) < 2:
        raise ValueError("Nota kurang jelas. Foto ulang dengan cahaya merata.")
    for line in reversed(lines[1:]):
        match = TOTAL.fullmatch(line)
        if match:
            digits = re.sub(r"\D", "", match[1])
            if len(digits) <= 12 and int(digits) > 0:
                return Extraction(merchant=lines[0][:150], total=int(digits), confidence=confidence)
    raise ValueError("Total rupiah tidak terbaca. Pastikan baris TOTAL terlihat.")


def extract(raw: bytes, mime: str) -> Extraction:
    formats = {"image/jpeg": "JPEG", "image/png": "PNG"}
    if not 0 < len(raw) <= MAX_BYTES or mime not in formats:
        raise ValueError("Gunakan JPEG atau PNG hingga 4 MiB.")
    try:
        with Image.open(BytesIO(raw), formats=[formats[mime]]) as source:
            if source.width * source.height > 16_000_000 or getattr(source, "n_frames", 1) != 1:
                raise ValueError("Gunakan satu foto hingga 16 megapiksel.")
            source.verify()
        with Image.open(BytesIO(raw), formats=[formats[mime]]) as source:
            source.thumbnail((2000, 2400))
            grayscale = ImageOps.exif_transpose(source).convert("L")
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Berkas rusak atau isi tidak sesuai tipe foto.") from exc
    path = Path(sys.prefix) / "share" / "tessdata"
    try:
        from tesserocr import PSM, PyTessBaseAPI

        with PyTessBaseAPI(path=str(path), lang="eng", psm=PSM.SINGLE_BLOCK) as reader:
            reader.SetImage(grayscale)
            return parse_receipt(reader.GetUTF8Text(), reader.MeanTextConf())
    except (ImportError, OSError, RuntimeError) as exc:
        raise AppError(ErrorCode.NOT_READY, "Pemindai nota belum tersedia.", 503) from exc


class PreviewReceipt(Command):
    image: str = Field(repr=False)
    mime: str

    async def apply(self, ctx: Context) -> Data:
        await verified_owner_context(ctx)
        raw = b64decode(self.image, validate=True)
        async with OCR_SLOTS:
            extracted = await asyncio.to_thread(extract, raw, self.mime)
        key = uuid4()
        await ctx.put(
            "receipt_preview",
            key,
            {
                **extracted.model_dump(),
                "version": 1,
                "status": "previewed",
                "document_id": str(key),
                "digest": sha256(raw).hexdigest(),
                "created_at": ctx.now.isoformat(),
            },
        )
        return await ctx.get("receipt_preview", key)


class CorrectionInput(WorkspaceInput):
    merchant: str = Field(min_length=1, max_length=150)
    total: int = Field(gt=0, le=999999999999, strict=True)
    expected_version: int = Field(ge=1)


class CorrectReceipt(CorrectionInput, Command):
    document_id: UUID

    async def apply(self, ctx: Context) -> Data:
        await verified_owner_context(ctx)
        current = await ctx.get("receipt_preview", self.document_id)
        if current["version"] != self.expected_version or current["confidence"] < MIN_CONFIDENCE:
            raise ValueError("Pratinjau berubah. Muat ulang sebelum mengoreksi.")
        await ctx.put(
            "receipt_preview",
            self.document_id,
            {
                **current,
                "version": self.expected_version + 1,
                "merchant": self.merchant,
                "total": self.total,
                "corrected_at": ctx.now.isoformat(),
            },
        )
        return await ctx.get("receipt_preview", self.document_id)
