import pytest
from app import create_app, db

@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            from app import Show
            db.session.add(Show(id="S0", title="Test Movie", venue="Screen 1", starts_at="7 PM", price=200))
            db.session.commit()
        yield client

def test_health(client):
    assert client.get("/health").status_code == 200

def test_list_shows(client):
    response = client.get("/api/shows")
    assert response.status_code == 200
    assert response.get_json()[0]["id"] == "S0"

def test_booking_and_duplicate_protection(client):
    payload = {"show_id": "S0", "seat": "B7", "customer": "Asha"}
    first = client.post("/api/bookings", json=payload)
    second = client.post("/api/bookings", json=payload)
    assert first.status_code == 201
    assert second.status_code == 409

def test_invalid_payload(client):
    assert client.post("/api/bookings", json={"show_id": "S0"}).status_code == 400
