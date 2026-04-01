"""
ServerGuard Backend – FastAPI entry point.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import asyncio

from sqlalchemy import text

from alerting import alert_loop
from database import Base, engine
from routers import agents, servers, alerts as alerts_router, services as services_router
from routers import auth as auth_router


def _migrate(conn):
    """Add columns introduced after the initial schema without dropping data."""
    cursor = conn.execute(text("PRAGMA table_info(metrics)"))
    existing = {row[1] for row in cursor.fetchall()}
    if "audit_json" not in existing:
        conn.execute(text("ALTER TABLE metrics ADD COLUMN audit_json TEXT"))
        conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        _migrate(conn)
    task = asyncio.create_task(alert_loop())
    yield
    task.cancel()


app = FastAPI(
    title="ServerGuard API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this once frontend URL is known
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(agents.router)
app.include_router(servers.router)
app.include_router(alerts_router.router)
app.include_router(services_router.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "serverguard-backend"}
