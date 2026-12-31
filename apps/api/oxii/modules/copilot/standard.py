import re

from oxii.modules.workspace.operations import Data

LIMIT = re.compile(r"diskon\s+(?:maksimal|maksimum)\s+(\d+)\s*%\.?", re.I)


def discount_advice(question: str, preferences: list[str]) -> Data | None:
    if not re.search(r"\bdiskon\b", question, re.I) or "%" not in question:
        return None
    proposal = LIMIT.search(question)
    amounts = re.findall(r"(?<![\d.,+-])(\d+)\s*%", question)
    if len(amounts) != 1 or len(amounts[0]) > 3 or int(amounts[0]) > 100:
        return {
            "status": "invalid",
            "message": "Gunakan satu persentase diskon bulat dari 0 hingga 100.",
        }
    amount = int(amounts[0])
    if proposal:
        return {
            "status": "draft",
            "limit": amount,
            "message": (
                f"Draf standar: diskon maksimal {amount}%. "
                "Diskon di atas batas ini akan ditandai. "
                "Draf belum aktif. Tinjau sumber di Standar Bisnis."
            ),
        }
    limits = {
        int(m[1])
        for value in preferences
        if (m := LIMIT.fullmatch(value.strip())) and len(m[1]) <= 3 and int(m[1]) <= 100
    }
    if len(limits) > 1:
        return {
            "status": "conflict",
            "message": "Ada beberapa batas diskon aktif. Selesaikan konflik di Standar Bisnis.",
        }
    if not limits:
        return {
            "status": "unverified",
            "message": "Batas diskon belum terkonfirmasi. Tidak ada diskon yang diterapkan.",
        }
    limit = limits.pop()
    if amount > limit:
        return {
            "status": "blocked",
            "limit": limit,
            "message": (
                f"Diskon {amount}% melebihi batas {limit}%. "
                f"Gunakan diskon paling tinggi {limit}% atau tinjau standar bisnis."
            ),
        }
    return {
        "status": "needs_approval",
        "limit": limit,
        "message": (
            f"Diskon {amount}% sesuai batas {limit}%. "
            "Penerapan tetap membutuhkan otorisasi. Harga belum berubah."
        ),
    }
