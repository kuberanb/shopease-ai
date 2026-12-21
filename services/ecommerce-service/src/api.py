"""All endpoints, joined under /api/v1."""

from fastapi import APIRouter, Depends

from src.core.dependencies import require_admin
from src.core.rate_limit import limit_by_ip
from src.core.responses import ApiResponse, InvalidFields
from src.modules.addresses.router import router as addresses
from src.modules.auth.router import router as auth
from src.modules.cart.router import router as cart
from src.modules.categories.admin_router import router as admin_categories
from src.modules.categories.router import router as categories
from src.modules.orders.admin_router import router as admin_orders
from src.modules.orders.router import router as orders
from src.modules.products.admin_router import router as admin_products
from src.modules.products.router import router as products
from src.modules.users.admin_router import router as admin_users
from src.modules.users.router import router as users

# The role is checked here, so a new admin endpoint can never be left open by mistake.
admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])
for router in (admin_users, admin_categories, admin_products, admin_orders):
    admin.include_router(router)

api = APIRouter(
    prefix="/api/v1",
    dependencies=[limit_by_ip("general_ip")],
    # Without this, /docs shows FastAPI's own format for invalid input.
    responses={422: {"model": ApiResponse[InvalidFields], "description": "Invalid input"}},
)
for router in (auth, users, addresses, categories, products, cart, orders, admin):
    api.include_router(router)
