from sqlmodel.ext.asyncio.session import AsyncSession
from app.schemas import HouseholdCreate
from app.schemas.household import HouseholdUpdate
from app.models.household import Household
from app.repositories import HouseholdRepository, UserRepository
from app.exceptions import DuplicateEmailError, HouseholdNotFoundError, ForbiddenError, UserNotFoundError
from app.models import User
from app.core import hash_password
from app.constants import UserRole
from uuid import UUID


class HouseholdService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.household_repo = HouseholdRepository(session)

    async def create_household_and_admin(
        self, household_data: HouseholdCreate
    ) -> Household:
        """Create household and admin user, send verification email"""
        user_repo = UserRepository(self.session)
        user_exists = await user_repo.get_user_by_email(household_data.email)
        if user_exists:
            raise DuplicateEmailError(household_data.email)
        household = await self.household_repo.create_household(household_data)
        household_data.household_id = household.id
        household_data.password = hash_password(household_data.password)
        await user_repo.create_user(
            User(
                **household_data.model_dump(),
            ),
        )
        await self.session.commit()
        household_and_admin = await self.get_household_by_id(
            household.id, include_users=True
        )

        return household_and_admin

    async def get_household_by_id(
        self, household_id: UUID, include_users: bool = False
    ) -> Household:
        household = await self.household_repo.get_household_by_id(
            household_id, include_users
        )
        if not household:
            raise HouseholdNotFoundError()
        return household

    async def update_household(
        self, household_id: UUID, household_data: HouseholdUpdate
    ) -> Household:
        household = await self.get_household_by_id(household_id, include_users=True)
        return await self.household_repo.update_household(household, household_data)

    async def delete_household(self, household_id: UUID) -> None:
        household = await self.get_household_by_id(household_id)
        await self.household_repo.delete_household(household)

    async def list_household_members(self, household_id: UUID) -> list[User]:
        user_repo = UserRepository(self.session)
        return await user_repo.get_users_by_household_id(household_id)

    async def remove_household_member(
        self, household_id: UUID, user_id: UUID, admin_id: UUID
    ) -> None:
        if user_id == admin_id:
            raise ForbiddenError("Cannot remove yourself from the household")

        user_repo = UserRepository(self.session)
        user = await user_repo.get_user_by_id(user_id)
        if not user or user.household_id != household_id:
            raise UserNotFoundError()
        if user.role == UserRole.ADMIN:
            raise ForbiddenError("Cannot remove household admin")

        await user_repo.delete_user(user)
