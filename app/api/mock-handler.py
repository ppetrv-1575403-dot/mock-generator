from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.project import Project, Endpoint
from app.core.mock_engine import MockEngine
from app.utils.rate_limiter import check_rate_limit
import time

router = APIRouter()
mock_engine = MockEngine()

@router.api_route(
    "/mock/{project_slug}/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
)
async def handle_mock_request(
    request: Request,
    project_slug: str,
    path: str,
    db: AsyncSession = Depends(get_db)
):
    # Find project
    result = await db.execute(
        select(Project).where(Project.slug == project_slug, Project.is_active == True)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Mock project not found")
    
    # Check rate limits
    await check_rate_limit(db, project)
    
    # Find matching endpoint
    result = await db.execute(
        select(Endpoint).where(
            Endpoint.project_id == project.id,
            Endpoint.path == f"/{path}",
            Endpoint.method == request.method,
            Endpoint.is_active == True
        )
    )
    endpoint = result.scalar_one_or_none()
    
    if not endpoint:
        # Try to find endpoint with path parameters
        all_endpoints = await db.execute(
            select(Endpoint).where(
                Endpoint.project_id == project.id,
                Endpoint.method == request.method,
                Endpoint.is_active == True
            )
        )
        all_endpoints = all_endpoints.scalars().all()
        
        endpoint = None
        path_params = {}
        
        for ep in all_endpoints:
            extracted_params = self._match_path_with_params(ep.path, f"/{path}")
            if extracted_params is not None:
                endpoint = ep
                path_params = extracted_params
                break
        
        if not endpoint:
            raise HTTPException(status_code=404, detail="Endpoint not configured")
    else:
        path_params = {}
    
    # Process mock request
    start_time = time.time()
    
    try:
        response_data, status_code, headers, delay = await mock_engine.process_request(
            endpoint, path_params
        )
        
        # Update statistics
        endpoint.requests_count += 1
        project.requests_count += 1
        project.user.daily_requests_count += 1
        project.user.monthly_requests_count += 1
        
        # Добавляем время обработки в заголовки
        processing_time = time.time() - start_time
        headers["X-Processing-Time"] = f"{processing_time:.3f}s"
        
        from fastapi.responses import JSONResponse
        return JSONResponse(
            content=response_data,
            status_code=status_code,
            headers=headers
        )
    
    except Exception as e:
        # Логируем ошибку, но возвращаем 500 как часть мока
        return JSONResponse(
            content={"error": "Mock processing error", "detail": str(e)},
            status_code=500
        )
    
    def _match_path_with_params(self, template_path: str, actual_path: str) -> dict | None:
        """
        Match paths with parameters like /users/{id} with /users/123
        Returns dict of path parameters or None if no match
        """
        import re
        
        # Convert template path to regex pattern
        pattern_parts = template_path.strip('/').split('/')
        actual_parts = actual_path.strip('/').split('/')
        
        if len(pattern_parts) != len(actual_parts):
            return None
        
        params = {}
        for template_part, actual_part in zip(pattern_parts, actual_parts):
            if template_part.startswith('{') and template_part.endswith('}'):
                # This is a path parameter
                param_name = template_part[1:-1]
                params[param_name] = actual_part
            elif template_part != actual_part:
                return None
        
        return params