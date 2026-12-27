"""Twiggy Genie FastAPI application entrypoint mounting REST API + remote MCP server at /mcp."""

import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.mcp_server import build_mcp_asgi_app, mcp_server
from app.routers import auth, cart, chat, orders, profile, restaurants
from app.seed import seed_database
from app.services.simulator import run_order_simulator_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("twiggy")

settings = get_settings()
mcp_asgi_app = build_mcp_asgi_app()


class NormalizeMCPPathMiddleware:
    """
    Ensure requests to '/mcp' (without trailing slash) route directly to the mounted
    Streamable HTTP MCP server without issuing a 307 redirect.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path") == "/mcp":
            scope = dict(scope)
            scope["path"] = "/mcp/"
            if "raw_path" in scope and scope["raw_path"] == b"/mcp":
                scope["raw_path"] = b"/mcp/"
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite tables and idempotently seed dataset (120 restaurants, 3,000 dishes)
    init_db()
    with SessionLocal() as db:
        seed_info = seed_database(db)
        logger.info("Database ready: %s", seed_info)

    stop_event = asyncio.Event()
    sim_task: asyncio.Task | None = None
    if settings.order_simulator_enabled:
        sim_task = asyncio.create_task(run_order_simulator_loop(stop_event))

    # Start MCP Streamable HTTP session manager inside FastAPI's lifespan
    async with mcp_server.session_manager.run():
        yield

    stop_event.set()
    if sim_task:
        sim_task.cancel()
        try:
            await sim_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Twiggy Genie Commerce API, Gemini AI Agent, and Remote Streamable HTTP MCP Server (/mcp) "
        "for India AI Open Round 2."
    ),
    lifespan=lifespan,
)

# Normalize /mcp -> /mcp/ cleanly before routing
app.add_middleware(NormalizeMCPPathMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register REST routers
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(chat.router)

# Mount authenticated Streamable HTTP MCP server at /mcp
app.mount("/mcp", mcp_asgi_app)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "Twiggy Genie API",
        "version": "1.0.0",
        "mcp_endpoint": "/mcp",
        "eval_token_endpoint": "/api/eval/token",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health():
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key),
        "mcp_endpoint": "/mcp",
    }

