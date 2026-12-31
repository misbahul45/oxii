import re
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from oxii.modules.workspace.operations import Data


class PriceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    tenant_id: UUID
    owner_id: UUID
    run_id: UUID
    sku: str = Field(min_length=1, max_length=200)
    amount: int = Field(ge=0)
    version: int = Field(gt=0)
    percent: int = Field(ge=-100, le=100)
    cost: int | None = Field(default=None, ge=0, le=10**12)


class PriceResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    request: PriceRequest
    snapshot_id: UUID
    scenario_id: UUID
    price: int = Field(ge=0)
    baseline_margin: int
    scenario_margin: int


class Sandbox(Protocol):
    async def compare(self, request: PriceRequest) -> PriceResult: ...


async def preview(request: PriceRequest, provider: Sandbox | None) -> Data:
    if request.cost is None:
        return {"status": "draft", "message": "Masukkan biaya per unit untuk membandingkan margin."}
    if provider is None:
        return {
            "status": "unavailable",
            "message": "Layanan simulasi belum terhubung. Harga aktif tidak berubah.",
        }
    result = await provider.compare(request)
    if not isinstance(result, PriceResult) or result.request != request:
        raise ValueError("Scenario does not match its baseline")
    return {"status": "simulated", **result.model_dump(mode="json", exclude={"request"})}


async def scenario(
    question: str, snapshot: Data, tenant: UUID, owner: UUID, key: UUID, provider: Sandbox | None
) -> Data:
    prices = snapshot.get("prices", [])
    change = re.search(r"(?<![\d.,])([+-]?\d{1,3})\s*%", question)
    percent = int(change[1]) if change else None
    if percent is not None and re.search(r"turun|diskon|potong", question, re.I):
        percent = -abs(percent)
    selected = next((p for p in prices if f"SKU [{p['sku']}]" in question), None)
    if not selected and len(prices) == 1 and "SKU [" not in question:
        selected = prices[0]
    if not selected or percent is None or abs(percent) > 100:
        return {
            "status": "draft",
            "message": "Pilih produk aktif dan tentukan perubahan harga antara -100% dan 100%.",
        }
    cost = re.search(r"biaya per unit Rp(\d{1,12})\b", question)
    version = re.search(r"versi (\d+)\b", question)
    if version and int(version[1]) != selected["version"]:
        return {
            "status": "stale",
            "message": "Harga telah berubah. Tinjau harga terbaru sebelum menghitung ulang.",
        }
    request = PriceRequest(
        tenant_id=tenant,
        owner_id=owner,
        run_id=key,
        sku=selected["sku"],
        amount=selected["amount"],
        version=selected["version"],
        percent=percent,
        cost=int(cost[1]) if cost else None,
    )
    return {
        "sku": request.sku,
        "percent": percent,
        "cost": request.cost,
        **await preview(request, provider),
    }
