from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import slugify
from app.database import get_db
from app.models.user import User, SubscriptionTier
from app.models.project import Project, Endpoint
from app.schemas.project import ProjectCreate, ProjectResponse, EndpointCreate, EndpointResponse
from app.api.auth import get_current_user

router = APIRouter()

@router.get("/projects/", response_model=List[ProjectResponse])
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Project).where(Project.user_id == current_user.id)
    )
    return result.scalars().all()

@router.post("/projects/", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check subscription limits
    result = await db.execute(
        select(Project).where(Project.user_id == current_user.id)
    )
    current_projects = len(result.scalars().all())
    
    max_projects = settings.FREE_PROJECTS if current_user.subscription_tier == SubscriptionTier.FREE else \
                   settings.PRO_PROJECTS if current_user.subscription_tier == SubscriptionTier.PRO else 999
    
    if current_projects >= max_projects:
        raise HTTPException(status_code=403, detail="Project limit reached for your subscription tier")
    
    # Create slug
    slug = slugify.slugify(project_data.name)
    # Check uniqueness
    result = await db.execute(select(Project).where(Project.slug == slug))
    if result.scalar_one_or_none():
        slug = f"{slug}-{current_user.id}"
    
    project = Project(
        name=project_data.name,
        description=project_data.description,
        slug=slug,
        user_id=current_user.id
    )
    
    db.add(project)
    await db.flush()
    await db.refresh(project)
    
    return project

@router.get("/projects/{project_id}/", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return project

@router.post("/projects/{project_id}/endpoints/", response_model=EndpointResponse)
async def create_endpoint(
    project_id: int,
    endpoint_data: EndpointCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check project ownership
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == current_user.id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check endpoint limits
    result = await db.execute(
        select(Endpoint).where(Endpoint.project_id == project_id)
    )
    current_endpoints = len(result.scalars().all())
    
    max_endpoints = settings.FREE_ENDPOINTS if current_user.subscription_tier == SubscriptionTier.FREE else \
                    settings.PRO_ENDPOINTS if current_user.subscription_tier == SubscriptionTier.PRO else 999
    
    if current_endpoints >= max_endpoints:
        raise HTTPException(status_code=403, detail="Endpoint limit reached for your subscription tier")
    
    endpoint = Endpoint(
        project_id=project_id,
        path=endpoint_data.path,
        method=endpoint_data.method,
        response_template=endpoint_data.response_template,
        status_code=endpoint_data.status_code,
        delay_seconds=endpoint_data.delay_seconds,
        error_rate=endpoint_data.error_rate,
        chaos_mode=endpoint_data.chaos_mode,
        headers=endpoint_data.headers or {}
    )
    
    db.add(endpoint)
    await db.flush()
    await db.refresh(endpoint)
    
    return endpoint