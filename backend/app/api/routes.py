from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.alumni import router as alumni_router
from app.api.web_mining import router as web_mining_router
from app.api.alumni_mining import router as alumni_mining_router
# from app.api.vehicles import router as vehicles_router  # IoT - ignored
# from app.api.fleet_tracking import router as fleet_tracking_router  # IoT - ignored
from app.api.user_management import router as user_management_router
from app.api.audit import router as audit_router
from app.api.analytics import router as analytics_router
from app.api.exports import router as exports_router

api_router = APIRouter()

# Include authentication routes
api_router.include_router(auth_router)

# Include user management routes (SUPER_ADMIN functionality)
api_router.include_router(user_management_router, prefix="/users", tags=["User Management"])

# Include audit routes (SUPER_ADMIN/ADMIN functionality)
api_router.include_router(audit_router, prefix="/audit", tags=["Audit Logs"])

# Include analytics routes (SUPER_ADMIN/ADMIN functionality)
api_router.include_router(analytics_router, prefix="/analytics", tags=["Analytics & Reporting"])

# Include data export routes (SUPER_ADMIN/ADMIN functionality)
api_router.include_router(exports_router, prefix="/exports", tags=["Data Export"])

# Include alumni management routes
api_router.include_router(alumni_router)

# Include web mining routes
api_router.include_router(web_mining_router)

# Include alumni mining integration routes
api_router.include_router(alumni_mining_router)

# Include vehicle management routes
# api_router.include_router(vehicles_router)  # IoT - ignored

# Include fleet tracking routes
# api_router.include_router(fleet_tracking_router)  # IoT - ignored

@api_router.get("/test")
async def test_endpoint():
    return {"message": "API is working!"}

# We'll add more routes here as we develop the modules