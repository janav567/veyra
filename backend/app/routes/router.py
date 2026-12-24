from fastapi import APIRouter

from app.features.analysis.routes import router as analysis_router
from app.features.marketplace.routes import router as marketplace_router
from app.features.recommendations.routes import router as recommendations_router
from app.features.try_on.routes import router as try_on_router
from app.routes.health import router as health_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(analysis_router)
api_router.include_router(marketplace_router)
api_router.include_router(recommendations_router)
api_router.include_router(try_on_router)

# Future feature routers will be registered here as T4+ tasks are implemented:
# api_router.include_router(profiles_router)
# api_router.include_router(garments_router)
# api_router.include_router(wardrobe_router)
# api_router.include_router(adaptation_router)
