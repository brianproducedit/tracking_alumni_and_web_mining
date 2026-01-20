import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from typing import Generator

from app.core.database import SessionLocal, engine
from app.models import models as model_module
from app.models.models import User, UserRole, Alumni
from app.core.security import get_password_hash
from main import app


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Create all tables once for the test session (idempotent)."""
    # Ensure models metadata (the one containing real tables) is created
    model_module.Base.metadata.create_all(bind=engine)
    yield
    # (Optional) clean-up: we keep the data for debugging; drop if needed
    # model_module.Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="session")
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    """Provide a transactional scope around each test."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _get_or_create_admin(session: Session) -> User:
    admin = session.query(User).filter(User.username == "admin").first()
    if admin:
        return admin
    admin = User(
        email="admin@example.com",
        username="admin",
        hashed_password=get_password_hash("admin123"),
        full_name="Administrator",
        role=UserRole.ADMIN,
        is_active=True,
    )
    session.add(admin)
    session.commit()
    session.refresh(admin)
    return admin


@pytest.fixture(scope="session")
def admin_user():
    session = SessionLocal()
    user = _get_or_create_admin(session)
    session.close()
    return user


@pytest.fixture(scope="session")
def admin_token(client: TestClient, admin_user: User) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture(scope="function")
def sample_alumni(db_session: Session, admin_token: str, client: TestClient) -> str:
    """Create a sample alumni via API and return its external id (reg/alumni id)."""
    payload = {
        "student_id": "TESTREG001",
        "first_name": "Test",
        "last_name": "Alumni",
        "graduation_year": 2022,
        "degree_program": "Computer Science",
        "department": "Computer Science",
        "faculty": "Engineering"
    }
    headers = {"Authorization": f"Bearer {admin_token}"}
    resp = client.post("/api/v1/alumni/", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["alumni_id"]
