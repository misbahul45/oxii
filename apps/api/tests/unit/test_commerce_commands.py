from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from oxii.modules.commerce.catalog import ArchiveProduct, RegisterProduct
from oxii.modules.commerce.common import as_number, line_total
from oxii.modules.commerce.inventory import (
    ReconcileStock,
    ReleaseReservation,
    ReserveStock,
    TransferStock,
)
from oxii.modules.commerce.procurement import CreatePurchaseOrder, RecordReceipt
from oxii.modules.commerce.sales import (
    CancelOrder,
    ConfirmOrder,
    FulfillOrder,
    RecordPayment,
    RecordReturn,
)
from oxii.modules.commerce.setup import SetupCommerce

SLUG = "my-shop"


def test_confirm_order_schema() -> None:
    with pytest.raises(ValidationError):
        ConfirmOrder.model_validate(
            {
                "workspace_slug": SLUG,
                "customer_id": str(uuid4()),
                "reference": "SO-1",
                "items": [],
            }
        )
    with pytest.raises(ValidationError):
        ConfirmOrder.model_validate(
            {
                "workspace_slug": SLUG,
                "customer_id": str(uuid4()),
                "reference": "SO-1",
                "items": [{"product_id": str(uuid4()), "quantity": 0}],
            }
        )
    cmd = ConfirmOrder.model_validate(
        {
            "workspace_slug": SLUG,
            "customer_id": str(uuid4()),
            "reference": "SO-1",
            "items": [{"product_id": str(uuid4()), "quantity": 2}],
        }
    )
    assert cmd.items[0].quantity == Decimal(2)
    assert cmd.workspace_slug == SLUG
    with pytest.raises(ValidationError):
        ConfirmOrder.model_validate(
            {
                "workspace_slug": SLUG,
                "customer_id": str(uuid4()),
                "reference": "SO-1",
                "items": [{"product_id": str(uuid4()), "quantity": 1}],
                "extra": "forbidden",
            }
        )


def test_receipt_digest_is_stable_and_content_bound() -> None:
    body = {
        "workspace_slug": SLUG,
        "customer_id": str(uuid4()),
        "reference": "SO-1",
        "items": [{"product_id": str(uuid4()), "quantity": 2}],
    }
    cmd = ConfirmOrder.model_validate(body)
    from oxii.core.security import Identity

    actor = Identity(uuid4(), uuid4(), "owner@example.test", "owner", "session", uuid4())
    assert cmd.receipt_digest(actor) == ConfirmOrder.model_validate(body).receipt_digest(actor)
    other = ConfirmOrder.model_validate({**body, "reference": "SO-2"})
    assert cmd.receipt_digest(actor) != other.receipt_digest(actor)


def test_record_payment_currency_is_idr_only() -> None:
    with pytest.raises(ValidationError):
        RecordPayment.model_validate(
            {"workspace_slug": SLUG, "order_id": str(uuid4()), "amount": 100, "currency": "USD"}
        )
    with pytest.raises(ValidationError):
        RecordPayment.model_validate(
            {"workspace_slug": SLUG, "order_id": str(uuid4()), "amount": 0, "currency": "IDR"}
        )
    cmd = RecordPayment.model_validate(
        {"workspace_slug": SLUG, "order_id": str(uuid4()), "amount": 100, "currency": "IDR"}
    )
    assert cmd.reference is None


def test_register_product_schema() -> None:
    cmd = RegisterProduct.model_validate(
        {"workspace_slug": SLUG, "sku": "SKU-1", "name": "Coffee", "price": 15000}
    )
    assert cmd.price == 15000
    with pytest.raises(ValidationError):
        RegisterProduct.model_validate({"workspace_slug": SLUG, "sku": "", "name": "Coffee"})
    with pytest.raises(ValidationError):
        RegisterProduct.model_validate(
            {"workspace_slug": SLUG, "sku": "SKU-1", "name": "Coffee", "price": -1}
        )


def test_archive_product_carries_path_id() -> None:
    product_id = uuid4()
    cmd = ArchiveProduct.model_validate(
        {"workspace_slug": SLUG, "product_id": str(product_id), "reason": "discontinued"}
    )
    assert cmd.product_id == product_id


def test_inventory_command_schemas() -> None:
    reserve = ReserveStock.model_validate(
        {
            "workspace_slug": SLUG,
            "order_item_id": str(uuid4()),
            "quantity": 1,
            "expected_available": 3,
        }
    )
    assert reserve.expected_available == Decimal(3)
    release = ReleaseReservation.model_validate(
        {"workspace_slug": SLUG, "reservation_id": str(uuid4())}
    )
    assert release.reason == ""
    transfer = TransferStock.model_validate(
        {
            "workspace_slug": SLUG,
            "product_id": str(uuid4()),
            "quantity": 2,
            "from_branch": "HQ",
            "to_branch": "STORE",
        }
    )
    assert transfer.from_branch == "HQ"
    reconcile = ReconcileStock.model_validate(
        {
            "workspace_slug": SLUG,
            "product_id": str(uuid4()),
            "physical_count": 3,
            "expected_quantity": 5,
            "approved": True,
        }
    )
    assert reconcile.approved is True


def test_procurement_command_schemas() -> None:
    po = CreatePurchaseOrder.model_validate(
        {
            "workspace_slug": SLUG,
            "supplier_id": str(uuid4()),
            "items": [{"product_id": str(uuid4()), "quantity": 5, "unit_price": 1000}],
        }
    )
    assert po.reference is None
    assert po.items[0].quantity == Decimal(5)
    receipt = RecordReceipt.model_validate(
        {
            "workspace_slug": SLUG,
            "purchase_order_id": str(uuid4()),
            "items": [{"product_id": str(uuid4()), "received_quantity": 2}],
        }
    )
    assert receipt.items[0].received_quantity == Decimal(2)


def test_other_command_schemas() -> None:
    cancel = CancelOrder.model_validate({"workspace_slug": SLUG, "order_id": str(uuid4())})
    assert cancel.reason == ""
    fulfill = FulfillOrder.model_validate(
        {"workspace_slug": SLUG, "order_id": str(uuid4()), "proof": "DO-1"}
    )
    assert fulfill.carrier == ""
    ret = RecordReturn.model_validate(
        {
            "workspace_slug": SLUG,
            "order_id": str(uuid4()),
            "items": [{"product_id": str(uuid4()), "quantity": 1}],
            "refund_amount": 1000,
            "reason": "damaged",
        }
    )
    assert ret.refund_amount == 1000
    setup = SetupCommerce.model_validate(
        {
            "workspace_slug": SLUG,
            "branches": [{"code": "HQ", "name": "Headquarters"}],
            "suppliers": [{"code": "SUP-1", "name": "Supplier One"}],
            "customers": [{"code": "CUST-1", "name": "Customer One"}],
        }
    )
    assert setup.branches[0].code == "HQ"


def test_as_number_normalizes_decimals() -> None:
    assert as_number(Decimal("2")) == 2
    assert as_number(Decimal("2.5")) == 2.5
    assert as_number(Decimal("0")) == 0


def test_router_exposes_registry_paths() -> None:
    from oxii.api.commerce_router import router

    routes = {(route.path, method) for route in router.routes for method in route.methods}
    expected_posts = [
        "/sales/requests",
        "/orders/{order_id}/cancel",
        "/orders/{order_id}/payments",
        "/orders/{order_id}/returns",
        "/orders/{order_id}/fulfillment",
        "/catalog/requests",
        "/products/{product_id}/archive",
        "/inventory/requests",
        "/stock-reservations/{reservation_id}/release",
        "/stock-transfers",
        "/stock-reconciliations",
        "/procurement/requests",
        "/purchase-orders/{order_id}/receipts",
        "/commerce/setup",
    ]
    for path in expected_posts:
        assert (path, "POST") in routes, path
    assert ("/commerce", "GET") in routes


@pytest.mark.parametrize("quantity", ["0.0001", "1000000000000000"])
def test_stock_quantity_must_fit_storage(quantity: str) -> None:
    with pytest.raises(ValidationError):
        ReserveStock(workspace_slug=SLUG, order_item_id=uuid4(), quantity=Decimal(quantity))


def test_line_total_is_payable_in_whole_rupiah() -> None:
    assert line_total(Decimal("0.125"), 8000) == 1000
    with pytest.raises(ValueError):
        line_total(Decimal("0.125"), 8001)
