import logging

from fastapi import APIRouter, FastAPI

from app.routers import receipts, shopping, spending

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Householder API", version="0.1.0")

api = APIRouter(prefix="/api")
api.include_router(shopping.router)
api.include_router(receipts.router)
api.include_router(spending.router)


@api.get("/health", tags=["System"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api)
