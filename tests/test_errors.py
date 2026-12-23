from pathlib import Path
from fastapi.testclient import TestClient
from loguru import logger
from app.main import app
from app.config import settings

client = TestClient(app, raise_server_exceptions=False)


def test_custom_exception_a():
    response = client.get("/test/a/-5")
    assert response.status_code == 409
    data = response.json()
    assert data["error_type"] == "CustomAError"
    assert "X-Request-ID" in response.headers


def test_custom_exception_b():
    response = client.get("/test/b/200")
    assert response.status_code == 404
    data = response.json()
    assert data["error_type"] == "CustomBError"


def test_validation_error():
    response = client.post(
        "/users/register",
        json={
            "username": "ab",
            "age": 16,
            "email": "not-an-email",
            "password": "simplepassword",
        },
    )
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    data = response.json()
    assert data["title"] == "Validation Error"
    assert data["status"] == 422
    assert len(data["errors"]) >= 4


def test_unexpected_exception_and_logging():
    log_path = Path(settings.log_file)
    before_lines = len(log_path.read_text(encoding="utf-8").splitlines()) if log_path.exists() else 0

    response = client.get("/test/boom")
    assert response.status_code == 500
    data = response.json()
    assert data["error_type"] == "InternalServerError"

    logger.complete()
    assert log_path.exists()
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) > before_lines
    assert "RuntimeError" in lines[-1]
    assert "Unexpected internal error" in lines[-1]
