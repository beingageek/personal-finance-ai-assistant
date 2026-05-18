"""
Finance Assistant — MCP Server
Entry point: starts the FastAPI app (SSE transport) and registers
all MCP tools for both the ingestion and query agents.
"""

import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from dotenv import load_dotenv

load_dotenv()

from mcp_server.utils.logger import setup_global_logger

# Initialize globals first
logger = setup_global_logger()

from mcp_server.tools import ingestion, query


# ── Config from environment ───────────────────────────────────
PORT = int(os.getenv("MCP_PORT", "8080"))
_PROJECT_ROOT = Path(__file__).resolve().parent
SQLITE_DB_PATH = str(
    _PROJECT_ROOT / os.getenv("SQLITE_DB_PATH", "data/database/finance.db")
)


# ── Database init on startup ──────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Finance Assistant MCP Server")
    logger.info(f"SQLite database: {SQLITE_DB_PATH}")
    logger.info(f"LLM base URL: {os.getenv('LLM_BASE_URL', 'http://localhost:8080')}")

    # Initialize database tables
    from mcp_server.db import init_db

    try:
        init_db(SQLITE_DB_PATH)
        logger.info("Database schema initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

    # Initialize MCP servers and their clients
    await ingestion.init_ingestion_mcp()
    await query.init_query_mcp()

    # Start Streamable HTTP session managers (their lifespans don't
    # propagate automatically when mounted as FastAPI sub-apps)
    async with ingestion.server.session_manager.run():
        async with query.server.session_manager.run():
            yield

    logger.info("MCP Server shutting down")


# ── FastAPI app ───────────────────────────────────────────────
app = FastAPI(
    title="Finance Assistant MCP Server",
    description="MCP tools for ingestion and query agents",
    version="0.1.0",
    lifespan=lifespan,
)

# Allow requests from Docker containers
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "host.docker.internal", "*"],
)


# ── Health endpoint (used by Docker healthcheck) ──────────────
@app.get("/health")
async def health():
    return JSONResponse({"status": "ok", "db": SQLITE_DB_PATH})
    

# ── Register MCP tool routers ─────────────────────────────────
app.mount("/mcp/ingestion", ingestion.server.streamable_http_app())
app.mount("/mcp/query", query.server.streamable_http_app())

# ── Run ───────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    logger.info(f"MCP Server listening on port {PORT}")
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level=os.getenv("LOG_LEVEL", "INFO").lower())
