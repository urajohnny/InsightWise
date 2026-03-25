import logging

from fastapi import FastAPI

from app.api.endpoints.items import router as items_router
from app.core.database import Base, engine

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ── Create tables ────────────────────────────────────────────────────────────

Base.metadata.create_all(bind=engine)

# ── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(title="Items API", version="1.0.0")

app.include_router(items_router)


@app.get("/")
def health():
    return {"status": "ok"}
