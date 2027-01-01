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


SubscriptionStatus = Literal[
    "TRIALING", "PENDING_PAYMENT", "ACTIVE", "PAST_DUE", "CANCELED", "EXPIRED"
]

ACTIVE_PERIOD_STATUSES: tuple[str, ...] = (
    "TRIALING",
    "PENDING_PAYMENT",
    "ACTIVE",
    "PAST_DUE",
)
QUOTA_RIGHTS_STATUSES: tuple[str, ...] = ("TRIALING", "ACTIVE", "PAST_DUE", "CANCELED")


class SubscriptionRequest(BillingModel):
    plan_id: UUID | None = None
    plan_version: StrictInt | None = Field(default=None, ge=1, le=2147483646)
    expected_version: StrictInt | None = Field(default=None, ge=1, le=2147483646)

    @model_validator(mode="after")
    def check_pairing(self) -> Self:
        missing = (
            self.plan_id is None,
            self.plan_version is None,
            self.expected_version is None,
        )
        if len(set(missing)) != 1:
            raise ValueError("Provide plan_id, plan_version and expected_version together")
        return self


class ConfirmedCommand(BillingModel):
    confirm: Literal[True]

    @field_validator("confirm", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: object) -> object:
        if value is not True:
            raise ValueError("Explicit confirmation is required")
        return value


class StartTrial(ConfirmedCommand):
    action: Literal["START_TRIAL"]
    expected_version: StrictInt = Field(ge=0, le=0)


class ChangeSubscriptionPlan(ConfirmedCommand):
    action: Literal["CHANGE_PLAN"]
    expected_version: StrictInt = Field(ge=1, le=2147483646)
    plan_id: UUID
    plan_version: StrictInt = Field(ge=1, le=2147483646)


class CancelAtPeriodEnd(ConfirmedCommand):
    action: Literal["CANCEL_AT_PERIOD_END"]
    expected_version: StrictInt = Field(ge=1, le=2147483646)


SubscriptionInput = SubscriptionRequest | StartTrial | ChangeSubscriptionPlan | CancelAtPeriodEnd


class SubscriptionView(BillingModel):
    subscription_id: UUID
    status: SubscriptionStatus
    plan_id: UUID
    plan_version: int
    version: int
    period_start: AwareDatetime
    period_end: AwareDatetime
    reason: str
    created_at: datetime
    updated_at: datetime


class SubscriptionResult(BillingModel):
    subscription: SubscriptionView
    scheduled: SubscriptionView | None


class QuotaView(BillingModel):
    metric_code: str
    used: int
    limit: int | None
    remaining: int | None
    window_start: AwareDatetime
    window_end: AwareDatetime


class CurrentSubscription(BillingModel):
    subscription: SubscriptionView
    plan: Plan
    quota: list[QuotaView]
    scheduled: SubscriptionView | None


class SubscriptionOffer(BillingModel):
    plan: Plan
    version: int


class SubscriptionActivity(BillingModel):
    action: str
    recorded_at: datetime
    plan_id: UUID
    plan_version: int
    status: SubscriptionStatus


class SubscriptionOverview(BillingModel):
    current: CurrentSubscription | None
    cancel_at_period_end: bool
    plans: list[SubscriptionOffer]
    history: list[SubscriptionActivity]


class UsageRequest(BillingModel):
    metric_code: Literal["AI_REQUEST"] = "AI_REQUEST"
    quantity: StrictInt = Field(default=1, ge=1, le=1000000000)


RejectionReason = Literal[
    "",
    "NO_ACTIVE_SUBSCRIPTION",
    "ENTITLEMENT_DISABLED",
    "UNSUPPORTED_RESET_POLICY",
    "QUOTA_EXHAUSTED",
    "INVALID_QUANTITY",
]


class ReservationView(BillingModel):
    reservation_id: UUID
    status: Literal["RESERVED", "DUPLICATE", "REJECTED"]
    reason: RejectionReason
    operation_id: str
    metric_code: str
    quantity: int
    quota: QuotaView | None


class FinishUsageRequest(BillingModel):
    outcome: Literal["COMMITTED", "FAILED"]


class UsageRecordView(BillingModel):
    reservation_id: UUID
    status: Literal["RESERVED", "COMMITTED", "FAILED"]
    recorded: bool


class BillingResponse[T](BillingModel):
    data: T
    request_id: str


class QuotaOverview(BillingModel):
    subscription: SubscriptionView | None
    plan: Plan | None
    quota: list[QuotaView]
    scheduled: SubscriptionView | None
    calculated_at: datetime


class CalculatedRequest(BillingModel):
    status: Literal["calculated"]
    subscription: SubscriptionView | None
    quota: list[QuotaView]


class LimitCheckRequest(BillingModel):
    metric_code: Literal["AI_REQUEST"] = "AI_REQUEST"
    quantity: StrictInt = Field(default=1, ge=1, le=1000000000)


LimitDecisionReason = Literal[
    "",
    "NO_ACTIVE_SUBSCRIPTION",
    "ENTITLEMENT_DISABLED",
    "UNSUPPORTED_RESET_POLICY",
    "QUOTA_EXHAUSTED",
    "INVALID_QUANTITY",
]


class LimitDecision(BillingModel):
    decision: Literal["ALLOWED", "REJECTED"]
    reason: LimitDecisionReason
    quota: QuotaView | None
    plans: list[SubscriptionOffer]


class CheckoutRequest(BillingModel):
    subscription_id: UUID


class PaymentView(BillingModel):
    payment_id: UUID
    invoice_id: UUID
    provider: str
    provider_payment_id: str
    amount: str
    currency: Literal["IDR"]
    status: Literal["VERIFIED", "REJECTED"]
    recorded_at: datetime


class InvoiceView(BillingModel):
    invoice_id: UUID
    subscription_id: UUID
    provider: str
    provider_invoice_id: str
    amount: str
    currency: Literal["IDR"]
    status: Literal["OPEN", "PAID", "VOID"]
    plan_id: UUID
    plan_version: int
    period_start: AwareDatetime
    period_end: AwareDatetime
    issued_at: datetime
    paid_at: datetime | None


class InvoiceDetail(InvoiceView):
    payments: list[PaymentView]


class InvoiceList(BillingModel):
    items: list[InvoiceView]


class PaymentList(BillingModel):
    items: list[PaymentView]


class CheckoutPending(BillingModel):
    provider: str
    provider_invoice_id: str
    status: Literal["PENDING"]


class CheckoutResult(BillingModel):
    invoice: InvoiceView
    checkout: CheckoutPending


class WebhookPayload(BillingModel):
    provider: str = Field(pattern=r"^\S{1,40}$")
    event_id: str = Field(pattern=r"^\S{1,160}$")
    type: Literal["payment.succeeded", "payment.failed"]
    invoice_id: str = Field(pattern=r"^\S{1,120}$")
    payment_id: str = Field(pattern=r"^\S{1,120}$")
    amount: str = Field(pattern=r"^(0|[1-9][0-9]{0,12})$")
    currency: Literal["IDR"]
    period_start: AwareDatetime
    timestamp: int = Field(ge=0, le=4102444800)


class WebhookResult(BillingModel):
    status: Literal["applied", "duplicate", "ignored"]
