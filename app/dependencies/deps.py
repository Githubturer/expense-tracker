from app.core import async_session
from sqlmodel.ext.asyncio.session import AsyncSession
from collections.abc import AsyncGenerator
from fastapi import Security, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.security import verify_token, TokenType
from app.schemas import TokenPayload
from app.constants import UserRole

bearer = HTTPBearer()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def get_current_user(
    authorization: HTTPAuthorizationCredentials = Security(bearer),
) -> TokenPayload:
    token = authorization.credentials
    payload = verify_token(token, TokenType.ACCESS)
    return payload


async def require_admin(
    current_user: TokenPayload = Security(get_current_user),
) -> TokenPayload:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user
