from io import BytesIO

import pytest
from PIL import Image, ImageDraw, ImageFont

from oxii.modules.multimodal.receipts import extract, parse_receipt


def photo() -> bytes:
    image = Image.new("RGB", (850, 300), "white")
    ImageDraw.Draw(image).multiline_text(
        (42, 40),
        "TOKO KOPI\nTOTAL RP 25000",
        fill="black",
        font=ImageFont.load_default(size=58),
        spacing=26,
    )
    data = BytesIO()
    image.save(data, "PNG")
    return data.getvalue()


def test_real_recognition() -> None:
    result = extract(photo(), "image/png")
    assert result.total == 25000
    assert "KOPI" in result.merchant


@pytest.mark.parametrize(
    ("raw", "mime"),
    [
        (b"fake", "image/png"),
        (photo(), "image/jpeg"),
        (photo(), "image/gif"),
        (photo()[:80], "image/png"),
    ],
)
def test_reject_mismatched_or_truncated(raw: bytes, mime: str) -> None:
    with pytest.raises(ValueError):
        extract(raw, mime)


def test_amount_and_confidence() -> None:
    assert (
        parse_receipt("Warung\nSubtotal 3.000\nTOTAL Rp 12.500,00\nTunai 20.000", 88).total == 12500
    )
    for text, confidence in [
        ("Warung\nTotal 50", 12),
        ("Warung\nSubtotal 100", 99),
        ("Warung\nTotal 1,50", 92),
    ]:
        with pytest.raises(ValueError):
            parse_receipt(text, confidence)


def test_missing_ocr_engine_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    from oxii.core.errors import AppError

    monkeypatch.setitem(sys.modules, "tesserocr", None)
    with pytest.raises(AppError) as error:
        extract(photo(), "image/png")
    assert error.value.status_code == 503
