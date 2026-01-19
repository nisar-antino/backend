from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, func

from app.db.session import get_db
from app.models.task import Task, TaskStatus, TaskPriority
from app.models.user import User, UserRole
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse
from app.core.deps import get_current_user
from app.core.exceptions import NotAuthorizedException, NotFoundException
from app.core.limiter import limiter

router = APIRouter()

@router.get("/stats")
@limiter.limit("100/15minute")
async def get_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Task)
    if current_user.role != UserRole.ADMIN:
        query = query.filter(
            or_(
                Task.created_by_id == current_user.id,
                Task.assignee_id == current_user.id
            )
        )
    
    # We can execute multiple queries or fetch all and count (less efficient but easier for now)
    # Using DB counts is better.
    
    # Total
    # Since I'm using async session and select, I can't easily chain count(). 
    # Select count().filter(...)
    
    # Let's clone the base query for different counts
    
    # Base filter condition
    filter_cond = True
    if current_user.role != UserRole.ADMIN:
        filter_cond = or_(
            Task.created_by_id == current_user.id,
            Task.assignee_id == current_user.id
        )
    
    # Helper to execute count
    async def get_count(filters=None):
        q = select(func.count(Task.id))
        if current_user.role != UserRole.ADMIN:
            q = q.filter(filter_cond)
        if filters:
            for f in filters:
                q = q.filter(f)
        result = await db.execute(q)
        return result.scalar()

    total_tasks = await get_count()
    completed = await get_count([Task.status == TaskStatus.COMPLETED])
    pending = await get_count([Task.status == TaskStatus.PENDING])
    in_progress = await get_count([Task.status == TaskStatus.IN_PROGRESS])
    
    low = await get_count([Task.priority == TaskPriority.LOW])
    medium = await get_count([Task.priority == TaskPriority.MEDIUM])
    high = await get_count([Task.priority == TaskPriority.HIGH])
    
    return {
        "total_tasks": total_tasks,
        "status_breakdown": {
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed
        },
        "priority_breakdown": {
            "low": low,
            "medium": medium,
            "high": high
        }
    }

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("100/15minute")
async def create_task(
    request: Request,
    task: TaskCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Handle assignee_id 0 which swagger might send by default
    assignee_id = task.assignee_id
    if assignee_id == 0:
        assignee_id = None
    
    if assignee_id:
        result = await db.execute(select(User).filter(User.id == assignee_id))
        assignee = result.scalars().first()
        if not assignee:
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Assignee with ID {assignee_id} does not exist"
            )

    # Strip timezone from due_date if present, as DB expects naive
    due_date = task.due_date
    if due_date and due_date.tzinfo:
        due_date = due_date.replace(tzinfo=None)

    new_task = Task(
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=due_date,
        created_by_id=current_user.id,
        assignee_id=assignee_id
    )
    try:
        db.add(new_task)
        await db.commit()
        await db.refresh(new_task)
        return new_task
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise e

@router.get("/", response_model=List[TaskResponse])
@limiter.limit("100/15minute")
async def get_tasks(
    request: Request,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = select(Task)
    
    # Authorization: Admin sees all, User sees own (created or assigned)
    if current_user.role != UserRole.ADMIN:
        query = query.filter(
            or_(
                Task.created_by_id == current_user.id,
                Task.assignee_id == current_user.id
            )
        )
    
    # Filters
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if search:
        query = query.filter(
            or_(
                Task.title.ilike(f"%{search}%"),
                Task.description.ilike(f"%{search}%")
            )
        )
        
    result = await db.execute(query)
    tasks = result.scalars().all()
    return tasks

@router.get("/{task_id}", response_model=TaskResponse)
@limiter.limit("100/15minute")
async def get_task(
    request: Request,
    task_id: int, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).filter(Task.id == task_id))
    task = result.scalars().first()
    
    if not task:
        raise NotFoundException("Task")
        
    # Auth: Creator, Assignee, or Admin
    if current_user.role != UserRole.ADMIN and \
       task.created_by_id != current_user.id and \
       task.assignee_id != current_user.id:
        raise NotAuthorizedException()
        
    return task

@router.patch("/{task_id}", response_model=TaskResponse)
@limiter.limit("100/15minute")
async def update_task(
    request: Request,
    task_id: int,
    task_update: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).filter(Task.id == task_id))
    task = result.scalars().first()
    
    if not task:
        raise NotFoundException("Task")
        
    # Permission Logic
    is_admin = current_user.role == UserRole.ADMIN
    is_creator = task.created_by_id == current_user.id
    is_assignee = task.assignee_id == current_user.id
    
    if not (is_admin or is_creator or is_assignee):
        raise NotAuthorizedException()
    
    update_data = task_update.dict(exclude_unset=True)
    
    # Assignee can ONLY update status
    if is_assignee and not (is_admin or is_creator):
        if any(field != "status" for field in update_data.keys()):
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Assignees can only update the status"
            )

    for key, value in update_data.items():
        setattr(task, key, value)
        
    await db.commit()
    await db.refresh(task)
    return task

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("100/15minute")
async def delete_task(
    request: Request,
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(select(Task).filter(Task.id == task_id))
    task = result.scalars().first()
    
    if not task:
        raise NotFoundException("Task")
        
    # Creator or Admin can delete
    if current_user.role != UserRole.ADMIN and task.created_by_id != current_user.id:
        raise NotAuthorizedException()
        
    await db.delete(task)
    await db.commit()
    return None
