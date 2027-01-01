from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from oxii.core.config import Settings
from oxii.core.errors import AppError, ErrorCode
from oxii.core.security import Identity
from oxii.modules.onboarding.schemas import (
    OnboardingConfirmationRequest,
    OnboardingData,
    OnboardingProfileRequest,
    OnboardingResultStatus,
)
from oxii.modules.workspaces.business_schemas import (
    BusinessProfileData,
    BusinessProfileUpdateRequest,
)
from oxii.modules.workspaces.business_service import BusinessService


class OnboardingService:
    def __init__(
        self,
        *,
        settings: Settings,
        session_factory: async_sessionmaker[AsyncSession],
        business_service: BusinessService | None = None,
    ) -> None:
        self._business = business_service or BusinessService(
            settings=settings, session_factory=session_factory
        )

    async def get_profile(self, *, identity: Identity) -> OnboardingData:
        profile = await self._business.get_business(identity=identity)
        return OnboardingData(status=_result_status(profile), profile=profile)

    async def save_profile(
        self,
        *,
        identity: Identity,
        body: OnboardingProfileRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> OnboardingData:
        saved = await self._business.save_profile(
            identity=identity,
            body=BusinessProfileUpdateRequest(
                expected_version=body.expected_version,
                business_name=body.business_name,
                business_category=body.business_category,
                location=body.location,
                target_monthly_revenue=body.target_monthly_revenue,
                confirm=False,
            ),
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            onboarding=True,
        )
        return await self._readback(identity=identity, saved=saved, expected_status="draft")

    async def confirm(
        self,
        *,
        identity: Identity,
        body: OnboardingConfirmationRequest,
        idempotency_key: str,
        correlation_id: str,
    ) -> OnboardingData:
        saved = await self._business.save_profile(
            identity=identity,
            body=BusinessProfileUpdateRequest(
                expected_version=body.expected_version,
                business_category=body.business_category,
                target_monthly_revenue=body.target_monthly_revenue,
                confirm=True,
            ),
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
            onboarding=True,
        )
        return await self._readback(identity=identity, saved=saved, expected_status="confirmed")

    async def _readback(
        self,
        *,
        identity: Identity,
        saved: BusinessProfileData,
        expected_status: OnboardingResultStatus,
    ) -> OnboardingData:
        current = await self._business.get_business(identity=identity)
        profile = current if current.version == saved.version else saved
        expected_onboarding_status = (
            "CONFIRMED" if expected_status == "confirmed" else "IN_PROGRESS"
        )
        if profile.onboarding_status != expected_onboarding_status:
            raise AppError(
                ErrorCode.INTERNAL_ERROR,
                "Onboarding readback did not match the saved status",
                500,
            )
        return OnboardingData(status=expected_status, profile=profile)


def _result_status(profile: BusinessProfileData) -> OnboardingResultStatus:
    return "confirmed" if profile.onboarding_status == "CONFIRMED" else "draft"
