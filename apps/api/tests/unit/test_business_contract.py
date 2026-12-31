from __future__ import annotations

import pytest
from pydantic import ValidationError

from oxii.modules.workspaces.business_schemas import (
    BusinessProfileUpdateRequest,
    BusinessProvisionRequest,
    IsolationAuditRequest,
    normalize_category,
    normalize_optional_text,
    normalize_revenue_string,
)
from oxii.modules.workspaces.schemas import normalize_slug, normalize_timezone


class TestBusinessProvisionRequest:
    def test_defaults(self) -> None:
        request = BusinessProvisionRequest()
        assert request.business_name is None
        assert request.business_category == "retail"
        assert request.timezone == "Asia/Jakarta"
        assert request.currency == "IDR"

    def test_accepts_valid_payload(self) -> None:
        request = BusinessProvisionRequest(
            business_name="  Warung Maju  ",
            business_category="  food_beverage  ",
            timezone="Asia/Makassar",
            currency="IDR",
        )
        assert request.business_name == "Warung Maju"
        assert request.business_category == "food_beverage"
        assert request.timezone == "Asia/Makassar"
        assert request.currency == "IDR"

    @pytest.mark.parametrize(
        "forbidden_field,value",
        [
            ("tenant_id", "11111111-1111-4111-8111-111111111111"),
            ("business_id", "22222222-2222-4222-8222-222222222222"),
            ("owner_user_id", "33333333-3333-4333-8333-333333333333"),
            ("role", "owner"),
        ],
    )
    def test_rejects_forbidden_extra_fields(self, forbidden_field: str, value: str) -> None:
        with pytest.raises(ValidationError):
            BusinessProvisionRequest.model_validate({forbidden_field: value})

    @pytest.mark.parametrize(
        "payload",
        [
            {"business_name": "   "},
            {"business_name": ""},
            {"timezone": "Mars/Olympus"},
            {"timezone": ""},
            {"currency": "USD"},
            {"business_category": "   "},
        ],
    )
    def test_rejects_invalid_fields(self, payload: dict[str, object]) -> None:
        with pytest.raises(ValidationError):
            BusinessProvisionRequest.model_validate(payload)


class TestBusinessProfileUpdateRequest:
    def test_requires_positive_expected_version(self) -> None:
        with pytest.raises(ValidationError):
            BusinessProfileUpdateRequest.model_validate({})
        with pytest.raises(ValidationError):
            BusinessProfileUpdateRequest.model_validate({"expected_version": 0})
        with pytest.raises(ValidationError):
            BusinessProfileUpdateRequest.model_validate({"expected_version": -2})

    def test_accepts_valid_update_and_defaults_confirm_true(self) -> None:
        request = BusinessProfileUpdateRequest(
            expected_version=3,
            business_name="  Toko Sejahtera  ",
            business_category="  retail  ",
            location="  Jakarta Selatan  ",
            description="  Menjual kebutuhan harian  ",
            target_monthly_revenue="  12500.50  ",
            currency="IDR",
            timezone="Asia/Jayapura",
        )
        assert request.expected_version == 3
        assert request.business_name == "Toko Sejahtera"
        assert request.business_category == "retail"
        assert request.location == "Jakarta Selatan"
        assert request.description == "Menjual kebutuhan harian"
        assert request.target_monthly_revenue == "12500.50"
        assert request.currency == "IDR"
        assert request.timezone == "Asia/Jayapura"
        assert request.confirm is True

    def test_allows_clearing_optional_fields(self) -> None:
        request = BusinessProfileUpdateRequest(
            expected_version=1,
            location="   ",
            description="",
            target_monthly_revenue="   ",
            confirm=False,
        )
        assert request.location is None
        assert request.description is None
        assert request.target_monthly_revenue is None
        assert request.confirm is False

    @pytest.mark.parametrize(
        "payload",
        [
            {"expected_version": 1, "business_name": "   "},
            {"expected_version": 1, "business_name": ""},
            {"expected_version": 1, "timezone": "Mars/Olympus"},
            {"expected_version": 1, "currency": "USD"},
            {"expected_version": 1, "target_monthly_revenue": "12.345"},
            {"expected_version": 1, "target_monthly_revenue": "1e5"},
            {"expected_version": 1, "target_monthly_revenue": "+100"},
            {"expected_version": 1, "target_monthly_revenue": "1_000"},
        ],
    )
    def test_rejects_invalid_fields(self, payload: dict[str, object]) -> None:
        with pytest.raises(ValidationError):
            BusinessProfileUpdateRequest.model_validate(payload)

    @pytest.mark.parametrize(
        "forbidden_field,value",
        [
            ("tenant_id", "11111111-1111-4111-8111-111111111111"),
            ("business_id", "22222222-2222-4222-8222-222222222222"),
            ("owner_user_id", "33333333-3333-4333-8333-333333333333"),
            ("role", "admin"),
        ],
    )
    def test_rejects_forbidden_extra_fields(self, forbidden_field: str, value: str) -> None:
        with pytest.raises(ValidationError):
            BusinessProfileUpdateRequest.model_validate(
                {"expected_version": 1, forbidden_field: value}
            )


class TestIsolationAuditRequest:
    def test_defaults_dry_run_false(self) -> None:
        request = IsolationAuditRequest()
        assert request.dry_run is False

    def test_accepts_dry_run_true(self) -> None:
        request = IsolationAuditRequest(dry_run=True)
        assert request.dry_run is True

    @pytest.mark.parametrize(
        "forbidden_field,value",
        [
            ("tenant_id", "11111111-1111-4111-8111-111111111111"),
            ("business_id", "22222222-2222-4222-8222-222222222222"),
            ("owner_user_id", "33333333-3333-4333-8333-333333333333"),
            ("role", "user"),
        ],
    )
    def test_rejects_forbidden_extra_fields(self, forbidden_field: str, value: str) -> None:
        with pytest.raises(ValidationError):
            IsolationAuditRequest.model_validate({forbidden_field: value})


class TestNormalizers:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            (None, None),
            ("", None),
            ("   ", None),
            ("0", "0"),
            ("50000000", "50000000"),
            ("  12500.50  ", "12500.50"),
            ("9" * 64, "9" * 64),
        ],
    )
    def test_normalize_revenue_string_accepts_valid(
        self, raw: str | None, expected: str | None
    ) -> None:
        assert normalize_revenue_string(raw) == expected

    @pytest.mark.parametrize(
        "raw",
        [
            "-1",
            "-0.01",
            "12.345",
            "1e5",
            "+100",
            "1_000",
            "NaN",
            "nan",
            "Infinity",
            "-Infinity",
            "abc",
            "12,500",
            "1" * 65,
            123,
            12.5,
            True,
            ["50000"],
            {"amount": "50000"},
        ],
    )
    def test_normalize_revenue_string_rejects_invalid(self, raw: object) -> None:
        with pytest.raises(ValueError):
            normalize_revenue_string(raw)

    def test_normalize_optional_text_bounds(self) -> None:
        validate_location = normalize_optional_text(200)
        validate_description = normalize_optional_text(500)

        assert validate_location(None) is None
        assert validate_location("") is None
        assert validate_location("   ") is None
        assert validate_location("  Bandung  ") == "Bandung"
        assert validate_location("a" * 200) == "a" * 200
        assert validate_description("b" * 500) == "b" * 500

        with pytest.raises(ValueError):
            validate_location("a" * 201)
        with pytest.raises(ValueError):
            validate_description("b" * 501)
        with pytest.raises(ValueError):
            validate_location(123)
        with pytest.raises(ValueError):
            validate_description(["text"])

    def test_normalize_category_bounds(self) -> None:
        assert normalize_category("  retail  ") == "retail"
        assert normalize_category("c") == "c"
        assert normalize_category("c" * 120) == "c" * 120

        for invalid in ["", "   ", "c" * 121, None, 42, ["retail"]]:
            with pytest.raises(ValueError):
                normalize_category(invalid)

    def test_normalize_slug_bounds(self) -> None:
        assert normalize_slug("  Toko-Maju-01  ") == "toko-maju-01"
        assert normalize_slug("abc") == "abc"
        assert normalize_slug("a" * 63) == "a" * 63

        for invalid in [
            "",
            "ab",
            "a" * 64,
            "-leading",
            "trailing-",
            "has_underscore",
            "has space",
            "toko.id",
            None,
            12345,
        ]:
            with pytest.raises(ValueError):
                normalize_slug(invalid)

    def test_normalize_timezone_bounds(self) -> None:
        assert normalize_timezone("  Asia/Jakarta  ") == "Asia/Jakarta"
        assert normalize_timezone("Asia/Makassar") == "Asia/Makassar"
        assert normalize_timezone("Asia/Jayapura") == "Asia/Jayapura"
        assert normalize_timezone("UTC") == "UTC"

        for invalid in [
            "",
            "   ",
            "Mars/Olympus",
            "Invalid/Zone",
            "A" * 65,
            None,
            42,
        ]:
            with pytest.raises(ValueError):
                normalize_timezone(invalid)


def test_currency_helper_rejects_non_idr() -> None:
    from oxii.core.errors import AppError
    from oxii.modules.workspaces.business_service import _as_currency as business_currency
    from oxii.modules.workspaces.service import _as_currency as workspace_currency

    assert business_currency("IDR") == "IDR"
    assert business_currency(None) == "IDR"
    assert workspace_currency("IDR") == "IDR"
    assert workspace_currency(None) == "IDR"

    for helper in (business_currency, workspace_currency):
        with pytest.raises(AppError) as exc_info:
            helper("USD")
        assert exc_info.value.status_code == 422
