import re
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    field_validator,
    model_validator,
)

Code = Annotated[str, Field(pattern=r"^\S+$", max_length=80)]


class BillingModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PlanPrice(BillingModel):
    amount: str = Field(pattern=r"^(0|[1-9][0-9]{0,11})$")
    currency: Literal["IDR"]


class PlanEntitlement(BillingModel):
    feature_code: Code
    metric_code: Code | None
    enabled: StrictBool
    quota_limit: Annotated[str, Field(pattern=r"^[1-9][0-9]{0,11}$")] | None
    reset_policy: Literal["NEVER", "BILLING_PERIOD", "MONTHLY", "YEARLY"]

    @property
    def pair(self) -> tuple[str, str | None]:
        return self.feature_code, self.metric_code

    @model_validator(mode="after")
    def check_quota(self) -> Self:
        if self.quota_limit is not None and (not self.enabled or not self.metric_code):
            raise ValueError("A quota requires an enabled, metered feature")
        return self


class Plan(BillingModel):
    plan_id: UUID
    code: Code
    name: str
    description: str
    price: PlanPrice
    billing_interval: Literal["MONTHLY", "YEARLY"]
    trial_duration_days: int = Field(ge=0)
    status: Literal["ACTIVE", "ARCHIVED"]
    effective_at: AwareDatetime
    entitlements: list[PlanEntitlement]


class PlanChange(BillingModel):
    plan_id: UUID
    expected_version: StrictInt = Field(ge=1, le=2147483646)
    effective_at: AwareDatetime | None
    reason: str = Field(max_length=180, pattern=r"\S")
    confirm: StrictBool
    price: PlanPrice | None = None
    entitlement_changes: list[PlanEntitlement] | None = Field(
        default=None, min_length=1, max_length=100
    )

    @field_validator("effective_at", mode="before")
    @classmethod
    def utc_only(cls, value: object) -> object:
        if value is not None and (
            not isinstance(value, str)
            or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", value)
        ):
            raise ValueError("Use a UTC timestamp ending in Z")
        return value

    @model_validator(mode="after")
    def check_change(self) -> Self:
        edits = self.entitlement_changes or []
        if not self.confirm or (not edits and self.price is None):
            raise ValueError("Confirm at least one change")
        if len({item.pair for item in edits}) != len(edits):
            raise ValueError("A feature and metric can only be edited once")
        return self


class PlanRevision(BillingModel):
    version: int
    recorded_at: datetime
    actor_account_id: UUID | None
    reason: str
    plan: Plan


class PlanEntry(BillingModel):
    current: PlanRevision
    scheduled: PlanRevision | None


class PlanCatalog(BillingModel):
    items: list[PlanEntry]


class PlanHistory(BillingModel):
    items: list[PlanRevision]


class PlanResponse[T](BillingModel):
    data: T
    request_id: str
