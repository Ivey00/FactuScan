from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.organizations.router import router as organizations_router
from app.modules.clients.router import router as clients_router
from app.modules.invoices.router import router as invoices_router
from app.modules.subscriptions.router import router as usage_router
from app.modules.reviews.router import router as reviews_router
from app.modules.exports.router import router as exports_router
from app.modules.invitations.router import router as invitations_router
from app.modules.api_keys.router import router as api_keys_router
from app.modules.dashboard.router import router as dashboard_router

router = APIRouter(prefix="/api/v1")
router.include_router(auth_router)
router.include_router(organizations_router)
router.include_router(clients_router)
router.include_router(invoices_router)
router.include_router(usage_router)
router.include_router(reviews_router)
router.include_router(exports_router)
router.include_router(invitations_router)
router.include_router(api_keys_router)
router.include_router(dashboard_router)
