import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.api.routes import categories, expenses, health, me, slips, usage
from app.core.config import get_settings
from app.db import expenses as expenses_db
from app.db import scan_usage as scan_usage_db
from app.db.mongo import create_mongo_client

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Runs once at startup (before `yield`) and once at shutdown (after `yield`)."""
    settings = get_settings()
    client = create_mongo_client(settings)
    app.state.mongo_client = client
    app.state.db = client[settings.mongodb_db_name]
    # Run in the background so a slow or unreachable database doesn't delay startup
    # (a serverless cold start); creating indexes that already exist is a no-op.
    index_task = asyncio.create_task(_create_indexes(app))
    yield
    index_task.cancel()
    await client.close()


async def _create_indexes(app: FastAPI) -> None:
    try:
        await expenses_db.ensure_indexes(app.state.db)
        await scan_usage_db.ensure_indexes(app.state.db)
    except PyMongoError:
        # Don't crash on a DB outage: /health reports it, and the next start retries.
        logger.warning("Could not create MongoDB indexes; continuing without them")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="LSYM API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(me.router)
    app.include_router(categories.router)
    app.include_router(expenses.router)
    app.include_router(slips.router)
    app.include_router(usage.router)
    return app


app = create_app()
