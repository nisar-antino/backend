from typing import List
from fastapi import APIRouter, Depends, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserResponse
from app.core.deps import get_current_admin
from app.core.exceptions import NotFoundException
from app.core.limiter import limiter

router = APIRouter()

@router.get("/users", response_model=List[UserResponse])
@limiter.limit("100/15minute")
async def get_users(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    result = await db.execute(select(User))
    users = result.scalars().all()
    return users

@router.patch("/users/{user_id}/role", response_model=UserResponse)
@limiter.limit("100/15minute")
async def update_user_role(
    request: Request,
    user_id: int, 
    role: UserRole, # Query parameter or body? usually body in PATCH, but generic 'role' argument implies query if not in Pydantic model. I'll use query for simplicity or create a schema.
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    result = await db.execute(select(User).filter(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise NotFoundException("User")
        
    user.role = role
    await db.commit()
    await db.refresh(user)
    return user

@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("100/15minute")
async def delete_user(
    request: Request,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    result = await db.execute(select(User).filter(User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise NotFoundException("User")
        
    await db.delete(user)
    await db.commit()
    return None
