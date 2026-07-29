from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, chat, documents, health
from app.core.config import settings
from app.core.logging import setup_logging
from app.database import qdrant_client
from app.database.db import AsyncSessionLocal, init_models


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await init_models()
    qdrant_client.ensure_collection()
    async with AsyncSessionLocal() as db:
        await auth.seed_demo_user(db)
    yield


app = FastAPI(title="NovaCart AI Enterprise Intelligence Platform", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)
