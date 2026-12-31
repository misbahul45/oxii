from uuid import uuid4

import pytest

from oxii.modules.copilot.scenario import PriceRequest, PriceResult, preview


class Sandbox:
    def __init__(self, **changes):
        self.changes = changes

    async def compare(self, request):
        return PriceResult(
            **{
                "request": request,
                "snapshot_id": uuid4(),
                "scenario_id": uuid4(),
                "price": 19800,
                "baseline_margin": 8000,
                "scenario_margin": 9800,
                **self.changes,
            }
        )


async def test_preview_binds_the_complete_request_and_requires_cost():
    data = dict(
        tenant_id=uuid4(),
        owner_id=uuid4(),
        run_id=uuid4(),
        sku="SKU",
        amount=18000,
        version=1,
        percent=10,
    )
    req = PriceRequest(**data)
    assert (await preview(req, Sandbox()))["status"] == "draft"
    req = PriceRequest(**data, cost=10000)
    assert (await preview(req, None))["status"] == "unavailable"
    result = await preview(req, Sandbox())
    assert result["status"] == "simulated"
    assert result["scenario_margin"] == 9800
    assert "tenant_id" not in str(result)
    for key, value in [
        ("tenant_id", uuid4()),
        ("owner_id", uuid4()),
        ("run_id", uuid4()),
        ("sku", "B"),
        ("version", 2),
        ("percent", 9),
    ]:
        with pytest.raises(ValueError):
            await preview(req, Sandbox(request=req.model_copy(update={key: value})))
