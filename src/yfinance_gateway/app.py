import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from yfinance.exceptions import YFRateLimitError

from prometheus_fastapi_instrumentator import Instrumentator

from .api.fundamentals_api import router as fundamentals_router
from .api.handlers import persistence_error_handler, rate_limit_handler, upstream_error_handler
from .api.mcp import mcp_app, run_stdio, server as mcp_server
from .api.news_api import router as news_router
from .db.storage import create_store


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    store = await run_in_threadpool(create_store)
    app.state.store = store
    try:
        async with mcp_server.session_manager.run():
            yield
    finally:
        if store is not None:
            await run_in_threadpool(store.close)


app = FastAPI(
    title="yfinance-gateway",
    description="An HTTP API and MCP server serving yfinance data.",
    lifespan=lifespan,
)

app.include_router(fundamentals_router)
app.include_router(news_router)
app.mount("/mcp", mcp_app)

app.add_exception_handler(YFRateLimitError, rate_limit_handler)
app.add_exception_handler(SQLAlchemyError, persistence_error_handler)
app.add_exception_handler(Exception, upstream_error_handler)

Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app, include_in_schema=False)

def main() -> None:
    args = sys.argv[1:]
    if args == ["mcp"]:
        run_stdio()
        return
    if args:
        raise SystemExit("usage: yfinance-gateway [mcp]")

    uvicorn.run("yfinance_gateway.app:app", host="127.0.0.1", port=5001, http="h11")
