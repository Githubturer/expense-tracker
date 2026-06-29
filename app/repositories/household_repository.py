from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.household import Household, HouseholdBase
from app.schemas.household import HouseholdUpdate
from sqlmodel import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import datetime, timezone


class HouseholdRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_household(self, household_in: HouseholdBase) -> Household:
        """
        NOTE: Does not commit, because it is used in a service layer.
        """
        db_household = Household.model_validate(household_in)

        self.session.add(db_household)

        return db_household

    async def get_household_by_id(
        self, household_id: UUID, include_users: bool = False
    ) -> Household:
        statement = select(Household).where(Household.id == household_id)
        if include_users:
            statement = statement.options(selectinload(Household.users))
        result = await self.session.exec(statement)
        return result.first()

    async def update_household(
        self, household: Household, household_data: HouseholdUpdate
    ) -> Household:
        update_data = household_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(household, field, value)
        household.updated_at = datetime.now(timezone.utc)
        self.session.add(household)
        await self.session.commit()
        await self.session.refresh(household)
        return household

    async def delete_household(self, household: Household) -> None:
        await self.session.delete(household)
        await self.session.commit()
