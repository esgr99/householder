import os
from collections.abc import Iterator
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers the tables)
from app.config import Settings, get_settings
from app.db import Base, get_db
from app.main import app
from app.services.ocr import get_text_extractor

# CI sets TEST_DATABASE_URL to a real Postgres; locally an in-memory SQLite is enough.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
def engine():
    if TEST_DATABASE_URL:
        engine = create_engine(TEST_DATABASE_URL)
    else:
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


class FakeExtractor:
    """Stands in for Tesseract: returns whatever text the test sets."""

    def __init__(self) -> None:
        self.text = ""
        self.error: Exception | None = None

    def __call__(self, image: Image.Image) -> str:
        if self.error:
            raise self.error
        return self.text


@pytest.fixture
def fake_ocr() -> FakeExtractor:
    return FakeExtractor()


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(upload_dir=tmp_path / "uploads")


@pytest.fixture
def client(engine, settings, fake_ocr) -> Iterator[TestClient]:
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_text_extractor] = lambda: fake_ocr
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def make_image(fmt: str = "PNG", size=(400, 600)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, fmt)
    return buffer.getvalue()
