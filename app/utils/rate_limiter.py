from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import SubscriptionTier
from app.config import settings

async def check_rate_limit(db: AsyncSession, project):
    user = project.user
    
    # Reset counters if needed (simplified - in production use Celery tasks)
    # Here we just check limits
    if user.subscription_tier == SubscriptionTier.FREE:
        if user.daily_requests_count >= settings.FREE_REQUESTS_PER_DAY:
            raise HTTPException(
                status_code=429,
                detail="Daily request limit reached. Upgrade to Pro for more requests."
            )
    elif user.subscription_tier == SubscriptionTier.PRO:
        if user.monthly_requests_count >= settings.PRO_REQUESTS_PER_MONTH:
            raise HTTPException(
                status_code=429,
                detail="Monthly request limit reached. Upgrade to Team for unlimited requests."
            )
    # Team tier has no limits