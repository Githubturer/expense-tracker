from fastapi import APIRouter, Depends
from sqlmodel.ext.asyncio.session import AsyncSession
from uuid import UUID

from app.dependencies import get_db_session, get_current_user, require_admin
from app.schemas import (
    HouseholdRead,
    HouseholdUpdate,
    UserRead,
    TransactionRead,
    TransactionQueryParams,
    TransactionReport,
    ReportQueryParams,
    TokenPayload,
)
from app.services import HouseholdService, ReportingService
from app.repositories import TransactionRepository

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("/", response_model=HouseholdRead, status_code=200)
async def get_household(
    current_user: TokenPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    household_service = HouseholdService(session)
    return await household_service.get_household_by_id(
        UUID(current_user.household_id), include_users=True
    )


@router.put("/", response_model=HouseholdRead, status_code=200)
async def update_household(
    household_data: HouseholdUpdate,
    current_user: TokenPayload = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
):
    household_service = HouseholdService(session)
    return await household_service.update_household(
        UUID(current_user.household_id), household_data
    )


@router.delete("/", status_code=204)
async def delete_household(
    current_user: TokenPayload = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
):
    household_service = HouseholdService(session)
    await household_service.delete_household(UUID(current_user.household_id))


@router.get("/users", response_model=list[UserRead], status_code=200)
async def list_household_users(
    current_user: TokenPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    household_service = HouseholdService(session)
    return await household_service.list_household_members(
        UUID(current_user.household_id)
    )


@router.delete("/users/{user_id}", status_code=204)
async def remove_household_user(
    user_id: UUID,
    current_user: TokenPayload = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
):
    household_service = HouseholdService(session)
    await household_service.remove_household_member(
        UUID(current_user.household_id),
        user_id,
        UUID(current_user.user_id),
    )


@router.get("/report", response_model=TransactionReport, status_code=200)
async def get_household_report(
    params: ReportQueryParams = Depends(),
    current_user: TokenPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    reporting_service = ReportingService(session)
    return await reporting_service.create_report(
        params, household_id=UUID(current_user.household_id)
    )


@router.get("/transactions", response_model=list[TransactionRead], status_code=200)
async def get_household_transactions(
    params: TransactionQueryParams = Depends(),
    current_user: TokenPayload = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    transaction_repo = TransactionRepository(session)
    return await transaction_repo.get_transactions(
        params, household_id=UUID(current_user.household_id)
    )
