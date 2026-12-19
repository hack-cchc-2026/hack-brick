import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.bot.runner import start_bot, stop_bot
from app.core.config import get_settings
from app.db.session import AsyncSessionFactory, dispose_db_engine, engine
from app.scheduler.monitor_sla import monitor_sla

logger = logging.getLogger(__name__)
_WORKER_LOCK_KEY = 7261726373696169


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    lock_connection = None
    lock_acquired = False
    bot_application = None
    monitor_task: asyncio.Task | None = None
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        logger.info("Conexión a PostgreSQL disponible")

        if settings.enable_background_workers:
            lock_connection = await engine.connect()
            lock_acquired = bool(
                await lock_connection.scalar(
                    text("SELECT pg_try_advisory_lock(:lock_key)"),
                    {"lock_key": _WORKER_LOCK_KEY},
                )
            )
            await lock_connection.commit()
            if lock_acquired:
                bot_application = await start_bot()
                monitor_task = asyncio.create_task(
                    monitor_sla(AsyncSessionFactory, settings=settings),
                    name="brickia-sla-monitor",
                )
                logger.info("Workers singleton de BrickIA iniciados")
            else:
                await lock_connection.close()
                lock_connection = None
                logger.warning(
                    "Otra instancia posee el advisory lock; workers no iniciados en esta réplica"
                )
        else:
            logger.info("Workers de Telegram y SLA desactivados por configuración")

        yield
    finally:
        if monitor_task is not None:
            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass
        await stop_bot(bot_application)
        if lock_connection is not None:
            if lock_acquired:
                await lock_connection.execute(
                    text("SELECT pg_advisory_unlock(:lock_key)"),
                    {"lock_key": _WORKER_LOCK_KEY},
                )
                await lock_connection.commit()
            await lock_connection.close()
        await dispose_db_engine()


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
